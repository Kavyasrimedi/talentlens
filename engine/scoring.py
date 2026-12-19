"""Stage 3 - weighted fit score (0-100) from title, skills, experience and company history."""
from .jd_config import (COMPANY_POINTS, EXP_IDEAL_MAX, EXP_IDEAL_MIN, EXPERIENCE_POINTS,
                        FILLER_COMPANIES, IT_SERVICES_RE, MUST_HAVE_POINTS, MUST_HAVE_SKILLS,
                        NICE_TO_HAVE_POINTS, NICE_TO_HAVE_SKILLS, TITLE_POINTS, TITLE_TIERS)
from .utils import norm, num

PROFICIENCY = {"expert": 1.0, "advanced": 0.75, "intermediate": 0.5, "beginner": 0.25}


def title_tier(candidate):
    """1 = target role, 2 = related, 3 = weak signal, 0 = no match (exact title match)."""
    title = norm(candidate["profile"].get("current_title"))
    for tier, titles in TITLE_TIERS.items():
        if title in titles:
            return tier
    return 0


def skill_quality(skill):
    """0-1 evidence strength: proficiency 50%, endorsements 30%, months of use 20%.
    A skill with no endorsements and 1 month of use is worth almost nothing."""
    proficiency = PROFICIENCY.get(norm(skill.get("proficiency")), 0.25)
    endorsements = min(num(skill.get("endorsements")) / 30, 1.0)
    duration = min(num(skill.get("duration_months")) / 36, 1.0)
    return proficiency * 0.5 + endorsements * 0.3 + duration * 0.2


def match_groups(skills_by_name, groups):
    """Score one list of skill groups. Returns (0-1 ratio, matched skill names)."""
    total = sum(weight for weight, _ in groups)
    earned, matched = 0.0, []
    for weight, names in groups:
        found = [skills_by_name[n.lower()] for n in names if n.lower() in skills_by_name]
        if found:
            best = max(found, key=skill_quality)       # synonyms count once
            earned += weight * skill_quality(best)
            matched.append(best["name"])
    return earned / total, matched


def score_experience(candidate):
    """Full points inside the ideal band; points fall off gradually outside it."""
    years = num(candidate["profile"].get("years_of_experience"))
    if EXP_IDEAL_MIN <= years <= EXP_IDEAL_MAX:
        return float(EXPERIENCE_POINTS)
    if years < EXP_IDEAL_MIN:
        return max(0.0, EXPERIENCE_POINTS - (EXP_IDEAL_MIN - years) * 3)
    return max(0.0, EXPERIENCE_POINTS - (years - EXP_IDEAL_MAX) * 2)


def score_company_type(candidate):
    """Share of real employers that are product companies (not IT-services, not filler)."""
    names = [norm(r.get("company")) for r in candidate.get("career_history") or []]
    names = [n for n in names if n and n not in FILLER_COMPANIES]
    if not names:
        return COMPANY_POINTS / 2                       # no usable data: neutral
    product_share = sum(1 for n in names if not IT_SERVICES_RE.search(n)) / len(names)
    if product_share >= 0.8:
        return float(COMPANY_POINTS)
    if product_share >= 0.5:
        return 10.0
    return 5.0 if product_share >= 0.2 else 2.0


def compute_raw_score(candidate):
    """All components plus their total. Components are returned separately so the
    reasoning text and the dashboard can show exactly where the score came from."""
    by_name = {norm(s.get("name")): s for s in candidate.get("skills") or [] if s.get("name")}
    must_ratio, must = match_groups(by_name, MUST_HAVE_SKILLS)
    nice_ratio, nice = match_groups(by_name, NICE_TO_HAVE_SKILLS)
    tier = title_tier(candidate)
    parts = {
        "title": float(TITLE_POINTS.get(tier, 0)),
        "skills": must_ratio * MUST_HAVE_POINTS + nice_ratio * NICE_TO_HAVE_POINTS,
        "experience": score_experience(candidate),
        "company": score_company_type(candidate),
    }
    return {"components": {k: round(v, 2) for k, v in parts.items()},
            "raw_score": round(sum(parts.values()), 2),
            "title_tier": tier, "matched_must": must, "matched_nice": nice}
