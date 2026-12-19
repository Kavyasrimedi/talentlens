"""Stage 2 - profile consistency validation.

Looks for contradictions inside a profile (for example claiming 15 years of
experience when the first job started 4 years ago). Two outcomes:
  * hard contradiction -> penalty 1.0, the candidate is excluded from ranking
  * soft warnings      -> penalty between 0 and 1, which scales the final score down
"""
from .jd_config import REFERENCE_DATE
from .utils import num, parse_date


def check_experience_vs_dates(candidate):
    """Claimed years of experience vs. what the earliest job start date allows."""
    claimed = num(candidate["profile"].get("years_of_experience"))
    starts = [parse_date(r.get("start_date")) for r in candidate.get("career_history") or []]
    starts = [s for s in starts if s]
    if not starts or claimed == 0:
        return 0.0
    possible = (REFERENCE_DATE - min(starts)).days / 365.25
    gap = claimed - possible
    if gap > 7:
        return 1.0                 # mathematically impossible: hard contradiction
    if gap > 4:
        return 0.6
    if gap > 2:
        return 0.2
    return 0.0


def check_implausible_tenure(candidate):
    """A single role lasting 15-20+ years is not credible for this dataset."""
    longest = max((num(r.get("duration_months")) for r in candidate.get("career_history") or []),
                  default=0)
    if longest > 240:
        return 1.0
    return 0.5 if longest > 180 else 0.0


def check_role_overlaps(candidate):
    """More than 6 months of overlap between consecutive roles."""
    periods = []
    for r in candidate.get("career_history") or []:
        start = parse_date(r.get("start_date"))
        end = parse_date(r.get("end_date")) or REFERENCE_DATE   # no end date = current job
        if start and end > start:
            periods.append((start, end))
    periods.sort()
    worst = max(((a_end - b_start).days / 30 for (_, a_end), (b_start, _) in zip(periods, periods[1:])),
                default=0)
    if worst > 12:
        return 0.8
    return 0.4 if worst > 6 else 0.0


def check_skill_inflation(candidate):
    """Unusually many skills, expert ratings or endorsements (limits set from dataset maxima)."""
    skills = candidate.get("skills") or []
    if not skills:
        return 0.0
    experts = sum(1 for s in skills if s.get("proficiency") == "expert")
    avg_endorsements = sum(num(s.get("endorsements")) for s in skills) / len(skills)
    penalty = (0.3 if len(skills) > 20 else 0) + (0.4 if experts > 10 else 0) \
        + (0.3 if avg_endorsements > 30 else 0)
    return min(penalty, 1.0)


# Soft checks and how much each one counts towards the penalty.
SOFT_CHECKS = {
    "experience claim vs career dates": (check_experience_vs_dates, 0.20),
    "overlapping roles": (check_role_overlaps, 0.35),
    "implausible tenure": (check_implausible_tenure, 0.30),
    "inflated skill list": (check_skill_inflation, 0.15),
}


def check_consistency(candidate):
    """Return {'penalty': 0-1, 'excluded': bool, 'flags': [names of triggered checks]}."""
    results = {name: fn(candidate) for name, (fn, _) in SOFT_CHECKS.items()}
    flags = [name for name, value in results.items() if value > 0]
    # Hard override: one impossible claim is enough, it is not averaged with the rest.
    if results["experience claim vs career dates"] == 1.0 or results["implausible tenure"] == 1.0:
        return {"penalty": 1.0, "excluded": True, "flags": flags}
    penalty = sum(results[name] * weight for name, (_, weight) in SOFT_CHECKS.items())
    return {"penalty": round(min(penalty, 1.0), 4), "excluded": False, "flags": flags}
