"""Extract text and contact details from an existing resume (PDF, DOCX, TXT, MD)."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "input"


def extract_pdf(path: Path) -> str:
    text = ""
    try:
        from pdfminer.high_level import extract_text as pdfminer_extract

        text = pdfminer_extract(str(path)) or ""
    except Exception as exc:
        print(f"[warn] pdfminer failed: {exc}", file=sys.stderr)

    if len(text.strip()) < 50:
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = [p.extract_text() or "" for p in reader.pages]
            alt_text = "\n\n".join(pages)
            if len(alt_text.strip()) > len(text.strip()):
                text = alt_text
        except Exception as exc:
            print(f"[warn] pypdf failed: {exc}", file=sys.stderr)

    return text


def extract_docx(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    parts: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_any(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix == ".docx":
        return extract_docx(path)
    if suffix in {".txt", ".md", ".yaml", ".yml", ".json"}:
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"Unsupported file type: {suffix} (use .pdf, .docx, .txt, or .md)")


def detect_contacts(text: str) -> dict[str, list[str]]:
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)))
    phones = sorted(
        set(
            m.strip()
            for m in re.findall(r"(?:\+?\d[\d\s\-()]{8,18}\d)", text)
            if 9 <= len(re.sub(r"\D", "", m)) <= 15
        )
    )
    urls = sorted(
        set(
            re.findall(
                r"(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[A-Za-z0-9\-_%/]+|github\.com/[A-Za-z0-9\-_]+|gitlab\.com/[A-Za-z0-9\-_]+|[A-Za-z0-9.-]+\.(?:dev|io|me|app|com|org|net)(?:/[^\s,;)]*)?)",
                text,
                flags=re.IGNORECASE,
            )
        )
    )
    filtered_urls = [
        u for u in urls if not any(u.lower() in e.lower() for e in emails) and "@" not in u
    ]
    return {"emails": emails, "phones": phones, "urls": filtered_urls[:20]}


def find_latest_input() -> Path | None:
    if not INPUT_DIR.exists():
        return None
    candidates = [
        p
        for p in INPUT_DIR.iterdir()
        if p.is_file()
        and p.suffix.lower() in {".pdf", ".docx", ".txt", ".md"}
        and p.name != "extracted_resume.txt"
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract text from a resume file.")
    parser.add_argument("file", nargs="?", help="Path to resume file (defaults to newest in input/)")
    parser.add_argument(
        "--out",
        default=str(INPUT_DIR / "extracted_resume.txt"),
        help="Output path for extracted plain text",
    )
    args = parser.parse_args()

    target = Path(args.file) if args.file else find_latest_input()
    if target is None or not target.exists():
        print("No input resume found. Put your PDF/DOCX in input/ or pass a path.", file=sys.stderr)
        return 1

    text = extract_any(target)
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text + "\n", encoding="utf-8")

    contacts = detect_contacts(text)
    words = len(re.findall(r"\S+", text))

    print(f"Source     : {target}")
    print(f"Saved text : {out_path}")
    print(f"Words      : {words}")
    print(f"Emails     : {', '.join(contacts['emails']) or '(none detected)'}")
    print(f"Phones     : {', '.join(contacts['phones']) or '(none detected)'}")
    print(f"Links      : {', '.join(contacts['urls'][:6]) or '(none detected)'}")
    print("\n--- Extracted Preview (first 25 lines) ---")
    for line in text.splitlines()[:25]:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
