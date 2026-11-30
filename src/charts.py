"""Fungsi visualisasi Plotly V-01 s.d. V-13 (+ grafik pendukung S-xx).

Setiap fungsi menerima objek Data yang sudah difilter dan mengembalikan
plotly.graph_objects.Figure yang memakai design token dari theme.py.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go

try:
    from . import metrics as M
    from .theme import (BRAND, BRANCH_COLORS, BRANCH_SHORT, CATEGORICAL, CHANNEL_COLORS, CHANNEL_GROUP,
                        FONT_BODY, FONT_HEAD, SEQ_DARK_MAP, SEQ_GREEN)
except ImportError:  # dipanggil dari notebook dengan sys.path ke src/
    import metrics as M
    from theme import (BRAND, BRANCH_COLORS, BRANCH_SHORT, CATEGORICAL, CHANNEL_COLORS, CHANNEL_GROUP,
                       FONT_BODY, FONT_HEAD, SEQ_DARK_MAP, SEQ_GREEN)

GRID = "#E9ECEA"
HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN = {10: "Okt", 11: "Nov"}


def rp(v: float) -> str:
    """Format rupiah ringkas: 1,2 M / 128,3 jt / 45 rb."""
    a = abs(v)
    if a >= 1e9:
        s = f"{v / 1e9:,.2f} M"
    elif a >= 1e6:
        s = f"{v / 1e6:,.1f} jt"
    elif a >= 1e3:
        s = f"{v / 1e3:,.0f} rb"
    else:
        s = f"{v:,.0f}"
    s = s.replace(",", "#").replace(".", ",").replace("#", ".")
    return ("−Rp" + s.lstrip("-")) if v < 0 else "Rp" + s


def id_date_ticks(fig, start, end, step_days=7):
    """Label tanggal berbahasa Indonesia (Plotly default berbahasa Inggris)."""
    vals = pd.date_range(start, end, freq=f"{step_days}D")
    fig.update_xaxes(tickvals=vals, ticktext=[f"{v.day} {BULAN.get(v.month, v.strftime('%b'))}" for v in vals])
    return fig


def num(v: float, dec: int = 0) -> str:
    return f"{v:,.{dec}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def base_layout(fig: go.Figure, height: int = 360, legend: bool = True, dark: bool = False) -> go.Figure:
    ink = "#E8EEE9" if dark else BRAND["text"]
    muted = "#B9C4BC" if dark else BRAND["muted"]
    fig.update_layout(
        height=height, margin=dict(l=8, r=12, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=f"{FONT_BODY}, system-ui, sans-serif", size=13, color=ink),
        hoverlabel=dict(bgcolor=BRAND["ink"], bordercolor=BRAND["ink"],
                        font=dict(family=FONT_BODY, color="#FFFFFF", size=13)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    font=dict(size=12, color=muted), title=None, bgcolor="rgba(0,0,0,0)"),
        separators=",.",
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=muted, size=12), title_font=dict(color=muted, size=12),
                     zeroline=False)
    fig.update_yaxes(gridcolor=GRID if not dark else "#2A332D", gridwidth=1, linecolor="rgba(0,0,0,0)",
                     tickfont=dict(color=muted, size=12), title_font=dict(color=muted, size=12), zeroline=False)
    return fig


# ======================================================================= PENJUALAN
def v01_revenue_area(d: M.Data) -> go.Figure:
    """PB-01 area bertumpuk: pendapatan harian per kelompok kanal."""
    c = M.completed(d.orders).assign(group=lambda x: x["channel"].map(CHANNEL_GROUP))
    g = c.groupby(["date", "group"])["net_amount"].sum().unstack(fill_value=0)
    order = [k for k in ["Gerai (kasir & QR)", "Drive-thru", "GoFood", "GrabFood", "ShopeeFood", "Web BFord"] if k in g]
    fig = go.Figure()
    for k in order:
        fig.add_trace(go.Scatter(x=g.index, y=g[k] / 1e6, name=k, mode="lines", stackgroup="one",
                                 line=dict(width=1.5, color=CHANNEL_COLORS[k]),
                                 hovertemplate="%{y:,.1f} jt<extra>" + k + "</extra>"))
    base_layout(fig, 380)
    fig.update_layout(hovermode="x unified", yaxis_title="Pendapatan bersih (Rp juta)")
    if len(g):
        id_date_ticks(fig, g.index.min(), g.index.max())
    return fig


def s05_daily_revenue(d: M.Data) -> go.Figure:
    """Ringkasan: pendapatan harian (batang) dengan hari tertinggi ditonjolkan dan garis target."""
    c = M.completed(d.orders)
    g = c.groupby("date")["net_amount"].sum() / 1e6
    if g.empty:
        return base_layout(go.Figure(), 300, legend=False)
    imax = g.idxmax()
    target = M.TARGETS["revenue_per_day"] / 1e6 * (len(d.branches) / 5)
    colors = [BRAND["ink"] if i == imax else ("#7BC48E" if v >= target else "#D7DED9") for i, v in g.items()]
    fig = go.Figure(go.Bar(x=g.index, y=g.values, marker=dict(color=colors, cornerradius=4),
                           hovertemplate="%{x|%d/%m}: Rp%{y:,.1f} juta<extra></extra>"))
    fig.add_hline(y=target, line=dict(color=BRAND["text"], dash="dot", width=1.2),
                  annotation_text=f"target Rp{target:,.0f} jt".replace(",", "."), annotation_position="top left",
                  annotation_font=dict(size=11, color=BRAND["muted"]))
    fig.add_annotation(x=imax, y=g[imax], text=f"<b>{g[imax]:,.1f} jt</b>".replace(".", ","), showarrow=False, yshift=14,
                       bgcolor=BRAND["ink"], font=dict(color="#fff", size=11), borderpad=4)
    base_layout(fig, 300, legend=False)
    fig.update_layout(bargap=0.35, yaxis_title="Rp juta")
    id_date_ticks(fig, g.index.min(), g.index.max())
    return fig


def v02_pareto(d: M.Data, top: int = 31) -> go.Figure:
    """PB-02 Pareto tanpa sumbu ganda: batang pendapatan per menu, warna menandai kelompok 80%."""
    mp = M.menu_performance(d).head(top).copy()
    tot = M.menu_performance(d)["revenue"].sum()
    mp["cum"] = mp["revenue"].cumsum() / tot * 100
    mp["in80"] = mp["cum"].shift(fill_value=0) < 80
    mp = mp.iloc[::-1]
    colors = [BRAND["primary"] if v else "#C9D3CC" for v in mp["in80"]]
    fig = go.Figure(go.Bar(
        x=mp["revenue"] / 1e6, y=mp["menu_name"], orientation="h", marker=dict(color=colors, cornerradius=4),
        text=[f"{c:.0f}%" for c in mp["cum"]], textposition="outside", textfont=dict(size=11, color=BRAND["muted"]),
        customdata=np.stack([mp["qty"], mp["cum"], mp["category"]], axis=1),
        hovertemplate="<b>%{y}</b><br>%{customdata[2]}<br>Pendapatan %{x:,.1f} jt<br>Terjual %{customdata[0]:,} porsi"
                      "<br>Kumulatif %{customdata[1]:.1f}%<extra></extra>"))
    n80 = int(mp["in80"].sum())
    base_layout(fig, max(380, 19 * len(mp)), legend=False)
    fig.update_layout(xaxis_title="Pendapatan (Rp juta) · label = persentase kumulatif",
                      bargap=0.25, uniformtext=dict(minsize=9, mode="show"))
    fig.update_yaxes(tickfont=dict(size=11))
    fig.add_annotation(x=0, y=1.0, xref="paper", yref="paper", xanchor="left", yanchor="bottom", showarrow=False,
                       text=f"<b>{n80} menu</b> (hijau) = 80% pendapatan", font=dict(size=13, color=BRAND["primary"]))
    fig.update_layout(margin=dict(t=28))
    return fig


def v03_calendar(d: M.Data) -> go.Figure:
    """PB-03 heatmap kalender pendapatan harian; teks menandai hujan/gajian/promo."""
    c = M.completed(d.orders)
    daily = c.groupby("date").agg(rev=("net_amount", "sum"), rain=("is_rain_day", "mean"),
                                  pay=("is_payday", "max"), promo=("is_promo_day", "max")).reset_index()
    if daily.empty:
        return base_layout(go.Figure(), 300)
    start = daily["date"].min() - pd.Timedelta(days=daily["date"].min().dayofweek)
    daily["week"] = ((daily["date"] - start).dt.days // 7).astype(int)
    daily["dow"] = daily["date"].dt.dayofweek
    W = daily["week"].max() + 1
    z = np.full((W, 7), np.nan)
    txt = np.full((W, 7), "", dtype=object)
    hov = np.full((W, 7), "", dtype=object)
    for r in daily.itertuples():
        z[r.week, r.dow] = r.rev / 1e6
        tags = []
        if r.rain >= 0.5:
            tags.append("hujan")
        if r.pay:
            tags.append("gajian")
        if r.promo:
            tags.append("promo")
        mark = ("●" if r.rain >= 0.5 else "") + ("$" if r.pay else "")
        txt[r.week, r.dow] = f"{r.date.day} {BULAN[r.date.month]}<br><b>{r.rev / 1e6:,.0f}</b> {mark}".replace(",", ".")
        hov[r.week, r.dow] = f"{r.date:%d/%m/%Y}<br>Rp{r.rev / 1e6:,.1f} juta<br>{', '.join(tags) or 'hari biasa'}"
    labels = []
    for w in range(W):
        wk = start + pd.Timedelta(days=7 * w)
        labels.append(f"Minggu {w + 1}<br><span style='font-size:10px'>{wk.day} {BULAN[wk.month]}</span>")
    fig = go.Figure(go.Heatmap(z=z, x=HARI, y=labels, text=txt, texttemplate="%{text}", textfont=dict(size=11),
                               customdata=hov, hovertemplate="%{customdata}<extra></extra>",
                               colorscale=[[i / (len(SEQ_GREEN) - 1), c] for i, c in enumerate(SEQ_GREEN)],
                               xgap=3, ygap=3, colorbar=dict(title=dict(text="Rp jt", side="top"), thickness=10, len=0.8)))
    base_layout(fig, 70 * W + 80, legend=False)
    fig.add_annotation(x=0, y=-0.02, xref="paper", yref="paper", xanchor="left", yanchor="top", showarrow=False,
                       text="Angka = pendapatan bersih (Rp juta) · ● hari hujan · $ periode gajian · Rabu = promo Burger Hemat",
                       font=dict(size=11, color=BRAND["muted"]))
    fig.update_layout(margin=dict(b=30))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top")
    return fig


# ======================================================================= DAPUR
LOAD_BINS = [-1, 2, 4, 6, 9, 100]
LOAD_LABELS = ["0-2", "3-4", "5-6", "7-9", "10+"]


def v04_bottleneck_stacked(d: M.Data) -> go.Figure:
    """PB-04 bar bertumpuk: % pesanan terlambat per tingkat beban online, dipecah per station penyebab."""
    c = M.completed(d.orders).copy()
    c["load"] = pd.cut(c["online_load_20m"], LOAD_BINS, labels=LOAD_LABELS)
    tot = c.groupby("load", observed=False).size()
    late = c[c["is_delayed"]].groupby(["load", "bottleneck_station"], observed=False).size().unstack(fill_value=0)
    fig = go.Figure()
    st_colors = {"Fryer": BRAND["danger_fill"], "Assembly": "#C98A12", "Grill": "#2F6FDE",
                 "Beverage": "#8E5BD9", "Dessert": "#00938C"}
    for st in ["Fryer", "Assembly", "Grill", "Beverage", "Dessert"]:
        if st in late:
            pct = late[st] / tot.replace(0, np.nan) * 100
            fig.add_trace(go.Bar(x=LOAD_LABELS, y=pct, name=st, marker=dict(color=st_colors[st], line=dict(color="white", width=2)),
                                 customdata=late[st], hovertemplate=st + ": %{y:.1f}% (%{customdata} pesanan)<extra></extra>"))
    total_pct = c.groupby("load", observed=False)["is_delayed"].mean() * 100
    fig.add_trace(go.Scatter(x=LOAD_LABELS, y=total_pct, mode="text", text=[f"<b>{v:.0f}%</b>" for v in total_pct],
                             textposition="top center", showlegend=False, hoverinfo="skip",
                             textfont=dict(color=BRAND["text"], size=12)))
    base_layout(fig, 380)
    fig.update_layout(barmode="stack", bargap=0.35, xaxis_title="Pesanan online masuk dalam 20 menit terakhir",
                      yaxis_title="% pesanan terlambat")
    fig.update_yaxes(range=[0, max(5, total_pct.max() * 1.15)])
    return fig


def v05_prep_violin(d: M.Data) -> go.Figure:
    """PB-05 violin: sebaran waktu persiapan per jenis layanan dengan garis target."""
    c = M.completed(d.orders)
    fig = go.Figure()
    order = ["Dine-in", "Takeaway", "Drive-thru", "Delivery"]
    for i, s in enumerate(order):
        v = c.loc[c["service_type"].eq(s), "prep_minutes"]
        if v.empty:
            continue
        tgt = 12 if s == "Drive-thru" else 15
        late = (v > tgt).mean() * 100
        fig.add_trace(go.Violin(x=[f"{s}<br><span style='font-size:11px'>{late:.1f}% > target</span>"] * len(v), y=v,
                                name=s, line=dict(color=BRAND["primary"], width=1.5), fillcolor="rgba(23,118,56,0.18)",
                                box=dict(visible=True, fillcolor="white", line=dict(color=BRAND["text"], width=1)),
                                meanline=dict(visible=True, color=BRAND["text"]), points=False, spanmode="hard",
                                hoverinfo="y", showlegend=False))
        fig.add_shape(type="line", xref="x", yref="y", x0=i - 0.42, x1=i + 0.42, y0=tgt, y1=tgt,
                      line=dict(color=BRAND["danger"], width=2, dash="dot"))
    fig.add_annotation(x=1, y=1.04, xref="paper", yref="paper", xanchor="right", showarrow=False,
                       text="<span style='color:#C62828'>┄</span> target (15 menit; drive-thru 12 menit)",
                       font=dict(size=12, color=BRAND["muted"]))
    base_layout(fig, 380, legend=False)
    fig.update_layout(yaxis_title="Waktu persiapan (menit)")
    fig.update_yaxes(range=[0, min(45, c["prep_minutes"].quantile(0.995) + 3)])
    return fig


def s01_hour_heatmap(d: M.Data) -> go.Figure:
    """Pendukung: rata-rata pesanan per jam x hari."""
    c = M.completed(d.orders)
    g = c.groupby([c["order_datetime"].dt.dayofweek, "hour"]).size().unstack(fill_value=0)
    days = c.groupby(c["order_datetime"].dt.dayofweek)["date"].nunique()
    g = g.div(days, axis=0)
    fig = go.Figure(go.Heatmap(z=g.values, x=[f"{h:02d}" for h in g.columns], y=[HARI[i] for i in g.index],
                               colorscale=[[i / (len(SEQ_GREEN) - 1), c] for i, c in enumerate(SEQ_GREEN)],
                               xgap=2, ygap=2, hovertemplate="%{y} pukul %{x}.00<br>%{z:.1f} pesanan/jam<extra></extra>",
                               colorbar=dict(thickness=10, title=dict(text="pesanan", side="top"))))
    base_layout(fig, 300, legend=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(title="Jam")
    return fig


# ======================================================================= MEJA
def v06_occupancy_line(d: M.Data) -> go.Figure:
    """PB-06 line: okupansi meja per jam per cabang."""
    oc = M.occupancy_by_hour(d)
    fig = go.Figure()
    for b in BRANCH_COLORS:
        g = oc[oc["branch_id"].eq(b)]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(x=g["hour"], y=g["occupancy_pct"], name=BRANCH_SHORT[b], mode="lines+markers",
                                 line=dict(color=BRANCH_COLORS[b], width=2), marker=dict(size=7),
                                 hovertemplate=BRANCH_SHORT[b] + " %{x}.30: %{y:.0f}%<extra></extra>"))
    fig.add_hline(y=M.TARGETS["occupancy_pct"], line=dict(color=BRAND["muted"], dash="dot", width=1.5),
                  annotation_text="target rata-rata 30%", annotation_position="top left",
                  annotation_font=dict(size=11, color=BRAND["muted"]))
    base_layout(fig, 380)
    fig.update_layout(hovermode="x unified", xaxis_title="Jam (diukur pada menit ke-30)", yaxis_title="Meja terisi (%)")
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return fig


def s02_occupancy_heat(d: M.Data) -> go.Figure:
    oc = M.occupancy_by_hour(d)
    if oc.empty:
        return base_layout(go.Figure(), 260)
    p = oc.pivot(index="branch_id", columns="hour", values="occupancy_pct")
    fig = go.Figure(go.Heatmap(z=p.values, x=[f"{h:02d}" for h in p.columns], y=[BRANCH_SHORT[b] for b in p.index],
                               colorscale=[[i / (len(SEQ_GREEN) - 1), c] for i, c in enumerate(SEQ_GREEN)], zmin=0, zmax=100,
                               xgap=2, ygap=2, hovertemplate="%{y} %{x}.30: %{z:.0f}%<extra></extra>",
                               colorbar=dict(thickness=10, ticksuffix="%")))
    base_layout(fig, 260, legend=False)
    return fig


# ======================================================================= INVENTARIS
def v07_waste_bullet(d: M.Data, top: int = 10) -> go.Figure:
    """PB-07 bullet chart: waste % per bahan dengan pita kualitatif dan penanda batas 8%."""
    inv = d.inventory.groupby("ingredient_name")[["waste_qty", "used_qty", "waste_cost"]].sum()
    inv["pct"] = inv["waste_qty"] / (inv["waste_qty"] + inv["used_qty"]) * 100
    inv = inv.sort_values("pct", ascending=False).head(top).iloc[::-1]
    names = list(inv.index)
    fig = go.Figure()
    xmax = max(16, inv["pct"].max() * 1.2)
    for lo, hi, col, lab in [(0, 5, "#EEF4EF", "baik"), (5, 8, "#E1EAE3", "waspada"), (8, xmax, "#D3DDD6", "di atas batas")]:
        fig.add_trace(go.Bar(x=[hi - lo] * len(names), base=[lo] * len(names), y=names, orientation="h",
                             marker=dict(color=col), width=0.8, hoverinfo="skip", showlegend=False))
    colors = [BRAND["danger"] if v > 8 else BRAND["primary"] for v in inv["pct"]]
    fig.add_trace(go.Bar(x=inv["pct"], y=names, orientation="h", width=0.32, marker=dict(color=colors, cornerradius=3),
                         customdata=inv["waste_cost"] / 1e6, showlegend=False,
                         text=[f"{v:.1f}%" for v in inv["pct"]], textposition="outside", textfont=dict(size=11),
                         hovertemplate="<b>%{y}</b><br>Waste %{x:.1f}%<br>Nilai Rp%{customdata:.1f} juta<extra></extra>"))
    fig.add_trace(go.Scatter(x=[8] * len(names), y=names, mode="markers", showlegend=False, hoverinfo="skip",
                             marker=dict(symbol="line-ns", size=22, line=dict(width=3, color=BRAND["text"]))))
    base_layout(fig, 40 * len(names) + 60, legend=False)
    fig.update_layout(barmode="overlay", xaxis_title="Waste (% dari bahan terpakai + terbuang) · garis hitam = batas 8%")
    fig.update_xaxes(range=[0, xmax], ticksuffix="%")
    return fig


def v08_stockout_dots(d: M.Data) -> go.Figure:
    """PB-08 dot plot: jam stok patty habis per cabang dan tanggal."""
    so = d.inventory[d.inventory["stockout"]].copy()
    fig = go.Figure()
    if so.empty:
        fig.add_annotation(text="Tidak ada kejadian stok habis pada filter ini", x=0.5, y=0.5, xref="paper", yref="paper",
                           showarrow=False, font=dict(size=14, color=BRAND["muted"]))
        return base_layout(fig, 300, legend=False)
    t = pd.to_datetime(so["stockout_time"], format="%H:%M")
    so["jam"] = t.dt.hour + t.dt.minute / 60
    so["sabtu"] = so["date"].dt.dayofweek.eq(5)
    for sat, name, sym, col in [(True, "Sabtu", "circle", BRAND["danger"]), (False, "Hari lain", "diamond", "#2F6FDE")]:
        g = so[so["sabtu"] == sat]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(x=g["date"], y=g["branch_id"].map(BRANCH_SHORT), mode="markers", name=name,
                                 marker=dict(size=10 + (g["jam"] - 17).clip(0) * 2, color=col, symbol=sym,
                                             line=dict(color="white", width=2)),
                                 customdata=g["stockout_time"],
                                 hovertemplate="%{y}<br>%{x|%a %d %b}<br>Habis pukul %{customdata}<extra></extra>",
                                 text=g["stockout_time"], textposition="top center"))
    base_layout(fig, 320)
    fig.update_layout(xaxis_title="Tanggal (ukuran titik = makin malam makin besar)")
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    id_date_ticks(fig, so["date"].min() - pd.Timedelta(days=int(so["date"].min().dayofweek + 2) % 7), so["date"].max())
    return fig


# ======================================================================= KEUANGAN
def v09_margin_scatter(d: M.Data) -> go.Figure:
    """PB-09 scatter: margin realisasi vs porsi terjual, ukuran = pendapatan."""
    mp = M.menu_performance(d)
    low = mp["realized_margin_pct"] < M.TARGETS["low_margin"]
    fig = go.Figure()
    for flag, name, col in [(False, "Margin ≥ 25%", BRAND["primary"]), (True, "Margin < 25%", BRAND["danger"])]:
        g = mp[low == flag]
        fig.add_trace(go.Scatter(
            x=g["realized_margin_pct"], y=g["qty"], mode="markers+text" if flag else "markers", name=name,
            text=g["menu_name"] if flag else None,
            textposition=[["middle left", "top right", "bottom right"][i % 3] for i in np.argsort(np.argsort(g["realized_margin_pct"].values))] if flag else None,
            textfont=dict(size=11, color=BRAND["text"]),
            marker=dict(size=np.sqrt(g["revenue"] / 1e6) * 2.2 + 6, color=col, opacity=0.85,
                        line=dict(color="white", width=2), symbol="diamond" if flag else "circle"),
            customdata=np.stack([g["menu_name"], g["revenue"] / 1e6, g["category"]], axis=1),
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[2]})<br>Margin %{x:.1f}%<br>Terjual %{y:,} porsi"
                          "<br>Pendapatan Rp%{customdata[1]:.1f} juta<extra></extra>"))
    fig.add_vline(x=25, line=dict(color=BRAND["danger"], dash="dot", width=1.5), annotation_text="batas 25%",
                  annotation_position="top", annotation_font=dict(color=BRAND["danger"], size=11))
    base_layout(fig, 400)
    fig.update_layout(xaxis_title="Margin kotor menu (%)", yaxis_title="Porsi terjual")
    fig.update_xaxes(range=[0, 90], ticksuffix="%", showgrid=True, gridcolor=GRID)
    return fig


def v10_waterfall(d: M.Data) -> go.Figure:
    """PB-10 waterfall: penjualan kotor sampai laba operasional."""
    w = M.profit_waterfall(d)
    measure = ["absolute"] + ["relative"] * (len(w) - 2) + ["total"]
    fig = go.Figure(go.Waterfall(
        x=w["langkah"], y=w["nilai"] / 1e6, measure=measure,
        text=[rp(v) for v in w["nilai"]], textposition="outside", textfont=dict(size=11),
        increasing=dict(marker=dict(color=BRAND["primary"])), decreasing=dict(marker=dict(color="#D9486F")),
        totals=dict(marker=dict(color=BRAND["ink"])), connector=dict(line=dict(color="#C9D3CC", width=1)),
        hovertemplate="%{x}: %{y:,.1f} jt<extra></extra>"))
    base_layout(fig, 400, legend=False)
    fig.update_layout(yaxis_title="Rp juta", margin=dict(t=30))
    fig.update_xaxes(tickangle=-25)
    return fig


# ======================================================================= DELIVERY / KUALITATIF
ASPECT_COLORS = {"Pengantaran": "#D9486F", "Dapur": "#C98A12", "Ketersediaan stok": "#8E5BD9",
                 "Harga & porsi": "#2F6FDE"}


def v11_complaint_treemap(d: M.Data) -> go.Figure:
    """PB-11 treemap: aspek keluhan -> kategori keluhan (ulasan bukan pujian)."""
    f = d.feedback[d.feedback["aspect"].ne("Pujian")]
    g = f.groupby(["aspect", "comment_category"]).agg(n=("feedback_id", "size"), r=("rating", "mean")).reset_index()
    if g.empty:
        return base_layout(go.Figure(), 380, legend=False)
    tot = g["n"].sum()
    ids, labels, parents, values, colors, custom = [], [], [], [], [], []
    for a, ga in g.groupby("aspect"):
        ids.append(a)
        labels.append(a)
        parents.append("")
        values.append(int(ga["n"].sum()))
        colors.append(ASPECT_COLORS.get(a, BRAND["neutral"]))
        custom.append(f"{ga['n'].sum() / tot * 100:.1f}% keluhan")
        for r in ga.itertuples():
            ids.append(f"{a}/{r.comment_category}")
            labels.append(r.comment_category)
            parents.append(a)
            values.append(int(r.n))
            colors.append(ASPECT_COLORS.get(a, BRAND["neutral"]))
            custom.append(f"rata-rata rating {r.r:.1f}")
    fig = go.Figure(go.Treemap(ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
                               marker=dict(colors=colors, line=dict(color="white", width=2)),
                               customdata=custom, texttemplate="<b>%{label}</b><br>%{value} ulasan<br>%{percentRoot:.0%}",
                               hovertemplate="<b>%{label}</b><br>%{value} ulasan<br>%{customdata}<extra></extra>",
                               textfont=dict(color="white", size=13), pathbar=dict(visible=False), tiling=dict(pad=2)))
    base_layout(fig, 400, legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


def v12_sankey(d: M.Data) -> go.Figure:
    """PB-12 sankey: kanal -> jenis layanan -> status akhir."""
    o = d.orders.copy()
    o["status2"] = np.where(o["status"].ne("Selesai"), o["status"] + np.where(o["cancel_reason"].eq("Stok habis"), " (stok habis)", ""),
                            np.where(o["is_delayed"] | (o["delivery_minutes"].fillna(0) > 40), "Selesai terlambat", "Selesai tepat waktu"))
    ch = [c for c in M.CHANNELS if c in set(o["channel"])]
    sv = [s for s in ["Dine-in", "Takeaway", "Drive-thru", "Delivery"] if s in set(o["service_type"])]
    st = [s for s in ["Selesai tepat waktu", "Selesai terlambat", "Dibatalkan (stok habis)", "Dibatalkan", "Refund"]
          if s in set(o["status2"])]
    nodes = ch + [f"{s} " for s in sv] + st  # spasi pembeda: kanal "Drive-thru" vs layanan "Drive-thru "
    idx_ch = {n: i for i, n in enumerate(ch)}
    idx_sv = {n: len(ch) + i for i, n in enumerate(sv)}
    idx_st = {n: len(ch) + len(sv) + i for i, n in enumerate(st)}
    st_col = {"Selesai tepat waktu": BRAND["primary"], "Selesai terlambat": "#C98A12",
              "Dibatalkan (stok habis)": BRAND["danger"], "Dibatalkan": "#8B95A1", "Refund": "#7A1F3D"}
    ncol = [CHANNEL_COLORS[c] for c in ch] + ["#4B5563"] * len(sv) + [st_col[s] for s in st]
    a = o.groupby(["channel", "service_type"]).size().reset_index(name="n")
    b = o.groupby(["service_type", "status2"]).size().reset_index(name="n")

    def rgba(h, al=0.35):
        h = h.lstrip("#")
        return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{al})"

    src = [idx_ch[r.channel] for r in a.itertuples()] + [idx_sv[r.service_type] for r in b.itertuples()]
    tgt = [idx_sv[r.service_type] for r in a.itertuples()] + [idx_st[r.status2] for r in b.itertuples()]
    val = list(a["n"]) + list(b["n"])
    lcol = [rgba(CHANNEL_COLORS[r.channel]) for r in a.itertuples()] + [rgba(st_col[r.status2]) for r in b.itertuples()]
    fig = go.Figure(go.Sankey(
        arrangement="snap", valueformat=",d", valuesuffix=" pesanan",
        node=dict(label=[f"{n}  ({num(v)})" for n, v in zip(nodes, [0] * len(nodes))], pad=14, thickness=14,
                  color=ncol, line=dict(color="white", width=1)),
        link=dict(source=src, target=tgt, value=val, color=lcol)))
    # label node dengan total
    tot = {}
    for s_, t_, v_ in zip(src, tgt, val):
        tot[s_] = tot.get(s_, 0) + v_
    for t_ in set(tgt):
        tot[t_] = max(tot.get(t_, 0), sum(v for s_, tt, v in zip(src, tgt, val) if tt == t_))
    fig.data[0].node.label = [f"{n.strip()} ({num(tot.get(i, 0))})" for i, n in enumerate(nodes)]
    base_layout(fig, 440, legend=False)
    fig.update_layout(font=dict(size=12))
    return fig


def v13_zone_map(d: M.Data, metric: str = "orders", style: str | dict = "carto-darkmatter",
                 branch: str | None = None) -> go.Figure:
    """PB-13 choropleth heksagon: pesanan delivery atau rata-rata waktu antar per zona."""
    c = M.completed(d.orders)
    dv = c[c["service_type"].eq("Delivery")]
    g = dv.groupby("zone_id").agg(orders=("order_id", "size"), minutes=("delivery_minutes", "mean"),
                                  cold=("food_cold", lambda s: s.astype(float).mean() * 100)).reset_index()
    z = d.zones.merge(g, on="zone_id", how="left").fillna({"orders": 0})
    z = z[z["orders"] > 0]
    br = d.branches
    if branch:
        z = z[z["branch_id"].eq(branch)]
        br = br[br["branch_id"].eq(branch)]
    col = "orders" if metric == "orders" else "minutes"
    title = "Pesanan" if metric == "orders" else "Menit antar"
    scale = [[i / (len(SEQ_DARK_MAP) - 1), c] for i, c in enumerate(SEQ_DARK_MAP)]
    fig = go.Figure(go.Choroplethmap(
        geojson=d.geojson, locations=z["zone_id"], z=z[col], featureidkey="id", colorscale=scale,
        marker=dict(opacity=0.82, line=dict(width=0.6, color="#101512")),
        zmin=float(z[col].quantile(0.02)) if metric != "orders" else 0,
        customdata=np.stack([z["zone_label"], z["orders"], z["minutes"].round(1), z["cold"].round(0), z["branch_id"].map(BRANCH_SHORT)], axis=1),
        hovertemplate="<b>%{customdata[4]}</b> · %{customdata[0]}<br>%{customdata[1]} pesanan<br>"
                      "Rata-rata antar %{customdata[2]} menit<br>Tiba dingin %{customdata[3]}%<extra></extra>",
        colorbar=dict(title=dict(text=title, font=dict(color="#E8EEE9")), tickfont=dict(color="#B9C4BC"), thickness=10, len=0.7)))
    fig.add_trace(go.Scattermap(lat=br["latitude"], lon=br["longitude"], mode="markers+text",
                                marker=dict(size=13, color="#FFFFFF"), text=br["branch_id"].map(BRANCH_SHORT),
                                textposition="top right", textfont=dict(color="#FFFFFF", size=12),
                                hovertemplate="%{text}<extra>Cabang</extra>", showlegend=False))
    if len(br) == 1:
        center, zoom = dict(lat=float(br["latitude"].iloc[0]), lon=float(br["longitude"].iloc[0])), 11.4
    else:
        center, zoom = dict(lat=float(br["latitude"].mean()), lon=float(br["longitude"].mean())), 5.3
    if os.environ.get("BFORD_OFFLINE_MAP") and isinstance(style, str):
        style = OFFLINE_DARK_STYLE  # untuk render tanpa internet (peta dasar tidak bisa diunduh)
    fig.update_layout(map=dict(style=style, center=center, zoom=zoom), height=420,
                      margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT_BODY, color="#E8EEE9"),
                      hoverlabel=dict(bgcolor="#FFFFFF", font=dict(color=BRAND["text"], family=FONT_BODY)))
    return fig


OFFLINE_DARK_STYLE = {"version": 8, "sources": {}, "layers": [
    {"id": "bg", "type": "background", "paint": {"background-color": "#18201B"}}]}


def s03_delivery_trend(d: M.Data) -> go.Figure:
    """Pendukung: rating mingguan per jenis layanan (satu sumbu)."""
    f = d.feedback.copy()
    if f.empty:
        return base_layout(go.Figure(), 300)
    f["week"] = f["date"] - pd.to_timedelta(f["date"].dt.dayofweek, unit="D")
    g = f.groupby(["week", "service_type"])["rating"].mean().unstack()
    fig = go.Figure()
    cols = {"Delivery": "#D9486F", "Dine-in": BRAND["primary"], "Takeaway": "#2F6FDE", "Drive-thru": "#C98A12"}
    for s in ["Delivery", "Dine-in", "Takeaway", "Drive-thru"]:
        if s in g:
            fig.add_trace(go.Scatter(x=g.index, y=g[s], name=s, mode="lines+markers",
                                     line=dict(color=cols[s], width=3 if s == "Delivery" else 2),
                                     marker=dict(size=8), hovertemplate=s + " %{y:.2f}<extra></extra>"))
    fig.add_hline(y=4.2, line=dict(dash="dot", color=BRAND["muted"]), annotation_text="target 4,2",
                  annotation_font=dict(size=11, color=BRAND["muted"]))
    base_layout(fig, 320)
    fig.update_layout(hovermode="x unified", yaxis_title="Rating rata-rata", xaxis_title="Minggu mulai (Senin)")
    fig.update_yaxes(range=[3, 5])
    fig.update_xaxes(tickvals=g.index, ticktext=[f"{v.day} {BULAN.get(v.month, '')}" for v in g.index])
    return fig


def s04_platform_bars(d: M.Data) -> go.Figure:
    """Pendukung: ketepatan waktu per kanal online."""
    c = M.completed(d.orders)
    dv = c[c["service_type"].eq("Delivery")]
    g = dv.groupby("channel").agg(ontime=("delivery_minutes", lambda s: (s <= 40).mean() * 100),
                                  minutes=("delivery_minutes", "mean"), n=("order_id", "size")).reset_index()
    g = g.sort_values("ontime")
    fig = go.Figure(go.Bar(x=g["ontime"], y=g["channel"], orientation="h",
                           marker=dict(color=[CHANNEL_COLORS[c] for c in g["channel"]], cornerradius=4),
                           text=[f"{v:.0f}%" for v in g["ontime"]], textposition="outside",
                           customdata=np.stack([g["minutes"], g["n"]], axis=1),
                           hovertemplate="%{y}<br>Tepat waktu %{x:.1f}%<br>Rata-rata %{customdata[0]:.1f} menit"
                                         "<br>%{customdata[1]:,} pesanan<extra></extra>"))
    fig.add_vline(x=85, line=dict(dash="dot", color=BRAND["muted"]), annotation_text="target 85%",
                  annotation_font=dict(size=11, color=BRAND["muted"]))
    base_layout(fig, 260, legend=False)
    fig.update_xaxes(range=[0, 100], ticksuffix="%")
    return fig


def sparkline_svg(values: list[float], color: str = "#177638", width: int = 110, height: int = 30) -> str:
    """Sparkline SVG kecil untuk tabel ringkasan cabang."""
    v = [x for x in values if x == x]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rng_ = (hi - lo) or 1
    pts = " ".join(f"{i / (len(v) - 1) * width:.1f},{height - 3 - (x - lo) / rng_ * (height - 6):.1f}" for i, x in enumerate(v))
    return (f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="tren pendapatan harian">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></svg>')


def minibars_svg(values: list[float], good: bool, dark: bool = False, n: int = 8, width: int = 74, height: int = 40) -> str:
    """Mini bar chart untuk kartu KPI (n hari terakhir; batang terakhir ditebalkan)."""
    v = [x for x in list(values)[-n:] if x == x]
    if not v:
        return ""
    hi = max(v) or 1
    lo = min(v) * 0.8
    bw = width / len(v) * 0.55
    gap = width / len(v)
    base = "#3B4A40" if dark else "#D7DED9"
    last = BRAND["lime"] if dark else (BRAND["primary"] if good else BRAND["danger"])
    rects = []
    for i, x in enumerate(v):
        h = max(3, (x - lo) / max(1e-9, hi - lo) * (height - 4) + 3)
        c = last if i == len(v) - 1 else base
        rects.append(f'<rect x="{i * gap:.1f}" y="{height - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{c}"/>')
    return f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" aria-hidden="true">{"".join(rects)}</svg>'
