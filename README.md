# Dynamic High-ATS Resume Pipeline (`resume-ai`)

> **Setting up on a new computer?** Give [SETUP_FOR_NEW_COMPUTER.md](SETUP_FOR_NEW_COMPUTER.md) to Antigravity there — it includes all repo links, reasoning, architecture, exact install commands, and troubleshooting notes.

Built by combining the best open-source resume tools & patterns:
- **[RenderCV](https://github.com/rendercv/rendercv)** (Typst engine, built-in `engineeringresumes`, `sb2nov`, `classic` single-column ATS themes)
- **[Resume-Matcher](https://github.com/srbhr/Resume-Matcher)** style deterministic ATS simulation (`pdfminer.six` + `pypdf` cross-check, keyword matching, action-verb & metric audit)

## Folder Layout
- `input/` — Drop your existing resume PDF/DOCX here (parsed into `input/extracted_resume.txt`)
- `profile/master_profile.yaml` — Your single source of truth (verified facts only)
- `jobs/` — Target Job Descriptions (`.txt` / `.md`)
- `tailored/` — Per-job tailored RenderCV YAML files
- `output/` — Generated ATS-ready PDFs, PNG previews, and `*_ats_report.md`
- `scripts/` — Automation scripts (`extract_resume.py`, `ats_check.py`, `build_resume.py`)

## Quick Commands (Windows PowerShell)

1. **Extract text from your existing resume PDF:**
   ```powershell
   .\.venv\Scripts\python.exe scripts\extract_resume.py input\your_resume.pdf
   ```
2. **Generate a tailored ATS PDF + Audit Report:**
   ```powershell
   .\.venv\Scripts\python.exe scripts\build_resume.py tailored\<job>.yaml --jd jobs\<job>.txt --out-name Name_Role_Company
   ```
3. **Override template theme (`engineeringresumes`, `sb2nov`, `classic`):**
   ```powershell
   .\.venv\Scripts\python.exe scripts\build_resume.py tailored\<job>.yaml --jd jobs\<job>.txt --theme sb2nov --out-name Name_Role_Company
   ```
4. **Audit any existing PDF against a JD:**
   ```powershell
   .\.venv\Scripts\python.exe scripts\ats_check.py output\Name_Role_Company.pdf --jd jobs\<job>.txt
   ```
