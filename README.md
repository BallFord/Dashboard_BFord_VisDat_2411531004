# BFord Burger & Grill: Dashboard Operasional dan Profitabilitas

Proyek Akhir mata kuliah **Visualisasi Data (DIF61143)**, Program Studi S1 Informatika, Fakultas Teknologi Informasi,
Universitas Andalas. Dosen pengampu: Dr. Derisma, MT.

Disusun oleh **Iqbal Miftahul Fikri** (2411531004).

BFord adalah restoran fiktif casual dining burger dan grill bergaya Amerika dengan lima cabang di Pekanbaru, Medan,
dan Batam. Dashboard ini mengubah data operasional sintetis 35 hari (6 Oktober–9 November 2026) menjadi 13
visualisasi utama, 8 KPI bertarget, dan panel insight otomatis.

## Isi repositori

```
data/raw/        data mentah hasil generator (sengaja berisi masalah kualitas data)
data/clean/      data bersih + cleaning_log.csv + delivery_zones.geojson
src/             generate_data.py, cleaning.py, metrics.py, charts.py, theme.py, make_logo.py
notebooks/       01_eda_bford.ipynb (EDA + kode dan interpretasi setiap visualisasi)
app/             main.py (Streamlit), ui.py, views/ (8 halaman)
assets/          logo SVG, font Outfit & DM Sans, style.css
reports/figures/ gambar grafik dan tangkapan layar
docs/            hasil validasi KPI, uji fungsional, uji kinerja, audit UI, rekap uji pengguna (xlsx)
tests/           validate_kpi.py, test_functional.py, perf.py, audit_ui.py
```

## Menjalankan

Butuh Python 3.11, 3.12, atau 3.13.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/main.py
```

Buka `http://localhost:8501`. Data bersih sudah disertakan. Untuk membangkitkan ulang data dari awal:

```bash
python src/generate_data.py   # data/raw, seed 2026
python src/cleaning.py        # data/clean + log
```

## Pengujian

```bash
python tests/validate_kpi.py      # 50 perbandingan KPI dashboard vs SQL manual
python tests/test_functional.py   # 13 skenario uji fungsional (streamlit AppTest)
python tests/perf.py              # waktu komputasi; tambah --browser bila Playwright terpasang
python tests/audit_ui.py          # kontras warna; tambah --browser untuk uji keyboard
```

## Modul dashboard

| Halaman | Isi utama |
|---|---|
| Ringkasan | 8 KPI bertarget, pendapatan harian vs target, insight otomatis (7 aturan), peta kepadatan, tabel cabang + drill-down |
| Penjualan | V-01 area kanal, V-02 Pareto menu (klik untuk drill-down menu), V-03 kalender pendapatan |
| Pesanan & Dapur | V-04 station penyebab keterlambatan, V-05 violin waktu persiapan, heatmap jam |
| Meja | V-06 okupansi per jam, heatmap okupansi |
| Inventaris | V-07 bullet chart waste, V-08 jam stok patty habis |
| Food Cost & Profit | V-09 scatter margin vs volume, V-10 waterfall laba |
| Delivery & Kanal Online | V-11 treemap keluhan, V-12 sankey alur pesanan, V-13 choropleth zona delivery |
| Detail Cabang | drill-down satu cabang |

Filter global: periode, cabang, kategori menu, kanal.

## Catatan data

Seluruh data adalah data sintetis buatan `src/generate_data.py` (numpy, seed 2026). Nama cabang, menu, staf, dan
ulasan bersifat fiktif. Peta dasar © CARTO dan © OpenStreetMap contributors; zona delivery berupa grid heksagon
buatan, bukan batas wilayah resmi.
