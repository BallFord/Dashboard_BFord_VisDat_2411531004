"""Dashboard BFord Burger & Grill (Streamlit + Plotly).

Jalankan dari folder proyek:  streamlit run app/main.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP.parent))

st.set_page_config(page_title="BFord Dashboard", page_icon=str(APP.parent / "assets" / "logo_mark.svg"),
                   layout="wide", initial_sidebar_state="auto")

import ui  # noqa: E402

st.markdown(ui.css(), unsafe_allow_html=True)
st.markdown('<a class="skip-link" href="#konten">Lewati ke konten</a>', unsafe_allow_html=True)

PAGES = {
    "Ringkasan": st.Page(str(APP / "views" / "ringkasan.py"), title="Ringkasan", icon=":material/space_dashboard:", default=True),
    "Penjualan": st.Page(str(APP / "views" / "penjualan.py"), title="Penjualan", icon=":material/trending_up:"),
    "Pesanan & Dapur": st.Page(str(APP / "views" / "dapur.py"), title="Pesanan & Dapur", icon=":material/skillet:"),
    "Meja": st.Page(str(APP / "views" / "meja.py"), title="Meja", icon=":material/table_restaurant:"),
    "Inventaris": st.Page(str(APP / "views" / "inventaris.py"), title="Inventaris", icon=":material/inventory_2:"),
    "Food Cost & Profit": st.Page(str(APP / "views" / "profit.py"), title="Food Cost & Profit", icon=":material/payments:"),
    "Delivery & Kanal Online": st.Page(str(APP / "views" / "delivery.py"), title="Delivery & Kanal Online", icon=":material/moped:"),
    "Detail Cabang": st.Page(str(APP / "views" / "detail_cabang.py"), title="Detail Cabang", icon=":material/storefront:"),
}
st.session_state["_pages"] = PAGES

st.logo(str(APP.parent / "assets" / "logo_on_dark.svg"), size="large",
        icon_image=str(APP.parent / "assets" / "logo_mark.svg"))
with st.sidebar:
    st.markdown('<div class="workspace"><span class="dot" aria-hidden="true">B</span><div><small>Ruang kerja</small>'
                '<b>Operasional 5 cabang</b></div></div>', unsafe_allow_html=True)

pg = st.navigation({"Navigasi": [PAGES[k] for k in ["Ringkasan", "Penjualan", "Pesanan & Dapur", "Meja", "Inventaris",
                                                    "Food Cost & Profit", "Delivery & Kanal Online"]],
                    "Drill-down": [PAGES["Detail Cabang"]]}, position="sidebar", expanded=True)

with st.sidebar:
    st.markdown('<div class="side-user"><span class="av" aria-hidden="true">IM</span><div><b>Iqbal M. Fikri</b>'
                '<small>Analis data · 2411531004</small></div></div>'
                '<p class="side-note">Data sintetis 6 Okt–9 Nov 2026 · seed 2026.<br>Proyek Akhir Visualisasi Data, Informatika Unand.</p>',
                unsafe_allow_html=True)

data = ui.load_data()
st.markdown('<span id="konten"></span>', unsafe_allow_html=True)
ui.HEAD = st.container()  # judul halaman diisi oleh tiap halaman, tampil di atas filter
flt = ui.filter_bar(data)
st.session_state["_flt"] = flt
pg.run()
