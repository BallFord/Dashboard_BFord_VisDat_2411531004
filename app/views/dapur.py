import pandas as pd
import streamlit as st

import ui
from ui import C, M

f, d, fd, P = ui.page_ctx()
done = M.completed(fd.orders)
ui.page_header("Pesanan & Dapur", "Waktu persiapan, keterlambatan, dan station penyebab.", f, d,
               done[["order_id", "branch_id", "order_datetime", "service_type", "channel", "prep_minutes", "prep_target_min",
                     "is_delayed", "bottleneck_station", "online_load_20m"]], "bford_dapur.csv")
if done.empty:
    ui.empty_state()
    st.stop()
k = ui.kpis_for(f)
ui.compact_cards(fd, k, ["avg_prep", "delayed_pct"])
_ins = ui.page_insights(fd, "Pesanan & Dapur")
if _ins:
    ui.insight_panel(_ins, P, key="ins-page")

hi = done[done["online_load_20m"] >= 5]
lo = done[done["online_load_20m"] < 5]
share = hi[hi["is_delayed"]]["bottleneck_station"].value_counts(normalize=True) * 100
txt = None
if len(hi) and len(lo):
    txt = (f"Saat 5 pesanan online atau lebih masuk dalam 20 menit, keterlambatan naik dari {C.num(lo['is_delayed'].mean() * 100, 1)}% "
           f"menjadi {C.num(hi['is_delayed'].mean() * 100, 1)}%. Pada kondisi itu " +
           ", ".join(f"{s} {v:.0f}%" for s, v in share.head(2).items()) + " dari pesanan terlambat.")
tab = done.assign(beban=pd.cut(done["online_load_20m"], C.LOAD_BINS, labels=C.LOAD_LABELS)).groupby(
    ["beban", "bottleneck_station"], observed=False)["is_delayed"].sum().unstack(fill_value=0).reset_index()
ui.chart_card("V-04 · PB-04", "Station penyebab keterlambatan menurut beban online",
              "Station mana yang menyebabkan keterlambatan ketika pesanan online menumpuk?", C.v04_bottleneck_stacked(fd), "v04",
              insight=txt, table=tab, alt="Bar bertumpuk persentase pesanan terlambat per beban online dan station")

c1, c2 = st.columns(2)
with c1:
    worst = done.groupby("service_type")["is_delayed"].mean().sort_values(ascending=False)
    ui.chart_card("V-05 · PB-05", "Sebaran waktu persiapan", "Apakah sebaran waktu persiapan tiap layanan memenuhi target?",
                  C.v05_prep_violin(fd), "v05",
                  insight=f"{worst.index[0]} paling sering melewati target ({C.num(worst.iloc[0] * 100, 1)}%). "
                          "Ekor atas delivery memanjang karena tumpukan pesanan online.",
                  table=done.groupby("service_type")["prep_minutes"].describe().round(1).reset_index(),
                  alt="Violin plot waktu persiapan per jenis layanan")
with c2:
    hh = done.groupby("hour").size()
    ui.chart_card("S-01", "Pola pesanan per jam dan hari", "Kapan kru dapur perlu ditambah?", C.s01_hour_heatmap(fd), "s01",
                  insight=f"Jam tersibuk rata-rata pukul {hh.idxmax():02d}.00. Jadwalkan kru Fryer dan Assembly tambahan 30 menit sebelumnya.",
                  alt="Heatmap rata-rata pesanan per jam dan hari")
