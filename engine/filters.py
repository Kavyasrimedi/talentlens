"""Stage 1 - hard filters.

Each function returns True when the candidate SURVIVES. A candidate is only
removed when we are sure they cannot fit; anything doubtful goes on to scoring.
"""
import re

from .jd_config import (DISQUALIFYING_TITLES, EXP_HARD_MAX, EXP_HARD_MIN, FILLER_COMPANIES,
                        IT_SERVICES_RE)
from .utils import norm, num

# Whole-word matching on purpose: plain substring checks made "ai" match words
# like "maintained". Only past job TITLES are checked, not descriptions, because
# a content writer's description can mention "AI/ML topics" without any ML work.
ML_HINT_RE = re.compile(
    r"\b(machine learning|ml|ai|nlp|deep learning|data science|neural|ranking|search|recommendation)\b")
RESEARCH_TITLE_RE = re.compile(r"\b(research|phd|intern|student|scholar)\b")
PRODUCTION_RE = re.compile(
    r"\b(production|deployed|launched|shipped|serving|real-time|live|scaled|millions|users)\b")


def passes_title_filter(candidate):
    """Drop clearly unrelated titles (HR, accounting...) unless their history shows ML work."""
    title = norm(candidate["profile"].get("current_title"))
    if not any(bad in title for bad in DISQUALIFYING_TITLES):
        return True
    for role in candidate.get("career_history") or []:
        if ML_HINT_RE.search(norm(role.get("title"))):
            return True            # unrelated title now, but a past role was in ML/AI/search
    return False


def passes_experience_filter(candidate):
    """Drop experience outside the hard limits (the ideal band is handled by scoring)."""
    years = num(candidate["profile"].get("years_of_experience"))
    return EXP_HARD_MIN <= years <= EXP_HARD_MAX


def passes_company_type_filter(candidate):
    """Drop careers spent ONLY at IT-services firms. One services stint plus product work is fine."""
    companies = {norm(r.get("company")) for r in candidate.get("career_history") or []}
    companies -= FILLER_COMPANIES
    companies.discard("")
    if not companies:
        return True                # no usable company data: let the scorer decide
    return not all(IT_SERVICES_RE.search(c) for c in companies)


def passes_research_only_filter(candidate):
    """Drop research-only careers with no sign of production deployment (JD disqualifier)."""
    career = candidate.get("career_history") or []
    if not career:
        return True
    if not all(RESEARCH_TITLE_RE.search(norm(r.get("title"))) for r in career):
        return True                # at least one non-research role
    return any(PRODUCTION_RE.search(norm(r.get("description"))) for r in career)


def apply_all_filters(candidate):
    """True only if the candidate survives every filter (cheapest checks first)."""
    return (passes_title_filter(candidate)
            and passes_experience_filter(candidate)
            and passes_company_type_filter(candidate)
            and passes_research_only_filter(candidate))
