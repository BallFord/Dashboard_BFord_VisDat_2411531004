"""Design token BFord Burger & Grill.

Semua warna, font, jarak, dan radius dipakai dari sini supaya dashboard,
notebook, dan gambar laporan konsisten.
"""
from __future__ import annotations

BRAND = {
    # warna inti
    "ink": "#101512",          # sidebar dan kartu gelap
    "ink_2": "#1B221D",        # permukaan gelap lapis kedua
    "lime": "#5BE37D",         # aksen hijau cerah (dipakai di atas latar gelap)
    "primary": "#177638",      # hijau utama di atas latar terang (tombol, batang utama)
    "primary_soft": "#A7E8B6", # batang pembanding / rentang target
    "hero": "#E6F4E8",         # latar kartu hero
    "canvas": "#F6F7F6",       # kanvas halaman
    "card": "#FFFFFF",         # kartu putih
    "line": "#E3E7E4",         # garis tipis / grid
    "text": "#111827",         # teks utama
    "muted": "#4B5563",        # teks sekunder
    "secondary": "#2F6FDE",    # biru sekunder untuk seri pembanding
    # warna semantik
    "success": "#177638",
    "warning": "#B45309",
    "warning_fill": "#F5A524",
    "danger": "#C62828",
    "danger_fill": "#EF5350",
    "neutral": "#9CA3AF",
}

# Urutan warna kategorikal (5 cabang / 5 station). Diuji agar tetap
# terbedakan bagi pembaca dengan buta warna merah-hijau (dibantu label).
# Divalidasi dengan validator palet (5 slot: semua lulus; slot ke-6 hanya dipakai
# bersama label langsung). Lihat Bab V.3.
CATEGORICAL = ["#177638", "#2F6FDE", "#C98A12", "#8E5BD9", "#D9486F", "#00938C"]
BRANCH_COLORS = {"PKU-MAL": "#177638", "PKU-PNM": "#2F6FDE", "MDN-CBD": "#C98A12",
                 "MDN-RRD": "#8E5BD9", "BTM-HBR": "#D9486F"}
BRANCH_SHORT = {"PKU-MAL": "Pekanbaru Mall", "PKU-PNM": "Panam Campus", "MDN-CBD": "Medan Office",
                "MDN-RRD": "Medan Drive-Thru", "BTM-HBR": "Batam Harbour"}

# Skala sekuensial hijau (heatmap, choropleth)
SEQ_GREEN = ["#F1FAF3", "#CDEFD5", "#97DCA8", "#5BC27A", "#2E9A52", "#177638", "#0F5528"]
# Skala sekuensial untuk peta gelap
SEQ_DARK_MAP = ["#1B221D", "#1F4D2E", "#2B7A45", "#3FB35F", "#5BE37D", "#C8F7D3"]

FONT_HEAD = "Outfit"
FONT_BODY = "DM Sans"

SPACE = {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32}
RADIUS = {"card": 22, "chip": 999, "control": 12}

CHANNEL_GROUP = {"Kasir": "Gerai (kasir & QR)", "QR Meja": "Gerai (kasir & QR)", "Drive-thru": "Drive-thru",
                 "GoFood": "GoFood", "GrabFood": "GrabFood", "ShopeeFood": "ShopeeFood", "Web BFord": "Web BFord"}
CHANNEL_COLORS = {"Gerai (kasir & QR)": "#177638", "Kasir": "#177638", "QR Meja": "#177638",
                  "Drive-thru": "#C98A12", "GoFood": "#00938C", "GrabFood": "#2F6FDE",
                  "ShopeeFood": "#D9486F", "Web BFord": "#8E5BD9"}


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg: str, bg: str) -> float:
    """Rasio kontras WCAG 2.1 antara dua warna HEX."""
    a, b = sorted([_lum(fg), _lum(bg)], reverse=True)
    return (a + 0.05) / (b + 0.05)


# Pasangan teks-latar yang benar-benar dipakai di antarmuka
TEXT_PAIRS = [
    ("text", "card"), ("text", "canvas"), ("text", "hero"),
    ("muted", "card"), ("muted", "canvas"), ("muted", "hero"),
    ("primary", "card"), ("primary", "hero"), ("primary", "canvas"),
    ("warning", "card"), ("danger", "card"), ("secondary", "card"),
    ("card", "ink"), ("lime", "ink"), ("lime", "ink_2"), ("card", "primary"),
    ("ink", "lime"),
]


def contrast_report():
    rows = []
    for fg, bg in TEXT_PAIRS:
        r = contrast(BRAND[fg], BRAND[bg])
        rows.append({"teks": fg, "latar": bg, "hex_teks": BRAND[fg], "hex_latar": BRAND[bg],
                     "rasio": round(r, 2), "lulus_AA": r >= 4.5})
    return rows


if __name__ == "__main__":
    for r in contrast_report():
        print(r)
