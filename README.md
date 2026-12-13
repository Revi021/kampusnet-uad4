# kampusnet

Perencanaan jaringan kabel antar gedung (MST) lalu pemilihan perangkat (knapsack 0/1).
Koordinat gedung dari Google Maps; biaya per meter, harga perangkat, skor manfaat, dan anggaran di kampusnet/data_uad4.py masih ASUMSI SEMENTARA.

    python3 -m pytest
    python3 experiments.py
    python3 figures.py
    python3 -m kampusnet --mst kruskal --kp dp --budget 155

Kebutuhan: Python 3.10+, pytest; numpy dan matplotlib untuk figures.py.

Uji kepekaan skor (Bagian 5.7): `python3 experiments.py score` lalu `python3 figures.py`.
