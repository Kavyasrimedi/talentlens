"""Stage 4 - behavioural adjustment from platform activity.

Fit says who could do the job; these signals say who is reachable and engaged.
The result is a multiplier between 0.5 and 1.2 applied to the fit score, so
it nudges the ranking but cannot turn a weak fit into a strong one.
"""
from .jd_config import MULTIPLIER_MAX, MULTIPLIER_MIN, REFERENCE_DATE, SIGNAL_WEIGHTS
from .utils import num, parse_date


def _clip(x):
    return max(0.0, min(1.0, x))


def _step(value, limits, scores):
    """Return scores[i] for the first limit >= value; the last score otherwise."""
    for limit, score in zip(limits, scores):
        if value <= limit:
            return score
    return scores[-1]


def compute_signal_multiplier(candidate):
    """Return {'scores': {signal: 0-1}, 'multiplier': 0.5-1.2}. Missing data scores neutral."""
    sig = candidate.get("redrob_signals") or {}
    last_active = parse_date(sig.get("last_active_date"))
    days_idle = max((REFERENCE_DATE - last_active).days, 0) if last_active else None
    assessments = [num(v) for v in (sig.get("skill_assessment_scores") or {}).values()]

    scores = {
        "open_to_work": 1.0 if sig.get("open_to_work_flag") else 0.3,
        # JD prefers sub-30-day notice; longer notice raises the bar
        "notice_period": _step(num(sig.get("notice_period_days"), 90), [30, 60, 90], [1.0, 0.7, 0.5, 0.2]),
        "relocation": 1.0 if sig.get("willing_to_relocate") else 0.6,
        "recency": 0.5 if days_idle is None else _step(days_idle, [7, 30, 90, 180], [1.0, 0.85, 0.6, 0.35, 0.1]),
        "response_rate": _clip(num(sig.get("recruiter_response_rate"), 0.5)),
        "response_speed": _step(num(sig.get("avg_response_time_hours"), 48), [4, 24, 72], [1.0, 0.8, 0.5, 0.2]),
        "interview_completion": _clip(num(sig.get("interview_completion_rate"), 0.5)),
        "profile_completeness": _clip(num(sig.get("profile_completeness_score"), 50) / 100),
        "verified_contact": 1.0 if sig.get("verified_email") and sig.get("verified_phone") else 0.5,
        "github_activity": _clip(num(sig.get("github_activity_score")) / 100),
        "skill_assessments": _clip(sum(assessments) / len(assessments) / 100) if assessments else 0.5,
    }
    weighted = sum(scores[k] * w for k, w in SIGNAL_WEIGHTS.items())     # 0-1
    multiplier = MULTIPLIER_MIN + weighted * (MULTIPLIER_MAX - MULTIPLIER_MIN)
    return {"scores": {k: round(v, 3) for k, v in scores.items()}, "multiplier": round(multiplier, 4)}
