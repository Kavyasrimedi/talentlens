"""Run with:  python -m unittest discover tests"""
import copy
import io
import json
import unittest

from engine.filters import apply_all_filters
from engine.pipeline import iter_candidates, rank_candidates
from engine.scoring import compute_raw_score, title_tier
from engine.validation import check_consistency


def make(**over):
    """A small valid candidate; tests change only the fields they care about."""
    base = {
        "candidate_id": "CAND_T",
        "profile": {"current_title": "ML Engineer", "years_of_experience": 6.0, "location": "Pune"},
        "career_history": [{"company": "Swiggy", "title": "ML Engineer", "start_date": "2020-06-01",
                            "end_date": None, "duration_months": 72, "description": "Built ranking"}],
        "skills": [{"name": "Python", "proficiency": "advanced", "endorsements": 20, "duration_months": 60}],
        "redrob_signals": {"open_to_work_flag": True, "notice_period_days": 30,
                           "last_active_date": "2026-05-20", "recruiter_response_rate": 0.8},
    }
    base.update(over)
    return base


class EngineTests(unittest.TestCase):
    def test_unrelated_title_is_filtered(self):
        c = make(profile={"current_title": "Accountant", "years_of_experience": 6.0})
        c["career_history"][0]["title"] = "Accountant"
        c["career_history"][0]["description"] = "Wrote articles about AI/ML topics"   # not ML work
        self.assertFalse(apply_all_filters(c))

    def test_unrelated_title_with_past_ml_role_survives(self):
        c = make(profile={"current_title": "Business Analyst", "years_of_experience": 6.0})
        self.assertTrue(apply_all_filters(c))          # career_history still has "ML Engineer"

    def test_junior_is_not_target_tier(self):
        self.assertEqual(title_tier(make(profile={"current_title": "Junior ML Engineer"})), 2)
        self.assertEqual(title_tier(make(profile={"current_title": "ML Engineer"})), 1)

    def test_impossible_experience_is_excluded(self):
        c = make(profile={"current_title": "ML Engineer", "years_of_experience": 15.0})
        self.assertTrue(check_consistency(c)["excluded"])
        self.assertFalse(check_consistency(make())["excluded"])

    def test_synonym_skills_count_once(self):
        both = make(skills=[{"name": "NLP", "proficiency": "expert", "endorsements": 30, "duration_months": 36},
                            {"name": "Natural Language Processing", "proficiency": "expert",
                             "endorsements": 30, "duration_months": 36}])
        one = make(skills=both["skills"][:1])
        self.assertEqual(compute_raw_score(both)["components"]["skills"],
                         compute_raw_score(one)["components"]["skills"])

    def test_ranking_is_deterministic_and_ties_break_by_id(self):
        a, b = make(candidate_id="CAND_B"), make(candidate_id="CAND_A")
        first = rank_candidates([copy.deepcopy(a), copy.deepcopy(b)])["results"]
        second = rank_candidates([copy.deepcopy(b), copy.deepcopy(a)])["results"]
        self.assertEqual(first, second)
        self.assertEqual([r["candidate_id"] for r in first], ["CAND_A", "CAND_B"])   # equal scores

    def test_reader_handles_jsonl_json_and_bad_lines(self):
        lines = (json.dumps(make()) + "\nnot json\n").encode()
        self.assertEqual(len(list(iter_candidates(io.BytesIO(lines)))), 2)           # one is None
        array = json.dumps([make(), make()]).encode()
        self.assertEqual(len(list(iter_candidates(io.BytesIO(array)))), 2)
        out = rank_candidates(iter_candidates(io.BytesIO(lines)))
        self.assertEqual(out["summary"]["invalid"], 1)


if __name__ == "__main__":
    unittest.main()
