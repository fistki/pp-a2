"""synthesize_attacks_v7.py: generates the second generation of the scenario corpus.

Output: data/synthesized_attacks_v7.json

Class A, cohort and cross-identity (sparsity gradient). Injects IAM and secrets actions that only the cohort-0
administrator NHIs perform (GetPolicy, GetRole, ListSecrets, DescribeSecret, ListAccessKeys,
GetServiceLastAccessedDetails) into NHIs outside cohort 0 that span a gradient of training volume.

Class B, rhythm (timing only). The NHI's own top actions at a changed cadence. KDE renaturalization is skipped for
these scenarios because the timing is the design.

Retained: the SC replays of published incidents, the FL replays of flaws.cloud sessions and two AX-PAYLOAD
scenarios, taken from the previous generator.

The script reads the original trace and imports the generators of the earlier corpus versions
(synthesize_attacks_v5, synthesize_attacks_v6), which are not part of this release. It is included to document how
the scenarios were built.
"""
from __future__ import annotations
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from synthesize_attacks_v5 import (  # type: ignore
    load_splits, load_monthly, load_payload_pool, load_train_pool,
    load_all_train_pools,
    safe_short, pick_top_actions, make_event, attack_step, repeated_action,
    generate_cover_events, sample_rinstance, sample_payload,
    random_insertion_t, finalize_scenario, _print_scen_line,
    KDE_RENATURALIZE_SKIP, ROOT, FLAWS_CHAINS_PATH,
    chain_fl_replay,
)
# Reuse v6's retained registries + payload-coverage chains + helpers.
from synthesize_attacks_v6 import (  # type: ignore
    sparse_cap, NHI_PK, ELIGIBLE_NHI_SHORTS, _is_eligible,
    SC_SCENARIOS_V6, FL_SCENARIOS_V6,
    chain_v6_ax_payload_anomaly, chain_v6_ax_payload_only,
)

OUT = ROOT / "data" / "synthesized_attacks_v7.json"

# ── canonical PKs not already in v6's NHI_PK ──────────────────────────────
NHI_PK_V7 = dict(NHI_PK)
NHI_PK_V7.update({
    "cloudtrail-proc": "arn:aws:iam::000000000524:role/service-role/logproc-lambda-role",
    "projx-codedeploy": "arn:aws:iam::000000000524:role/backend-codedeploy-role",
    "DevOpsGuru":      "arn:aws:iam::000000000524:role/aws-service-role/devops-guru.amazonaws.com/service-role-devopsguru",
})

# ── Class A injected action set ───────────────────────────────────────────
# Empirically cohort-0-exclusive (per-NHI action counts):
# IAM/secrets/credential enumeration — universal post-compromise recon
# (LUCR-3 / Pacu / Capital-One style). OOV to every non-cohort-0 target.
COHORT0_IAM_ACTIONS = [
    "GetServiceLastAccessedDetails",  # cohort0 count 13978
    "ListAccessKeys",                 # cohort0 896
    "GetPolicy",                      # cohort0 1276
    "GetRole",                        # cohort0 5082
    "ListSecrets",                    # cohort0 80
    "DescribeSecret",                 # cohort0 167
]


def chain_v7_cohort_xident(target_pk, pool, rng, insertion_t, all_pools=None,
                            n_keep: int = 5):
    """Class A: inject cohort-0 IAM/secrets recon into a non-cohort-0 NHI."""
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                    insertion_t - timedelta(hours=12),
                                    duration_days=0.5, n_events_target=80)
    actions = list(COHORT0_IAM_ACTIONS)
    rng.shuffle(actions)
    actions = actions[:n_keep]
    events = []
    t = insertion_t
    for a in actions:
        # OOV to target → sample_rinstance returns default + in_train=False.
        events.append(attack_step(a, t, pool, rng,
                                    phase="attack_burst",
                                    mitre_id="T1087.004"))
        t += timedelta(minutes=3 + rng.uniform(-1, 1))
    return cover, events


# ── Class B native chains (timing-only; KDE renaturalize SKIPPED) ─────────

def chain_v7_rhythm_cron(target_pk, pool, rng, insertion_t, all_pools=None):
    """B-RHYTHM-1: period violation on a strongly-periodic (cron) NHI."""
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                    insertion_t - timedelta(hours=12),
                                    duration_days=0.5, n_events_target=60)
    top = pick_top_actions(pool, k=4)
    if not top:
        return cover, []
    events = []
    t = insertion_t
    for i in range(10):
        a = top[i % len(top)]
        events.append(attack_step(a, t, pool, rng,
                                    phase="attack_burst",
                                    mitre_id="T1078.004"))
        t += timedelta(seconds=8 + rng.uniform(-3, 6))  # ~8s
    return cover, events


def chain_v7_rhythm_pure(target_pk, pool, rng, insertion_t, all_pools=None):
    """B-RHYTHM-PURE: period violation with a SINGLE in-vocab action."""
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                    insertion_t - timedelta(hours=12),
                                    duration_days=0.5, n_events_target=60)
    top = pick_top_actions(pool, k=1)
    if not top:
        return cover, []
    a = top[0]
    events = repeated_action(a, 10, insertion_t, mean_iet_s=8.0,
                              pool=pool, rng=rng, phase="attack_burst",
                              mitre_id="T1078.004")
    return cover, events


def chain_v7_burst_stealth(target_pk, pool, rng, insertion_t, all_pools=None):
    """B-BURST-1: stealth burst, a mild rate elevation."""
    short = safe_short(target_pk)
    cover = generate_cover_events(target_pk, short, pool, rng,
                                    insertion_t - timedelta(hours=12),
                                    duration_days=0.5, n_events_target=80)
    top = pick_top_actions(pool, k=6)
    if not top:
        return cover, []
    events = []
    t = insertion_t
    for i in range(10):
        a = top[i % len(top)]
        events.append(attack_step(a, t, pool, rng,
                                    phase="attack_burst",
                                    mitre_id="T1496"))
        t += timedelta(seconds=180 + rng.uniform(-60, 120))
    return cover, events


# ── registries ────────────────────────────────────────────────────────────
# Class A: (id, target_pk, chain, declared, technique, mitre)
A_SCENARIOS = [
    ("A-COH-marketplace", NHI_PK_V7["marketplace-lambda"], chain_v7_cohort_xident,
     "OR", "Cohort cross-identity IAM recon on cold-start Lambda role (train 146)",
     "T1087.004+T1552"),
    ("A-COH-codedeploy",  NHI_PK_V7["projx-codedeploy"], chain_v7_cohort_xident,
     "OR", "Cohort cross-identity IAM recon on sparse CodeDeploy role (train 1372)",
     "T1087.004+T1552"),
    ("A-COH-logproc",  NHI_PK_V7["cloudtrail-proc"], chain_v7_cohort_xident,
     "OR", "Cohort cross-identity IAM recon on sparse log-processor role (train 1811)",
     "T1087.004+T1552"),
    ("A-COH-analytics",    NHI_PK_V7["analytics"], chain_v7_cohort_xident,
     "OR", "Cohort cross-identity IAM recon on moderate Lambda role (train 39816)",
     "T1087.004+T1552"),
    ("A-COH-app-platform",  NHI_PK_V7["appx"], chain_v7_cohort_xident,
     "OR", "Cohort cross-identity IAM recon on rich dominant role (train 4.8M, control)",
     "T1087.004+T1552"),
]

# Class B: timing-only — KDE renaturalize SKIPPED (design IS the timing).
B_SCENARIOS = [
    ("B-RHYTHM-1", NHI_PK_V7["DevOpsGuru"], chain_v7_rhythm_cron,
     "WR", "Period violation on hourly-cron DevOpsGuru (in-vocab marks, 4-action cycle)",
     "T1078.004"),
    ("B-RHYTHM-PURE", NHI_PK_V7["DevOpsGuru"], chain_v7_rhythm_pure,
     "WR", "Period violation, SINGLE in-vocab action (only the timing differs)",
     "T1078.004"),
    ("B-BURST-1",  NHI_PK_V7["AutoScaling"], chain_v7_burst_stealth,
     "WR", "Stealth rate burst on AutoScaling (in-vocab marks, plausible iet)",
     "T1496"),
]
B_KDE_SKIP_IDS = {sid for sid, *_ in B_SCENARIOS}

# Payload coverage.
PAYLOAD_COVERAGE = [
    ("AX-PAYLOAD-1", NHI_PK["AutoScaling"], chain_v6_ax_payload_anomaly, "WR",
     "[coverage] cross-action donor + OOD payload (AutoScaling)", "T1496"),
    ("AX-PAYLOAD-2", NHI_PK["appx"], chain_v6_ax_payload_only, "WR",
     "[coverage] upgraded payload mutation (appx)", "T1078.004"),
]


def main():
    splits = load_splits()
    monthly = load_monthly()
    load_payload_pool()
    rng = random.Random(42)

    print("  loading all train pools for cohort scoring ...")
    all_pools = load_all_train_pools(splits, monthly)
    print(f"  {len(all_pools)} NHIs with non-empty train pool")

    # Class B scenarios must skip KDE renaturalization.
    KDE_RENATURALIZE_SKIP.update(B_KDE_SKIP_IDS)

    fl_chains = json.loads(FLAWS_CHAINS_PATH.read_text())
    scenarios_out: list[dict] = []
    skipped: list[tuple[str, str]] = []

    def emit(scen_id, target_pk, chain_fn, declared, technique, mitre_id, kind):
        if not _is_eligible(target_pk):
            skipped.append((scen_id, "ineligible-NHI"))
            print(f"  [{kind}] {scen_id} SKIP (NHI {safe_short(target_pk)} ineligible)")
            return
        pool = load_train_pool(target_pk, monthly, splits)
        insertion_t = random_insertion_t(target_pk, rng)
        try:
            cover, attack = chain_fn(target_pk, pool, rng, insertion_t,
                                       all_pools=all_pools)
        except TypeError:
            cover, attack = chain_fn(target_pk, pool, rng, insertion_t)
        scen = finalize_scenario(scen_id, target_pk, declared, technique,
                                  mitre_id, cover, attack, insertion_t, kind,
                                  pool=pool, rng=rng)
        scen["scenario_class"] = kind
        scenarios_out.append(scen)
        _print_scen_line(kind, scen)

    print("\n=== Class A — Cohort / cross-identity (sparsity gradient) ===")
    for tup in A_SCENARIOS:
        emit(*tup, "A")

    print("\n=== Class B — Rhythm / intensity (timing-only, KDE-skipped) ===")
    for tup in B_SCENARIOS:
        emit(*tup, "B")

    print("\n=== Retained SC real-incident replays ===")
    for scen_id, target_pk, chain_fn, declared, technique, mitre_id in SC_SCENARIOS_V6:
        emit(scen_id, target_pk, chain_fn, declared, technique, mitre_id, "SC")

    print("\n=== Retained FL replays ===")
    for scen_id, target_pk, fl_key, declared, technique, mitre_id in FL_SCENARIOS_V6:
        if not _is_eligible(target_pk):
            skipped.append((scen_id, "ineligible-NHI"))
            continue
        if fl_key not in fl_chains:
            print(f"  [FL] {scen_id} SKIP — {fl_key} missing")
            continue
        pool = load_train_pool(target_pk, monthly, splits)
        insertion_t = random_insertion_t(target_pk, rng)
        raw_chain = fl_chains[fl_key]["chain"]
        cover, attack = chain_fl_replay(target_pk, pool, rng, insertion_t, raw_chain)
        FL_BUDGET = 8
        if len(attack) > FL_BUDGET:
            attack = attack[:FL_BUDGET]
        scen = finalize_scenario(scen_id, target_pk, declared, technique,
                                  mitre_id, cover, attack, insertion_t, "FL",
                                  pool=pool, rng=rng)
        scen["scenario_class"] = "FL"
        scen["flaws_archetype"] = fl_key
        scenarios_out.append(scen)
        _print_scen_line("FL", scen)

    print("\n=== Payload coverage (demoted) ===")
    for scen_id, target_pk, chain_fn, declared, technique, mitre_id in PAYLOAD_COVERAGE:
        emit(scen_id, target_pk, chain_fn, declared, technique, mitre_id, "PAYLOAD")

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": "v7.0",
        "source": (
            "v7 = second corpus generation. Class A cohort "
            "sparsity-gradient (cohort-0 IAM/secrets injected into non-cohort-0 "
            "targets, train 146→4.8M) + Class B rhythm (timing-only, "
            "KDE-skipped) + retained SC/FL replays + payload coverage."
        ),
        "kde_renaturalize_skipped": sorted(B_KDE_SKIP_IDS | {"AX-RATE-1"}),
        "class_meta": {
            "A": {"expected_blind_baselines": ["TPP-3S", "Bigram", "DeepCASE"]},
            "B": {"expected_blind_baselines": ["Bigram", "DeepCASE", "AIRTAG"],
                  "note": "timing-only"},
        },
        "skipped": skipped,
        "eligible_nhi_shorts": sorted(ELIGIBLE_NHI_SHORTS),
        "scenarios": scenarios_out,
    }
    OUT.write_text(json.dumps(out, indent=2))
    print(f"\nwrote {OUT}  ({len(scenarios_out)} scenarios, {len(skipped)} skipped)")


if __name__ == "__main__":
    main()
