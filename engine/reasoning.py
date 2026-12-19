"""Plain-English explanation per candidate.

The text is assembled only from values already computed for this candidate
(title, years, matched skills, signal values). It never calls a model and never
names a skill that is not on the profile, so it cannot invent facts.
"""
from .jd_config import EXP_IDEAL_MAX, EXP_IDEAL_MIN
from .utils import num

TIER_TEXT = {1: "target-role title", 2: "related title", 3: "general engineering title",
             0: "title outside the target field"}


def generate_reasoning(candidate, scoring, check, signals):
    profile = candidate["profile"]
    sig = candidate.get("redrob_signals") or {}
    years = num(profile.get("years_of_experience"))
    must = scoring["matched_must"]

    if EXP_IDEAL_MIN <= years <= EXP_IDEAL_MAX:
        band = "inside the ideal band"
    elif years < EXP_IDEAL_MIN:
        band = f"{EXP_IDEAL_MIN - years:.1f} yrs under the ideal band"
    else:
        band = f"{years - EXP_IDEAL_MAX:.1f} yrs over the ideal band"

    if must:
        skills = "core skills: " + ", ".join(must[:4]) + (f" (+{len(must) - 4} more)" if len(must) > 4 else "")
    else:
        skills = "no core retrieval, ranking or ML skills listed"
    where = f", based in {profile['location']}" if profile.get("location") else ""
    text = (f"{profile.get('current_title') or 'Unknown title'} ({TIER_TEXT[scoring['title_tier']]}) "
            f"with {years:.1f} yrs, {band}{where}; {skills}.")

    # Honest concerns, taken from the same numbers that drove the score.
    concerns = []
    if not must:
        concerns.append("none of the must-have skill areas are evidenced")
    if scoring["components"]["company"] <= 5:
        concerns.append("career is mostly at IT-services firms")
    if num(sig.get("recruiter_response_rate"), 1) < 0.3:
        concerns.append(f"low recruiter response rate ({num(sig.get('recruiter_response_rate')):.0%})")
    if num(sig.get("notice_period_days")) > 60:
        concerns.append(f"{int(num(sig.get('notice_period_days')))}-day notice period")
    if not sig.get("open_to_work_flag"):
        concerns.append("not marked open to work")
    if signals["multiplier"] < 0.7:
        concerns.append("low platform engagement")
    if check["flags"]:
        concerns.append("profile warnings: " + ", ".join(check["flags"]))

    if concerns:
        return text + " Concerns: " + "; ".join(concerns) + "."
    notice = int(num(sig.get("notice_period_days")))
    return text + f" Open to work, {notice}-day notice, response rate {num(sig.get('recruiter_response_rate')):.0%}."
