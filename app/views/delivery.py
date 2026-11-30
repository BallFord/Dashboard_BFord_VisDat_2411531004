import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
dv = done[done["service_type"].eq("Delivery")]
ui.page_header("Delivery & Kanal Online", "GoFood, GrabFood, ShopeeFood, dan web BFord: waktu antar, zona, dan keluhan.", f, d,
               dv[["order_id", "branch_id", "order_datetime", "channel", "zone_id", "distance_km", "prep_minutes",
                   "delivery_minutes", "food_cold"]], "bford_delivery.csv")
if dv.empty:
    ui.empty_state("Tidak ada pesanan delivery pada filter ini. Pilih kanal GoFood, GrabFood, ShopeeFood, atau Web BFord.")
    st.stop()
k = ui.kpis_for(f)
cold = dv["food_cold"].astype(float).mean() * 100
ui.kpi_grid([ui.kpi_card(fd, k, "ontime_delivery_pct", compact=True), ui.kpi_card(fd, k, "delivery_rating", compact=True),
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Tiba dingin</span><span class="kind">leading</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{C.num(cold, 1)}<small>%</small></div></div><div class="kpi-foot">'
             f'<span class="target">rata-rata antar {C.num(dv.delivery_minutes.mean(), 1)} menit</span></div></div>',
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Porsi pesanan online</span><span class="kind">info</span></div>'
             f'<div class="kpi-row"><div class="kpi-value">{C.num(done.channel.isin(M.ONLINE).mean() * 100, 1)}<small>%</small></div></div><div class="kpi-foot">'
             f'<span class="target">komisi {C.rp(done.commission_amount.sum())}</span></div></div>'])
_ins = ui.page_insights(fd, "Delivery & Kanal Online")
if _ins:
    ui.insight_panel(_ins, P, key="ins-page")

ui.chart_card("V-12 · PB-12", "Alur pesanan", "Bagaimana pesanan mengalir dari kanal ke layanan dan status akhir?",
              C.v12_sankey(fd), "v12",
              insight=f"Dari {C.num(len(dv))} pesanan delivery selesai, {C.num((dv.delivery_minutes > 40).sum())} tiba lebih dari 40 menit. "
                      "Pita oranye dari Delivery ke 'Selesai terlambat' adalah aliran keterlambatan paling tebal.",
              alt="Diagram sankey kanal ke jenis layanan ke status")
c1, c2 = st.columns([1.2, 1])
with c1:
    neg = fd.feedback[fd.feedback["aspect"].ne("Pujian")]
    top = neg["comment_category"].value_counts(normalize=True) * 100 if len(neg) else None
    ui.chart_card("V-11 · PB-11", "Kategori keluhan ulasan", "Keluhan apa yang paling sering muncul?", C.v11_complaint_treemap(fd), "v11",
                  insight=(f"{top.index[0]} mendominasi ({top.iloc[0]:.0f}% keluhan), disusul {top.index[1]} ({top.iloc[1]:.0f}%). "
                           "Keduanya bersumber dari pengantaran, bukan rasa.") if top is not None and len(top) > 1 else None,
                  table=neg.groupby(["aspect", "comment_category"]).size().rename("ulasan").reset_index() if len(neg) else None,
                  alt="Treemap kategori keluhan pelanggan")
with c2:
    ui.chart_card("S-04", "Tepat waktu per platform", "Platform mana yang paling sering terlambat?", C.s04_platform_bars(fd), "s04",
                  alt="Bar persentase tepat waktu per platform")

with st.container(key="dark-map"):
    st.markdown('<div class="card-head"><div><span class="code">V-13 · PB-13 · Geografis</span>'
                '<h3 class="card-title">Zona pelanggan delivery</h3></div></div>'
                '<p class="card-q">Zona mana yang paling banyak memesan dan paling lama menerima pesanan?</p>', unsafe_allow_html=True)
    m1, m2 = st.columns([1, 1])
    branch = m1.selectbox("Cabang", list(fd.branches["branch_id"]), format_func=lambda x: BRANCH_SHORT[x], key="map_branch")
    metric = m2.segmented_control("Ukuran", ["Jumlah pesanan", "Rata-rata waktu antar"], default="Jumlah pesanan",
                                  key="map_metric") or "Jumlah pesanan"
    fig = C.v13_zone_map(fd, "orders" if metric == "Jumlah pesanan" else "minutes", branch=branch)
    st.plotly_chart(fig, config=ui.PLOTLY_CONFIG, key="fig-map", width="stretch")
    z = dv[dv.branch_id == branch].groupby("zone_id").agg(n=("order_id", "size"), m=("delivery_minutes", "mean"))
    z = z.merge(fd.zones.set_index("zone_id")[["zone_label", "distance_km"]], left_index=True, right_index=True)
    if len(z):
        far = z[z.n >= 5].sort_values("m", ascending=False).head(1)
        busy = z.sort_values("n", ascending=False).head(1)
        st.markdown(f'<p class="card-insight"><b>Bacaan:</b> zona tersibuk {busy.zone_label.iloc[0]} ({int(busy.n.iloc[0])} pesanan). '
                    + (f'Zona terlama {far.zone_label.iloc[0]}, rata-rata {far.m.iloc[0]:.0f} menit. ' if len(far) else '')
                    + 'Zona di atas 4 km layak diberi ongkir minimum atau dibatasi saat hujan.</p>', unsafe_allow_html=True)
    st.caption("Peta dasar © CARTO, © OpenStreetMap contributors. Grid heksagon 0,7 km adalah zona buatan, bukan batas kelurahan.")

ui.chart_card("S-03", "Rating mingguan per layanan", "Apakah rating delivery terus turun?", C.s03_delivery_trend(fd), "s03",
              alt="Grafik garis rating mingguan per jenis layanan")
