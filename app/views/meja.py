import streamlit as st

import ui
from ui import BRANCH_SHORT, C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
dine = done[done["service_type"].eq("Dine-in")]
ui.page_header("Meja", "Okupansi meja per jam dan waktu tunggu meja.", f, d,
               dine[["order_id", "branch_id", "order_datetime", "table_id", "guests", "seat_minutes", "wait_table_min"]],
               "bford_meja.csv")
if dine.empty:
    ui.empty_state("Tidak ada pesanan dine-in pada filter ini. Pastikan kanal Kasir atau QR Meja terpilih.")
    st.stop()
k = ui.kpis_for(f)
waited = (dine["wait_table_min"] > 0).mean() * 100
ui.kpi_grid([ui.kpi_card(fd, k, "occupancy_pct", compact=True),
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Tamu menunggu meja</span>'
             f'<span class="kind">leading</span></div><div class="kpi-row"><div class="kpi-value">{C.num(waited, 1)}<small>%</small></div></div>'
             f'<div class="kpi-foot"><span class="target">rata-rata {C.num(dine.loc[dine.wait_table_min > 0, "wait_table_min"].mean(), 1)} menit bila menunggu</span></div></div>',
             f'<div class="kpi compact" tabindex="0"><div class="kpi-top"><span class="kpi-label">Durasi duduk rata-rata</span>'
             f'<span class="kind">info</span></div><div class="kpi-row"><div class="kpi-value">{dine.seat_minutes.mean():.0f}<small>menit</small></div></div>'
             f'<div class="kpi-foot"><span class="target">{C.num(dine.guests.mean(), 1)} tamu per meja</span></div></div>'])
_ins = ui.page_insights(fd, "Meja")
if _ins:
    ui.insight_panel(_ins, P, key="ins-page")
oc = M.occupancy_by_hour(fd)
peak = oc.loc[oc["occupancy_pct"].idxmax()] if len(oc) else None
low = oc[oc["hour"].between(14, 16)].groupby("branch_id")["occupancy_pct"].mean()
ui.chart_card("V-06 · PB-06", "Okupansi meja per jam", "Pada jam berapa meja tiap cabang paling penuh dan paling kosong?",
              C.v06_occupancy_line(fd), "v06",
              insight=(f"Puncak tertinggi {BRANCH_SHORT[peak.branch_id]} pukul {int(peak.hour)}.30 ({peak.occupancy_pct:.0f}% meja terisi). "
                       f"Pukul 14.00-16.00 rata-rata okupansi hanya {low.mean():.0f}%, celah untuk paket sore.") if peak is not None else None,
              table=oc.pivot(index="hour", columns="branch_id", values="occupancy_pct").round(1).reset_index(),
              alt="Grafik garis okupansi meja per jam per cabang")
ui.chart_card("S-02", "Peta panas okupansi", "Ringkasan cepat jam penuh per cabang.", C.s02_occupancy_heat(fd), "s02",
              alt="Heatmap okupansi per jam dan cabang")
