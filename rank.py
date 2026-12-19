"""Command-line ranking: python rank.py --candidates data/candidates.jsonl --out ranked.csv"""
import argparse

from engine.pipeline import iter_candidates, rank_candidates, to_csv

parser = argparse.ArgumentParser(description="TalentLens - rank candidates for the Senior AI Engineer role")
parser.add_argument("--candidates", required=True, help="path to a .jsonl or .json candidate file")
parser.add_argument("--out", default="ranked_candidates.csv", help="output CSV path")
args = parser.parse_args()

with open(args.candidates, "rb") as f:
    output = rank_candidates(iter_candidates(f))
with open(args.out, "w", encoding="utf-8", newline="") as f:
    f.write(to_csv(output["results"]))

for key, value in output["summary"].items():
    print(f"{key:>22}: {value}")
print(f"Saved top {output['summary']['returned']} to {args.out}")
