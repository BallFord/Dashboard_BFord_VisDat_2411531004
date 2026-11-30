"""Audit UI otomatis: kontras warna (WCAG 2.1) dan navigasi keyboard.

Jalankan: python tests/audit_ui.py [--browser]
Keluaran : docs/audit_kontras.csv, docs/audit_keyboard.csv
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.theme import contrast, contrast_report  # noqa: E402

EXTRA = [  # pasangan teks/latar komponen (status, tag, insight) yang ditulis di style.css
    ("status tercapai", "#166B34", "#E6F4E8"), ("status belum", "#B42318", "#FDECEC"),
    ("tag peringatan", "#92400E", "#FEF3E2"), ("label lime di kartu gelap", "#5BE37D", "#1F3A27"),
    ("teks sekunder di kartu gelap", "#B9C4BC", "#101512"), ("navigasi sidebar", "#C9D3CC", "#101512"),
    ("judul seksi sidebar", "#8C9A90", "#101512"), ("teks bacaan", "#111827", "#F3F6F4"),
    ("tombol utama", "#FFFFFF", "#101512"), ("tag netral", "#374151", "#F1F3F2"),
]


def contrast_audit():
    rows = [{"elemen": f"{r['teks']} di {r['latar']}", "teks": r["hex_teks"], "latar": r["hex_latar"],
             "rasio": r["rasio"], "lulus_AA_4.5": r["lulus_AA"]} for r in contrast_report()]
    for name, fg, bg in EXTRA:
        rr = contrast(fg, bg)
        rows.append({"elemen": name, "teks": fg, "latar": bg, "rasio": round(rr, 2), "lulus_AA_4.5": rr >= 4.5})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "docs" / "audit_kontras.csv", index=False)
    print(out.to_string(index=False))
    print(f"{out['lulus_AA_4.5'].sum()}/{len(out)} pasangan lulus")


def keyboard_audit(presses: int = 40):
    from playwright.sync_api import sync_playwright
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.goto("http://localhost:8501/", wait_until="networkidle")
        pg.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=60000)
        time.sleep(2)
        for i in range(presses):
            pg.keyboard.press("Tab")
            info = pg.evaluate("""() => { const e = document.activeElement; const cs = getComputedStyle(e);
                return {tag: e.tagName, text: (e.innerText || e.getAttribute('aria-label') || e.value || '').trim().slice(0, 50),
                        outline: cs.outlineStyle + ' ' + cs.outlineWidth + ' ' + cs.outlineColor,
                        visible: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2 || cs.boxShadow !== 'none'}; }""")
            info["urutan"] = i + 1
            rows.append(info)
        b.close()
    out = pd.DataFrame(rows)[["urutan", "tag", "text", "outline", "visible"]]
    out.to_csv(ROOT / "docs" / "audit_keyboard.csv", index=False)
    print(out.to_string(index=False))
    print(f"{out['visible'].sum()}/{len(out)} elemen fokus memiliki indikator terlihat")


if __name__ == "__main__":
    (ROOT / "docs").mkdir(exist_ok=True)
    contrast_audit()
    if "--browser" in sys.argv:
        keyboard_audit()
