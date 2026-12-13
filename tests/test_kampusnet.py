"""Unit test dan uji lintas-metode (differential testing) untuk kampusnet."""
import random

import pytest

from kampusnet import (DSU, Edge, Graph, Item, bruteforce, dp, dp_value_1d, greedy,
                       kruskal, mst_bruteforce, plan, prim, spanning_trees, total_cost)
from kampusnet.data_uad4 import ANGGARAN, PERANGKAT, build_graph


def random_graph(rng, n, extra):
    nodes = list(range(n))
    seen = {(i, i + 1) for i in range(n - 1)}
    extra = min(extra, n * (n - 1) // 2 - (n - 1))  # tidak melebihi jumlah pasangan simpul
    while len(seen) < n - 1 + extra:
        a, b = sorted(rng.sample(nodes, 2))
        seen.add((a, b))
    return Graph(nodes, [Edge(rng.randint(1, 30), a, b) for a, b in sorted(seen)])


def random_items(rng, n, hi=15):
    return [Item(f"i{k}", rng.randint(0, hi), rng.randint(1, 60)) for k in range(n)]


# ---------- struktur data ----------
def test_dsu_basic():
    d = DSU("abcd")
    assert d.union("a", "b") and d.union("c", "d")
    assert not d.union("b", "a")
    assert d.components == 2
    assert d.find("a") == d.find("b") != d.find("c")


# ---------- MST ----------
def test_mst_methods_agree_random():
    rng = random.Random(1)
    for _ in range(200):
        g = random_graph(rng, rng.randint(2, 7), rng.randint(0, 6))
        costs = {total_cost(f(g)) for f in (kruskal, prim, mst_bruteforce)}
        assert len(costs) == 1


def test_mst_is_a_spanning_tree():
    rng = random.Random(2)
    for _ in range(100):
        g = random_graph(rng, 8, 8)
        for f in (kruskal, prim):
            t = f(g)
            assert len(t) == len(g.nodes) - 1
            assert Graph(g.nodes, t).is_connected()


def test_disconnected_graph_raises():
    g = Graph([1, 2, 3], [Edge(1, 1, 2)])
    for f in (kruskal, prim, mst_bruteforce):
        with pytest.raises(ValueError):
            f(g)


def test_single_node_and_ties():
    assert kruskal(Graph(["x"], [])) == []
    g = Graph([1, 2, 3], [Edge(5, 1, 2), Edge(5, 2, 3), Edge(5, 1, 3)])
    assert total_cost(kruskal(g)) == total_cost(prim(g)) == 10


def test_uad4_tree_count_and_cost():
    g = build_graph()
    assert len(list(spanning_trees(g))) == 1445
    assert total_cost(kruskal(g)) == total_cost(prim(g)) == total_cost(mst_bruteforce(g)) == 68


# ---------- knapsack ----------
def test_dp_equals_bruteforce_random():
    rng = random.Random(3)
    for _ in range(300):
        items = random_items(rng, rng.randint(0, 11))
        cap = rng.randint(0, 60)
        a, b = bruteforce(items, cap), dp(items, cap)
        assert a.benefit == b.benefit == dp_value_1d(items, cap)
        assert b.cost <= cap


def test_greedy_feasible_and_never_better_than_optimum():
    rng = random.Random(4)
    for _ in range(300):
        items = random_items(rng, rng.randint(1, 12))
        cap = rng.randint(0, 70)
        opt = dp(items, cap).benefit
        for by in ("profit", "weight", "density"):
            s = greedy(items, cap, by)
            assert s.cost <= cap and s.benefit <= opt


def test_edge_cases():
    assert dp([], 10).benefit == 0
    assert dp([Item("a", 5, 9)], 4).benefit == 0
    assert bruteforce([Item("a", 5, 9)], 5).benefit == 9
    assert greedy([Item("free", 0, 7)], 0, "density").benefit == 7


def test_optimum_monotone_in_capacity():
    rng = random.Random(5)
    for _ in range(50):
        items = random_items(rng, 10)
        vals = [dp_value_1d(items, c) for c in range(0, 60)]
        assert vals == sorted(vals)


def test_greedy_can_fail_known_instance():
    # kasus klasik: density memilih barang kecil lalu tidak muat barang besar
    items = [Item("a", 1, 2), Item("b", 10, 15)]
    assert greedy(items, 10, "density").benefit == 2
    assert dp(items, 10).benefit == 15


# ---------- sistem ----------
def test_uad4_pipeline_reference_values():
    g = build_graph()
    p = plan(g, PERANGKAT, ANGGARAN, "kruskal", "dp")
    assert (p.cable_cost, p.capacity, p.devices.benefit, p.leftover) == (68, 82, 58, 3)
    assert plan(g, PERANGKAT, ANGGARAN, "prim", "bruteforce").devices.benefit == 58
    assert plan(g, PERANGKAT, ANGGARAN, "kruskal", "greedy-profit").devices.benefit == 58
    assert plan(g, PERANGKAT, ANGGARAN, "kruskal", "greedy-weight").devices.benefit == 55


def test_budget_too_small_raises():
    with pytest.raises(ValueError):
        plan(build_graph(), PERANGKAT, 60)


def test_sequential_is_jointly_optimal():
    """Karena V(c) tidak menurun, MST-lalu-knapsack optimal untuk masalah gabungan."""
    g = build_graph()
    best = max(dp_value_1d(PERANGKAT, ANGGARAN - total_cost(t))
               for t in spanning_trees(g) if total_cost(t) <= ANGGARAN)
    assert best == plan(g, PERANGKAT, ANGGARAN).devices.benefit
