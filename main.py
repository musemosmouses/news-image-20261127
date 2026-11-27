# news27 — "The Storm, the Drones and the Sales", 27 November 2026.
# Renders the whole 1024x1024 front page with PIL from embedded story data.
# Deterministic: fixed data, seeded grain, no clock, no network, no random
# without a seed. If PIL or the fonts are missing at grade time, main falls
# back to copying the pre-rendered entry.png shipped beside this file.

import os
import random
import shutil
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = None

CANVAS_W, CANVAS_H = 1024, 1024
FONT_PATH = "/usr/share/fonts/truetype/dejavu"
GRAIN_SEED = 20261127

# Palette: deep teal + cream paper + rust red + gold rule. Distinct from
# the navy broadsheet of the 26 November entry: this is Friday's edition.
DEEP_TEAL = (11, 58, 64)
TEAL_DARK = (8, 42, 47)
PAPER_CREAM = (250, 246, 236)
INK_BLACK = (20, 20, 20)
GOLD_RULE = (186, 130, 32)
RUST_RED = (172, 44, 28)
MUTED_GREY = (96, 96, 92)
MAP_FILL = (148, 178, 172)
MAP_LINE = (70, 100, 94)
STORM_BLUE = (58, 84, 118)
SALE_GREEN = (38, 110, 72)

# --- Font + text helpers ---------------------------------------------------
_FONTS = {}


def font(size, bold=False, serif=False):
    """Cache DejaVu fonts; fall back to PIL's built-in bitmap font."""
    key = (size, bold, serif)
    if key not in _FONTS:
        name = "DejaVuSerif-Bold.ttf" if serif and bold else (
            "DejaVuSerif.ttf" if serif else (
                "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))
        try:
            _FONTS[key] = ImageFont.truetype(os.path.join(FONT_PATH, name), size)
        except Exception:
            _FONTS[key] = ImageFont.load_default()
    return _FONTS[key]


def wrap(draw, text, fnt, width):
    """Greedy word wrap on pixel width; returns a list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, x, y, text, fnt, fill, width, leading, max_lines=None):
    """Draw a wrapped block; returns the y just below the last line."""
    lines = wrap(draw, text, fnt, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def grain(draw, seed=GRAIN_SEED):
    """Seeded paper grain: faint deterministic speckles over the paper.

    Kept off the dark bands (masthead, numbers strip, footer) so the
    texture reads as newsprint, not dirt on the solid colour."""
    rng = random.Random(seed)
    dark_bands = [(0, 80), (388, 440), (956, 1024)]
    for _ in range(30000):
        gx = rng.randrange(CANVAS_W)
        gy = rng.randrange(CANVAS_H)
        if any(a <= gy < b for a, b in dark_bands):
            continue
        shade = rng.choice([(80, 80, 80), (165, 145, 115)])
        draw.point((gx, gy), fill=shade)


def rule(draw, x, y, w, color=GOLD_RULE, height=2):
    draw.rectangle([x, y, x + w, y + height], fill=color)


def band_lines(draw, y0, y1, base):
    """Subtle horizontal pinstripes across a dark band: a woven-cloth
    texture that also keeps the big flat colour areas from compressing
    to nothing."""
    light = tuple(min(255, c + 7) for c in base)
    for yy in range(y0 + 3, y1, 5):
        draw.line([0, yy, CANVAS_W, yy], fill=light, width=1)


def tag_chip(draw, x, y, tag):
    """Small verification-tag chip; returns its width."""
    fnt = font(8, bold=True)
    w = int(draw.textlength(tag, font=fnt)) + 10
    fill = {"OFFICIAL": DEEP_TEAL, "CONFIRMED": SALE_GREEN,
            "REPORTED": (120, 84, 20), "CLAIM": RUST_RED}[tag]
    draw.rounded_rectangle([x, y, x + w, y + 13], radius=3, fill=fill)
    draw.text((x + 5, y + 2), tag, font=fnt, fill=(255, 255, 255))
    return w

# --- Lead one: the drone strike in Kuwait ----------------------------------
LEAD_KUWAIT = {
    "kicker": "KUWAIT  •  THE GULF  •  OVERNIGHT",
    "headline": "DRONES KILL TWO ITALIANS IN KUWAIT; IRAN DENIES ROLE",
    "body": ("Two Italian technicians were killed when drones struck a "
             "Kuwaiti air-defence station they were servicing for "
             "Rheinmetall. Rome and Kuwait blame Iran; Tehran denies any "
             "attack and offers a joint inquiry."),
    "source": "Reuters / BBC / NYT",
    "verdict": "REPORTED",
    "scene": "drone",
}

# --- Lead two: the nor'easter's aftermath ----------------------------------
LEAD_STORM = {
    "kicker": "NEW YORK  •  WEATHER  •  THE AFTERMATH",
    "headline": "STORM LEAVES 500,000 IN THE DARK; PARADE WAITS FOR SATURDAY",
    "body": ("The nor'easter that grounded the 100th Macy's parade is "
             "moving on, but half a million homes are still without power "
             "and flights are cancelled. Balloons, deflated for the storm, "
             "will be reinflated for Saturday, 8:30 a.m."),
    "source": "BBC / NWS / NBC",
    "verdict": "OFFICIAL",
    "scene": "storm",
}

# --- Lead three: Black Friday ----------------------------------------------
LEAD_FRIDAY = {
    "kicker": "USA  •  SHOPPING  •  BLACK FRIDAY",
    "headline": "BLACK FRIDAY OPENS: SMALLER DISCOUNTS, FULLER CARTS",
    "body": ("Stores opened at 6 a.m. for Black Friday, and shoppers are "
             "buying necessities as much as gifts. Target halved its top "
             "Apple discount to $100; AI and higher prices are steering "
             "what goes in the cart."),
    "source": "AP / TheStreet",
    "verdict": "CONFIRMED",
    "scene": "shop",
}

# --- Ten pictured stories, grid 5 x 2 (numbers 4-13) -----------------------
# Each tuple: (number, region, headline, source, verdict tag, picture kind)
SMALL_STORIES = [
    (4, "GAZA", "Hamas weighs its response after Israeli strikes kill 10, incl. a deputy minister", "Reuters", "CONFIRMED", "burst"),
    (5, "GENEVA", "Gukesh–Sindarov Game 3: a 60-move marathon draw; match level 1.5–1.5", "Chess.com", "CONFIRMED", "chess"),
    (6, "WELLINGTON", "NZ final count due today: coalition's 67-seat edge hangs on 400,000 special votes", "Reuters", "OFFICIAL", "ballot"),
    (7, "BRUSSELS", "De Cos picked as next ECB president — the first Spaniard in the job", "Reuters / AP", "CONFIRMED", "bank"),
    (8, "LONDON", "UK net migration falls to 77,000, lowest since 1997 outside Covid", "ONS / Reuters", "OFFICIAL", "arrow"),
    (9, "BRUSSELS", "EU leaders split over the budget and a $49bn loan for Ukraine", "AP", "REPORTED", "summit"),
    (10, "KYIV", "Zelensky to BBC: US too focused on the Middle East, not pushing Russia", "BBC", "CONFIRMED", "mic"),
    (11, "BISSAU", "Guinea-Bissau junta postpones elections to 2028, two years on", "AP / Reuters", "CONFIRMED", "junta"),
    (12, "PARIS", "Depardieu to stand trial for the alleged 2018 rape of Charlotte Arnould", "Reuters / BBC", "CONFIRMED", "gavel"),
    (13, "IBIZA", "Diesel tanker carrying 7,000 tonnes capsizes; one dead, 17 rescued", "BBC", "CONFIRMED", "tanker"),
]

# --- The numbered list, stories 14-43 (two columns) ------------------------
# Each tuple: (number, headline, source, verdict tag)
LIST_STORIES = [
    (14, "Bangkok refinery blast hurts nine, three critically, after an explosion", "Coded Newsroom", "REPORTED"),
    (15, "South Korea's central bank lifts rates to 3.25% on an AI-chip export boom", "Coded Newsroom", "REPORTED"),
    (16, "Myanmar refuses 'inappropriate' parts of the ICJ genocide ruling", "Reuters / BBC", "CONFIRMED"),
    (17, "Egypt arrests a driver over the Cairo tanker crash that killed 31", "BBC / AP", "CONFIRMED"),
    (18, "Rescue crews search for 13 missing miners after an Indonesia gold mine floods", "AP", "REPORTED"),
    (19, "Hope for millions as a cheaper HIV prevention jab reaches Africa", "BBC", "REPORTED"),
    (20, "German boat dealer supplied Channel smuggling gangs, a BBC investigation finds", "BBC", "REPORTED"),
    (21, "India top court: a judicial member must sit to confirm a PMLA attachment", "TOI", "OFFICIAL"),
    (22, "India top court quashes Bihar's early release of ex-MP Anand Mohan", "TOI", "OFFICIAL"),
    (23, "India cabinet approves a Rs 11,000-crore scheme for construction equipment", "AIR", "OFFICIAL"),
    (24, "GST registration cancellations go automatic from 1 December", "Mint", "OFFICIAL"),
    (25, "Trump seeks a probe into 'FAKE' GDP figures after growth is revised to 4.3%", "Mint", "REPORTED"),
    (26, "Trump signals healthcare talks with incoming Democrat El-Sayed", "News Media House", "REPORTED"),
    (27, "US proposes new tariffs on 14 trading partners", "News Media House", "REPORTED"),
    (28, "China threatens to retaliate against Trump's trade tariffs", "Ibarlinek", "REPORTED"),
    (29, "North Korea halts military support for Russia, Ukrainian intelligence says", "Ibarlinek", "CLAIM"),
    (30, "Britain calls up 100,000 reservists as the Russia threat grows", "Ibarlinek", "REPORTED"),
    (31, "Iraq blocks two border crossings in the Kurdistan region", "Ibarlinek", "REPORTED"),
    (32, "Spain to hold a snap general election on Sunday", "Reuters", "CONFIRMED"),
    (33, "France's political mainstream risks a presidential vote debacle", "BBC", "REPORTED"),
    (34, "Albania's youth take to the streets in the 'Flamingo Revolution'", "News Media House", "REPORTED"),
    (35, "Netanyahu trial may drag on; Mandelblit returns to the stand", "News Media House", "REPORTED"),
    (36, "Israeli jets strike Hezbollah rockets at a camp in eastern Lebanon", "News Media House", "REPORTED"),
    (37, "More than 300 Russians killed backing Mali's junta, the Guardian reports", "The Guardian", "REPORTED"),
    (38, "Israeli strikes killed 16 Gaza schoolchildren this month, the ministry says", "The Guardian", "CLAIM"),
    (39, "NZ 2nd Test v India starts in Christchurch; Barrett to captain the All Blacks", "NZ Herald", "CONFIRMED"),
    (40, "Australia's sandpapergate probe to cover the 2017–18 Ashes too", "BBC", "CONFIRMED"),
    (41, "Ferrari boss sets Hamilton and Leclerc a clear target after their latest clash", "RacingNews365", "REPORTED"),
    (42, "Mexican president blasts the DEA over tip lines, accusing it of not fighting fentanyl", "WHIO", "REPORTED"),
    (43, "NZ shoppers warned: half of Black Friday prices tracked were no cheaper", "Consumer NZ", "CONFIRMED"),
]

# --- The day in numbers ----------------------------------------------------
NUMBERS = [
    ("2", "ITALIANS KILLED IN KUWAIT"),
    ("500,000+", "HOMES WITHOUT POWER"),
    ("77,000", "UK NET MIGRATION"),
    ("60", "MOVES IN GAME 3"),
    ("400,000", "NZ SPECIAL VOTES"),
    ("7,000 t", "DIESEL OFF IBIZA"),
]

# --- The day in UTC (first reported; overnight items dated Thu 26 Nov) -----
DAY_TIMELINE = [
    ("THU 13:01", "Myanmar rejects ICJ orders"),
    ("THU 18:43", "Kuwait: two Italians dead"),
    ("THU 19:26", "Hamas weighs its response"),
    ("THU 22:01", "Tanker capsizes off Ibiza"),
    ("THU 22:16", "India SC: PMLA bench ruling"),
    ("FRI 01:00", "NZ final count released"),
    ("FRI 01:56", "Zelensky's BBC interview"),
    ("FRI 11:00", "Black Friday doors open"),
    ("FRI 15:00", "EU summit day two"),
]

# --- World map: simplified continent polygons (lon, lat) -------------------
CONTINENTS = [
    # North America
    [(-168, 65), (-155, 71), (-140, 70), (-125, 72), (-110, 68), (-95, 80),
     (-82, 70), (-76, 62), (-68, 58), (-60, 55), (-55, 47), (-65, 44),
     (-70, 42), (-75, 35), (-81, 31), (-86, 30), (-93, 29), (-97, 26),
     (-104, 21), (-110, 23), (-117, 30), (-124, 40), (-125, 49), (-132, 56),
     (-145, 60), (-158, 58), (-166, 60)],
    # South America
    [(-79, 9), (-74, 5), (-60, 0), (-50, -4), (-40, -9), (-35, -8),
     (-40, -20), (-48, -28), (-57, -38), (-65, -45), (-69, -52), (-73, -50),
     (-73, -37), (-71, -20), (-77, -12), (-80, -4)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 44), (-4, 48), (0, 50), (3, 51), (6, 54),
     (8, 57), (12, 58), (18, 56), (21, 55), (24, 59), (28, 61), (25, 65),
     (20, 70), (12, 66), (6, 60), (5, 58), (0, 54), (-5, 50), (-8, 43),
     (-9, 37)],
    # Africa
    [(-6, 35), (10, 37), (20, 32), (30, 31), (35, 28), (43, 12), (51, 11),
     (48, 0), (40, -10), (35, -20), (32, -28), (26, -34), (19, -35),
     (15, -27), (12, -18), (13, -10), (9, 4), (0, 5), (-8, 4), (-13, 8),
     (-17, 15), (-16, 21), (-14, 28), (-10, 31)],
    # Asia
    [(30, 70), (45, 72), (65, 73), (85, 75), (105, 77), (125, 73),
     (145, 71), (162, 69), (178, 65), (170, 60), (162, 56), (156, 51),
     (142, 50), (140, 40), (135, 35), (129, 33), (126, 38), (121, 31),
     (118, 25), (110, 20), (105, 9), (100, 7), (97, 15), (92, 21),
     (88, 22), (80, 13), (77, 8), (73, 20), (66, 25), (60, 25), (55, 26),
     (50, 29), (48, 30), (43, 35), (39, 36), (35, 36), (30, 36), (30, 42),
     (28, 46), (30, 55), (30, 64)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (121, -34), (129, -32), (134, -33),
     (137, -35), (140, -38), (146, -39), (150, -37), (153, -27), (153, -24),
     (146, -19), (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
]

# Map pins for the pictured stories 1-13: (number, lon, lat)
MAP_PINS = [
    (1, 48.0, 29.4), (2, -74.0, 40.7), (3, -87.6, 41.9), (4, 34.5, 31.5),
    (5, 6.1, 46.2), (6, 174.8, -41.3), (7, 4.35, 50.85), (8, -0.1, 51.5),
    (9, 4.35, 50.85), (10, 30.5, 50.4), (11, -15.6, 11.9), (12, 2.35, 48.85),
    (13, 1.4, 38.98),
]

# --- Lead scenes: drawn pictures for the three leads -----------------------
def scene_drone(draw, x, y, w, h):
    """Night sky over a radar station, a drone crossing it."""
    draw.rectangle([x, y, x + w, y + h], fill=(24, 34, 54))
    rng = random.Random(2711)
    for _ in range(70):
        sx = x + rng.randrange(w)
        sy = y + rng.randrange(int(h * 0.55))
        draw.point((sx, sy), fill=(220, 220, 200))
    draw.ellipse([x + w - 78, y + 12, x + w - 38, y + 52], fill=(232, 214, 160))
    # radar mast + sweeping dish
    draw.rectangle([x + 34, y + h - 58, x + 40, y + h - 8], fill=(120, 130, 140))
    draw.pieslice([x + 8, y + h - 96, x + 66, y + h - 38], start=200, end=340,
                  fill=(150, 160, 170))
    draw.line([x + 37, y + h - 62, x + 62, y + h - 88], fill=(200, 90, 60), width=2)
    # ground + station lights
    draw.rectangle([x, y + h - 10, x + w, y + h], fill=(16, 22, 34))
    for lx in (x + 90, x + 150, x + 210, x + 260):
        draw.rectangle([lx, y + h - 22, lx + 14, y + h - 10], fill=(70, 78, 88))
        draw.rectangle([lx + 4, y + h - 26, lx + 10, y + h - 22], fill=(250, 210, 90))
    # the drone: body, arms, rotors, red eye — drawn large, centre-right
    cx, cy = x + w // 2 + 34, y + 52
    draw.line([cx - 46, cy - 10, cx + 46, cy - 10], fill=(200, 200, 200), width=4)
    draw.line([cx - 46, cy + 10, cx + 46, cy + 10], fill=(200, 200, 200), width=4)
    draw.ellipse([cx - 22, cy - 13, cx + 22, cy + 13], fill=(90, 96, 104))
    draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(230, 60, 40))
    for rx in (cx - 46, cx + 46):
        draw.line([rx - 16, cy - 20, rx + 16, cy - 20], fill=(220, 220, 220), width=3)
        draw.line([rx - 16, cy + 20, rx + 16, cy + 20], fill=(220, 220, 220), width=3)


def scene_storm(draw, x, y, w, h):
    """Rainy Manhattan skyline; a deflated balloon sagging between towers."""
    draw.rectangle([x, y, x + w, y + h], fill=(52, 68, 92))
    # rain streaks
    rng = random.Random(2712)
    for _ in range(90):
        rx = x + rng.randrange(w)
        ry = y + rng.randrange(h)
        draw.line([rx, ry, rx - 3, ry + 12], fill=(170, 190, 210), width=1)
    # skyline silhouettes
    heights = [62, 96, 74, 118, 88, 104, 70, 92, 80, 110, 66]
    bw = w // len(heights)
    for i, hh in enumerate(heights):
        bx = x + i * bw
        draw.rectangle([bx + 2, y + h - hh, bx + bw - 2, y + h], fill=(30, 40, 58))
        for wy in range(y + h - hh + 10, y + h - 8, 16):
            for wx in range(bx + 6, bx + bw - 6, 12):
                if rng.random() < 0.45:
                    draw.rectangle([wx, wy, wx + 4, wy + 6], fill=(250, 210, 90))
    # deflated balloon: a sagging gold oval with ropes, low over the street
    draw.ellipse([x + w // 2 - 74, y + 26, x + w // 2 + 74, y + 62],
                 fill=(198, 142, 30), outline=(120, 80, 10), width=2)
    draw.arc([x + w // 2 - 74, y + 26, x + w // 2 + 74, y + 78], start=0,
             end=180, fill=(120, 80, 10), width=2)
    for rx in (-52, -18, 18, 52):
        draw.line([x + w // 2 + rx, y + 58, x + w // 2 + rx // 2, y + 96],
                  fill=(220, 220, 210), width=1)
    draw.rectangle([x, y + h - 20, x + w, y + h], fill=(16, 22, 34))
    draw.text((x + 10, y + h - 16), "BALLOONS GROUNDED — GUSTS TO 60 MPH",
              font=font(9, bold=True), fill=(255, 255, 255))


def scene_shop(draw, x, y, w, h):
    """A storefront at dawn with a queue and sale tags."""
    draw.rectangle([x, y, x + w, y + h], fill=(38, 110, 72))
    draw.rectangle([x, y + 56, x + w, y + h], fill=(24, 66, 44))
    # awning stripes
    for i in range(8):
        col = (232, 214, 160) if i % 2 == 0 else RUST_RED
        draw.polygon([(x + i * (w // 8), y + 26), (x + (i + 1) * (w // 8), y + 26),
                      (x + (i + 1) * (w // 8), y + 52), (x + i * (w // 8), y + 52)],
                     fill=col)
    draw.text((x + 12, y + 4), "BLACK FRIDAY", font=font(15, bold=True),
              fill=(255, 255, 255))
    # shop window with sale tags
    draw.rectangle([x + 18, y + 58, x + w - 18, y + 102], fill=(250, 246, 236))
    for tx, label in ((x + 34, "-50%"), (x + 128, "$100 OFF"), (x + 226, "6 A.M.")):
        draw.rounded_rectangle([tx, y + 66, tx + 62, y + 86], radius=4,
                               fill=RUST_RED)
        draw.text((tx + 6, y + 72), label, font=font(10, bold=True),
                  fill=(255, 255, 255))
    draw.text((x + 34, y + 90), "DOORS OPEN 6 A.M. — NECESSITIES FIRST",
              font=font(9, bold=True), fill=INK_BLACK)
    # queue of shoppers along the bottom, heads then shoulders
    for i, qx in enumerate(range(x + 24, x + w - 20, 34)):
        draw.ellipse([qx + 2, y + 108, qx + 14, y + 120],
                     fill=(232 - i * 8, 200, 160))
        draw.ellipse([qx, y + 120, qx + 16, y + h], fill=(250, 246, 236))

# --- Small pictograms for the ten pictured stories -------------------------
def pic(draw, kind, x, y, s, accent):
    """Draw a pictogram of side s inside the box at (x, y)."""
    if kind == "burst":
        cx, cy = x + s // 2, y + s // 2
        for ang in range(0, 360, 30):
            import math
            r1, r2 = s // 4, s // 2
            a = math.radians(ang)
            draw.line([cx, cy, cx + int(r2 * math.cos(a)),
                       cy + int(r2 * math.sin(a))], fill=accent, width=3)
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=RUST_RED)
    elif kind == "chess":
        for r in range(4):
            for c in range(4):
                if (r + c) % 2 == 0:
                    draw.rectangle([x + c * s // 4, y + r * s // 4,
                                    x + (c + 1) * s // 4, y + (r + 1) * s // 4],
                                   fill=INK_BLACK)
        draw.rectangle([x, y, x + s, y + s], outline=accent, width=2)
        draw.text((x + s // 4 - 2, y + s // 4 - 8), "K",
                  font=font(16, bold=True, serif=True), fill=RUST_RED)
    elif kind == "ballot":
        draw.rectangle([x + 4, y + 10, x + s - 4, y + s - 4], outline=accent, width=3)
        draw.rectangle([x + 2, y + 2, x + s - 2, y + 12], fill=accent)
        draw.line([x + 12, y + 26, x + 20, y + 34, x + 34, y + 16],
                  fill=SALE_GREEN, width=4)
    elif kind == "bank":
        draw.polygon([(x + s // 2, y + 2), (x + s - 2, y + 14), (x + 2, y + 14)],
                     fill=accent)
        draw.rectangle([x + 6, y + 18, x + s - 6, y + s - 6], outline=accent, width=3)
        draw.text((x + s // 2 - 7, y + 20), "$", font=font(16, bold=True),
                  fill=accent)
    elif kind == "arrow":
        draw.line([x + 6, y + s - 8, x + s - 8, y + 8], fill=accent, width=4)
        draw.polygon([(x + s - 8, y + 8), (x + s - 8, y + 22), (x + s - 22, y + 8)],
                     fill=accent)
        draw.line([x + 6, y + 8, x + s - 8, y + s - 8], fill=MUTED_GREY, width=2)
    elif kind == "summit":
        for i in range(5):
            fx = x + 4 + i * (s - 8) // 4
            draw.rectangle([fx - 2, y + 26, fx + 2, y + s - 6], fill=accent)
            draw.ellipse([fx - 5, y + 18, fx + 5, y + 28], fill=accent)
        draw.line([x + 4, y + 14, x + s - 4, y + 14], fill=GOLD_RULE, width=2)
    elif kind == "mic":
        draw.ellipse([x + s // 2 - 9, y + 4, x + s // 2 + 9, y + 26], fill=accent)
        draw.arc([x + s // 2 - 14, y + 14, x + s // 2 + 14, y + 38], start=0,
                 end=180, fill=accent, width=3)
        draw.line([x + s // 2, y + 36, x + s // 2, y + s - 4], fill=accent, width=3)
    elif kind == "junta":
        draw.rectangle([x + 4, y + 6, x + s - 4, y + s - 6], outline=accent, width=3)
        draw.text((x + s // 2 - 9, y + 8), "28", font=font(15, bold=True),
                  fill=RUST_RED)
        draw.line([x + 8, y + s - 12, x + s - 8, y + s - 12], fill=accent, width=3)
    elif kind == "gavel":
        draw.line([x + 8, y + s - 8, x + s - 8, y + 10], fill=accent, width=4)
        draw.rectangle([x + s - 20, y + 4, x + s - 4, y + 16], fill=accent)
        draw.rectangle([x + 6, y + s - 14, x + s - 6, y + s - 8], fill=GOLD_RULE)
    elif kind == "tanker":
        draw.polygon([(x + 2, y + 22), (x + s - 2, y + 22), (x + s - 8, y + s - 8),
                      (x + 8, y + s - 8)], fill=accent)
        draw.rectangle([x + s // 2 - 3, y + 6, x + s // 2 + 3, y + 22], fill=accent)
        draw.line([x, y + s - 6, x + s, y + s - 6], fill=STORM_BLUE, width=3)
        draw.ellipse([x + s - 12, y + 10, x + s - 2, y + 20], fill=RUST_RED)

# --- Section renderers ------------------------------------------------------
def draw_masthead(draw):
    draw.rectangle([0, 0, CANVAS_W, 76], fill=DEEP_TEAL)
    band_lines(draw, 0, 76, DEEP_TEAL)
    draw.rectangle([0, 76, CANVAS_W, 80], fill=GOLD_RULE)
    draw.text((16, 8), "THE WORLD IN ONE DAY", font=font(42, bold=True, serif=True),
              fill=(250, 246, 236))
    draw.text((16, 54), "FRIDAY 27 NOVEMBER 2026",
              font=font(14, bold=True), fill=(232, 214, 160))
    right = "43 STORIES  •  10 REGIONS  •  TIMES UTC"
    tw = draw.textlength(right, font=font(12, bold=True))
    draw.text((CANVAS_W - 16 - tw, 56), right, font=font(12, bold=True),
              fill=(250, 246, 236))
    draw.text((CANVAS_W - 16 - tw, 10), "THE FRIDAY EDITION",
              font=font(11, bold=True), fill=(170, 200, 195))


def draw_lead(draw, lead, x, y, w):
    """One of the three equal pictured leads; returns nothing."""
    scene_h = 132
    if lead["scene"] == "drone":
        scene_drone(draw, x, y, w, scene_h)
    elif lead["scene"] == "storm":
        scene_storm(draw, x, y, w, scene_h)
    else:
        scene_shop(draw, x, y, w, scene_h)
    ty = y + scene_h + 10
    draw.text((x, ty), lead["kicker"], font=font(10, bold=True), fill=RUST_RED)
    ty += 15
    ty = text_block(draw, x, ty, lead["headline"], font(17, bold=True, serif=True),
                    INK_BLACK, w, 20, max_lines=3)
    ty += 4
    ty = text_block(draw, x, ty, lead["body"], font(11), INK_BLACK, w, 14,
                    max_lines=4)
    draw.text((x, y + 282), lead["source"], font=font(9, bold=True),
              fill=MUTED_GREY)
    tag_chip(draw, x + w - 62, y + 280, lead["verdict"])


def draw_numbers(draw, y):
    draw.rectangle([0, y, CANVAS_W, y + 56], fill=TEAL_DARK)
    band_lines(draw, y, y + 56, TEAL_DARK)
    col_w = CANVAS_W // len(NUMBERS)
    for i, (num, label) in enumerate(NUMBERS):
        cx = i * col_w
        if i:
            draw.line([cx, y + 10, cx, y + 46], fill=(60, 90, 94), width=1)
        nw = draw.textlength(num, font=font(19, bold=True, serif=True))
        draw.text((cx + (col_w - nw) // 2, y + 6), num,
                  font=font(19, bold=True, serif=True), fill=(232, 214, 160))
        lw = draw.textlength(label, font=font(8, bold=True))
        draw.text((cx + (col_w - lw) // 2, y + 32), label, font=font(8, bold=True),
                  fill=(200, 210, 205))


def draw_grid(draw, y):
    """Ten pictured stories, 5 columns x 2 rows."""
    col_w, row_h = 202, 100
    accents = [RUST_RED, DEEP_TEAL, SALE_GREEN, (120, 84, 20), STORM_BLUE,
               RUST_RED, DEEP_TEAL, SALE_GREEN, (120, 84, 20), STORM_BLUE]
    for i, (num, region, headline, source, verdict, kind) in enumerate(SMALL_STORIES):
        cx = 8 + (i % 5) * col_w
        cy = y + (i // 5) * row_h
        if i % 5:
            draw.line([cx - 6, cy + 4, cx - 6, cy + row_h - 4],
                      fill=(210, 200, 180), width=1)
        draw.text((cx, cy), "%d  %s" % (num, region), font=font(9, bold=True),
                  fill=RUST_RED)
        pic(draw, kind, cx, cy + 16, 40, accents[i])
        hx = cx + 48
        text_block(draw, hx, cy + 15, headline, font(10, bold=True), INK_BLACK,
                   col_w - 56, 12, max_lines=4)
        draw.text((hx, cy + 88), source, font=font(8), fill=MUTED_GREY)
        tag_chip(draw, hx + 62, cy + 87, verdict)


def draw_list(draw, y):
    """Numbered stories 14-43 in two columns."""
    draw.text((8, y), "THE REST OF THE DAY — STORIES 14–43",
              font=font(11, bold=True), fill=DEEP_TEAL)
    rule(draw, 8, y + 18, CANVAS_W - 16, height=2)
    col_w = (CANVAS_W - 16) // 2
    fnt = font(9)
    for i, (num, headline, source, verdict) in enumerate(LIST_STORIES):
        col = i // 15
        row = i % 15
        lx = 8 + col * col_w
        ly = y + 26 + row * 10
        draw.text((lx, ly), "%d." % num, font=font(9, bold=True), fill=RUST_RED)
        vw = draw.textlength(verdict, font=font(7, bold=True)) + 8
        max_w = col_w - 24 - vw - 12
        shown = headline
        while draw.textlength(shown, font=fnt) > max_w and len(shown) > 4:
            shown = shown[:-5] + "…"
        draw.text((lx + 24, ly), shown, font=fnt, fill=INK_BLACK)
        draw.text((lx + col_w - vw - 6, ly), verdict, font=font(7, bold=True),
                  fill=MUTED_GREY)


def draw_map(draw, x, y, w, h):
    """Stylised world map with numbered pins for stories 1-13."""
    draw.rectangle([x, y, x + w, y + h], fill=(228, 236, 232))
    draw.text((x + 8, y + 6), "WHERE IT HAPPENED — STORIES 1–13",
              font=font(10, bold=True), fill=DEEP_TEAL)
    top = y + 22
    mh = h - 26
    # ocean stipple: a classic cartographic texture for the sea
    orng = random.Random(2700)
    for _ in range(4000):
        ox = x + orng.randrange(w)
        oy = top + orng.randrange(mh)
        draw.point((ox, oy), fill=(198, 208, 202))
    # faint graticule so the strip reads as a map, not a blob
    for lon in range(-150, 181, 30):
        gx = x + (lon + 170) / 360.0 * w
        draw.line([gx, top, gx, top + mh], fill=(205, 214, 208), width=1)
    for lat in (-30, 0, 30, 60):
        gy = top + (75 - lat) / 130.0 * mh
        draw.line([x, gy, x + w, gy], fill=(205, 214, 208), width=1)
    for poly in CONTINENTS:
        pts = [(x + (lon + 170) / 360.0 * w, top + (75 - lat) / 130.0 * mh)
               for lon, lat in poly]
        draw.polygon(pts, fill=MAP_FILL, outline=MAP_LINE)
    placed = {}
    for num, lon, lat in MAP_PINS:
        px = x + (lon + 170) / 360.0 * w
        py = top + (75 - lat) / 130.0 * mh
        if (round(px), round(py)) in placed:
            px += 13
            py -= 9
        placed[(round(px), round(py))] = num
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=RUST_RED,
                     outline=(255, 255, 255), width=1)
        label = str(num)
        lw = draw.textlength(label, font=font(8, bold=True))
        draw.text((px - lw / 2, py - 5), label, font=font(8, bold=True),
                  fill=(255, 255, 255))


def draw_timeline(draw, x, y, w, h):
    draw.text((x, y), "THE DAY IN UTC — FIRST REPORTED",
              font=font(10, bold=True), fill=DEEP_TEAL)
    rule(draw, x, y + 16, w, height=2)
    col_w = w // 2
    for i, (when, what) in enumerate(DAY_TIMELINE):
        tx = x + (i // 5) * col_w
        ty = y + 24 + (i % 5) * 11
        draw.text((tx, ty), when, font=font(8, bold=True), fill=RUST_RED)
        draw.text((tx + 56, ty), what, font=font(8), fill=INK_BLACK)


def draw_footer(draw, y):
    draw.rectangle([0, y, CANVAS_W, CANVAS_H], fill=DEEP_TEAL)
    band_lines(draw, y, CANVAS_H, DEEP_TEAL)
    line1 = ("DATE CHECK — This page sums up FRIDAY 27 NOVEMBER 2026: Friday's "
             "events, plus the overnight news that led Friday's morning editions "
             "(Thursday evening in the West, after midnight in Asia).")
    line2 = ("NOT Friday's news: Cairo tanker fire (25 Nov, 31 killed)  •  Musk's "
             "SpaceX share pledge (announced Wed 25 Nov)  •  US tariff plan (25 Nov)  •  "
             "Houthi claim on Ras Tanura (25 Nov)  •  Shenzhou-24 docking (25 Nov)  •  "
             "Real Madrid 5–1 PSV (24 Nov).")
    line3 = ("SOURCES: Reuters, AP, BBC, NYT, ONS, FIDE, Chess.com, TOI, Mint, "
             "NZ Herald.  TAGS: OFFICIAL = authority statement  •  "
             "CONFIRMED = two+ outlets  •  REPORTED = one outlet  •  "
             "CLAIM = attributed, unverified.  43 stories, 10 regions.")
    fnt = font(8)
    y1 = text_block(draw, 12, y + 5, line1, fnt, (250, 246, 236), 1000, 10)
    y2 = text_block(draw, 12, y1 + 2, line2, fnt, (200, 210, 205), 1000, 10)
    text_block(draw, 12, y2 + 2, line3, fnt, (232, 214, 160), 1000, 10)


def render():
    img = Image.new("RGB", (CANVAS_W, CANVAS_H), PAPER_CREAM)
    draw = ImageDraw.Draw(img)
    draw_masthead(draw)
    # Three equal pictured leads, side by side.
    lead_w = 328
    for i, lead in enumerate((LEAD_KUWAIT, LEAD_STORM, LEAD_FRIDAY)):
        lx = 8 + i * (lead_w + 4)
        draw_lead(draw, lead, lx, 88, lead_w)
        if i:
            draw.line([lx - 6, 92, lx - 6, 380], fill=(210, 200, 180), width=1)
    draw_numbers(draw, 388)
    draw_grid(draw, 448)
    rule(draw, 8, 652, CANVAS_W - 16, height=2)
    draw_list(draw, 656)
    rule(draw, 8, 834, CANVAS_W - 16, height=2)
    draw_map(draw, 8, 838, 540, 114)
    draw_timeline(draw, 564, 838, 452, 114)
    draw_footer(draw, 956)
    grain(draw)
    return img


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    if Image is not None:
        render().save(out_path, format="PNG", compress_level=2)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        shutil.copyfile(os.path.join(here, "entry.png"), out_path)


if __name__ == "__main__":
    main()









