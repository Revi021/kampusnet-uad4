"""Tahap 2: knapsack 0/1 (brute force, tiga greedy, DP 2D dan DP 1D)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    name: str
    cost: int      # bobot (juta Rp), bilangan bulat >= 0
    benefit: int   # profit (skor kebutuhan)


@dataclass(frozen=True)
class Solution:
    benefit: int
    cost: int
    items: tuple


def _make(chosen) -> Solution:
    chosen = tuple(chosen)
    return Solution(sum(i.benefit for i in chosen), sum(i.cost for i in chosen), chosen)


def bruteforce(items, capacity: int) -> Solution:
    """O(n * 2^n): periksa semua subset (bitmask)."""
    n, best, best_mask = len(items), -1, 0
    for mask in range(1 << n):
        w = p = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i].cost
                p += items[i].benefit
        if w <= capacity and p > best:
            best, best_mask = p, mask
    return _make(items[i] for i in range(n) if best_mask >> i & 1)


GREEDY_KEYS = {
    "profit": lambda it: -it.benefit,
    "weight": lambda it: it.cost,
    "density": lambda it: -(it.benefit / it.cost) if it.cost else float("-inf"),
}


def greedy(items, capacity: int, by: str = "density") -> Solution:
    """O(n log n): urutkan menurut kriteria, masukkan selama masih muat."""
    used, chosen = 0, []
    for it in sorted(items, key=GREEDY_KEYS[by]):
        if used + it.cost <= capacity:
            used += it.cost
            chosen.append(it)
    return _make(chosen)


def dp(items, capacity: int) -> Solution:
    """O(n * W) waktu dan memori, dengan rekonstruksi solusi dari tabel 2D."""
    n = len(items)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        it, prev, cur = items[i - 1], table[i - 1], table[i]
        for w in range(capacity + 1):
            cur[w] = prev[w]
            if it.cost <= w and prev[w - it.cost] + it.benefit > cur[w]:
                cur[w] = prev[w - it.cost] + it.benefit
    w, chosen = capacity, []
    for i in range(n, 0, -1):
        if table[i][w] != table[i - 1][w]:
            chosen.append(items[i - 1])
            w -= items[i - 1].cost
    return _make(reversed(chosen))


def dp_value_1d(items, capacity: int) -> int:
    """O(n * W) waktu, O(W) memori; hanya nilai optimum (tanpa rekonstruksi)."""
    best = [0] * (capacity + 1)
    for it in items:
        for w in range(capacity, it.cost - 1, -1):
            v = best[w - it.cost] + it.benefit
            if v > best[w]:
                best[w] = v
    return best[capacity]


KNAPSACK_ALGORITHMS = {
    "bruteforce": bruteforce,
    "greedy-profit": lambda items, c: greedy(items, c, "profit"),
    "greedy-weight": lambda items, c: greedy(items, c, "weight"),
    "greedy-density": lambda items, c: greedy(items, c, "density"),
    "dp": dp,
}
