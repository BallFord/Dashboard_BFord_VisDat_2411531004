"""Uji tugas otomatis (siklus 2): kelima tugas uji pengguna dijalankan skrip di browser.

Mengukur apakah jawaban kunci bisa ditemukan di layar, berapa klik yang dibutuhkan pada jalur terpendek,
dan berapa lama sampai jawaban tampil. Ini BUKAN pengganti uji dengan pengguna: waktu manusia membaca dan
mencari jalur tidak ikut terukur.

Butuh dashboard berjalan di http://localhost:8501 dan Playwright (pip install playwright; playwright install chromium).
Jalankan: python tests/uji_tugas_otomatis.py
Keluaran : docs/hasil_uji_tugas_otomatis.csv
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import metrics as M  # noqa: E402

URL = "http://localhost:8501/"
REPEAT = 3


def ready(pg):
    pg.wait_for_selector(".kpi-value", timeout=60000)
    pg.wait_for_timeout(800)


def kunci():
    d = M.load()
    dmin, dmax = d.orders["date"].min(), d.orders["date"].max()
    allb, cats, ch = list(d.branches["branch_id"]), list(M.CATEGORIES), list(M.CHANNELS)
    k1 = M.kpis(M.apply_filter(d, M.Filter(dmin, dmax, ["MDN-CBD"], cats, ch)))
    t1 = f"{k1['revenue_per_day'] / 1e6:.1f}".replace(".", ",")
    fd = M.apply_filter(d, M.Filter(dmin, dmax, ["BTM-HBR"], cats, ch))
    o = M.completed(fd.orders)
    dv = o[o["service_type"].eq("Delivery")]
    z = dv.groupby("zone_id").size().sort_values(ascending=False)
    t5 = fd.zones.set_index("zone_id").loc[z.index[0], "zone_label"]
    return {"T1": t1, "T2": "Fryer", "T3": "Selada romaine", "T4": "Truffle Brie Double", "T5": t5}


def sidebar(pg, label):
    pg.locator('[data-testid="stSidebarNav"] a', has_text=label).first.click()


def run_task(pg, tid, key):
    pg.goto(URL, wait_until="domcontentloaded")
    ready(pg)
    clicks = 0
    t0 = time.perf_counter()
    if tid == "T1":
        pg.locator(".st-key-f_branch input").click(); clicks += 1
        pg.locator('[role="option"]', has_text="Medan Office").first.click(); clicks += 1
        pg.keyboard.press("Escape")
        loc = pg.locator(".kpi", has_text="Pendapatan bersih / hari").locator(".kpi-value")
        pg.wait_for_function("k => [...document.querySelectorAll('.kpi-value')].some(e => e.textContent.startsWith(k))", arg=key, timeout=60000)
        found = loc.first.inner_text().startswith(key)
    elif tid == "T2":
        sidebar(pg, "Pesanan & Dapur"); clicks += 1
        loc = pg.locator(".card-insight", has_text="Fryer").first
        loc.wait_for(timeout=60000); found = True
    elif tid == "T3":
        sidebar(pg, "Inventaris"); clicks += 1
        loc = pg.locator(".card-insight", has_text=key).first
        loc.wait_for(timeout=60000); found = True
    elif tid == "T4":  # jawaban sudah tampil di panel insight Ringkasan tanpa klik
        loc = pg.locator(".ins", has_text="bermargin").first
        loc.wait_for(timeout=60000); found = key in loc.inner_text()
    else:  # T5
        pg.locator(".st-key-drill-BTM-HBR button").click(); clicks += 1
        loc = pg.locator(".card-insight", has_text="Zona tersibuk").first
        loc.wait_for(timeout=60000); found = key in loc.inner_text()
    dt = time.perf_counter() - t0
    return found, clicks, dt


def main():
    keys = kunci()
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1366, "height": 900})
        for tid, key in keys.items():
            for rep in range(REPEAT):
                try:
                    ok, clicks, dt = run_task(pg, tid, key)
                except Exception as e:  # dicatat sebagai gagal
                    ok, clicks, dt = False, None, None
                    print(tid, "error:", str(e)[:120])
                rows.append({"tugas": tid, "ulangan": rep + 1, "jawaban_kunci": key, "ditemukan": ok,
                             "klik": clicks, "detik_sampai_jawaban_tampil": None if dt is None else round(dt, 2)})
                print(rows[-1])
        b.close()
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "docs" / "hasil_uji_tugas_otomatis.csv", index=False)
    s = df.groupby("tugas").agg(berhasil=("ditemukan", "mean"), klik=("klik", "max"),
                                rata_detik=("detik_sampai_jawaban_tampil", "mean"),
                                maks_detik=("detik_sampai_jawaban_tampil", "max"))
    print(s)


if __name__ == "__main__":
    main()
