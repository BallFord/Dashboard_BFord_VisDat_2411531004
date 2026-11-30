import streamlit as st

import ui
from ui import C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
mp = M.menu_performance(fd)
wf = M.profit_waterfall(fd)
ui.page_header("Food Cost & Profit", "Margin menu dan struktur biaya sampai laba operasional.", f, d,
               mp[["menu_name", "category", "price", "qty", "revenue", "food_cost", "realized_margin_pct", "gross_profit"]],
               "bford_margin_menu.csv")
if done.empty:
    ui.empty_state()
    st.stop()
k = ui.kpis_for(f)
profit = wf.iloc[-1]["nilai"]
net = done["net_amount"].sum()
ui.kpi_grid([ui.kpi_card(fd, k, "gross_margin_pct", compact=True),
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Laba operasional</span><span class="kind">lagging</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{C.rp(profit)}</div></div><div class="kpi-foot">'
             f'<span class="target">{C.num(profit / net * 100, 1)}% dari pendapatan bersih (estimasi)</span></div></div>',
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Menu margin &lt; 25%</span><span class="kind">leading</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{(mp.realized_margin_pct < 25).sum()}<small>menu</small></div></div>'
             f'<div class="kpi-foot"><span class="status {"bad" if (mp.realized_margin_pct < 25).any() else "ok"}">target 0</span></div></div>'])
_ins = ui.page_insights(fd, "Food Cost & Profit")
if _ins:
    ui.insight_panel(_ins, P, key="ins-page")
low = mp[mp["realized_margin_pct"] < 25]
ui.chart_card("V-09 · PB-09", "Margin vs volume menu", "Menu mana yang bermargin di bawah 25%, dan berapa volumenya?",
              C.v09_margin_scatter(fd), "v09",
              insight=(f"{len(low)} menu premium (belah ketupat merah) terjual {C.num(low.qty.sum())} porsi. "
                       f"Bila harganya dinaikkan 15%, margin ketiganya menjadi {C.num((1 - (1 - low.realized_margin_pct.min() / 100) / 1.15) * 100, 1)}"
                       f"-{C.num((1 - (1 - low.realized_margin_pct.max() / 100) / 1.15) * 100, 1)}%.") if len(low) else "Semua menu di atas batas.",
              table=mp[["menu_name", "realized_margin_pct", "qty", "revenue"]].round(1), alt="Scatter margin dan volume menu")
costs = wf.iloc[1:-1].sort_values("nilai").reset_index(drop=True)
biggest = costs.iloc[0]
rank_comm = int(costs.index[costs["langkah"].eq("Komisi platform")][0]) + 1
ui.chart_card("V-10 · PB-10", "Dari penjualan ke laba", "Ke mana saja pendapatan terserap sebelum menjadi laba operasional?",
              C.v10_waterfall(fd), "v10",
              insight=f"Pengurang terbesar: {biggest.langkah} ({C.rp(-biggest.nilai)}). Komisi platform "
                      f"{C.rp(-wf.set_index('langkah').loc['Komisi platform', 'nilai'])} menjadi pengurang terbesar ke-{rank_comm}.",
              table=wf.assign(nilai_juta=lambda x: (x.nilai / 1e6).round(1))[["langkah", "nilai_juta"]],
              alt="Waterfall dari penjualan kotor ke laba operasional")
st.caption("Tenaga kerja = upah per jam × 8 jam × 6/7 hari; sewa = sewa bulanan ÷ 30; utilitas = 6% pendapatan bersih. "
           "Bila filter kategori aktif, biaya tetap dibagi sebanding porsi pendapatan.")
