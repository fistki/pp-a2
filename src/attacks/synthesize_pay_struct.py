"""PAY-class structural variant: foreign account and instance identifiers under the NHI's own legitimate parameter
keys, with no novel keys and no attacker-marker strings.

The attack is the NHI's own top actions at normal cadence (KDE renaturalization), with the NHI's own real resource
and request parameters, in which every embedded account or instance-family identifier is rewritten to a foreign
value of the same format. No keys are added, no marker strings are used and no value type changes.

The rewritten identifier patterns are those that AIRTAG's normalize_text (csgad_baseline/baselines/airtag/serialize.py)
collapses to sentinels before tokenization (a 12-digit account to <ACCT>, i-/vol-/subnet-/snap-/ami- identifiers to
<INSTANCE>, <VOLUME> and so on), so AIRTAG serializes a rewritten event like the original one. The set was built
after AIRTAG scored 1.000 on an earlier payload prototype that used novel keys and marker strings.

Targets are screened to those that carry such an identifier under a legitimate key.

Output: data/synthesized_attacks_pay_struct.json
Run:  python3 src/attacks/synthesize_pay_struct.py
"""
from __future__ import annotations
import json
import random
import re
import sys
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from synthesize_attacks_v5 import (  # type: ignore
    load_splits, load_monthly, load_train_pool, load_payload_pool,
    sample_payload, safe_short, generate_cover_events, sample_rinstance,
    make_event, random_insertion_t, finalize_scenario, ROOT,
)

# NHI-own events (the clean base distribution: everything except the rewritten
# account/instance identifier is in-distribution for THIS NHI).
ALLNHI = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"


def load_nhi_own_payloads(short: str) -> dict:
    """{action: [(rinstance, payload), ...]} from the NHI's own train events."""
    fp = ALLNHI / f"events_train_{short}.jsonl"
    by_action: dict[str, list] = {}
    if not fp.exists():
        return by_action
    for line in fp.open():
        e = json.loads(line)
        a = e.get("a") or ""
        rp = e.get("rp") or {}
        if not rp:
            continue
        by_action.setdefault(a, []).append((e.get("r") or "", rp))
    return by_action

NHI = "arn:aws:iam::000000000524:role/{}"
SLR = "arn:aws:iam::000000000524:role/aws-service-role/{}"
CANDIDATES = [
    ("PAYS-analytics",     NHI.format("analytics-lambda-role"), 20,
     "Decrypt FunctionArn acct (card=1)"),
    ("PAYS-ecstaskexec",  NHI.format("ecs-task-exec-role"), 20,
     "registryId pure acct (card=1)"),
    ("PAYS-secaudit", NHI.format("secaudit-role"), 20,
     "instanceId i- (card=1)"),
    ("PAYS-devopsguru",   SLR.format("devops-guru.amazonaws.com/service-role-devopsguru"), 20,
     "[screen] expect NO rewritable id -> dropped"),
    ("PAYS-admin",        NHI.format("admin-sso-role"), 20,
     "[backup] admin role"),
    ("PAYS-cloudtrail",   "arn:aws:iam::000000000524:role/service-role/"
                          "logproc-lambda-role", 20,
     "[backup] processor"),
]

EXT_ACCOUNTS = ["000000000557", "000000000307", "111122223333"]
NHI_ACCOUNT = "000000000524"

# AIRTAG normalize_text identifier patterns (csgad_baseline/baselines/airtag/serialize.py)
_RE_UUID     = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                          r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
_RE_INSTANCE = re.compile(r"\bi-[0-9a-fA-F]{8,17}\b")
_RE_VOLUME   = re.compile(r"\bvol-[0-9a-fA-F]{8,17}\b")
_RE_SUBNET   = re.compile(r"\bsubnet-[0-9a-fA-F]{8,17}\b")
_RE_SNAPSHOT = re.compile(r"\bsnap-[0-9a-fA-F]{8,17}\b")
_RE_AMI      = re.compile(r"\bami-[0-9a-fA-F]{8,17}\b")
_RE_ACCT     = re.compile(r"\b\d{12}\b")
# A base-payload string carries a rewritable (AIRTAG-normalized) identifier?
_HAS_ID = re.compile(
    r"(\b\d{12}\b)|(\bi-[0-9a-fA-F]{8,17}\b)|(\bvol-[0-9a-fA-F]{8,17}\b)"
    r"|(\bsubnet-[0-9a-fA-F]{8,17}\b)|(\bsnap-[0-9a-fA-F]{8,17}\b)"
    r"|(\bami-[0-9a-fA-F]{8,17}\b)")


def _hexs(n: int, rng: random.Random) -> str:
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def _rewrite_str(s: str, rng: random.Random) -> str:
    """Rewrite each AIRTAG-normalized identifier to a foreign value of the SAME
    format (same regex domain AIRTAG collapses to a sentinel)."""
    s = _RE_INSTANCE.sub(lambda m: "i-ff" + _hexs(len(m.group(0)) - 4, rng), s)
    s = _RE_VOLUME.sub(lambda m: "vol-ff" + _hexs(len(m.group(0)) - 6, rng), s)
    s = _RE_SUBNET.sub(lambda m: "subnet-ff" + _hexs(len(m.group(0)) - 9, rng), s)
    s = _RE_SNAPSHOT.sub(lambda m: "snap-ff" + _hexs(len(m.group(0)) - 7, rng), s)
    s = _RE_AMI.sub(lambda m: "ami-ff" + _hexs(len(m.group(0)) - 6, rng), s)
    s = _RE_ACCT.sub(lambda m: rng.choice(EXT_ACCOUNTS), s)
    return s


def _rewrite_value(v, rng: random.Random):
    if isinstance(v, str):
        return _rewrite_str(v, rng)
    if isinstance(v, list):
        return [_rewrite_value(x, rng) for x in v]
    if isinstance(v, dict):
        return {k: _rewrite_value(x, rng) for k, x in v.items()}
    return v  # int/float/bool/None: unchanged (no type/structure change)


def upgrade_payload_structural(base: dict, rng: random.Random) -> dict:
    """Foreign account/instance identifiers under the SAME legitimate keys.
    No keys added, no marker strings, no value-type changes."""
    return {k: _rewrite_value(v, rng) for k, v in base.items()}


def _own_action_freq(own: dict) -> dict:
    """Per-action count, restricted to actions whose OWN payloads carry a
    rewritable (AIRTAG-normalized) identifier."""
    freq = {}
    for a, lst in own.items():
        if any(_HAS_ID.search(json.dumps(rp)) for _, rp in lst[:500]):
            freq[a] = len(lst)
    return freq


def chain_pay_struct(target_pk, pool, rng, insertion_t, n_attack):
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                  insertion_t - timedelta(hours=12),
                                  duration_days=0.5, n_events_target=80)
    # base = the NHI's OWN (rinstance, payload) pairs -> everything except the
    # rewritten account/instance id is in-distribution for THIS NHI.
    own = load_nhi_own_payloads(short)
    freq = _own_action_freq(own)
    if not freq:
        return cover, [], "?"
    acts = sorted(freq.items(), key=lambda x: -x[1])[:8]
    actions = [a for a, _ in acts]
    weights = [float(c) for _, c in acts]
    dominant_action = actions[0]
    events = []
    t = insertion_t
    for _ in range(n_attack):
        a = rng.choices(actions, weights=weights, k=1)[0]
        r_real, base = rng.choice(own[a])          # NHI's own real (r, rp) pair
        # r stays the real in-vocab value; only the payload carries the
        # foreign identifier.
        events.append(make_event(a, r_real, t, "attack_burst", True,
                                 mitre_id="T1078.004", eventSource="",
                                 payload=upgrade_payload_structural(dict(base), rng)))
        t += timedelta(seconds=5.0)   # placeholder; KDE renaturalize -> normal IET
    return cover, events, dominant_action


def main():
    load_splits(); monthly = load_monthly()
    rng = random.Random(42)
    payload_pool = load_payload_pool()
    splits = load_splits()
    scenarios = []
    for sid, pk, n_attack, note in CANDIDATES:
        short = safe_short(pk)
        pool = load_train_pool(pk, monthly, splits)
        if not pool:
            print(f"{sid:<20} SKIP (no train pool for {short})"); continue
        it = random_insertion_t(pk, rng)
        cover, attack, target_action = chain_pay_struct(pk, pool, rng, it, n_attack)
        if not attack:
            print(f"{sid:<20} SKIP (no action carries a rewritable identifier "
                  f"-> AIRTAG-blind attack not constructible)"); continue
        scen = finalize_scenario(sid, pk, "WR",
                                 "cross-account foreign identifiers under legitimate keys "
                                 "(structural, no novel keys)",
                                 "T1078.004", cover, attack, it, "PAYLOAD",
                                 pool=pool, rng=rng)
        scen["scenario_class"] = "PAYLOAD"
        scen["design_note"] = note
        scen["payload_target_action"] = target_action
        scenarios.append(scen)
        print(f"{sid:<20} action={target_action:<26} n_attack={scen.get('n_attack')} "
              f"({note})")
    out = {"version": "pay-struct",
           "source": "PAY structural variant: foreign account/instance identifiers "
                     "under the NHI's own legitimate keys (no novel keys/markers); "
                     "isolates the AIRTAG-normalization blind spot",
           "scenarios": scenarios}
    p = ROOT / "data" / "synthesized_attacks_pay_struct.json"
    p.write_text(json.dumps(out, indent=2))
    print(f"wrote {p}  ({len(scenarios)} scenarios)")


if __name__ == "__main__":
    main()
