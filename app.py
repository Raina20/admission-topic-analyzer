"""
app.py - the Streamlit web app.

Run it on your PC from the project folder:
    streamlit run app.py
It opens in your browser. Every time you change a filter, Streamlit re-runs
this whole file from top to bottom - that's the main idea to understand.
"""
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).parent / "data" / "topics.db"
SUBJECT_COLORS = {"Biology": "#257de0", "Chemistry": "#f47230", "Physics": "#00b894",
                  "English": "#f2a600", "GK": "#ee7fac"}
SUBJECTS = list(SUBJECT_COLORS)
color_scale = alt.Scale(domain=SUBJECTS, range=list(SUBJECT_COLORS.values()))

st.set_page_config(page_title="MBBS Admission Topic Analyzer", page_icon="📊", layout="wide")


# ---------- 1. Load data (cached so it only runs once, not on every click) ----------
@st.cache_data
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql("""
            SELECT q.id, q.year, q.exam_year, q.subject, q.confidence,
                   c.chapter_id, c.paper, c.chapter_en, c.chapter_bn
            FROM questions q
            JOIN chapters c ON q.chapter_id = c.chapter_id
        """, conn)


df = load_data()
all_years = sorted(df["year"].unique())

# ---------- 2. Sidebar filters ----------
st.sidebar.header("Filters")
subjects = st.sidebar.multiselect("Subjects", SUBJECTS, default=["Biology", "Chemistry", "Physics"])
years = st.sidebar.multiselect("Exam years", all_years, default=all_years)
high_only = st.sidebar.checkbox("Only high-confidence tags", value=False,
                                help="Leaves out 21 questions whose OCR text was incomplete.")
bangla = st.sidebar.checkbox("Show chapter names in Bangla", value=False)
name_col = "chapter_bn" if bangla else "chapter_en"

f = df[df["subject"].isin(subjects) & df["year"].isin(years)]
if high_only:
    f = f[f["confidence"] == "high"]

# ---------- 3. Header and headline numbers ----------
st.title("📊 MBBS Admission Topic Analyzer")
st.write("Which HSC chapters come up most in Bangladesh's medical (MBBS) admission test? "
         "Built from past questions of the 2018-19 to 2025-26 exams.")

if f.empty:
    st.warning("No questions match these filters. Pick at least one subject and one year.")
    st.stop()

n_years = f["year"].nunique()
per_chapter = (f.groupby(["subject", "chapter_id", name_col])
                 .agg(questions=("id", "count"), years_asked=("year", "nunique"))
                 .reset_index()
                 .sort_values(["questions", "years_asked"], ascending=False))

c1, c2, c3, c4 = st.columns(4)
c1.metric("Questions", len(f))
c2.metric("Exams", n_years)
c3.metric("Chapters asked", per_chapter["chapter_id"].nunique())
c4.metric(f"Asked in all {n_years} exams", int((per_chapter["years_asked"] == n_years).sum()))

# ---------- 4. Top chapters bar chart ----------
st.subheader("Most-asked chapters")
top_n = st.slider("How many chapters to show", 5, 30, 15)
top = per_chapter.head(top_n)
order = top[name_col].tolist()          # the order we want: most-asked first
base = alt.Chart(top).encode(
    x=alt.X("questions:Q", title="Questions"),
    y=alt.Y(f"{name_col}:N", sort=order, title=None,
            axis=alt.Axis(labelLimit=320)))   # allow long chapter names
bars = base.mark_bar(cornerRadiusEnd=4, height=16).encode(
    color=alt.Color("subject:N", scale=color_scale, title="Subject"),
    tooltip=[alt.Tooltip(f"{name_col}:N", title="Chapter"), "subject",
             "questions", alt.Tooltip("years_asked:Q", title="Exams asked in")])
labels = base.mark_text(align="left", dx=4, color="#9a9a9a").encode(text="questions:Q")
st.altair_chart((bars + labels).properties(height=top_n * 26), width="stretch")

# ---------- 5. Heatmap: chapter x year ----------
st.subheader("How consistent is each chapter, year by year?")
st.caption("Darker = more questions in that exam. A row with no blanks means the chapter is asked every year.")
# crosstab fills missing (chapter, year) pairs with 0, so empty cells show as "0", not as gaps
sel_years = [y for y in all_years if y in years]
heat = (pd.crosstab(f[f["chapter_id"].isin(top["chapter_id"])][name_col],
                    f[f["chapter_id"].isin(top["chapter_id"])]["year"])
          .reindex(columns=sel_years, fill_value=0)
          .reset_index().melt(id_vars=name_col, var_name="year", value_name="questions"))
heatmap = (alt.Chart(heat)
           .mark_rect(stroke="white", strokeWidth=2)
           .encode(x=alt.X("year:N", title=None, sort=all_years),
                   y=alt.Y(f"{name_col}:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
                   color=alt.Color("questions:Q", scale=alt.Scale(scheme="blues"), title="Questions"),
                   tooltip=[alt.Tooltip(f"{name_col}:N", title="Chapter"), "year", "questions"]))
st.altair_chart(heatmap.properties(height=top_n * 26), width="stretch")

# ---------- 6. Study-priority table ----------
st.subheader("Study priority list")
st.caption("Sorted by how often each chapter was asked. 'Share' = % of that subject's questions.")
table = per_chapter.copy()
table["share_%"] = (100 * table["questions"]
                    / table.groupby("subject")["questions"].transform("sum")).round(1)
table = table.rename(columns={name_col: "chapter"})[
    ["subject", "chapter", "questions", "years_asked", "share_%"]]
st.dataframe(table, hide_index=True, width="stretch")
st.download_button("Download this table (CSV)", table.to_csv(index=False).encode("utf-8-sig"),
                   "study_priority.csv", "text/csv")

# ---------- 7. About ----------
with st.expander("About the data and its limits"):
    st.markdown("""
- **Source:** past MBBS admission question papers (2018-19 to 2025-26), read with OCR.
  2023-24 and 2024-25 papers were not available.
- **Tagging:** each question was mapped to an HSC chapter (NCTB syllabus). Tags were assigned
  automatically, then reviewed by hand; doubtful ones were checked against HSC chapter guides.
- **Small sample:** about 25 questions per subject per year, so year-to-year changes are hints, not proof.
- Full question text is not published; only tags and counts.
""")
