import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
mp = M.menu_performance(fd)
ui.page_header("Penjualan", "Tren pendapatan, kanal, dan kontribusi menu.", f, d,
               mp[["menu_id", "menu_name", "category", "qty", "revenue", "realized_margin_pct"]], "bford_penjualan_menu.csv")
if done.empty:
    ui.empty_state()
    st.stop()

k = ui.kpis_for(f)
ui.compact_cards(fd, k, ["revenue_per_day", "gross_margin_pct"])

# V-01
grp = done.assign(g=done["channel"].map(C.CHANNEL_GROUP)).groupby(["date", "g"])["net_amount"].sum().unstack(fill_value=0)
half = len(grp) // 2
growth = ((grp.iloc[half:].mean() - grp.iloc[:half].mean()) / grp.iloc[:half].mean().replace(0, pd.NA) * 100).dropna()
fast = growth.idxmax() if len(growth) else "-"
ui.chart_card("V-01 · PB-01", "Pendapatan harian per kanal", "Bagaimana tren pendapatan harian, dan kanal mana yang tumbuh paling cepat?",
              C.v01_revenue_area(fd), "v01",
              insight=(f"Kanal dengan pertumbuhan tertinggi antara paruh pertama dan kedua periode: <b>{fast}</b> "
                       f"(+{growth.max():.0f}%). Lapisan paling bawah (gerai) relatif datar, sedangkan lapisan online menebal."
                       if len(growth) else None),
              table=grp.div(1e6).round(2).reset_index().rename(columns={"date": "tanggal"}),
              alt="Area bertumpuk pendapatan harian per kanal")

c1, c2 = st.columns([1.1, 1])
with c1:
    n80 = int((mp["revenue"].cumsum() / mp["revenue"].sum()).lt(0.8).sum() + 1)
    ev = ui.chart_card("V-02 · PB-02", "Pareto menu", "Menu apa saja yang menyumbang 80% pendapatan? Klik batang untuk detail menu.",
                       C.v02_pareto(fd), "v02", on_select=True,
                       insight=f"{n80} dari {len(mp)} menu menyumbang 80% pendapatan. Tiga burger premium ikut masuk kelompok ini.",
                       table=mp[["menu_name", "category", "qty", "revenue"]].assign(revenue=lambda x: (x.revenue / 1e6).round(1)),
                       alt="Diagram Pareto pendapatan per menu")
with c2:
    sel = None
    try:
        pts = ev.selection.points if ev is not None else []
        if pts:
            sel = pts[0].get("y")
    except AttributeError:
        pts = []
    if sel is None:
        sel = st.session_state.get("menu_drill", mp.iloc[0]["menu_name"])
    st.session_state["menu_drill"] = sel
    with st.container(key="card-menudrill"):
        row = mp[mp["menu_name"] == sel]
        st.markdown(f'<div class="card-head"><div><span class="code">Drill-down menu</span>'
                    f'<h3 class="card-title">{sel}</h3></div></div>', unsafe_allow_html=True)
        if not row.empty:
            r = row.iloc[0]
            st.markdown(ui.tags(r["category"]) + ui.tags(f"harga {C.rp(r['price'])}") +
                        ui.tags(f"margin {C.num(r['realized_margin_pct'], 1)}%".replace(".", ","),
                                "bad" if r["realized_margin_pct"] < 25 else "good") +
                        ui.tags(f"{C.num(r['qty'])} porsi"), unsafe_allow_html=True)
            it = fd.items[(fd.items["menu_name"] == sel) & fd.items["status"].eq("Selesai")]
            g = it.groupby("date")["qty"].sum()
            wed = g.index.dayofweek == 2
            fig = go.Figure(go.Bar(x=g.index, y=g.values, marker=dict(color=["#177638" if w else "#C9D3CC" for w in wed],
                                                                    cornerradius=3),
                                   hovertemplate="%{x|%d/%m}: %{y} porsi<extra></extra>"))
            C.base_layout(fig, 280, legend=False)
            fig.update_layout(yaxis_title="porsi/hari", bargap=0.3)
            fig.add_annotation(x=0, y=1.02, xref="paper", yref="paper", xanchor="left", yanchor="bottom", showarrow=False,
                               text="batang hijau = hari Rabu (promo)", font=dict(size=11, color=C.BRAND["muted"]))
            C.id_date_ticks(fig, g.index.min(), g.index.max())
            st.plotly_chart(fig, config=ui.PLOTLY_CONFIG, key="fig-menudrill", width="stretch")
            byb = it.groupby("branch_id")["qty"].sum().sort_values(ascending=False)
            st.markdown(f'<p class="card-insight"><b>Bacaan:</b> paling laku di {BRANCH_SHORT[byb.index[0]]} '
                        f'({C.num(byb.iloc[0])} porsi). Rata-rata hari Rabu {C.num(g[wed].mean(), 0)} porsi vs {C.num(g[~wed].mean(), 0)} porsi hari lain.</p>',
                        unsafe_allow_html=True)

# V-03
daily = done.groupby("date").agg(rev=("net_amount", "sum"), rain=("is_rain_day", "mean"), pay=("is_payday", "max"),
                                 promo=("is_promo_day", "max"))
eff = []
for col, lab in [("pay", "gajian"), ("promo", "Rabu promo")]:
    a, b = daily.loc[daily[col], "rev"].mean(), daily.loc[~daily[col], "rev"].mean()
    if a == a and b == b and b:
        eff.append(f"{lab} {'+' if a >= b else ''}{(a - b) / b * 100:.0f}%")
ui.chart_card("V-03 · PB-03", "Kalender pendapatan", "Pada tanggal mana penjualan memuncak, dan bagaimana pengaruh gajian, promo, dan hujan?",
              C.v03_calendar(fd), "v03",
              insight=f"Rata-rata pendapatan harian dibanding hari lain: {', '.join(eff)}. Akhir Oktober (gajian) membentuk blok paling gelap."
              if eff else None, alt="Heatmap kalender pendapatan harian")
