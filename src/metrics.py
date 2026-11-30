"""Pemuatan data bersih, filter, KPI, metrik turunan, dan aturan insight.

Modul ini dipakai bersama oleh dashboard (app/) dan notebook EDA sehingga
angka di keduanya selalu sama.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"

ONLINE = ["GoFood", "GrabFood", "ShopeeFood", "Web BFord"]
CHANNELS = ["Kasir", "QR Meja", "Drive-thru", "GoFood", "GrabFood", "ShopeeFood", "Web BFord"]
CATEGORIES = ["Burger", "Steak", "Chicken Wings", "Fries & Sides", "Milkshake", "Kopi", "Dessert"]
STATIONS = ["Grill", "Fryer", "Assembly", "Beverage", "Dessert"]

# Target KPI (lihat Bab I.6)
TARGETS = {
    "revenue_per_day": 135_000_000,  # Rp per hari, seluruh cabang (+5% dari kondisi awal)
    "delayed_pct": 8.0,              # % pesanan melewati target persiapan (maks)
    "avg_prep": 10.0,                # menit (maks)
    "occupancy_pct": 30.0,           # % rata-rata seluruh jam buka (min)
    "gross_margin_pct": 60.0,        # % (min)
    "waste_pct": 3.0,                # % nilai bahan (maks)
    "ontime_delivery_pct": 85.0,     # % pengantaran <= 40 menit (min)
    "delivery_rating": 4.2,          # bintang (min)
    "low_margin": 25.0,              # ambang margin menu
}


@dataclass
class Data:
    orders: pd.DataFrame
    items: pd.DataFrame
    menu: pd.DataFrame
    inventory: pd.DataFrame
    ingredients: pd.DataFrame
    tables: pd.DataFrame
    staff: pd.DataFrame
    branches: pd.DataFrame
    feedback: pd.DataFrame
    zones: pd.DataFrame
    geojson: dict
    log: pd.DataFrame = field(default_factory=pd.DataFrame)


def load(base: Path = CLEAN) -> Data:
    orders = pd.read_csv(base / "orders.csv", parse_dates=["order_datetime", "date"])
    menu = pd.read_csv(base / "menu_cost.csv")
    items = pd.read_csv(base / "order_items.csv")
    items = items.merge(menu[["menu_id", "menu_name", "category", "food_cost", "is_premium", "station"]],
                        on="menu_id", how="left")
    items["food_cost_total"] = items["food_cost"] * items["qty"]
    items = items.merge(orders[["order_id", "branch_id", "date", "channel", "status", "hour"]], on="order_id", how="left")
    inv = pd.read_csv(base / "inventory.csv", parse_dates=["date"])
    ing = pd.read_csv(base / "ingredients.csv")
    inv = inv.merge(ing[["ingredient_id", "ingredient_name", "unit", "unit_cost"]], on="ingredient_id", how="left")
    inv["waste_cost"] = inv["waste_qty"] * inv["unit_cost"]
    inv["used_cost"] = inv["used_qty"] * inv["unit_cost"]
    fb = pd.read_csv(base / "feedback.csv", parse_dates=["feedback_datetime"])
    fb = fb.merge(orders[["order_id", "date"]], on="order_id", how="left")
    zones = pd.read_csv(base / "delivery_zones.csv")
    geo = json.loads((base / "delivery_zones.geojson").read_text(encoding="utf-8"))
    log = pd.read_csv(base / "cleaning_log.csv") if (base / "cleaning_log.csv").exists() else pd.DataFrame()
    return Data(orders, items, menu, inv, ing, pd.read_csv(base / "tables.csv"), pd.read_csv(base / "staff.csv"),
                pd.read_csv(base / "branches.csv"), fb, zones, geo, log)


@dataclass
class Filter:
    start: pd.Timestamp
    end: pd.Timestamp
    branches: list[str]
    categories: list[str]
    channels: list[str]

    @property
    def all_categories(self) -> bool:
        return set(self.categories) >= set(CATEGORIES)


def apply_filter(d: Data, f: Filter) -> Data:
    """Kembalikan salinan Data yang sudah difilter. Filter kategori bekerja di level item:
    pesanan dipertahankan bila memuat minimal satu item dari kategori terpilih, dan
    nilai penjualan dihitung dari item kategori itu saja."""
    o = d.orders
    om = o["date"].between(f.start, f.end) & o["branch_id"].isin(f.branches) & o["channel"].isin(f.channels)
    it = d.items[d.items["order_id"].isin(o.loc[om, "order_id"]) & d.items["category"].isin(f.categories)]
    if not f.all_categories:
        om &= o["order_id"].isin(it["order_id"])
    orders = o[om].copy()
    orders["net_amount_all"] = orders["net_amount"]
    if not f.all_categories:
        sales = it.groupby("order_id")["line_total"].sum()
        orders["net_amount"] = orders["order_id"].map(sales).fillna(0)
        orders["commission_amount"] = orders["net_amount"] * orders["channel"].map(
            {"GoFood": .2, "GrabFood": .2, "ShopeeFood": .18}).fillna(0)
    inv = d.inventory[d.inventory["date"].between(f.start, f.end) & d.inventory["branch_id"].isin(f.branches)]
    fb = d.feedback[d.feedback["order_id"].isin(orders["order_id"])]
    return Data(orders, it, d.menu, inv, d.ingredients, d.tables[d.tables["branch_id"].isin(f.branches)],
                d.staff[d.staff["branch_id"].isin(f.branches)], d.branches[d.branches["branch_id"].isin(f.branches)],
                fb, d.zones[d.zones["branch_id"].isin(f.branches)], d.geojson, d.log)


# ------------------------------------------------------------------ metrik turunan
def completed(o: pd.DataFrame) -> pd.DataFrame:
    return o[o["status"].eq("Selesai")]


def n_days(o: pd.DataFrame) -> int:
    return max(1, o["date"].nunique())


def occupancy(d: Data) -> float:
    """Okupansi meja = menit-meja terpakai / (jumlah meja x menit buka x hari)."""
    o = completed(d.orders)
    dine = o[o["service_type"].eq("Dine-in")]
    if dine.empty or d.tables.empty:
        return 0.0
    br = d.branches.set_index("branch_id")
    used = dine.groupby("branch_id")["seat_minutes"].sum()
    days = dine.groupby("branch_id")["date"].nunique()
    cap = sum(len(d.tables[d.tables.branch_id == b]) * (br.loc[b, "close_hour"] - br.loc[b, "open_hour"]) * 60 * days[b]
              for b in used.index)
    return float(used.sum() / cap * 100) if cap else 0.0


def occupancy_by_hour(d: Data) -> pd.DataFrame:
    """Rata-rata okupansi per jam per cabang (meja terisi pada menit ke-30 setiap jam)."""
    o = completed(d.orders)
    dine = o[o["service_type"].eq("Dine-in")].copy()
    if dine.empty:
        return pd.DataFrame(columns=["branch_id", "hour", "occupancy_pct"])
    start = dine["order_datetime"] + pd.to_timedelta(dine["wait_table_min"].fillna(0), unit="m")
    end = start + pd.to_timedelta(dine["seat_minutes"], unit="m")
    rows = []
    ntab = d.tables.groupby("branch_id").size()
    br = d.branches.set_index("branch_id")
    for b, g in dine.assign(s=start, e=end).groupby("branch_id"):
        days = g["date"].nunique()
        for h in range(int(br.loc[b, "open_hour"]), int(br.loc[b, "close_hour"])):
            tick = g["date"] + pd.Timedelta(hours=h, minutes=30)
            occ = ((g["s"] <= tick) & (g["e"] > tick)).sum()
            rows.append([b, h, occ / (ntab[b] * days) * 100])
    return pd.DataFrame(rows, columns=["branch_id", "hour", "occupancy_pct"])


def gross_margin(d: Data) -> float:
    o = completed(d.orders)
    net = o["net_amount"].sum()
    fc = d.items[d.items["order_id"].isin(o["order_id"])]["food_cost_total"].sum()
    return float((net - fc) / net * 100) if net else 0.0


def waste_pct(d: Data) -> float:
    inv = d.inventory
    tot = inv["used_cost"].sum() + inv["waste_cost"].sum()
    return float(inv["waste_cost"].sum() / tot * 100) if tot else 0.0


def kpis(d: Data) -> dict:
    o = d.orders
    c = completed(o)
    deliv = c[c["service_type"].eq("Delivery")]
    fbd = d.feedback[d.feedback["service_type"].eq("Delivery")]
    days = n_days(o) if len(o) else 1
    return {
        "revenue": float(c["net_amount"].sum()),
        "revenue_per_day": float(c["net_amount"].sum() / days),
        "orders": int(len(c)),
        "aov": float(c["net_amount"].mean()) if len(c) else 0.0,
        "avg_prep": float(c["prep_minutes"].mean()) if len(c) else 0.0,
        "delayed_pct": float(c["is_delayed"].mean() * 100) if len(c) else 0.0,
        "occupancy_pct": occupancy(d),
        "gross_margin_pct": gross_margin(d),
        "waste_pct": waste_pct(d),
        "ontime_delivery_pct": float((deliv["delivery_minutes"] <= 40).mean() * 100) if len(deliv) else 0.0,
        "delivery_rating": float(fbd["rating"].mean()) if len(fbd) else 0.0,
        "burgers_sold": int(d.items[d.items["category"].eq("Burger") & d.items["status"].eq("Selesai")]["qty"].sum()),
        "cancel_stockout": int((o["cancel_reason"] == "Stok habis").sum()),
        "lost_sales": float(o["lost_sales"].sum()),
        "days": days,
    }


KPI_META = {  # label, satuan, arah baik, kunci target, jenis indikator
    "revenue_per_day": ("Pendapatan bersih / hari", "Rp", "up", "revenue_per_day", "lagging"),
    "delayed_pct": ("Pesanan terlambat", "%", "down", "delayed_pct", "leading"),
    "gross_margin_pct": ("Margin kotor", "%", "up", "gross_margin_pct", "lagging"),
    "occupancy_pct": ("Okupansi meja", "%", "up", "occupancy_pct", "lagging"),
    "avg_prep": ("Rata-rata waktu persiapan", "menit", "down", "avg_prep", "leading"),
    "waste_pct": ("Food waste", "%", "down", "waste_pct", "leading"),
    "ontime_delivery_pct": ("Antar tepat waktu", "%", "up", "ontime_delivery_pct", "leading"),
    "delivery_rating": ("Rating delivery", "★", "up", "delivery_rating", "lagging"),
}


def on_target(key: str, value: float) -> bool:
    _, _, direction, tkey, _ = KPI_META[key]
    t = TARGETS[tkey]
    return value >= t if direction == "up" else value <= t


def daily_series(d: Data, key: str) -> pd.Series:
    """Deret harian untuk mini bar chart di kartu KPI."""
    c = completed(d.orders)
    if key == "revenue_per_day":
        return c.groupby("date")["net_amount"].sum()
    if key == "delayed_pct":
        return c.groupby("date")["is_delayed"].mean() * 100
    if key == "avg_prep":
        return c.groupby("date")["prep_minutes"].mean()
    if key == "gross_margin_pct":
        fc = d.items[d.items["status"].eq("Selesai")].groupby("date")["food_cost_total"].sum()
        net = c.groupby("date")["net_amount"].sum()
        return (net - fc) / net * 100
    if key == "occupancy_pct":
        dine = c[c["service_type"].eq("Dine-in")]
        br = d.branches.set_index("branch_id")
        cap = sum(len(d.tables[d.tables.branch_id == b]) * (br.loc[b, "close_hour"] - br.loc[b, "open_hour"]) * 60
                  for b in d.branches["branch_id"])
        return dine.groupby("date")["seat_minutes"].sum() / cap * 100 if cap else pd.Series(dtype=float)
    if key == "waste_pct":
        g = d.inventory.groupby("date")[["waste_cost", "used_cost"]].sum()
        return g["waste_cost"] / (g["waste_cost"] + g["used_cost"]) * 100
    if key == "ontime_delivery_pct":
        dl = c[c["service_type"].eq("Delivery")]
        return (dl["delivery_minutes"] <= 40).groupby(dl["date"]).mean() * 100
    if key == "delivery_rating":
        f = d.feedback[d.feedback["service_type"].eq("Delivery")]
        return f.groupby("date")["rating"].mean()
    raise KeyError(key)


def profit_waterfall(d: Data) -> pd.DataFrame:
    """Langkah dari penjualan kotor ke laba operasional (Rp)."""
    c = completed(d.orders)
    days = n_days(d.orders) if len(d.orders) else 1
    gross = c["gross_amount"].sum() if d.items.empty or set(d.items["category"].unique()) >= set(CATEGORIES) else \
        d.items[d.items["order_id"].isin(c["order_id"])].eval("qty * unit_price").sum()
    net = c["net_amount"].sum()
    discount = gross - net
    commission = c["commission_amount"].sum()
    food = d.items[d.items["order_id"].isin(c["order_id"])]["food_cost_total"].sum()
    waste = d.inventory["waste_cost"].sum()
    full = c["net_amount_all"].sum() if "net_amount_all" in c else net
    share = net / full if full else 1.0  # biaya tetap dibagi proporsional bila kategori difilter
    labor = d.staff["hourly_wage"].sum() * 8 * days * 6 / 7 * min(1.0, share)
    rent = d.branches["monthly_rent"].sum() / 30 * days * min(1.0, share)
    overhead = net * 0.06  # listrik, gas, air, internet
    profit = net - commission - food - waste - labor - rent - overhead
    steps = [("Penjualan kotor", gross), ("Diskon promo", -discount), ("Komisi platform", -commission),
             ("Food cost (HPP)", -food), ("Waste bahan", -waste), ("Tenaga kerja", -labor),
             ("Sewa tempat", -rent), ("Utilitas & lainnya", -overhead), ("Laba operasional", profit)]
    return pd.DataFrame(steps, columns=["langkah", "nilai"])


def menu_performance(d: Data) -> pd.DataFrame:
    it = d.items[d.items["status"].eq("Selesai")]
    g = it.groupby(["menu_id", "menu_name", "category", "is_premium"]).agg(
        qty=("qty", "sum"), revenue=("line_total", "sum"), food_cost=("food_cost_total", "sum")).reset_index()
    g = g.merge(d.menu[["menu_id", "price", "margin_pct"]], on="menu_id")
    g["realized_margin_pct"] = (g["revenue"] - g["food_cost"]) / g["revenue"] * 100
    g["gross_profit"] = g["revenue"] - g["food_cost"]
    return g.sort_values("revenue", ascending=False)


def branch_summary(d: Data) -> pd.DataFrame:
    c = completed(d.orders)
    rows = []
    for b in d.branches.itertuples():
        cb = c[c.branch_id == b.branch_id]
        sub = Data(d.orders[d.orders.branch_id == b.branch_id], d.items[d.items.branch_id == b.branch_id], d.menu,
                   d.inventory[d.inventory.branch_id == b.branch_id], d.ingredients,
                   d.tables[d.tables.branch_id == b.branch_id], d.staff[d.staff.branch_id == b.branch_id],
                   d.branches[d.branches.branch_id == b.branch_id], d.feedback[d.feedback.branch_id == b.branch_id],
                   d.zones, d.geojson)
        k = kpis(sub) if len(cb) else None
        rows.append({"branch_id": b.branch_id, "branch_name": b.branch_name, "city": b.city, "branch_type": b.branch_type,
                     "revenue": cb["net_amount"].sum(), "orders": len(cb),
                     "online_share": cb["channel"].isin(ONLINE).mean() * 100 if len(cb) else 0,
                     "delayed_pct": k["delayed_pct"] if k else 0, "gross_margin_pct": k["gross_margin_pct"] if k else 0,
                     "delivery_rating": k["delivery_rating"] if k else 0,
                     "stockout_days": int(d.inventory[(d.inventory.branch_id == b.branch_id) & d.inventory.stockout]["date"].nunique()),
                     "trend": cb.groupby("date")["net_amount"].sum().tolist()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ insight otomatis
def idn(v: float, dec: int = 1) -> str:
    """Format angka gaya Indonesia: 1.234,5"""
    return f"{v:,.{dec}f}".replace(",", "#").replace(".", ",").replace("#", ".")


@dataclass
class Insight:
    level: str      # "bahaya" | "peringatan" | "baik"
    title: str
    detail: str
    action: str
    page: str


def insights(d: Data) -> list[Insight]:
    """Tujuh aturan bisnis (Bab I.7). Semua dihitung dari data yang sudah difilter."""
    out: list[Insight] = []
    c = completed(d.orders)
    if c.empty:
        return [Insight("peringatan", "Tidak ada data", "Kombinasi filter tidak menghasilkan pesanan.",
                        "Perluas periode, cabang, kategori, atau kanal.", "Ringkasan")]
    # R1 margin menu rendah
    mp = menu_performance(d)
    low = mp[mp["realized_margin_pct"] < TARGETS["low_margin"]]
    if len(low):
        names = ", ".join(low.sort_values("realized_margin_pct")["menu_name"].head(3))
        out.append(Insight("bahaya", f"{len(low)} menu bermargin < 25%",
                           f"{names}. Menyumbang Rp{idn(low['revenue'].sum() / 1e6, 1)} juta penjualan dengan laba kotor hanya Rp{idn(low['gross_profit'].sum() / 1e6, 1)} juta.",
                           "Naikkan harga 10-15% atau ganti keju impor dengan keju lokal; uji di satu cabang dulu.",
                           "Food Cost & Profit"))
    # R2 keterlambatan dapur + station penyebab
    dl = c["is_delayed"].mean() * 100
    if dl > TARGETS["delayed_pct"]:
        st = c[c["is_delayed"]]["bottleneck_station"].value_counts(normalize=True) * 100
        top = st.index[0]
        out.append(Insight("bahaya" if dl > 12 else "peringatan", f"Pesanan terlambat {idn(dl, 1)}% (target ≤ 8%)",
                           f"Station {top} menjadi penyebab pada {st.iloc[0]:.0f}% pesanan terlambat.",
                           f"Tambah satu kru {top} pada jam puncak online dan pisahkan antrean pesanan delivery.",
                           "Pesanan & Dapur"))
    # R3 waste roti/selada
    wb = d.inventory.groupby("ingredient_name").apply(
        lambda g: g["waste_qty"].sum() / max(1e-9, g["waste_qty"].sum() + g["used_qty"].sum()) * 100, include_groups=False)
    high = wb[wb > 8].sort_values(ascending=False)
    if len(high):
        out.append(Insight("peringatan", f"Waste tinggi: {', '.join(high.index[:2])}",
                           " · ".join(f"{k} {idn(v, 1)}%" for k, v in high.head(3).items()) + " (batas 8% per bahan).",
                           "Pesan roti dan selada dua kali sehari dalam jumlah kecil; terapkan FIFO dan label tanggal.",
                           "Inventaris"))
    # R4 stok patty habis
    so = d.inventory[d.inventory["stockout"]]
    if len(so):
        sat = (so["date"].dt.dayofweek == 5).sum()
        out.append(Insight("bahaya", f"Stok patty habis {len(so)} kali",
                           f"{sat} di antaranya terjadi Sabtu, rata-rata pukul {pd.to_datetime(so['stockout_time'], format='%H:%M').dt.hour.mean():.0f}.00. Estimasi penjualan hilang Rp{idn(d.orders['lost_sales'].sum() / 1e6, 1)} juta.",
                           "Naikkan par stok Jumat untuk Sabtu atau minta kiriman Sabtu pagi.", "Inventaris"))
    # R5 kualitas delivery
    dv = c[c["service_type"].eq("Delivery")]
    if len(dv):
        ontime = (dv["delivery_minutes"] <= 40).mean() * 100
        rating = d.feedback[d.feedback["service_type"].eq("Delivery")]["rating"].mean()
        cold = dv["food_cold"].astype(float).mean() * 100
        if ontime < TARGETS["ontime_delivery_pct"] or (rating and rating < TARGETS["delivery_rating"]):
            out.append(Insight("bahaya" if ontime < 75 else "peringatan",
                               f"Delivery tepat waktu {ontime:.0f}%, rating {idn(rating, 2)}",
                               f"{cold:.0f}% pesanan delivery tiba dingin. Keluhan teratas berasal dari pengantaran.",
                               "Pakai kemasan berventilasi untuk fries/wings dan batasi radius saat hujan.",
                               "Delivery & Kanal Online"))
    # R6 okupansi rendah
    occ = occupancy(d)
    if occ < TARGETS["occupancy_pct"] and c["service_type"].eq("Dine-in").any():
        out.append(Insight("peringatan", f"Okupansi meja {occ:.0f}% (target ≥ 30%)",
                           "Meja kosong di luar jam makan siang dan malam.",
                           "Buat paket sore (15.00-17.00) atau kurangi meja aktif pada jam sepi.", "Meja"))
    # R7 margin kotor
    gm = gross_margin(d)
    if gm >= TARGETS["gross_margin_pct"]:
        out.append(Insight("baik", f"Margin kotor {idn(gm, 1)}% sesuai target", "Food cost keseluruhan masih terkendali.",
                           "Pertahankan; pantau menu premium.", "Food Cost & Profit"))
    else:
        out.append(Insight("peringatan", f"Margin kotor {idn(gm, 1)}% di bawah 60%", "Food cost naik relatif terhadap penjualan.",
                           "Periksa harga bahan dan porsi menu premium.", "Food Cost & Profit"))
    order = {"bahaya": 0, "peringatan": 1, "baik": 2}
    return sorted(out, key=lambda i: order[i.level])
