import plotly.graph_objects as go
import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd_all, P = ui.page_ctx()
opts = list(d.branches["branch_id"])
default = st.session_state.get("drill_branch", opts[0])
ui.page_header("Detail Cabang", "Drill-down satu cabang dengan filter periode, kategori, dan kanal yang sama.", f, d)
with st.container(key="card-pick"):
    b = st.selectbox("Pilih cabang", opts, index=opts.index(default), format_func=lambda x: BRANCH_SHORT[x], key="detail_branch")
st.session_state["drill_branch"] = b
fb = M.Filter(f.start, f.end, [b], f.categories, f.channels)
fd = ui.get_filtered(fb)
done = M.completed(fd.orders)
if done.empty:
    ui.empty_state()
    st.stop()
info = d.branches.set_index("branch_id").loc[b]
st.markdown(ui.tags(info.city) + ui.tags(info.branch_type) + ui.tags(f"{int(info.n_tables)} meja") +
            ui.tags(f"buka {int(info.open_hour):02d}.00-{int(info.close_hour):02d}.00") + ui.tags(f"sejak {info.opened[:4]}"),
            unsafe_allow_html=True)
k = ui.kpis_for(fb)
ui.kpi_grid([ui.kpi_card(fd, k, "revenue_per_day", dark=True), ui.kpi_card(fd, k, "delayed_pct"),
             ui.kpi_card(fd, k, "gross_margin_pct"), ui.kpi_card(fd, k, "ontime_delivery_pct")])
c1, c2 = st.columns([1.4, 1])
with c1:
    ui.chart_card("Detail", "Pendapatan harian cabang", "Bagaimana pendapatan cabang ini dari hari ke hari?",
                  C.s05_daily_revenue(fd), "dt-rev")
    ui.chart_card("Detail", "Pola jam dan hari", "Kapan cabang ini paling sibuk?", C.s01_hour_heatmap(fd), "dt-heat")
with c2:
    ui.insight_panel(M.insights(fd), P, limit=3, key="ins-detail")
    with st.container(key="dark-dtmap"):
        st.markdown('<span class="code">Geografis</span><h3 class="card-title">Zona delivery</h3>', unsafe_allow_html=True)
        fig = C.v13_zone_map(fd, "orders", branch=b)
        fig.update_layout(height=320)
        st.plotly_chart(fig, config=ui.PLOTLY_CONFIG, key="fig-dtmap", width="stretch")
        dv = done[done["service_type"].eq("Delivery")]
        z = dv.groupby("zone_id").size().rename("n").to_frame().merge(
            fd.zones.set_index("zone_id")[["zone_label"]], left_index=True, right_index=True).sort_values("n", ascending=False)
        if len(z):
            st.markdown(f'<p class="card-insight"><b>Zona tersibuk:</b> {z.zone_label.iloc[0]} '
                        f'({int(z.n.iloc[0])} pesanan delivery).</p>', unsafe_allow_html=True)
st.page_link(P["Ringkasan"], label="← Kembali ke Ringkasan")
