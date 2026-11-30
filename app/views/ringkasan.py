import html
import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
ui.page_header("Ringkasan", "Kinerja lima cabang BFord dalam satu layar.", f, d,
               done[["order_id", "branch_id", "order_datetime", "channel", "service_type", "net_amount", "prep_minutes",
                     "is_delayed", "delivery_minutes", "status"]], "bford_ringkasan.csv")
if done.empty:
    ui.empty_state()
    st.stop()

k = ui.kpis_for(f)
ui.kpi_grid([ui.kpi_card(fd, k, "revenue_per_day", dark=True), ui.kpi_card(fd, k, "delayed_pct"),
             ui.kpi_card(fd, k, "gross_margin_pct"), ui.kpi_card(fd, k, "occupancy_pct")])

c1, c2 = st.columns([2.05, 1])
with c1:
    g = done.groupby("date")["net_amount"].sum()
    above = (g >= M.TARGETS["revenue_per_day"] * len(fd.branches) / 5).sum()
    ui.chart_card("Penjualan", "Pendapatan bersih harian", "Berapa hari pendapatan mencapai target harian?",
                  C.s05_daily_revenue(fd), "daily",
                  insight=f"{above} dari {len(g)} hari mencapai target. Hari tertinggi {g.idxmax():%d/%m} "
                          f"({C.rp(g.max())}); batang hitam menandai hari itu.",
                  alt="Grafik batang pendapatan bersih harian dengan garis target")
with c2:
    with st.container(key="hero-sum"):
        lost = fd.orders["lost_sales"].sum()
        sold = fd.items[fd.items["status"].eq("Selesai")]
        top = sold.groupby("menu_name")["qty"].sum().sort_values(ascending=False).head(1)
        st.markdown(
            f'<p class="hero-label">Burger terjual</p>'
            f'<div class="hero-num">{C.num(k["burgers_sold"])}<small>porsi</small></div>'
            f'<p class="hero-sub">dari {C.num(k["orders"])} pesanan selesai · rata-rata {C.rp(k["aov"])}/pesanan</p>'
            f'<div class="hero-item"><span class="ic" aria-hidden="true">!</span><div><b>{C.rp(lost)}</b>'
            f'<small>penjualan hilang karena patty habis ({k["cancel_stockout"]} pesanan batal)</small></div></div>'
            f'<div class="hero-item"><span class="ic" aria-hidden="true">%</span><div><b>{C.num(done["channel"].isin(M.ONLINE).mean() * 100, 1)}%</b>'
            f'<small>porsi pesanan dari kanal online</small></div></div>'
            + (f'<div class="hero-item"><span class="ic" aria-hidden="true">★</span><div><b>{html.escape(top.index[0])}</b>'
               f'<small>menu terlaris ({C.num(top.iloc[0])} porsi)</small></div></div>' if len(top) else ""),
            unsafe_allow_html=True)

ui.compact_cards(fd, k, ["avg_prep", "waste_pct", "ontime_delivery_pct", "delivery_rating"])

c1, c2 = st.columns([1.55, 1])
with c1:
    ui.insight_panel(M.insights(fd), P, limit=3, key="ins-sum")
with c2:
    with st.container(key="dark-mapsum"):
        st.markdown('<div class="card-head"><div><span class="code">Geografis</span>'
                    '<h3 class="card-title">Kepadatan pesanan delivery</h3></div></div>'
                    '<p class="card-q">Zona heksagon 0,7 km di sekitar cabang.</p>', unsafe_allow_html=True)
        opts = list(fd.branches["branch_id"])
        b = st.selectbox("Cabang peta", opts, format_func=lambda x: BRANCH_SHORT[x], key="map_sum_branch",
                         label_visibility="collapsed")
        fig = C.v13_zone_map(fd, "orders", branch=b)
        fig.update_layout(height=470)
        st.plotly_chart(fig, config=ui.PLOTLY_CONFIG, key="fig-mapsum", width="stretch")
        st.page_link(P["Delivery & Kanal Online"], label="Analisis delivery lengkap →")

# ---------------------------------------------------------------- tabel ringkasan per cabang
bs = M.branch_summary(fd)
rows = []
for r in bs.itertuples():
    dl = ui.tags(f"terlambat {C.num(r.delayed_pct, 1)}%", "good" if r.delayed_pct <= 8 else "bad")
    so = ui.tags(f"patty habis {r.stockout_days}x", "bad") if r.stockout_days else ui.tags("stok aman", "good")
    rt = ui.tags(f"rating delivery {r.delivery_rating:.2f}".replace(".", ","), "good" if r.delivery_rating >= 4.2 else "warn")
    rows.append(
        f'<tr><td><span class="chip-dot" style="background:{C.BRANCH_COLORS[r.branch_id]}"></span>'
        f'<span class="bn">{BRANCH_SHORT[r.branch_id]}</span><span class="bc">{r.city} · {r.branch_type}</span></td>'
        f'<td>{C.rp(r.revenue)}</td><td>{C.num(r.orders)}</td><td>{C.sparkline_svg(r.trend, C.BRANCH_COLORS[r.branch_id])}</td>'
        f'<td>{r.online_share:.0f}%</td><td>{dl}{so}{rt}</td></tr>')
with st.container(key="card-btable"):
    st.markdown('<div class="card-head"><div><span class="code">Per cabang</span>'
                '<h3 class="card-title">Ringkasan cabang</h3></div></div>'
                '<p class="card-q">Tren = pendapatan harian pada periode terpilih. Klik tombol di bawah tabel untuk drill-down.</p>'
                '<div class="tablewrap"><table class="btable"><thead><tr><th>Cabang</th><th>Pendapatan</th><th>Pesanan</th>'
                '<th>Tren harian</th><th>Online</th><th>Status</th></tr></thead><tbody>' + "".join(rows) +
                '</tbody></table></div>', unsafe_allow_html=True)
    st.markdown('<p class="card-q" style="margin-top:.6rem !important">Drill-down ke detail cabang:</p>', unsafe_allow_html=True)
    with st.container(horizontal=True, key="drillrow"):
        for r in bs.itertuples():
            if st.button(f"{BRANCH_SHORT[r.branch_id]} →", key=f"drill-{r.branch_id}"):
                st.session_state["drill_branch"] = r.branch_id
                st.switch_page(P["Detail Cabang"])
