"""
Digital Hormone Journal — Application Infrastructure layer (challenge item 03), v3.

Four-tab app: an Overview dashboard (streak, stats, symptom-frequency chart), an
expanded daily check-in (cycle, wearables, fertility signals, symptom tags,
medications/lifestyle, free-text notes), interactive Trends (line chart + calendar
heatmap), and model-backed Insights (Cycle Wheel, forecast, confidence, pattern notes).

Visual identity: "The Cycle Wheel" — see app/theme.py.

Run with:  streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="Hormone Journal", page_icon="🌗", layout="centered")

from app import theme  # noqa: E402
from app.bootstrap import ensure_ready  # noqa: E402

st.markdown(theme.css(), unsafe_allow_html=True)
ensure_ready()

from src.predict import HormoneInsightModel  # noqa: E402

DEMO_SUBJECT_ID = "demo_user"

# Columns the trained model actually consumes (kept identical to the benchmark schema)
MODEL_COLUMNS = [
    "subject_id", "day", "age", "bmi", "menopause_stage",
    "cycle_day", "cycle_length",
    "estradiol_pg_ml", "progesterone_ng_ml", "fsh_miu_ml", "lh_miu_ml", "tsh_miu_l",
    "resting_hr_bpm", "sleep_hours", "steps", "hrv_ms",
    "hot_flash_severity",
    "symptom_fatigue", "symptom_migraine", "symptom_brain_fog", "symptom_mood",
]

# Extra tracking columns — richer daily journal, not consumed by the model, but stored,
# shown, and exported like a real cycle-tracking app.
EXTRA_COLUMNS = [
    "bbt_c", "cervical_mucus", "water_glasses", "exercise_type", "exercise_minutes",
    "weight_kg", "medications", "symptom_tags", "notes",
]

JOURNAL_COLUMNS = MODEL_COLUMNS + EXTRA_COLUMNS

SYMPTOM_TAG_OPTIONS = [
    "Bloating", "Cramps", "Breast tenderness", "Acne", "Nausea",
    "Back pain", "Anxiety", "Irritability", "Headache", "Food cravings",
]
MEDICATION_OPTIONS = [
    "Birth control pill", "HRT", "Pain reliever", "Iron supplement",
    "Vitamin D", "Magnesium", "Other supplement",
]
EXERCISE_OPTIONS = ["Walking", "Running", "Strength", "Yoga", "Cycling", "Swimming", "Rest day"]
CERVICAL_MUCUS_OPTIONS = ["Not tracked", "Dry", "Sticky", "Creamy", "Egg-white", "Watery"]

SYMPTOM_OPTIONS = {
    "Fatigue": ("symptom_fatigue", theme.ROSEWOOD),
    "Migraine": ("symptom_migraine", theme.DUSK),
    "Brain fog": ("symptom_brain_fog", theme.GOLD),
    "Mood": ("symptom_mood", theme.SAGE),
    "Hot flash severity": ("hot_flash_severity", theme.PLUM),
    "Sleep (hrs)": ("sleep_hours", theme.ROSEWOOD_SOFT),
    "Resting HR": ("resting_hr_bpm", theme.DUSK),
    "HRV (ms)": ("hrv_ms", theme.SAGE),
    "BBT (°C)": ("bbt_c", theme.GOLD),
}

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "journal" not in st.session_state:
    st.session_state.journal = pd.DataFrame(columns=JOURNAL_COLUMNS)
if "profile" not in st.session_state:
    st.session_state.profile = {"age": 43, "bmi": 25.0, "cycle_length": 28}
if "last_insight" not in st.session_state:
    st.session_state.last_insight = None

journal: pd.DataFrame = st.session_state.journal
profile = st.session_state.profile
has_entries = not journal.empty
latest = journal.sort_values("day").iloc[-1] if has_entries else None


def weekly_delta(col: str, window: int = 7):
    s = journal.sort_values("day")[col]
    if len(s) < 2:
        return (float(s.iloc[-1]) if len(s) else 0.0, None)
    recent = s.tail(window)
    prior = s.iloc[max(0, len(s) - 2 * window):len(s) - window]
    current_val = float(recent.mean())
    if len(prior) == 0:
        return current_val, None
    return current_val, round(current_val - float(prior.mean()), 1)


def symptom_tag_counts() -> pd.Series:
    if not has_entries:
        return pd.Series(dtype=int)
    all_tags = journal["symptom_tags"].dropna().apply(
        lambda s: [t for t in str(s).split(",") if t]
    )
    flat = [t for tags in all_tags for t in tags]
    if not flat:
        return pd.Series(dtype=int)
    return pd.Series(flat).value_counts()


# ---------------------------------------------------------------------------
# Sidebar — profile + rich snapshot
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🌗 Your profile")
    with st.expander("Age, body & typical cycle", expanded=not has_entries):
        profile["age"] = st.number_input("Age", min_value=18, max_value=70, value=profile["age"])
        profile["bmi"] = st.number_input("BMI", min_value=15.0, max_value=50.0, value=profile["bmi"], step=0.1)
        profile["cycle_length"] = st.number_input(
            "Typical cycle length (days)", min_value=15, max_value=45, value=profile["cycle_length"]
        )
        st.caption("Set once — used for every check-in and the cycle forecast.")

    st.divider()
    st.markdown("### Today's snapshot")

    if not has_entries:
        st.markdown(
            '<div class="hj-empty"><span class="hj-empty-icon">🌙</span>'
            "No check-ins yet. Head to the Check-in tab to log your first day and unlock "
            "your cycle wheel, streak, and insights.</div>",
            unsafe_allow_html=True,
        )
    else:
        wheel = theme.cycle_wheel_svg(
            cycle_day=int(latest["cycle_day"]),
            cycle_length=int(latest["cycle_length"]),
            stage=latest.get("menopause_stage", "pre"),
            size=190,
        )
        st.markdown(f'<div style="text-align:center;">{wheel}</div>', unsafe_allow_html=True)
        st.markdown(theme.phase_legend_html(), unsafe_allow_html=True)
        st.markdown("<div style='height:0.7rem;text-align:center;'>" + theme.streak_badge_html(len(journal)) + "</div>", unsafe_allow_html=True)
        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

        mood_val, mood_delta = weekly_delta("symptom_mood")
        sleep_val, sleep_delta = weekly_delta("sleep_hours")
        c1, c2 = st.columns(2)
        c1.metric("Mood, 7-day avg", f"{mood_val:.1f}", delta=mood_delta)
        c2.metric("Sleep, 7-day avg", f"{sleep_val:.1f}h", delta=sleep_delta)

        recent_tags = symptom_tag_counts()
        if not recent_tags.empty:
            st.caption(f"Most logged symptom: **{recent_tags.index[0]}** ({int(recent_tags.iloc[0])}×)")

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            "⬇️ Export journal (CSV)",
            data=journal.to_csv(index=False).encode("utf-8"),
            file_name="hormone_journal.csv",
            mime="text/csv",
            use_container_width=True,
        )
        if st.button("↩️ Undo last entry", use_container_width=True):
            st.session_state.journal = journal.iloc[:-1].reset_index(drop=True)
            st.session_state.last_insight = None
            st.rerun()

    st.divider()
    st.markdown(theme.badge("SYNTHETIC DEMO"), unsafe_allow_html=True)
    st.caption(
        "Built on the open dataset, benchmark, and models in this repo's data and src "
        "folders — see README for the full pipeline."
    )

# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------
st.markdown(
    """
<div class="hj-hero">
  <div class="hj-eyebrow">Hack-Nation · Foundation Models for Women's Hormonal Health</div>
  <h1>Your body keeps a rhythm.<br>Let's learn it together.</h1>
  <p>A digital hormone journal that turns daily symptoms, fertility signals, and
  wearable data into a longitudinal picture — and, over time, a personalized,
  non-diagnostic hormonal-state estimate.</p>
  <div class="hj-hero-tags">
    <span>OPEN DATASET</span><span>EXPLAINABLE MODEL</span><span>NO DIAGNOSTIC CLAIMS</span>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

st.warning(
    "**Not a medical device.** Estimates here are research-oriented model outputs, not a "
    "diagnosis. Always discuss symptoms and results with a qualified clinician.",
    icon="⚠️",
)

tab_overview, tab_log, tab_trends, tab_insights = st.tabs(
    ["🏠  Overview", "📝  Check-in", "📈  Trends", "🔮  Insights"]
)

# ---------------------------------------------------------------------------
# TAB — Overview (dashboard)
# ---------------------------------------------------------------------------
with tab_overview:
    if not has_entries:
        with st.container(border=True):
            st.markdown(
                '<div class="hj-empty"><span class="hj-empty-icon">🏠</span>'
                "<b>Welcome.</b> This dashboard fills in as you log check-ins — streak, "
                "weekly stats, cycle wheel, and your most frequent symptoms will all "
                "appear here. Start with the Check-in tab.</div>",
                unsafe_allow_html=True,
            )
    else:
        s1, s2, s3, s4 = st.columns(4)
        mood_val, _ = weekly_delta("symptom_mood")
        sleep_val, _ = weekly_delta("sleep_hours")
        with s1:
            st.markdown(theme.stat_card_html("🔥", str(len(journal)), "Day streak"), unsafe_allow_html=True)
        with s2:
            st.markdown(theme.stat_card_html("📔", str(len(journal)), "Entries logged"), unsafe_allow_html=True)
        with s3:
            st.markdown(theme.stat_card_html("😊", f"{mood_val:.1f}/10", "Avg mood (7d)"), unsafe_allow_html=True)
        with s4:
            st.markdown(theme.stat_card_html("😴", f"{sleep_val:.1f}h", "Avg sleep (7d)"), unsafe_allow_html=True)

        st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

        oc1, oc2 = st.columns([1, 1.3])
        with oc1:
            with st.container(border=True):
                st.markdown("<div class='hj-card-label'>Where you are</div>", unsafe_allow_html=True)
                st.markdown("<div class='hj-card-title'>Cycle wheel</div>", unsafe_allow_html=True)
                wheel = theme.cycle_wheel_svg(
                    cycle_day=int(latest["cycle_day"]), cycle_length=int(latest["cycle_length"]),
                    stage=latest.get("menopause_stage", "pre"), size=190,
                )
                st.markdown(f'<div style="text-align:center;">{wheel}</div>', unsafe_allow_html=True)
                st.markdown(theme.phase_legend_html(), unsafe_allow_html=True)

        with oc2:
            with st.container(border=True):
                st.markdown("<div class='hj-card-label'>Last 14 days</div>", unsafe_allow_html=True)
                st.markdown("<div class='hj-card-title'>Mood & fatigue at a glance</div>", unsafe_allow_html=True)
                recent = journal.sort_values("day").tail(14)
                fig_spark = go.Figure()
                fig_spark.add_trace(go.Scatter(
                    x=recent["day"], y=recent["symptom_mood"], name="Mood",
                    line=dict(color=theme.SAGE, width=3, shape="spline"), mode="lines+markers",
                ))
                fig_spark.add_trace(go.Scatter(
                    x=recent["day"], y=recent["symptom_fatigue"], name="Fatigue",
                    line=dict(color=theme.ROSEWOOD, width=3, shape="spline"), mode="lines+markers",
                ))
                fig_spark.update_layout(
                    template="plotly_white", font=dict(family="Manrope, sans-serif", color=theme.INK),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=10, r=10, t=10, b=10), height=190,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                    yaxis=dict(range=[0, 10]),
                )
                st.plotly_chart(fig_spark, use_container_width=True)

        st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>All-time</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>Your most frequent symptoms</div>", unsafe_allow_html=True)
            counts = symptom_tag_counts()
            if counts.empty:
                st.caption("Tag symptoms during check-in (bloating, cramps, headache, etc.) to see your patterns here.")
            else:
                fig_freq = go.Figure(go.Bar(
                    x=counts.values[:8], y=counts.index[:8], orientation="h",
                    marker_color=theme.ROSEWOOD,
                ))
                fig_freq.update_layout(
                    template="plotly_white", font=dict(family="Manrope, sans-serif", color=theme.INK),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=10, r=10, t=10, b=10), height=260,
                )
                st.plotly_chart(fig_freq, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB — Daily check-in
# ---------------------------------------------------------------------------
with tab_log:
    with st.container(border=True):
        st.markdown("<div class='hj-card-label'>Today</div>", unsafe_allow_html=True)
        st.markdown("<div class='hj-card-title'>🩸 Cycle & body</div>", unsafe_allow_html=True)
        default_cycle_day = int(latest["cycle_day"]) + 1 if has_entries else 1
        if has_entries and default_cycle_day > profile["cycle_length"]:
            default_cycle_day = 1
        cycle_day = st.slider(
            "Day of cycle (1 = period start)", min_value=1, max_value=int(profile["cycle_length"]),
            value=min(default_cycle_day, profile["cycle_length"]),
        )

    st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<div class='hj-card-label'>Wearable</div>", unsafe_allow_html=True)
        st.markdown("<div class='hj-card-title'>⌚ Sleep & activity</div>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            sleep_hours = st.slider("Sleep last night (hours)", 0.0, 12.0, 7.0, 0.5)
            steps = st.number_input("Steps today", min_value=0, max_value=40000, value=6000, step=500)
        with col2:
            resting_hr = st.number_input("Resting heart rate (bpm)", min_value=40, max_value=120, value=66)
            hrv = st.number_input("HRV (ms)", min_value=5, max_value=150, value=50)

    st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<div class='hj-card-label'>Fertility signals</div>", unsafe_allow_html=True)
        st.markdown("<div class='hj-card-title'>🌡️ Temperature & mucus</div>", unsafe_allow_html=True)
        col5, col6 = st.columns(2)
        with col5:
            bbt_c = st.number_input(
                "Basal body temperature (°C)", min_value=35.0, max_value=39.0, value=36.5, step=0.05,
                help="Taken immediately on waking, before getting up.",
            )
        with col6:
            cervical_mucus = st.selectbox("Cervical mucus", options=CERVICAL_MUCUS_OPTIONS)

    st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<div class='hj-card-label'>How you\'re feeling</div>", unsafe_allow_html=True)
        st.markdown("<div class='hj-card-title'>💭 Symptoms & mood</div>", unsafe_allow_html=True)
        col3, col4 = st.columns(2)
        with col3:
            hot_flash = st.slider("Hot flash severity", 0, 10, 0, help="0 = none, 10 = severe")
            fatigue = st.slider("Fatigue", 0, 10, 3)
        with col4:
            migraine = st.slider("Migraine / headache", 0, 10, 1)
            brain_fog = st.slider("Brain fog", 0, 10, 2)
        mood = st.slider("Mood", 0, 10, 6, help="0 = low, 10 = great")
        st.markdown("<div style='height:0.3rem;'></div>", unsafe_allow_html=True)
        symptom_tags = st.multiselect("Tag today's symptoms", options=SYMPTOM_TAG_OPTIONS)

    st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<div class='hj-card-label'>Optional</div>", unsafe_allow_html=True)
        st.markdown("<div class='hj-card-title'>💊 Lifestyle & extras</div>", unsafe_allow_html=True)
        col7, col8 = st.columns(2)
        with col7:
            water_glasses = st.number_input("Water (glasses)", min_value=0, max_value=20, value=6)
            weight_kg = st.number_input("Weight (kg, optional)", min_value=0.0, max_value=200.0, value=0.0, step=0.1)
        with col8:
            exercise_type = st.multiselect("Exercise today", options=EXERCISE_OPTIONS)
            exercise_minutes = st.number_input("Exercise (minutes)", min_value=0, max_value=300, value=0, step=5)
        medications = st.multiselect("Medications / supplements taken", options=MEDICATION_OPTIONS)
        notes = st.text_area("Notes", placeholder="Anything else worth remembering about today...", height=80)

        st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
        if st.button("💾  Save check-in", type="primary"):
            next_day = 0 if journal.empty else int(journal["day"].max()) + 1
            new_row = {
                "subject_id": DEMO_SUBJECT_ID,
                "day": next_day,
                "age": profile["age"],
                "bmi": profile["bmi"],
                "menopause_stage": "pre",  # unknown for a live user; the model estimates this
                "cycle_day": cycle_day,
                "cycle_length": profile["cycle_length"],
                "estradiol_pg_ml": 80.0,
                "progesterone_ng_ml": 2.0,
                "fsh_miu_ml": 6.0,
                "lh_miu_ml": 8.0,
                "tsh_miu_l": 2.0,
                "resting_hr_bpm": resting_hr,
                "sleep_hours": sleep_hours,
                "steps": steps,
                "hrv_ms": hrv,
                "hot_flash_severity": hot_flash,
                "symptom_fatigue": fatigue,
                "symptom_migraine": migraine,
                "symptom_brain_fog": brain_fog,
                "symptom_mood": mood,
                "bbt_c": bbt_c,
                "cervical_mucus": cervical_mucus,
                "water_glasses": water_glasses,
                "exercise_type": ",".join(exercise_type),
                "exercise_minutes": exercise_minutes,
                "weight_kg": weight_kg,
                "medications": ",".join(medications),
                "symptom_tags": ",".join(symptom_tags),
                "notes": notes,
            }
            st.session_state.journal = pd.concat([journal, pd.DataFrame([new_row])], ignore_index=True)
            st.session_state.last_insight = None
            st.success(f"Check-in saved for day {next_day}.")
            st.rerun()

    if has_entries:
        st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>History</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>Journal so far</div>", unsafe_allow_html=True)
            st.dataframe(
                journal[
                    ["day", "sleep_hours", "resting_hr_bpm", "bbt_c", "cervical_mucus",
                     "hot_flash_severity", "symptom_fatigue", "symptom_migraine",
                     "symptom_brain_fog", "symptom_mood", "symptom_tags"]
                ],
                use_container_width=True, hide_index=True,
            )

# ---------------------------------------------------------------------------
# TAB — Trends
# ---------------------------------------------------------------------------
with tab_trends:
    if not has_entries:
        with st.container(border=True):
            st.markdown(
                '<div class="hj-empty"><span class="hj-empty-icon">📈</span>'
                "No entries yet. Log a check-in to start building your trend lines.</div>",
                unsafe_allow_html=True,
            )
    else:
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>Longitudinal view</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>Signals over time</div>", unsafe_allow_html=True)
            picked = st.multiselect(
                "Signals to plot", options=list(SYMPTOM_OPTIONS.keys()),
                default=["Fatigue", "Mood", "Hot flash severity"],
            )
            if picked:
                fig = go.Figure()
                for label in picked:
                    col, color = SYMPTOM_OPTIONS[label]
                    fig.add_trace(
                        go.Scatter(
                            x=journal["day"], y=journal[col], mode="lines+markers", name=label,
                            line=dict(color=color, width=3, shape="spline"), marker=dict(size=6),
                        )
                    )
                fig.update_layout(
                    template="plotly_white",
                    font=dict(family="Manrope, sans-serif", color=theme.INK),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                    margin=dict(l=10, r=10, t=10, b=10),
                    xaxis_title="Day", yaxis_title="Score / value", hovermode="x unified",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Pick at least one signal above.")

        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>Fertility signal</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>🌡️ Basal body temperature</div>", unsafe_allow_html=True)
            fig_bbt = go.Figure()
            fig_bbt.add_trace(go.Scatter(
                x=journal["day"], y=journal["bbt_c"], mode="lines+markers",
                line=dict(color=theme.GOLD, width=3, shape="spline"), marker=dict(size=6), name="BBT",
            ))
            fig_bbt.update_layout(
                template="plotly_white", font=dict(family="Manrope, sans-serif", color=theme.INK),
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=10, b=10), height=220,
                xaxis_title="Day", yaxis_title="°C",
            )
            st.plotly_chart(fig_bbt, use_container_width=True)
            st.caption("A sustained rise of ~0.3°C or more often follows ovulation — track daily at the same time for the clearest pattern.")

        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>Pattern view</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>Symptom calendar</div>", unsafe_allow_html=True)
            heat_label = st.selectbox("Symptom", options=list(SYMPTOM_OPTIONS.keys()), index=0, key="heatmap_pick")
            heat_col, _ = SYMPTOM_OPTIONS[heat_label]
            week = (journal["day"] // 7).astype(int)
            weekday = (journal["day"] % 7).astype(int)
            grid = pd.DataFrame({"week": week, "weekday": weekday, "value": journal[heat_col]})
            pivot = grid.pivot_table(index="weekday", columns="week", values="value", aggfunc="mean")
            fig_heat = go.Figure(
                data=go.Heatmap(
                    z=pivot.values, x=[f"Wk {c+1}" for c in pivot.columns],
                    y=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][: len(pivot.index)],
                    colorscale=theme.HEATMAP_SCALE, showscale=True, xgap=4, ygap=4,
                    hovertemplate="%{y}, %{x}<br>" + heat_label + ": %{z:.1f}<extra></extra>",
                )
            )
            fig_heat.update_layout(
                template="plotly_white", font=dict(family="Manrope, sans-serif", color=theme.INK),
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=10, b=10), height=260,
            )
            st.plotly_chart(fig_heat, use_container_width=True)
            st.caption("Each cell is one day, grouped into weeks since your first check-in — darker means higher severity.")

# ---------------------------------------------------------------------------
# TAB — Insights
# ---------------------------------------------------------------------------
with tab_insights:
    if not has_entries:
        with st.container(border=True):
            st.markdown(
                '<div class="hj-empty"><span class="hj-empty-icon">🔮</span>'
                "Log a check-in first, then generate your personalized insight here.</div>",
                unsafe_allow_html=True,
            )
    else:
        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>Forecast</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>🗓️ Cycle outlook</div>", unsafe_allow_html=True)
            cur_day = int(latest["cycle_day"])
            cur_len = int(latest["cycle_length"])
            days_to_period = (cur_len - cur_day) % cur_len or cur_len
            ovulation_day = round(cur_len * 0.5)
            days_to_ovulation = (ovulation_day - cur_day) % cur_len
            fc1, fc2 = st.columns(2)
            fc1.metric("Next period estimated in", f"{days_to_period} days")
            fc2.metric("Ovulation window", "Now" if days_to_ovulation <= 1 else f"~{days_to_ovulation} days")

            if len(journal) >= 3:
                bbt_recent = journal.sort_values("day")["bbt_c"].tail(6)
                if len(bbt_recent) >= 4 and (bbt_recent.iloc[-2:].mean() - bbt_recent.iloc[:2].mean()) >= 0.25:
                    st.markdown(
                        '<div class="hj-note">Your recent BBT readings show a sustained rise — '
                        "consistent with ovulation having recently occurred.</div>",
                        unsafe_allow_html=True,
                    )
            st.caption("Estimated from your typical cycle length and most recent check-in — not a contraceptive method.")

        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("<div class='hj-card-label'>Model-backed, non-diagnostic</div>", unsafe_allow_html=True)
            st.markdown("<div class='hj-card-title'>✨ Hormone insight</div>", unsafe_allow_html=True)
            try:
                model = HormoneInsightModel()
            except FileNotFoundError as e:
                st.error(str(e))
            else:
                if st.button("Generate insight from journal history"):
                    st.session_state.last_insight = model.predict(journal.sort_values("day")[MODEL_COLUMNS])

                result = st.session_state.last_insight
                if result:
                    ic1, ic2 = st.columns([1, 1.2])
                    with ic1:
                        wheel = theme.cycle_wheel_svg(
                            cycle_day=cur_day, cycle_length=cur_len,
                            stage=result["menopause_stage_estimate"], size=210,
                        )
                        st.markdown(f'<div style="text-align:center;">{wheel}</div>', unsafe_allow_html=True)
                    with ic2:
                        st.markdown("<div class='hj-card-label'>Estimated hormonal-state category</div>", unsafe_allow_html=True)
                        st.markdown(
                            f"<div class='hj-big-number'>{result['menopause_stage_estimate'].capitalize()}</div>",
                            unsafe_allow_html=True,
                        )
                        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
                        st.markdown("<div class='hj-card-label'>Estimated estradiol level</div>", unsafe_allow_html=True)
                        st.markdown(
                            f"<div class='hj-big-number'>{result['estradiol_estimate_pg_ml']} "
                            f"<span style='font-size:1rem;color:{theme.MUTED};'>pg/mL</span></div>",
                            unsafe_allow_html=True,
                        )

                    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
                    st.markdown("<div class='hj-card-label'>Confidence by category</div>", unsafe_allow_html=True)
                    conf = result["menopause_stage_confidence"]
                    fig_conf = go.Figure(
                        go.Bar(
                            x=list(conf.values()), y=[k.capitalize() for k in conf.keys()],
                            orientation="h",
                            marker_color=[theme.STAGE_COLORS.get(k, theme.PLUM) for k in conf.keys()],
                            text=[f"{v*100:.0f}%" for v in conf.values()], textposition="outside",
                        )
                    )
                    fig_conf.update_layout(
                        template="plotly_white",
                        font=dict(family="Manrope, sans-serif", color=theme.INK),
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                        xaxis=dict(range=[0, 1], tickformat=".0%"),
                        margin=dict(l=10, r=10, t=10, b=10), height=210,
                    )
                    st.plotly_chart(fig_conf, use_container_width=True)
                    st.caption(
                        "Estimates come from the models trained on the open benchmark dataset in "
                        "this repo. They reflect patterns in wearable and symptom signals, not a "
                        "laboratory measurement, and should not be used to make medical decisions "
                        "on their own."
                    )

        if len(journal) >= 5:
            st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown("<div class='hj-card-label'>Observed pattern</div>", unsafe_allow_html=True)
                st.markdown("<div class='hj-card-title'>📌 What your data shows</div>", unsafe_allow_html=True)
                corr = journal["sleep_hours"].corr(journal["symptom_fatigue"])
                if pd.notna(corr) and abs(corr) >= 0.3:
                    direction = "lower" if corr < 0 else "higher"
                    st.markdown(
                        f'<div class="hj-note">Across your {len(journal)} check-ins, nights with less '
                        f"sleep tend to line up with {direction} next-day fatigue "
                        f"(correlation: {corr:.2f}). Keep logging to sharpen this pattern.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="hj-note">No strong sleep–fatigue pattern yet in your check-ins — '
                        "keep logging daily and this card will surface patterns as they emerge.</div>",
                        unsafe_allow_html=True,
                    )

st.divider()
st.caption(
    "Built for Hack-Nation Challenge 05 · Foundation Models for Women's Hormonal Health · "
    "Open-source scaffold — see README for how to plug in real data (NHANES, mcPHASES)."
)
