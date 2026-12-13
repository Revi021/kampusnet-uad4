"""Membuat gambar paper dari results/*.json. Jalankan: python3 figures.py"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from kampusnet.data_uad4 import GEDUNG, build_graph
from kampusnet import kruskal

HERE = os.path.dirname(os.path.abspath(__file__))
RES, FIG = os.path.join(HERE, "results"), os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

# palet kategorikal tervalidasi (slot 1-4), ink dan chrome mode terang
C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, BASE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": BASE,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "text.color": INK, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "figure.dpi": 100})
load = lambda n: json.load(open(os.path.join(RES, n)))


def tidy(ax, grid="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("ok", name)


def label_end(ax, x, y, text, color, dx=0.15, dy=0):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset fontsize", va="center",
                color=INK, fontsize=9)


# ---------------------------------------------------------------- 1. graf + MST
def fig_graph():
    g = build_graph()
    tree = {(e.u, e.v) for e in kruskal(g)}
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for e in g.edges:
        (x1, y1), (x2, y2) = GEDUNG[e.u][1], GEDUNG[e.v][1]
        used = (e.u, e.v) in tree
        ax.plot([x1, x2], [y1, y2], color=C1 if used else BASE, linewidth=3.2 if used else 1.2,
                linestyle="-" if used else (0, (4, 3)), zorder=1, solid_capstyle="round")
        t = {('A', 'D'): 0.6, ('B', 'E'): 0.4, ('A', 'E'): 0.3}.get((e.u, e.v), 0.5)
        mx, my = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        ax.text(mx, my, f"{e.cost}", fontsize=8.5, ha="center", va="center", color=INK,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none"), zorder=2)
    off = {"A": (18, 0, "left"), "B": (0, 18, "center"), "C": (0, 18, "center"), "D": (0, -20, "center"),
           "E": (24, -12, "left"), "F": (-16, -2, "right"), "G": (0, -20, "center"), "H": (0, -20, "center")}
    for k, (name, (x, y)) in GEDUNG.items():
        ax.scatter([x], [y], s=520, color="white", edgecolor=INK, linewidth=1.4, zorder=3)
        ax.text(x, y, k, ha="center", va="center", fontsize=11, fontweight="bold", zorder=4)
        dx, dy, ha = off[k]
        ax.text(x + dx, y + dy, name, ha=ha, va="center", fontsize=8.5, color=INK2)
    ax.plot([], [], color=C1, linewidth=3.2, label="Jalur terpilih (MST), 68 jt")
    ax.plot([], [], color=BASE, linewidth=1.2, linestyle=(0, (4, 3)), label="Calon jalur tidak dipakai")
    ax.legend(loc="lower left", frameon=False, fontsize=9)
    ax.set_title("Graf calon jalur kabel UAD Kampus 4 (angka = biaya, juta Rp)")
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-130, 300); ax.set_ylim(-200, 70)
    save(fig, "fig1_graf_mst.png")


# ---------------------------------------------------------------- 2. sensitivitas
def fig_sensitivity():
    u = load("uad4.json")["sensitivity"]
    cap = [r["capacity"] for r in u]
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    series = [("Optimal (DP = brute force)", "optimal", INK, "o", "-"),
              ("Greedy bobot", "weight", C2, "D", "-"),
              ("Greedy profit", "profit", C1, "^", "-"),
              ("Greedy densitas", "density", C3, "s", ":")]
    for name, key, col, mk, ls in series:
        opt = key == "optimal"
        ax.plot(cap, [r[key] for r in u], color=col, marker=mk, markersize=11 if opt else (10 if key == "density" else 6),
                linewidth=1.6 if opt else 2, linestyle="--" if opt else ls, label=name,
                markerfacecolor="none" if (opt or key == "density") else col, markeredgecolor=col if (opt or key == "density") else "white",
                markeredgewidth=1.6 if (opt or key == "density") else 1.0, zorder=6 if opt else (5 if key == "density" else 3))
    ax.set_xlabel("Kapasitas perangkat = anggaran − biaya kabel (juta Rp)")
    ax.set_ylabel("Total manfaat")
    ax.set_title("Manfaat optimum dan greedy pada berbagai anggaran")
    ax.set_xticks(cap); tidy(ax)
    ax.legend(frameon=False, fontsize=9, loc="center right", bbox_to_anchor=(1.0, 0.64))
    save(fig, "fig2_sensitivitas.png")


# ---------------------------------------------------------------- 3. benchmark knapsack
def fig_bench_knapsack():
    b = load("bench.json")["knapsack"]
    n = [r["n"] for r in b]
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for name, key, col, mk in (("Brute force", "bruteforce", C1, "o"), ("DP (tabel 2D)", "dp", C2, "s"),
                               ("DP (1 baris)", "dp1d", C3, "^"), ("Greedy densitas", "greedy", C4, "D")):
        ax.errorbar(n, [max(r[key][0], 1e-8) for r in b], yerr=[r[key][1] for r in b], color=col,
                    marker=mk, markersize=6, linewidth=2, capsize=2.5, label=name,
                    markeredgecolor="white", markeredgewidth=1.0)
    ax.set_yscale("log")
    ax.set_xlabel("Jumlah perangkat (n)"); ax.set_ylabel("Waktu median (detik, skala log)")
    ax.set_title("Brute force tumbuh eksponensial; DP dan greedy hampir datar")
    ax.set_xticks(n); tidy(ax)
    ax.legend(frameon=False, fontsize=9, loc="center right")
    save(fig, "fig3_benchmark_knapsack.png")


# ---------------------------------------------------------------- 4. benchmark MST
def fig_bench_mst():
    d = load("bench.json")
    sm, bg = d["mst_small"], d["mst_big"]
    fig, axs = plt.subplots(1, 2, figsize=(10.6, 4.2))
    ax = axs[0]
    n = [r["n"] for r in sm]
    for name, key, col, mk in (("Brute force", "bruteforce", C1, "o"), ("Kruskal", "kruskal", C2, "s"),
                               ("Prim", "prim", C3, "^")):
        ax.plot(n, [r[key][0] for r in sm], color=col, marker=mk, markersize=6, linewidth=2, label=name,
                markeredgecolor="white", markeredgewidth=1.0)
    ax.set_yscale("log"); ax.set_xticks(n)
    ax.set_xlabel("Jumlah simpul (n), m = 2n"); ax.set_ylabel("Waktu median (detik, skala log)")
    ax.set_title("(a) Brute force vs Kruskal dan Prim"); tidy(ax)
    ax.legend(frameon=False, fontsize=9, loc="center right")
    ax = axs[1]
    n = [r["n"] for r in bg]
    for name, key, col, mk in (("Kruskal", "kruskal", C2, "s"), ("Prim", "prim", C3, "^")):
        ax.errorbar(n, [r[key][0] * 1000 for r in bg], yerr=[r[key][1] * 1000 for r in bg], color=col,
                    marker=mk, markersize=6, linewidth=2, capsize=2.5, label=name,
                    markeredgecolor="white", markeredgewidth=1.0)
    ax.set_xlabel("Jumlah simpul (n), m = 5n"); ax.set_ylabel("Waktu median (milidetik)")
    ax.set_title("(b) Kruskal vs Prim pada graf besar"); tidy(ax)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    save(fig, "fig4_benchmark_mst.png")


# ---------------------------------------------------------------- 5. studi kasus implementasi
def fig_impl():
    rows = load("impl.json")["rows"]
    names = ["Kruskal naif\n(sorted pada objek\ndataclass)", "Kruskal\n(kunci biaya,u,v)",
             "Kruskal\n(kunci biaya saja)", "Prim\n(heapq)"]
    vals = [r["median"] * 1000 for r in rows]
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    bars = ax.barh(range(len(vals)), vals, color=C1, height=0.55)
    for i, v in enumerate(vals):
        ax.text(v + max(vals) * 0.015, i, f"{v:.1f} ms", va="center", fontsize=9.5, color=INK)
    ax.set_yticks(range(len(vals))); ax.set_yticklabels(names, fontsize=9)
    ax.invert_yaxis(); ax.set_xlim(0, max(vals) * 1.18)
    ax.set_xlabel("Waktu median (milidetik), n = 5.000, m = 25.000")
    ax.set_title("Cara mengurutkan sisi mengubah peringkat Kruskal vs Prim")
    tidy(ax, "x")
    save(fig, "fig5_optimasi_implementasi.png")


# ---------------------------------------------------------------- 6. Monte Carlo
def fig_mc():
    rows = load("montecarlo.json")["rows"]
    kinds = {"uncorrelated": "Tak\nberkorelasi", "weakly": "Korelasi\nlemah", "strongly": "Korelasi\nkuat"}
    labels = [f"{kinds[r['kind']]}\n{int(r['cap_ratio']*100)}%" for r in rows]
    x = range(len(rows)); w = 0.26
    fig, axs = plt.subplots(1, 2, figsize=(11.4, 4.3))
    for ax, key, ttl, yl in ((axs[0], "mean_gap_pct", "(a) Rata-rata selisih dari optimum (%)", "Selisih rata-rata (%)"),
                             (axs[1], "fail_pct", "(b) Persentase instans yang tidak optimal", "Instans tidak optimal (%)")):
        for j, (name, k, col) in enumerate((("Greedy profit", "profit", C1), ("Greedy bobot", "weight", C2),
                                            ("Greedy densitas", "density", C3))):
            ax.bar([i + (j - 1) * w for i in x], [r[k][key] for r in rows], w * 0.88, color=col, label=name)
        ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=7.5)
        ax.set_xlabel("Jenis instans dan kapasitas (% dari total biaya)")
        ax.set_ylabel(yl); ax.set_title(ttl); tidy(ax)
    axs[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("Simulasi Monte Carlo: n = 50 perangkat, 300 instans per kondisi, pembanding = DP",
                 x=0.01, ha="left", fontsize=11, color=INK2)
    save(fig, "fig6_montecarlo.png")


# ---------------------------------------------------------------- 7. skalabilitas + memori
def fig_scale():
    s = load("scale.json")
    n = [r["n"] for r in s]
    fig, axs = plt.subplots(1, 2, figsize=(10.6, 4.2))
    ax = axs[0]
    for name, key, col, mk in (("DP (tabel 2D)", "dp2d", C2, "s"), ("DP (1 baris)", "dp1d", C3, "^"),
                               ("Greedy densitas", "greedy", C4, "D")):
        ax.plot(n, [max(r[key][0], 1e-8) * 1000 for r in s], color=col, marker=mk, markersize=6,
                linewidth=2, label=name, markeredgecolor="white", markeredgewidth=1.0)
    ax.set_yscale("log"); ax.set_xticks(n)
    ax.set_xlabel("Jumlah perangkat (n), W ≈ 4n"); ax.set_ylabel("Waktu median (milidetik, skala log)")
    ax.set_title("(a) Waktu"); tidy(ax); ax.legend(frameon=False, fontsize=9, loc="center right")
    ax = axs[1]
    ax.plot(n, [r["mem_dp2d_kb"] for r in s], color=C2, marker="s", markersize=6, linewidth=2,
            label="DP (tabel 2D)", markeredgecolor="white", markeredgewidth=1.0)
    ax.plot(n, [r["mem_dp1d_kb"] for r in s], color=C3, marker="^", markersize=6, linewidth=2,
            label="DP (1 baris)", markeredgecolor="white", markeredgewidth=1.0)
    ax.set_yscale("log"); ax.set_xticks(n)
    ax.set_xlabel("Jumlah perangkat (n), W ≈ 4n"); ax.set_ylabel("Memori puncak (KB, skala log)")
    ax.set_title("(b) Memori"); tidy(ax); ax.legend(frameon=False, fontsize=9, loc="center right")
    save(fig, "fig7_skalabilitas_memori.png")


def fig_score():  # garis putus-putus = skenario 150 juta (kapasitas 82)
    d = load("score_sensitivity.json"); rows = d["rows"]; caps = [r["capacity"] for r in rows]
    fig, axs = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axs[0]
    ax.plot(caps, [r["baseline_set_still_optimal_pct"] for r in rows], color=C1, marker="o", lw=2, ms=6)
    ax.set_title("(a) Himpunan optimum dasar masih optimal (%)"); ax.set_ylabel("Persentase dari 1.000 percobaan")
    ax2 = axs[1]
    for name, k, col, ls, mk in (("Greedy profit", "greedy_profit", C1, "-", "o"), ("Greedy bobot", "greedy_weight", C2, "-", "s"),
                                 ("Greedy densitas", "greedy_density", C3, ":", "D")):
        ax2.plot(caps, [r[k]["optimal_pct"] for r in rows], color=col, ls=ls, marker=mk, lw=2, ms=6,
                 mfc="white" if k == "greedy_density" else col, label=name)
    ax2.set_title("(b) Greedy menghasilkan solusi optimal (%)"); ax2.set_ylabel("Persentase dari 1.000 percobaan")
    ax2.legend(frameon=False, fontsize=9, loc="center right")
    for a in axs:
        a.axvline(82, color=BASE, lw=1, ls="--"); a.set_xlabel("Kapasitas perangkat (juta Rp)")
        a.set_ylim(-3, 105); tidy(a)
    save(fig, "fig8_sensitivitas_skor.png")


if __name__ == "__main__":
    for f in (fig_graph, fig_sensitivity, fig_bench_knapsack, fig_bench_mst, fig_impl, fig_mc, fig_scale, fig_score):
        f()
