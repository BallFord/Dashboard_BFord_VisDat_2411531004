"""Generator data sintetis BFord Burger & Grill.

Periode : 6 Oktober - 9 November 2026 (35 hari)
Seed    : 2026 (numpy.random.default_rng)
Keluaran: data/raw/*.csv (sudah berisi masalah kualitas data yang disengaja)

Pola yang dimodelkan
- Profil jam per tipe cabang: mal (malam akhir pekan), kampus, kantor
  (puncak makan siang hari kerja), drive-thru (pagi dan pulang kerja),
  pelabuhan (mengikuti jadwal kapal feri).
- Efek tanggal gajian (25-28 dan 1-3), hari hujan (dine-in turun,
  delivery naik dan lebih lambat), promo "Rabu Burger Hemat" (diskon 20%).
- Pesanan online tumbuh sekitar 1% per hari selama periode.

Masalah bisnis yang sengaja ditanam
1. Station Fryer dan Assembly melambat saat pesanan online menumpuk.
2. Tiga burger premium (wagyu / keju impor) bermargin di bawah 25%.
3. Waste roti burger dan selada tinggi.
4. Stok patty sapi habis pada Sabtu malam (tidak ada kiriman hari Sabtu).
5. Rating delivery turun karena makanan dingin atau terlambat.

Jalankan: python src/generate_data.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
START, END = "2026-10-06", "2026-11-09"

rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- cabang
BRANCHES = pd.DataFrame([
    # id, nama, kota, karakter, lat, lon, buka, tutup, meja, basis pesanan/hari, porsi online, sewa/bulan
    ["PKU-MAL", "BFord Pekanbaru Sudirman Mall", "Pekanbaru", "Mal", 0.50710, 101.44780, 10, 22, 22, 150, 0.36, 95_000_000],
    ["PKU-PNM", "BFord Pekanbaru Panam Campus", "Pekanbaru", "Dekat kampus", 0.46690, 101.37900, 10, 22, 18, 140, 0.50, 48_000_000],
    ["MDN-CBD", "BFord Medan Center Office", "Medan", "Kawasan kantor", 3.58620, 98.67500, 9, 21, 16, 135, 0.42, 72_000_000],
    ["MDN-RRD", "BFord Medan Ringroad Drive-Thru", "Medan", "Jalan raya + drive-thru", 3.55920, 98.62360, 7, 23, 10, 165, 0.28, 60_000_000],
    ["BTM-HBR", "BFord Batam Harbour", "Batam", "Dekat pelabuhan", 1.14970, 103.99420, 9, 22, 14, 115, 0.31, 70_000_000],
], columns=["branch_id", "branch_name", "city", "branch_type", "latitude", "longitude",
            "open_hour", "close_hour", "n_tables", "base_orders", "online_share", "monthly_rent"])
BRANCHES["delivery_radius_km"] = [6.0, 5.0, 5.5, 6.0, 5.0]
BRANCHES["opened"] = ["2023-03-11", "2024-08-17", "2022-11-05", "2025-02-14", "2025-07-01"]

HOURLY = {
    "PKU-MAL": {"wd": {10: .3, 11: .6, 12: 1.0, 13: .9, 14: .5, 15: .45, 16: .55, 17: .8, 18: 1.2, 19: 1.4, 20: 1.2, 21: .6},
                "we": {10: .35, 11: .7, 12: 1.2, 13: 1.2, 14: .8, 15: .75, 16: .8, 17: 1.1, 18: 1.9, 19: 2.3, 20: 2.0, 21: 1.0}},
    "PKU-PNM": {"wd": {10: .4, 11: .8, 12: 1.2, 13: 1.0, 14: .6, 15: .7, 16: .9, 17: .9, 18: 1.0, 19: 1.15, 20: 1.05, 21: .75},
                "we": {10: .3, 11: .6, 12: .9, 13: .9, 14: .7, 15: .7, 16: .8, 17: .9, 18: 1.0, 19: 1.1, 20: 1.0, 21: .8}},
    "MDN-CBD": {"wd": {9: .4, 10: .5, 11: 1.3, 12: 2.7, 13: 1.9, 14: .6, 15: .5, 16: .6, 17: .85, 18: .7, 19: .45, 20: .3},
                "we": {9: .3, 10: .4, 11: .6, 12: .8, 13: .75, 14: .5, 15: .45, 16: .45, 17: .5, 18: .55, 19: .45, 20: .3}},
    "MDN-RRD": {"wd": {7: .9, 8: 1.0, 9: .6, 10: .4, 11: .7, 12: 1.1, 13: .9, 14: .5, 15: .5, 16: .8, 17: 1.4, 18: 1.5, 19: 1.2, 20: .9, 21: .6, 22: .4},
                "we": {7: .5, 8: .7, 9: .7, 10: .6, 11: .8, 12: 1.2, 13: 1.1, 14: .8, 15: .7, 16: .9, 17: 1.2, 18: 1.6, 19: 1.6, 20: 1.3, 21: .9, 22: .5}},
    "BTM-HBR": {"wd": {9: .6, 10: 1.2, 11: .7, 12: 1.3, 13: .8, 14: 1.2, 15: .6, 16: 1.2, 17: .8, 18: 1.3, 19: 1.0, 20: .8, 21: .5},
                "we": {9: .8, 10: 1.5, 11: .9, 12: 1.6, 13: 1.0, 14: 1.5, 15: .8, 16: 1.5, 17: 1.0, 18: 1.5, 19: 1.2, 20: .9, 21: .5}},
}
DAY_FACTOR = {  # Senin..Minggu
    "PKU-MAL": [0.85, 0.85, 0.9, 0.9, 1.15, 1.5, 1.4],
    "PKU-PNM": [1.0, 1.0, 1.05, 1.0, 1.05, 0.85, 0.75],
    "MDN-CBD": [1.1, 1.05, 1.05, 1.05, 1.05, 0.5, 0.4],
    "MDN-RRD": [0.95, 0.95, 0.95, 0.95, 1.1, 1.3, 1.15],
    "BTM-HBR": [0.85, 0.85, 0.85, 0.9, 1.1, 1.35, 1.3],
}
OFFLINE_CH = {
    "PKU-MAL": {"Kasir": .64, "QR Meja": .36},
    "PKU-PNM": {"Kasir": .70, "QR Meja": .30},
    "MDN-CBD": {"Kasir": .74, "QR Meja": .26},
    "MDN-RRD": {"Drive-thru": .62, "Kasir": .28, "QR Meja": .10},
    "BTM-HBR": {"Kasir": .76, "QR Meja": .24},
}
ONLINE_CH = {
    "PKU-MAL": {"GoFood": .36, "GrabFood": .30, "ShopeeFood": .18, "Web BFord": .16},
    "PKU-PNM": {"GoFood": .34, "GrabFood": .26, "ShopeeFood": .30, "Web BFord": .10},
    "MDN-CBD": {"GoFood": .38, "GrabFood": .34, "ShopeeFood": .12, "Web BFord": .16},
    "MDN-RRD": {"GoFood": .36, "GrabFood": .32, "ShopeeFood": .18, "Web BFord": .14},
    "BTM-HBR": {"GoFood": .40, "GrabFood": .34, "ShopeeFood": .12, "Web BFord": .14},
}
COMMISSION = {"GoFood": .20, "GrabFood": .20, "ShopeeFood": .18, "Web BFord": .0,
              "Kasir": .0, "QR Meja": .0, "Drive-thru": .0}

# ---------------------------------------------------------------- menu
MENU = pd.DataFrame([
    # id, nama, kategori, harga, station utama, premium
    ["B01", "Classic Ford Burger", "Burger", 45000, "Assembly", 0],
    ["B02", "Double Smash Cheese", "Burger", 62000, "Assembly", 0],
    ["B03", "BBQ Ranch Burger", "Burger", 55000, "Assembly", 0],
    ["B04", "Spicy Jalapeno Burger", "Burger", 52000, "Assembly", 0],
    ["B05", "Crispy Chicken Burger", "Burger", 48000, "Assembly", 0],
    ["B06", "Mushroom Swiss Burger", "Burger", 58000, "Assembly", 0],
    ["B07", "Wagyu Smash Royale", "Burger", 98000, "Assembly", 1],
    ["B08", "Truffle Brie Double", "Burger", 92000, "Assembly", 1],
    ["B09", "Black Angus Gruyere", "Burger", 88000, "Assembly", 1],
    ["S01", "Sirloin Steak 200g", "Steak", 115000, "Grill", 0],
    ["S02", "Ribeye Steak 250g", "Steak", 165000, "Grill", 0],
    ["S03", "Grilled Chicken Steak", "Steak", 68000, "Grill", 0],
    ["W01", "Buffalo Wings 6 pcs", "Chicken Wings", 49000, "Fryer", 0],
    ["W02", "Honey Garlic Wings 6 pcs", "Chicken Wings", 49000, "Fryer", 0],
    ["W03", "Gochujang Wings 6 pcs", "Chicken Wings", 52000, "Fryer", 0],
    ["F01", "Classic Fries", "Fries & Sides", 25000, "Fryer", 0],
    ["F02", "Cheese Fries", "Fries & Sides", 35000, "Fryer", 0],
    ["F03", "Onion Rings", "Fries & Sides", 30000, "Fryer", 0],
    ["F04", "Coleslaw", "Fries & Sides", 18000, "Assembly", 0],
    ["K01", "Vanilla Shake", "Milkshake", 35000, "Beverage", 0],
    ["K02", "Chocolate Shake", "Milkshake", 37000, "Beverage", 0],
    ["K03", "Strawberry Shake", "Milkshake", 37000, "Beverage", 0],
    ["K04", "Cookies Cream Shake", "Milkshake", 39000, "Beverage", 0],
    ["C01", "Americano", "Kopi", 25000, "Beverage", 0],
    ["C02", "Kopi Susu Gula Aren", "Kopi", 28000, "Beverage", 0],
    ["C03", "Cappuccino", "Kopi", 32000, "Beverage", 0],
    ["C04", "Iced Lemon Tea", "Kopi", 20000, "Beverage", 0],
    ["D01", "Brownie a la Mode", "Dessert", 38000, "Dessert", 0],
    ["D02", "New York Cheesecake", "Dessert", 42000, "Dessert", 0],
    ["D03", "Apple Pie", "Dessert", 32000, "Dessert", 0],
    ["D04", "Choco Lava Cake", "Dessert", 40000, "Dessert", 0],
], columns=["menu_id", "menu_name", "category", "price", "station", "is_premium"])

# ---------------------------------------------------------------- bahan
INGREDIENTS = pd.DataFrame([
    # id, nama, satuan, harga/satuan, umur simpan (hari), pemasok, laju waste dasar
    ["I01", "Patty sapi 120 g", "pcs", 7600, 4, "CV Riau Prima Daging", .025],
    ["I02", "Patty wagyu 150 g", "pcs", 52000, 5, "PT Wagyu Nusantara Import", .02],
    ["I03", "Patty Black Angus 150 g", "pcs", 41000, 5, "PT Wagyu Nusantara Import", .02],
    ["I04", "Roti burger brioche", "pcs", 3200, 3, "Roti Sumatra Bakery", .115],
    ["I05", "Selada romaine", "gram", 60, 3, "Kebun Sayur Karo", .145],
    ["I06", "Tomat", "gram", 25, 5, "Kebun Sayur Karo", .055],
    ["I07", "Keju cheddar slice", "slice", 1800, 30, "PT Dairy Indah", .015],
    ["I08", "Keju impor (brie/gruyere)", "slice", 9800, 14, "PT Euro Fromage Indo", .03],
    ["I09", "Sayap ayam", "pcs", 1900, 3, "PT Unggas Sejahtera", .03],
    ["I10", "Kentang beku", "gram", 30, 90, "PT Frozen Food Sentosa", .02],
    ["I11", "Fillet paha ayam", "pcs", 7400, 3, "PT Unggas Sejahtera", .03],
    ["I12", "Daging sirloin", "gram", 230, 5, "CV Riau Prima Daging", .02],
    ["I13", "Daging ribeye", "gram", 340, 5, "CV Riau Prima Daging", .02],
    ["I14", "Susu segar", "ml", 18, 5, "PT Dairy Indah", .04],
    ["I15", "Es krim vanila", "gram", 46, 60, "PT Dairy Indah", .02],
    ["I16", "Biji kopi", "gram", 310, 45, "Kopi Mandailing Roastery", .015],
    ["I17", "Minyak goreng", "ml", 16, 180, "PT Sawit Jaya", .0],
    ["I18", "Bawang bombay", "gram", 30, 14, "Kebun Sayur Karo", .04],
    ["I19", "Jamur champignon", "gram", 85, 4, "Kebun Sayur Karo", .06],
    ["I20", "Tepung bumbu", "gram", 28, 120, "PT Frozen Food Sentosa", .01],
], columns=["ingredient_id", "ingredient_name", "unit", "unit_cost", "shelf_life_days", "supplier", "base_waste_rate"])

RECIPE = {
    "B01": [("I01", 1), ("I04", 1), ("I05", 18), ("I06", 25), ("I07", 1), ("I18", 10)],
    "B02": [("I01", 2), ("I04", 1), ("I05", 15), ("I07", 2), ("I18", 10)],
    "B03": [("I01", 1), ("I04", 1), ("I05", 18), ("I07", 1), ("I18", 25)],
    "B04": [("I01", 1), ("I04", 1), ("I05", 18), ("I06", 25), ("I07", 1)],
    "B05": [("I11", 1), ("I04", 1), ("I05", 20), ("I20", 40), ("I17", 60)],
    "B06": [("I01", 1), ("I04", 1), ("I05", 15), ("I07", 1), ("I19", 45)],
    "B07": [("I02", 1), ("I04", 1), ("I05", 15), ("I08", 1), ("I18", 10)],
    "B08": [("I02", 1), ("I01", 1), ("I04", 1), ("I08", 1), ("I19", 20)],
    "B09": [("I03", 1), ("I04", 1), ("I05", 18), ("I08", 2), ("I06", 25)],
    "S01": [("I12", 200), ("I10", 120), ("I05", 20), ("I17", 40)],
    "S02": [("I13", 250), ("I10", 120), ("I05", 20), ("I17", 40)],
    "S03": [("I11", 2), ("I10", 120), ("I05", 20), ("I17", 40)],
    "W01": [("I09", 6), ("I20", 50), ("I17", 80)],
    "W02": [("I09", 6), ("I20", 50), ("I17", 80)],
    "W03": [("I09", 6), ("I20", 50), ("I17", 80)],
    "F01": [("I10", 180), ("I17", 60)],
    "F02": [("I10", 180), ("I07", 2), ("I17", 60)],
    "F03": [("I18", 150), ("I20", 60), ("I17", 70)],
    "F04": [("I05", 60), ("I18", 20)],
    "K01": [("I14", 200), ("I15", 120)],
    "K02": [("I14", 200), ("I15", 120)],
    "K03": [("I14", 200), ("I15", 120)],
    "K04": [("I14", 200), ("I15", 130)],
    "C01": [("I16", 18)],
    "C02": [("I16", 18), ("I14", 150)],
    "C03": [("I16", 18), ("I14", 160)],
    "C04": [],
    "D01": [("I15", 80)],
    "D02": [("I14", 30)],
    "D03": [("I15", 40)],
    "D04": [("I15", 60), ("I14", 30)],
}
# biaya non-bahan per porsi (saus, kemasan, garnish, bahan kering) agar food cost realistis
PACK_COST = {"Burger": 2400, "Steak": 5200, "Chicken Wings": 3800, "Fries & Sides": 1600,
             "Milkshake": 2300, "Kopi": 2200, "Dessert": 5200}
EXTRA = {"D02": 3500, "D03": 3200, "D04": 4500, "C04": 1500}
# Burger premium: saus truffle, aioli impor, dan garnish menambah biaya di luar resep inti.
# Nilai tambahan dihitung agar food cost mendekati harga bahan premium di pasar (margin 21-24%).
PREMIUM_TARGET_MARGIN = {"B07": 0.218, "B08": 0.207, "B09": 0.236}

CAT_W = {  # bobot kategori per cabang
    "PKU-MAL": {"Burger": .30, "Steak": .08, "Chicken Wings": .10, "Fries & Sides": .16, "Milkshake": .14, "Kopi": .10, "Dessert": .12},
    "PKU-PNM": {"Burger": .27, "Steak": .04, "Chicken Wings": .17, "Fries & Sides": .20, "Milkshake": .09, "Kopi": .17, "Dessert": .06},
    "MDN-CBD": {"Burger": .33, "Steak": .07, "Chicken Wings": .10, "Fries & Sides": .15, "Milkshake": .06, "Kopi": .23, "Dessert": .06},
    "MDN-RRD": {"Burger": .36, "Steak": .03, "Chicken Wings": .11, "Fries & Sides": .21, "Milkshake": .08, "Kopi": .17, "Dessert": .04},
    "BTM-HBR": {"Burger": .33, "Steak": .06, "Chicken Wings": .10, "Fries & Sides": .17, "Milkshake": .07, "Kopi": .20, "Dessert": .07},
}
MENU_POP = {"B01": 1.6, "B02": 1.4, "B03": 1.0, "B04": .8, "B05": 1.1, "B06": .7, "B07": .55, "B08": .45, "B09": .5,
            "S01": 1.0, "S02": .6, "S03": 1.1, "W01": 1.2, "W02": 1.0, "W03": .8,
            "F01": 1.8, "F02": 1.0, "F03": .7, "F04": .4, "K01": .8, "K02": 1.0, "K03": .6, "K04": 1.1,
            "C01": .7, "C02": 1.5, "C03": .8, "C04": 1.0, "D01": 1.0, "D02": .8, "D03": .5, "D04": .9}
MAIN_CATS = ["Burger", "Steak", "Chicken Wings"]
# rata-rata patty sapi per pesanan (dari catatan penjualan sebelum periode, dipakai manajer untuk rencana stok)
PATTY_PER_ORDER = {"PKU-MAL": 1.08, "PKU-PNM": 1.08, "MDN-CBD": 1.25, "MDN-RRD": 1.27, "BTM-HBR": 1.21}

FIRST_NAMES = ["Rizky", "Dimas", "Putri", "Ayu", "Fajar", "Nadia", "Bayu", "Siti", "Andre", "Dewi", "Rafi", "Intan",
               "Yoga", "Maya", "Hendra", "Lestari", "Agus", "Rina", "Teguh", "Wulan", "Ilham", "Sari", "Kevin",
               "Fitri", "Arif", "Nanda", "Bima", "Citra", "Gilang", "Tasya", "Reza", "Lina", "Dodi", "Mega"]
LAST_NAMES = ["Siregar", "Nasution", "Lubis", "Harahap", "Pratama", "Saputra", "Wijaya", "Simanjuntak", "Hutapea",
              "Ginting", "Tarigan", "Sembiring", "Purba", "Situmorang", "Kurniawan", "Hidayat", "Setiawan", "Rahman"]

COMMENTS = {
    "Makanan dingin": ["Burgernya sampai sudah dingin.", "Kentang dingin dan lembek waktu sampai.",
                       "Makanan datang dingin, kejunya sudah keras.", "Wings dingin, tidak renyah lagi."],
    "Pengantaran terlambat": ["Pesanan sampai hampir satu jam.", "Driver lama sekali menunggu di resto.",
                              "Estimasi 25 menit, kenyataannya jauh lebih lama.", "Telat banget, sudah keburu lapar."],
    "Kemasan bocor/rusak": ["Saus tumpah di kantong.", "Milkshake bocor di jalan.", "Kotak burger penyok."],
    "Pesanan lama": ["Menunggu di meja terlalu lama.", "Antre pesanan lama padahal tidak terlalu ramai.",
                     "Fries keluar jauh setelah burger."],
    "Pesanan salah/kurang": ["Saus yang saya minta tidak ada.", "Pesanan kurang satu item.", "Burger yang datang beda varian."],
    "Rasa kurang konsisten": ["Rasanya beda dari kunjungan sebelumnya.", "Patty kali ini agak kering."],
    "Menu habis": ["Burger favorit saya habis malam ini.", "Datang malam Minggu, beberapa burger tidak tersedia.",
                   "Katanya patty habis, jadi ganti menu."],
    "Harga terlalu mahal": ["Burger premium enak tapi harganya berat.", "Untuk ukuran porsinya agak mahal."],
    "Porsi kurang": ["Porsi fries sedikit.", "Patty lebih tipis dari foto menu."],
    "Rasa enak": ["Burgernya enak, saus BBQ mantap.", "Smash burger terbaik di kota ini.", "Wings-nya juara."],
    "Daging juicy": ["Pattynya juicy dan matang pas.", "Steak empuk, sesuai pesanan."],
    "Pelayanan ramah": ["Staf ramah dan cepat tanggap.", "Kasirnya membantu memilih menu."],
    "Tempat nyaman": ["Tempatnya nyaman untuk nongkrong.", "Bersih dan musiknya enak."],
    "Kemasan rapi": ["Kemasan rapi, fries tetap terpisah.", "Packaging tebal dan aman."],
    "Harga sepadan": ["Harga sepadan dengan rasanya.", "Promo Rabu sangat membantu."],
}
ASPECT = {"Makanan dingin": "Pengantaran", "Pengantaran terlambat": "Pengantaran", "Kemasan bocor/rusak": "Pengantaran",
          "Pesanan lama": "Dapur", "Pesanan salah/kurang": "Dapur", "Rasa kurang konsisten": "Dapur",
          "Menu habis": "Ketersediaan stok", "Harga terlalu mahal": "Harga & porsi", "Porsi kurang": "Harga & porsi",
          "Rasa enak": "Pujian", "Daging juicy": "Pujian", "Pelayanan ramah": "Pujian",
          "Tempat nyaman": "Pujian", "Kemasan rapi": "Pujian", "Harga sepadan": "Pujian"}


# ================================================================ helpers
def km_to_deg(lat, dx_km, dy_km):
    return dy_km / 110.57, dx_km / (111.32 * math.cos(math.radians(lat)))


def build_zones():
    """Grid heksagon (jari-jari 0,7 km) di sekitar tiap cabang."""
    rows, polys = [], {}
    R = 0.7
    compass = ["Timur", "Timur Laut", "Utara", "Barat Laut", "Barat", "Barat Daya", "Selatan", "Tenggara"]
    for b in BRANCHES.itertuples():
        idx = 0
        n = int(b.delivery_radius_km / (R * 1.5)) + 2
        for q in range(-n, n + 1):
            for r in range(-n, n + 1):
                x = R * 1.5 * q
                y = R * math.sqrt(3) * (r + q / 2)
                d = math.hypot(x, y)
                if d > b.delivery_radius_km:
                    continue
                dlat, dlon = km_to_deg(b.latitude, x, y)
                lat, lon = b.latitude + dlat, b.longitude + dlon
                if b.branch_id == "BTM-HBR" and (lat > 1.1545 or (lon < 103.975 and lat > 1.135)):
                    continue  # laut di utara/barat Harbour Bay
                idx += 1
                ang = (math.degrees(math.atan2(y, x)) + 360) % 360
                direction = "Pusat" if d < 0.5 else compass[int(((ang + 22.5) % 360) // 45)]
                zid = f"{b.branch_id}-Z{idx:03d}"
                verts = []
                for k in range(7):
                    a = math.radians(60 * (k % 6))
                    vlat, vlon = km_to_deg(b.latitude, x + R * math.cos(a), y + R * math.sin(a))
                    verts.append([round(b.longitude + vlon, 6), round(b.latitude + vlat, 6)])
                polys[zid] = verts
                rows.append([zid, b.branch_id, f"{direction} {d:.1f} km".replace(".", ","), round(lat, 6), round(lon, 6),
                             round(d, 2), int(d // 2) + 1])
    zones = pd.DataFrame(rows, columns=["zone_id", "branch_id", "zone_label", "latitude", "longitude",
                                        "distance_km", "ring"])
    # kepadatan hunian relatif (permukiman, kos, perumahan)
    dens = rng.lognormal(0, 0.55, len(zones))
    zones["density_index"] = np.round(dens / dens.mean(), 3)
    zones["polygon"] = zones["zone_id"].map(lambda z: polys[z])
    return zones


def make_menu_cost():
    ing = INGREDIENTS.set_index("ingredient_id")
    rows = []
    for m in MENU.itertuples():
        cost = sum(ing.loc[i, "unit_cost"] * q for i, q in RECIPE[m.menu_id])
        cost += PACK_COST[m.category] + EXTRA.get(m.menu_id, 0)
        if m.menu_id in PREMIUM_TARGET_MARGIN:
            cost = max(cost, m.price * (1 - PREMIUM_TARGET_MARGIN[m.menu_id]))
        rows.append([m.menu_id, round(cost, -2)])
    mc = MENU.merge(pd.DataFrame(rows, columns=["menu_id", "food_cost"]), on="menu_id")
    mc["prep_base_min"] = mc["station"].map({"Assembly": 3.0, "Grill": 9.0, "Fryer": 6.0, "Beverage": 3.0, "Dessert": 4.0})
    return mc


# ================================================================ simulasi
def simulate():
    dates = pd.date_range(START, END, freq="D")
    zones = build_zones()
    menu = make_menu_cost().set_index("menu_id")
    branches = BRANCHES.set_index("branch_id")

    # cuaca: hari hujan per kota (musim hujan Okt-Nov)
    rain = {c: rng.random(len(dates)) < p for c, p in [("Pekanbaru", .42), ("Medan", .38), ("Batam", .40)]}

    # meja per cabang
    tables = []
    for b in BRANCHES.itertuples():
        caps = rng.choice([2, 2, 4, 4, 4, 6], size=b.n_tables)
        areas = rng.choice(["Indoor", "Indoor", "Jendela", "Outdoor"], size=b.n_tables)
        for i in range(b.n_tables):
            tables.append([f"{b.branch_id}-T{i + 1:02d}", b.branch_id, int(caps[i]), areas[i]])
    tables = pd.DataFrame(tables, columns=["table_id", "branch_id", "capacity", "area"])

    cats = list(CAT_W["PKU-MAL"].keys())
    menu_by_cat = {c: menu.index[menu["category"] == c].tolist() for c in cats}

    orders, items, inv_rows = [], [], []
    oid = 0
    patty_need = {"B01": 1, "B02": 2, "B03": 1, "B04": 1, "B06": 1, "B08": 1}

    # perencanaan stok patty dari rata-rata kebutuhan hari kerja (diestimasi kasar)
    for b in BRANCHES.itertuples():
        bid = b.branch_id
        zb = zones[zones.branch_id == bid].reset_index(drop=True)
        zw = zb["density_index"].values * np.exp(-zb["distance_km"].values / 2.3)
        zw = zw / zw.sum()
        tb = tables[tables.branch_id == bid].reset_index(drop=True)
        ppo = PATTY_PER_ORDER[bid]

        def expected_patty(di_, d_):
            """Rencana manajer: pesanan harian x patty/pesanan (tanpa memperhitungkan hujan)."""
            dw = d_.dayofweek
            pay = d_.day >= 25 or d_.day <= 3
            f = DAY_FACTOR[bid][dw] * (1.12 if pay else 1)
            exp_orders = b.base_orders * f * ((1 - b.online_share) + b.online_share * (1 + 0.015 * di_))
            if dw == 2:  # promo Rabu
                exp_orders *= 1.18 * 1.35
            return exp_orders * ppo

        patty_stock = expected_patty(0, dates[0]) * 1.3
        stock = {}  # stok bahan lain hanya untuk tabel inventaris

        for di, d in enumerate(dates):
            dow = d.dayofweek
            is_we = dow >= 5
            is_rain = bool(rain[b.city][di])
            is_payday = d.day >= 25 or d.day <= 3
            is_promo = dow == 2
            prof = HOURLY[bid]["we" if is_we else "wd"]
            hours = np.array(list(prof.keys()))
            hw = np.array(list(prof.values()))
            hw = hw / hw.sum()

            mult = DAY_FACTOR[bid][dow] * (1.12 if is_payday else 1) * (1.18 if is_promo else 1)
            off_mult = mult * (0.84 if is_rain else 1)
            on_mult = mult * (1.35 if is_rain else 1) * (1 + 0.015 * di)
            n_off = rng.poisson(b.base_orders * (1 - b.online_share) * off_mult)
            n_on = rng.poisson(b.base_orders * b.online_share * on_mult)

            # waktu pesanan
            def draw_times(n, online):
                w = hw.copy()
                if online and bid == "MDN-CBD" and not is_we:
                    w = w * np.where((hours >= 11) & (hours <= 13), 1.3, 1)
                    w = w / w.sum()
                h = rng.choice(hours, size=n, p=w)
                m = rng.uniform(0, 60, size=n)
                return h * 60 + m

            t_off = draw_times(n_off, False)
            t_on = draw_times(n_on, True)
            recs = [(t, False) for t in t_off] + [(t, True) for t in t_on]
            recs.sort(key=lambda r: r[0])
            on_times = np.sort(t_on)
            all_times = np.array([r[0] for r in recs])

            # stok patty: kiriman setiap hari kecuali Sabtu; Jumat dikirim untuk 2 hari
            prev_close = patty_stock
            if dow != 5:  # pemasok tidak mengirim hari Sabtu
                par = expected_patty(di, d) * 1.3
                if dow == 4:  # Jumat: tambahan untuk Sabtu, tetapi hanya 60% kebutuhan Sabtu
                    par += expected_patty(di + 1, d + pd.Timedelta(days=1)) * 0.6
                patty_stock = max(patty_stock, par)
            patty_open = patty_stock
            stockout_min = None
            table_free = np.zeros(len(tb))
            day_usage = {}

            # promo Rabu menaikkan porsi burger
            cw = dict(CAT_W[bid])
            if is_promo:
                cw["Burger"] *= 1.45
            cw_p = np.array([cw[c] for c in cats])
            cw_p = cw_p / cw_p.sum()
            main_p = np.array([cw[c] for c in MAIN_CATS])
            main_p = main_p / main_p.sum()

            for t, online in recs:
                oid += 1
                order_id = f"ORD{oid:06d}"
                c_on = int(np.searchsorted(on_times, t) - np.searchsorted(on_times, t - 20))
                c_all = int(np.searchsorted(all_times, t) - np.searchsorted(all_times, t - 20))
                if online:
                    chs = ONLINE_CH[bid]
                    ch = rng.choice(list(chs), p=list(chs.values()))
                    if ch == "Web BFord":
                        svc = "Delivery" if rng.random() < .62 else "Takeaway"
                    else:
                        svc = "Delivery" if rng.random() < .9 else "Takeaway"
                else:
                    chs = OFFLINE_CH[bid]
                    ch = rng.choice(list(chs), p=list(chs.values()))
                    if ch == "QR Meja":
                        svc = "Dine-in"
                    elif ch == "Drive-thru":
                        svc = "Drive-thru"
                    else:
                        p_dine = {"BTM-HBR": .45, "MDN-RRD": .5}.get(bid, .64)
                        if is_rain:
                            p_dine += .06
                        svc = "Dine-in" if rng.random() < p_dine else "Takeaway"

                # ----- item pesanan
                n_items = 1 + rng.poisson(1.9 if svc == "Delivery" else 1.55)
                if svc == "Drive-thru":
                    n_items = 1 + rng.poisson(1.0)
                chosen = [rng.choice(MAIN_CATS, p=main_p)]
                for _ in range(n_items - 1):
                    chosen.append(rng.choice(cats, p=cw_p))
                its = []
                for c in chosen:
                    opts = menu_by_cat[c]
                    pw = np.array([MENU_POP[m] for m in opts], dtype=float)
                    if c == "Burger" and bid == "PKU-MAL":
                        pw = pw * np.array([1.6 if menu.loc[m, "is_premium"] else 1 for m in opts])
                    if c == "Burger" and bid == "BTM-HBR":
                        pw = pw * np.array([1.3 if menu.loc[m, "is_premium"] else 1 for m in opts])
                    mid = rng.choice(opts, p=pw / pw.sum())
                    qty = 1 if rng.random() < .88 else 2
                    its.append([mid, qty])
                # gabungkan item sama
                merged = {}
                for mid, q in its:
                    merged[mid] = merged.get(mid, 0) + q

                # ----- stok patty (masalah 4)
                dropped = []
                lost = 0.0
                for mid in list(merged):
                    need = patty_need.get(mid, 0) * merged[mid]
                    if need:
                        if patty_stock >= need:
                            patty_stock -= need
                        else:
                            dropped.append(mid)
                            lost += float(menu.loc[mid, "price"]) * merged[mid]
                            if stockout_min is None:
                                stockout_min = t
                for mid in dropped:
                    merged.pop(mid)
                stockout_hit = len(dropped) > 0

                # ----- waktu persiapan per station (masalah 1)
                st_count = {"Grill": 0, "Fryer": 0, "Assembly": 0, "Beverage": 0, "Dessert": 0}
                for mid, q in merged.items():
                    cat = menu.loc[mid, "category"]
                    if cat == "Burger":
                        if mid == "B05":
                            st_count["Fryer"] += q
                        else:
                            st_count["Grill"] += q
                        st_count["Assembly"] += q
                    else:
                        st_count[menu.loc[mid, "station"]] += q
                kF = {"PKU-PNM": 1.25, "MDN-RRD": 1.1}.get(bid, 1.0)
                kA = {"MDN-CBD": 1.25, "PKU-MAL": 1.1}.get(bid, 1.0)
                load_on = c_on * (1.15 if is_rain else 1)
                st_time, st_queue = {}, {}
                if st_count["Grill"]:
                    st_queue["Grill"] = 0.015 * c_all
                    st_time["Grill"] = 5.5 + 0.7 * st_count["Grill"] + st_queue["Grill"]
                if st_count["Fryer"]:
                    st_queue["Fryer"] = kF * 0.27 * load_on ** 1.32
                    st_time["Fryer"] = 5.0 + 0.7 * st_count["Fryer"] + st_queue["Fryer"]
                if st_count["Assembly"]:
                    st_queue["Assembly"] = kA * 0.20 * load_on ** 1.32
                    st_time["Assembly"] = 2.0 + 0.55 * st_count["Assembly"] + st_queue["Assembly"]
                if st_count["Beverage"]:
                    st_queue["Beverage"] = 0.03 * c_all
                    st_time["Beverage"] = 2.5 + 0.6 * st_count["Beverage"] + st_queue["Beverage"]
                if st_count["Dessert"]:
                    st_queue["Dessert"] = 0.02 * c_all
                    st_time["Dessert"] = 3.5 + 0.8 * st_count["Dessert"] + st_queue["Dessert"]
                for k in st_time:
                    st_time[k] *= rng.lognormal(0, 0.16)
                if not st_time:  # semua item habis
                    st_time = {"Assembly": 1.0}
                    st_queue = {"Assembly": 0.0}
                burger_path = st_time.get("Grill", 0) + st_time.get("Assembly", 0) if st_count["Assembly"] else 0
                prep = max([burger_path] + [v for k, v in st_time.items() if k not in ("Grill", "Assembly")]
                           + [st_time.get("Grill", 0)])
                prep += {"Delivery": 1.8, "Takeaway": 1.2, "Drive-thru": 0.6}.get(svc, 0.4)
                prep = round(prep, 1)
                bq = max(st_queue, key=st_queue.get)
                bottleneck = bq if st_queue[bq] >= 1.5 else max(st_time, key=st_time.get)
                target = {"Drive-thru": 12}.get(svc, 15)
                delayed = prep > target

                # ----- uang
                gross = disc = 0.0
                item_rows = []
                for mid, q in merged.items():
                    price = float(menu.loc[mid, "price"])
                    dpct = 0.2 if (is_promo and menu.loc[mid, "category"] == "Burger" and not menu.loc[mid, "is_premium"]) else 0.0
                    line = price * q
                    gross += line
                    disc += line * dpct
                    item_rows.append([order_id, mid, q, price, dpct, line * (1 - dpct),
                                      round(st_time.get(menu.loc[mid, "station"] if menu.loc[mid, "category"] != "Burger" else "Assembly", 0), 1)])
                    for ing, qq in RECIPE[mid]:
                        day_usage[ing] = day_usage.get(ing, 0) + qq * q
                net = gross - disc
                comm = net * COMMISSION[ch]

                # ----- meja (dine-in)
                table_id, guests, seat_min, wait_table = None, None, None, 0.0
                if svc == "Dine-in" and len(merged):
                    guests = int(min(6, 1 + rng.poisson(1.3)))
                    ok = np.where(tb["capacity"].values >= guests)[0]
                    if len(ok) == 0:
                        ok = np.arange(len(tb))
                    free = ok[table_free[ok] <= t]
                    if len(free):
                        j = rng.choice(free)
                    else:
                        j = ok[np.argmin(table_free[ok])]
                        wait_table = round(table_free[j] - t, 1)
                    seat_min = round(float(rng.lognormal(math.log(48 + 4 * guests), 0.25)), 1)
                    table_free[j] = t + wait_table + seat_min
                    table_id = tb.loc[j, "table_id"]

                # ----- delivery (masalah 5)
                zone_id = dist = deliv = None
                late = cold = False
                clat = clon = None
                if svc == "Delivery" and len(merged):
                    zi = rng.choice(len(zb), p=zw)
                    zone_id = zb.loc[zi, "zone_id"]
                    dist = max(0.3, zb.loc[zi, "distance_km"] + rng.normal(0, 0.35))
                    clat = zb.loc[zi, "latitude"] + rng.normal(0, 0.003)
                    clon = zb.loc[zi, "longitude"] + rng.normal(0, 0.003)
                    speed = 13.5 if is_rain else 19.0
                    # antrean driver makin panjang seiring lonjakan pesanan platform selama periode
                    driver_wait = 3 + rng.exponential(3.2) + (3.5 if is_rain else 0) + 0.18 * c_on + 0.10 * di
                    deliv = prep + driver_wait + dist / speed * 60 + 2.5
                    deliv = round(deliv, 1)
                    late = deliv > 40
                    p_cold = 1 / (1 + math.exp(-(deliv - 42) / 3.5)) + (0.07 if is_rain else 0) + 0.006 * c_on
                    if any(menu.loc[m, "category"] in ("Fries & Sides", "Chicken Wings") for m in merged):
                        p_cold += 0.05
                    cold = rng.random() < min(p_cold, 0.95)

                # ----- status
                if not merged:
                    status, reason = "Dibatalkan", "Stok habis"
                elif online and (deliv or 0) > 55 and rng.random() < .25:
                    status, reason = "Refund", "Terlambat/dingin"
                elif rng.random() < .008:
                    status, reason = "Dibatalkan", "Dibatalkan pelanggan"
                else:
                    status, reason = "Selesai", None

                pay = {"GoFood": "GoPay", "GrabFood": "OVO", "ShopeeFood": "ShopeePay"}.get(ch)
                if pay is None:
                    pay = rng.choice(["QRIS", "Tunai", "Kartu debit", "Kartu kredit"], p=[.48, .22, .2, .1])
                ts = d + pd.Timedelta(minutes=float(t))
                orders.append(dict(
                    order_id=order_id, branch_id=bid, order_datetime=ts, channel=ch, service_type=svc,
                    table_id=table_id, guests=guests, seat_minutes=seat_min, wait_table_min=wait_table,
                    zone_id=zone_id, cust_lat=clat, cust_lon=clon,
                    distance_km=round(dist, 2) if dist else None,
                    n_items=int(sum(merged.values())), gross_amount=gross, discount_amount=disc,
                    net_amount=net, commission_amount=round(comm), payment_method=pay,
                    prep_minutes=prep, prep_target_min=target, bottleneck_station=bottleneck,
                    online_load_20m=c_on, delivery_minutes=deliv, delivery_target_min=40 if deliv else None,
                    food_cold=cold if deliv else None, stockout_item=stockout_hit, lost_sales=lost,
                    status=status, cancel_reason=reason, is_rain_day=is_rain, is_payday=is_payday,
                    is_promo_day=is_promo))
                if status == "Dibatalkan" and reason == "Dibatalkan pelanggan":
                    continue  # item tidak dibuat
                items.extend(item_rows)

            # ----- inventaris harian
            for ing in INGREDIENTS.itertuples():
                used = day_usage.get(ing.ingredient_id, 0.0)
                if ing.ingredient_id == "I01":
                    opening = patty_open
                    used_p = patty_open - patty_stock
                    waste = round(used_p * ing.base_waste_rate * rng.uniform(.6, 1.4))
                    patty_stock = max(0.0, patty_stock - waste)
                    received = round(patty_open - prev_close)
                    inv_rows.append([d, bid, ing.ingredient_id, round(prev_close), received, round(used_p), waste,
                                     round(patty_stock), stockout_min])
                    continue
                prev = stock.get(ing.ingredient_id, used * 1.4 + 1)
                wr = ing.base_waste_rate
                if ing.ingredient_id in ("I04", "I05"):
                    wr *= rng.uniform(.8, 1.25) * (1.25 if dow in (0, 6) else 1)  # sisa akhir pekan dibuang Senin/Minggu
                waste = used * wr * rng.uniform(.7, 1.3)
                target_stock = max(used * 1.35, 1)
                received = max(0.0, target_stock + waste - prev) if dow != 5 or ing.ingredient_id not in ("I04", "I05") else max(0.0, target_stock * 1.8 + waste - prev)
                opening = prev
                closing = opening + received - used - waste
                if closing < 0:
                    received += -closing
                    closing = 0
                stock[ing.ingredient_id] = closing
                inv_rows.append([d, bid, ing.ingredient_id, round(opening, 1), round(received, 1), round(used, 1),
                                 round(waste, 1), round(closing, 1), None])

    orders = pd.DataFrame(orders)
    items = pd.DataFrame(items, columns=["order_id", "menu_id", "qty", "unit_price", "discount_pct", "line_total",
                                         "station_minutes"])
    items.insert(0, "item_id", [f"IT{i + 1:07d}" for i in range(len(items))])
    inv = pd.DataFrame(inv_rows, columns=["date", "branch_id", "ingredient_id", "opening_qty", "received_qty",
                                          "used_qty", "waste_qty", "closing_qty", "stockout_minute"])
    inv.insert(0, "inventory_id", [f"INV{i + 1:06d}" for i in range(len(inv))])
    inv["stockout_time"] = inv["stockout_minute"].map(
        lambda m: None if m is None or (isinstance(m, float) and math.isnan(m)) else f"{int(m // 60):02d}:{int(m % 60):02d}")
    inv = inv.drop(columns="stockout_minute")
    return orders, items, inv, tables, zones, dates, rain


def make_feedback(orders):
    rows = []
    fid = 0
    menu_prem = set(MENU.loc[MENU.is_premium == 1, "menu_id"])
    for o in orders.itertuples():
        if o.status == "Dibatalkan" and o.cancel_reason == "Dibatalkan pelanggan":
            continue
        p = {"Delivery": .36, "Dine-in": .2, "Takeaway": .12, "Drive-thru": .1}[o.service_type]
        if o.status == "Dibatalkan":
            p = .55
        if rng.random() > p:
            continue
        r = 4.55 + rng.normal(0, .45)
        cold = o.food_cold is True or o.food_cold == True  # noqa: E712
        late = (o.delivery_minutes or 0) > 40
        if cold:
            r -= 1.65
        if late:
            r -= 0.85
        if o.service_type in ("Dine-in", "Takeaway", "Drive-thru") and o.prep_minutes > o.prep_target_min + 3:
            r -= 0.8
        if o.stockout_item:
            r -= 1.3
        if o.wait_table_min and o.wait_table_min > 5:
            r -= 0.5
        rating = int(np.clip(round(r), 1, 5))
        if cold and rng.random() < .8:
            cat = "Makanan dingin"
        elif late and rng.random() < .8:
            cat = "Pengantaran terlambat"
        elif o.stockout_item:
            cat = "Menu habis"
        elif o.prep_minutes > o.prep_target_min + 3 and o.service_type != "Delivery" and rng.random() < .7:
            cat = "Pesanan lama"
        elif rating <= 3:
            opts = ["Pesanan salah/kurang", "Harga terlalu mahal", "Porsi kurang", "Rasa kurang konsisten"]
            if o.service_type == "Delivery":
                opts.append("Kemasan bocor/rusak")
            cat = rng.choice(opts)
        else:
            opts = ["Rasa enak", "Daging juicy", "Pelayanan ramah", "Kemasan rapi" if o.service_type == "Delivery" else "Tempat nyaman", "Harga sepadan"]
            cat = rng.choice(opts, p=[.32, .22, .18, .14, .14])
        text = rng.choice(COMMENTS[cat])
        fid += 1
        rows.append([f"FB{fid:06d}", o.order_id, o.branch_id, o.order_datetime + pd.Timedelta(minutes=float(rng.uniform(30, 300))),
                     o.channel, rating, cat, ASPECT[cat], text])
    return pd.DataFrame(rows, columns=["feedback_id", "order_id", "branch_id", "feedback_datetime", "channel", "rating",
                                       "comment_category", "aspect", "comment"])


def make_staff():
    roles = [("Grill Cook", "Grill", 3, 21000), ("Fryer Cook", "Fryer", 2, 19500), ("Assembler", "Assembly", 2, 19000),
             ("Barista", "Beverage", 2, 19000), ("Pastry", "Dessert", 1, 20000), ("Kasir", "Front", 3, 18500),
             ("Pelayan", "Front", 4, 18000), ("Supervisor", "Manajemen", 1, 32000)]
    rows = []
    sid = 0
    for b in BRANCHES.itertuples():
        extra = 1 if b.branch_id in ("PKU-MAL", "MDN-RRD") else 0
        for role, station, n, wage in roles:
            for _ in range(n + (extra if role in ("Grill Cook", "Kasir") else 0)):
                sid += 1
                rows.append([f"STF{sid:03d}", b.branch_id, f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
                             role, station, rng.choice(["Pagi", "Sore"]), int(wage * rng.uniform(.95, 1.08) // 100 * 100),
                             (pd.Timestamp(b.opened) + pd.Timedelta(days=int(rng.integers(0, 500)))).date()])
    return pd.DataFrame(rows, columns=["staff_id", "branch_id", "staff_name", "role", "station", "shift",
                                       "hourly_wage", "join_date"])


# ================================================================ korupsi data (masalah kualitas)
def corrupt(orders, items, menu_cost, inv, feedback, staff, branches):
    o = orders.copy()
    n = len(o)
    # 1) format tanggal campur (semua disimpan sebagai teks)
    fmt = rng.choice(["iso", "dmy", "mon"], size=n, p=[.72, .2, .08])
    dt = o["order_datetime"]
    o["order_datetime"] = np.where(fmt == "iso", dt.dt.strftime("%Y-%m-%d %H:%M:%S"),
                                   np.where(fmt == "dmy", dt.dt.strftime("%d/%m/%Y %H:%M"), dt.dt.strftime("%b %d %Y %H:%M")))
    # 2) label kanal tidak konsisten
    variants = {"GoFood": ["gofood", "Go-Food", "GOFOOD "], "GrabFood": ["Grab Food", "grabfood"],
                "ShopeeFood": ["shopee food", "Shopee Food"], "Drive-thru": ["Drive Thru", "drive-thru"],
                "QR Meja": ["qr meja", "QR-Meja"], "Kasir": ["kasir", "KASIR"]}
    mask = rng.random(n) < .07
    o.loc[mask, "channel"] = [rng.choice(variants.get(c, [c])) for c in o.loc[mask, "channel"]]
    # 3) kode cabang huruf kecil / spasi
    mask = rng.random(n) < .03
    o.loc[mask, "branch_id"] = o.loc[mask, "branch_id"].str.lower() + " "
    # 4) prep_minutes kosong dan outlier tiket tidak ditutup
    idx = rng.choice(n, size=int(n * .01), replace=False)
    o.loc[idx, "prep_minutes"] = np.nan
    idx = rng.choice(n, size=int(n * .0025), replace=False)
    o.loc[idx, "prep_minutes"] = rng.uniform(240, 600, size=len(idx)).round(1)
    # 5) delivery_minutes kosong
    dmask = o["service_type"].eq("Delivery") & (rng.random(n) < .02)
    o.loc[dmask, "delivery_minutes"] = np.nan
    # 6) jarak negatif (salah input)
    dl = o.index[o["service_type"].eq("Delivery")]
    idx = rng.choice(dl, size=12, replace=False)
    o.loc[idx, "distance_km"] = -o.loc[idx, "distance_km"]
    # 7) duplikat baris
    dup = o.sample(frac=.006, random_state=SEED)
    o = pd.concat([o, dup]).sample(frac=1, random_state=SEED).reset_index(drop=True)

    it = items.copy()
    m = len(it)
    it["unit_price"] = it["unit_price"].astype(object)
    idx = rng.choice(m, size=int(m * .03), replace=False)
    it.loc[idx, "unit_price"] = ["Rp" + f"{int(v):,}".replace(",", ".") for v in it.loc[idx, "unit_price"]]
    idx = rng.choice(m, size=int(m * .0012), replace=False)
    it.loc[idx, "qty"] = rng.choice([0, 25, 40, 99], size=len(idx))
    idx = rng.choice(m, size=int(m * .01), replace=False)
    it.loc[idx, "menu_id"] = it.loc[idx, "menu_id"].str.lower()
    it = pd.concat([it, it.sample(frac=.003, random_state=SEED + 1)]).reset_index(drop=True)

    mc = menu_cost.copy()
    mc["food_cost"] = mc["food_cost"].astype(object)
    for i in [2, 6, 13, 20, 27]:
        mc.loc[i, "food_cost"] = f"{int(mc.loc[i, 'food_cost']):,}".replace(",", ".") + ",00"
    mc.loc[[0, 9, 15], "category"] = ["burger", "STEAK", "fries & sides"]

    iv = inv.copy()
    k = len(iv)
    iv["date"] = iv["date"].dt.strftime("%Y-%m-%d")
    idx = rng.choice(k, size=int(k * .25), replace=False)
    iv.loc[idx, "date"] = pd.to_datetime(iv.loc[idx, "date"]).dt.strftime("%d-%m-%Y")
    idx = rng.choice(k, size=int(k * .015), replace=False)
    iv.loc[idx, "closing_qty"] = np.nan
    idx = rng.choice(k, size=int(k * .004), replace=False)
    iv.loc[idx, "waste_qty"] = -iv.loc[idx, "waste_qty"]

    fb = feedback.copy()
    q = len(fb)
    fb["rating"] = fb["rating"].astype(object)
    idx = rng.choice(q, size=25, replace=False)
    fb.loc[idx, "rating"] = rng.choice([0, 6, 7], size=25)
    idx = rng.choice(q, size=40, replace=False)
    fb.loc[idx, "rating"] = [f"{int(v)} bintang" if str(v).isdigit() else v for v in fb.loc[idx, "rating"]]
    idx = rng.choice(q, size=int(q * .04), replace=False)
    fb.loc[idx, "comment"] = np.nan
    fb = pd.concat([fb, fb.sample(n=60, random_state=SEED + 2)]).reset_index(drop=True)
    fb["feedback_datetime"] = pd.to_datetime(fb["feedback_datetime"]).dt.strftime("%Y-%m-%d %H:%M")

    sf = staff.copy()
    sf["hourly_wage"] = sf["hourly_wage"].astype(float)
    sf.loc[rng.choice(len(sf), size=5, replace=False), "hourly_wage"] = np.nan
    sf.loc[rng.choice(len(sf), size=4, replace=False), "role"] = ["kasir", "grill cook", "Pelayan ", "BARISTA"]

    br = branches.copy()
    br["latitude"] = br["latitude"].astype(object)
    br.loc[2, "latitude"] = str(br.loc[2, "latitude"]).replace(".", ",")
    return o, it, mc, iv, fb, sf, br


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    orders, items, inv, tables, zones, dates, rain = simulate()
    feedback = make_feedback(orders)
    staff = make_staff()
    menu_cost = make_menu_cost()
    branches = BRANCHES.drop(columns=["base_orders", "online_share"])
    recipes = pd.DataFrame([(m, i, q) for m, lst in RECIPE.items() for i, q in lst],
                           columns=["menu_id", "ingredient_id", "qty_per_portion"])
    ingredients = INGREDIENTS.drop(columns=["base_waste_rate"])

    o, it, mc, iv, fb, sf, br = corrupt(orders, items, menu_cost, inv, feedback, staff, branches)
    zones_out = zones.copy()
    zones_out["polygon"] = zones_out["polygon"].map(lambda p: ";".join(f"{x},{y}" for x, y in p))

    o.to_csv(RAW / "orders.csv", index=False)
    it.to_csv(RAW / "order_items.csv", index=False)
    mc.to_csv(RAW / "menu_cost.csv", index=False)
    iv.to_csv(RAW / "inventory.csv", index=False)
    ingredients.to_csv(RAW / "ingredients.csv", index=False)
    recipes.to_csv(RAW / "recipes.csv", index=False)
    tables.to_csv(RAW / "tables.csv", index=False)
    sf.to_csv(RAW / "staff.csv", index=False)
    br.to_csv(RAW / "branches.csv", index=False)
    fb.to_csv(RAW / "feedback.csv", index=False)
    zones_out.to_csv(RAW / "delivery_zones.csv", index=False)
    print(f"orders {len(o):,} | order_items {len(it):,} | feedback {len(fb):,} | inventory {len(iv):,} | zones {len(zones):,}")


if __name__ == "__main__":
    main()
