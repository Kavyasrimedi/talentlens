"""All job-description rules in one place.

Every number below is a judgement call made from reading the JD. The rest of
the engine only *applies* these rules, so changing the role means editing
this file, not the logic.
"""
import re
from datetime import date

# Fixed "today". The dataset snapshot ends on 2026-05-27, so recency checks use
# this date instead of the system clock. That keeps results identical on every run.
REFERENCE_DATE = date(2026, 6, 1)
TOP_N = 100

# ---- Experience --------------------------------------------------------------
# JD: "5-9 years ... a range, not a requirement". Soft band for scoring,
# hard limits for filtering.
EXP_IDEAL_MIN, EXP_IDEAL_MAX = 4, 10
EXP_HARD_MIN, EXP_HARD_MAX = 2, 22

# ---- Points per score component (total 100) -----------------------------------
TITLE_POINTS = {1: 30, 2: 18, 3: 8}     # by title tier
MUST_HAVE_POINTS, NICE_TO_HAVE_POINTS = 32, 8
EXPERIENCE_POINTS, COMPANY_POINTS = 15, 15
MAX_POINTS = {"title": 30, "skills": 40, "experience": 15, "company": 15}

# ---- Skills --------------------------------------------------------------------
# Each entry is (importance weight, [interchangeable skill names]).
# Names match the dataset's skill vocabulary exactly (case-insensitive).
# Skills in one group are synonyms: only the best-evidenced one counts, so a
# candidate is not rewarded twice for listing "NLP" and "Natural Language Processing".
MUST_HAVE_SKILLS = [
    (10, ["Embeddings", "Sentence Transformers", "Vector Representations", "Text Encoders"]),
    (10, ["Vector Search", "FAISS", "Pinecone", "Weaviate", "Qdrant", "Milvus",
          "OpenSearch", "Elasticsearch", "pgvector"]),
    (9, ["Information Retrieval", "Information Retrieval Systems", "Semantic Search", "BM25",
         "Search Infrastructure", "Search Backend", "Search & Discovery", "Indexing Algorithms"]),
    (9, ["Ranking Systems", "Learning to Rank", "Recommendation Systems"]),
    (7, ["Python"]),
    (7, ["Machine Learning", "Deep Learning"]),
    (7, ["NLP", "Natural Language Processing"]),
    (5, ["LLMs", "RAG", "Hugging Face Transformers"]),
]
# JD: "would like, but won't reject". Framework-only skills (LangChain etc.) are
# deliberately not listed: the JD says it does not want framework enthusiasts.
NICE_TO_HAVE_SKILLS = [
    (4, ["Fine-tuning LLMs", "LoRA", "QLoRA", "PEFT"]),
    (3, ["PyTorch", "TensorFlow", "scikit-learn"]),
    (3, ["MLOps", "MLflow", "Kubeflow", "BentoML", "Weights & Biases"]),
    (2, ["Feature Engineering", "Statistical Modeling", "Open-source ML libraries"]),
    (2, ["Spark", "Kafka", "Kubernetes", "Apache Flink"]),
]

# ---- Titles --------------------------------------------------------------------
# Exact (lowercase) matches against the dataset's title vocabulary.
# Exact matching avoids "junior ml engineer" being treated as "ml engineer".
TITLE_TIERS = {
    1: {"senior ai engineer", "senior machine learning engineer", "senior nlp engineer",
        "senior applied scientist", "lead ai engineer", "staff machine learning engineer",
        "senior data scientist", "senior software engineer (ml)", "recommendation systems engineer",
        "search engineer", "applied ml engineer", "ai engineer", "machine learning engineer",
        "ml engineer", "nlp engineer"},
    2: {"data scientist", "ai specialist", "junior ml engineer",
        "ai research engineer"},                       # research-leaning: JD prefers shippers
    3: {"software engineer", "senior software engineer", "backend engineer", "full stack developer",
        "data engineer", "senior data engineer", "analytics engineer", "data analyst",
        "computer vision engineer"},                   # CV-only profiles are a JD red flag
}
# Titles that are removed unless the career history shows real ML work.
DISQUALIFYING_TITLES = [
    "hr manager", "human resources", "accountant", "sales executive", "content writer",
    "graphic designer", "civil engineer", "mechanical engineer", "customer support",
    "operations manager", "marketing manager", "business analyst", "project manager",
    "mobile developer", ".net developer", "java developer",
]

# ---- Companies -----------------------------------------------------------------
# JD: a career spent ONLY at consulting / IT-services firms is a red flag.
IT_SERVICES_RE = re.compile(
    r"\b(infosys|wipro|tcs|tata consultancy services|accenture|capgemini|cognizant|hcl|"
    r"mphasis|tech mahindra|hexaware|ltimindtree|l&t infotech)\b")
# Placeholder employers in the dataset: treated as neutral, never as "product" or "services".
FILLER_COMPANIES = {"wayne enterprises", "initech", "pied piper", "globex inc", "acme corp",
                    "dunder mifflin", "hooli", "stark industries"}

# ---- Behavioural signals (weights add up to 1.0) ---------------------------------
SIGNAL_WEIGHTS = {
    "open_to_work": 0.12, "notice_period": 0.10, "relocation": 0.05, "recency": 0.14,
    "response_rate": 0.14, "response_speed": 0.06, "interview_completion": 0.09,
    "profile_completeness": 0.08, "verified_contact": 0.05, "github_activity": 0.09,
    "skill_assessments": 0.08,
}
MULTIPLIER_MIN, MULTIPLIER_MAX = 0.5, 1.2

# ---- Text shown in the dashboard -------------------------------------------------
JD_SUMMARY = {
    "title": "Senior AI Engineer (Founding Team)",
    "location": "Pune / Noida, hybrid. Hyderabad, Mumbai and Delhi NCR welcome.",
    "experience": "5-9 years, treated as a range rather than a requirement.",
    "focus": "Owns the ranking, retrieval and matching systems behind candidate search.",
    "must_have": ["Embeddings-based retrieval in production", "Vector databases or hybrid search",
                  "Strong Python", "Evaluation of ranking systems (NDCG, MRR, A/B tests)"],
    "nice_to_have": ["LLM fine-tuning (LoRA, QLoRA, PEFT)", "Learning-to-rank models",
                     "HR-tech or marketplace experience", "Open-source contributions"],
    "red_flags": ["Research-only career with no production deployment",
                  "Entire career at IT-services or consulting firms",
                  "Skills listed with no endorsements or time spent using them",
                  "Experience claims that contradict career dates"],
}
