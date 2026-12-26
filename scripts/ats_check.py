"""Deterministic ATS compatibility auditor & JD keyword matcher.

Inspired by Resume-Matcher's code-based ATS simulation (pdfminer + pypdf cross-check).
Scores:
  1. ATS Parse & Format Compatibility (0-100)
  2. Job Description Keyword Match (0-100, optional when --jd is supplied)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Curated multi-domain skill & technical keyword dictionary (lowercase -> canonical)
TECH_TERMS: dict[str, str] = {
    # Languages
    "python": "Python",
    "java": "Java",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "c++": "C++",
    "c#": "C#",
    "golang": "Go",
    "rust": "Rust",
    "kotlin": "Kotlin",
    "swift": "Swift",
    "php": "PHP",
    "ruby": "Ruby",
    "scala": "Scala",
    "sql": "SQL",
    "bash": "Bash",
    "shell": "Shell",
    "powershell": "PowerShell",
    "html": "HTML",
    "html5": "HTML5",
    "css": "CSS",
    "css3": "CSS3",
    "dart": "Dart",
    "r": "R",
    "matlab": "MATLAB",
    # Frontend & Mobile
    "react": "React",
    "react.js": "React",
    "reactjs": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "angular": "Angular",
    "svelte": "Svelte",
    "redux": "Redux",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "bootstrap": "Bootstrap",
    "flutter": "Flutter",
    "react native": "React Native",
    "android": "Android",
    "ios": "iOS",
    "webpack": "Webpack",
    "vite": "Vite",
    # Backend & APIs
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "nestjs": "NestJS",
    "django": "Django",
    "flask": "Flask",
    "fastapi": "FastAPI",
    "spring": "Spring",
    "spring boot": "Spring Boot",
    ".net": ".NET",
    "asp.net": "ASP.NET",
    "laravel": "Laravel",
    "graphql": "GraphQL",
    "rest api": "REST API",
    "rest apis": "REST APIs",
    "restful": "RESTful APIs",
    "grpc": "gRPC",
    "websocket": "WebSockets",
    "websockets": "WebSockets",
    "microservices": "Microservices",
    "oauth": "OAuth",
    "oauth2": "OAuth2",
    "jwt": "JWT",
    "rbac": "RBAC",
    # Databases & Messaging
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    "dynamodb": "DynamoDB",
    "cassandra": "Cassandra",
    "oracle": "Oracle",
    "mssql": "SQL Server",
    "sql server": "SQL Server",
    "supabase": "Supabase",
    "firebase": "Firebase",
    "prisma": "Prisma",
    "sqlalchemy": "SQLAlchemy",
    "hibernate": "Hibernate",
    "kafka": "Kafka",
    "rabbitmq": "RabbitMQ",
    # Cloud & DevOps
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "jenkins": "Jenkins",
    "github actions": "GitHub Actions",
    "gitlab ci": "GitLab CI",
    "ci/cd": "CI/CD",
    "linux": "Linux",
    "nginx": "Nginx",
    "prometheus": "Prometheus",
    "grafana": "Grafana",
    "datadog": "Datadog",
    "helm": "Helm",
    "serverless": "Serverless",
    "lambda": "AWS Lambda",
    "ec2": "EC2",
    "s3": "S3",
    "rds": "RDS",
    "cloudflare": "Cloudflare",
    "vercel": "Vercel",
    # Data, AI & ML
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "llm": "LLMs",
    "llms": "LLMs",
    "rag": "RAG",
    "langchain": "LangChain",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "scikit-learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "spark": "Apache Spark",
    "apache spark": "Apache Spark",
    "airflow": "Apache Airflow",
    "dbt": "dbt",
    "snowflake": "Snowflake",
    "bigquery": "BigQuery",
    "etl": "ETL",
    "data pipeline": "Data Pipelines",
    "data pipelines": "Data Pipelines",
    "power bi": "Power BI",
    "tableau": "Tableau",
    "excel": "Excel",
    "computer vision": "Computer Vision",
    "opencv": "OpenCV",
    "hugging face": "Hugging Face",
    "openai": "OpenAI",
    "gemini": "Gemini",
    "embeddings": "Embeddings",
    "vector database": "Vector Databases",
    "pgvector": "pgvector",
    # Testing, Practices & Tools
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "jira": "Jira",
    "agile": "Agile",
    "scrum": "Scrum",
    "tdd": "TDD",
    "unit testing": "Unit Testing",
    "integration testing": "Integration Testing",
    "pytest": "pytest",
    "jest": "Jest",
    "cypress": "Cypress",
    "playwright": "Playwright",
    "selenium": "Selenium",
    "postman": "Postman",
    "figma": "Figma",
    "system design": "System Design",
    "oop": "OOP",
    "data structures": "Data Structures",
    "algorithms": "Algorithms",
    "observability": "Observability",
    "performance optimization": "Performance Optimization",
    "security": "Security",
    "owasp": "OWASP",
    "api design": "API Design",
    "code review": "Code Review",
    "mentoring": "Mentoring",
    "cross-functional": "Cross-functional",
    "stakeholder": "Stakeholder Management",
    "product management": "Product Management",
    "sap": "SAP",
    "salesforce": "Salesforce",
    "seo": "SEO",
    "analytics": "Analytics",
}

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "for", "of", "to", "in",
    "on", "at", "by", "with", "about", "as", "into", "like", "through", "after", "over",
    "between", "out", "against", "during", "without", "before", "under", "around", "among",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "shall", "should", "may", "might", "must", "can", "could",
    "we", "you", "they", "our", "your", "their", "this", "that", "these", "those", "it",
    "its", "who", "what", "which", "whom", "from", "up", "down", "all", "any", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "own", "same", "so", "than", "too", "very", "just", "also", "well", "using", "used",
    "work", "working", "team", "teams", "role", "position", "company", "join", "build",
    "building", "help", "looking", "strong", "good", "great", "plus", "bonus", "preferred",
    "required", "requirements", "responsibilities", "qualifications", "experience", "years",
    "year", "ability", "skills", "skill", "knowledge", "understanding", "familiarity",
    "including", "across", "within", "new", "high", "fast", "best", "make", "take", "able",
    "etc", "per", "via", "e.g", "i.e", "degree", "bachelor", "master", "related", "field",
    "job", "description", "apply", "opportunity", "benefits", "salary", "hybrid", "remote",
    "onsite", "full", "time", "part", "equal", "employer", "candidate", "candidates",
    "ideal", "develop", "developing", "design", "designing", "maintain", "support",
    "collaborate", "communication", "written", "verbal", "passion", "driven", "environment",
    "deliver", "solutions", "systems", "products", "software", "engineering", "engineer",
    "developer", "hands", "minimum", "proven", "track", "record", "nice", "have",
}

ACTION_VERBS = {
    "accelerated", "achieved", "architected", "automated", "built", "centralized",
    "collaborated", "configured", "consolidated", "converted", "created", "cut",
    "debugged", "decreased", "delivered", "deployed", "designed", "developed",
    "devised", "diagnosed", "drove", "eliminated", "enabled", "engineered",
    "enhanced", "established", "evaluated", "executed", "expanded", "expedited",
    "extracted", "facilitated", "fixed", "forecasted", "formulated", "generated",
    "grew", "hardened", "identified", "implemented", "improved", "increased",
    "indexed", "initiated", "instrumented", "integrated", "introduced", "launched",
    "led", "maintained", "managed", "mentored", "migrated", "modeled", "modernized",
    "monitored", "optimized", "orchestrated", "overhauled", "partnered", "pioneered",
    "planned", "produced", "provisioned", "published", "reduced", "refactored",
    "reengineered", "released", "remediated", "replaced", "resolved", "restructured",
    "revamped", "scaled", "scheduled", "secured", "shipped", "simplified", "solved",
    "spearheaded", "standardized", "streamlined", "strengthened", "supervised",
    "tested", "tracked", "trained", "transformed", "troubleshot", "unified",
    "upgraded", "validated", "verified", "wrote",
}

WEAK_PHRASES = [
    "responsible for",
    "worked on",
    "helped with",
    "assisted in",
    "duties included",
    "tasked with",
    "in charge of",
    "various tasks",
]

SECTION_PATTERNS = {
    "summary": r"\b(summary|objective|profile|about)\b",
    "experience": r"\b(experience|work history|employment|internships?)\b",
    "education": r"\b(education|academic|qualifications?)\b",
    "skills": r"\b(skills|technologies|technical skills|core competencies|tech stack)\b",
    "projects": r"\b(projects|selected projects|personal projects|key projects)\b",
    "certifications": r"\b(certifications?|certificates?|licenses?|awards?|publications?)\b",
}


def extract_pdf_both(path: Path) -> tuple[str, str, int]:
    from pdfminer.high_level import extract_text as pdfminer_extract
    from pypdf import PdfReader

    miner_text = pdfminer_extract(str(path)) or ""
    reader = PdfReader(str(path))
    pypdf_text = "\n\n".join((p.extract_text() or "") for p in reader.pages)
    page_count = len(reader.pages)
    return miner_text, pypdf_text, page_count


def normalize_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#.]+(?:/[a-z0-9+#.]+)?", text.lower())


def match_term_in_text(term: str, text_lower: str) -> bool:
    escaped = re.escape(term)
    # Use custom boundary so tokens like c++, c#, .net, ci/cd, node.js match cleanly
    pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
    return re.search(pattern, text_lower) is not None


def extract_jd_keywords(jd_text: str) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Return (required_terms, preferred_terms, extra_domain_terms) as canonical lists."""
    lines = jd_text.splitlines()
    required_chunks: list[str] = []
    preferred_chunks: list[str] = []
    bucket = "required"

    for line in lines:
        low = line.lower().strip()
        if re.search(r"\b(nice to have|preferred|bonus|plus|desirable|good to have|optional)\b", low):
            bucket = "preferred"
        elif re.search(
            r"\b(required|requirements|must have|qualifications|what you(?:'ll| will) bring|responsibilities|skills|tech stack|minimum)\b",
            low,
        ):
            bucket = "required"
        if bucket == "preferred":
            preferred_chunks.append(line)
        else:
            required_chunks.append(line)

    req_text = "\n".join(required_chunks).lower()
    pref_text = "\n".join(preferred_chunks).lower()

    req_map: dict[str, str] = {}
    pref_map: dict[str, str] = {}

    for raw, canonical in TECH_TERMS.items():
        if raw == "r":
            # Avoid false positives on standalone letter 'r' unless explicitly listed with R/Python/SQL
            if not re.search(r"\bR\b(?=\s*[,/;)]|\s+programming|\s+language|\s+studio)", jd_text):
                continue
        if match_term_in_text(raw, req_text):
            req_map[canonical] = raw
        elif match_term_in_text(raw, pref_text):
            pref_map[canonical] = raw

    # Extra repeated domain words from JD not covered by dictionary
    known_words = set()
    for c in list(req_map) + list(pref_map):
        known_words.update(normalize_tokens(c))
    counts = Counter(
        tok
        for tok in normalize_tokens(jd_text)
        if len(tok) >= 4
        and tok not in STOPWORDS
        and tok not in known_words
        and not tok.isdigit()
        and not re.fullmatch(r"[0-9.]+", tok)
    )
    extra = [tok for tok, n in counts.most_common(12) if n >= 2]
    return req_map, pref_map, extra


def detect_bullet_stats(text: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullets = [ln for ln in lines if re.match(r"^[•\-\*▪◦●–]\s*", ln)]
    action_hits = 0
    metric_hits = 0
    for b in bullets:
        cleaned = re.sub(r"^[•\-\*▪◦●–]\s*", "", b).strip()
        first_word = re.match(r"^[A-Za-z]+", cleaned)
        if first_word and first_word.group(0).lower() in ACTION_VERBS:
            action_hits += 1
        if re.search(
            r"(\d+(?:\.\d+)?\s*%|\$\s*\d+|\b\d+(?:,\d{3})*\+?|\b\d+(?:\.\d+)?x\b|\b\d+\s*(?:ms|sec|s|min|hrs?|days?|users?|requests?|req/s|rps|gb|mb|tb|k|m)\b)",
            cleaned,
            flags=re.IGNORECASE,
        ):
            metric_hits += 1

    low = text.lower()
    weak_found = [p for p in WEAK_PHRASES if p in low]
    return {
        "bullet_count": len(bullets),
        "action_verb_bullets": action_hits,
        "quantified_bullets": metric_hits,
        "action_ratio": round(action_hits / len(bullets), 2) if bullets else 0.0,
        "metric_ratio": round(metric_hits / len(bullets), 2) if bullets else 0.0,
        "weak_phrases": weak_found,
    }


def run_ats_audit(pdf_path: Path, jd_path: Path | None = None) -> dict[str, Any]:
    miner_text, pypdf_text, page_count = extract_pdf_both(pdf_path)
    primary_text = miner_text if len(miner_text.strip()) >= len(pypdf_text.strip()) * 0.7 else pypdf_text
    text_lower = primary_text.lower()
    words = re.findall(r"\S+", primary_text)
    word_count = len(words)
    file_kb = round(pdf_path.stat().st_size / 1024, 1)

    checks: list[dict[str, Any]] = []
    score = 0

    def add_check(name: str, passed: bool, pts: int, max_pts: int, detail: str) -> None:
        nonlocal score
        score += pts
        checks.append(
            {
                "check": name,
                "status": "PASS" if passed else ("WARN" if pts > 0 else "FAIL"),
                "points": pts,
                "max_points": max_pts,
                "detail": detail,
            }
        )

    # 1. Text extractability (15 pts)
    bad_chars = primary_text.count("\ufffd") + primary_text.count("\x00")
    pua_chars = sum(1 for ch in primary_text if 0xE000 <= ord(ch) <= 0xF8FF)
    extract_ok = word_count >= 120 and bad_chars == 0 and pua_chars <= 5
    pts = 15 if extract_ok else (8 if word_count >= 80 and bad_chars == 0 else 0)
    add_check(
        "Clean Text Extraction",
        extract_ok,
        pts,
        15,
        f"{word_count} words extracted, {bad_chars} corrupted chars, {pua_chars} icon/PUA glyphs",
    )

    # 2. Parser consistency / single-column reading flow (10 pts)
    m_set = set(normalize_tokens(miner_text))
    p_set = set(normalize_tokens(pypdf_text))
    overlap = len(m_set & p_set) / max(len(m_set | p_set), 1)
    consistent = overlap >= 0.80
    pts = 10 if consistent else (5 if overlap >= 0.60 else 0)
    add_check(
        "Parser Consistency (pdfminer vs pypdf)",
        consistent,
        pts,
        10,
        f"{round(overlap * 100, 1)}% token agreement between parsers",
    )

    # 3. Contact Info Extractability (15 pts)
    has_email = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", primary_text))
    has_phone = bool(
        any(9 <= len(re.sub(r"\D", "", m)) <= 15 for m in re.findall(r"\+?\d[\d\s\-()]{8,18}\d", primary_text))
    )
    has_linkedin = bool(re.search(r"linkedin\.com", text_lower))
    has_github_or_web = bool(re.search(r"github\.com|gitlab\.com|portfolio|\.(?:dev|io|me)\b", text_lower))
    c_pts = (5 if has_email else 0) + (4 if has_phone else 0) + (3 if has_linkedin else 0) + (3 if has_github_or_web else 0)
    missing_c = [
        lbl
        for lbl, ok in [
            ("email", has_email),
            ("phone", has_phone),
            ("LinkedIn", has_linkedin),
            ("GitHub/portfolio", has_github_or_web),
        ]
        if not ok
    ]
    add_check(
        "Contact Information",
        c_pts >= 12,
        c_pts,
        15,
        "All core contacts found" if not missing_c else f"Missing: {', '.join(missing_c)}",
    )

    # 4. Standard ATS Section Headings (15 pts)
    found_sections = [
        name for name, pat in SECTION_PATTERNS.items() if re.search(pat, text_lower)
    ]
    core_needed = {"experience", "education", "skills"}
    has_core = core_needed.issubset(set(found_sections))
    s_pts = 15 if (has_core and len(found_sections) >= 4) else (10 if len(found_sections) >= 3 else 4)
    add_check(
        "Standard Section Headings",
        s_pts == 15,
        s_pts,
        15,
        f"Detected: {', '.join(found_sections) or 'none'}",
    )

    # 5. Page Count & Word Budget (15 pts)
    if page_count == 1 and 300 <= word_count <= 850:
        p_pts, p_ok = 15, True
    elif page_count == 2 and 500 <= word_count <= 1300:
        p_pts, p_ok = 13, True
    elif page_count <= 2 and word_count >= 200:
        p_pts, p_ok = 9, False
    else:
        p_pts, p_ok = 4, False
    add_check(
        "Page Count & Length",
        p_ok,
        p_pts,
        15,
        f"{page_count} page(s), {word_count} words, {file_kb} KB",
    )

    # 6. Impact & Action Verbs (20 pts)
    bstats = detect_bullet_stats(primary_text)
    a_pts = 10 if bstats["action_ratio"] >= 0.70 else (6 if bstats["action_ratio"] >= 0.45 else 2)
    m_pts = 10 if bstats["metric_ratio"] >= 0.45 else (6 if bstats["metric_ratio"] >= 0.25 else 2)
    weak_penalty = min(4, len(bstats["weak_phrases"]) * 2)
    impact_pts = max(0, a_pts + m_pts - weak_penalty)
    weak_note = f"; weak phrases: {', '.join(bstats['weak_phrases'])}" if bstats["weak_phrases"] else ""
    add_check(
        "Action Verbs & Quantified Metrics",
        impact_pts >= 16,
        impact_pts,
        20,
        f"{bstats['action_verb_bullets']}/{bstats['bullet_count']} action verbs, "
        f"{bstats['quantified_bullets']}/{bstats['bullet_count']} quantified{weak_note}",
    )

    # 7. Date Consistency & File Hygiene (10 pts)
    has_dates = bool(re.search(r"\b(20\d{2}|19\d{2})\b", primary_text))
    size_ok = file_kb <= 2048
    h_pts = (5 if has_dates else 0) + (5 if size_ok else 0)
    add_check(
        "Dates & File Hygiene",
        has_dates and size_ok,
        h_pts,
        10,
        f"Dates detected: {has_dates}; size OK ({file_kb} KB <= 2048 KB): {size_ok}",
    )

    report: dict[str, Any] = {
        "pdf": str(pdf_path),
        "page_count": page_count,
        "word_count": word_count,
        "file_kb": file_kb,
        "ats_score": score,
        "checks": checks,
        "bullet_stats": bstats,
        "detected_sections": found_sections,
        "jd_match": None,
    }

    if jd_path and jd_path.exists():
        jd_text = jd_path.read_text(encoding="utf-8", errors="replace")
        req_map, pref_map, extra_terms = extract_jd_keywords(jd_text)

        def check_map(term_map: dict[str, str]) -> tuple[list[str], list[str]]:
            matched, missing = [], []
            for canonical, raw in term_map.items():
                # Check either raw or canonical form (case-insensitive)
                if match_term_in_text(raw, text_lower) or match_term_in_text(canonical.lower(), text_lower):
                    matched.append(canonical)
                else:
                    # Also match synonyms mapping to same canonical
                    syns = [k for k, v in TECH_TERMS.items() if v == canonical]
                    if any(match_term_in_text(s, text_lower) for s in syns):
                        matched.append(canonical)
                    else:
                        missing.append(canonical)
            return sorted(matched), sorted(missing)

        req_matched, req_missing = check_map(req_map)
        pref_matched, pref_missing = check_map(pref_map)
        extra_matched = [t for t in extra_terms if match_term_in_text(t, text_lower)]
        extra_missing = [t for t in extra_terms if t not in extra_matched]

        req_ratio = len(req_matched) / len(req_map) if req_map else 1.0
        pref_ratio = len(pref_matched) / len(pref_map) if pref_map else req_ratio
        extra_ratio = len(extra_matched) / len(extra_terms) if extra_terms else req_ratio

        if req_map or pref_map:
            jd_score = round((req_ratio * 0.65 + pref_ratio * 0.20 + extra_ratio * 0.15) * 100)
        else:
            jd_score = round(extra_ratio * 100)

        # Stuffing check: warn if any single keyword occurs > 8 times in resume
        stuffed = [
            canonical
            for canonical in set(req_matched + pref_matched)
            if len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(canonical.lower())}(?![A-Za-z0-9])", text_lower)) > 8
        ]

        report["jd_match"] = {
            "jd_file": str(jd_path),
            "jd_score": jd_score,
            "required_matched": req_matched,
            "required_missing": req_missing,
            "preferred_matched": pref_matched,
            "preferred_missing": pref_missing,
            "domain_matched": extra_matched,
            "domain_missing": extra_missing,
            "stuffed_keywords": sorted(stuffed),
        }
        report["combined_score"] = round(score * 0.45 + jd_score * 0.55)
    else:
        report["combined_score"] = score

    return report


def format_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# ATS Resume Audit Report",
        "",
        f"- **PDF:** `{Path(report['pdf']).name}`",
        f"- **Pages / Words / Size:** {report['page_count']} page(s) · {report['word_count']} words · {report['file_kb']} KB",
        f"- **ATS Format & Parse Score:** **{report['ats_score']} / 100**",
    ]
    if report["jd_match"]:
        jd = report["jd_match"]
        lines.append(f"- **JD Keyword Match Score:** **{jd['jd_score']} / 100**")
        lines.append(f"- **Overall Readiness Score:** **{report['combined_score']} / 100**")

    lines += ["", "## ATS Readability & Quality Checks", "", "| Check | Status | Score | Detail |", "| :--- | :---: | :---: | :--- |"]
    for c in report["checks"]:
        lines.append(f"| {c['check']} | {c['status']} | {c['points']}/{c['max_points']} | {c['detail']} |")

    if report["jd_match"]:
        jd = report["jd_match"]
        lines += [
            "",
            "## Job Description Match",
            "",
            f"- **JD File:** `{Path(jd['jd_file']).name}`",
            f"- **Required Matched ({len(jd['required_matched'])}):** {', '.join(jd['required_matched']) or 'None'}",
            f"- **Required Missing ({len(jd['required_missing'])}):** {', '.join(jd['required_missing']) or 'None'}",
            f"- **Preferred Matched ({len(jd['preferred_matched'])}):** {', '.join(jd['preferred_matched']) or 'None'}",
            f"- **Preferred Missing ({len(jd['preferred_missing'])}):** {', '.join(jd['preferred_missing']) or 'None'}",
            f"- **Extra Domain Terms Matched:** {', '.join(jd['domain_matched']) or 'None'}",
            f"- **Extra Domain Terms Missing:** {', '.join(jd['domain_missing']) or 'None'}",
        ]
        if jd["stuffed_keywords"]:
            lines.append(f"- **Keyword Stuffing Warning (>8x):** {', '.join(jd['stuffed_keywords'])}")
        lines += [
            "",
            "> Note: Add missing keywords **only** if they reflect your genuine skills or experience. Never fabricate qualifications.",
        ]

    return "\n".join(lines) + "\n"


def print_console(report: dict[str, Any]) -> None:
    print(f"=== ATS Audit: {Path(report['pdf']).name} ===")
    print(f"ATS Format Score : {report['ats_score']} / 100 ({report['page_count']}p, {report['word_count']} words, {report['file_kb']} KB)")
    for c in report["checks"]:
        print(f"  [{c['status']:4s}] {c['check']:38s} {c['points']:2d}/{c['max_points']:<2d} | {c['detail']}")

    if report["jd_match"]:
        jd = report["jd_match"]
        print(f"\nJD Match Score   : {jd['jd_score']} / 100")
        print(f"Overall Score    : {report['combined_score']} / 100")
        print(f"  Required MATCH : {', '.join(jd['required_matched']) or 'None'}")
        print(f"  Required MISS  : {', '.join(jd['required_missing']) or 'None'}")
        print(f"  Preferred MATCH: {', '.join(jd['preferred_matched']) or 'None'}")
        print(f"  Preferred MISS : {', '.join(jd['preferred_missing']) or 'None'}")
        if jd["domain_missing"]:
            print(f"  Domain MISS    : {', '.join(jd['domain_missing'])}")
        if jd["stuffed_keywords"]:
            print(f"  [WARN] Keyword stuffing (>8x): {', '.join(jd['stuffed_keywords'])}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a resume PDF for ATS compatibility and JD match.")
    parser.add_argument("pdf", help="Path to resume PDF")
    parser.add_argument("--jd", help="Optional path to Job Description text/markdown file")
    parser.add_argument("--json-out", help="Optional path to save JSON report")
    parser.add_argument("--md-out", help="Optional path to save Markdown report")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"PDF not found: {pdf_path}", file=sys.stderr)
        return 1

    jd_path = Path(args.jd) if args.jd else None
    if jd_path and not jd_path.exists():
        print(f"JD file not found: {jd_path}", file=sys.stderr)
        return 1

    report = run_ats_audit(pdf_path, jd_path)
    print_console(report)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.md_out:
        out = Path(args.md_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(format_markdown(report), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
