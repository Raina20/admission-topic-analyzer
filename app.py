"""
app.py - MBBS Admission Study Planner (Streamlit web app).

Run it on your PC from the project folder:
    streamlit run app.py

Key idea: every click re-runs this file top to bottom.
st.session_state is the app's memory between those re-runs
(the finished chapters and the student's study queue live there).
"""
import math
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).parent / "data" / "topics.db"
SUBJECT_COLORS = {"Biology": "#257de0", "Chemistry": "#f47230", "Physics": "#00b894",
                  "English": "#f2a600", "GK": "#ee7fac"}
SUBJECTS = list(SUBJECT_COLORS)
SCIENCE = ["Biology", "Chemistry", "Physics"]
color_scale = alt.Scale(domain=SUBJECTS, range=list(SUBJECT_COLORS.values()))

st.set_page_config(page_title="MBBS Admission Study Planner", page_icon="🩺", layout="wide")

# ---------- Small bit of CSS for the header and the subject "pills" ----------
st.markdown("""
<style>
.hero {padding: 1.4rem 1.6rem; border-radius: 14px; margin-bottom: 1rem;
       background: linear-gradient(120deg, #e8f1fc 0%, #eefaf6 100%);}
.hero h1 {margin: 0; font-size: 2rem; color: #191919;}
.hero p {margin: .35rem 0 0; color: #444; font-size: 1.02rem;}
.pill {display: inline-block; padding: 1px 9px; border-radius: 999px; font-size: .78rem;
       color: #191919; border: 1px solid; margin-right: 4px; white-space: nowrap;}
.badge {display: inline-block; padding: 1px 8px; border-radius: 6px; font-size: .75rem;
        background: #fff4e5; color: #191919; margin-left: 4px; white-space: nowrap;}
.rank {font-size: 1.15rem; font-weight: 700; color: #666; padding-top: .2rem;}
.chap {font-weight: 600; font-size: 1rem; color: #191919;}
.gain {font-weight: 700; color: #191919; padding-top: .2rem;}
div[data-testid="stMetricValue"] {font-size: 1.9rem;}
</style>
""", unsafe_allow_html=True)


def pill(subject):
    c = SUBJECT_COLORS[subject]
    return f'<span class="pill" style="background:{c}22;border-color:{c}">{subject}</span>'


# ---------- 1. Load data (cached: runs once, not on every click) ----------
@st.cache_data
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        q = pd.read_sql("""
            SELECT q.id, q.year, q.subject, c.chapter_id
            FROM questions q JOIN chapters c ON q.chapter_id = c.chapter_id
        """, conn)
        ch = pd.read_sql("SELECT * FROM chapters", conn)
    return q, ch


df, chapters = load_data()
all_years = sorted(df["year"].unique())
N_EXAMS = len(all_years)

# Weight of every chapter = how many past questions came from it
stats = df.groupby("chapter_id").agg(questions=("id", "count"), years_asked=("year", "nunique"))
chapters = chapters.merge(stats, on="chapter_id", how="left").fillna({"questions": 0, "years_asked": 0})
chapters[["questions", "years_asked"]] = chapters[["questions", "years_asked"]].astype(int)
chapters = chapters.sort_values(["questions", "years_asked"], ascending=False).reset_index(drop=True)
RECOMMENDED = chapters["chapter_id"].tolist()          # best-first order
INFO = chapters.set_index("chapter_id")

# ---------- 2. App memory: finished chapters + the student's queue ----------
# Both are also written into the page link, so bookmarking the page saves progress.
if "done" not in st.session_state:
    st.session_state.done = [x for x in st.query_params.get("done", "").split(",") if x in INFO.index]
if "queue" not in st.session_state:
    saved_q = [x for x in st.query_params.get("q", "").split(",") if x in INFO.index]
    st.session_state.queue = saved_q + [c for c in RECOMMENDED if c not in saved_q]


def save():
    st.query_params["done"] = ",".join(st.session_state.done)
    st.query_params["q"] = ",".join(st.session_state.queue)


# Button actions ("callbacks") - each one changes the memory, then Streamlit re-runs.
def move(cid, step, visible):
    """Move a chapter up (step=-1) or down (step=+1) among the visible queue items."""
    i = visible.index(cid)
    j = i + step
    if 0 <= j < len(visible):
        q = st.session_state.queue
        a, b = q.index(visible[i]), q.index(visible[j])
        q[a], q[b] = q[b], q[a]
        save()


def to_end(cid):
    st.session_state.queue.remove(cid)
    st.session_state.queue.append(cid)
    save()


def pin_to_top(cid):
    if cid:
        st.session_state.queue.remove(cid)
        st.session_state.queue.insert(0, cid)
        save()


def mark_done(cid):
    if cid not in st.session_state.done:
        st.session_state.done.append(cid)
    save()


def undo_done(cid):
    st.session_state.done.remove(cid)
    save()


def reset_order():
    st.session_state.queue = RECOMMENDED.copy()
    save()


def reset_all():
    st.session_state.done = []
    st.session_state.queue = RECOMMENDED.copy()
    save()


# ---------- 3. Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    subjects = st.multiselect("Subjects I'm preparing", SUBJECTS, default=SCIENCE)
    bangla = st.toggle("বাংলা অধ্যায়ের নাম (Bangla names)", value=False)
    st.divider()
    st.caption("💾 Your progress is saved in this page's link. **Bookmark it** to come back later.")
    st.button("🗑️ Start over", on_click=reset_all, width="stretch")

name_col = "chapter_bn" if bangla else "chapter_en"
NAME = INFO[name_col]

# ---------- 4. Header ----------
st.markdown("""
<div class="hero">
  <h1>🩺 MBBS Admission Study Planner</h1>
  <p>Built from <b>567 real questions</b> from 6 past MBBS admission tests (2018-19 to 2025-26).
  Tick what you've finished, arrange your study queue, and see how ready you are.</p>
</div>""", unsafe_allow_html=True)

if not subjects:
    st.warning("Pick at least one subject in the sidebar to begin.")
    st.stop()

# Everything below only looks at the chosen subjects
mine = chapters[chapters["subject"].isin(subjects)].copy()
total_q = mine["questions"].sum()
mine["share"] = 100 * mine["questions"] / total_q
SHARE = mine.set_index("chapter_id")["share"]
done = [c for c in st.session_state.done if c in SHARE.index]
queue = [c for c in st.session_state.queue if c in SHARE.index and c not in done]
covered = SHARE[done].sum()

# ---------- 5. Progress panel (always visible) ----------
with st.container(border=True):
    left, right = st.columns([1.1, 1.4], gap="large")
    with left:
        st.metric("Past questions you've covered", f"{covered:.0f}%")
        st.progress(min(covered / 100, 1.0))
        a, b = st.columns(2)
        a.metric("Chapters finished", f"{len(done)} / {len(mine)}")
        b.metric("🔥 Always-asked left",
                 int(((mine["years_asked"] == N_EXAMS) & ~mine["chapter_id"].isin(done)).sum()),
                 help=f"Chapters asked in all {N_EXAMS} exams.")
    with right:
        st.markdown("**By subject**")
        for s in subjects:
            sm = mine[mine["subject"] == s]
            s_cov = 100 * sm.loc[sm["chapter_id"].isin(done), "questions"].sum() / max(sm["questions"].sum(), 1)
            st.markdown(f"{pill(s)} {s_cov:.0f}% covered · "
                        f"{int(sm['chapter_id'].isin(done).sum())}/{len(sm)} chapters",
                        unsafe_allow_html=True)
            st.progress(min(s_cov / 100, 1.0))

tab_queue, tab_check, tab_goal, tab_explore = st.tabs(
    ["📋 My study queue", "📚 All chapters", "🎯 Goal planner", "📊 Explore the data"])

# =====================================================================
# TAB 1: the study queue - reorder, skip, pin, mark done
# =====================================================================
with tab_queue:
    if not queue:
        st.balloons()
        st.success("You've finished every chapter in your subjects. Time for full mock tests! 🎉")
    else:
        st.markdown("Your chapters in study order. We start with the ones that gave the most past "
                    "questions, but **it's your plan**: move chapters up or down, skip one for later, "
                    "or pin any chapter to the top.")
        c1, c2, c3 = st.columns([2.2, 1, 1])
        pick = c1.selectbox("📌 Pin a chapter to study next", [""] + queue,
                            format_func=lambda c: "Choose a chapter…" if c == "" else
                            f"{NAME[c]} ({INFO.loc[c, 'subject']})", key="pick")
        c2.button("📌 Pin to top", on_click=pin_to_top, args=(pick,), disabled=not pick,
                  width="stretch")
        c3.button("↺ Recommended order", on_click=reset_order, width="stretch",
                  help="Put the queue back in best-first order.")

        show = st.select_slider("Show", options=[5, 10, 20, len(queue)] if len(queue) > 20 else [len(queue)],
                                value=min(10, len(queue)) if len(queue) > 20 else len(queue),
                                format_func=lambda n: f"{n} chapters") if len(queue) > 5 else len(queue)
        visible = queue[:show]
        running = covered
        for rank, cid in enumerate(visible, start=1):
            r = INFO.loc[cid]
            running += SHARE[cid]
            with st.container(border=True):
                cols = st.columns([0.35, 4.2, 1.2], vertical_alignment="center")
                cols[0].markdown(f'<div class="rank">{rank}</div>', unsafe_allow_html=True)
                hot = '<span class="badge">🔥 every year</span>' if r["years_asked"] == N_EXAMS else ""
                cols[1].markdown(
                    f'<div class="chap">{NAME[cid]}</div>{pill(r["subject"])}'
                    f'<span style="font-size:.8rem;color:#666">asked in {r["years_asked"]}/{N_EXAMS} exams</span>{hot}',
                    unsafe_allow_html=True)
                cols[2].markdown(f'<div class="gain">+{SHARE[cid]:.1f}%</div>'
                                 f'<span style="font-size:.75rem;color:#666">→ {running:.0f}% total</span>',
                                 unsafe_allow_html=True)
                # A horizontal row of buttons under the chapter, so it fits on phones too
                with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
                    st.button("", icon=":material/arrow_upward:", key=f"up_{cid}", on_click=move,
                              args=(cid, -1, visible), disabled=rank == 1, help="Move up")
                    st.button("", icon=":material/arrow_downward:", key=f"dn_{cid}", on_click=move,
                              args=(cid, 1, visible), disabled=rank == len(visible), help="Move down")
                    st.button("", icon=":material/skip_next:", key=f"skip_{cid}", on_click=to_end,
                              args=(cid,), help="Skip for now (move to the end)")
                    st.button("Done", icon=":material/check:", key=f"done_{cid}", on_click=mark_done,
                              args=(cid,), type="primary")

    if done:
        with st.expander(f"✅ Finished chapters ({len(done)})"):
            for cid in done:
                a, b = st.columns([6, 1], vertical_alignment="center")
                a.markdown(f"{NAME[cid]} {pill(INFO.loc[cid, 'subject'])}", unsafe_allow_html=True)
                b.button("Undo", key=f"undo_{cid}", on_click=undo_done, args=(cid,), width="stretch")

# =====================================================================
# TAB 2: tick-box list of every chapter, grouped by subject
# =====================================================================
with tab_check:
    st.caption("Quick way to tick many chapters at once. Changes show up in your queue straight away.")
    for s in subjects:
        sm = mine[mine["subject"] == s]
        with st.expander(f"{s}: {int(sm['chapter_id'].isin(done).sum())}/{len(sm)} done",
                         expanded=(s == subjects[0])):
            table = pd.DataFrame({
                "Done": sm["chapter_id"].isin(done).values,
                "Chapter": [NAME[c] for c in sm["chapter_id"]],
                "Paper": sm["paper"].fillna("").values,
                "Past questions": sm["questions"].values,
                "Exams asked in": sm["years_asked"].values})
            edited = st.data_editor(
                table, key=f"editor_{s}_{len(done)}", hide_index=True, width="stretch",
                disabled=["Chapter", "Paper", "Past questions", "Exams asked in"],
                column_config={
                    "Done": st.column_config.CheckboxColumn(width="small"),
                    "Past questions": st.column_config.ProgressColumn(
                        min_value=0, max_value=int(chapters["questions"].max()), format="%d")})
            new_done = set(sm.loc[edited["Done"].values, "chapter_id"])
            old_done = set(sm.loc[sm["chapter_id"].isin(done), "chapter_id"])
            if new_done != old_done:
                st.session_state.done = [c for c in st.session_state.done if c not in old_done] + \
                                        [c for c in sm["chapter_id"] if c in new_done]
                save()
                st.rerun()

# =====================================================================
# TAB 3: goal planner - follows the student's own queue order
# =====================================================================
with tab_goal:
    g1, g2 = st.columns(2)
    target = g1.slider("🎯 I want to cover this much of past questions", 30, 100, 70, step=5,
                       format="%d%%")
    days = g2.number_input("📅 Days left until the exam", min_value=1, max_value=365, value=30)

    plan = pd.DataFrame({"chapter_id": queue})
    plan["share"] = plan["chapter_id"].map(SHARE)
    plan["running"] = covered + plan["share"].cumsum()
    need = plan[plan["running"].shift(fill_value=covered) < target]

    if covered >= target:
        st.success(f"You've already covered {covered:.0f}%. Raise your target! 💪")
    else:
        weeks = max(1, math.ceil(days / 7))
        per_week = math.ceil(len(need) / weeks)
        k1, k2, k3 = st.columns(3)
        k1.metric("Chapters still needed", len(need))
        k2.metric("Chapters per week", per_week)
        k3.metric("You'll reach", f"{need['running'].iloc[-1]:.0f}%" if len(need) else f"{covered:.0f}%")
        st.caption("This plan follows **your study queue order**. Change the order in the 📋 tab and the plan updates.")

        curve = pd.DataFrame({"chapters": range(0, len(plan) + 1),
                              "coverage": [covered] + plan["running"].tolist()})
        line = alt.Chart(curve).mark_line(strokeWidth=2, color="#257de0").encode(
            x=alt.X("chapters:Q", title="More chapters studied (in your queue order)"),
            y=alt.Y("coverage:Q", title="% of past questions covered", scale=alt.Scale(domain=[0, 100])),
            tooltip=[alt.Tooltip("chapters:Q", title="Chapters"),
                     alt.Tooltip("coverage:Q", title="Coverage %", format=".0f")])
        goal = alt.Chart(pd.DataFrame({"y": [target]})).mark_rule(
            strokeDash=[4, 4], color="#888888").encode(y="y:Q")
        st.altair_chart((line + goal).properties(height=260), width="stretch")

        plan_table = pd.DataFrame({
            "Week": [i // per_week + 1 for i in range(len(need))],
            "Chapter": [NAME[c] for c in need["chapter_id"]],
            "Subject": [INFO.loc[c, "subject"] for c in need["chapter_id"]],
            "Adds %": need["share"].round(1).values,
            "Total after %": need["running"].round(0).astype(int).values})
        for w, wk in plan_table.groupby("Week"):
            with st.expander(f"Week {w}: {len(wk)} chapters → {wk['Total after %'].iloc[-1]}% covered",
                             expanded=(w == 1)):
                st.dataframe(wk.drop(columns="Week"), hide_index=True, width="stretch")
        st.download_button("⬇️ Download my plan (CSV)", plan_table.to_csv(index=False).encode("utf-8-sig"),
                           "my_study_plan.csv", "text/csv")

# =====================================================================
# TAB 4: the original analysis charts
# =====================================================================
with tab_explore:
    years = st.multiselect("Exam years", all_years, default=all_years)
    ef = df[df["subject"].isin(subjects) & df["year"].isin(years)]
    if ef.empty:
        st.warning("Pick at least one year.")
    else:
        per_chapter = (ef.groupby("chapter_id").agg(questions=("id", "count"),
                                                     years_asked=("year", "nunique"))
                         .reset_index().sort_values(["questions", "years_asked"], ascending=False))
        per_chapter["subject"] = per_chapter["chapter_id"].map(INFO["subject"])
        per_chapter["chapter"] = per_chapter["chapter_id"].map(NAME)
        st.subheader("Most-asked chapters")
        top_n = st.slider("How many chapters to show", 5, 30, 15)
        top = per_chapter.head(top_n)
        order = top["chapter"].tolist()
        base = alt.Chart(top).encode(
            x=alt.X("questions:Q", title="Questions"),
            y=alt.Y("chapter:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)))
        bars = base.mark_bar(cornerRadiusEnd=4, height=16).encode(
            color=alt.Color("subject:N", scale=color_scale, title="Subject"),
            tooltip=[alt.Tooltip("chapter:N", title="Chapter"), "subject", "questions",
                     alt.Tooltip("years_asked:Q", title="Exams asked in")])
        labels = base.mark_text(align="left", dx=4, color="#666666").encode(text="questions:Q")
        st.altair_chart((bars + labels).properties(height=top_n * 26), width="stretch")

        st.subheader("How consistent is each chapter, year by year?")
        st.caption("Darker = more questions in that exam.")
        sel = ef[ef["chapter_id"].isin(top["chapter_id"])].copy()
        sel["chapter"] = sel["chapter_id"].map(NAME)
        heat = (pd.crosstab(sel["chapter"], sel["year"])
                  .reindex(columns=[y for y in all_years if y in years], fill_value=0)
                  .reset_index().melt(id_vars="chapter", var_name="year", value_name="questions"))
        heatmap = alt.Chart(heat).mark_rect(stroke="white", strokeWidth=2).encode(
            x=alt.X("year:N", title=None, sort=all_years),
            y=alt.Y("chapter:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
            color=alt.Color("questions:Q", scale=alt.Scale(scheme="blues"), title="Questions"),
            tooltip=[alt.Tooltip("chapter:N", title="Chapter"), "year", "questions"])
        st.altair_chart(heatmap.properties(height=top_n * 26), width="stretch")

with st.expander("ℹ️ About the data and its limits"):
    st.markdown("""
- **Source:** past MBBS admission question papers (2018-19 to 2025-26), read with OCR.
  2023-24 and 2024-25 papers were not available.
- **Tagging:** each question was mapped to an HSC chapter (NCTB syllabus). Tags were assigned
  automatically, then reviewed by hand; doubtful ones were checked against HSC chapter guides.
- **Coverage %** = share of past questions (in your chosen subjects) that came from chapters you finished.
  Past patterns are a guide, not a guarantee of what will be asked next.
- Full question text is not published; only tags and counts.
""")
