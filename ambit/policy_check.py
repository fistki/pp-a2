#!/usr/bin/env python3
"""Do the injected attack events fall inside the victim identity's permission policy, and what
does detection look like on the attack events that the policy allows?

For every attack event of the 38 fixed-boundary scenarios (Table III; results/ladder/dump_*.pkl) and of the foreign-target
set T1 of RQ2 (rebuilt as ladder_online4.py lines 45-58 by policy_t1_server.py), the CloudTrail event (eventSource, eventName)
is mapped to an IAM action and the victim's identity-based policy is asked through the IAM policy simulator (resource "*",
no context keys). Resource-level restrictions, conditions, resource-based policies (KMS key policies and grants, bucket
policies, trust policies) and session policies are not modelled.
Then the Table III quantities at budget b = 1 alert per identity-day are recomputed on the allowed attack events only, with the
thresholds of aggregate_budget.py / first_event.py / firstseen_rules.py.

Only read-only IAM calls are made (list-roles, simulate-principal-policy, simulate-custom-policy, get-policy,
get-policy-version), with the AWS CLI profile named in AWS_PROFILE, and only when results/policy/sim_cache.json lacks the answer. Outputs hold public
(de-identified) role names only; no account number, ARN or policy document is written.

usage (from this folder):
  first run   python3 policy_check.py --corpus-dir D --t1 T1.json --fair FAIR.json --snapshot SNAP.json
              D: synthesized_attacks_{v5,v7,pay_struct}.json as used by dump_fair_streams.py;
              T1.json: python3 policy_t1_server.py out.json; FAIR.json: same with --fair;
              SNAP.json: the IAM authorization details of the account at the end of the trace.
              optional --authz-now NOW.json: saved output of `aws iam get-account-authorization-details --filter Role
              LocalManagedPolicy AWSManagedPolicy` (read-only) taken the same day; otherwise the script makes that call.
              The action-level reading needs the policy documents (today's and the snapshot's) only on a cache miss.
  reruns      python3 policy_check.py      (uses results/policy/inputs.json and sim_cache.json)
"""
import argparse, collections, json, os, pickle, re, subprocess, sys, tempfile, urllib.parse
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; RES = HERE / "results"; OUT = RES / "policy"; LDR = RES / "ladder"; CONT = RES / "cont"; WR = RES / "wr_table"
DEID = HERE / "public_names.json"   # release: names are already public
CATALOG = Path.home() / ".local/pipx/venvs/cloudsplaining/lib/python3.14/site-packages/policy_sentry/shared/data/iam-definition.json"
SETS = ["v5", "v7", "pay_struct"]; GROUPS = ("act", "tgt", "val"); SEEDS = [42, 43, 44, 45, 46]; B = 1.0
CORPUS = {"v5": "synthesized_attacks_v5.json", "v7": "synthesized_attacks_v7.json", "pay_struct": "synthesized_attacks_pay_struct.json"}
LAB = {"tpp3s": "TPP-3S", "deepcase": "DeepCASE", "airtag": "AIRTAG"}
RAW = lambda r: r.get("raw_full_attack", r.get("raw_attack"))
PROFILE = os.environ.get("AWS_PROFILE", "default")

# ---- event -> IAM action -------------------------------------------------------------------------------------------
# eventSource for scenario events whose corpus record has an empty eventSource (all v5 events, most v7 events, pay_struct).
# Unique service of the API name, or, where two services share the name, the service that the later corpus version
# (synthesized_attacks_v7_familiar.json, which fills eventSource) assigns to the same scenario event (marked *).
SRC = {"AttachRolePolicy": "iam", "BatchGetImage": "ecr", "Converse": "bedrock", "CreateAccessKey": "iam", "CreateApp": "amplify*",
       "CreateBranch": "amplify*", "CreateFoundationModelAgreement": "bedrock", "CreateKeyPair": "ec2", "CreateLoginProfile": "iam",
       "CreateNotebookInstance": "sagemaker", "CreateRepository": "codecommit*", "CreateRole": "iam", "CreateUser": "iam", "Decrypt": "kms",
       "DeleteDetector": "guardduty", "DeleteModelInvocationLoggingConfiguration": "bedrock", "DescribeAlarms": "monitoring",
       "DescribeAutoScalingGroups": "autoscaling", "DescribeCluster": "eks", "DescribeDBInstances": "rds", "DescribeInstanceStatus": "ec2",
       "DescribeInstances": "ec2", "DescribeLaunchTemplateVersions": "ec2", "DescribeParameters": "ssm", "DescribeRule": "events",
       "DescribeSecret": "secretsmanager", "DescribeTargetHealth": "elasticloadbalancing", "DisableSecurityHub": "securityhub",
       "GetAccountSummary": "iam", "GetBucketAcl": "s3", "GetCallerIdentity": "sts", "GetDownloadUrlForLayer": "ecr",
       "GetFoundationModelAvailability": "bedrock", "GetFunction": "lambda", "GetLoginProfile": "iam", "GetObject": "s3",
       "GetParametersByPath": "ssm", "GetPolicy": "iam*", "GetPolicyVersion": "iam", "GetResources": "tagging*", "GetRole": "iam",
       "GetSecretValue": "secretsmanager", "GetServiceLastAccessedDetails": "iam", "GetUser": "iam", "GetUserPolicy": "iam",
       "InvokeModel": "bedrock", "ListAccessKeys": "iam", "ListAliases": "kms", "ListAttachedRolePolicies": "iam",
       "ListAttachedUserPolicies": "iam", "ListBuckets": "s3", "ListEntitiesForPolicy": "iam", "ListFoundationModels": "bedrock",
       "ListFunctions": "lambda", "ListInstanceAssociations": "ssm", "ListMFADevices": "iam", "ListObjectsV2": "s3", "ListSecrets": "secretsmanager",
       "ListUserPolicies": "iam", "ListUsers": "iam", "PutFile": "codecommit", "PutFoundationModelEntitlement": "bedrock", "PutMetricAlarm": "monitoring",
       "PutUseCaseForModelAccess": "bedrock", "RegisterTaskDefinition": "ecs", "RunInstances": "ec2", "RunTask": "ecs", "SendCommand": "ssm",
       "StartSession": "ssm", "StopLogging": "cloudtrail", "TerminateInstances": "ec2", "UpdateFunctionCode": "lambda",
       "UpdateInstanceInformation": "ssm", "UpdateNotebookInstanceLifecycleConfig": "sagemaker"}
ALT = {"GetResources": "apigateway", "CreateRepository": "ecr", "CreateBranch": "codecommit", "CreateApp": "sagemaker", "GetPolicy": "lambda"}   # the other service of a shared name (sensitivity)
PFX = {"monitoring": "cloudwatch", "tagging": "tag", "metering-marketplace": "aws-marketplace", "entitlement-marketplace": "aws-marketplace",
       "amazonmq": "mq", "pricelist": "pricing"}   # eventSource label -> IAM service prefix where they differ
NAME = {("s3", "ListBuckets"): "ListAllMyBuckets", ("s3", "ListObjectsV2"): "ListBucket", ("s3", "ListObjects"): "ListBucket",
        ("s3", "HeadBucket"): "ListBucket", ("s3", "HeadObject"): "GetObject", ("s3", "ListObjectVersions"): "ListBucketVersions",
        ("s3", "GetBucketEncryption"): "GetEncryptionConfiguration", ("s3", "GetBucketLifecycle"): "GetLifecycleConfiguration",
        ("s3", "GetBucketLifecycleConfiguration"): "GetLifecycleConfiguration", ("s3", "GetBucketReplication"): "GetReplicationConfiguration",
        ("bedrock", "Converse"): "InvokeModel", ("bedrock", "ConverseStream"): "InvokeModelWithResponseStream",
        ("ssm", "CreateDataChannel"): ("ssmmessages", "CreateDataChannel"), ("ssm", "OpenDataChannel"): ("ssmmessages", "OpenDataChannel")}
VERB = (("Get", "GET"), ("Create", "POST"), ("Put", "PUT"), ("Update", "PATCH"), ("Delete", "DELETE"))   # API Gateway control plane
NOPERM = {"sts:GetCallerIdentity"}   # needs no permission (AWS STS API reference); counted as allowed, not simulated


def iam_action(name, source, cat):
    """-> (IAM action or None, rule)"""
    p = (source or "").split(".")[0]; p = PFX.get(p, p); rule = "direct"
    if not p: return None, "no eventSource"
    if p == "lambda" and re.search(r"20\d{6}(v\d+)?$", name): name = re.sub(r"20\d{6}(v\d+)?$", "", name); rule = "lambda version suffix"
    if p == "apigateway":
        v = next((v for pre, v in VERB if name.startswith(pre)), None)
        return (f"apigateway:{v}", "apigateway HTTP verb") if v else (None, "apigateway verb unknown")
    if (p, name) in NAME:
        m = NAME[(p, name)]; rule = "renamed"
        if isinstance(m, tuple): p, name = m
        else: name = m
    if p not in cat: return None, f"service prefix '{p}' not in catalog"
    c = cat[p]["privileges_lower_name"].get(name.lower())
    return (f"{p}:{c}", rule) if c else (None, f"'{p}:{name}' not in catalog")


# ---- AWS (read-only) -----------------------------------------------------------------------------------------------
def redact(s): return re.sub(r"\d{12}", "<acct>", s)


def aws(args):
    r = subprocess.run(["aws", "--profile", PROFILE, "--output", "json"] + args, capture_output=True, text=True, timeout=900)
    if r.returncode: raise RuntimeError(redact(r.stderr.strip())[:500])
    return json.loads(r.stdout) if r.stdout.strip() else {}


def parse_eval(res):
    o = {}
    for e in res.get("EvaluationResults", []):
        od = e.get("OrganizationsDecisionDetail"); pb = e.get("PermissionsBoundaryDecisionDetail")
        o[e["EvalActionName"]] = {"decision": e["EvalDecision"], "orgs_allowed": None if od is None else od.get("AllowedByOrganizations"),
                                  "boundary_allowed": None if pb is None else pb.get("AllowedByPermissionsBoundary")}
    return o


def doc_str(d): return d if isinstance(d, str) and d.strip().startswith("{") else (json.dumps(json.loads(urllib.parse.unquote(d))) if isinstance(d, str) else json.dumps(d))


def _lst(x): return x if isinstance(x, list) else [x]
def _m(pat, act): return re.fullmatch(re.escape(pat.lower()).replace(r"\*", ".*").replace(r"\?", "."), act.lower()) is not None


def action_level(docs, action):
    allow = deny = False
    for d in docs:
        for s in _lst(json.loads(d)["Statement"]):
            hit = any(_m(p, action) for p in _lst(s["Action"])) if "Action" in s else not any(_m(p, action) for p in _lst(s.get("NotAction", [])))
            if not hit: continue
            if s["Effect"] == "Allow": allow = True
            elif "Condition" not in s and "NotResource" not in s and "*" in _lst(s.get("Resource", [])): deny = True
    return "explicitDeny" if deny else ("allowed" if allow else "implicitDeny")


class Sim:
    """answers cached in sim_cache.json as {"<source>|<public role>": {iam action: {...}}}"""
    def __init__(self, path, snapshot, raw_of):
        self.path = path; self.c = json.loads(path.read_text()) if path.exists() else {"_meta": {}}; self.snap_path = snapshot; self.raw_of = raw_of
        self._arn = None; self._snap = None; self._now = None; self._man = {}; self.calls = 0; self.now_path = None

    def arn(self, raw):
        if self._arn is None: self._arn = {r["RoleName"]: r["Arn"] for r in aws(["iam", "list-roles"])["Roles"]}; self.calls += 1
        return self._arn.get(raw)

    def exists_now(self, raw):
        k = "_exists_now"; self.c.setdefault(k, {})
        if raw_pub(raw) not in self.c[k]: self.c[k][raw_pub(raw)] = self.arn(raw) is not None
        return self.c[k][raw_pub(raw)]

    def snap(self):
        if self._snap is None:
            if not self.snap_path: raise RuntimeError("snapshot answers missing from cache; pass --snapshot")
            self._snap = json.loads(Path(self.snap_path).read_text())
        return self._snap

    def in_snapshot(self, raw):
        k = "_in_snapshot"; self.c.setdefault(k, {})
        if raw_pub(raw) not in self.c[k]: self.c[k][raw_pub(raw)] = any(r["RoleName"] == raw for r in self.snap()["RoleDetailList"])
        return self.c[k][raw_pub(raw)]

    def managed_docs(self, policy_arn):
        if policy_arn not in self._man:
            p = aws(["iam", "get-policy", "--policy-arn", policy_arn])["Policy"]; self.calls += 1
            v = aws(["iam", "get-policy-version", "--policy-arn", policy_arn, "--version-id", p["DefaultVersionId"]])["PolicyVersion"]; self.calls += 1
            self._man[policy_arn] = [doc_str(v["Document"])]
        return self._man[policy_arn]

    def now_docs(self, raw):
        if self._now is None:
            if self.now_path: self._now = json.loads(Path(self.now_path).read_text())   # saved output of the same read-only call, taken the same day
            else: self._now = aws(["iam", "get-account-authorization-details", "--filter", "Role", "LocalManagedPolicy", "AWSManagedPolicy"]); self.calls += 1
        return self.docs_from(self._now, raw)

    def snap_docs(self, raw): return self.docs_from(self.snap(), raw)

    @staticmethod
    def docs_from(S, raw):
        r = next(x for x in S["RoleDetailList"] if x["RoleName"] == raw); pol = {p["Arn"]: p for p in S["Policies"]}
        if r.get("PermissionsBoundary"): raise RuntimeError("role has a permissions boundary; not modelled")
        docs = [doc_str(p["PolicyDocument"]) for p in r.get("RolePolicyList", [])]
        for a in r.get("AttachedManagedPolicies", []):
            p = pol[a["PolicyArn"]]; docs.append(doc_str(next(v["Document"] for v in p["PolicyVersionList"] if v["IsDefaultVersion"])))
        return docs

    def ask_action(self, source, raw, actions):
        """action-level reading of the same documents: allowed if an Allow statement covers the action (Resource, NotResource
        and Condition ignored), unless a Deny statement without Condition on Resource "*" covers it"""
        key = f"action-{source.split(':')[0]}|{raw_pub(raw)}"; have = self.c.setdefault(key, {}); todo = sorted(set(a for a in actions if a not in have))
        if todo:
            docs = self.now_docs(raw) if source == "now" else self.snap_docs(raw) if source == "snap" else self.managed_docs(source.split(":", 1)[1])
            for a in todo: have[a] = {"decision": action_level(docs, a)}
            self.save()
        return {a: have[a] for a in actions}

    def custom(self, docs, acts):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as fh:
            json.dump({"PolicyInputList": docs, "ActionNames": acts}, fh); fh.flush()
            self.calls += 1; return parse_eval(aws(["iam", "simulate-custom-policy", "--cli-input-json", f"file://{fh.name}"]))

    def ask(self, source, raw, actions):
        """source: now (simulate-principal-policy on the role), snap (trace-end documents), awsmanaged:<policy arn>"""
        key = f"{source.split(':')[0]}|{raw_pub(raw)}"; have = self.c.setdefault(key, {}); todo = sorted(set(a for a in actions if a not in have))
        for i in range(0, len(todo), 40):
            part = todo[i:i + 40]
            if source == "now":
                arn = self.arn(raw)
                if arn is None: raise RuntimeError(f"role {raw_pub(raw)} does not exist now")
                self.calls += 1; res = parse_eval(aws(["iam", "simulate-principal-policy", "--policy-source-arn", arn, "--action-names"] + part))
            elif source == "snap": res = self.custom(self.snap_docs(raw), part)
            elif source.startswith("awsmanaged:"): res = self.custom(self.managed_docs(source.split(":", 1)[1]), part)
            else: raise ValueError(source)
            missing = set(part) - set(res)
            if missing: raise RuntimeError(f"simulator returned no result for {sorted(missing)}")
            have.update(res); self.save()
        return {a: have[a] for a in actions}

    def save(self):
        self.c["_meta"].pop("profile", None); self.c["_meta"].setdefault("first_query", "2026-11-20")
        self.c["_meta"].update({"resource": "*", "context": "none", "note": "sim answers: simulate-principal-policy / simulate-custom-policy; action-* answers: action-level reading of the same documents"})
        self.path.write_text(json.dumps(self.c, indent=1, sort_keys=True))


PUB = {}
def raw_pub(raw): return PUB.get(raw, "other-identity")
def pub_sid(sid): return sid   # release: scenario ids are already the public ones
def pk(k): st, sid = k.split("|"); return f"{st}|{pub_sid(sid)}"
def errc(e): return "success" if not e else ("denied error code" if e in ("AccessDenied", "AccessDeniedException", "Client.UnauthorizedOperation", "UnauthorizedOperation") else "other error code")


# ---- inputs (public names only) ------------------------------------------------------------------------------------
def thr(cal, k):
    v = np.sort(cal)[::-1]; return v[k] if k < len(v) else -np.inf


def load_dumps(): return {f.stem[len("dump_"):]: pickle.loads(f.read_bytes()) for f in sorted(LDR.glob("dump_*.pkl"))}


def build_inputs(a, dump):
    cdir = Path(a.corpus_dir); corp = {st: {s["scenario_id"]: s for s in json.loads((cdir / f).read_text())["scenarios"]} for st, f in CORPUS.items()}
    fair = json.loads(Path(a.fair).read_text()); t1 = json.loads(Path(a.t1).read_text()); sc = {}; checks = []
    for short, d in dump.items():
        for (st, sid), lst in d["atk"].items():
            s = corp[st][sid]; atk = [e for e in s["events"] if str(e.get("phase", "attack") or "attack").startswith("attack")]
            ev = [[e["action"], e.get("eventSource") or "", e.get("errorCode") or ""] for e in atk]
            f = fair[f"{st}|{sid}"]; same = f["short"] == short and all([[x[0], x[2]] for x in ev] == tr for tr in f["trials"])
            lens = all(len(t["act"]) == len(ev) for t in lst) and len(lst) == len(f["trials"])
            checks.append((f"{st}:{pub_sid(sid)}", len(ev), len(lst), same, lens))
            if not (same and lens): raise RuntimeError(f"{st}:{sid}: corpus attack events do not match the scored fair streams / dump")
            sc[f"{st}|{pub_sid(sid)}"] = {"victim": raw_pub(short), "events": ev}
    t1o = {raw_pub(s): {"n_events_identity": r["n"], "t1": None if r["t1"] is None else [[x[0], x[1], raw_pub(x[2]), x[3]] for x in r["t1"]],
                        "own": r["own"]} for s, r in t1.items()}
    return {"scenarios": sc, "t1": t1o, "checks": checks, "built": str(date.today())}


# ---- main ----------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--corpus-dir"); ap.add_argument("--t1"); ap.add_argument("--fair"); ap.add_argument("--snapshot"); ap.add_argument("--authz-now")
    a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    dm = json.loads(DEID.read_text())["nhis"]; PUB.update(dm); RAW_OF = {v: k for k, v in dm.items()}
    cat = json.loads(CATALOG.read_text()); dump = load_dumps()
    ip = OUT / "inputs.json"
    if not ip.exists():
        if not (a.corpus_dir and a.t1 and a.fair): sys.exit("inputs.json missing: pass --corpus-dir, --t1 and --fair")
        ip.write_text(json.dumps(build_inputs(a, dump)))
    I = json.loads(ip.read_text()); sim = Sim(OUT / "sim_cache.json", a.snapshot, RAW_OF); sim.now_path = a.authz_now
    RAWKEY = {f"{st}|{pub_sid(sid)}": f"{st}|{sid}" for d in dump.values() for (st, sid) in d["atk"]}; I["scenarios"] = {RAWKEY[k]: v for k, v in I["scenarios"].items()}
    lite = json.load(open(WR / "ours_lite.json")); inv = {f"{st}|{s}": r["_meta"]["in_vocab"] for st in SETS for s, r in lite[st].items()}
    grp = lambda k: "within" if inv[k] >= 0.95 else "outside"

    # -- map every event to an IAM action
    unm = collections.Counter(); rules = collections.Counter(); amb = collections.Counter()
    def map_ev(name, src_given, ctx, alt=False):
        if src_given: src, how = src_given, "corpus eventSource"
        else:
            s = ALT.get(name) if alt else SRC.get(name)
            if s is None: return None, "no eventSource and name not in SRC"
            how = "SRC table (later corpus version)" if s.endswith("*") else "SRC table"; src = s.rstrip("*") + ".amazonaws.com"
            if name in ALT and not alt: amb[(ctx, name)] += 1
        act, rule = iam_action(name, src, cat); rules[(ctx, how, rule)] += 1
        if act is None: unm[(ctx, name, src, rule)] += 1
        return act, rule
    S = {}
    for k, s in I["scenarios"].items():
        S[k] = {"victim": s["victim"], "acts": [map_ev(n, src, "scenario")[0] for n, src, _ in s["events"]], "names": [n for n, _, _ in s["events"]],
                "alt": [map_ev(n, src, "scenario-alt", alt=True)[0] if (not src and n in ALT) else None for n, src, _ in s["events"]]}
    T1 = {v: [(map_ev(x[0], x[1], "T1")[0], x) for x in r["t1"]] for v, r in I["t1"].items() if r["t1"]}
    OWN = {v: [(map_ev(n, s, "own")[0], n, s, ok, c) for n, s, ok, c in r["own"]] for v, r in I["t1"].items()}

    # -- policy source per identity: the role now (simulate-principal-policy); if deleted, the trace-end snapshot; for the
    #    deleted service-linked SSO role its AWS managed policy; no source for analytics-lambda-role (proxy reported apart)
    roles = sorted({s["victim"] for s in S.values()} | set(T1) | {v for v in OWN if OWN[v]})
    def source_of(pub):
        raw = RAW_OF.get(pub)
        if raw is None: return None
        if sim.exists_now(raw): return "now"
        if sim.in_snapshot(raw): return "snap"
        if pub == "service-role-sso": return "awsmanaged:arn:aws:iam::aws:policy/aws-service-role/AWSSSOServiceRolePolicy"
        return None
    PROXY = {"analytics-lambda-role": "coldstart-lambda-role"}
    src = {p: source_of(p) for p in roles}
    def acts_of(pub):
        x = set(a for s in S.values() if s["victim"] == pub for a in s["acts"] + s["alt"] if a) | set(a for a, _ in T1.get(pub, []) if a) | set(a for a, _, _, ok, _ in OWN.get(pub, []) if a)
        return sorted(x - NOPERM)
    # two readings of the same policies: "sim" = IAM policy simulator, resource "*" (allowed on every resource);
    # "act" = action-level reading of the documents (allowed on at least one resource, conditions ignored)
    DEC = collections.defaultdict(dict)
    for p in roles:
        acts = acts_of(p)
        if src[p]: DEC["sim"][p] = sim.ask(src[p], RAW_OF[p], acts); DEC["act"][p] = sim.ask_action(src[p], RAW_OF[p], acts)
        if src[p] == "now" and sim.in_snapshot(RAW_OF[p]): DEC["sim_snap"][p] = sim.ask("snap", RAW_OF[p], acts); DEC["act_snap"][p] = sim.ask_action("snap", RAW_OF[p], acts)
    for p, q in PROXY.items():
        if p in roles and not src[p]: DEC["sim_proxy"][p] = sim.ask("now", RAW_OF[q], acts_of(p)); DEC["act_proxy"][p] = sim.ask_action("now", RAW_OF[q], acts_of(p))
    sim.save()
    READ = ("sim", "act", "sim_proxy", "act_proxy", "sim_snap", "act_snap")

    def table_of(pub, rd):
        base = rd.split("_")[0]
        if rd.endswith("_proxy"): return DEC[base].get(pub) or DEC[rd].get(pub)
        if rd.endswith("_snap"): return DEC[rd].get(pub) or DEC[base].get(pub)
        return DEC[base].get(pub)

    def decide(pub, act, rd):
        t = table_of(pub, rd)
        if t is None: return "unknown"
        if act is None: return "unmapped"
        if act in NOPERM: return "allowed"
        return "allowed" if t[act]["decision"] == "allowed" else "denied"
    # consistency: an action the simulator allows on "*" must be allowed at the action level
    incons = sorted({(p, a) for p in DEC["sim"] for a, r in DEC["sim"][p].items() if r["decision"] == "allowed" and DEC["act"][p][a]["decision"] != "allowed"})

    # -- per scenario
    own_names = collections.defaultdict(set)   # eventNames the identity itself issued over train + test (any outcome)
    for v_, lst in OWN.items():
        for _, n, *_ in lst: own_names[v_].add(n)
    keys = sorted(S, key=lambda k: (SETS.index(k.split("|")[0]), grp(k), k)); per = {}
    for k in keys:
        s = S[k]; v = s["victim"]; r = {"victim": v, "group": grp(k), "in_vocab": inv[k], "events": len(s["acts"]), "masks": {}, "counts": {}, "not_allowed": {}, "alt_changes": {}}
        for rd in READ:
            d = [decide(v, x, rd) for x in s["acts"]]; r["masks"][rd] = [x == "allowed" for x in d]; r["counts"][rd] = dict(collections.Counter(d))
            if rd in ("sim", "act"):
                r["not_allowed"][rd] = dict(collections.Counter(x for x, dd in zip(s["acts"], d) if dd == "denied").most_common())
                r.setdefault("decision_by_error", {})[rd] = dict(collections.Counter(f"{dd}|{errc(e[2])}" for dd, e in zip(d, I["scenarios"][k]["events"])))
                r.setdefault("allowed_unused", {})[rd] = sum(1 for dd, n in zip(d, s["names"]) if dd == "allowed" and n not in own_names[v])
                r["alt_changes"][rd] = sum(1 for al, dd in zip(s["alt"], d) if al and decide(v, al, rd) != dd)
        r["policy_known"] = src.get(v) is not None; per[k] = r

    def pooled(sel, rd):
        ks = [k for k in keys if sel(k) and (per[k]["policy_known"] or rd.endswith("_proxy"))]
        n = sum(per[k]["events"] for k in ks); al = sum(sum(per[k]["masks"][rd]) for k in ks)
        return {"scenarios": len(ks), "events": n, "allowed_events": al, "share_events_allowed": al / n if n else None,
                "mean_share_over_scenarios": float(np.mean([sum(per[k]["masks"][rd]) / per[k]["events"] for k in ks])) if ks else None,
                "scenarios_all_allowed": sum(1 for k in ks if sum(per[k]["masks"][rd]) == per[k]["events"]), "scenarios_none_allowed": sum(1 for k in ks if sum(per[k]["masks"][rd]) == 0)}
    POOL = {g: {rd: pooled(lambda k, g=g: g == "all" or grp(k) == g, rd) for rd in READ} for g in ("within", "outside", "all")}
    for g in POOL:   # decision x corpus error code of the event, policy-known scenarios
        for rd in ("sim", "act"):
            c = collections.Counter()
            for k in keys:
                if per[k]["policy_known"] and (g == "all" or grp(k) == g): c.update(per[k]["decision_by_error"][rd])
            POOL[g][rd]["decision_by_error_code"] = dict(sorted(c.items()))
            POOL[g][rd]["allowed_and_never_issued_by_victim"] = sum(per[k]["allowed_unused"][rd] for k in keys if per[k]["policy_known"] and (g == "all" or grp(k) == g))
    snap_changes = {rd: sum(1 for k in keys if per[k]["policy_known"] for x, y in zip(per[k]["masks"][rd], per[k]["masks"][rd + "_snap"]) if x != y) for rd in ("sim", "act")}

    # -- T1 and own-trace check
    T1R = {}
    for v, lst in T1.items():
        own_src = collections.defaultdict(set)
        for _, n, s_, ok, c in OWN[v]: own_src[n].add(s_)
        xs = [x for _, x in lst]; cross = [x[1] not in own_src[x[0]] for x in xs]; r = {"events": len(lst), "policy_known": src.get(v) is not None}
        for rd in ("sim", "act", "sim_proxy", "act_proxy"):
            d = [decide(v, act, rd) for act, _ in lst]
            r[rd] = {"allowed": sum(x == "allowed" for x in d), "unknown": sum(x == "unknown" for x in d), "unmapped": sum(x == "unmapped" for x in d),
                     "share_allowed": None if all(x == "unknown" for x in d) else sum(x == "allowed" for x in d) / len(d),
                     "allowed_among_other_service": sum(1 for x, cr in zip(d, cross) if cr and x == "allowed"),
                     "not_allowed": dict(collections.Counter(act for (act, _), x in zip(lst, d) if x == "denied").most_common())}
        r["other_service_same_name"] = sum(cross); r["other_service_examples"] = dict(collections.Counter(f"{x[1].split('.')[0]} {x[0]}" for x, cr in zip(xs, cross) if cr).most_common(5))
        T1R[v] = r
    def t1pool(rd):
        vs = [v for v in T1R if T1R[v][rd]["share_allowed"] is not None]; n = sum(T1R[v]["events"] for v in vs); al = sum(T1R[v][rd]["allowed"] for v in vs)
        return {"identities": len(vs), "events": n, "allowed_events": al, "share_events_allowed": al / n if n else None,
                "mean_share_over_identities": float(np.mean([T1R[v][rd]["share_allowed"] for v in vs])) if vs else None}
    T1P = {rd: t1pool(rd) for rd in ("sim", "act", "sim_proxy", "act_proxy")}
    T1P["identities"] = len(T1R); T1P["other_service_same_name_events"] = sum(T1R[v]["other_service_same_name"] for v in T1R); T1P["events_total"] = sum(T1R[v]["events"] for v in T1R)
    OWNR = {}
    for v, lst in OWN.items():
        if not lst: continue
        okl = [(act, c) for act, n, s_, ok, c in lst if ok]; tot = sum(c for _, c in okl); r = {"successful_events": tot}
        for rd in (("sim", "act") if src.get(v) else ("sim_proxy", "act_proxy") if v in DEC["sim_proxy"] else ()):
            den = collections.Counter(); al = um = 0
            for act, c in okl:
                x = decide(v, act, rd)
                if x == "allowed": al += c
                elif x == "unmapped": um += c
                else: den[act] += c
            r[rd] = {"share_allowed": al / tot if tot else None, "unmapped_events": um, "not_allowed": dict(den.most_common(8))}
        if len(r) > 1: OWNR[v] = r

    # -- Table III at b = 1
    info = {}
    for s, d in dump.items():
        tt = d["tt"]; n = len(tt); h = n // 2; info[s] = (n, max((tt[h - 1] - tt[0]) / 86400.0, 1e-9))
    vic = {}; th_amb = {}
    for s, d in dump.items():
        n, cd = info[s]; h = n // 2; k_ = int(np.floor(B / 3.0 * cd)); th_amb[s] = {g: thr(d["sc"][g][:h], k_) for g in GROUPS}
        for (st, sid) in d["atk"]: vic[f"{st}|{sid}"] = s
    man = json.loads((CONT / "manifest.json").read_text()); base = collections.defaultdict(dict)   # base[lab][key] = list over seeds of (th, trials)
    for meth, lab in LAB.items():
        for sd in SEEDS:
            blocks = collections.defaultdict(dict)
            for r in json.load(open(CONT / f"{meth}_seed{sd}_cont.json")): blocks[r["scenario_id"]][r["seed"]] = RAW(r)
            cont = {}
            for sid, bl in blocks.items():
                x = np.concatenate([np.asarray(bl[i], float) for i in sorted(bl)])
                if len(x) == man[sid]["n_use"]: cont[man[sid]["short"]] = x
            for st in SETS:
                tr = collections.defaultdict(dict)
                for r in json.load(open(WR / "base" / (f"{meth}_seed{sd}_{st}" + ("_with_raw" if meth == "tpp3s" and st == "v5" else "") + ".json"))): tr[r["scenario_id"]][r["seed"]] = np.asarray(RAW(r), float)
                for sid, bl in tr.items():
                    key = f"{st}|{sid}"; s = vic.get(key)
                    if s is None or s not in cont: continue
                    n, cd = info[s]; th = thr(cont[s][: n // 2], int(np.floor(B * cd))); lst = [bl[i] for i in sorted(bl)]
                    if any(len(x) != per[key]["events"] for x in lst): raise RuntimeError(f"{lab} seed {sd} {key}: per-event scores do not align with the attack events")
                    base[lab].setdefault(key, []).append((th, lst))
    RULES = {"Ambit": None, "FS any slot": GROUPS, "FS action group": ("act",)}

    def hits(meth, key):
        """-> list of (seed index, boolean alert array per attack event) over trials (and seeds for the baselines)"""
        if meth in RULES:
            d = dump[vic[key]]; st, sid = key.split("|"); gs = GROUPS if RULES[meth] is None else RULES[meth]
            return [(0, np.any([t[g] > (th_amb[vic[key]][g] if RULES[meth] is None else 0.0) for g in gs], 0)) for t in d["atk"][(st, sid)] if len(t["act"])]
        return [(j, a > th) for j, (th, lst) in enumerate(base[meth].get(key, [])) for a in lst if len(a)]

    def table(rd, ks):
        """mean over scenarios of the share of selected attack events that alert (over trials, then seeds); first-event and
        within-three shares over (seed,) trial on the first selected events; scenarios without a selected event are left out"""
        res = {}
        for meth in list(RULES) + list(LAB.values()):
            det, f1, f3_, used = [], [], [], []
            for k in ks:
                idx = np.flatnonzero(per[k]["masks"][rd]) if rd else np.arange(per[k]["events"])
                hs = hits(meth, k) if len(idx) else []
                if not hs: continue
                by = collections.defaultdict(list)
                for j, h in hs: by[j].append(h)
                det.append(float(np.mean([np.mean([h[idx].mean() for h in v]) for v in by.values()])))
                f1.append(float(np.mean([h[idx[0]] for _, h in hs]))); f3_.append(float(np.mean([h[idx[:3]].any() for _, h in hs]))); used.append(k)
            res[meth] = {"detection": float(np.mean(det)) if det else None, "first_event": float(np.mean(f1)) if f1 else None,
                         "within_three": float(np.mean(f3_)) if f3_ else None, "scenarios": len(used)}
        return res
    known = [k for k in keys if per[k]["policy_known"]]
    ROWS = {"all events, 38 scenarios (reproduction)": (None, keys), f"all events, {len(known)} policy-known scenarios": (None, known),
            "allowed events, simulator resource * (policy-known)": ("sim", known), "allowed events, action-level (policy-known)": ("act", known),
            "allowed events, simulator, proxy for analytics-lambda-role": ("sim_proxy", keys), "allowed events, action-level, proxy for analytics-lambda-role": ("act_proxy", keys)}
    if snap_changes["sim"]: ROWS["allowed events, simulator, trace-end policies"] = ("sim_snap", known)
    if snap_changes["act"]: ROWS["allowed events, action-level, trace-end policies"] = ("act_snap", known)
    TAB = {g: {lab: table(rd, [k for k in ks if g == "all" or grp(k) == g]) for lab, (rd, ks) in ROWS.items()} for g in ("all", "within", "outside")}
    for k in keys: per[k]["ambit_detection"] = {lab: table(rd, [k])["Ambit"]["detection"] for lab, rd in (("all", None), ("sim", "sim"), ("act", "act"))}

    # -- reproduction check against the stored results
    bud = json.loads((LDR / "budget_summary.json").read_text()); fe = json.loads((LDR / "first_event.json").read_text()); fs = json.loads((LDR / "firstseen_rules.json").read_text())
    R = TAB["all"]["all events, 38 scenarios (reproduction)"]
    repro = {"Ambit detection": (R["Ambit"]["detection"], bud["1.0|all"]["Ours"]), "Ambit first": (R["Ambit"]["first_event"], fe["Ambit|1.0"][0]),
             "Ambit within3": (R["Ambit"]["within_three"], fe["Ambit|1.0"][1]), "FS any detection": (R["FS any slot"]["detection"], fs["first-seen any slot"]["all"]),
             "FS any first": (R["FS any slot"]["first_event"], fs["first-seen any slot"]["first"]), "FS any within3": (R["FS any slot"]["within_three"], fs["first-seen any slot"]["within3"]),
             "FS act detection": (R["FS action group"]["detection"], fs["first-seen action group"]["all"])}
    for lab in LAB.values():
        repro[f"{lab} detection"] = (R[lab]["detection"], bud["1.0|all"][lab]); repro[f"{lab} first"] = (R[lab]["first_event"], fe[f"{lab}|1.0"][0]); repro[f"{lab} within3"] = (R[lab]["within_three"], fe[f"{lab}|1.0"][1])
    for g, lab in (("within-range", "within"), ("out-of-range", "outside")):
        for m, mm in (("Ours", "Ambit"), ("AIRTAG", "AIRTAG"), ("DeepCASE", "DeepCASE"), ("TPP-3S", "TPP-3S")):
            repro[f"{mm} detection {lab}"] = (TAB[lab]["all events, 38 scenarios (reproduction)"][mm]["detection"], bud[f"1.0|{g}"][m])
    ok = all(abs(x - b) < 1e-9 for x, b in repro.values())

    ver = next((p.name[len("policy_sentry-"):-len(".dist-info")] for p in CATALOG.parents[3].glob("policy_sentry-*.dist-info")), "?")
    meta = {"date": str(date.today()), "budget": B, "catalog": f"policy_sentry {ver} iam-definition.json (schema {cat.get('policy_sentry_schema_version')})",
            "policy_source": {p: (src[p].split(":")[0] if src[p] else ("none; proxy " + PROXY[p] if p in PROXY else "none")) for p in roles},
            "aws_calls_this_run": sim.calls, "inputs_built": I["built"], "input_checks": I["checks"], "reproduction_ok": ok,
            "sim_allowed_but_action_level_not": [list(x) for x in incons], "snapshot_changes_events": snap_changes,
            "scp": sorted({str(r.get("orgs_allowed")) for t in DEC["sim"].values() for r in t.values()}),
            "readings": {"sim": "IAM policy simulator, resource *, no context: allowed on every resource", "act": "action-level reading of the same documents: some Allow statement covers the action (Resource, NotResource, Condition ignored), no unconditional Deny on Resource * covers it",
                         "_proxy": "analytics-lambda-role (deleted, no document found) read with the policy of coldstart-lambda-role", "_snap": "role documents of the IAM snapshot of trace-end (end of the trace) instead of today's"}}
    js = {"meta": meta, "pooled_scenarios": POOL, "per_scenario": {pk(k): {x: y for x, y in v.items() if x != "masks"} for k, v in per.items()},
          "table_vi_b1": TAB, "reproduction": repro, "t1_pooled": T1P, "t1_per_identity": T1R, "own_trace_check": OWNR,
          "unmapped": [{"context": c, "eventName": n, "eventSource": s, "reason": r, "events": m} for (c, n, s, r), m in unm.items()],
          "mapping_rules": [{"context": c, "source_of_eventSource": h, "rule": r, "events": m} for (c, h, r), m in rules.items()],
          "shared_name_events": [{"context": c, "eventName": n, "events": m} for (c, n), m in amb.items()]}
    (OUT / "policy_check.json").write_text(json.dumps(js, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    write_md(js, keys, per)
    print(f"reproduction ok: {ok}; AWS calls this run: {sim.calls}; sim-allowed but action-level not: {len(incons)}; snapshot changes {snap_changes}")
    for k, (x, b) in repro.items():
        if abs(x - b) >= 1e-9: print(f"  MISMATCH {k}: {x} stored {b}")


def f3(x): return "--" if x is None else f"{x:.3f}"


def write_md(js, keys, per):
    m = js["meta"]; P = js["pooled_scenarios"]; RD = {"sim": "simulator, resource *", "act": "action-level", "sim_proxy": "simulator, proxy for analytics-lambda-role",
                                                      "act_proxy": "action-level, proxy for analytics-lambda-role", "sim_snap": "simulator, trace-end policies", "act_snap": "action-level, trace-end policies"}
    L = [f"# Attack events against the victim's permission policy ({m['date']})", "",
         "Produced by policy_check.py. Identity-based policies only. Two readings of the same documents: **simulator** = IAM policy simulator with resource \"*\" and no context "
         "(an action counts as allowed only if allowed on every resource; statements scoped to resource ARNs come out as implicitDeny), and **action-level** = some Allow statement covers the action "
         "(Resource, NotResource and Condition ignored; an unconditional Deny on Resource \"*\" overrides). Neither models resource-based policies (KMS key policies and grants, bucket policies), "
         "session policies, or the target of the event. SCPs: the simulator reported AllowedByOrganizations = " + ", ".join(m["scp"]) + f". Budget b = {m['budget']:g} alert per identity-day; thresholds "
         f"as aggregate_budget.py / first_event.py / firstseen_rules.py. Reproduction of the stored all-event numbers: {m['reproduction_ok']}. "
         f"Actions the simulator allows but the action-level reading does not: {len(m['sim_allowed_but_action_level_not'])}. Event decisions that differ between today's policies and the trace-end snapshot: {m['snapshot_changes_events']}.", "",
         "Policy source: " + ", ".join(f"{p}: {s}" for p, s in sorted(m["policy_source"].items())) + " (now = the role today, simulate-principal-policy; snap = the role's documents in the "
         "IAM snapshot of trace-end, simulate-custom-policy; awsmanaged = the AWS managed policy of the deleted service-linked role).", "",
         "## Share of attack events the victim's policy allows (38 scenarios, events counted once per scenario)", "",
         "| scenarios | reading | scenarios | events | allowed | share of events | mean share over scenarios | scenarios all / none allowed |", "|---|---|---|---|---|---|---|---|"]
    for g in ("within", "outside", "all"):
        for rd in ("sim", "act", "sim_proxy", "act_proxy"):
            v = P[g][rd]; L.append(f"| {g} | {RD[rd]} | {v['scenarios']} | {v['events']} | {v['allowed_events']} | {f3(v['share_events_allowed'])} | {f3(v['mean_share_over_scenarios'])} | {v['scenarios_all_allowed']} / {v['scenarios_none_allowed']} |")
    L += ["", "Allowed attack events whose eventName the victim itself never issued in train + test (the unused-permission region), policy-known scenarios: " + "; ".join(
        f"{g} {RD[rd]} {P[g][rd]['allowed_and_never_issued_by_victim']} of {P[g][rd]['events']}" for g in ("within", "outside", "all") for rd in ("sim", "act"))]
    L += ["", "Decision against the error code the corpus gives the event (policy-known scenarios): " + "; ".join(
        f"{g} {RD[rd]}: " + ", ".join(f"{k_} {n}" for k_, n in P[g][rd]["decision_by_error_code"].items()) for g in ("within", "outside") for rd in ("sim", "act"))]
    L += ["", "## Per scenario", "", "| scenario | victim | in-vocab | group | events | allowed sim / act | share sim / act | Ambit detection all / sim-allowed / act-allowed | not allowed, simulator (IAM action: events; * = allowed at action level) |", "|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        r = per[k]; c = r["counts"]; na = r["not_allowed"]["sim"]; aa = set(r["not_allowed"]["act"])
        da = ", ".join(f"{a}{'' if a in aa else '*'}: {n}" for a, n in list(na.items())[:6]) + (" ..." if len(na) > 6 else "")
        if not r["policy_known"]:
            sp = c["sim_proxy"].get("allowed", 0); ap = c["act_proxy"].get("allowed", 0)
            L.append(f"| {pk(k).replace('|', ':')} | {r['victim']} | {r['in_vocab']:.2f} | {r['group']} | {r['events']} | policy unknown (proxy {sp} / {ap}) | -- | {f3(r['ambit_detection']['all'])} / -- / -- | -- |"); continue
        L.append(f"| {pk(k).replace('|', ':')} | {r['victim']} | {r['in_vocab']:.2f} | {r['group']} | {r['events']} | {c['sim'].get('allowed', 0)} / {c['act'].get('allowed', 0)} | "
                 f"{f3(c['sim'].get('allowed', 0) / r['events'])} / {f3(c['act'].get('allowed', 0) / r['events'])} | {f3(r['ambit_detection']['all'])} / {f3(r['ambit_detection']['sim'])} / {f3(r['ambit_detection']['act'])} | {da} |")
    L += ["", "## Table VI quantities at b = 1 (detection; first event; within the first three, on the first selected events)", ""]
    for g, T in js["table_vi_b1"].items():
        meths = list(next(iter(T.values())).keys())
        L += [f"### {g} scenarios", "", "| events | " + " | ".join(meths) + " |", "|---|" + "---|" * len(meths)]
        for lab, row in T.items():
            n = max(v["scenarios"] for v in row.values())
            L.append(f"| {lab} (n={n}) | " + " | ".join(f3(v["detection"]) + (f"; {f3(v['first_event'])}; {f3(v['within_three'])}" if v["first_event"] is not None else "") + (f" [n={v['scenarios']}]" if v["scenarios"] != n else "") for v in row.values()) + " |")
        L.append("")
    t = js["t1_pooled"]; L += ["## Foreign-target set (RQ2, rebuilt as ladder_online4.py lines 45-58)", "",
        f"{t['identities']} identities, {t['events_total']} events. Simulator: {t['sim']['allowed_events']} of {t['sim']['events']} allowed ({f3(t['sim']['share_events_allowed'])}), mean over {t['sim']['identities']} identities {f3(t['sim']['mean_share_over_identities'])}. "
        f"Action-level: {t['act']['allowed_events']} of {t['act']['events']} ({f3(t['act']['share_events_allowed'])}), mean {f3(t['act']['mean_share_over_identities'])}. "
        f"With the proxy for analytics-lambda-role: simulator {f3(t['sim_proxy']['share_events_allowed'])}, action-level {f3(t['act_proxy']['share_events_allowed'])} over {t['act_proxy']['events']} events. "
        f"{t['other_service_same_name_events']} T1 events share the eventName of an action the victim issues but come from a service the victim never calls under that name (T1 matches on eventName only).", "",
        "| victim | events | allowed sim / act | share sim / act | events of another service with the same name (allowed sim / act) | not allowed, action-level |", "|---|---|---|---|---|---|"]
    for v, r in sorted(js["t1_per_identity"].items()):
        s, a = r["sim"], r["act"]
        if not r["policy_known"]: al = f"unknown (proxy {r['sim_proxy']['allowed']} / {r['act_proxy']['allowed']})"; sh = f"-- (proxy {f3(r['sim_proxy']['share_allowed'])} / {f3(r['act_proxy']['share_allowed'])})"
        else: al = f"{s['allowed']} / {a['allowed']}"; sh = f"{f3(s['share_allowed'])} / {f3(a['share_allowed'])}"
        L.append(f"| {v} | {r['events']} | {al} | {sh} | {r['other_service_same_name']} ({s['allowed_among_other_service']} / {a['allowed_among_other_service']}) {', '.join(r['other_service_examples'])} | {', '.join(f'{x}: {n}' for x, n in a['not_allowed'].items())} |")
    L += ["", "## Own-trace check: share of each identity's own successful events (train + test) that each reading allows", "", "| identity | successful events | simulator | action-level | not allowed, action-level (events) |", "|---|---|---|---|---|"]
    for v, r in sorted(js["own_trace_check"].items()):
        s = r.get("sim") or r.get("sim_proxy"); a = r.get("act") or r.get("act_proxy")
        L.append(f"| {v}{' (proxy policy)' if 'sim_proxy' in r else ''} | {r['successful_events']} | {f3(s['share_allowed'])} | {f3(a['share_allowed'])} | {', '.join(f'{x}: {n}' for x, n in a['not_allowed'].items())} |")
    L += ["", "## Events not mapped to an IAM action", ""] + ([f"- {u['context']}: {u['eventSource']} {u['eventName']} ({u['reason']}): {u['events']} events" for u in js["unmapped"]] or ["- none"])
    L += ["", "## Mapping rules applied (events; scenario events counted once per scenario)", ""] + [f"- {r['context']}: {r['source_of_eventSource']}, {r['rule']}: {r['events']}" for r in sorted(js["mapping_rules"], key=lambda r: (r["context"], -r["events"]))]
    L += ["", "Scenario events whose eventName two services share (eventSource taken from SRC; events whose decision changes under the other service, sim / act: "
          f"{sum(per[k]['alt_changes']['sim'] for k in keys)} / {sum(per[k]['alt_changes']['act'] for k in keys)}): " + ", ".join(f"{s['eventName']} {s['events']}" for s in js["shared_name_events"])]
    (OUT / "policy_check.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__": main()
