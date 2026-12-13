"""Dataset studi kasus UAD Kampus 4.

Sumber dan status data:
- KOORDINAT: diambil dari Google Maps (klik kanan pada atap bangunan).
- JALUR: 16 pasangan gedung berjarak <= 150 m; rute diasumsikan mengikuti jalan
  kampus (dinilai dari peta dan citra satelit, belum disurvei di lapangan).
- HARGA_PER_M, FAKTOR_JALUR, ANGGARAN: ASUMSI skenario (galian, kabel + pemasangan).
- PERANGKAT: harga sebagian terverifikasi (toko online), sebagian perkiraan; skor manfaat
  dihitung dari rubrik tiga kriteria (K + C + D) yang dinilai peneliti.
"""
from __future__ import annotations

import math

from .graph import Edge, Graph
from .knapsack import Item

HARGA_PER_M = 0.10    # juta Rp per meter (galian Rp100.000/m, sudah termasuk kabel; asumsi)
FAKTOR_JALUR = 1.25   # rute mengikuti jalan, tidak lurus (asumsi)
ANGGARAN = 150        # juta Rp (skenario)

KOORDINAT = {
    "A": ("Gedung Utama", (-7.833115249125671, 110.38322425713794)),
    "B": ("Lab Terpadu", (-7.83274424820491, 110.38306131195941)),
    "C": ("Fakultas Kedokteran", (-7.832914387650996, 110.38212531912967)),
    "D": ("Pesantren Putra", (-7.833582513246324, 110.38197695595247)),
    "E": ("Pesantren Putri", (-7.833516959136994, 110.38235308931371)),
    "F": ("Klinik dan Apotek", (-7.833586437790836, 110.38147699376222)),
    "G": ("Islamic Center", (-7.834424372207817, 110.38296685394228)),
    "H": ("Museum Muhammadiyah", (-7.834449893026201, 110.3838985532269)),
}

_LAT0, _LON0 = -7.8330, 110.3820
# koordinat lokal dalam meter (x ke timur, y ke utara) untuk penggambaran
GEDUNG = {
    k: (nama, (round((lon - _LON0) * 110400), round((lat - _LAT0) * 111320)))
    for k, (nama, (lat, lon)) in KOORDINAT.items()
}

JALUR = [("D", "E"), ("A", "B"), ("F", "D"), ("C", "E"), ("C", "D"), ("F", "E"),
         ("G", "H"), ("C", "F"), ("B", "C"), ("A", "E"), ("B", "E"), ("G", "E"),
         ("A", "C"), ("G", "D"), ("A", "D"), ("A", "G")]

# Rubrik skor manfaat = K + C + D, masing-masing 1-3:
#   K kritikalitas (3: tanpa perangkat ini layanan inti atau keamanan jaringan terhenti/terbuka),
#   C cakupan pengguna (3: seluruh kampus; 2: beberapa gedung; 1: satu gedung atau fungsi khusus),
#   D keterkaitan (3: banyak perangkat lain bergantung padanya; 1: berdiri sendiri).
# (nama, harga juta Rp, K, C, D). Harga: sebagian terverifikasi dari toko online, sebagian perkiraan.
_RUBRIK = [
    ("Switch-Agregasi-10G", 7, 3, 3, 3), ("Switch-PoE-24", 8, 2, 2, 3),
    ("Firewall-FG60F-UTM4th", 80, 3, 3, 2), ("AP-Indoor-x5", 11, 2, 2, 1),
    ("AP-Indoor-x10", 21, 2, 3, 1), ("AP-Outdoor-x3", 6, 1, 2, 1),
    ("SFP-PatchCord", 4, 3, 3, 2), ("CCTV-IP-x4-NVR", 3, 1, 2, 1),
    ("UPS-Rack-1kVA", 8, 2, 2, 2), ("Rak-PatchPanel-UTP", 5, 2, 1, 2),
    ("Server-Monitoring", 6, 1, 2, 1), ("NAS-2Bay", 6, 1, 1, 1),
]
PERANGKAT = [Item(n, h, k + c + d) for n, h, k, c, d in _RUBRIK]


def _haversine(a: tuple[float, float], b: tuple[float, float]) -> float:
    r = 6371000.0
    f1, l1, f2, l2 = map(math.radians, (*a, *b))
    h = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def panjang(u: str, v: str) -> int:
    """Panjang rute kabel (m) = jarak garis lurus x faktor jalur."""
    return round(_haversine(KOORDINAT[u][1], KOORDINAT[v][1]) * FAKTOR_JALUR)


def build_graph() -> Graph:
    edges = [Edge(round(panjang(u, v) * HARGA_PER_M), u, v, panjang(u, v)) for u, v in JALUR]
    return Graph(sorted(GEDUNG), edges)
