#!/usr/bin/env python3
"""Order of the identities in the original run.

The numbers of the paper were computed on event files that carried the original identity names. Several scripts
build the foreign-target set by sorting its bins by (identity name, action) and then drawing with a seeded
generator, and the points in time at which detection is measured come from the same generator. Under the public
names the bins would sort differently and the draw would change. identity_order.json lists the public names in the
order in which the original names sort, and key() makes a sort follow it, so the released files give the same draw.
"""
import json
from pathlib import Path

_F = Path(__file__).resolve().parent / "identity_order.json"
RANK = {name: i for i, name in enumerate(json.loads(_F.read_text()))}


def key(k):
    """sort key of a bin (identity, action, ...): position of the identity in the original order, then the rest"""
    return (RANK[k[0]],) + tuple(k[1:])
