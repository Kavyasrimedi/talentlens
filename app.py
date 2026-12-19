"""Flask backend for TalentLens. Serves the dashboard and one ranking endpoint."""
import os

from flask import Flask, jsonify, render_template, request

from engine.jd_config import JD_SUMMARY, MAX_POINTS
from engine.pipeline import iter_candidates, rank_candidates, to_csv

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 600 * 1024 * 1024        # the full 100k-profile file is ~490 MB
SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "data", "sample_candidates.json")


def error(message, status=400):
    return jsonify({"error": message}), status


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/jd")
def jd():
    return jsonify({"jd": JD_SUMMARY, "max_points": MAX_POINTS})


@app.post("/api/rank")
def rank():
    """source=sample -> bundled sample file; source=upload -> uploaded .json / .jsonl file."""
    try:
        if request.form.get("source") == "upload":
            file = request.files.get("file")
            if not file or not file.filename:
                return error("Choose a .json or .jsonl file first.")
            if not file.filename.lower().endswith((".json", ".jsonl")):
                return error("Unsupported file type. Upload a .json or .jsonl file.")
            output = rank_candidates(iter_candidates(file.stream))
        else:
            with open(SAMPLE_PATH, "rb") as f:
                output = rank_candidates(iter_candidates(f))
    except ValueError:          # bad JSON or bad text encoding
        return error("Could not read the file. It must be valid UTF-8 JSON or JSON Lines.")
    output["csv"] = to_csv(output["results"])
    return jsonify(output)


@app.errorhandler(413)
def too_large(_):
    return error("File is larger than the 600 MB upload limit.", 413)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
