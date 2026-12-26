# Dynamic High-ATS Resume Builder — Setup & Instructions for New Computer Antigravity

> **How to use this file:** Copy this entire `resume-ai` folder (or clone it from GitHub) to the new computer, open it in Antigravity, and send this one-line prompt:
>
> `"Read SETUP_FOR_NEW_COMPUTER.md and AGENTS.md completely. Install all dependencies, verify the setup with the sample test, and confirm you are ready for my resume PDF and Job Descriptions."`

---

## 1. Open-Source Repos & Tools Used (Links + Why Each Was Chosen)

We researched the highest-rated, most-downloaded open-source resume tools on GitHub and combined the **best pieces of each** into one fast, local, zero-API-key pipeline:

### Active Engine & Templates Used in This Project

| Repo / Package | GitHub / Source Link | Popularity | How We Use It | Why We Chose It |
| :--- | :--- | :--- | :--- | :--- |
| **RenderCV** | https://github.com/rendercv/rendercv | ~18.2K ★ · 1M+ PyPI downloads | **Primary PDF & PNG generator** (`rendercv[full]==2.8`) | Ships with **Typst** built-in (no huge MiKTeX/LaTeX install needed), validates YAML via Pydantic, renders razor-sharp vector PDFs + PNG previews in seconds on Windows/Linux/macOS, and includes ATS-safe single-column themes. |
| **Resume-Matcher** *(pattern adopted)* | https://github.com/srbhr/Resume-Matcher | ~29.7K ★ · ~5.2K forks | **Architecture adopted in `scripts/ats_check.py`** *(full web app not cloned)* | Its best strength is deterministic, code-based ATS simulation (`pdfminer` extraction) and anti-hallucination JD tailoring. We implemented that logic cleanly as a lightweight local Python script—no Docker, Next.js, FastAPI, OpenAI API key, or Ollama required. |
| **sb2nov/resume** *(built-in theme)* | https://github.com/sb2nov/resume | ~7.1K ★ · ~1.9K forks | Available via `--theme sb2nov` | Classic minimalist single-column developer resume with maximum compatibility on legacy ATS parsers. |
| **jakegut/resume** *(inspired theme)* | https://github.com/jakegut/resume | ~2.8K ★ · ~752 forks | Default via `theme: engineeringresumes` | Gold-standard single-column layout recommended across `r/EngineeringResumes` for freshers and software engineers. |

### Other Top Repos Evaluated (Why NOT Used as Primary Engine)

| Repo | Link | Popularity | Why Skipped Here |
| :--- | :--- | :--- | :--- |
| **Reactive Resume** | https://github.com/reactive-resume/reactive-resume | ~47K ★ | Great visual drag-and-drop web app, but requires hosting a full web stack instead of fast, scriptable YAML → PDF tailoring by an AI agent. |
| **Awesome-CV** | https://github.com/posquit0/Awesome-CV | ~29.1K ★ | Visually modern LaTeX CV, but requires external XeLaTeX/LuaLaTeX setup and uses icon fonts that can extract as garbage glyphs (e.g. `(cid:131)`) on strict ATS parsers. |
| **Open-Resume** | https://github.com/xitanggg/open-resume | ~9K ★ | Good browser-based parser/builder; we already replicate deterministic PDF parsing locally with `pdfminer.six` + `pypdf`. |

### Python Packages Installed (`requirements.txt`)

- `rendercv[full]` (tested on `2.8` with `typst==0.15.2`, `rendercv-fonts==0.5.1`) — Compiles structured YAML into vector PDF and PNG previews.
- `pdfminer.six` (tested on `20260107`) — Primary ATS text extraction simulation.
- `pypdf` (tested on `7.4.2`) — Secondary parser used to cross-check reading order and token consistency (`pdfminer` vs `pypdf`).
- `python-docx` (tested on `1.2.0`) — Extracts text from `.docx` resumes in `scripts/extract_resume.py`.
- `pyyaml` (tested on `6.0.5`) — Applies CLI theme overrides (`--theme`) in `scripts/build_resume.py`.

---

## 2. How This Project Works (Architecture & Flow)

```mermaid
flowchart LR
    A["Existing Resume PDF/DOCX"] --> B["scripts/extract_resume.py"]
    B --> C["profile/master_profile.yaml (Verified Facts Only)"]
    D["Target Job Description (JD)"] --> E["jobs/<role_company>.txt"]
    C --> F["Agent Tailors Resume (Zero Hallucination)"]
    E --> F
    F --> G["tailored/<role_company>.yaml"]
    G --> H["scripts/build_resume.py (RenderCV + Typst)"]
    H --> I["output/<Name>.pdf + <Name>.png"]
    I --> J["scripts/ats_check.py (pdfminer + pypdf + JD Audit)"]
    J --> K["output/<Name>_ats_report.md"]
```

### Folder & File Map

- `AGENTS.md` — Always-on workflow rules that Antigravity automatically follows for every JD / resume request.
- `README.md` — Short quick-reference CLI commands.
- `requirements.txt` — Exact Python dependencies to install.
- `.gitignore` — Prevents accidentally pushing `.venv/`, personal resumes (`input/`, `gokul-krishnan-cv/`), `profile/master_profile.yaml`, `jobs/`, `tailored/`, and `output/` to GitHub.
- `scripts/extract_resume.py` — Parses `.pdf`, `.docx`, `.txt`, or `.md` resumes and detects email, phone, and URLs cleanly.
- `scripts/build_resume.py` — One-command builder: validates YAML → runs `rendercv render` → copies final PDF & PNG preview to `output/` → automatically runs `ats_check.py` → writes Markdown report.
- `scripts/ats_check.py` — Deterministic ATS auditor:
  - **ATS Format & Parse Score (0–100):** clean text extraction (0 corrupted/icon glyphs), `pdfminer` vs `pypdf` agreement, contact info, standard section headers, page count & word count, action verbs & quantified metrics, dates & file size.
  - **JD Match Score (0–100):** required vs preferred tech keyword matching, extra domain terms, keyword stuffing warning (`>8x`), and honest missing-keyword list.
- `profile/master_profile.yaml` — Single source of truth for the candidate's real verified details (**replace with your own details on the new computer!**).
- `input/` — Place raw existing resume PDF/DOCX files here.
- `jobs/` — Save each target Job Description verbatim here (`<role_company>.txt`).
- `tailored/` — Save each job-specific tailored YAML here (`<role_company>.yaml`).
- `output/` — Final generated PDFs, PNG previews, and `*_ats_report.md` reports.
- `samples/` — Safe demo input (`sample_resume.yaml`, `sample_jd.txt`) and verified reference output (`samples/demo_output/`) for testing the installation.

---

## 3. Exact Installation Steps (Instructions for Antigravity on New Computer)

### Option A — Windows PowerShell (No Admin Required, Recommended)

1. Install **`uv`** in user space (avoids `winget` admin UAC prompts for VC++ Redistributable):
   ```powershell
   powershell -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
   ```
2. Create a Python 3.12 virtual environment and install all packages from `requirements.txt`:
   ```powershell
   $uv = "$env:USERPROFILE\.local\bin\uv.exe"
   & $uv venv --python 3.12 .venv
   & $uv pip install --python .venv\Scripts\python.exe -r requirements.txt
   ```
   *(If `python` 3.11+ is already installed on the machine, `python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt` also works.)*
3. Ensure workspace directories exist:
   ```powershell
   @("input","jobs","tailored","output") | ForEach-Object { New-Item -ItemType Directory -Force -Path $_ | Out-Null }
   ```
4. **Verify installation end-to-end using the sample resume + sample JD:**
   ```powershell
   .\.venv\Scripts\python.exe scripts\build_resume.py samples\sample_resume.yaml --jd samples\sample_jd.txt --out-name install_check
   ```
   Expected result:
   - `output\install_check.pdf` (1 page, ~33 KB)
   - `output\install_check.png`
   - `output\install_check_ats_report.md`
   - **ATS Format Score: `100 / 100`**, **100.0% parser consistency**, **JD Match Score: `89 / 100`**, **Required MISS: None**
   - Clean up the test files afterward:
     ```powershell
     Remove-Item -Force output\install_check* -ErrorAction SilentlyContinue
     ```

### Option B — macOS / Linux / Cloud Remote Agent

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
mkdir -p input jobs tailored output
.venv/bin/python scripts/build_resume.py samples/sample_resume.yaml --jd samples/sample_jd.txt --out-name install_check
rm -f output/install_check*
```

### Optional — If You Also Want the Full `Resume-Matcher` Web App

Only needed if you specifically want a standalone browser UI with Ollama/OpenAI API keys (NOT required for this CLI workflow):
```bash
git clone https://github.com/srbhr/Resume-Matcher.git
```

---

## 4. How Resumes Are Created & Tailored (Step-by-Step Workflow)

Whenever the user sends a **resume PDF/DOCX/text** or a **Job Description (JD)** (from desktop or mobile Antigravity):

### Step 1: Build the User's Master Profile (Once per Person)
1. Save the user's resume PDF/DOCX into `input/`.
2. Run:
   ```powershell
   .\.venv\Scripts\python.exe scripts\extract_resume.py input\<their_resume>.pdf
   ```
3. **Also visually inspect** PDFs using `read_file` to catch icon corruption (`(cid:131)`), multi-column layouts, reversed dates, or discrepancies across versions.
4. Write **only verified facts** into `profile/master_profile.yaml` (never invent employers, degrees, dates, skills, or metrics).
5. Flag any conflicts (e.g., two different CGPAs) or missing links (GitHub/portfolio/LinkedIn) to the user for confirmation.

### Step 2: Tailor for Any New Job Description
1. Save the pasted JD verbatim to `jobs/<role_company>.txt`.
2. Analyze required vs preferred skills, responsibilities, role title, and exact phrasing.
3. Create `tailored/<role_company>.yaml` from `profile/master_profile.yaml`:
   - Default theme: `engineeringresumes` (strict single-column ATS format). Use `--theme sb2nov` if requested.
   - Reorder `skills` so JD-matched **verified** skills appear first.
   - Tailor `summary` and rewrite project/experience bullets with **strong action verbs** and **truthful metrics** using exact JD phrasing where genuinely supported.
   - Keep **1 crisp page** for 0–5 years experience (tune margins/font size if needed — recommended defaults below).
   - **ZERO HALLUCINATION RULE:** Never add a skill, framework, tool, or metric not present in the user's real resume or explicitly confirmed by the user.
4. Build and audit:
   ```powershell
   .\.venv\Scripts\python.exe scripts\build_resume.py tailored\<role_company>.yaml --jd jobs\<role_company>.txt --out-name <FullName_Role_Company>
   ```
5. Review `output/<FullName_Role_Company>_ats_report.md`:
   - Target ATS Format Score **>= 90** (or explain clearly if lower purely due to thin source content like 1 project / missing GitHub link).
   - Inspect `output/<FullName_Role_Company>.png` visually with `read_file` to confirm clean single-page layout, balanced spacing, zero overflow, and crisp typography.
6. Reply concisely with:
   - Clickable links to the **PDF**, **PNG preview**, and **ATS report**
   - **ATS Format Score** & **JD Match Score**
   - Honest list of **missing JD keywords** the user can confirm if they genuinely know them (plus note which tools to learn/build if it's a real gap).

---

## 5. Known Technical Gotchas (Already Solved — Don't Regress!)

1. **RenderCV 2.8 CLI flags:**
   - Use `--output-folder <dir>` (NOT `--output-folder-name`).
   - Pass `--dont-generate-html --dont-generate-markdown`.
   - **DO NOT** pass `--dont-generate-typst` — in RenderCV 2.8 disabling Typst implicitly disables PDF and PNG generation!
2. **1-page crisp `design` settings (hides `"Last updated..."` top note):**
   ```yaml
   design:
     theme: engineeringresumes
     page:
       size: us-letter
       top_margin: 0.45in
       bottom_margin: 0.45in
       left_margin: 0.5in
       right_margin: 0.5in
       show_footer: false
       show_top_note: false
     typography:
       font_size:
         body: 9.5pt
         name: 22pt
         connections: 9pt
     sections:
       space_between_regular_entries: 0.28cm
       space_between_text_based_entries: 0.1cm
   ```
   *(For sparser fresher resumes with 1 project, `0.5in/0.55in` margins and `body: 10pt` look well-balanced.)*
3. **Action verb bullet count note in `ats_check.py`:** Certification and Education bullets are included in the raw bullet count regex, so verify actual Experience/Project bullets separately when interpreting the metric.
4. **Indian phone numbers in RenderCV:** `phonenumbers` formats `+91 70101 34144` in national style (`070101 34144`) by default; ATS parsers still extract it cleanly.
5. **Privacy / Git hygiene:** Never commit personal PDFs, `profile/master_profile.yaml`, `input/`, `jobs/`, `tailored/`, or `output/` when sharing this repo with a friend — `.gitignore` already excludes them.
