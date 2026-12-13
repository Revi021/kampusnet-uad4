"""Struktur data graf dan union-find untuk perencanaan jaringan kabel."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Hashable


@dataclass(frozen=True, order=True)
class Edge:
    """Calon jalur kabel. Urutan alami: biaya, lalu simpul (untuk tie-break deterministik)."""
    cost: int
    u: Hashable
    v: Hashable
    length: int = 0


class DSU:
    """Union-find dengan path compression dan union by rank (~O(alpha(n)) per operasi)."""

    def __init__(self, nodes) -> None:
        self.parent = {n: n for n in nodes}
        self.rank = {n: 0 for n in nodes}
        self.components = len(self.parent)

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:  # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True


@dataclass
class Graph:
    nodes: list
    edges: list[Edge] = field(default_factory=list)

    def is_connected(self) -> bool:
        d = DSU(self.nodes)
        for e in self.edges:
            d.union(e.u, e.v)
        return d.components == 1

    def adjacency(self) -> dict:
        adj = {n: [] for n in self.nodes}
        for e in self.edges:
            adj[e.u].append(e)
            adj[e.v].append(e)
        return adj


def total_cost(edges) -> int:
    return sum(e.cost for e in edges)
