"""Menyusun notebooks/01_eda_bford.ipynb (jalankan sekali, lalu eksekusi notebook)."""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []


def md(s):
    C.append(nbf.v4.new_markdown_cell(s.strip()))


def code(s):
    C.append(nbf.v4.new_code_cell(s.strip()))


md("""
# EDA dan Visualisasi BFord Burger & Grill

Notebook ini berisi eksplorasi data, ringkasan pembersihan, dan kode setiap visualisasi utama (V-01 sampai V-13)
beserta interpretasinya. Semua grafik memakai fungsi yang sama dengan dashboard (`src/charts.py`), sehingga angka di
notebook dan dashboard identik.

Urutan menjalankan dari folder proyek:
1. `python src/generate_data.py` (data mentah, seed 2026)
2. `python src/cleaning.py` (data bersih + log)
3. notebook ini
""")
code("""
import sys, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.io as pio
from IPython.display import Image, display

import metrics as M
import charts as CH
from theme import BRAND, BRANCH_COLORS, BRANCH_SHORT

FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "figure.dpi": 110})
sns.set_palette([BRAND["primary"], "#2F6FDE", "#C98A12", "#8E5BD9", "#D9486F"])

def show(fig, name, width=1000, height=None):
    \"\"\"Simpan PNG ke reports/figures lalu tampilkan. Bila kaleido/Chrome tidak tersedia, tampilkan interaktif.\"\"\"
    try:
        fig.update_layout(paper_bgcolor="white")
        path = FIG / f"{name}.png"
        fig.write_image(path, width=width, height=height or fig.layout.height or 420, scale=2)
        display(Image(filename=str(path), width=width))
    except Exception as e:  # kaleido belum terpasang
        print("PNG tidak dibuat:", type(e).__name__)
        fig.show()

d = M.load()
print({k: len(getattr(d, k)) for k in ["orders", "items", "menu", "inventory", "feedback", "zones", "tables", "staff", "branches"]})
""")

md("## 1. Struktur data (info dan describe)")
code("""
d.orders.info()
""")
code("""
d.orders[["net_amount", "n_items", "prep_minutes", "delivery_minutes", "distance_km", "seat_minutes"]].describe().round(2)
""")
md("""
**Temuan awal.** Nilai pesanan bersih berkisar puluhan ribu sampai beberapa ratus ribu rupiah dengan median Rp138 ribu, sehingga distribusinya condong ke kanan (pesanan rombongan dan steak). Waktu persiapan berpusat di 10-11
menit tetapi ekor atasnya panjang. Kolom delivery_minutes dan distance_km hanya terisi untuk pesanan delivery,
seat_minutes hanya untuk dine-in, sehingga nilai kosong di kolom itu wajar (bukan masalah kualitas).
""")

md("## 2. Ringkasan pembersihan data")
code("""
d.log[["tabel", "masalah", "jumlah_ditemukan", "teknik", "sisa_masalah", "baris_setelah"]]
""")
code("""
raw = pd.read_csv(ROOT / "data/raw/orders.csv")
clean = d.orders
pd.DataFrame({
    "mentah": [len(raw), raw.duplicated().sum(), raw["prep_minutes"].isna().sum(), (raw["prep_minutes"] > 120).sum(), raw["channel"].nunique()],
    "bersih": [len(clean), clean.duplicated().sum(), clean["prep_minutes"].isna().sum(), (clean["prep_minutes"] > 120).sum(), clean["channel"].nunique()],
}, index=["baris", "duplikat", "prep kosong", "prep > 120 menit", "label kanal unik"])
""")

md("## 3. Distribusi awal (Matplotlib dan Seaborn)")
code("""
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
done = M.completed(d.orders)
sns.histplot(done["net_amount"] / 1000, bins=50, ax=ax[0], color=BRAND["primary"])
ax[0].set(title="Nilai pesanan bersih", xlabel="Rp ribu", ylabel="jumlah pesanan")
sns.kdeplot(data=done, x="prep_minutes", hue="service_type", ax=ax[1], common_norm=False, fill=False, linewidth=2)
ax[1].axvline(15, ls=":", c=BRAND["danger"]); ax[1].set(title="KDE waktu persiapan", xlabel="menit")
sns.boxplot(data=done, x="branch_id", y="prep_minutes", ax=ax[2], color="#A7E8B6", fliersize=1)
ax[2].set(title="Waktu persiapan per cabang", xlabel="", ylabel="menit")
ax[2].set_xticks(range(5)); ax[2].set_xticklabels([BRANCH_SHORT[b].replace(" ", "\\n") for b in sorted(done.branch_id.unique())])
plt.tight_layout(); plt.savefig(FIG / "eda_distribusi.png", dpi=160, bbox_inches="tight"); plt.show()
""")
md("""
Nilai pesanan condong ke kanan. KDE memperlihatkan puncak delivery bergeser ke kanan dibanding dine-in dan ekornya
melewati garis target 15 menit. Box plot memperlihatkan Medan Office punya sebaran paling lebar karena puncak makan
siang kantor.
""")
code("""
num = done[["net_amount", "n_items", "prep_minutes", "online_load_20m", "delivery_minutes", "distance_km"]]
fig, ax = plt.subplots(figsize=(7, 5))
sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="Greens", vmin=-1, vmax=1, ax=ax, cbar_kws={"shrink": .7})
ax.set_title("Korelasi antarvariabel numerik")
plt.tight_layout(); plt.savefig(FIG / "eda_korelasi.png", dpi=160, bbox_inches="tight"); plt.show()
""")
md("""
Korelasi nilai pesanan dan jumlah item (0,84) wajar. Yang lebih penting: jarak dan waktu antar berkorelasi 0,69,
beban pesanan online 20 menit terakhir dan waktu persiapan 0,50, serta waktu persiapan dan waktu antar 0,40. Rantai
beban online → dapur lambat → antar lama ini menjadi dasar PB-04 dan PB-13.
""")

viz = [
    ("V-01", "PB-01", "v01_revenue_area", "CH.v01_revenue_area(d)", "Area bertumpuk", None,
     "Lapisan online (GoFood, GrabFood, ShopeeFood, web) menebal dari minggu ke minggu, sedangkan lapisan gerai relatif datar. "
     "ShopeeFood tumbuh paling cepat antara paruh pertama dan kedua periode (sekitar +37%). Lonjakan pada akhir Oktober "
     "bertepatan dengan periode gajian."),
    ("V-02", "PB-02", "v02_pareto", "CH.v02_pareto(d)", "Pareto (batang horizontal, satu sumbu)", 640,
     "15 dari 31 menu menyumbang 80% pendapatan. Ketiga burger premium masuk kelompok ini, sehingga margin rendah "
     "mereka (V-09) berdampak besar pada laba."),
    ("V-03", "PB-03", "v03_calendar", "CH.v03_calendar(d)", "Heatmap kalender", None,
     "Hari tergelap berada pada 30 Oktober-3 November (gajian). Hari gajian rata-rata 15% lebih tinggi daripada hari lain. "
     "Promo Rabu menaikkan volume burger tetapi diskon 20% membuat kenaikan pendapatannya kecil (sekitar +3%)."),
    ("V-04", "PB-04", "v04_bottleneck_stacked", "CH.v04_bottleneck_stacked(d)", "Bar bertumpuk", None,
     "Saat 0-2 pesanan online masuk dalam 20 menit, hanya 3% pesanan terlambat. Pada 10+ pesanan, 76% terlambat dan "
     "seluruh penyebabnya Fryer dan Assembly. Grill hampir tidak berperan pada beban tinggi."),
    ("V-05", "PB-05", "v05_prep_violin", "CH.v05_prep_violin(d)", "Violin + box", None,
     "Median semua layanan di bawah target, tetapi drive-thru (target 12 menit) dan delivery punya ekor atas paling panjang. "
     "Drive-thru paling sering melewati target (13%)."),
    ("V-06", "PB-06", "v06_occupancy_line", "CH.v06_occupancy_line(d)", "Line", None,
     "Medan Office penuh pada 12.30-13.30 (58%) lalu turun tajam. Pekanbaru Mall memuncak pukul 19.30-20.30. "
     "Pukul 14.00-16.00 semua cabang berada di bawah 30%."),
    ("V-07", "PB-07", "v07_waste_bullet", "CH.v07_waste_bullet(d)", "Bullet chart", None,
     "Selada (13,2%) dan roti brioche (11,1%) melewati batas 8%. Bahan lain di bawah 6%. Nilai waste kedua bahan "
     "Rp23,1 juta atau 38% total waste."),
    ("V-08", "PB-08", "v08_stockout_dots", "CH.v08_stockout_dots(d)", "Dot plot", None,
     "15 dari 19 kejadian patty habis jatuh pada Sabtu, sebagian besar pukul 18.00-21.00. Batam Harbour paling sering "
     "(6 kali)."),
    ("V-09", "PB-09", "v09_margin_scatter", "CH.v09_margin_scatter(d)", "Scatter (bubble)", None,
     "Tiga burger premium berada di kiri garis 25%: Truffle Brie Double 16,6%, Wagyu Smash Royale 21,8%, Black Angus "
     "Gruyere 22,8%. Volumenya tidak kecil (sekitar 2.400-3.100 porsi per menu)."),
    ("V-10", "PB-10", "v10_waterfall", "CH.v10_waterfall(d)", "Waterfall", None,
     "Dari penjualan kotor Rp4,58 miliar, food cost menyerap Rp2,03 miliar. Laba operasional estimasi Rp905 juta (20% "
     "pendapatan bersih). Komisi platform Rp392 juta hampir sebesar sewa seluruh cabang."),
    ("V-11", "PB-11", "v11_complaint_treemap", "CH.v11_complaint_treemap(d)", "Treemap (kualitatif)", None,
     "Aspek pengantaran menguasai 83% keluhan. Makanan dingin sendiri 62%. Keluhan rasa dan porsi kecil."),
    ("V-12", "PB-12", "v12_sankey", "CH.v12_sankey(d)", "Sankey (kualitatif)", 480,
     "Delivery menjadi simpul terbesar (12.155 pesanan) dan menyumbang aliran terbesar ke status 'Selesai terlambat'. "
     "Pesanan batal karena stok habis (105) tersebar di semua layanan dan hampir seluruhnya terjadi Sabtu malam."),
]
for code_v, pb, fname, call, kind, h, interp in viz:
    md(f"## {code_v} · {pb} · {kind}")
    code(f"fig = {call}\nshow(fig, '{fname}'{', height=' + str(h) if h else ''})")
    md(f"**Interpretasi.** {interp}")

md("## V-13 · PB-13 · Peta choropleth zona delivery (geografis)")
code("""
# Dashboard memakai peta dasar CARTO (perlu internet). Untuk ekspor statis di sini dipakai latar gelap polos.
for b in ["PKU-MAL", "MDN-CBD"]:
    fig = CH.v13_zone_map(d, "orders", style=CH.OFFLINE_DARK_STYLE, branch=b)
    fig.update_layout(paper_bgcolor="#101512")
    try:
        fig.write_image(FIG / f"v13_map_{b}.png", width=900, height=520, scale=2)
        display(Image(filename=str(FIG / f"v13_map_{b}.png"), width=700))
    except Exception as e:
        print(type(e).__name__); fig.show()
""")
code("""
dv = M.completed(d.orders).query("service_type == 'Delivery'")
z = dv.groupby(["branch_id", "zone_id"]).agg(pesanan=("order_id", "size"), menit=("delivery_minutes", "mean")).reset_index()
z = z.merge(d.zones[["zone_id", "zone_label", "distance_km"]], on="zone_id")
z.sort_values("pesanan", ascending=False).groupby("branch_id").head(2).round(1)
""")
md("""
**Interpretasi.** Heksagon paling terang berada pada radius 1-3 km dari cabang dan mengikuti zona hunian padat. Rata-rata waktu
antar naik dari 29,7 menit (1-2 km) menjadi 41,8 menit (4-5 km) dan 45,3 menit (di atas 5 km), sehingga zona terluar
paling berisiko menghasilkan makanan dingin.
""")
md("## Grafik pendukung")
code("""
show(CH.s03_delivery_trend(d), "s03_delivery_trend")
show(CH.s01_hour_heatmap(d), "s01_hour_heatmap")
""")
md("""
Rating delivery turun dari 3,9 pada pekan 12-18 Oktober ke kisaran 3,6-3,7 pada pekan-pekan berikutnya (Senin
9 November hanya 3,4), sementara layanan lain stabil di 4,4-4,6. Heatmap jam memperlihatkan dua puncak harian (12.00 dan 18.00-19.00) dan puncak malam akhir pekan.
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
Path(__file__).with_name("01_eda_bford.ipynb").write_text(nbf.writes(nb), encoding="utf-8")
print("notebook dibuat")
