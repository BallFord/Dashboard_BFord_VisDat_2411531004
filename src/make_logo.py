"""Membuat logo BFord sebagai SVG murni (teks dikonversi ke path).

Teks wordmark diubah menjadi path dari font Outfit agar logo tampil sama
di perangkat yang tidak memasang font tersebut.

Jalankan: python src/make_logo.py
"""
from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets"

INK = "#101512"
LIME = "#5BE37D"
GREEN = "#177638"
WHITE = "#FFFFFF"


def text_path(text: str, font_file: Path, size: float, x: float, y: float, tracking: float = 0.0):
    """Kembalikan (d, lebar) path SVG untuk teks pada baseline (x, y)."""
    font = TTFont(font_file)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    scale = size / upm
    pen = SVGPathPen(gs)
    cursor = 0.0
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            continue
        tpen = TransformPen(pen, (scale, 0, 0, -scale, x + cursor, y))
        gs[gname].draw(tpen)
        cursor += gs[gname].width * scale + tracking
    return pen.getCommands(), cursor - tracking


def mark(x: float = 0, y: float = 0, s: float = 1.0, bg: str = INK, fg: str = WHITE, accent: str = LIME) -> str:
    """Simbol: huruf B geometris yang tersusun seperti lapisan burger.

    Dua mangkuk huruf B menjadi roti atas dan bawah, garis hijau di tengah
    menjadi isian (selada/patty), sekaligus memotong huruf seperti bekas
    panggangan.
    """
    g = f'<g transform="translate({x},{y}) scale({s})">'
    g += f'<rect x="0" y="0" width="120" height="120" rx="30" fill="{bg}"/>'
    # batang + dua mangkuk B
    g += (f'<path fill="{fg}" d="M34 27h36a15.5 15.5 0 0 1 0 31H34z"/>'
          f'<path fill="{fg}" d="M34 62h40a16 16 0 0 1 0 32H34z"/>')
    # isian hijau yang melewati batang (sedikit menjorok keluar seperti selada)
    g += f'<rect x="27" y="56.5" width="70" height="7" rx="3.5" fill="{accent}"/>'
    # dua garis panggangan tipis pada mangkuk atas
    g += (f'<path d="M58 34l-8 17M70 34l-8 17" stroke="{bg}" stroke-width="3.2" '
          f'stroke-linecap="round" opacity="0.9"/>')
    g += "</g>"
    return g


def build():
    outfit_bold = FONTS / "outfit-700.ttf"
    outfit_semi = FONTS / "outfit-600.ttf"
    dm = FONTS / "dm-sans-500.ttf"

    # ---- simbol saja
    (OUT / "logo_mark.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" '
        'aria-label="Simbol BFord">' + mark() + "</svg>", encoding="utf-8")

    # ---- lockup horizontal (untuk latar terang dan gelap)
    for name, word, sub, tag in [("logo.svg", INK, GREEN, "#4B5563"),
                                 ("logo_on_dark.svg", WHITE, LIME, "#B9C4BC")]:
        d1, w1 = text_path("BFord", outfit_bold, 64, 140, 66, tracking=-1.0)
        d2, w2 = text_path("BURGER & GRILL", outfit_semi, 17.5, 143, 96, tracking=3.6)
        width = 140 + max(w1, w2) + 10
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} 120" '
               f'role="img" aria-label="BFord Burger &amp; Grill">'
               + mark() + f'<path fill="{word}" d="{d1}"/><path fill="{sub}" d="{d2}"/></svg>')
        (OUT / name).write_text(svg, encoding="utf-8")

    # ---- lockup vertikal dengan tagline (untuk sampul / bab brand)
    d1, w1 = text_path("BFord", outfit_bold, 76, 0, 0, tracking=-1.2)
    d2, w2 = text_path("BURGER & GRILL", outfit_semi, 20, 0, 0, tracking=4.2)
    d3, w3 = text_path("Grill Hot. Serve Honest.", dm, 18, 0, 0)
    W = 420
    d1, _ = text_path("BFord", outfit_bold, 76, (W - w1) / 2, 232, tracking=-1.2)
    d2, _ = text_path("BURGER & GRILL", outfit_semi, 20, (W - w2) / 2, 266, tracking=4.2)
    d3, _ = text_path("Grill Hot. Serve Honest.", dm, 18, (W - w3) / 2, 306)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 330" role="img" '
           f'aria-label="BFord Burger &amp; Grill, Grill Hot. Serve Honest.">'
           + mark(x=(W - 140) / 2, y=4, s=140 / 120)
           + f'<path fill="{INK}" d="{d1}"/><path fill="{GREEN}" d="{d2}"/>'
           f'<path fill="#4B5563" d="{d3}"/></svg>')
    (OUT / "logo_stacked.svg").write_text(svg, encoding="utf-8")
    print("logo dibuat di", OUT)


if __name__ == "__main__":
    build()
