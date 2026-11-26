#!/usr/bin/env python3
"""AT-3: the fixed configuration (M1, M2 unseen-only, M3 budget per identity-day, M5 absorb) run online on the flaws.cloud automation identities.
Self-contained; run isolated: python3 -I flaws_ladder.py <norm_flaws_dir> <out.json>"""
import collections, json, math, random, re, sys, zlib
from datetime import datetime
from pathlib import Path
import numpy as np
norm = Path(sys.argv[1]); outp = Path(sys.argv[2]); GROUPS = ("act", "tgt", "val"); K = 3; CAPD = 50000; SPLIT = re.compile(r"[:/]"); BUDGETS = (1.0 / 7.0, 1.0); NCHK = 20; RECAL = 1000
AUTO = ("service_", "Level6__2", "SecurityMonkey", "SecurityMokey", "SummitRouteAudit", "Cloudsploit", "config-role-us-west-2", "AWSServiceRoleForSupport", "AWSAccount_null", "AWSAccount_AIDAS6VXHZ3PBMIBVP1P2")
def ts(s): return datetime.fromisoformat(s[:19] + "+00:00").timestamp()
def vh(v): return zlib.crc32(json.dumps(v, sort_keys=True, default=str).encode())


def slots(e):
    a = e.get("a") or ""; r = e.get("r") or ""; er = (e.get("e") or "") or "<ok>"; rp = e.get("rp") or {}
    out = [("act", ("A",), a), ("act", ("E", a), er)]
    if r:
        c = SPLIT.split(r)
        for j in range(len(c)): out.append(("tgt", ("T", a, j), "/".join(c[: j + 1])))
    if isinstance(rp, dict):
        for j, (k, v) in enumerate(rp.items()):
            if j >= 16: break
            out.append(("val", ("V", a, k), vh(v)))
    return a, out


class Boundary:
    def __init__(self): self.N = collections.Counter(); self.Dn = collections.Counter(); self.cnt = {}; self.na = collections.Counter()
    def score(self, e):
        a, sl = slots(e); s = {g: 0.0 for g in GROUPS}
        for g, slot, ident in sl:
            N = self.N.get(slot, 0)
            if N == 0: x = -math.log(0.5 / (self.na.get(a, 0) + 1.0))
            else:
                c = self.cnt[slot]; pn = (self.Dn[slot] + 0.5) / (N + 1.0); x = -math.log(pn) if (c is None or ident not in c) else 0.0
            if x > s[g]: s[g] = x
        return s, a, sl
    def update(self, a, sl):
        self.na[a] += 1
        for g, slot, ident in sl:
            self.N[slot] += 1; c = self.cnt.get(slot, 0)
            if c is None: continue
            if c == 0: c = self.cnt[slot] = {}
            if ident not in c:
                c[ident] = 1; self.Dn[slot] += 1
                if self.Dn[slot] > CAPD and self.Dn[slot] / self.N[slot] > 0.5: self.cnt[slot] = None
            else: c[ident] += 1


def load(f):
    ev = []
    with f.open() as fh:
        for line in fh: ev.append(json.loads(line))
    ev.sort(key=lambda e: e["t"]); return ev


rng = random.Random(0); stolen = load(norm / "events_flaws.jsonl"); atk = rng.sample(stolen, 500); res = {}
for f in sorted(norm.glob("events_*.jsonl")):
    name = f.stem[len("events_"):]
    if not name.startswith(AUTO): continue
    ev = load(f); n = len(ev)
    if n < 100: continue
    tt = np.array([ts(e["t"]) for e in ev]); B = Boundary(); nz = {g: collections.deque() for g in GROUPS}; TH = {}; jstart = {}; cross = {b: [] for b in BUDGETS}; det = collections.defaultdict(list); rr = random.Random(0); chk = set(rr.sample(range(n // 5, n), min(NCHK, n - n // 5)))
    for i, e in enumerate(ev):
        if i % RECAL == 0 or (i < 20000 and i % 100 == 0):
            el = max((tt[i - 1] - tt[0]) / 86400.0, 1.0) if i > 0 else 1.0; rho = i / el
            for b in BUDGETS:
                ag = min(b / max(rho, 1e-9), 0.5) / K; nmin = int(math.ceil(1.0 / ag)); ncal = int(math.ceil(3.0 / ag))
                if i < nmin: continue
                w = min(i, ncal); jstart.setdefault(b, i); q = int(np.floor(ag * w))
                for g in GROUPS:
                    v = sorted((x for j, x in nz[g] if j >= i - w), reverse=True); TH[(g, b)] = v[q] if q < len(v) else 0.0
        s, a, sl = B.score(e)
        for b in BUDGETS:
            if b in jstart and any(s[g] > TH[(g, b)] for g in GROUPS): cross[b].append(tt[i])
        if i in chk:
            sc = [B.score(x)[0] for x in atk]
            for b in BUDGETS:
                if b in jstart: det[b].append(float(np.mean([any(x[g] > TH[(g, b)] for g in GROUPS) for x in sc])))
        for g in GROUPS:
            if s[g] > 0.0: nz[g].append((i, s[g]))
        B.update(a, sl)
    r = {"n": n, "span_days": float((tt[-1] - tt[0]) / 86400), "active_days": int(len(np.unique(tt // 86400))), "actions": len(B.na), "b": {}}
    for b in BUDGETS:
        if b not in jstart: continue
        i0 = jstart[b]; days = max((tt[-1] - tt[i0]) / 86400.0, 1e-9); c = np.array(cross[b]); inc = (1 + int(np.sum(np.diff(c) > 3600.0))) if len(c) else 0
        r["b"][str(b)] = {"start_event": i0, "days": float(days), "incidents": inc, "per30": inc / days * 30.0, "within2x": bool(inc / days * 30.0 <= 60.0 * b), "det_mean": float(np.mean(det[b])) if det[b] else None, "det_min": float(np.min(det[b])) if det[b] else None, "checkpoints": len(det[b])}
    res[name] = r
outp.write_text(json.dumps(res, indent=1)); L = [f"stolen-credential events available {len(stolen)}, sampled {len(atk)}", ""]
for b in BUDGETS:
    J = [s for s in res if str(b) in res[s]["b"]]; L += [f"## budget {b:.3f} per identity-day: judged {len(J)}/{len(res)}", "", "| identity | events (active days / span) | actions | judged from event, days | incidents (per 30d) | within 2x | real stolen-credential events detected: mean / min over checkpoints |", "|---|---|---|---|---|---|---|"]
    for s in sorted(res, key=lambda x: -res[x]["n"]):
        r = res[s]; d = r["b"].get(str(b))
        if d is None: L.append(f"| {s[:40]} | {r['n']} ({r['active_days']} / {r['span_days']:.0f}) | {r['actions']} | not judged | | | |"); continue
        dm = "--" if d["det_mean"] is None else f"{d['det_mean']:.2f} / {d['det_min']:.2f} ({d['checkpoints']})"; L.append(f"| {s[:40]} | {r['n']} ({r['active_days']} / {r['span_days']:.0f}) | {r['actions']} | {d['start_event']}, {d['days']:.0f} | {d['incidents']} ({d['per30']:.1f}) | {d['within2x']} | {dm} |")
    dv = [res[s]["b"][str(b)]["det_mean"] for s in J if res[s]["b"][str(b)]["det_mean"] is not None]
    L += ["", f"- within 2x budget: {sum(res[s]['b'][str(b)]['within2x'] for s in J)}/{len(J)}; detection of real stolen-credential events, mean over identities: {np.mean(dv) if dv else float('nan'):.3f} (n={len(dv)})", ""]
outp.with_suffix(".md").write_text("\n".join(L)); print("\n".join(L))
