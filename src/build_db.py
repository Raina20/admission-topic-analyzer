"""
build_db.py - builds data/topics.db (a SQLite database) from the clean CSV files.

Run it from the project folder:
    python src/build_db.py

What is SQLite? A whole database stored in ONE file. No server, no password.
Python has it built in (the `sqlite3` module), so nothing extra to install.
"""
import sqlite3
from pathlib import Path

import pandas as pd

# 1. Work out where the files are.
#    Path(__file__) is this script; .parent.parent goes up to the project folder.
ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "topics.db"

# 2. Load the two clean tables with pandas.
chapters = pd.read_csv(PROCESSED / "chapters.csv")
questions = pd.read_csv(PROCESSED / "questions_clean.csv")
print(f"Loaded {len(chapters)} chapters and {len(questions)} questions")

# 3. Start fresh: delete an old database file if one exists.
#    (also remove the "-journal" helper file SQLite leaves if a write was interrupted)
for f in (DB_PATH, DB_PATH.with_name(DB_PATH.name + "-journal")):
    if f.exists():
        f.unlink()

# 4. Connect (this creates the file) and create the tables with SQL.
#    PRIMARY KEY = each value is unique. FOREIGN KEY = questions.chapter_id
#    must match a chapter_id in the chapters table.
conn = sqlite3.connect(DB_PATH)
conn.executescript("""
CREATE TABLE chapters (
    chapter_id  TEXT PRIMARY KEY,
    subject     TEXT NOT NULL,
    paper       TEXT,
    chapter_bn  TEXT,
    chapter_en  TEXT
);

CREATE TABLE questions (
    id          TEXT PRIMARY KEY,
    year        TEXT NOT NULL,
    exam_year   INTEGER NOT NULL,
    q_no        INTEGER NOT NULL,
    subject     TEXT NOT NULL,
    chapter_id  TEXT NOT NULL REFERENCES chapters(chapter_id),
    confidence  TEXT,
    tag_method  TEXT,
    source      TEXT
);
""")

# 5. Put the rows in. We only keep the columns that belong in each table
#    (chapter names live in `chapters`, so questions doesn't repeat them).
chapters[["chapter_id", "subject", "paper", "chapter_bn", "chapter_en"]].to_sql(
    "chapters", conn, if_exists="append", index=False)

q = questions.rename(columns={"chapter": "chapter_id"})
q[["id", "year", "exam_year", "q_no", "subject", "chapter_id",
   "confidence", "tag_method", "source"]].to_sql(
    "questions", conn, if_exists="append", index=False)
conn.commit()

# 6. Prove it works with a real SQL query: the 5 most-asked chapters.
top5 = pd.read_sql("""
    SELECT c.subject, c.chapter_en, COUNT(*) AS times_asked
    FROM questions q
    JOIN chapters c ON q.chapter_id = c.chapter_id
    GROUP BY c.chapter_id
    ORDER BY times_asked DESC
    LIMIT 5
""", conn)
conn.close()

print(f"Database saved to {DB_PATH}")
print("\nTop 5 most-asked chapters:")
print(top5.to_string(index=False))
