"""Komponen antarmuka bersama: CSS, filter global, kartu KPI, kartu grafik, panel insight."""
from __future__ import annotations

import base64
import html
import inspect
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import charts as C  # noqa: E402
from src import metrics as M  # noqa: E402
from src.theme import BRAND, BRANCH_SHORT  # noqa: E402

ASSETS = ROOT / "assets"
PLOTLY_CONFIG = {"displaylogo": False, "responsive": True,
                 "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
                 "toImageButtonOptions": {"format": "png", "scale": 2}}
_PLOTLY_PARAMS = inspect.signature(st.plotly_chart).parameters
HEAD = None  # container judul halaman (diset di main.py)
CURRENT: dict = {}


# ------------------------------------------------------------------ data (cache)
@st.cache_data(show_spinner="Memuat data BFord...")
def load_data() -> M.Data:
    return M.load()


def _font_face() -> str:
    out = []
    for fam, files in [("Outfit", [(400, "outfit-latin-400-normal.woff2"), (500, "outfit-latin-500-normal.woff2"),
                                   (600, "outfit-latin-600-normal.woff2"), (700, "outfit-latin-700-normal.woff2")]),
                       ("DM Sans", [(400, "dm-sans-latin-400-normal.woff2"), (500, "dm-sans-latin-500-normal.woff2"),
                                    (700, "dm-sans-latin-700-normal.woff2")])]:
        for w, f in files:
            b64 = base64.b64encode((ASSETS / "fonts" / f).read_bytes()).decode()
            out.append(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;"
                       f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
    return "\n".join(out)


@st.cache_resource
def css() -> str:
    return "<style>" + _font_face() + (ASSETS / "style.css").read_text(encoding="utf-8") + "</style>"


def svg_inline(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


# ------------------------------------------------------------------ filter global
PRESETS = {"Semua data": None, "7 hari": 7, "14 hari": 14, "30 hari": 30, "Kustom": "custom"}


def _data_range(d: M.Data):
    return d.orders["date"].min().date(), d.orders["date"].max().date()


def _preset_range(d: M.Data, preset: str):
    dmin, dmax = _data_range(d)
    n = PRESETS.get(preset)
    if not isinstance(n, int):
        return dmin, dmax
    return max(dmin, dmax - pd.Timedelta(days=n - 1)), dmax


def init_filters(d: M.Data):
    """Nilai awal: seluruh data. Pilihan cabang/kategori/kanal yang kosong berarti 'semua'."""
    defaults = {"f_preset": "Semua data", "f_period": _data_range(d), "f_branch": [], "f_cat": [], "f_channel": []}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    return defaults


def reset_filters(defaults):
    for k, v in defaults.items():
        st.session_state[k] = v
    st.session_state["_toast"] = "Filter dikembalikan ke semua data."


def _on_preset(d: M.Data):
    if st.session_state.f_preset is None:  # tombol yang sama diklik ulang: kembali ke semua data
        st.session_state.f_preset = "Semua data"
    if st.session_state.f_preset != "Kustom":
        st.session_state.f_period = _preset_range(d, st.session_state.f_preset)


def _on_dates():
    st.session_state.f_preset = "Kustom"


def filter_bar(d: M.Data) -> M.Filter:
    defaults = init_filters(d)
    dmin, dmax = _data_range(d)
    with st.container(key="card-filter"):
        r1a, r1b, r1c = st.columns([2.2, 1.25, 0.55], vertical_alignment="bottom")
        r1a.segmented_control("Periode", list(PRESETS), key="f_preset", on_change=_on_preset, args=(d,))
        period = r1b.date_input("Tanggal", min_value=dmin, max_value=dmax, key="f_period", format="DD/MM/YYYY",
                                on_change=_on_dates)
        r1c.button("Reset", on_click=reset_filters, args=(defaults,), width="stretch", key="btn-reset",
                   help="Kembalikan semua filter ke seluruh data")
        c2, c3, c4 = st.columns(3, vertical_alignment="bottom")
        c2.multiselect("Cabang", options=list(d.branches["branch_id"]), key="f_branch",
                       format_func=lambda b: BRANCH_SHORT[b], placeholder="Semua cabang")
        c3.multiselect("Kategori menu", options=M.CATEGORIES, key="f_cat", placeholder="Semua kategori")
        c4.multiselect("Kanal", options=M.CHANNELS, key="f_channel", placeholder="Semua kanal")
    if isinstance(period, (list, tuple)) and len(period) == 2:
        start, end = period
    else:  # pengguna baru memilih satu tanggal
        start = end = period[0] if isinstance(period, (list, tuple)) and period else dmin
    f = M.Filter(pd.Timestamp(start), pd.Timestamp(end),
                 list(st.session_state.f_branch) or list(d.branches["branch_id"]),
                 list(st.session_state.f_cat) or list(M.CATEGORIES),
                 list(st.session_state.f_channel) or list(M.CHANNELS))
    if "_toast" in st.session_state:
        st.toast(st.session_state.pop("_toast"), icon="✅")
    return f


def active_filter_text(f: M.Filter, d: M.Data) -> str:
    preset = st.session_state.get("f_preset", "Semua data")
    rng = f"{f.start:%d/%m}–{f.end:%d/%m/%Y}"
    parts = [rng if preset in ("Semua data", "Kustom", None) else f"{preset} terakhir ({rng})"]
    nb = len(d.branches)
    parts.append("semua cabang" if len(f.branches) == nb else f"{len(f.branches)} cabang")
    parts.append("semua kategori" if f.all_categories else f"{len(f.categories)} kategori")
    parts.append("semua kanal" if len(f.channels) == len(M.CHANNELS) else f"{len(f.channels)} kanal")
    return " · ".join(parts)


@st.cache_data(show_spinner=False)
def filtered(start, end, branches: tuple, cats: tuple, chans: tuple) -> M.Data:
    d = load_data()
    return M.apply_filter(d, M.Filter(start, end, list(branches), list(cats), list(chans)))


def get_filtered(f: M.Filter) -> M.Data:
    return filtered(f.start, f.end, tuple(sorted(f.branches)), tuple(sorted(f.categories)), tuple(sorted(f.channels)))


@st.cache_data(show_spinner=False)
def cached_kpis(start, end, branches: tuple, cats: tuple, chans: tuple) -> dict:
    return M.kpis(filtered(start, end, branches, cats, chans))


def kpis_for(f: M.Filter) -> dict:
    return cached_kpis(f.start, f.end, tuple(sorted(f.branches)), tuple(sorted(f.categories)), tuple(sorted(f.channels)))


# ------------------------------------------------------------------ format
def fmt_value(key: str, v: float) -> tuple[str, str]:
    if key == "revenue_per_day":
        return f"{v / 1e6:,.1f}".replace(",", "#").replace(".", ",").replace("#", "."), "jt"
    if key == "delivery_rating":
        return f"{v:.2f}".replace(".", ","), "/5"
    if key == "avg_prep":
        return f"{v:.1f}".replace(".", ","), "menit"
    return f"{v:.1f}".replace(".", ","), "%"


def fmt_target(key: str) -> str:
    _, _, direction, tkey, _ = M.KPI_META[key]
    t = M.TARGETS[tkey]
    sign = "≥" if direction == "up" else "≤"
    if key == "revenue_per_day":
        return f"target {sign} Rp{t / 1e6:.0f} jt"
    if key == "delivery_rating":
        return f"target {sign} {t:.1f}".replace(".", ",")
    if key == "avg_prep":
        return f"target {sign} {t:.0f} menit"
    return f"target {sign} {t:.0f}%"


def kpi_card(d: M.Data, k: dict, key: str, dark: bool = False, compact: bool = False) -> str:
    label, _, _, _, kind = M.KPI_META[key]
    v = k[key]
    good = M.on_target(key, v)
    val, unit = fmt_value(key, v)
    series = M.daily_series(d, key).dropna()
    bars = C.minibars_svg(series.tolist(), good, dark=dark)
    # perubahan 7 hari terakhir vs 7 hari sebelumnya
    delta = ""
    if len(series) >= 10:
        a, b = series.iloc[-7:].mean(), series.iloc[-14:-7].mean()
        if b:
            ch = (a - b) / abs(b) * 100
            arrow = "▲" if ch >= 0 else "▼"
            delta = f'<span class="delta">{arrow} {abs(ch):.1f}% vs 7 hari sebelumnya</span>'.replace(".", ",", 1)
    status = (f'<span class="status ok" role="img" aria-label="tercapai">✓ Tercapai</span>' if good else
              f'<span class="status bad" role="img" aria-label="belum tercapai">✕ Belum</span>')
    cls = "kpi dark" if dark else "kpi"
    if compact:
        cls += " compact"
    return (f'<div class="{cls}" tabindex="0" aria-label="{html.escape(label)} {val} {unit}, {fmt_target(key)}">'
            f'<div class="kpi-top"><span class="kpi-label">{label}</span><span class="kind">{kind}</span></div>'
            f'<div class="kpi-row"><div class="kpi-value">{val}<small>{unit}</small></div>{bars}</div>'
            f'<div class="kpi-foot">{status}<span class="target">{fmt_target(key)}</span></div>{delta}</div>')


def kpi_grid(cards: list[str], cls: str = "kpi-grid"):
    st.markdown(f'<div class="{cls}">' + "".join(cards) + "</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ header & kartu
def page_header(title: str, subtitle: str, f: M.Filter, d: M.Data, download: pd.DataFrame | None = None,
                file_name: str = "bford_data.csv"):
    CURRENT["page"] = title
    with (HEAD if HEAD is not None else st.container()), st.container(key="page-head"):
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown(f'<h1 class="page-title">{title}</h1><p class="page-sub">{subtitle}</p>'
                    f'<p class="filter-line"><span class="filter-pill">{active_filter_text(f, d)}</span></p>', unsafe_allow_html=True)
        if download is not None:
            c2.download_button("⬇  Unduh data (CSV)", download.to_csv(index=False).encode("utf-8"), file_name=file_name,
                               mime="text/csv", type="primary", width="stretch",
                               help="Mengunduh data sesuai filter aktif")


def chart_card(code: str, title: str, question: str, fig, key: str, insight: str | None = None,
               table: pd.DataFrame | None = None, dark: bool = False, on_select: bool = False, alt: str = ""):
    with st.container(key=f"{'dark' if dark else 'card'}-{key}"):
        st.markdown(f'<div class="card-head"><div><span class="code">{code}</span>'
                    f'<h3 class="card-title">{title}</h3></div></div><p class="card-q">{question}</p>',
                    unsafe_allow_html=True)
        kw = dict(config=PLOTLY_CONFIG, key=f"fig-{key}")
        if "width" in _PLOTLY_PARAMS:
            kw["width"] = "stretch"
        else:
            kw["use_container_width"] = True
        if "alt" in _PLOTLY_PARAMS and alt:
            kw["alt"] = alt
        if on_select:
            kw.update(on_select="rerun", selection_mode="points")
        ev = st.plotly_chart(fig, **kw)
        if insight:
            st.markdown(f'<p class="card-insight"><b>Bacaan:</b> {insight}</p>', unsafe_allow_html=True)
        if table is not None:
            with st.expander("Lihat tabel data grafik ini"):
                st.dataframe(table, hide_index=True, width="stretch")
    return ev


ICON = {"bahaya": "!", "peringatan": "!", "baik": "✓"}
LABEL = {"bahaya": "Kritis", "peringatan": "Perhatian", "baik": "Baik"}


def insight_panel(items: list[M.Insight], pages: dict, limit: int | None = None, key: str = "ins"):
    with st.container(key=f"card-{key}"):
        st.markdown('<div class="card-head"><div><span class="code">Insight otomatis</span>'
                    f'<h3 class="card-title">{len(items)} temuan{" dari 7 aturan bisnis" if key == "ins-sum" or key == "ins-detail" else " untuk halaman ini"}</h3></div></div>'
                    '<p class="card-q">Dihitung ulang setiap kali filter berubah.</p>', unsafe_allow_html=True)
        shown = items[:limit] if limit else items
        rest = items[limit:] if limit else []
        for it in shown:
            _insight_item(it, pages)
        if rest:
            with st.expander(f"Lihat {len(rest)} temuan lainnya"):
                for it in rest:
                    _insight_item(it, pages)


def _insight_item(it, pages):
    st.markdown(
        f'<div class="ins {it.level}"><span class="ins-ico" aria-hidden="true">{ICON[it.level]}</span>'
        f'<div><span class="ins-lvl">{LABEL[it.level]}</span><b class="ins-title">{html.escape(it.title)}</b>'
        f'<p>{html.escape(it.detail)}</p><p class="ins-act">Tindakan: {html.escape(it.action)}</p></div></div>',
        unsafe_allow_html=True)
    if it.page in pages and it.page != CURRENT.get("page"):
        st.page_link(pages[it.page], label=f"Buka halaman {it.page} →")


def empty_state(msg: str = "Tidak ada data untuk kombinasi filter ini. Coba perluas periode atau pilih cabang/kanal lain."):
    st.markdown(f'<div class="empty" role="status"><b>Data kosong.</b> {msg}</div>', unsafe_allow_html=True)


def tags(text: str, kind: str = "neutral") -> str:
    return f'<span class="tag {kind}">{html.escape(text)}</span>'


def page_ctx():
    """Ambil filter aktif, data penuh, data terfilter, dan peta halaman."""
    f = st.session_state["_flt"]
    d = load_data()
    return f, d, get_filtered(f), st.session_state["_pages"]


def page_insights(fd: M.Data, page: str) -> list:
    return [i for i in M.insights(fd) if i.page == page]


def compact_cards(fd, k, keys):
    kpi_grid([kpi_card(fd, k, key, compact=True) for key in keys])
