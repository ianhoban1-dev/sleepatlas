#!/usr/bin/env python3
"""
Sleyp guide cover images (1200x630), drawn as HTML + SVG and rendered with
headless Chrome, using Newsreader and Inter (bundled in ./fonts, OFL) and
the FIELD brand colours, to match the first five covers.

Layout matches the first five covers: cream left half with the Sleyp
logo, a sand eyebrow, a serif headline with an italic sage phrase and the
"Shift-work sleep guides" footer; soft sage right panel with one simple
illustration.

Usage (from the repo root; needs Google Chrome or Chromium):
    python3 scripts/covers/covers.py            # renders every cover below
    python3 scripts/covers/covers.py slug ...   # renders only those slugs

Output: public/images/resources/<slug>.png and public/images/sleyp-home.png.
Alt text for each cover lives next to its entry here and in lib/articles.ts.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHROME = os.environ.get("CHROME", "google-chrome")

CREAM = "#F5F3ED"
SOFT = "#D9E4E2"
MIST = "#EDF2F0"
SAGE = "#5D8786"
SAGE_MID = "#739A98"
SAGE_DEEP = "#3F6362"
DEEP = "#304847"
SAND = "#C8B99F"
SAND_SOFT = "#DCCFB8"
SAND_INK = "#7A6540"
MUTED = "#4F6663"

LABEL = f'font-family="Inter" font-weight="600"'


# ---------------------------------------------------------------- shapes
def card(inner, x=75, y=155, w=350, h=330):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="{CREAM}"/>' + inner


def circle_bg(inner, r=170):
    return f'<circle cx="250" cy="315" r="{r}" fill="{CREAM}"/>' + inner


def text(x, y, s, size=19, fill=DEEP, anchor="start", weight=600):
    return (f'<text x="{x}" y="{y}" font-family="Inter" font-weight="{weight}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}">{s}</text>')


def moon(cx, cy, r, fill=CREAM, bg=DEEP):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'
            f'<circle cx="{cx + r * 0.45}" cy="{cy - r * 0.25}" r="{r * 0.85}" fill="{bg}"/>')


def sun(cx, cy, r, fill=SAND, rays=True):
    out = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'
    if rays:
        for a in range(0, 360, 45):
            rad = math.radians(a)
            x1, y1 = cx + math.cos(rad) * (r + 9), cy + math.sin(rad) * (r + 9)
            x2, y2 = cx + math.cos(rad) * (r + 19), cy + math.sin(rad) * (r + 19)
            out += (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="{fill}" stroke-width="5" stroke-linecap="round"/>')
    return out


def zzz(x, y, size=26, fill=SAGE):
    return "".join(
        text(x + i * size * 0.7, y - i * size * 0.75, "z", size - i * 5, fill, weight=700)
        for i in range(3))


# ---------------------------------------------------------- illustrations
def clock(hours_main, label_main, extra=0, label_extra="", minutes=False):
    """Clock face with a shaded sector, like the 6-hours cover."""
    cx, cy, r = 250, 315, 170
    unit = 60 if minutes else 12
    def sector(a0, a1, fill):
        x0 = cx + r * math.sin(math.radians(a0)); y0 = cy - r * math.cos(math.radians(a0))
        x1 = cx + r * math.sin(math.radians(a1)); y1 = cy - r * math.cos(math.radians(a1))
        large = 1 if a1 - a0 > 180 else 0
        return f'<path d="M{cx},{cy} L{x0:.1f},{y0:.1f} A{r},{r} 0 {large} 1 {x1:.1f},{y1:.1f} Z" fill="{fill}"/>'
    a_main = 360 * hours_main / unit
    out = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}"/>'
    out += sector(0, a_main, SAGE_MID)
    if extra:
        out += sector(a_main, a_main + 360 * extra / unit, SAND_SOFT)
    for i in range(12):
        a = math.radians(i * 30)
        long = i % 3 == 0
        r1 = r - (34 if long else 30); r2 = r - 18
        out += (f'<line x1="{cx + r1 * math.sin(a):.1f}" y1="{cy - r1 * math.cos(a):.1f}" '
                f'x2="{cx + r2 * math.sin(a):.1f}" y2="{cy - r2 * math.cos(a):.1f}" '
                f'stroke="{DEEP}" stroke-width="{5 if long else 4}" stroke-linecap="round"/>')
    out += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{DEEP}" stroke-width="7"/>'
    out += f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r + 26}" stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>'
    ah = math.radians(a_main)
    out += (f'<line x1="{cx}" y1="{cy}" x2="{cx + 110 * math.sin(ah):.1f}" y2="{cy - 110 * math.cos(ah):.1f}" '
            f'stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>')
    out += f'<circle cx="{cx}" cy="{cy}" r="11" fill="{DEEP}"/>'
    am = math.radians(a_main / 2)
    out += text(cx + 92 * math.sin(am), cy - 92 * math.cos(am) + 16, label_main, 46, CREAM, "middle", 700)
    if extra:
        ae = math.radians(a_main + 180 * extra / unit)
        out += text(cx + 105 * math.sin(ae), cy - 105 * math.cos(ae) + 9, label_extra, 25, DEEP, "middle", 700)
    return out


def rota(rows, legend=True, days="MTWTFSSM"):
    """Rota grid: rows of 'D' (day), 'N' (night), '.' (rest) cells."""
    out = ""
    x0, y0, step, size = 97, 215, 39.5, 33
    for i, d in enumerate(days[:len(rows[0])]):
        out += text(x0 + i * step + size / 2, 200, d, 19, DEEP, "middle", 700)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y = x0 + c * step, y0 + r * 47
            fill = {"D": SAND, "N": DEEP, ".": SOFT}[ch]
            out += f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="7" fill="{fill}"/>'
            if ch == "D":
                out += f'<circle cx="{x + size / 2}" cy="{y + size / 2}" r="6" fill="{CREAM}"/>'
            elif ch == "N":
                out += moon(x + size / 2 - 1, y + size / 2, 10, CREAM, DEEP)
    if legend:
        ly = y0 + len(rows) * 47 + 16
        out += f'<circle cx="104" cy="{ly - 6}" r="4" fill="{SAND_INK}"/>' + text(114, ly, "days", 18, SAND_INK)
        out += f'<circle cx="214" cy="{ly - 6}" r="4" fill="{DEEP}"/>' + text(224, ly, "nights", 18, DEEP)
        out += f'<circle cx="324" cy="{ly - 6}" r="4" fill="{SAGE}"/>' + text(334, ly, "rest", 18, SAGE)
    h = 90 + len(rows) * 47 + (40 if legend else 0)
    return card(out, y=315 - h / 2 - 10, h=h + 20) if False else _rota_card(out, rows, legend)


def _rota_card(inner, rows, legend):
    h = 95 + len(rows) * 47 + (30 if legend else 0)
    top = 315 - h / 2
    return f'<g transform="translate(0,{top - 155:.1f})">' + card(inner, h=h) + "</g>"


def noise_path(seed, alpha, amp, x0, x1, y, step=3):
    """Waveform with a 1/f^alpha spectrum: alpha 0 = white, 1 = pink, 2 = brown."""
    rnd = random.Random(seed)
    comps = [(k, rnd.uniform(0, 2 * math.pi), k ** (-alpha / 2)) for k in range(4, 120)]
    pts = []
    for x in range(x0, x1 + 1, step):
        t = (x - x0) / (x1 - x0)
        pts.append((x, sum(w * math.sin(2 * math.pi * k * t + ph) for k, ph, w in comps)))
    m = max(abs(v) for _, v in pts) or 1
    return "M" + " L".join(f"{x},{y + v / m * amp:.1f}" for x, v in pts)


def noise_rows(rows):
    """rows: (label, smooth, colour, highlighted) — waveforms of noise colours."""
    out = ""
    n = len(rows)
    gap = 300 / n
    for i, (label, smooth, colour, hi) in enumerate(rows):
        y = 175 + i * gap
        out += text(97, y + 18, label, 19, SAND_INK if colour == SAND else (DEEP if hi else SAGE_DEEP))
        out += (f'<path d="{noise_path(i * 7 + 3, smooth, gap * 0.27, 97, 403, y + gap * 0.55, 2)}" '
                f'fill="none" stroke="{colour}" stroke-width="{4 if hi else 3}" stroke-linejoin="round" stroke-linecap="round"/>')
    return card(out)


def spectrum(heights, colour, label, caption="low pitch → high pitch"):
    out = text(97, 198, label, 20, DEEP, weight=700)
    n = len(heights)
    w = 306 / n
    for i, h in enumerate(heights):
        bh = 200 * h
        out += f'<rect x="{97 + i * w + 2:.1f}" y="{420 - bh:.1f}" width="{w - 5:.1f}" height="{bh:.1f}" rx="4" fill="{colour}"/>'
    out += f'<line x1="97" y1="424" x2="403" y2="424" stroke="{DEEP}" stroke-width="3" stroke-linecap="round"/>'
    out += text(97, 456, caption, 17, MUTED, weight=600)
    return card(out)


def bars(values, target, labels, target_label):
    out = ""
    base, scale = 410, 24
    n = len(values)
    w = 300 / n
    ty = base - target * scale
    for i, v in enumerate(values):
        x = 100 + i * w
        colour = SAGE_MID if v >= target else SAND
        out += f'<rect x="{x + 6:.1f}" y="{base - v * scale:.1f}" width="{w - 14:.1f}" height="{v * scale:.1f}" rx="6" fill="{colour}"/>'
        out += text(x + w / 2 - 1, base + 30, labels[i], 18, DEEP, "middle", 700)
    out += (f'<line x1="95" y1="{ty}" x2="405" y2="{ty}" stroke="{DEEP}" stroke-width="3" '
            f'stroke-dasharray="8 7" stroke-linecap="round"/>')
    out += text(97, ty - 14, target_label, 18, DEEP)
    return card(out)


def timeline(rows):
    """rows: (label, start_h, end_h, colour) on a 12-hour-ish axis 18:00 → 18:00 next day."""
    out = ""
    x0, span = 97, 306
    for i, (label, a, b, colour, icon) in enumerate(rows):
        y = 205 + i * 88
        out += text(x0, y, label, 18, SAND_INK if colour == SAND else DEEP)
        out += f'<rect x="{x0}" y="{y + 14}" width="{span}" height="36" rx="10" fill="{SOFT}"/>'
        xa, xb = x0 + span * a / 24, x0 + span * b / 24
        out += f'<rect x="{xa:.1f}" y="{y + 14}" width="{xb - xa:.1f}" height="36" rx="10" fill="{colour}"/>'
        if icon == "moon":
            out += moon(xa + 22, y + 32, 10, CREAM, colour)
        elif icon == "z":
            out += text(xa + 14, y + 40, "z z", 20, CREAM, weight=700)
    out += text(x0, 470, "6pm", 16, MUTED) + text(x0 + span / 2, 470, "6am", 16, MUTED, "middle") + text(x0 + span, 470, "6pm", 16, MUTED, "end")
    return card(out)


def decay(label_top, label_half, mark_hours=None):
    """Caffeine level over hours: half-life curve."""
    out = ""
    x0, x1, yb, yt = 105, 400, 400, 215
    pts = []
    for i in range(0, 61):
        h = i * 0.25  # 0..15 hours
        v = 0.5 ** (h / 5)
        pts.append((x0 + (x1 - x0) * h / 15, yb - (yb - yt) * v))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out += f'<path d="{d} L{x1},{yb} L{x0},{yb} Z" fill="{SOFT}"/>'
    out += f'<path d="{d}" fill="none" stroke="{SAGE_DEEP}" stroke-width="5" stroke-linecap="round"/>'
    hx = x0 + (x1 - x0) * 5 / 15
    hy = yb - (yb - yt) * 0.5
    out += f'<line x1="{hx}" y1="{hy}" x2="{hx}" y2="{yb}" stroke="{SAND_INK}" stroke-width="3" stroke-dasharray="6 6"/>'
    out += f'<circle cx="{hx}" cy="{hy}" r="8" fill="{SAND}"/>'
    out += text(hx + 16, hy - 12, label_half, 19, SAND_INK)
    out += text(x0, 198, label_top, 19, DEEP)
    out += f'<line x1="{x0}" y1="{yb}" x2="{x1}" y2="{yb}" stroke="{DEEP}" stroke-width="3" stroke-linecap="round"/>'
    out += text(x0, 432, "0h", 16, MUTED) + text(hx, 432, "5h", 16, MUTED, "middle") + text(x1, 432, "15h", 16, MUTED, "end")
    if mark_hours:
        out += text(x1, 462, mark_hours, 17, DEEP, "end")
    return card(out)


def hypnogram():
    stages = {"awake": 205, "REM": 255, "light": 305, "deep": 355}
    seq = [("awake", 0.2), ("light", 0.4), ("deep", 1.0), ("light", 0.3), ("REM", 0.3), ("light", 0.3),
           ("deep", 0.7), ("light", 0.4), ("REM", 0.5), ("light", 0.6), ("deep", 0.25), ("light", 0.5),
           ("REM", 0.7), ("light", 0.4), ("awake", 0.15)]
    total = sum(t for _, t in seq)
    out = ""
    for k, y in stages.items():
        out += text(97, y + 6, k, 16, MUTED if k != "deep" else DEEP)
    x0, span = 165, 240
    x = x0
    d = ""
    for i, (s, t) in enumerate(seq):
        w = span * t / total
        y = stages[s]
        if s == "deep":
            out += f'<rect x="{x:.1f}" y="{y - 14}" width="{w:.1f}" height="28" rx="6" fill="{SAND}"/>'
        d += (f"M{x:.1f},{y}" if i == 0 else f" L{x:.1f},{y}") + f" L{x + w:.1f},{y}"
        x += w
    out += f'<path d="{d}" fill="none" stroke="{DEEP}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>'
    out += text(x0, 420, "first hours", 17, SAND_INK) + text(x0 + span, 420, "wake", 17, MUTED, "end")
    out += f'<line x1="{x0}" y1="392" x2="{x0 + span}" y2="392" stroke="{DEEP}" stroke-width="2"/>'
    out += text(97, 462, "deep sleep comes first", 18, DEEP)
    return card(out)


def checklist(items):
    out = ""
    for i, (label, done) in enumerate(items):
        y = 200 + i * 62
        out += f'<rect x="100" y="{y}" width="36" height="36" rx="9" fill="{SAGE_MID if done else SOFT}"/>'
        if done:
            out += (f'<path d="M109,{y + 19} L116,{y + 26} L128,{y + 11}" fill="none" stroke="{CREAM}" '
                    f'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
        out += text(152, y + 25, label, 21, DEEP)
    return card(out)


def ranked(items):
    out = ""
    for i, (label, colour) in enumerate(items):
        y = 190 + i * 74
        out += f'<rect x="97" y="{y}" width="306" height="56" rx="14" fill="{colour}"/>'
        tc = CREAM if colour in (DEEP, SAGE_MID, SAGE) else DEEP
        out += text(118, y + 37, str(i + 1), 24, tc, weight=700)
        out += text(150, y + 36, label, 20, tc)
    return card(out)


def two_way(left, right):
    """Two-column comparison of icons with labels (left/right are (svg, label))."""
    out = f'<line x1="250" y1="185" x2="250" y2="445" stroke="{SOFT}" stroke-width="3"/>'
    out += left[0] + right[0]
    out += text(163, 460, left[1], 19, DEEP, "middle") + text(337, 460, right[1], 19, DEEP, "middle")
    return card(out)


def window_blind(cx):
    x, y, w, h = cx - 55, 200, 110, 200
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{SAND_SOFT}"/>'
    out += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="{DEEP}" stroke-width="5"/>'
    out += f'<rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="{h - 6}" fill="{DEEP}"/>'
    for i in range(1, 8):
        out += f'<line x1="{x + 4}" y1="{y + i * 24}" x2="{x + w - 4}" y2="{y + i * 24}" stroke="{SAGE_DEEP}" stroke-width="2"/>'
    out += f'<rect x="{x - 8}" y="{y - 12}" width="{w + 16}" height="14" rx="6" fill="{SAGE_DEEP}"/>'
    return out


def window_curtains(cx):
    x, y, w, h = cx - 55, 200, 110, 200
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{SAND}"/>'
    # light leaks at the top and sides
    out += f'<rect x="{x - 14}" y="{y - 6}" width="{w + 28}" height="8" fill="{SAND}" opacity="0.8"/>'
    out += f'<line x1="{x - 18}" y1="{y - 14}" x2="{x + w + 18}" y2="{y - 14}" stroke="{DEEP}" stroke-width="5" stroke-linecap="round"/>'
    out += (f'<path d="M{x - 12},{y - 10} L{x + 50},{y - 10} Q{x + 44},{y + 100} {x + 52},{y + h + 10} '
            f'L{x - 12},{y + h + 10} Z" fill="{DEEP}"/>')
    out += (f'<path d="M{x + w + 12},{y - 10} L{x + w - 50},{y - 10} Q{x + w - 44},{y + 100} {x + w - 52},{y + h + 10} '
            f'L{x + w + 12},{y + h + 10} Z" fill="{DEEP}"/>')
    return out


def alarm():
    cx, cy = 250, 330
    out = circle_bg("")
    for s in (-1, 1):
        out += f'<circle cx="{cx + s * 62}" cy="{cy - 88}" r="26" fill="{DEEP}"/>'
        out += f'<line x1="{cx + s * 70}" y1="{cy + 70}" x2="{cx + s * 88}" y2="{cy + 98}" stroke="{DEEP}" stroke-width="10" stroke-linecap="round"/>'
    out += f'<circle cx="{cx}" cy="{cy}" r="92" fill="{CREAM}" stroke="{DEEP}" stroke-width="12"/>'
    out += f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - 56}" stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>'
    out += f'<line x1="{cx}" y1="{cy}" x2="{cx + 40}" y2="{cy + 18}" stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>'
    out += f'<circle cx="{cx}" cy="{cy}" r="9" fill="{DEEP}"/>'
    for s in (-1, 1):
        for i, rr in enumerate((125, 150)):
            a0, a1 = math.radians(-35), math.radians(35)
            x0 = cx + s * rr * math.cos(a0); y0 = cy + rr * math.sin(a0)
            x1 = cx + s * rr * math.cos(a1); y1 = cy + rr * math.sin(a1)
            out += (f'<path d="M{x0:.1f},{y0:.1f} A{rr},{rr} 0 0 {1 if s > 0 else 0} {x1:.1f},{y1:.1f}" '
                    f'fill="none" stroke="{SAND if i else SAGE}" stroke-width="6" stroke-linecap="round"/>')
    return out


def can():
    out = circle_bg("")
    x, y, w, h = 195, 175, 110, 250
    out += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{DEEP}"/>'
    out += f'<rect x="{x + 8}" y="{y - 10}" width="{w - 16}" height="20" rx="8" fill="{SAGE_DEEP}"/>'
    out += f'<path d="M262,215 L228,300 L252,300 L238,375 L278,280 L254,280 L270,215 Z" fill="{SAND}"/>'
    out += text(250, 455, "80 mg caffeine", 20, SAGE_DEEP, "middle")
    out += moon(345, 205, 22, SAND, CREAM)
    return out


def road():
    out = f'<clipPath id="c"><circle cx="250" cy="315" r="170"/></clipPath><circle cx="250" cy="315" r="170" fill="{CREAM}"/>'
    out += '<g clip-path="url(#c)">'
    out += sun(250, 262, 40, SAND, rays=False)
    out += f'<rect x="70" y="272" width="360" height="230" fill="{MIST}"/>'
    out += f'<path d="M238,272 L262,272 L390,500 L110,500 Z" fill="{DEEP}"/>'
    for y0, y1, w in ((284, 300, 4), (320, 348, 6), (375, 418, 9), (445, 500, 11)):
        out += f'<line x1="250" y1="{y0}" x2="250" y2="{y1}" stroke="{SAND}" stroke-width="{w}" stroke-linecap="round"/>'
    out += "</g>"
    out += text(250, 205, "5 seconds ≈ 130m", 22, SAGE_DEEP, "middle", 700)
    return out


def stopwatch(label):
    cx, cy, r = 250, 330, 120
    out = circle_bg("")
    out += f'<rect x="{cx - 20}" y="{cy - r - 42}" width="40" height="22" rx="6" fill="{DEEP}"/>'
    out += f'<rect x="{cx - 7}" y="{cy - r - 24}" width="14" height="20" fill="{DEEP}"/>'
    out += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}" stroke="{DEEP}" stroke-width="12"/>'
    a = math.radians(360 * 2 / 15)  # two minutes on a 15-minute dial
    x1 = cx + (r - 18) * math.sin(a); y1 = cy - (r - 18) * math.cos(a)
    out += f'<path d="M{cx},{cy} L{cx},{cy - r + 18} A{r - 18},{r - 18} 0 0 1 {x1:.1f},{y1:.1f} Z" fill="{SAGE_MID}"/>'
    out += f'<line x1="{cx}" y1="{cy}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{DEEP}" stroke-width="7" stroke-linecap="round"/>'
    out += f'<circle cx="{cx}" cy="{cy}" r="9" fill="{DEEP}"/>'
    out += text(cx, cy + 62, label, 34, DEEP, "middle", 700)
    return out


def plate():
    cx, cy = 250, 320
    out = circle_bg("")
    out += f'<circle cx="{cx}" cy="{cy}" r="100" fill="{MIST}" stroke="{DEEP}" stroke-width="7"/>'
    out += f'<circle cx="{cx}" cy="{cy}" r="82" fill="{CREAM}"/>'
    out += f'<path d="M{cx},{cy} L{cx},{cy - 72} A72,72 0 0 1 {cx + 72},{cy} Z" fill="{SAGE_MID}"/>'
    out += f'<path d="M{cx},{cy} L{cx + 72},{cy} A72,72 0 0 1 {cx - 36},{cy + 62} Z" fill="{SAND}"/>'
    out += f'<path d="M{cx},{cy} L{cx - 36},{cy + 62} A72,72 0 0 1 {cx},{cy - 72} Z" fill="{SAND_SOFT}"/>'
    out += f'<line x1="{cx - 130}" y1="{cy - 70}" x2="{cx - 130}" y2="{cy + 70}" stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>'
    for dx in (-12, 0, 12):
        out += f'<line x1="{cx - 130 + dx}" y1="{cy - 62}" x2="{cx - 130 + dx}" y2="{cy - 30}" stroke="{DEEP}" stroke-width="5" stroke-linecap="round"/>'
    out += f'<path d="M{cx + 130},{cy + 70} L{cx + 130},{cy - 62} Q{cx + 150},{cy - 30} {cx + 130},{cy}" fill="{DEEP}" stroke="{DEEP}" stroke-width="8" stroke-linecap="round"/>'
    out += moon(cx + 70, cy - 125, 16, SAND, CREAM)
    return out


def mug():
    cx = 240
    out = circle_bg("")
    out += moon(335, 215, 30, SAND, CREAM)
    out += f'<path d="M{cx - 70},265 L{cx + 60},265 L{cx + 50},400 Q{cx + 48},420 {cx + 28},420 L{cx - 48},420 Q{cx - 68},420 {cx - 70},400 Z" fill="{DEEP}"/>'
    out += f'<path d="M{cx + 58},295 Q{cx + 108},298 {cx + 100},340 Q{cx + 94},370 {cx + 52},368" fill="none" stroke="{DEEP}" stroke-width="13"/>'
    for dx in (-35, 0, 35):
        out += (f'<path d="M{cx + dx - 5},245 C{cx + dx - 20},225 {cx + dx + 12},210 {cx + dx - 3},188" '
                f'fill="none" stroke="{SAGE}" stroke-width="7" stroke-linecap="round"/>')
    out += f'<rect x="{cx - 45}" y="325" width="80" height="10" rx="5" fill="{SAND}"/>'
    return out


def night_sky(label):
    out = f'<circle cx="250" cy="315" r="170" fill="{DEEP}"/>'
    out += moon(225, 290, 70, SAND, DEEP)
    rnd = random.Random(4)
    for _ in range(14):
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(40, 150)
        x, y = 250 + d * math.cos(a), 315 + d * math.sin(a)
        if math.hypot(x - 225, y - 290) < 90:
            continue
        out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.choice((2.5, 3.5, 4.5))}" fill="{CREAM}"/>'
    out += text(250, 430, label, 22, CREAM, "middle", 700)
    return out


def thermometer(label):
    cx = 250
    out = circle_bg("")
    out += f'<rect x="{cx - 26}" y="170" width="52" height="210" rx="26" fill="{MIST}" stroke="{DEEP}" stroke-width="7"/>'
    out += f'<circle cx="{cx}" cy="400" r="44" fill="{SAGE_MID}" stroke="{DEEP}" stroke-width="7"/>'
    out += f'<rect x="{cx - 12}" y="285" width="24" height="120" fill="{SAGE_MID}"/>'
    for i, y in enumerate(range(195, 370, 30)):
        out += f'<line x1="{cx + 34}" y1="{y}" x2="{cx + (52 if i % 2 == 0 else 44)}" y2="{y}" stroke="{DEEP}" stroke-width="4" stroke-linecap="round"/>'
    out += f'<rect x="{cx + 70}" y="262" width="100" height="44" rx="12" fill="{SAND}"/>'
    out += text(cx + 120, 292, label, 21, DEEP, "middle", 700)
    out += sun(cx - 105, 230, 22, SAND)
    return out


def bed_in_day():
    out = circle_bg("")
    out += sun(340, 215, 30, SAND)
    out += f'<rect x="115" y="320" width="270" height="70" rx="14" fill="{DEEP}"/>'
    out += f'<rect x="115" y="285" width="20" height="140" rx="8" fill="{DEEP}"/>'
    out += f'<rect x="365" y="315" width="20" height="110" rx="8" fill="{DEEP}"/>'
    out += f'<rect x="145" y="290" width="74" height="36" rx="16" fill="{CREAM}" stroke="{SAGE}" stroke-width="5"/>'
    out += f'<path d="M205,330 Q290,295 380,322 L380,340 L205,340 Z" fill="{SAGE_MID}"/>'
    out += zzz(190, 260, 30, SAGE)
    return out


def phone():
    out = circle_bg("")
    x, y, w, h = 185, 160, 130, 260
    out += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{DEEP}"/>'
    out += f'<rect x="{x + 10}" y="{y + 24}" width="{w - 20}" height="{h - 48}" rx="12" fill="{MIST}"/>'
    out += f'<circle cx="250" cy="260" r="34" fill="{SAGE_MID}"/>'
    out += f'<path d="M240,244 L264,260 L240,276 Z" fill="{CREAM}"/>'
    out += f'<path d="{noise_path(11, 0, 14, 205, 295, 335, 2)}" fill="none" stroke="{SAGE_DEEP}" stroke-width="3" stroke-linejoin="round"/>'
    out += f'<rect x="205" y="370" width="90" height="8" rx="4" fill="{SAND}"/>'
    out += f'<circle cx="255" cy="374" r="9" fill="{DEEP}"/>'
    out += text(250, 455, "free to try", 19, SAGE_DEEP, "middle")
    return out


def neighbours():
    out = card("")
    def house(x, fill):
        return (f'<path d="M{x},300 L{x + 75},235 L{x + 150},300 L{x + 150},430 L{x},430 Z" fill="{fill}"/>'
                f'<rect x="{x + 55}" y="365" width="40" height="65" rx="4" fill="{CREAM}" opacity="0.85"/>')
    out += house(97, SAND) + house(253, DEEP)
    for i, rr in enumerate((22, 40, 58)):
        out += (f'<path d="M{150 + rr * 0.0},{318 - rr} A{rr},{rr} 0 0 1 {150},{318 + rr}" fill="none" '
                f'stroke="{SAND_INK}" stroke-width="5" stroke-linecap="round" transform="translate(30,0)"/>')
    out += moon(315, 320, 16, SAND, DEEP)
    out += text(282, 355, "z", 22, CREAM, weight=700) + text(300, 345, "z", 17, CREAM, weight=700)
    out += text(97, 206, "you sleep, they don't", 20, DEEP)
    return out


def earplugs():
    out = circle_bg("")
    for (cx, cy, rot) in ((205, 300, -25), (300, 335, 20)):
        out += (f'<g transform="rotate({rot} {cx} {cy})"><rect x="{cx - 34}" y="{cy - 62}" width="68" height="124" rx="34" fill="{SAND}"/>'
                f'<rect x="{cx - 34}" y="{cy - 62}" width="68" height="124" rx="34" fill="none" stroke="{SAND_INK}" stroke-width="4"/>'
                f'<line x1="{cx - 26}" y1="{cy - 14}" x2="{cx + 26}" y2="{cy - 14}" stroke="{SAND_INK}" stroke-width="3" opacity="0.6"/></g>')
    out += text(250, 448, "roll, insert, hold", 20, SAGE_DEEP, "middle")
    return out


def fan():
    cx, cy = 250, 290
    out = circle_bg("")
    out += f'<circle cx="{cx}" cy="{cy}" r="100" fill="{MIST}" stroke="{DEEP}" stroke-width="8"/>'
    for a in (0, 120, 240):
        out += (f'<path d="M{cx},{cy} C{cx - 30},{cy - 50} {cx - 10},{cy - 88} {cx + 22},{cy - 72} '
                f'C{cx + 36},{cy - 50} {cx + 20},{cy - 20} {cx},{cy} Z" fill="{SAGE_MID}" transform="rotate({a} {cx} {cy})"/>')
    out += f'<circle cx="{cx}" cy="{cy}" r="14" fill="{DEEP}"/>'
    out += f'<rect x="{cx - 7}" y="{cy + 100}" width="14" height="45" fill="{DEEP}"/>'
    out += f'<rect x="{cx - 50}" y="{cy + 140}" width="100" height="16" rx="8" fill="{DEEP}"/>'
    for i, y in enumerate((250, 290, 330)):
        out += (f'<path d="M352,{y} q10,-9 20,0 t20,0" fill="none" stroke="{SAND}" stroke-width="6" stroke-linecap="round"/>')
    return out


def rain():
    out = circle_bg("")
    out += (f'<path d="M150,285 Q145,235 195,230 Q210,185 260,195 Q300,175 325,215 Q370,215 365,260 '
            f'Q365,290 330,290 L175,290 Q150,290 150,285 Z" fill="{SAGE_MID}"/>')
    rnd = random.Random(2)
    for i in range(9):
        x = 175 + i * 19 + rnd.uniform(-4, 4)
        y = 315 + (i % 3) * 32
        out += f'<line x1="{x:.1f}" y1="{y}" x2="{x - 8:.1f}" y2="{y + 24}" stroke="{SAGE_DEEP}" stroke-width="6" stroke-linecap="round"/>'
    out += text(250, 455, "steady, calming", 20, SAGE_DEEP, "middle")
    return out


def cell_door():
    out = circle_bg("")
    out += f'<rect x="175" y="170" width="150" height="270" rx="8" fill="{DEEP}"/>'
    out += f'<rect x="210" y="205" width="80" height="70" rx="6" fill="{SAGE_DEEP}"/>'
    out += moon(262, 232, 17, SAND, SAGE_DEEP)
    for x in (228, 250, 272):
        out += f'<line x1="{x}" y1="205" x2="{x}" y2="275" stroke="{DEEP}" stroke-width="6"/>'
    out += f'<circle cx="300" cy="330" r="9" fill="{SAND}"/>'
    # keys
    out += f'<circle cx="355" cy="350" r="20" fill="none" stroke="{SAND_INK}" stroke-width="6"/>'
    out += f'<path d="M355,370 L355,410 M355,392 L367,392 M355,404 L365,404" stroke="{SAND_INK}" stroke-width="6" stroke-linecap="round"/>'
    return out


def day_reset():
    seq = ["N", "N", "N", "T", "D", "D"]
    out = ""
    x0 = 97
    for i, ch in enumerate(seq):
        x = x0 + i * 52
        y = 260
        fill = {"N": DEEP, "D": SAND, "T": SAGE_MID}[ch]
        out += f'<rect x="{x}" y="{y}" width="42" height="42" rx="9" fill="{fill}"/>'
        if ch == "N":
            out += moon(x + 20, y + 21, 12, CREAM, DEEP)
        elif ch == "D":
            out += f'<circle cx="{x + 21}" cy="{y + 21}" r="8" fill="{CREAM}"/>'
        else:
            out += f'<path d="M{x + 12},{y + 21} L{x + 30},{y + 21} M{x + 23},{y + 14} L{x + 30},{y + 21} L{x + 23},{y + 28}" stroke="{CREAM}" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    out += text(97, 225, "last night", 18, DEEP) + text(403, 225, "back to days", 18, SAND_INK, "end")
    out += f'<path d="M110,355 C180,420 320,420 390,355" fill="none" stroke="{SAGE}" stroke-width="5" stroke-dasharray="2 12" stroke-linecap="round"/>'
    out += text(250, 448, "one short reset sleep", 19, SAGE_DEEP, "middle")
    return card(out)


def mixer():
    rows = (("brown noise", 0.75), ("rain", 0.45), ("fan", 0.6))
    out = ""
    for i, (label, v) in enumerate(rows):
        y = 210 + i * 82
        out += text(97, y, label, 19, DEEP)
        out += f'<rect x="97" y="{y + 18}" width="306" height="12" rx="6" fill="{SOFT}"/>'
        out += f'<rect x="97" y="{y + 18}" width="{306 * v:.0f}" height="12" rx="6" fill="{SAGE_MID}"/>'
        out += f'<circle cx="{97 + 306 * v:.0f}" cy="{y + 24}" r="15" fill="{DEEP}"/>'
    out += f'<circle cx="122" cy="447" r="22" fill="{DEEP}"/><path d="M115,436 L132,447 L115,458 Z" fill="{CREAM}"/>'
    out += text(158, 454, "fade out: 45 min", 18, SAGE_DEEP)
    return card(out)


def sleyp_mark(x, y, scale, colour=SAGE):
    return (f'<g transform="translate({x},{y}) scale({scale})" fill="none" stroke="{colour}" stroke-width="8" stroke-linecap="round">'
            '<path d="M 4,14 C 22,25 42,25 60,15 C 78,5 98,5 116,11"/>'
            '<path d="M 4,48 C 22,59 42,59 60,49 C 78,39 98,39 116,45"/>'
            '<path d="M 4,82 C 22,93 42,93 60,83 C 78,73 98,73 116,79"/></g>')


# ------------------------------------------------------------- the covers
WHITE = ("white", 0.0, SAND, False)
PINK = ("pink", 0.55, SAGE, False)
BROWN = ("brown", 0.86, DEEP, True)

COVERS = [
    dict(slug="12-hour-night-shifts", eyebrow="DAYTIME SLEEP", title="How to survive", em="12&#8209;hour night shifts",
         art=lambda: timeline([("12-hour night shift", 1, 13, DEEP, "moon"), ("nap on your break", 8, 9, SAND, None),
                               ("protect your day sleep", 14.5, 22, SAGE_MID, "z")]),
         alt="Timeline of a 12-hour night shift, a short nap on the break and a protected daytime sleep, for the guide to surviving 12-hour night shifts"),
    dict(slug="how-long-should-a-nap-be", eyebrow="DAYTIME SLEEP", title="How long should a", em="nap be?",
         art=lambda: clock(20, "20m", minutes=True),
         alt="Clock face with the first 20 minutes shaded in sage, showing the 15 to 20 minute power nap recommended for night staff"),
    dict(slug="pink-noise-vs-white-noise", eyebrow="NOISE DEFENCE", title="Pink noise vs", em="white noise",
         art=lambda: noise_rows([("white noise", 0, SAND, False), ("pink noise", 1.1, SAGE, True)]),
         alt="Two sound waves compared: a sharp, jagged white noise wave above a softer, smoother pink noise wave"),
    dict(slug="how-long-do-energy-drinks-keep-you-awake", eyebrow="NIGHT SHIFT ENERGY", title="How long does Red Bull", em="keep you awake?",
         art=can,
         alt="Energy drink can with a lightning bolt and the label 80 mg caffeine, under a crescent moon, for the guide to how long Red Bull keeps you awake"),
    dict(slug="hear-alarm-with-earplugs-or-noise-cancelling", eyebrow="NOISE DEFENCE", title="Will you hear your alarm", em="with earplugs in?",
         art=alarm,
         alt="Ringing alarm clock with sound waves on both sides, for the guide to hearing your alarm with earplugs or noise-cancelling headphones in"),
    dict(slug="is-5-hours-of-sleep-enough", eyebrow="DAYTIME SLEEP", title="Is 5 hours of sleep", em="enough?",
         art=lambda: clock(5, "5h", 2, "+2h?"),
         alt="Clock face with five hours of sleep shaded in sage and the missing two hours in sand, beside the title Is 5 hours of sleep enough?"),
    dict(slug="why-am-i-always-tired", eyebrow="ROTATING ROTAS", title="Why am I", em="always tired?",
         art=lambda: checklist([("sleep length", True), ("body clock", True), ("caffeine timing", True),
                                ("dark, quiet room", False), ("see your GP", False)]),
         alt="Checklist of causes of constant tiredness for shift workers: sleep length, body clock, caffeine timing, a dark quiet room and seeing your GP"),
    dict(slug="can-you-catch-up-on-sleep", eyebrow="ROTATING ROTAS", title="Can you", em="catch up on sleep?",
         art=lambda: bars([5, 5.5, 4.5, 6, 5, 9, 8.5], 7.5, list("MTWTFSS"), "7–8h a night"),
         alt="Bar chart of a week of short sleeps below the 7 to 8 hour line, followed by two long weekend lie-ins, illustrating sleep debt"),
    dict(slug="how-to-fix-sleep-schedule-after-nights", eyebrow="ROTATING ROTAS", title="Fix your sleep after", em="a block of nights",
         art=day_reset,
         alt="Row of night shift tiles with moons, an arrow tile, then day tiles with suns, showing the switch back to days after a block of nights"),
    dict(slug="continental-shift-pattern", eyebrow="ROTATING ROTAS", title="Continental shift pattern,", em="explained",
         art=lambda: rota(["DD..NNN.", "..DD..NN", "NN..DDD.", "..NN..DD"]),
         alt="Rota grid of a continental 2-2-3 shift pattern, with day shifts, night shifts and rest days rotating across four crews"),
    dict(slug="4-on-4-off-shift-pattern", eyebrow="4 ON 4 OFF", title="The 4 on 4 off", em="shift pattern",
         art=lambda: rota(["DDDD....", "....NNNN", "DDDD....", "....NNNN"], days="MTWTFSSM"),
         alt="Rota grid of a 4 on 4 off shift pattern: four day shifts, four rest days, four night shifts and four rest days"),
    dict(slug="shift-patterns-explained", eyebrow="ROTATING ROTAS", title="Shift patterns,", em="explained",
         art=lambda: rota(["DDDD....", "DD..NNN.", "DDNN....", "NNNNNNN."]),
         alt="Rota grid comparing common shift patterns, including 4 on 4 off, continental, rotating and permanent nights"),
    dict(slug="microsleep-driving-after-night-shift", eyebrow="DAYTIME SLEEP", title="Microsleep and", em="the drive home",
         art=road,
         alt="Road stretching towards a low morning sun with the label 5 seconds is about 130 metres, for the guide to microsleep on the drive home after a night shift"),
    dict(slug="military-sleep-method", eyebrow="DAYTIME SLEEP", title="The military", em="sleep method",
         art=lambda: stopwatch("2 min"),
         alt="Stopwatch with two minutes shaded in sage, for the guide to the two-minute military sleep method after a night shift"),
    dict(slug="how-long-does-caffeine-last", eyebrow="NIGHT SHIFT ENERGY", title="How long does", em="caffeine last?",
         art=lambda: decay("caffeine in your body", "half left at ~5h", "last cup 6h before bed"),
         alt="Curve of caffeine leaving the body, with about half still left around 5 hours after a drink, for the caffeine cut-off guide for night shifts"),
    dict(slug="what-to-eat-on-night-shift", eyebrow="NIGHT SHIFT ENERGY", title="What to eat on", em="a night shift",
         art=plate,
         alt="Plate divided into balanced portions with a knife and fork under a crescent moon, for the guide to what to eat on a night shift"),
    dict(slug="how-to-stay-awake-on-night-shift", eyebrow="NIGHT SHIFT ENERGY", title="How to stay awake", em="on a night shift",
         art=mug,
         alt="Steaming mug under a crescent moon, for the guide to staying awake on a night shift without wrecking your sleep"),
    dict(slug="night-shift-survival-guide", eyebrow="DAYTIME SLEEP", title="Working nights:", em="the survival guide",
         art=lambda: night_sky("40 years of nights"),
         alt="Crescent moon in a starry night sky with the words 40 years of nights, for the complete night shift survival guide"),
    dict(slug="how-much-deep-sleep-do-you-need", eyebrow="DAYTIME SLEEP", title="How much deep sleep", em="do you need?",
         art=hypnogram,
         alt="Sleep stage chart showing awake, REM, light and deep sleep, with most deep sleep in the first hours"),
    dict(slug="ideal-bedroom-temperature-for-sleep", eyebrow="DAYTIME SLEEP", title="The ideal bedroom", em="temperature for sleep",
         art=lambda: thermometer("16–18°C"),
         alt="Thermometer marked 16 to 18 degrees Celsius beside a warm sun, for the guide to the ideal bedroom temperature for sleep"),
    dict(slug="blackout-blinds-vs-curtains", eyebrow="DAYTIME SLEEP", title="Blackout blinds", em="vs curtains",
         art=lambda: two_way((window_blind(163), "blind"), (window_curtains(337), "curtains")),
         alt="Window with a dark blackout blind next to a window with curtains letting light leak at the top and sides"),
    dict(slug="how-to-sleep-during-the-day", eyebrow="DAYTIME SLEEP", title="How to sleep", em="during the day",
         art=bed_in_day,
         alt="Bed with a pillow and duvet and floating Zs under a bright daytime sun, for the complete guide to sleeping during the day"),
    dict(slug="white-noise-app-for-day-sleepers", eyebrow="NOISE DEFENCE", title="The best white noise app", em="for day sleepers",
         art=phone,
         alt="Phone showing a play button, a white noise wave and a volume slider, for the guide to free white noise apps for day sleepers"),
    dict(slug="noisy-neighbours-daytime-sleep", eyebrow="NOISE DEFENCE", title="Noisy neighbours when", em="you sleep in the day",
         art=neighbours,
         alt="Two terraced houses, one sending sound waves through the wall and one with a moon and Zs, for the guide to noisy neighbours and daytime sleep"),
    dict(slug="earplugs-for-sleeping", eyebrow="NOISE DEFENCE", title="Sleeping with", em="earplugs",
         art=earplugs,
         alt="Two foam earplugs with the words roll, insert, hold, for the complete guide to sleeping with earplugs"),
    dict(slug="fan-noise-for-sleeping", eyebrow="NOISE DEFENCE", title="Fan noise", em="for sleeping",
         art=fan,
         alt="Desk fan with three sage blades and moving air, for the guide to why night workers sleep with fan noise"),
    dict(slug="red-noise", eyebrow="NOISE COLOURS", title="Red noise,", em="explained",
         art=lambda: spectrum([1, .78, .6, .46, .36, .28, .22, .17, .13, .1, .08, .06], DEEP, "red = brown noise"),
         alt="Sound spectrum with tall bars at low pitch falling away at high pitch, showing that red noise is the same as brown noise"),
    dict(slug="green-noise", eyebrow="NOISE COLOURS", title="Green noise:", em="does it help?",
         art=lambda: spectrum([.2, .3, .45, .65, .85, 1, 1, .85, .65, .45, .3, .2], SAGE_MID, "green noise"),
         alt="Sound spectrum with the tallest bars in the middle frequencies, showing green noise centred on mid pitch"),
    dict(slug="rain-sounds-for-sleeping", eyebrow="NOISE DEFENCE", title="Rain sounds", em="for sleeping",
         art=rain,
         alt="Cloud with falling rain drops and the words steady, calming, for the guide to rain sounds for sleeping"),
    dict(slug="pink-noise-for-sleep", eyebrow="NOISE COLOURS", title="Pink noise", em="for sleep",
         art=lambda: spectrum([1, .86, .74, .66, .58, .52, .47, .42, .38, .35, .32, .3], SAGE, "pink noise"),
         alt="Sound spectrum with bars gently falling from low to high pitch, showing the balanced sound of pink noise"),
    dict(slug="brown-noise-for-sleep", eyebrow="NOISE COLOURS", title="Brown noise", em="for sleep",
         art=lambda: noise_rows([("white", 0, SAND, False), ("pink", 1.1, SAGE, False), ("brown", 2.2, DEEP, True)]),
         alt="Three sound waves compared: jagged white noise, softer pink noise and deep, rolling brown noise highlighted"),
    dict(slug="how-to-sleep-after-a-prison-night-shift", eyebrow="DAYTIME SLEEP", title="Sleep after a", em="prison night shift",
         art=cell_door,
         alt="Prison cell door with a barred window showing the moon and a set of keys, for the guide to sleeping after a prison night shift"),
    dict(slug="best-blackout-strategies-for-daytime-sleep", eyebrow="DAYTIME SLEEP", title="Blackout strategies,", em="ranked",
         art=lambda: ranked([("side-channel blinds", DEEP), ("door draught-excluder", SAGE_MID),
                             ("contoured sleep mask", SAND), ("curtains alone", SOFT)]),
         alt="Ranked list of blackout strategies for daytime sleep: side-channel blinds, a door draught-excluder, a contoured sleep mask, then curtains alone"),
    dict(slug="brown-noise-vs-white-noise-for-daytime-disturbances", eyebrow="NOISE DEFENCE", title="Brown noise vs", em="white noise",
         art=lambda: noise_rows([("white noise", 0, SAND, False), ("brown noise", 2.2, DEEP, True)]),
         alt="Two sound waves compared: jagged white noise above deep, rolling brown noise, for blocking daytime street noise"),
    dict(slug="sleyp-home", out="public/images/sleyp-home.png", eyebrow="SLEEP SOUNDS APP", title="Sleep against", em="the noise",
         footer="Sleep sounds and shift-work tools · getsleyp.com",
         art=mixer,
         alt="Sleyp sound mixer with sliders for brown noise, rain and fan and a 45 minute fade-out timer, beside the line Sleep against the noise"),
]


def font_face(family, path, style="normal", weight="400"):
    return (f"@font-face{{font-family:'{family}';src:url('file://{path}') format('woff2');"
            f"font-style:{style};font-weight:{weight};}}")


def html(c):
    f = os.path.join
    fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
    fonts = (
        font_face("Newsreader", f(fd, "newsreader-latin-400-normal.woff2"))
        + font_face("Newsreader", f(fd, "newsreader-latin-400-italic.woff2"), "italic")
        + font_face("Inter", f(fd, "inter-latin-wght-normal.woff2"), weight="100 900")
    )
    footer = c.get("footer", "Shift-work sleep guides · getsleyp.com")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{fonts}
html,body{{margin:0;width:1200px;height:630px;overflow:hidden;background:{CREAM};}}
.l{{position:absolute;left:0;top:0;width:700px;height:630px;}}
.logo{{position:absolute;left:72px;top:60px;display:flex;align-items:center;gap:14px;}}
.logo span{{font:700 33px 'Inter';color:{DEEP};letter-spacing:-0.01em;}}
.eb{{position:absolute;left:72px;top:193px;font:600 21px 'Inter';letter-spacing:0.13em;color:{SAND_INK};}}
h1{{position:absolute;left:72px;top:241px;width:600px;margin:0;font:400 71px/78px 'Newsreader';color:{DEEP};letter-spacing:-0.01em;}}
h1 em{{color:{SAGE};}}
.rule{{position:absolute;left:72px;top:524px;width:64px;height:5px;border-radius:3px;background:{SAND};}}
.ft{{position:absolute;left:72px;top:548px;font:500 20px 'Inter';color:{MUTED};}}
svg.r{{position:absolute;left:700px;top:0;}}
</style></head><body>
<div class="l">
 <div class="logo"><svg width="48" height="38" viewBox="0 0 120 96" fill="none" stroke="{SAGE}" stroke-width="9" stroke-linecap="round">
  <path d="M 4,14 C 22,25 42,25 60,15 C 78,5 98,5 116,11"/><path d="M 4,48 C 22,59 42,59 60,49 C 78,39 98,39 116,45"/>
  <path d="M 4,82 C 22,93 42,93 60,83 C 78,73 98,73 116,79"/></svg><span>Sleyp</span></div>
 <div class="eb">{c['eyebrow']}</div>
 <h1>{c['title']} <em>{c['em']}</em></h1>
 <div class="rule"></div><div class="ft">{footer}</div>
</div>
<svg class="r" width="500" height="630" viewBox="0 0 500 630"><rect width="500" height="630" fill="{SOFT}"/>{c['art']()}</svg>
</body></html>"""


def render(c, tmp):
    out = os.path.join(ROOT, c.get("out", f"public/images/resources/{c['slug']}.png"))
    page = os.path.join(tmp, c["slug"] + ".html")
    with open(page, "w") as fh:
        fh.write(html(c))
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", "--window-size=1200,630",
                    "--virtual-time-budget=3000", f"--screenshot={out}", "file://" + page],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


if __name__ == "__main__":
    only = set(sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        for c in COVERS:
            if only and c["slug"] not in only:
                continue
            print(render(c, tmp))
