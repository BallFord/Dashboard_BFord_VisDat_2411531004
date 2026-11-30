"""Uji kinerja.

1) Waktu komputasi sisi server (muat CSV, filter, KPI, insight, 13 grafik) diukur 5 kali.
2) Waktu muat halaman di browser (opsional, butuh `pip install playwright` + `playwright install chromium`
   dan dashboard yang sedang berjalan di http://localhost:8501).

Jalankan: python tests/perf.py [--browser]
Keluaran : docs/hasil_uji_kinerja.csv
"""
from __future__ import annotations

import statistics as stt
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import charts as C  # noqa: E402
from src import metrics as M  # noqa: E402

rows = []


def server_side():
    t = time.perf_counter()
    d = M.load()
    t_load = time.perf_counter() - t
    f = M.Filter(pd.Timestamp("2026-10-06"), pd.Timestamp("2026-11-09"), list(d.branches.branch_id), M.CATEGORIES, M.CHANNELS)
    times = {"filter+KPI+insight": [], "13 grafik utama": []}
    for _ in range(5):
        t = time.perf_counter()
        fd = M.apply_filter(d, f)
        M.kpis(fd)
        M.insights(fd)
        times["filter+KPI+insight"].append(time.perf_counter() - t)
        t = time.perf_counter()
        for fn in [C.v01_revenue_area, C.v02_pareto, C.v03_calendar, C.v04_bottleneck_stacked, C.v05_prep_violin,
                   C.v06_occupancy_line, C.v07_waste_bullet, C.v08_stockout_dots, C.v09_margin_scatter, C.v10_waterfall,
                   C.v11_complaint_treemap, C.v12_sankey]:
            fn(fd)
        C.v13_zone_map(fd, branch="PKU-MAL")
        times["13 grafik utama"].append(time.perf_counter() - t)
    rows.append({"jenis": "server", "objek": "muat 11 CSV bersih", "n": 1, "rata_detik": round(t_load, 2),
                 "maks_detik": round(t_load, 2), "catatan": f"{len(d.orders):,} pesanan, {len(d.items):,} item"})
    for k, v in times.items():
        rows.append({"jenis": "server", "objek": k, "n": len(v), "rata_detik": round(stt.mean(v), 2),
                     "maks_detik": round(max(v), 2), "catatan": "semua data, tanpa cache"})


def browser():
    from playwright.sync_api import sync_playwright
    pages = ["", "penjualan", "dapur", "meja", "inventaris", "profit", "delivery", "detail_cabang"]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for rep in range(3):
            pg = b.new_page(viewport={"width": 1440, "height": 900})
            for name in pages:
                t = time.perf_counter()
                pg.goto(f"http://localhost:8501/{name}", wait_until="domcontentloaded")
                pg.wait_for_selector('[data-testid="stPlotlyChart"], .empty', timeout=60000)
                # tunggu skrip selesai (indikator status hilang)
                pg.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=60000)
                rows.append({"jenis": "browser", "objek": name or "ringkasan", "n": rep + 1,
                             "rata_detik": round(time.perf_counter() - t, 2), "maks_detik": None,
                             "catatan": "kunjungan pertama (cache dingin)" if rep == 0 else "cache hangat"})
            pg.close()
        b.close()


if __name__ == "__main__":
    server_side()
    if "--browser" in sys.argv:
        browser()
    out = pd.DataFrame(rows)
    if "--browser" in sys.argv:
        br = out[out.jenis == "browser"]
        summ = br.groupby("objek")["rata_detik"].agg(["mean", "max"]).round(2).reset_index()
        summ.columns = ["objek", "rata_detik", "maks_detik"]
        summ.insert(0, "jenis", "browser (3 kali)")
        summ["n"] = 3
        summ["catatan"] = "1440x900, Chromium headless"
        out = pd.concat([out[out.jenis == "server"], summ, br])
    (ROOT / "docs").mkdir(exist_ok=True)
    out.to_csv(ROOT / "docs" / "hasil_uji_kinerja.csv", index=False)
    print(out.to_string(index=False))
