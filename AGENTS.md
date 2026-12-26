# Agent Instructions — Dynamic High-ATS Resume Builder

Whenever the user sends a **resume PDF/text** or a **Job Description (JD)** in this workspace (including from mobile Antigravity), follow this exact workflow end-to-end:

## 1. Updating the Master Profile (when user provides their resume)
- Save/locate the resume in `input/`.
- Run `.\.venv\Scripts\python.exe scripts\extract_resume.py <path>` to extract raw text and contacts.
- Convert **only verified facts** into `profile/master_profile.yaml` (never invent companies, roles, dates, degrees, tools, or metrics). Keep existing details accurate.

## 2. Tailoring a Resume for a New Job Description
1. Save the pasted JD verbatim to `jobs/<role_company>.txt`.
2. Analyze required vs preferred skills, role focus, exact phrasing, and key responsibilities.
3. Create `tailored/<role_company>.yaml` from `profile/master_profile.yaml`:
   - Use strict single-column ATS theme (`engineeringresumes` default; `sb2nov` if requested).
   - Prioritize relevant experience/projects and reorder skills so JD-matched verified skills appear first.
   - Rewrite bullets with strong action verbs + truthful metrics, naturally incorporating exact JD terminology where genuinely supported by the master profile.
   - Target **1 crisp page** for 0–5 years experience (or 2 clean pages if senior/extensive).
   - **Zero hallucination rule:** never add a skill or metric that is not supported by the user's real resume or explicit confirmation.
4. Build and audit:
   ```powershell
   .\.venv\Scripts\python.exe scripts\build_resume.py tailored\<role_company>.yaml --jd jobs\<role_company>.txt --out-name <FullName_Role_Company>
   ```
5. Review the audit report (`output/<FullName_Role_Company>_ats_report.md`):
   - If ATS Format Score < 90, fix formatting/action verbs/length/contact issues and re-render.
   - Visually inspect the generated PNG preview (`output/<FullName_Role_Company>.png`) with `read_file` to ensure zero overflow, balanced margins, clean typography, and crisp layout.
6. Reply concisely with:
   - Clickable `file://` link to the final **PDF**, **PNG preview**, and **ATS report**
   - ATS Format Score & JD Match Score
   - Honest list of **missing JD keywords** the user can confirm if they actually know them.
