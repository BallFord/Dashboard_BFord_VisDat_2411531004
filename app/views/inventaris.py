import pandas as pd
import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd, P = ui.page_ctx()
inv = fd.inventory
ui.page_header("Inventaris", "Waste bahan dan kejadian stok habis.", f, d,
               inv[["date", "branch_id", "ingredient_name", "opening_qty", "received_qty", "used_qty", "waste_qty", "closing_qty",
                    "waste_pct", "stockout_time"]], "bford_inventaris.csv")
if inv.empty:
    ui.empty_state()
    st.stop()
k = ui.kpis_for(f)
so = inv[inv["stockout"]]
ui.kpi_grid([ui.kpi_card(fd, k, "waste_pct", compact=True),
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Nilai waste</span><span class="kind">lagging</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{C.rp(inv.waste_cost.sum())}</div></div>'
             f'<div class="kpi-foot"><span class="target">{C.rp(inv.waste_cost.sum() / max(1, inv.date.nunique()))} per hari</span></div></div>',
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Kejadian patty habis</span><span class="kind">leading</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{len(so)}<small>kali</small></div></div>'
             f'<div class="kpi-foot"><span class="status {"bad" if len(so) else "ok"}">{"✕ target 0" if len(so) else "✓ target 0"}</span>'
             f'<span class="target">penjualan hilang {C.rp(fd.orders.lost_sales.sum())}</span></div></div>'])
_ins = ui.page_insights(fd, "Inventaris")
if _ins:
    ui.insight_panel(_ins, P, key="ins-page")

w = inv.groupby("ingredient_name")[["waste_qty", "used_qty", "waste_cost"]].sum()
w["waste_pct"] = w["waste_qty"] / (w["waste_qty"] + w["used_qty"]) * 100
w = w.sort_values("waste_pct", ascending=False)
c1, c2 = st.columns([1.1, 1])
with c1:
    top2 = w.head(2)
    ui.chart_card("V-07 · PB-07", "Waste per bahan", "Bahan apa yang waste-nya melewati batas 8%?", C.v07_waste_bullet(fd), "v07",
                  insight=f"{top2.index[0]} ({C.num(top2.waste_pct.iloc[0], 1)}%) dan {top2.index[1]} ({C.num(top2.waste_pct.iloc[1], 1)}%) "
                          f"melewati batas. Nilainya {C.rp(top2.waste_cost.sum())}, "
                          f"{top2.waste_cost.sum() / w.waste_cost.sum() * 100:.0f}% dari seluruh waste.",
                  table=w.round(1).reset_index(), alt="Bullet chart persentase waste per bahan dengan batas 8%")
with c2:
    sat = (so["date"].dt.dayofweek == 5).sum() if len(so) else 0
    ui.chart_card("V-08 · PB-08", "Jam stok patty habis", "Kapan dan di cabang mana stok patty habis?", C.v08_stockout_dots(fd), "v08",
                  insight=(f"{sat} dari {len(so)} kejadian terjadi Sabtu, umumnya pukul 18.00-21.00. Pemasok tidak mengirim pada Sabtu, "
                           "sementara stok Jumat hanya menutup sebagian kebutuhan Sabtu.") if len(so) else "Tidak ada stok habis pada filter ini.",
                  table=so[["date", "branch_id", "stockout_time"]].assign(branch=lambda x: x.branch_id.map(BRANCH_SHORT)) if len(so) else None,
                  alt="Dot plot tanggal dan jam stok patty habis per cabang")
