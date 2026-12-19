# TalentLens project guide

## Module responsibilities

| File | Responsibility |
|---|---|
| `engine/jd_config.py` | Every job-description rule: skill groups, title tiers, point values, signal weights, fixed reference date. Edit here to change the role. |
| `engine/filters.py` | Stage 1. Hard filters that remove clear mismatches. |
| `engine/validation.py` | Stage 2. Finds contradictions inside a profile; returns a penalty and the list of triggered checks. |
| `engine/scoring.py` | Stage 3. Fit score out of 100 in four components. |
| `engine/signals.py` | Stage 4. Behavioural multiplier from platform activity. |
| `engine/reasoning.py` | Builds the explanation text from values already computed. |
| `engine/pipeline.py` | Connects the stages, reads `.json`/`.jsonl`, ranks, writes CSV. |
| `engine/utils.py` | Tiny shared helpers (text normalising, safe numbers, dates). |
| `app.py` | Flask routes: dashboard, role summary, ranking endpoint. |
| `rank.py` | Command-line wrapper around the same pipeline. |
| `static/app.js` | Dashboard behaviour: upload, run, table, details, CSV download. |

## Execution flow

```
file or sample -> iter_candidates (one profile at a time)
   -> apply_all_filters ............ removed? stop
   -> check_consistency ............ hard contradiction? exclude
   -> compute_raw_score ............ title + skills + experience + company
   -> compute_signal_multiplier .... 0.5 to 1.2
   -> final score = fit x (1 - penalty) x multiplier
keep the best few hundred as it streams -> sort -> top 100 -> reasoning text -> JSON / CSV
```

Profiles are processed one at a time and only the best few hundred are kept, so memory stays small even for the full 100,000-profile file.

## Scoring formula

```
fit    = title (max 30) + skills (max 40) + experience (max 15) + company history (max 15)
final  = fit x (1 - consistency penalty) x behaviour multiplier
```

- **Title:** tier 1 (target role) 30, tier 2 (related) 18, tier 3 (general engineering) 8, otherwise 0. Exact match against the dataset's titles.
- **Skills:** skills are grouped into areas the JD asks for (retrieval, vector search, ranking, Python...). Each skill's evidence is `0.5 x proficiency + 0.3 x min(endorsements/30, 1) + 0.2 x min(months used/36, 1)`. Must-have areas share 32 points, nice-to-have areas 8. Synonyms in one area count once.
- **Experience:** 15 points inside 4-10 years, then 3 points lost per year below and 2 per year above.
- **Company history:** share of real employers that are not IT-services firms: 80%+ gives 15, 50%+ gives 10, 20%+ gives 5, otherwise 2.
- **Multiplier:** `0.5 + 0.7 x weighted signal score`, where the 11 signals (open to work, notice period, recency, response rate...) are each scored 0 to 1.

### Worked example (CAND_0018499, rank 1 on the full dataset)

| Step | Value |
|---|---|
| Title: Senior Machine Learning Engineer (tier 1) | 30.0 |
| Skills: Embeddings, Milvus, Information Retrieval, Learning to Rank, Deep Learning, RAG and others | 27.7 |
| Experience: 7.2 years, inside the ideal band | 15.0 |
| Company history: all product companies | 15.0 |
| **Fit score** | **87.7** |
| Consistency penalty: no contradictions | x 1.00 |
| Behaviour: weighted signals 0.857, so 0.5 + 0.7 x 0.857 | x 1.0997 |
| **Final score** | **87.7 x 1.00 x 1.0997 = 96.44** |

## Design decisions

- **Rules instead of a model.** The JD warns against keyword and similarity matching, and a rules pipeline can state exactly why each candidate ranked where they did. It also runs on a laptop CPU with no training data.
- **Skills scored by evidence, not presence.** A skill with no endorsements and one month of use earns almost nothing, so a keyword-stuffed profile cannot outrank real experience.
- **Hard contradictions exclude; soft ones penalise.** Claiming 15 years of experience when the first job started 4 years ago cannot be explained innocently. Smaller oddities (overlapping roles, inflated skill lists) only reduce the score.
- **Career history checks use job titles, not descriptions.** Free text such as "wrote about AI/ML topics" is not evidence of ML work. Whole-word matching avoids false hits like "ai" inside "maintained".
- **Fixed reference date** (`2026-06-01`) instead of today's date, so results never change from day to day.
- **Deterministic ties.** Equal scores are ordered by candidate id.
- **Explanations built from computed values.** The text cannot mention a skill the profile does not have.

## Limitations

- **Weights are judgement calls.** They are not validated against hiring outcomes, and there are no accuracy metrics (such as NDCG) because there is no labelled data.
- **Tuned to this dataset's vocabulary.** Titles and skills are matched by exact name; names the dataset does not use score zero. Validation thresholds come from this data's observed values and may miss other kinds of fabricated profiles.
- **Parts of the JD are not modelled:** evaluation-framework experience (no matching skill exists in the data), recent LangChain-only experience, no coding in 18+ months, frequent title-hopping, computer-vision-only profiles, and location fit (relocation willingness is used, city is not).
- **One fixed job description.** Changing the role means editing `jd_config.py`.
- **The overlap check** compares consecutive roles only.
- **The Flask server** is the development server: single user, no authentication, synchronous processing, 600 MB upload cap.
