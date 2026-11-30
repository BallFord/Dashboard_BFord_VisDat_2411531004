"""Pembersihan data mentah BFord -> data/clean + log pembersihan.

Setiap langkah dicatat (tabel, masalah, jumlah ditemukan, teknik, alasan,
jumlah setelah) ke data/clean/cleaning_log.csv.

Jalankan: python src/cleaning.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"

LOG: list[dict] = []


def log(table, issue, found, action, reason, remaining, rows):
    LOG.append({"langkah": len(LOG) + 1, "tabel": table, "masalah": issue, "jumlah_ditemukan": int(found),
                "teknik": action, "alasan": reason, "sisa_masalah": int(remaining), "baris_setelah": int(rows)})


CHANNEL_MAP = {"gofood": "GoFood", "go-food": "GoFood", "grab food": "GrabFood", "grabfood": "GrabFood",
               "shopee food": "ShopeeFood", "shopeefood": "ShopeeFood", "drive thru": "Drive-thru",
               "drive-thru": "Drive-thru", "qr meja": "QR Meja", "qr-meja": "QR Meja", "kasir": "Kasir",
               "web bford": "Web BFord"}


def parse_mixed_datetime(s: pd.Series) -> pd.Series:
    """Tiga format: 2026-10-06 12:31:00 | 06/10/2026 12:31 | Oct 06 2026 12:31."""
    out = pd.to_datetime(s, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    m = out.isna()
    out[m] = pd.to_datetime(s[m], format="%d/%m/%Y %H:%M", errors="coerce")
    m = out.isna()
    out[m] = pd.to_datetime(s[m], format="%b %d %Y %H:%M", errors="coerce")
    return out


def rupiah_to_float(v):
    """'Rp45.000' atau '15.500,00' (format Indonesia) -> float; angka biasa tetap."""
    if isinstance(v, str) and ("Rp" in v or "," in v):
        digits = re.sub(r"[^0-9,]", "", v).split(",")[0]
        return float(digits) if digits else np.nan
    return float(v)  # '58000.0' atau angka


def clean_orders():
    o = pd.read_csv(RAW / "orders.csv")
    n0 = len(o)
    d = o.duplicated().sum()
    o = o.drop_duplicates().reset_index(drop=True)
    log("orders", "Baris duplikat persis", d, "drop_duplicates()", "Pesanan tercatat dua kali saat sinkronisasi POS; menghitung ganda pendapatan", 0, len(o))

    raw_dt = o["order_datetime"].astype(str)
    non_iso = (~raw_dt.str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")).sum()
    o["order_datetime"] = parse_mixed_datetime(raw_dt)
    log("orders", "Format tanggal campur (dd/mm/yyyy, 'Oct 06 2026')", non_iso,
        "Parsing bertahap dengan tiga format eksplisit", "Format eksplisit mencegah tertukarnya hari dan bulan", o["order_datetime"].isna().sum(), len(o))

    bad_b = (~o["branch_id"].isin(["PKU-MAL", "PKU-PNM", "MDN-CBD", "MDN-RRD", "BTM-HBR"])).sum()
    o["branch_id"] = o["branch_id"].str.strip().str.upper()
    log("orders", "Kode cabang huruf kecil/berspasi", bad_b, "strip() + upper()", "Kode cabang adalah kunci relasi ke tabel branches", (~o["branch_id"].isin(["PKU-MAL", "PKU-PNM", "MDN-CBD", "MDN-RRD", "BTM-HBR"])).sum(), len(o))

    valid = set(CHANNEL_MAP.values()) | {"GoFood", "GrabFood", "ShopeeFood"}
    bad_c = (~o["channel"].isin(valid)).sum()
    o["channel"] = o["channel"].map(lambda c: CHANNEL_MAP.get(str(c).strip().lower(), str(c).strip()))
    log("orders", "Label kanal tidak konsisten (gofood, Grab Food, ...)", bad_c, "Kamus pemetaan ke 7 label baku",
        "Label beda ejaan akan terbaca sebagai kanal berbeda pada grafik", (~o["channel"].isin(valid)).sum(), len(o))

    out = (o["prep_minutes"] > 120).sum()
    o.loc[o["prep_minutes"] > 120, "prep_minutes"] = np.nan
    miss = o["prep_minutes"].isna().sum()
    med = o.groupby(["branch_id", "service_type"])["prep_minutes"].transform("median")
    o["prep_imputed"] = o["prep_minutes"].isna()
    o["prep_minutes"] = o["prep_minutes"].fillna(med).round(1)
    log("orders", "Outlier waktu persiapan > 120 menit (tiket dapur tidak ditutup)", out,
        "Dijadikan NaN lalu ikut diimputasi", "Nilai 4-10 jam tidak mungkin untuk burger; berasal dari tiket yang lupa ditutup", (o["prep_minutes"] > 120).sum(), len(o))
    log("orders", "Nilai kosong prep_minutes (termasuk hasil outlier)", miss,
        "Imputasi median per cabang x jenis layanan + kolom penanda prep_imputed", "Median tahan outlier; penanda menjaga transparansi", int(o["prep_minutes"].isna().sum()), len(o))

    deliv = o["service_type"].eq("Delivery") & o["status"].ne("Dibatalkan")
    miss_d = (deliv & o["delivery_minutes"].isna()).sum()
    med_d = o[deliv].groupby(["branch_id", "zone_id"])["delivery_minutes"].transform("median")
    o["delivery_imputed"] = deliv & o["delivery_minutes"].isna()
    o.loc[deliv, "delivery_minutes"] = o.loc[deliv, "delivery_minutes"].fillna(med_d)
    o.loc[deliv, "delivery_minutes"] = o.loc[deliv, "delivery_minutes"].fillna(o.loc[deliv].groupby("branch_id")["delivery_minutes"].transform("median"))
    log("orders", "Nilai kosong delivery_minutes", miss_d, "Imputasi median per zona (cadangan: per cabang)",
        "Waktu antar sangat bergantung pada jarak zona", int((deliv & o["delivery_minutes"].isna()).sum()), len(o))

    neg = (o["distance_km"] < 0).sum()
    o["distance_km"] = o["distance_km"].abs()
    log("orders", "Jarak antar bernilai negatif", neg, "Nilai absolut", "Tanda minus berasal dari salah input; besarnya sesuai zona", int((o["distance_km"] < 0).sum()), len(o))

    for c in ["is_rain_day", "is_payday", "is_promo_day", "stockout_item"]:
        o[c] = o[c].astype(str).str.lower().eq("true")
    o["food_cold"] = o["food_cold"].map({True: True, False: False, "True": True, "False": False})
    o["date"] = o["order_datetime"].dt.normalize()
    o["hour"] = o["order_datetime"].dt.hour
    o["is_online"] = o["channel"].isin(["GoFood", "GrabFood", "ShopeeFood", "Web BFord"])
    o["is_delayed"] = o["prep_minutes"] > o["prep_target_min"]
    o["is_late_delivery"] = np.where(o["service_type"].eq("Delivery"), o["delivery_minutes"] > 40, np.nan)
    o = o.sort_values("order_datetime").reset_index(drop=True)
    print("orders", n0, "->", len(o))
    return o


def clean_items(orders):
    it = pd.read_csv(RAW / "order_items.csv")
    d = it.duplicated().sum()
    it = it.drop_duplicates().reset_index(drop=True)
    log("order_items", "Baris duplikat persis", d, "drop_duplicates()", "Item ganda menggandakan penjualan menu", 0, len(it))

    bad = it["unit_price"].astype(str).str.contains("Rp").sum()
    it["unit_price"] = it["unit_price"].map(rupiah_to_float)
    log("order_items", "Tipe salah: harga berupa teks 'Rp45.000'", bad, "Ekstrak digit lalu ubah ke float",
        "Kolom harga harus numerik untuk dijumlahkan", int(it["unit_price"].isna().sum()), len(it))

    low = (~it["menu_id"].str.match(r"^[A-Z]\d{2}$")).sum()
    it["menu_id"] = it["menu_id"].str.upper().str.strip()
    log("order_items", "Kode menu huruf kecil", low, "upper()", "Kunci relasi ke menu_cost", int((~it["menu_id"].str.match(r"^[A-Z]\d{2}$")).sum()), len(it))

    bad_q = (it["qty"] <= 0) | (it["qty"] > 10)
    nbad = bad_q.sum()
    # line_total dari POS dipakai untuk merekonstruksi qty yang salah ketik (0 atau 25-99)
    it.loc[bad_q, "qty"] = (it.loc[bad_q, "line_total"] / (it.loc[bad_q, "unit_price"] * (1 - it.loc[bad_q, "discount_pct"]))).round().astype(int)
    log("order_items", "Outlier qty (0 atau 25-99, salah ketik)", nbad, "Rekonstruksi qty = line_total / (harga x (1 - diskon))",
        "line_total dari POS konsisten sehingga qty asli bisa dipulihkan tanpa menghapus penjualan", int(((it["qty"] <= 0) | (it["qty"] > 10)).sum()), len(it))

    orphan = (~it["order_id"].isin(orders["order_id"])).sum()
    it = it[it["order_id"].isin(orders["order_id"])]
    log("order_items", "Item tanpa pesanan induk (yatim)", orphan, "Hapus", "Integritas referensial", 0, len(it))
    return it.reset_index(drop=True)


def clean_menu():
    mc = pd.read_csv(RAW / "menu_cost.csv")
    bad = mc["food_cost"].astype(str).str.contains(",").sum()
    mc["food_cost"] = mc["food_cost"].map(rupiah_to_float)
    log("menu_cost", "Tipe salah: food_cost bergaya '15.500,00'", bad, "Konversi format Indonesia ke float", "Perhitungan margin butuh angka", int(mc["food_cost"].isna().sum()), len(mc))
    std = {"burger": "Burger", "steak": "Steak", "chicken wings": "Chicken Wings", "fries & sides": "Fries & Sides",
           "milkshake": "Milkshake", "kopi": "Kopi", "dessert": "Dessert"}
    bad = (~mc["category"].isin(std.values())).sum()
    mc["category"] = mc["category"].str.lower().map(std)
    log("menu_cost", "Label kategori tidak konsisten (burger, STEAK)", bad, "Pemetaan ke 7 kategori baku", "Filter kategori menu harus tepat", int(mc["category"].isna().sum()), len(mc))
    mc["margin_pct"] = (mc["price"] - mc["food_cost"]) / mc["price"] * 100
    mc["food_cost_pct"] = mc["food_cost"] / mc["price"] * 100
    return mc


def clean_inventory():
    iv = pd.read_csv(RAW / "inventory.csv")
    bad = (~iv["date"].str.match(r"^\d{4}-\d{2}-\d{2}$")).sum()
    a = pd.to_datetime(iv["date"], format="%Y-%m-%d", errors="coerce")
    b = pd.to_datetime(iv["date"], format="%d-%m-%Y", errors="coerce")
    iv["date"] = a.fillna(b)
    log("inventory", "Format tanggal campur (dd-mm-yyyy)", bad, "Parsing dua format eksplisit", "Penggabungan dengan pesanan berdasarkan tanggal", int(iv["date"].isna().sum()), len(iv))
    neg = (iv["waste_qty"] < 0).sum()
    iv["waste_qty"] = iv["waste_qty"].abs()
    log("inventory", "waste_qty negatif", neg, "Nilai absolut", "Waste tidak mungkin negatif; tanda minus salah input", int((iv["waste_qty"] < 0).sum()), len(iv))
    miss = iv["closing_qty"].isna().sum()
    calc = iv["opening_qty"] + iv["received_qty"] - iv["used_qty"] - iv["waste_qty"]
    iv["closing_qty"] = iv["closing_qty"].fillna(calc.clip(lower=0).round(1))
    log("inventory", "Nilai kosong closing_qty", miss, "Hitung ulang: awal + terima - pakai - waste",
        "Persamaan neraca stok berlaku, jadi nilai bisa dipulihkan tanpa menebak", int(iv["closing_qty"].isna().sum()), len(iv))
    iv["waste_pct"] = np.where((iv["used_qty"] + iv["waste_qty"]) > 0,
                               iv["waste_qty"] / (iv["used_qty"] + iv["waste_qty"]) * 100, 0)
    iv["stockout"] = iv["stockout_time"].notna()
    return iv


def clean_feedback(orders):
    fb = pd.read_csv(RAW / "feedback.csv")
    d = fb.duplicated().sum()
    fb = fb.drop_duplicates().reset_index(drop=True)
    log("feedback", "Ulasan duplikat", d, "drop_duplicates()", "Satu pesanan satu ulasan", 0, len(fb))
    txt = fb["rating"].astype(str).str.contains("bintang").sum()
    fb["rating"] = pd.to_numeric(fb["rating"].astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    log("feedback", "Tipe salah: rating '5 bintang'", txt, "Ekstrak angka", "Rating dipakai sebagai angka ordinal 1-5", int(fb["rating"].isna().sum()), len(fb))
    out = (~fb["rating"].between(1, 5)).sum()
    fb = fb[fb["rating"].between(1, 5)].copy()
    fb["rating"] = fb["rating"].astype(int)
    log("feedback", "Rating di luar skala 1-5 (0, 6, 7)", out, "Hapus baris",
        "Skala aplikasi 1-5; nilai lain tidak bisa ditafsirkan", 0, len(fb))
    miss = fb["comment"].isna().sum()
    fb["comment"] = fb["comment"].fillna("(tanpa komentar)")
    log("feedback", "Komentar kosong", miss, "Isi '(tanpa komentar)'", "Kategori ulasan tetap tersedia sehingga baris dipertahankan", 0, len(fb))
    fb["feedback_datetime"] = pd.to_datetime(fb["feedback_datetime"])
    fb = fb.merge(orders[["order_id", "service_type"]], on="order_id", how="left")
    return fb


def clean_staff():
    sf = pd.read_csv(RAW / "staff.csv")
    std = {"kasir": "Kasir", "grill cook": "Grill Cook", "pelayan": "Pelayan", "barista": "Barista"}
    bad = sf["role"].str.strip().str.lower().isin(std).sum() - sf["role"].isin(std.values()).sum()
    sf["role"] = sf["role"].map(lambda r: std.get(r.strip().lower(), r.strip()))
    log("staff", "Label peran tidak konsisten", bad, "Pemetaan ke label baku", "Agregasi biaya per peran", 0, len(sf))
    miss = sf["hourly_wage"].isna().sum()
    sf["hourly_wage"] = sf["hourly_wage"].fillna(sf.groupby("role")["hourly_wage"].transform("median"))
    log("staff", "Upah per jam kosong", miss, "Imputasi median per peran", "Upah ditetapkan per peran", int(sf["hourly_wage"].isna().sum()), len(sf))
    return sf


def clean_branches():
    br = pd.read_csv(RAW / "branches.csv")
    bad = br["latitude"].astype(str).str.contains(",").sum()
    br["latitude"] = br["latitude"].astype(str).str.replace(",", ".").astype(float)
    log("branches", "Tipe salah: lintang memakai koma desimal", bad, "Ganti koma dengan titik lalu float", "Koordinat harus numerik untuk peta", 0, len(br))
    return br


def zones_geojson(z: pd.DataFrame) -> dict:
    feats = []
    for r in z.itertuples():
        ring = [[float(a) for a in p.split(",")] for p in r.polygon.split(";")]
        feats.append({"type": "Feature", "id": r.zone_id,
                      "properties": {"zone_id": r.zone_id, "branch_id": r.branch_id, "zone_label": r.zone_label},
                      "geometry": {"type": "Polygon", "coordinates": [ring]}})
    return {"type": "FeatureCollection", "features": feats}


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    LOG.clear()
    orders = clean_orders()
    items = clean_items(orders)
    menu = clean_menu()
    inv = clean_inventory()
    fb = clean_feedback(orders)
    staff = clean_staff()
    br = clean_branches()

    # nilai pesanan dihitung ulang dari item bersih agar konsisten
    agg = items.groupby("order_id")["line_total"].sum()
    done = orders["status"].ne("Dibatalkan")
    mism = (orders.loc[done, "net_amount"] - orders.loc[done, "order_id"].map(agg).fillna(0)).abs().gt(1).sum()
    log("orders", "Validasi silang net_amount vs jumlah line_total item (pesanan tidak batal)", mism,
        "Pemeriksaan saja; tidak ada perubahan bila selisih 0", "Memastikan pembersihan item tidak menggeser pendapatan", int(mism), len(orders))

    for name in ["ingredients", "recipes", "tables"]:
        pd.read_csv(RAW / f"{name}.csv").to_csv(CLEAN / f"{name}.csv", index=False)
    z = pd.read_csv(RAW / "delivery_zones.csv")
    (CLEAN / "delivery_zones.geojson").write_text(json.dumps(zones_geojson(z)), encoding="utf-8")
    z.drop(columns="polygon").to_csv(CLEAN / "delivery_zones.csv", index=False)

    orders.to_csv(CLEAN / "orders.csv", index=False)
    items.to_csv(CLEAN / "order_items.csv", index=False)
    menu.to_csv(CLEAN / "menu_cost.csv", index=False)
    inv.to_csv(CLEAN / "inventory.csv", index=False)
    fb.to_csv(CLEAN / "feedback.csv", index=False)
    staff.to_csv(CLEAN / "staff.csv", index=False)
    br.to_csv(CLEAN / "branches.csv", index=False)
    pd.DataFrame(LOG).to_csv(CLEAN / "cleaning_log.csv", index=False)
    print(pd.DataFrame(LOG)[["tabel", "masalah", "jumlah_ditemukan", "sisa_masalah", "baris_setelah"]].to_string())


if __name__ == "__main__":
    main()
