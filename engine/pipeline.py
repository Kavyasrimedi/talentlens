"""Runs the full ranking flow: read -> filter -> validate -> score -> adjust -> rank -> explain.

Used by both the Flask app and the command-line script, so they always agree.
"""
import csv
import io
import json
import time

from .filters import apply_all_filters
from .jd_config import TOP_N
from .reasoning import generate_reasoning
from .scoring import compute_raw_score
from .signals import compute_signal_multiplier
from .validation import check_consistency

CSV_COLUMNS = ["rank", "candidate_id", "current_title", "years_of_experience", "location",
               "final_score", "raw_score", "consistency_penalty", "behaviour_multiplier",
               "title_score", "skills_score", "experience_score", "company_score", "reasoning"]


def iter_candidates(binary_stream):
    """Yield candidate dicts from a .jsonl stream (one JSON per line) or a .json array.
    Lines that are not valid JSON are yielded as None and counted as invalid."""
    text = io.TextIOWrapper(binary_stream, encoding="utf-8-sig")
    try:
        first = text.read(1)
        while first and first.isspace():
            first = text.read(1)
        if first == "[":
            yield from json.loads("[" + text.read())
            return
        line = first + text.readline() if first else ""
        while line:
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    yield None
            line = text.readline()
    finally:
        text.detach()          # leave the caller's stream open


def evaluate(candidate):
    """Send one candidate through every stage. Returns (status, record or None)."""
    if not apply_all_filters(candidate):
        return "filtered", None
    check = check_consistency(candidate)
    if check["excluded"]:
        return "inconsistent", None
    scoring = compute_raw_score(candidate)
    signals = compute_signal_multiplier(candidate)
    # The formula: fit score, reduced by any consistency penalty, adjusted by behaviour.
    final = round(scoring["raw_score"] * (1 - check["penalty"]) * signals["multiplier"], 4)
    return "scored", {"id": candidate["candidate_id"], "final": final, "candidate": candidate,
                      "scoring": scoring, "check": check, "signals": signals}


def _best(records, n):
    """Top n by score; ties broken by candidate id so output is deterministic."""
    return sorted(records, key=lambda r: (-r["final"], r["id"]))[:n]


def _to_result(rank, rec):
    p, s = rec["candidate"]["profile"], rec["scoring"]
    return {
        "rank": rank, "candidate_id": rec["id"], "current_title": p.get("current_title", ""),
        "years_of_experience": p.get("years_of_experience"), "location": p.get("location", ""),
        "final_score": rec["final"], "raw_score": s["raw_score"],
        "consistency_penalty": rec["check"]["penalty"],
        "behaviour_multiplier": rec["signals"]["multiplier"],
        "components": s["components"], "signal_scores": rec["signals"]["scores"],
        "matched_skills": s["matched_must"] + s["matched_nice"],
        "reasoning": generate_reasoning(rec["candidate"], s, rec["check"], rec["signals"]),
    }


def rank_candidates(candidates, top_n=TOP_N):
    """Rank an iterable of candidate dicts. Returns {'summary': {...}, 'results': [...]}."""
    started = time.time()
    counts = {"total": 0, "invalid": 0, "filtered": 0, "inconsistent": 0, "scored": 0}
    pool = []
    for candidate in candidates:
        counts["total"] += 1
        try:
            if not isinstance(candidate, dict):
                raise TypeError("not an object")
            status, record = evaluate(candidate)
        except (KeyError, TypeError, AttributeError, ValueError):
            counts["invalid"] += 1             # malformed record: skip it, keep going
            continue
        counts[status] += 1
        if record:
            pool.append(record)
            if len(pool) > top_n * 4:          # keep memory small on 100k-profile files
                pool = _best(pool, top_n)
    results = [_to_result(i, r) for i, r in enumerate(_best(pool, top_n), 1)]
    scores = [r["final_score"] for r in results]
    summary = {
        "total": counts["total"], "invalid": counts["invalid"],
        "removed_by_filters": counts["filtered"],
        "after_filters": counts["total"] - counts["invalid"] - counts["filtered"],
        "excluded_inconsistent": counts["inconsistent"], "scored": counts["scored"],
        "returned": len(results),
        "top_score": scores[0] if scores else 0,
        "average_score": round(sum(scores) / len(scores), 2) if scores else 0,
        "seconds": round(time.time() - started, 1),
    }
    return {"summary": summary, "results": results}


def to_csv(results):
    """CSV text for a result list (same columns in the app download and the CLI)."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for r in results:
        row = dict(r, **{f"{k}_score": v for k, v in r["components"].items()})
        writer.writerow([row[c] for c in CSV_COLUMNS])
    return out.getvalue()
