"""synthesize_cohort_sweep.py: per-NHI cohort-foreign sweep.

Injects one standardized attack into every NHI as the victim, so that only the victim identity varies across
scenarios. The attack is the one built by chain_v7_cohort_xident of synthesize_attacks_v7.py with n_keep=6: the six
IAM and secrets reconnaissance actions that only cohort-0 NHIs issue (GetServiceLastAccessedDetails, ListAccessKeys,
GetPolicy, GetRole, ListSecrets, DescribeSecret).

For the cohort-0 administrator victims (admin-sso-role, secaudit-role-b, secaudit-role) these actions are in the
NHI's repertoire. The per-scenario diagnostics in_train_count and cohort_id identify these cases.

Timing is KDE-skipped: every victim's burst has uniform 3-minute spacing.

Output: data/synthesized_cohort_sweep.json, same schema as synthesized_attacks_v7.json.
"""
from __future__ import annotations
import glob
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from synthesize_attacks_v5 import (  # type: ignore
    load_splits, load_monthly, load_payload_pool, load_train_pool,
    safe_short, random_insertion_t, finalize_scenario, _print_scen_line,
    KDE_RENATURALIZE_SKIP, ROOT,
)
from synthesize_attacks_v7 import chain_v7_cohort_xident, COHORT0_IAM_ACTIONS

OUT = ROOT / "data" / "synthesized_cohort_sweep.json"
DATA_DIR = ROOT / "output" / "sub_nhi_check" / "all_nhi_v2"
N_KEEP = 6  # use ALL cohort-0 IAM/secrets actions → identical attack per victim


def all_nhi_shorts() -> list[str]:
    fs = glob.glob(str(DATA_DIR / "events_train_*.jsonl"))
    return sorted({os.path.basename(f)[len("events_train_"):-len(".jsonl")] for f in fs})


def build_pk_map(splits: dict) -> dict[str, str]:
    return {safe_short(pk): pk for pk in splits}


def main():
    splits = load_splits()
    monthly = load_monthly()
    load_payload_pool()
    rng = random.Random(42)

    pk_map = build_pk_map(splits)
    shorts = all_nhi_shorts()
    print(f"  {len(shorts)} NHI event streams found")

    scenarios_out: list[dict] = []
    skipped: list[tuple[str, str]] = []
    for short in shorts:
        pk = pk_map.get(short)
        if pk is None:
            skipped.append((short, "no PK in per_nhi_splits"))
            print(f"  SKIP {short}: no PK")
            continue
        scen_id = f"COHSWEEP-{short}"
        # uniform timing: skip KDE renaturalize so every victim's attack burst
        # has identical 3-min spacing.
        KDE_RENATURALIZE_SKIP.add(scen_id)
        pool = load_train_pool(pk, monthly, splits)
        insertion_t = random_insertion_t(pk, rng)
        cover, attack = chain_v7_cohort_xident(pk, pool, rng, insertion_t,
                                               all_pools=None, n_keep=N_KEEP)
        scen = finalize_scenario(
            scen_id, pk, "OR",
            "Cohort cross-identity IAM/secrets recon (standardized sweep)",
            "T1087.004+T1552", cover, attack, insertion_t, "A",
            pool=pool, rng=rng)
        scen["scenario_class"] = "A"
        scen["sweep_role"] = "cohort_foreign_probe"
        scenarios_out.append(scen)
        _print_scen_line("A", scen)

    out = {
        "version": "cohort_sweep.v1",
        "source": (
            "Per-NHI cohort-foreign sweep. ONE "
            "standardized attack (chain_v7_cohort_xident, n_keep=6 = all 6 "
            "cohort-0 IAM/secrets actions) injected into every NHI as victim; "
            "only the victim identity varies. KDE-skipped (uniform 3-min burst). "
            "Diagnostics in_train_count + cohort_id identify cohort-0 "
            "admins (attack in-repertoire)."
        ),
        "attack_actions": COHORT0_IAM_ACTIONS,
        "n_keep": N_KEEP,
        "kde_renaturalize_skipped": sorted(s for s in KDE_RENATURALIZE_SKIP
                                           if s.startswith("COHSWEEP")),
        "skipped": skipped,
        "scenarios": scenarios_out,
    }
    OUT.write_text(json.dumps(out, indent=2))
    print(f"\nwrote {OUT}  ({len(scenarios_out)} scenarios, {len(skipped)} skipped)")


if __name__ == "__main__":
    main()
