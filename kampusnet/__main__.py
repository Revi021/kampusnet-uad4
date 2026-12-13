"""CLI: python -m kampusnet plan --mst kruskal --kp dp --budget 155"""
from __future__ import annotations

import argparse

from .data_uad4 import ANGGARAN, GEDUNG, PERANGKAT, build_graph
from .knapsack import KNAPSACK_ALGORITHMS
from .mst import MST_ALGORITHMS
from .planner import plan


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="kampusnet", description=__doc__)
    ap.add_argument("--mst", choices=MST_ALGORITHMS, default="kruskal")
    ap.add_argument("--kp", choices=KNAPSACK_ALGORITHMS, default="dp")
    ap.add_argument("--budget", type=int, default=ANGGARAN, help="anggaran total (juta Rp)")
    a = ap.parse_args(argv)

    p = plan(build_graph(), PERANGKAT, a.budget, a.mst, a.kp)
    print(f"Tahap 1 ({a.mst}): biaya kabel {p.cable_cost} jt")
    for e in p.tree:
        print(f"  {GEDUNG[e.u][0]} - {GEDUNG[e.v][0]}: {e.length} m, {e.cost} jt")
    print(f"Kapasitas perangkat: {p.capacity} jt")
    print(f"Tahap 2 ({a.kp}): manfaat {p.devices.benefit}, biaya {p.devices.cost} jt, sisa {p.leftover} jt")
    print("  " + ", ".join(i.name for i in p.devices.items))


if __name__ == "__main__":
    main()
