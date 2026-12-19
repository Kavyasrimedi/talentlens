# TalentLens: Explainable Candidate Ranking System

TalentLens ranks candidate profiles against a predefined **Senior AI Engineer** job description and explains every rank.
It is rule-based and CPU-only: no ML models, no LLM calls, no database. The same input always produces the same ranking.

## What it does

1. **Hard filters** remove profiles that clearly cannot fit (unrelated career, experience out of range, IT-services-only or research-only careers).
2. **Profile consistency validation** excludes profiles whose claims contradict each other (for example, more years of experience than the career dates allow).
3. **Weighted scoring** rates title, skills (by evidence strength), experience band and company history out of 100.
4. **Behavioural adjustment** scales the score by availability and engagement signals (multiplier 0.5 to 1.2).
5. **Top-100 ranking** with a plain-English explanation, score breakdown and CSV export.

## Quick start

Requires Python 3.9+.

```bash
python -m venv venv
venv\Scripts\activate            # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, keep **Use the bundled sample** selected and press **Run ranking**.
To rank the full dataset, choose **Upload a file** and select `candidates.jsonl` (about 490 MB, ranks in a few seconds).

**Command line** (same engine, writes a CSV):

```bash
python rank.py --candidates data/candidates.jsonl --out ranked_candidates.csv
```

**Tests:**

```bash
python -m unittest discover tests
```

## Project structure

```
app.py               Flask server (dashboard + /api/rank)
rank.py              command-line runner
engine/              ranking engine (see PROJECT_GUIDE.md)
templates/ static/   dashboard: HTML, CSS, vanilla JavaScript
data/                bundled sample (the full dataset is not included)
tests/               unit tests
```

## Dataset

Candidate profiles and the job description come from a synthetic dataset provided by **Redrob AI**.
`data/sample_candidates.json` is a 360-profile subset of it (random profiles, extra role-relevant profiles, and the 10 profiles that fail validation, so the demo shows every stage).
Check the dataset's terms before publishing this repository; if in doubt, delete the sample file and use the upload option.

## Future scope (not implemented)

- Dynamic job description input (extract requirements from pasted JD text)
- PDF / DOCX resume parsing
- Real-time ranking of newly uploaded profiles

See [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for the scoring formula, design decisions and limitations.
