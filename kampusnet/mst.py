"""Tahap 1: pohon merentang minimum (Kruskal, Prim, brute force)."""
from __future__ import annotations

import heapq
import itertools

from .graph import DSU, Edge, Graph, total_cost


def _require_connected(g: Graph) -> None:
    if len(g.nodes) > 1 and not g.is_connected():
        raise ValueError("graf tidak terhubung: tidak ada pohon merentang")


def _edge_key(e: Edge):
    # Kunci tuple (biaya, u, v): tie-break deterministik dan jauh lebih cepat daripada
    # pembanding __lt__ buatan dataclass (lihat profiling di eksperimen `impl`).
    return (e.cost, e.u, e.v)


def kruskal(g: Graph) -> list[Edge]:
    """O(E log E): urutkan sisi, tambahkan yang tidak membentuk siklus."""
    _require_connected(g)
    d, tree = DSU(g.nodes), []
    for e in sorted(g.edges, key=_edge_key):
        if d.union(e.u, e.v):
            tree.append(e)
            if len(tree) == len(g.nodes) - 1:
                break
    return tree


def prim(g: Graph) -> list[Edge]:
    """O(E log V) dengan antrean prioritas biner (heapq)."""
    _require_connected(g)
    if not g.nodes:
        return []
    adj = g.adjacency()
    start = g.nodes[0]
    seen, tree, tick = {start}, [], itertools.count()
    heap = [(e.cost, next(tick), e, e.v if e.u == start else e.u) for e in adj[start]]
    heapq.heapify(heap)
    while heap and len(seen) < len(g.nodes):
        _, _, e, v = heapq.heappop(heap)
        if v in seen:
            continue
        seen.add(v)
        tree.append(e)
        for f in adj[v]:
            w = f.v if f.u == v else f.u
            if w not in seen:
                heapq.heappush(heap, (f.cost, next(tick), f, w))
    return tree


def spanning_trees(g: Graph):
    """Generator semua pohon merentang: C(m, n-1) kombinasi disaring dengan union-find."""
    n = len(g.nodes)
    for comb in itertools.combinations(g.edges, n - 1):
        d = DSU(g.nodes)
        if all(d.union(e.u, e.v) for e in comb):
            yield list(comb)


def mst_bruteforce(g: Graph) -> list[Edge]:
    _require_connected(g)
    return min(spanning_trees(g), key=total_cost)


MST_ALGORITHMS = {"kruskal": kruskal, "prim": prim, "bruteforce": mst_bruteforce}
