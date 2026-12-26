"""One-command dynamic resume builder: YAML -> RenderCV PDF -> ATS Audit Report."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

# Allow importing sibling script directly
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from ats_check import format_markdown, print_console, run_ats_audit  # noqa: E402

ROOT = SCRIPT_DIR.parent
OUTPUT_DIR = ROOT / "output"
SUPPORTED_THEMES = ["engineeringresumes", "sb2nov", "classic", "moderncv", "engineeringclassic"]


def sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    return cleaned.strip("_") or "resume"


def find_rendercv_exe() -> str:
    venv_exe = ROOT / ".venv" / "Scripts" / "rendercv.exe"
    if venv_exe.exists():
        return str(venv_exe)
    found = shutil.which("rendercv")
    if found:
        return found
    raise FileNotFoundError(
        "rendercv executable not found. Activate .venv or run: uv pip install 'rendercv[full]'"
    )


def apply_theme_override(src_yaml: Path, theme: str, tmp_dir: Path) -> Path:
    data = yaml.safe_load(src_yaml.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML root in {src_yaml}")
    design = data.setdefault("design", {})
    if not isinstance(design, dict):
        design = {}
        data["design"] = design
    design["theme"] = theme
    patched = tmp_dir / f"patched_{src_yaml.name}"
    patched.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return patched


def build(
    yaml_path: Path,
    jd_path: Path | None,
    out_name: str | None,
    theme: str | None,
    keep_tmp: bool = False,
) -> int:
    if not yaml_path.exists():
        print(f"YAML not found: {yaml_path}", file=sys.stderr)
        return 1
    if jd_path and not jd_path.exists():
        print(f"JD file not found: {jd_path}", file=sys.stderr)
        return 1

    slug = sanitize_name(out_name or yaml_path.stem)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = OUTPUT_DIR / f".tmp_{slug}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    render_input = apply_theme_override(yaml_path, theme, tmp_dir) if theme else yaml_path
    rendercv_exe = find_rendercv_exe()

    cmd = [
        rendercv_exe,
        "render",
        str(render_input),
        "--output-folder",
        str(tmp_dir / "rendercv_out"),
        "--dont-generate-html",
        "--dont-generate-markdown",
    ]
    print(f"[1/3] Rendering PDF with RenderCV ({theme or 'yaml default theme'})...")
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        return proc.returncode

    render_out = tmp_dir / "rendercv_out"
    pdfs = sorted(render_out.glob("*.pdf"))
    if not pdfs:
        pdfs = sorted(tmp_dir.rglob("*.pdf"))
    if not pdfs:
        print("RenderCV succeeded but no PDF was found.", file=sys.stderr)
        print(proc.stdout)
        return 1

    final_pdf = OUTPUT_DIR / f"{slug}.pdf"
    shutil.copy2(pdfs[0], final_pdf)

    pngs = sorted(render_out.glob("*.png")) or sorted(tmp_dir.rglob("*.png"))
    copied_pngs: list[Path] = []
    for idx, png in enumerate(pngs, start=1):
        target_png = OUTPUT_DIR / (f"{slug}.png" if len(pngs) == 1 else f"{slug}_p{idx}.png")
        shutil.copy2(png, target_png)
        copied_pngs.append(target_png)

    if not keep_tmp:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(f"[2/3] Saved PDF: {final_pdf}")
    for p in copied_pngs:
        print(f"      Preview  : {p}")

    print("[3/3] Running ATS simulation & JD match audit...")
    report = run_ats_audit(final_pdf, jd_path)
    report_md = OUTPUT_DIR / f"{slug}_ats_report.md"
    report_md.write_text(format_markdown(report), encoding="utf-8")
    print_console(report)
    print(f"\nAudit report saved: {report_md}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an ATS-optimized PDF resume and audit it.")
    parser.add_argument("yaml", nargs="?", help="Path to tailored RenderCV YAML file")
    parser.add_argument("--jd", help="Path to target Job Description (.txt/.md)")
    parser.add_argument("--out-name", help="Output base name without extension (e.g., Name_Role_Company)")
    parser.add_argument("--theme", help=f"Override theme ({', '.join(SUPPORTED_THEMES)})")
    parser.add_argument("--keep-tmp", action="store_true", help="Keep intermediate RenderCV folder")
    parser.add_argument("--list-themes", action="store_true", help="List recommended ATS themes")
    args = parser.parse_args()

    if args.list_themes:
        print("Recommended ATS-safe RenderCV themes:")
        for t in SUPPORTED_THEMES:
            print(f"  - {t}")
        return 0

    if not args.yaml:
        parser.error("yaml path is required unless --list-themes is set")

    return build(
        yaml_path=Path(args.yaml),
        jd_path=Path(args.jd) if args.jd else None,
        out_name=args.out_name,
        theme=args.theme,
        keep_tmp=args.keep_tmp,
    )


if __name__ == "__main__":
    raise SystemExit(main())
