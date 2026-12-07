"""Render HTML, PDF, or PPTX for local visual review."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from presentation import write_json
from validate_presentation import validate_geometry

SCRIPTS = Path(__file__).resolve().parent


def find_browser(explicit):
    if explicit:
        executable = shutil.which(explicit) or Path(explicit)
        if Path(executable).is_file():
            return str(Path(executable).resolve())
        raise ValueError(f"Browser executable not found: {explicit}")
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome", "msedge", "microsoft-edge"):
        executable = shutil.which(name)
        if executable:
            return executable
    for path in (
        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ):
        if path.is_file():
            return str(path)
    raise ValueError("Use an installed Chromium browser or pass --browser.")


def run(command):
    result = subprocess.run(command, capture_output=True, timeout=90)
    if result.returncode:
        lines = result.stderr.decode("utf-8", errors="replace").strip().splitlines()
        if not lines:
            lines = result.stdout.decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError(f"{Path(command[0]).name}: exit {result.returncode}. " + " ".join(lines[-5:]))
    return result.stdout.decode("utf-8", errors="replace")


def require_file(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Renderer did not produce {path.name}.")


def raster_pdf(pdf, output, pages=None):
    output.mkdir()
    tool = shutil.which("pdftoppm")
    if tool:
        run([tool, "-png", "-scale-to", "1280", str(pdf), str(output / "page")])
        images = sorted(output.glob("page-*.png"), key=lambda file: int(file.stem.split("-")[-1]))
        for index, file in enumerate(images, 1):
            file.rename(output / f"slide-{index:03}.png")
    elif os.name == "nt":
        shell = shutil.which("powershell.exe")
        if not shell:
            raise RuntimeError("Windows PowerShell 5.1 is needed for the Windows PDF rasterizer.")
        run([shell, "-NoProfile", "-NonInteractive", "-File", str(SCRIPTS / "raster_pdf.ps1"),
             str(pdf), str(output)])
    else:
        raise RuntimeError("Use an available pdftoppm to rasterize the actual PDF.")
    return checked_images(output, pages)


def checked_images(output, pages=None):
    images = sorted(output.glob("slide-*.png"))
    if not images or (pages is not None and len(images) != pages):
        raise RuntimeError(f"Unexpected rendered page count: {len(images)}. Expected {pages or 'at least one'}.")
    for file in images:
        require_file(file)
    return len(images)


def render_html(path, output, browser, also_pdf, geometry_only):
    with TemporaryDirectory(prefix="presentation-browser-") as profile:
        command = [
            browser, "--headless", "--disable-background-networking", "--no-first-run",
            "--no-default-browser-check", "--no-proxy-server", "--hide-scrollbars",
            f"--user-data-dir={profile}",
        ]
        url = path.as_uri()
        dom = run([*command, "--virtual-time-budget=4500", "--dump-dom", url + "?qa=1"])
        match = re.search(r'<script\b[^>]*\bid="presentation-geometry"[^>]*>(.*?)</script>', dom, flags=re.S)
        if not match:
            raise RuntimeError("No geometry marker found. Use HTML built with build_html.py.")
        geometry = json.loads(match.group(1))
        layout = validate_geometry(geometry)
        write_json(output / "geometry.json", geometry)
        write_json(output / "layout-report.json", layout)
        details = {"layout_status": layout["status"], "slides": len(geometry["slides"])}
        if geometry_only:
            return details
        images = output / "html-pages"
        images.mkdir()
        for index, slide in enumerate(geometry["slides"], 1):
            screenshot = images / f"slide-{index:03}.png"
            size = f'{round(slide["width"])},{round(slide["height"])}'
            run([*command, f"--window-size={size}", "--force-device-scale-factor=1",
                 "--virtual-time-budget=4500", f"--screenshot={screenshot}",
                 url + "?" + urlencode({"slide": slide["id"]})])
            require_file(screenshot)
        details["html_pages"] = checked_images(images, details["slides"])
        if also_pdf:
            pdf_path = output / "presentation.pdf"
            run([*command, "--no-pdf-header-footer", "--virtual-time-budget=4500",
                 f"--print-to-pdf={pdf_path}", url])
            require_file(pdf_path)
            details["pdf_pages"] = raster_pdf(pdf_path, output / "pdf-pages", details["slides"])
        return details


def render_powerpoint(path, output, app):
    if app == "powerpoint":
        shell = shutil.which("powershell.exe")
        if not shell:
            raise RuntimeError("Use Windows PowerShell and an available desktop PowerPoint.")
        pages = output / "pptx-pages"
        pages.mkdir()
        run([shell, "-NoProfile", "-NonInteractive", "-File", str(SCRIPTS / "render_powerpoint.ps1"),
             str(path), str(pages)])
        return checked_images(pages)

    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        raise RuntimeError("Use an available LibreOffice Impress or select --office-renderer powerpoint.")
    with TemporaryDirectory(prefix="presentation-office-") as profile:
        uri = Path(profile).as_uri()
        run([office, f"-env:UserInstallation={uri}", "--headless", "--convert-to", "pdf",
             "--outdir", str(output), str(path)])
    converted = output / f"{path.stem}.pdf"
    require_file(converted)
    return raster_pdf(converted, output / "pptx-pages")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--browser")
    parser.add_argument("--pdf", action="store_true", help="Also export and rasterize the PDF from HTML.")
    parser.add_argument("--geometry-only", action="store_true", help="Collect DOM geometry only, without images.")
    parser.add_argument("--office-renderer", choices=["powerpoint", "libreoffice"], default="libreoffice")
    args = parser.parse_args()
    path = args.input.resolve()
    output = args.out_dir.resolve()
    suffix = path.suffix.lower()
    if suffix not in {".html", ".pdf", ".pptx"} or not path.is_file():
        parser.error("Provide an existing HTML, PDF or PPTX file.")
    if (args.pdf and (suffix != ".html" or args.geometry_only)) or (args.geometry_only and suffix != ".html"):
        parser.error("--pdf and --geometry-only apply to HTML and cannot be combined.")
    try:
        output.mkdir(parents=True)
    except OSError as error:
        parser.exit(1, f"Use a new output directory: {error}\n")
    result = {"status": "pass", "input": path.name, "visual_review": "unverified"}
    try:
        if suffix == ".html":
            browser = find_browser(args.browser)
            result["renderer"] = Path(browser).name
            result.update(render_html(path, output, browser, args.pdf, args.geometry_only))
            if result["layout_status"] != "pass":
                result["status"] = "fail"
        elif suffix == ".pdf":
            result["pdf_pages"] = raster_pdf(path, output / "pdf-pages")
        else:
            result["renderer"] = args.office_renderer
            result["pptx_pages"] = render_powerpoint(path, output, args.office_renderer)
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        result.update(status="fail", error=str(error))
    write_json(output / "render-report.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "pass")


if __name__ == "__main__":
    sys.exit(main())
