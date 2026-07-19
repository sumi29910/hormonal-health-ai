"""
Visual identity for the Hormone Journal app — v2.

Design language: "The Cycle Wheel." One signature circular phase-dial instead of
generic dashboard chrome, because the subject — hormonal biology — is cyclical, not
linear. This pass tightens the system: real Streamlit tabs (not a hand-rolled radio) so
the active state is reliable, a subtle dotted-texture hero instead of a flat gradient, a
serif (not monospace) wheel label, and delta-aware metric coloring for the weekly
summary cards.

Palette
-------
plum      #3B2545  primary dark / header
rosewood  #A8556F  primary accent (menstrual phase, primary actions)
gold      #C9A24B  highlight accent (follicular phase, key numbers)
sage      #7C9885  calm accent (ovulatory phase, "pre" stage, positive deltas)
dusk      #6E5B77  secondary accent (luteal phase, "post" stage)
ivory     #FBF8F4  app background
blush     #F3E5E0  card / panel background

Type
----
Display : "Fraunces"       headlines + the wheel's center label (warm, a little unusual)
Body    : "Manrope"        everything conversational
Data    : "IBM Plex Mono"  numbers pulled from measurements/models only
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
PLUM = "#3B2545"
PLUM_DEEP = "#251729"
ROSEWOOD = "#A8556F"
ROSEWOOD_SOFT = "#C97B93"
GOLD = "#C9A24B"
SAGE = "#7C9885"
DUSK = "#6E5B77"
IVORY = "#FBF8F4"
BLUSH = "#F3E5E0"
INK = "#2E2432"
MUTED = "#8A7B8C"

PHASE_COLORS = {
    "menstrual": ROSEWOOD,
    "follicular": GOLD,
    "ovulatory": SAGE,
    "luteal": DUSK,
}

STAGE_COLORS = {
    "pre": SAGE,
    "peri": GOLD,
    "post": DUSK,
}

STAGE_WORDS = {"pre": "Cycling", "peri": "Transitioning", "post": "Post-menopause"}

# Fractional cycle-phase boundaries (0-1), scaled to any cycle length
PHASE_BOUNDS = [
    ("menstrual", 0.0, 0.18),
    ("follicular", 0.18, 0.46),
    ("ovulatory", 0.46, 0.54),
    ("luteal", 0.54, 1.0),
]

HEATMAP_SCALE = [
    [0.0, "#F3E5E0"],
    [0.35, "#D7A3B3"],
    [0.7, "#A8556F"],
    [1.0, "#3B2545"],
]


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
def css() -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;0,9..144,700;1,9..144,500&family=Manrope:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

:root {{
    --plum: {PLUM}; --plum-deep: {PLUM_DEEP};
    --rosewood: {ROSEWOOD}; --rosewood-soft: {ROSEWOOD_SOFT};
    --gold: {GOLD}; --sage: {SAGE}; --dusk: {DUSK};
    --ivory: {IVORY}; --blush: {BLUSH}; --ink: {INK}; --muted: {MUTED};
}}

html, body, [class*="css"] {{ font-family: 'Manrope', sans-serif; color: var(--ink); }}
.stApp {{ background: var(--ivory); }}
h1, h2, h3, h4 {{ font-family: 'Fraunces', serif !important; color: var(--plum) !important; letter-spacing: -0.01em; }}

/* ---- Hero ---- */
.hj-hero {{
    background: linear-gradient(155deg, var(--plum) 0%, var(--plum-deep) 100%);
    background-image:
        radial-gradient(circle at 92% 8%, rgba(201,162,75,0.28) 0%, rgba(201,162,75,0) 42%),
        radial-gradient(rgba(255,255,255,0.055) 1.4px, transparent 1.4px),
        linear-gradient(155deg, var(--plum) 0%, var(--plum-deep) 100%);
    background-size: auto, 22px 22px, auto;
    border-radius: 24px;
    padding: 2.7rem 2.5rem;
    margin-bottom: 1.4rem;
    color: var(--ivory);
    box-shadow: 0 20px 44px -20px rgba(59, 37, 69, 0.55);
}}
.hj-eyebrow {{
    font-family: 'IBM Plex Mono', monospace; text-transform: uppercase;
    letter-spacing: 0.14em; font-size: 0.7rem; color: var(--gold); margin-bottom: 0.7rem;
}}
.hj-hero h1 {{
    color: var(--ivory) !important; font-size: 2.35rem; font-weight: 600;
    margin: 0 0 0.55rem 0; line-height: 1.14;
}}
.hj-hero p {{ color: #E9DCE3; font-size: 1.02rem; max-width: 48ch; margin: 0 0 1rem 0; }}
.hj-hero-tags span {{
    display: inline-block; font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem;
    letter-spacing: 0.04em; color: var(--ivory); background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.18); padding: 0.22rem 0.6rem; border-radius: 999px;
    margin-right: 0.4rem;
}}

/* ---- Real Streamlit tabs, restyled as a pill switcher ---- */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.4rem; background: var(--blush); padding: 0.35rem; border-radius: 999px;
    display: inline-flex; margin-bottom: 1.1rem;
}}
.stTabs [data-baseweb="tab-highlight"] {{ display: none; }}
.stTabs [data-baseweb="tab-border"] {{ display: none; }}
.stTabs button[data-baseweb="tab"] {{
    height: auto; border-radius: 999px !important; padding: 0.5rem 1.2rem !important;
    background: transparent; font-family: 'Manrope', sans-serif; font-weight: 700;
    color: var(--plum); transition: all 0.15s ease; gap: 0.4rem;
}}
.stTabs button[data-baseweb="tab"] p {{ font-size: 0.92rem; }}
.stTabs button[data-baseweb="tab"]:hover {{ background: rgba(168,85,111,0.12); }}
.stTabs button[aria-selected="true"] {{
    background: linear-gradient(135deg, var(--rosewood) 0%, var(--dusk) 100%) !important;
    box-shadow: 0 8px 18px -8px rgba(168, 85, 111, 0.55);
}}
.stTabs button[aria-selected="true"] p {{ color: var(--ivory) !important; }}

/* ---- Cards ---- */
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 18px !important; }}
div[data-testid="stVerticalBlockBorderWrapper"] > div {{
    border-radius: 18px !important; border: 1px solid rgba(59,37,69,0.08) !important;
    background: #FFFFFF; box-shadow: 0 10px 26px -20px rgba(59, 37, 69, 0.45);
}}
.hj-card-label {{
    font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem; letter-spacing: 0.1em;
    text-transform: uppercase; color: var(--muted); margin-bottom: 0.15rem;
}}
.hj-card-title {{ font-family: 'Fraunces', serif; font-size: 1.35rem; color: var(--plum); font-weight: 600; margin: 0 0 0.9rem 0; }}
.hj-big-number {{ font-family: 'IBM Plex Mono', monospace; font-size: 2rem; font-weight: 600; color: var(--plum); line-height: 1; }}
.hj-badge {{
    display: inline-block; font-family: 'IBM Plex Mono', monospace; font-size: 0.7rem;
    padding: 0.18rem 0.65rem; border-radius: 999px; background: var(--blush);
    color: var(--rosewood); font-weight: 700; letter-spacing: 0.03em;
}}
.hj-note {{
    background: var(--blush); border-left: 3px solid var(--rosewood); border-radius: 10px;
    padding: 0.85rem 1rem; font-size: 0.92rem; color: var(--ink); line-height: 1.5;
}}
.hj-empty {{
    text-align: center; padding: 2.2rem 1rem; color: var(--muted);
}}
.hj-empty .hj-empty-icon {{ font-size: 2.2rem; display: block; margin-bottom: 0.6rem; }}

/* ---- Buttons ---- */
.stButton > button {{
    background: linear-gradient(135deg, var(--rosewood) 0%, var(--dusk) 100%);
    color: var(--ivory); border: none; border-radius: 999px; padding: 0.55rem 1.4rem;
    font-weight: 700; font-family: 'Manrope', sans-serif;
    box-shadow: 0 8px 18px -8px rgba(168, 85, 111, 0.55);
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}}
.stButton > button:hover {{ transform: translateY(-1px); box-shadow: 0 12px 22px -8px rgba(168, 85, 111, 0.65); color: var(--ivory); }}
.stButton > button[kind="secondary"] {{
    background: transparent; color: var(--rosewood); border: 1.5px solid var(--rosewood-soft);
    box-shadow: none;
}}
.stDownloadButton > button {{
    background: var(--plum); color: var(--ivory); border-radius: 999px; border: none;
    font-weight: 700; padding: 0.5rem 1.2rem;
}}

/* ---- Sliders ---- */
div[data-baseweb="slider"] > div > div > div {{ background: var(--rosewood) !important; }}

/* ---- Metrics (weekly summary) ---- */
div[data-testid="stMetric"] {{
    background: var(--blush); border-radius: 14px; padding: 0.75rem 1rem 0.6rem 1rem;
}}
div[data-testid="stMetricLabel"] {{ font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem !important; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted) !important; }}
div[data-testid="stMetricValue"] {{ font-family: 'IBM Plex Mono', monospace; color: var(--plum) !important; }}

/* ---- Dataframe ---- */
div[data-testid="stDataFrame"] {{ border-radius: 14px; overflow: hidden; }}

/* ---- Sidebar ---- */
section[data-testid="stSidebar"] {{ background: var(--blush); }}
section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {{ color: var(--plum) !important; }}
section[data-testid="stSidebar"] div[data-testid="stExpander"] {{ background: #FFFFFF; border-radius: 12px; }}

/* ---- Alerts ---- */
div[data-testid="stAlert"] {{ border-radius: 14px; }}

/* ---- Stat grid (Overview tab) ---- */
.hj-stat {{
    background: linear-gradient(160deg, #FFFFFF 0%, var(--blush) 130%);
    border: 1px solid rgba(59,37,69,0.08); border-radius: 16px;
    padding: 1rem 1.1rem; box-shadow: 0 8px 20px -16px rgba(59,37,69,0.4);
}}
.hj-stat-icon {{ font-size: 1.3rem; }}
.hj-stat-value {{ font-family: 'IBM Plex Mono', monospace; font-size: 1.6rem; font-weight: 600; color: var(--plum); line-height: 1.2; margin-top: 0.15rem; }}
.hj-stat-label {{ font-family: 'Manrope', sans-serif; font-size: 0.78rem; color: var(--muted); font-weight: 600; }}

/* ---- Streak badge ---- */
.hj-streak {{
    display: inline-flex; align-items: center; gap: 0.4rem;
    background: linear-gradient(135deg, var(--gold) 0%, var(--rosewood) 100%);
    color: var(--ivory); font-family: 'IBM Plex Mono', monospace; font-weight: 700;
    font-size: 0.9rem; padding: 0.4rem 0.9rem; border-radius: 999px;
    box-shadow: 0 8px 18px -8px rgba(201,162,75,0.5);
}}

/* ---- Chip-style multiselect (symptom tags / medications) ---- */
div[data-baseweb="select"] > div {{
    border-radius: 12px !important; border-color: rgba(59,37,69,0.15) !important;
}}
span[data-baseweb="tag"] {{
    background: var(--rosewood) !important; border-radius: 999px !important;
}}

/* ---- Section divider label ---- */
.hj-section-tag {{
    font-family: 'IBM Plex Mono', monospace; font-size: 0.65rem; letter-spacing: 0.12em;
    text-transform: uppercase; color: var(--rosewood); font-weight: 700;
    border: 1px solid var(--rosewood-soft); border-radius: 999px;
    padding: 0.15rem 0.6rem; display: inline-block; margin-bottom: 0.6rem;
}}

hr {{ border-color: rgba(59,37,69,0.12) !important; }}
footer {{ visibility: hidden; }}
#MainMenu {{ visibility: hidden; }}
</style>
"""


# ---------------------------------------------------------------------------
# Signature element: the Cycle Wheel (SVG)
# ---------------------------------------------------------------------------
def _polar(cx: float, cy: float, r: float, angle_deg: float) -> tuple[float, float]:
    angle_rad = math.radians(angle_deg - 90)
    return cx + r * math.cos(angle_rad), cy + r * math.sin(angle_rad)


def _arc_path(cx: float, cy: float, r: float, start_deg: float, end_deg: float) -> str:
    x1, y1 = _polar(cx, cy, r, start_deg)
    x2, y2 = _polar(cx, cy, r, end_deg)
    large_arc = 1 if (end_deg - start_deg) % 360 > 180 else 0
    return f"M {x1:.2f} {y1:.2f} A {r} {r} 0 {large_arc} 1 {x2:.2f} {y2:.2f}"


def cycle_wheel_svg(cycle_day: int, cycle_length: int, stage: str = "pre", size: int = 260) -> str:
    """The signature circular phase dial.

    ``pre``/``peri`` draw the full four-phase ring with a marker at the current day;
    ``post`` draws a calmer single-tone ring, since there's no active cycle to mark.
    """
    cx = cy = size / 2
    r = size * 0.36
    stroke = size * 0.085

    if stage == "post":
        ring = (
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="{DUSK}" stroke-width="{stroke}" stroke-linecap="round" opacity="0.55" />'
        )
        center_label = "steady"
    else:
        arcs = []
        for name, start_frac, end_frac in PHASE_BOUNDS:
            start_deg = start_frac * 360
            end_deg = end_frac * 360 - 3
            color = PHASE_COLORS[name]
            path = _arc_path(cx, cy, r, start_deg, end_deg)
            arcs.append(
                f'<path d="{path}" fill="none" stroke="{color}" '
                f'stroke-width="{stroke}" stroke-linecap="round" />'
            )
        ring = "".join(arcs)
        center_label = f"Day {cycle_day}"

    marker = ""
    if stage != "post":
        frac = (cycle_day % max(cycle_length, 1)) / max(cycle_length, 1)
        deg = frac * 360
        mx, my = _polar(cx, cy, r, deg)
        marker = (
            f'<circle cx="{mx:.2f}" cy="{my:.2f}" r="{stroke*0.62:.1f}" '
            f'fill="{IVORY}" stroke="{PLUM}" stroke-width="2.5" />'
        )

    stage_word = STAGE_WORDS.get(stage, stage)

    return f"""
<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BLUSH}" stroke-width="{stroke}" />
  {ring}
  {marker}
  <text x="{cx}" y="{cy-4}" text-anchor="middle" font-family="Fraunces, serif"
        font-size="{size*0.1:.0f}" fill="{PLUM}" font-weight="600" font-style="italic">{center_label}</text>
  <text x="{cx}" y="{cy+20}" text-anchor="middle" font-family="Manrope, sans-serif"
        font-size="{size*0.052:.0f}" fill="{MUTED}" letter-spacing="0.03em">{stage_word.upper()}</text>
</svg>
"""


def phase_legend_html() -> str:
    chips = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:14px;'
        f'font-family:Manrope,sans-serif;font-size:0.8rem;color:{INK};">'
        f'<span style="width:9px;height:9px;border-radius:50%;background:{color};'
        f'display:inline-block;"></span>{name.capitalize()}</span>'
        for name, color in PHASE_COLORS.items()
    )
    return f'<div style="margin-top:0.5rem;line-height:1.9;">{chips}</div>'


def badge(text: str) -> str:
    return f'<span class="hj-badge">{text}</span>'


def stat_card_html(icon: str, value: str, label: str) -> str:
    return (
        f'<div class="hj-stat"><span class="hj-stat-icon">{icon}</span>'
        f'<div class="hj-stat-value">{value}</div>'
        f'<div class="hj-stat-label">{label}</div></div>'
    )


def streak_badge_html(days: int) -> str:
    return f'<span class="hj-streak">🔥 {days}-day streak</span>'


def section_tag_html(text: str) -> str:
    return f'<span class="hj-section-tag">{text}</span>'
