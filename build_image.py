#!/usr/bin/env python3
"""Build entry.png for make.fun news-image-20261126.

Draws a 1024x1024 newspaper-style summary of Thursday 26 November 2026
world news with Pillow only. Deterministic: same input always yields the
same PNG bytes (no timestamps, no randomness, fixed font paths).
"""
import hashlib
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024
MARGIN = 28
GUT = 20
COLW = (W - 2 * MARGIN - GUT) // 2          # 474
TEXTW = COLW - 28                            # 446, max text width in panels/lists

# Palette
PAPER = (247, 243, 234)
INK = (20, 28, 38)
NAVY = (18, 36, 62)
NAVY2 = (30, 58, 95)
RED = (178, 34, 34)
GOLD = (198, 148, 32)
TEAL = (14, 110, 110)
GREY = (90, 96, 104)
LINE = (200, 192, 176)
WHITE = (255, 255, 255)
PANEL_BG = (255, 255, 255)
WIRE_BG = (232, 238, 245)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_TITLE = font("DejaVuSans-Bold.ttf", 44)
F_KICK = font("DejaVuSans-Bold.ttf", 15)
F_HEAD = font("DejaVuSans-Bold.ttf", 26)
F_SUB = font("DejaVuSans.ttf", 16)
F_MORE_B = font("DejaVuSans-Bold.ttf", 14)
F_MORE = font("DejaVuSans.ttf", 14)
F_WIRE_B = font("DejaVuSans-Bold.ttf", 13)
F_WIRE = font("DejaVuSans.ttf", 13)
F_SEC = font("DejaVuSans-Bold.ttf", 17)
F_FOOT_B = font("DejaVuSans-Bold.ttf", 16)
F_FOOT = font("DejaVuSans.ttf", 13)
F_TICK = font("DejaVuSans.ttf", 14)
F_TAG = font("DejaVuSans-Bold.ttf", 13)


def wrap_plain(text, fnt, max_w):
    """Greedy word wrap; asserts every line fits max_w."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            assert cur, "single word wider than max width: %r" % word
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    for line in lines:
        assert fnt.getlength(line) <= max_w, "line too wide: %r" % line
    return lines


def wrap_rich(lead, rest, max_w):
    """Wrap 'LEAD rest' where the lead is bold; measure each word with its
    own font so the bold lead never overflows. Returns list of
    [(text, font), ...] segments per line."""
    words = [(lead, F_MORE_B)] + [(w, F_MORE) for w in rest.split(" ")]
    lines, cur, cur_w = [], [], 0.0
    for text, fnt in words:
        w = fnt.getlength(text)
        space = F_MORE.getlength(" ") if cur else 0.0
        if cur and cur_w + space + w > max_w:
            lines.append(cur)
            cur, cur_w = [(text, fnt)], w
        else:
            cur.append((text, fnt))
            cur_w += space + w
    if cur:
        lines.append(cur)
    for line in lines:
        total = sum(f.getlength(t) for t, f in line)
        total += F_MORE.getlength(" ") * (len(line) - 1)
        assert total <= max_w, "rich line too wide: %r" % (line,)
    return lines


def draw_wrapped(d, x, y, lines, fnt, fill, leading):
    for i, line in enumerate(lines):
        d.text((x, y + i * leading), line, font=fnt, fill=fill)
    return y + len(lines) * leading


def draw_rich_lines(d, x, y, lines, leading):
    for i, line in enumerate(lines):
        cx = x
        for j, (text, fnt) in enumerate(line):
            d.text((cx, y + i * leading), text, font=fnt, fill=INK)
            cx += fnt.getlength(text)
            if j < len(line) - 1:
                cx += F_MORE.getlength(" ")
    return y + len(lines) * leading


PANELS = [
    ("TRADE", RED, "US unveils new tariffs on 14 partners",
     ["China, Japan and the EU among those named,",
      "as markets rattle and Asian shares bounce back."],
     "BBC and Reuters report the plan on Thursday."),
    ("GAZA", NAVY2, "Nine killed in Gaza strikes overnight",
     ["Medics say a Hamas-appointed deputy minister",
      "and his wife are among the dead."],
     "Third straight night of strikes despite ceasefire."),
    ("ENERGY", TEAL, "Two tankers hit mines near Hormuz",
     ["Iran's Guards say the tankers exploded after",
      "striking sea mines off Oman's Khasab port."],
     "Brent crude holds near $95 as supply fears rise."),
    ("EUROPE", GOLD, "EU leaders clash over \u20ac45bn Ukraine loan",
     ["Brussels summit also wrestles with a \u20ac1.6tn",
      "seven-year budget for 2028 to 2034."],
     "Loan repaid only when Russia pays reparations."),
]

MORE = [
    ("UKRAINE", "Trump and NATO chief Rutte urge Russia not to widen the war; Kremlin blames Kyiv."),
    ("AIR WAR", "Ukraine says it damaged five Russian jets at Savasleyka; Russia hits Kyiv mall, seven hurt."),
    ("BLACK SEA", "Russia hits two grain ships near Odesa carrying 100,000+ tonnes of grain."),
    ("EGYPT", "Fuel tanker crash fire near Cairo kills at least 31 and injures 21."),
    ("INDONESIA", "Flood at an illegal gold mine in West Java kills 13 miners."),
    ("THAILAND", "Bangkok refinery blast injures seven, four critically."),
    ("NEW YORK", "Nor'easter postpones the 100th Macy's parade to Saturday, a first in 100 years."),
    ("SPACE", "US regulator clears SpaceX to launch up to a million satellites for orbital data centres."),
    ("MARKETS", "Nvidia falls 3.9% as S&P puts its rating on downgrade watch."),
    ("UK-EU", "New treaty carries a 10-year termination clause, BBC understands."),
    ("KOREA", "North Korea expels Swiss envoy, giving 48 hours to leave, in a sanctions row."),
    ("MYANMAR", "Myanmar refuses to comply with parts of an ICJ genocide ruling."),
    ("DEFENCE", "UK signs \u00a38bn deal to keep nuclear submarines 'warfighting ready'."),
    ("AVIATION", "FedEx plane overshoots Miami runway; flights briefly suspended."),
    ("AFRICA", "DR Congo demands answers over a Ugandan general's threats."),
    ("RUSSIA", "Court arrests deputy aerospace forces commander Grekhov."),
    ("ALLIANCE", "Pakistan, Saudi Arabia and Turkey to meet in Islamabad on a defence pact, Nov 27-28."),
    ("CHANNEL", "German boat dealer suspected of supplying migrant smuggling gangs, BBC finds."),
    ("TECH", "Trump's accounts traded Nvidia shares 44 times this year, records show."),
    ("MUSIC", "Duran Duran guitarist Andy Taylor dies aged 65."),
]

WIRE = [
    ("00:07 UTC", "SpaceX wins FCC approval for a million satellites."),
    ("07:40 UTC", "UK-EU treaty text carries a 10-year exit clause."),
    ("12:10 UTC", "US announces new tariffs on a host of countries."),
    ("15:24 UTC", "DR Congo seeks answers over Ugandan general."),
]

TICKER = ("In one line: tariffs, Gaza strikes, Hormuz mines and an EU budget "
          "fight defined a tense Thursday around the world.")


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- Header band ----
    d.rectangle([0, 0, W, 112], fill=NAVY)
    d.rectangle([0, 112, W, 116], fill=GOLD)
    d.text((MARGIN, 12), "THE WORLD IN ONE IMAGE", font=F_KICK, fill=GOLD)
    d.text((MARGIN, 34), "THURSDAY 26 NOVEMBER 2026", font=F_TITLE, fill=WHITE)
    d.text((MARGIN, 88), "World news, verified from Reuters, BBC News and the Associated Press",
           font=F_FOOT, fill=(205, 214, 226))

    # ---- 4 main panels, 2 x 2 ----
    px0, py0 = MARGIN, 128
    ph, pw = 168, COLW
    for i, (tag, colour, head, subs, note) in enumerate(PANELS):
        x = px0 + (i % 2) * (pw + GUT)
        y = py0 + (i // 2) * (ph + 12)
        d.rectangle([x, y, x + pw, y + ph], fill=PANEL_BG, outline=LINE, width=2)
        d.rectangle([x, y, x + pw, y + 30], fill=colour)
        d.text((x + 12, y + 7), tag, font=F_TAG, fill=WHITE)
        hy = y + 40
        hlines = wrap_plain(head, F_HEAD, TEXTW)
        assert len(hlines) <= 2, "headline wraps to >2 lines: %r" % head
        hy = draw_wrapped(d, x + 12, hy, hlines, F_HEAD, INK, 31)
        sy = hy + 6
        for sub in subs:
            slines = wrap_plain(sub, F_SUB, TEXTW)
            assert len(slines) <= 1, "sub wraps: %r" % sub
            sy = draw_wrapped(d, x + 12, sy, slines, F_SUB, INK, 20)
        nlines = wrap_plain(note, F_SUB, TEXTW)
        assert len(nlines) <= 1, "note wraps: %r" % note
        draw_wrapped(d, x + 12, y + ph - 24, nlines, F_SUB, GREY, 20)

    # ---- More from 26 November ----
    my = py0 + 2 * ph + 12 + 14   # 492
    d.text((MARGIN, my), "MORE FROM 26 NOVEMBER", font=F_SEC, fill=NAVY)
    d.line([MARGIN, my + 24, W - MARGIN, my + 24], fill=NAVY, width=2)
    ly = my + 32
    row_h = 31
    left = MORE[:10]
    right = MORE[10:]
    for col_i, col in enumerate((left, right)):
        x = MARGIN + col_i * (COLW + GUT)
        for r, (lead, rest) in enumerate(col):
            y = ly + r * row_h
            lines = wrap_rich(lead + " \u2014", rest, TEXTW)
            assert len(lines) <= 2, "one-liner wraps to >2 lines: %r" % lead
            draw_rich_lines(d, x + 2, y, lines, 15)

    # ---- UTC wire strip ----
    wy = ly + 10 * row_h + 8       # ~839
    d.text((MARGIN, wy), "THE DAY IN UTC", font=F_SEC, fill=NAVY)
    d.line([MARGIN, wy + 24, W - MARGIN, wy + 24], fill=NAVY, width=2)
    sy = wy + 32
    sh = 62
    ww = (W - 2 * MARGIN - 3 * 12) // 4
    for i, (t, text) in enumerate(WIRE):
        x = MARGIN + i * (ww + 12)
        d.rectangle([x, sy, x + ww, sy + sh], fill=WIRE_BG, outline=LINE, width=1)
        d.text((x + 8, sy + 5), t, font=F_WIRE_B, fill=RED)
        wlines = wrap_plain(text, F_WIRE, ww - 16)
        assert len(wlines) <= 3, "wire item wraps to >3 lines: %r" % text
        draw_wrapped(d, x + 8, sy + 24, wlines, F_WIRE, INK, 15)

    # ---- Footer ----
    fy = sy + sh + 14
    d.line([MARGIN, fy, W - MARGIN, fy], fill=NAVY, width=2)
    d.text((MARGIN, fy + 8), "DATE CHECK: Thursday, 26 November 2026",
           font=F_FOOT_B, fill=NAVY)
    d.text((MARGIN, fy + 30),
           "Sources: Reuters, BBC News, Associated Press. Claims are attributed, not confirmed.",
           font=F_FOOT, fill=GREY)
    tlines = wrap_plain(TICKER, F_TICK, W - 2 * MARGIN)
    assert len(tlines) <= 3, "ticker wraps to >3 lines"
    draw_wrapped(d, MARGIN, fy + 50, tlines, F_TICK, INK, 18)

    img.save(OUT, format="PNG", optimize=True)
    # Self-check: the file we just wrote must be a 1024x1024 PNG, and its
    # hash is printed so a later run can prove determinism byte for byte.
    with Image.open(OUT) as check:
        assert check.size == (W, H), "entry.png is not 1024x1024: %r" % (check.size,)
        assert check.format == "PNG", "entry.png is not PNG: %r" % (check.format,)
    h = hashlib.sha256()
    with open(OUT, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    print("sha256", h.hexdigest())
    return OUT


if __name__ == "__main__":
    path = build()
    print("wrote", path, os.path.getsize(path), "bytes")
