"""Uji fungsional dashboard dengan streamlit.testing (AppTest), tanpa browser.

Jalankan: python tests/test_functional.py
Keluaran : docs/hasil_uji_fungsional.csv
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import time
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "main.py")
RESULTS = []


def kpi_html(at) -> str:
    return " ".join(m.value for m in at.markdown if "kpi-grid" in str(m.value))


def first_kpi_value(at, label: str) -> str:
    h = kpi_html(at)
    m = re.search(re.escape(label) + r'</span>.*?<div class="kpi-value">([^<]+)<', h)
    return m.group(1) if m else ""


def record(tid, skenario, langkah, harapan, aktual, ok):
    RESULTS.append({"id": tid, "skenario": skenario, "langkah": langkah, "hasil_diharapkan": harapan,
                    "hasil_aktual": aktual, "status": "Lulus" if ok else "Gagal"})
    print(f"{tid} {'LULUS' if ok else 'GAGAL'}  {skenario}: {aktual}")


def fresh(page: str | None = None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    if page:
        at.switch_page(page)
        at.run()
    return at


def main():
    t0 = time.time()
    at = fresh()
    base_rev = first_kpi_value(at, "Pendapatan bersih / hari")
    base_ins = sum("ins " in str(m.value) for m in at.markdown)
    record("T-01", "Aplikasi termuat tanpa error", "Buka halaman Ringkasan",
           "Tidak ada exception; 8 kartu KPI tampil", f"exception={len(at.exception)}, KPI rev={base_rev}",
           len(at.exception) == 0 and base_rev != "")

    # T-02 filter tanggal
    at.date_input(key="f_period").set_value((dt.date(2026, 10, 20), dt.date(2026, 10, 26))).run()
    v = first_kpi_value(at, "Pendapatan bersih / hari")
    record("T-02", "Filter periode", "Ubah periode ke 20-26 Okt", "KPI pendapatan/hari berubah",
           f"{base_rev} jt -> {v} jt", v not in ("", base_rev))

    # T-03 filter cabang
    at = fresh()
    at.multiselect(key="f_branch").set_value(["MDN-CBD"]).run()
    v = first_kpi_value(at, "Pendapatan bersih / hari")
    record("T-03", "Filter cabang", "Pilih hanya Medan Office", "KPI berubah dan tabel cabang hanya 1 baris",
           f"{base_rev} jt -> {v} jt; tombol drill = {sum(1 for b in at.button if str(b.key).startswith('drill-'))}",
           v not in ("", base_rev) and sum(1 for b in at.button if str(b.key).startswith('drill-')) == 1)

    # T-04 filter kategori
    at = fresh()
    at.multiselect(key="f_cat").set_value(["Kopi"]).run()
    v = first_kpi_value(at, "Margin kotor")
    record("T-04", "Filter kategori menu", "Pilih hanya kategori Kopi", "Margin kotor naik (kopi bermargin tinggi)",
           f"margin kotor = {v}%", v != "" and float(v.replace(",", ".")) > 60)

    # T-05 filter kanal
    at = fresh()
    at.multiselect(key="f_channel").set_value(["Kasir", "QR Meja"]).run()
    v = first_kpi_value(at, "Antar tepat waktu")
    record("T-05", "Filter kanal", "Pilih Kasir dan QR Meja saja", "KPI delivery menjadi 0 karena tidak ada delivery",
           f"antar tepat waktu = {v}%", v in ("0,0",))

    # T-06 peringatan margin rendah
    at = fresh()
    txt = " ".join(str(m.value) for m in at.markdown)
    ok = "menu bermargin &lt; 25%" in txt or "menu bermargin < 25%" in txt
    record("T-06", "Peringatan margin rendah", "Buka Ringkasan dengan semua data",
           "Muncul Low Margin Alert berisi 3 burger premium", "alert tampil" if ok else "alert tidak tampil", ok)

    # T-07 insight ikut filter
    at.multiselect(key="f_cat").set_value(["Kopi", "Dessert"]).run()
    txt = " ".join(str(m.value) for m in at.markdown)
    ok = "bermargin &lt; 25%" not in txt and "bermargin < 25%" not in txt
    record("T-07", "Insight mengikuti filter", "Pilih kategori Kopi + Dessert",
           "Low Margin Alert hilang", "alert hilang" if ok else "alert masih ada", ok)

    # T-08 tampilan awal = seluruh data; pilihan kosong berarti semua
    at = fresh()
    st0 = at.session_state
    awal = (list(st0["f_branch"]), list(st0["f_cat"]), list(st0["f_channel"]))
    at.multiselect(key="f_branch").set_value(["MDN-CBD"]).run()
    at.multiselect(key="f_branch").set_value([]).run()
    v = first_kpi_value(at, "Pendapatan bersih / hari")
    txt = " ".join(str(m.value) for m in at.markdown)
    ok = awal == ([], [], []) and v == base_rev and "semua cabang" in txt and not at.exception
    record("T-08", "Tampilan awal semua data", "Buka dashboard tanpa memilih apa pun; pilih satu cabang lalu kosongkan lagi",
           "Placeholder 'Semua cabang/kategori/kanal'; KPI sama dengan seluruh data, tidak kosong",
           f"pilihan awal kosong={awal == ([], [], [])}; KPI = {v} jt", ok)

    # T-09 reset
    at.segmented_control(key="f_preset").set_value("7 hari").run()
    at.multiselect(key="f_cat").set_value(["Kopi"]).run()
    at.button(key="btn-reset").click().run()
    v = first_kpi_value(at, "Pendapatan bersih / hari")
    record("T-09", "Tombol Reset", "Pilih 7 hari + kategori Kopi, lalu klik Reset", "Semua filter kembali, KPI kembali ke nilai awal",
           f"KPI = {v} jt, periode = {at.session_state['f_preset']}", v == base_rev and at.session_state["f_preset"] == "Semua data")

    # T-10 drill-down cabang
    at = fresh()
    at.button(key="drill-BTM-HBR").click().run()
    sel = [s for s in at.selectbox if s.key == "detail_branch"]
    record("T-10", "Drill-down ke Detail Cabang", "Klik tombol 'Batam Harbour →' di tabel cabang",
           "Pindah ke halaman Detail Cabang dengan Batam Harbour terpilih",
           f"selectbox detail = {sel[0].value if sel else 'tidak ada'}", bool(sel) and sel[0].value == "BTM-HBR")

    # T-11 semua halaman tanpa error
    pages = ["views/penjualan.py", "views/dapur.py", "views/meja.py", "views/inventaris.py", "views/profit.py",
             "views/delivery.py", "views/detail_cabang.py"]
    errs = {}
    for p in pages:
        a = fresh(p)
        errs[p.split("/")[1]] = len(a.exception)
    record("T-11", "Navigasi semua halaman", "Buka 7 halaman lain lewat navigasi", "Semua halaman termuat tanpa exception",
           ", ".join(f"{k}:{v}" for k, v in errs.items()), sum(errs.values()) == 0)

    # T-12 peta: ganti ukuran
    a = fresh("views/delivery.py")
    ok = any(getattr(w, "key", None) == "map_branch" for w in a.selectbox)
    a.selectbox(key="map_branch").set_value("MDN-CBD").run()
    record("T-12", "Kontrol peta", "Ganti cabang peta ke Medan Office", "Peta dirender ulang tanpa error",
           f"exception={len(a.exception)}", ok and not a.exception)

    # T-13 unduh CSV
    a = fresh()
    dl = [e for e in a.get("download_button")]
    record("T-13", "Tombol unduh CSV", "Cari tombol aksi utama di header", "Tombol 'Unduh data (CSV)' tersedia",
           f"{len(dl)} tombol unduh", len(dl) == 1)

    # T-14 rentang cepat periode
    a = fresh()
    hasil = {}
    for label, n in [("7 hari", 7), ("14 hari", 14), ("30 hari", 30)]:
        a.segmented_control(key="f_preset").set_value(label).run()
        s0, e0 = a.session_state["f_period"]
        hasil[label] = ((e0 - s0).days + 1, e0 == dt.date(2026, 11, 9))
    a.segmented_control(key="f_preset").set_value("Semua data").run()
    s0, e0 = a.session_state["f_period"]
    ok = all(v[0] == n and v[1] for v, n in zip(hasil.values(), [7, 14, 30])) and (s0, e0) == (dt.date(2026, 10, 6), dt.date(2026, 11, 9))
    record("T-14", "Rentang cepat periode", "Klik 7 hari, 14 hari, 30 hari, lalu Semua data",
           "Tanggal berubah ke 7/14/30 hari terakhir (berakhir 9/11) lalu kembali ke 6/10-9/11",
           ", ".join(f"{k}: {v[0]} hari" for k, v in hasil.items()) + f"; semua data: {s0:%d/%m}-{e0:%d/%m}", ok and not a.exception)

    out = pd.DataFrame(RESULTS)
    (ROOT / "docs").mkdir(exist_ok=True)
    out.to_csv(ROOT / "docs" / "hasil_uji_fungsional.csv", index=False)
    print(f"\n{(out.status == 'Lulus').sum()}/{len(out)} lulus dalam {time.time() - t0:.0f} detik")


if __name__ == "__main__":
    main()
