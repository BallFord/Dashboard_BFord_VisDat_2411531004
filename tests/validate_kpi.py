"""Validasi KPI: nilai dashboard (src/metrics.py, pandas) dibandingkan dengan
perhitungan manual independen memakai SQL (sqlite3, pustaka standar Python)
langsung dari file CSV bersih. Selisih harus 0.

Jalankan: python tests/validate_kpi.py
Keluaran : docs/hasil_validasi_kpi.csv
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import metrics as M  # noqa: E402

CLEAN = ROOT / "data" / "clean"


def build_db() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    for t in ["orders", "order_items", "menu_cost", "inventory", "ingredients", "tables", "branches", "feedback"]:
        pd.read_csv(CLEAN / f"{t}.csv").to_sql(t, con, index=False)
    return con


def sql_kpis(con, start, end, branches, cats, chans) -> dict:
    b = ",".join(f"'{x}'" for x in branches)
    c = ",".join(f"'{x}'" for x in cats)
    ch = ",".join(f"'{x}'" for x in chans)
    all_cat = set(cats) >= set(M.CATEGORIES)
    # pesanan yang lolos filter
    base = f"""SELECT * FROM orders WHERE substr(date,1,10) BETWEEN '{start}' AND '{end}'
               AND branch_id IN ({b}) AND channel IN ({ch})"""
    if not all_cat:
        base += f""" AND order_id IN (SELECT oi.order_id FROM order_items oi JOIN menu_cost m USING(menu_id)
                                      WHERE m.category IN ({c}))"""
    con.execute("DROP VIEW IF EXISTS fo")
    con.execute(f"CREATE TEMP VIEW fo AS {base}")
    if all_cat:
        net_sql = "SELECT SUM(net_amount) FROM fo WHERE status='Selesai'"
    else:
        net_sql = f"""SELECT SUM(oi.line_total) FROM order_items oi JOIN menu_cost m USING(menu_id)
                      JOIN fo USING(order_id) WHERE fo.status='Selesai' AND m.category IN ({c})"""
    q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    net = q(net_sql) or 0
    days = q("SELECT COUNT(DISTINCT substr(date,1,10)) FROM fo")
    n = q("SELECT COUNT(*) FROM fo WHERE status='Selesai'")
    food = q(f"""SELECT SUM(oi.qty * m.food_cost) FROM order_items oi JOIN menu_cost m USING(menu_id)
                 JOIN fo USING(order_id) WHERE fo.status='Selesai' AND m.category IN ({c})""") or 0
    w = con.execute(f"""SELECT SUM(i.waste_qty*g.unit_cost), SUM(i.used_qty*g.unit_cost) FROM inventory i
                        JOIN ingredients g USING(ingredient_id)
                        WHERE substr(i.date,1,10) BETWEEN '{start}' AND '{end}' AND i.branch_id IN ({b})""").fetchone()
    occ_num = q("SELECT SUM(seat_minutes) FROM fo WHERE status='Selesai' AND service_type='Dine-in'") or 0
    occ_den = q("""SELECT SUM(nt * (br.close_hour - br.open_hour) * 60 * dd) FROM
                   (SELECT branch_id, COUNT(DISTINCT substr(date,1,10)) dd FROM fo
                    WHERE status='Selesai' AND service_type='Dine-in' GROUP BY branch_id) x
                   JOIN (SELECT branch_id, COUNT(*) nt FROM tables GROUP BY branch_id) t USING(branch_id)
                   JOIN branches br USING(branch_id)""") or 0
    return {
        "revenue": net,
        "revenue_per_day": net / days,
        "orders": n,
        "avg_prep": q("SELECT AVG(prep_minutes) FROM fo WHERE status='Selesai'"),
        "delayed_pct": q("SELECT AVG(CASE WHEN prep_minutes > prep_target_min THEN 1.0 ELSE 0 END)*100 FROM fo WHERE status='Selesai'"),
        "occupancy_pct": occ_num / occ_den * 100 if occ_den else 0,
        "gross_margin_pct": (net - food) / net * 100 if net else 0,
        "waste_pct": w[0] / (w[0] + w[1]) * 100,
        "ontime_delivery_pct": q("""SELECT AVG(CASE WHEN delivery_minutes <= 40 THEN 1.0 ELSE 0 END)*100 FROM fo
                                    WHERE status='Selesai' AND service_type='Delivery'"""),
        "delivery_rating": q("""SELECT AVG(f.rating) FROM feedback f JOIN fo USING(order_id)
                                WHERE f.service_type='Delivery'"""),
    }


SCENARIOS = [
    ("S1 Semua data", "2026-10-06", "2026-11-09", None, None, None),
    ("S2 Cabang Pekanbaru Mall", "2026-10-06", "2026-11-09", ["PKU-MAL"], None, None),
    ("S3 Periode 20 Okt-2 Nov", "2026-10-20", "2026-11-02", None, None, None),
    ("S4 Kanal online saja", "2026-10-06", "2026-11-09", None, None, ["GoFood", "GrabFood", "ShopeeFood", "Web BFord"]),
    ("S5 Kategori Burger, Medan", "2026-10-06", "2026-11-09", ["MDN-CBD", "MDN-RRD"], ["Burger"], None),
]
KEYS = ["revenue", "revenue_per_day", "orders", "avg_prep", "delayed_pct", "occupancy_pct", "gross_margin_pct",
        "waste_pct", "ontime_delivery_pct", "delivery_rating"]


def main():
    d = M.load()
    con = build_db()
    rows = []
    for name, s, e, br, cat, ch in SCENARIOS:
        br = br or list(d.branches["branch_id"])
        cat = cat or list(M.CATEGORIES)
        ch = ch or list(M.CHANNELS)
        dash = M.kpis(M.apply_filter(d, M.Filter(pd.Timestamp(s), pd.Timestamp(e), br, cat, ch)))
        man = sql_kpis(con, s, e, br, cat, ch)
        for k in KEYS:
            a, b = round(float(dash[k]), 4), round(float(man[k]), 4)
            rows.append({"skenario": name, "kpi": k, "dashboard": a, "manual_sql": b, "selisih": round(a - b, 6)})
    out = pd.DataFrame(rows)
    (ROOT / "docs").mkdir(exist_ok=True)
    out.to_csv(ROOT / "docs" / "hasil_validasi_kpi.csv", index=False)
    print(out.to_string(index=False))
    bad = out[out["selisih"].abs() > 0]
    print(f"\n{len(out)} perbandingan, {len(bad)} berbeda")
    sys.exit(1 if len(bad) else 0)


if __name__ == "__main__":
    main()
