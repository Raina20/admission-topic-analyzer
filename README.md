# 📊 MBBS Admission Topic Analyzer

**Which HSC chapters come up most in Bangladesh's medical (MBBS) admission test?**
I collected the questions from six past exams, mapped each one to its chapter in the HSC syllabus, and built an interactive app that shows students where to focus.

🔗 **Live app:** https://mbbs-topic-analyzer.streamlit.app/

![App screenshot](images/app_screenshot.png)

---

## Why this project
Every year a huge number of students prepare for the MBBS admission test with a long syllabus and little time. Coaching centres share "important chapters" lists, but those lists rarely show the data behind them. This project answers the question with real numbers from past papers.

## Key findings
- **A small core comes up every year.** 12 chapters were asked in all 6 exams, including Blood and circulation, Respiration, Thermodynamics, Environmental chemistry and Liberation War history. A student short on time should start with these.
- **Chemistry is predictable, Biology isn't.** Environmental chemistry alone gives about 1 in 5 Chemistry questions. In Biology no single chapter gives more than 9%, so the whole book matters.
- **No chapter is safe to skip.** Every one of the 66 science chapters in the syllabus was asked at least once.
- **Organic chemistry may be growing.** It went from about 5% of Chemistry questions in 2018–2020 to about 24% in recent exams. With only around 25 Chemistry questions a year, this is a trend to watch, not a proven fact.
- **The exam format changed in 2025-26.** Physics dropped from 20 to 15 questions and general knowledge rose from 10 to 15.

![Top 15 chapters](images/top_chapters.png)

![Top chapters within each science subject](images/top_chapters_by_subject.png)

![Chapter by year heatmap](images/heatmap_chapter_year.png)

## How it works
```
Past question papers (scanned PDFs)
        │  OCR (Tesseract, Bangla + English)
        ▼
600 questions ──► subject + HSC chapter tags (66 chapters, NCTB syllabus)
        │  pandas cleaning              notebooks/01_cleaning.ipynb
        ▼
SQLite database (chapters + questions)  src/build_db.py
        │  SQL + pandas analysis        notebooks/02_analysis.ipynb
        ▼
Charts + Streamlit web app              app.py
```

## Tech stack
Python · pandas · SQL (SQLite) · matplotlib · Altair · Streamlit · Tesseract OCR · Git/GitHub

## Project structure
```
admission-topic-analyzer/
├── app.py                     # Streamlit web app
├── src/build_db.py            # builds data/topics.db from the clean CSVs
├── notebooks/
│   ├── 01_cleaning.ipynb      # cleaning and merging with pandas
│   └── 02_analysis.ipynb      # analysis and charts
├── data/
│   ├── processed/             # chapter list, tags, clean data (no question text)
│   └── topics.db              # SQLite database used by the app
├── images/                    # charts used in this README
└── requirements.txt
```

## Run it yourself
```bash
git clone https://github.com/Raina20/admission-topic-analyzer.git
cd admission-topic-analyzer
python -m venv .venv
.venv\Scripts\activate          # on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Data and limitations
- **Coverage:** 6 exams (2018-19 to 2025-26). The 2023-24 and 2024-25 papers were not available.
- **Source quality:** questions were read from scanned papers with OCR, so some text was lost. 33 unreadable fragments were removed, leaving 567 usable questions.
- **Tagging:** chapter tags were assigned automatically, then reviewed by hand. Doubtful tags were checked against HSC chapter guides, and 21 tags with missing context are marked as low confidence. Removing them does not change the top 10 chapters.
- **Small sample:** about 25 questions per subject per year, so year-to-year changes are hints, not proof.
- **Privacy:** the full question text is not published in this repo. Only tags and counts are shared.

## Author
**Raina Tabassum** · Computer Science, BRAC University

[LinkedIn](https://www.linkedin.com/in/raina-tabassum-7b9854393/) 

## License
MIT
