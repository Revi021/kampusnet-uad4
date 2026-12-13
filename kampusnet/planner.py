"""Orkestrasi dua tahap: kabel dulu (MST), sisa anggaran untuk perangkat (knapsack)."""
from __future__ import annotations

from dataclasses import dataclass

from .graph import Edge, Graph, total_cost
from .knapsack import KNAPSACK_ALGORITHMS, Item, Solution
from .mst import MST_ALGORITHMS


@dataclass(frozen=True)
class Plan:
    budget: int
    tree: tuple
    cable_cost: int
    capacity: int
    devices: Solution

    @property
    def leftover(self) -> int:
        return self.capacity - self.devices.cost


def plan(g: Graph, items: list[Item], budget: int,
         mst: str = "kruskal", knapsack: str = "dp") -> Plan:
    tree = MST_ALGORITHMS[mst](g)
    cable = total_cost(tree)
    if cable > budget:
        raise ValueError(f"anggaran {budget} tidak cukup untuk kabel ({cable})")
    capacity = budget - cable
    return Plan(budget, tuple(tree), cable, capacity,
                KNAPSACK_ALGORITHMS[knapsack](items, capacity))
