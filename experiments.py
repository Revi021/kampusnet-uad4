"""Eksperimen: benchmark berulang, memori, skalabilitas, Monte Carlo kegagalan greedy.

Jalankan: python3 experiments.py            (semua)
          python3 experiments.py bench mc   (sebagian)
Hasil JSON di results/.
"""
from __future__ import annotations

import json
import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc

from kampusnet import (Edge, Graph, Item, bruteforce, dp, dp_value_1d, greedy, kruskal,
                       mst_bruteforce, plan, prim, total_cost)
from kampusnet.data_uad4 import ANGGARAN, PERANGKAT, build_graph

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)


def save(name, obj):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)


def measure(fn, repeats):
    """Median dan simpangan baku waktu (detik) dari beberapa kali jalan."""
    ts = []
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    return statistics.median(ts), (statistics.stdev(ts) if repeats > 1 else 0.0)


def random_graph(rng, n, m):
    seen = {(i, i + 1) for i in range(n - 1)}
    while len(seen) < m:
        a, b = sorted(rng.sample(range(n), 2))
        seen.add((a, b))
    return Graph(list(range(n)), [Edge(rng.randint(1, 1000), a, b) for a, b in sorted(seen)])


def random_items(rng, n):
    return [Item(f"i{k}", rng.randint(3, 16), rng.randint(10, 60)) for k in range(n)]


# ------------------------------------------------------------------ lingkungan
def env():
    save("env.json", {"python": sys.version.split()[0], "platform": platform.platform(),
                      "machine": platform.machine(), "cpu_count": os.cpu_count(),
                      "processor": platform.processor() or "n/a"})


# ------------------------------------------------------------------ UAD4
def uad4():
    g = build_graph()
    k, p, b = kruskal(g), prim(g), mst_bruteforce(g)
    res = {"mst": {"kruskal": total_cost(k), "prim": total_cost(p), "bruteforce": total_cost(b),
                   "tree_edges": [[e.u, e.v, e.length, e.cost] for e in k],
                   "total_length_m": sum(e.length for e in k),
                   "all_edges_cost": total_cost(g.edges)}}
    cap = ANGGARAN - total_cost(k)
    res["capacity"] = cap
    res["knapsack"] = {}
    opt = dp(PERANGKAT, cap)
    for name, sol in [("bruteforce", bruteforce(PERANGKAT, cap)), ("dp", opt),
                      ("greedy-profit", greedy(PERANGKAT, cap, "profit")),
                      ("greedy-weight", greedy(PERANGKAT, cap, "weight")),
                      ("greedy-density", greedy(PERANGKAT, cap, "density"))]:
        res["knapsack"][name] = {"benefit": sol.benefit, "cost": sol.cost,
                                 "gap_pct": round(100 * (opt.benefit - sol.benefit) / opt.benefit, 1),
                                 "items": [i.name for i in sol.items]}
    sens = []
    for budget in range(120, 181, 5):
        c = budget - total_cost(k)
        o = dp_value_1d(PERANGKAT, c)
        row = {"budget": budget, "capacity": c, "optimal": o}
        for by in ("profit", "weight", "density"):
            row[by] = greedy(PERANGKAT, c, by).benefit
        sens.append(row)
    res["sensitivity"] = sens
    save("uad4.json", res)
    print("uad4 selesai")


# ------------------------------------------------------------------ benchmark
def bench():
    rng = random.Random(1)
    kn = []
    for n in range(10, 21, 2):
        items = random_items(rng, n)
        cap = int(0.4 * sum(i.cost for i in items))
        rep = 7 if n < 18 else 5
        tb = measure(lambda: bruteforce(items, cap), rep)
        td = measure(lambda: dp(items, cap), 15)
        t1 = measure(lambda: dp_value_1d(items, cap), 15)
        tg = measure(lambda: greedy(items, cap, "density"), 15)
        assert bruteforce(items, cap).benefit == dp(items, cap).benefit
        kn.append({"n": n, "bruteforce": tb, "dp": td, "dp1d": t1, "greedy": tg})
        print("knapsack n", n, "selesai", flush=True)
    # faktor pertumbuhan per tambahan 1 perangkat dari regresi ln(t) terhadap n
    ns = [r["n"] for r in kn]
    ln_t = [math.log(r["bruteforce"][0]) for r in kn]
    mean_n, mean_l = statistics.mean(ns), statistics.mean(ln_t)
    slope = sum((a - mean_n) * (b - mean_l) for a, b in zip(ns, ln_t)) / sum((a - mean_n) ** 2 for a in ns)
    growth = math.exp(slope)

    mst_small = []
    for n in range(5, 10):
        g = random_graph(rng, n, 2 * n)
        tb = measure(lambda: mst_bruteforce(g), 7)
        tk = measure(lambda: kruskal(g), 50)
        tp = measure(lambda: prim(g), 50)
        assert total_cost(mst_bruteforce(g)) == total_cost(kruskal(g)) == total_cost(prim(g))
        mst_small.append({"n": n, "m": 2 * n, "bruteforce": tb, "kruskal": tk, "prim": tp})
        print("mst kecil n", n, "selesai", flush=True)

    mst_big = []
    for n in (500, 1000, 2000, 5000):
        g = random_graph(rng, n, 5 * n)
        tk = measure(lambda: kruskal(g), 7)
        tp = measure(lambda: prim(g), 7)
        assert total_cost(kruskal(g)) == total_cost(prim(g))
        mst_big.append({"n": n, "m": 5 * n, "kruskal": tk, "prim": tp})
        print("mst besar n", n, "selesai", flush=True)
    save("bench.json", {"knapsack": kn, "bruteforce_growth_per_item": growth,
                        "mst_small": mst_small, "mst_big": mst_big})
    print("bench selesai; faktor pertumbuhan brute force per item = %.2f" % growth)


# ------------------------------------------------------------------ studi kasus optimasi implementasi
def impl():
    """Profiling: dampak cara mengurutkan sisi pada Kruskal (n=5000, m=25000)."""
    import cProfile
    import io
    import pstats

    from kampusnet import DSU

    rng = random.Random(1)
    g = random_graph(rng, 5000, 25000)

    def run(order):
        d, t = DSU(g.nodes), []
        for e in order:
            if d.union(e.u, e.v):
                t.append(e)
        return t

    variants = {
        "kruskal-naif (sorted(edges), __lt__ dataclass)": lambda: run(sorted(g.edges)),
        "kruskal (key=(biaya,u,v))": lambda: kruskal(g),
        "kruskal (key=biaya saja)": lambda: run(sorted(g.edges, key=lambda e: e.cost)),
        "prim (heapq)": lambda: prim(g),
    }
    rows = []
    for name, fn in variants.items():
        med, sd = measure(fn, 9)
        rows.append({"variant": name, "median": med, "sd": sd})
    assert total_cost(run(sorted(g.edges))) == total_cost(kruskal(g)) == total_cost(prim(g))
    pr = cProfile.Profile()
    pr.enable()
    run(sorted(g.edges))
    pr.disable()
    st = pstats.Stats(pr)
    lt_calls = sum(v[1] for k, v in st.stats.items() if k[2] == "__lt__")
    total = st.total_tt
    lt_time = sum(v[2] for k, v in st.stats.items() if k[2] == "__lt__")
    save("impl.json", {"rows": rows, "lt_calls": lt_calls,
                       "lt_share_pct": round(100 * lt_time / total, 1)})
    print("impl selesai: __lt__ dipanggil", lt_calls, "kali,", round(100 * lt_time / total, 1), "% waktu profil")


# ------------------------------------------------------------------ skalabilitas + memori
def scale():
    rng = random.Random(2)
    rows = []
    for n in (50, 100, 200, 400):
        items = [Item(f"i{k}", rng.randint(3, 16), rng.randint(10, 60)) for k in range(n)]
        cap = int(0.4 * sum(i.cost for i in items))
        t2 = measure(lambda: dp(items, cap), 3)
        t1 = measure(lambda: dp_value_1d(items, cap), 3)
        tg = measure(lambda: greedy(items, cap, "density"), 15)
        mem = {}
        for name, fn in (("dp2d", lambda: dp(items, cap)), ("dp1d", lambda: dp_value_1d(items, cap))):
            tracemalloc.start()
            fn()
            mem[name] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        assert dp(items, cap).benefit == dp_value_1d(items, cap)
        rows.append({"n": n, "W": cap, "dp2d": t2, "dp1d": t1, "greedy": tg,
                     "mem_dp2d_kb": round(mem["dp2d"] / 1024, 1), "mem_dp1d_kb": round(mem["dp1d"] / 1024, 1)})
        print("scale n", n, "selesai", flush=True)
    save("scale.json", rows)


# ------------------------------------------------------------------ Monte Carlo
def gen_instance(rng, n, kind, R=100):
    items = []
    for k in range(n):
        w = rng.randint(1, R)
        if kind == "uncorrelated":
            p = rng.randint(1, R)
        elif kind == "weakly":
            p = max(1, w + rng.randint(-R // 10, R // 10))
        else:  # strongly correlated
            p = w + R // 10
        items.append(Item(f"i{k}", w, p))
    return items


def mc(trials=300, n=50):
    rng = random.Random(3)
    out = []
    for kind in ("uncorrelated", "weakly", "strongly"):
        for ratio in (0.3, 0.5):
            fails = {"profit": 0, "weight": 0, "density": 0}
            gaps = {"profit": [], "weight": [], "density": []}
            for _ in range(trials):
                items = gen_instance(rng, n, kind)
                cap = int(ratio * sum(i.cost for i in items))
                opt = dp_value_1d(items, cap)
                for by in fails:
                    v = greedy(items, cap, by).benefit
                    gaps[by].append(100 * (opt - v) / opt if opt else 0.0)
                    fails[by] += v < opt
            row = {"kind": kind, "cap_ratio": ratio, "n": n, "trials": trials}
            for by in fails:
                row[by] = {"fail_pct": round(100 * fails[by] / trials, 1),
                           "mean_gap_pct": round(statistics.mean(gaps[by]), 2),
                           "max_gap_pct": round(max(gaps[by]), 2)}
            out.append(row)
            print("mc", kind, ratio, "selesai", flush=True)
    # validasi: DP = brute force pada instans kecil
    checks, mismatches = 0, 0
    for kind in ("uncorrelated", "weakly", "strongly"):
        for _ in range(60):
            items = gen_instance(rng, 14, kind)
            cap = int(0.5 * sum(i.cost for i in items))
            checks += 1
            mismatches += bruteforce(items, cap).benefit != dp(items, cap).benefit
    save("montecarlo.json", {"rows": out, "dp_vs_bruteforce_checks": checks, "mismatches": mismatches})
    print("mc selesai; validasi", checks, "instans, selisih", mismatches)


def score_sens(trials: int = 1000, seed: int = 2026):
    """Kepekaan terhadap skor rubrik: tiap skor digeser acak -1/0/+1 (min 1), lalu
    bandingkan himpunan optimum dasar dan kinerja greedy pada berbagai kapasitas."""
    rng = random.Random(seed)
    caps = list(range(52, 113, 5))
    base_sol = {c: {i.name for i in dp(PERANGKAT, c).items} for c in caps}
    stat = {c: {"base_opt": 0, "set_changed": 0, "profit": 0, "weight": 0, "density": 0,
                "gap_sum": {"profit": 0.0, "weight": 0.0, "density": 0.0},
                "gap_max": {"profit": 0.0, "weight": 0.0, "density": 0.0}} for c in caps}
    for _ in range(trials):
        items = [Item(i.name, i.cost, max(1, i.benefit + rng.choice((-1, 0, 1)))) for i in PERANGKAT]
        val = {i.name: i.benefit for i in items}
        for c in caps:
            opt = dp(items, c)
            st = stat[c]
            if sum(val[n] for n in base_sol[c]) == opt.benefit:
                st["base_opt"] += 1
            if {i.name for i in opt.items} != base_sol[c]:
                st["set_changed"] += 1
            for by in ("profit", "weight", "density"):
                g = greedy(items, c, by).benefit
                gap = 100 * (opt.benefit - g) / opt.benefit
                st[by] += g == opt.benefit
                st["gap_sum"][by] += gap
                st["gap_max"][by] = max(st["gap_max"][by], gap)
    rows = []
    for c in caps:
        st = stat[c]
        rows.append({"capacity": c, "budget": c + 68,
                     "baseline_set_still_optimal_pct": round(100 * st["base_opt"] / trials, 1),
                     "optimal_set_changed_pct": round(100 * st["set_changed"] / trials, 1),
                     **{f"greedy_{by}": {"optimal_pct": round(100 * st[by] / trials, 1),
                                         "mean_gap_pct": round(st["gap_sum"][by] / trials, 2),
                                         "max_gap_pct": round(st["gap_max"][by], 1)}
                        for by in ("profit", "weight", "density")}})
    save("score_sensitivity.json", {"trials": trials, "seed": seed, "capacities": caps, "rows": rows})
    print("score selesai")
    for r in rows:
        print(r["capacity"], r["baseline_set_still_optimal_pct"], r["optimal_set_changed_pct"],
              r["greedy_profit"]["optimal_pct"], r["greedy_weight"]["optimal_pct"], r["greedy_density"]["optimal_pct"],
              r["greedy_profit"]["mean_gap_pct"], r["greedy_density"]["mean_gap_pct"])


if __name__ == "__main__":
    steps = sys.argv[1:] or ["env", "uad4", "bench", "impl", "scale", "mc"]
    for s in steps:
        {"env": env, "uad4": uad4, "bench": bench, "impl": impl, "scale": scale, "mc": mc, "score": score_sens}[s]()
