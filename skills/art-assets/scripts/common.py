"""Shared helpers of the art-assets commands: errors, limits, image I/O, checks, and publication."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys

from PIL import Image, ImageOps

MAX_PIXELS = 40_000_000
MAX_OUTPUT_PIXELS = 100_000_000  # all pictures of one run together; 256 frames of 512x512 fit
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_FRAMES = 256
MAX_COLORS = 256
MAX_MAP_SIDE = 4096
IMAGE_FORMATS = ("PNG", "JPEG", "WEBP")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
LIGHT, DARK = (238, 238, 232), (38, 40, 48)

_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)), *(f"lpt{i}" for i in range(10))}
_HEX = re.compile(r"#?([0-9a-fA-F]{6})")

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class ArtError(Exception):
    """A failure the user can act on. ``code`` is stable; ``info`` is added to the JSON result."""

    def __init__(self, code: str, message: str, **info):
        super().__init__(message)
        self.code = code
        self.info = info


def safe_name(value: str) -> str:
    """A name that is safe as a file name on every system."""
    if len(value) > 64 or not _NAME.fullmatch(value) or value in _RESERVED:
        raise ArtError("BAD_NAME", f"{value!r}: use lower-case letters, digits, and single hyphens")
    return value


def parse_color(value: str) -> tuple[int, int, int]:
    match = _HEX.fullmatch(value.strip())
    if not match:
        raise ArtError("BAD_COLOR", f"{value!r} is not a #rrggbb color")
    digits = match.group(1)
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def hex_color(rgb) -> str:
    return "#" + "".join(f"{int(channel):02x}" for channel in rgb[:3])


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_total(sizes) -> None:
    """Refuse a set of (width, height) pictures that would not fit in memory, before it is made."""
    total = sum(width * height for width, height in sizes)
    if total > MAX_OUTPUT_PIXELS:
        raise ArtError("TOO_LARGE", f"the result would hold {total:,} pixels, over {MAX_OUTPUT_PIXELS:,}; "
                       "ask for a smaller size or fewer pictures at once")


def _png_depth(path) -> int:
    """Bits per channel in a PNG header. Pillow opens 16-bit color PNGs as 8-bit without saying so."""
    with open(path, "rb") as handle:
        head = handle.read(25)
    return head[24] if len(head) == 25 and head[:8] == b"\x89PNG\r\n\x1a\n" else 8


def load_image(path) -> Image.Image:
    """Read one still 8-bit PNG, JPEG, or WebP as RGBA. The header is checked before any pixel is decoded."""
    path = Path(path)
    if not path.is_file():
        raise ArtError("NOT_FOUND", f"no such image file: {path}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ArtError("TOO_LARGE", f"{path.name} is over {MAX_FILE_BYTES // 2**20} MB")
    try:
        with Image.open(path, formats=IMAGE_FORMATS) as image:
            width, height = image.size
            if width * height > MAX_PIXELS:
                raise ArtError("TOO_LARGE", f"{path.name} has {width}x{height} pixels, over {MAX_PIXELS:,}")
            if getattr(image, "n_frames", 1) > 1:
                raise ArtError("ANIMATED", f"{path.name} is animated; give one still image per frame")
            if image.mode.startswith(("I", "F")) or _png_depth(path) > 8:
                raise ArtError("BIT_DEPTH", f"{path.name} is not an 8-bit image; convert it first")
            image.load()
            return ImageOps.exif_transpose(image).convert("RGBA")
    except ArtError:
        raise
    except Image.DecompressionBombError as exc:
        raise ArtError("TOO_LARGE", f"{path.name} is over {MAX_PIXELS:,} pixels") from exc
    except Exception as exc:  # damaged files, above all damaged EXIF, make Pillow raise almost any type
        raise ArtError("BAD_IMAGE", f"{path.name} cannot be read as PNG, JPEG, or WebP: {exc}") from exc


def save_png(image: Image.Image, path) -> None:
    """Write pixels only: a fresh image carries no EXIF, text, or color profile of its source."""
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    clean.save(path, format="PNG")


def list_images(folder) -> list[Path]:
    folder = Path(folder)
    if not folder.is_dir():
        raise ArtError("NOT_FOUND", f"no such folder: {folder}")
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
    if not files:
        raise ArtError("NOT_FOUND", f"no images in {folder}")
    if len(files) > MAX_FRAMES:
        raise ArtError("TOO_MANY", f"{folder} holds {len(files)} images; the limit is {MAX_FRAMES}")
    return files


def read_json(path) -> object:
    """Strict JSON: UTF-8 with or without a BOM, no duplicate keys, no NaN or Infinity, no broken characters."""
    path = Path(path)
    if not path.is_file():
        raise ArtError("NOT_FOUND", f"no such file: {path}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ArtError("TOO_LARGE", f"{path.name} is over {MAX_FILE_BYTES // 2**20} MB")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result

    def constant(name):
        raise ValueError(f"{name} is not allowed")

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs, parse_constant=constant)
        json.dumps(data, ensure_ascii=False).encode("utf-8")  # an escaped half character could not be written back
        return data
    except (ValueError, RecursionError) as exc:
        raise ArtError("BAD_JSON", f"{path.name}: {exc}") from exc


def write_json(path, data) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")


class Report:
    """Checks of one run. A failed check stops publication unless the caller keeps failed output."""

    def __init__(self, command: str, not_proven):
        self.command = command
        self.not_proven = list(not_proven)
        self.checks: list[dict] = []
        self.data: dict = {}

    def add(self, check: str, status: str, value=None, limit=None, detail: str = "") -> None:
        if status not in ("pass", "warn", "fail"):
            raise ValueError(status)
        entry = {"id": check, "status": status}
        if value is not None:
            entry["value"] = value
        if limit is not None:
            entry["limit"] = limit
        if detail:
            entry["detail"] = detail
        self.checks.append(entry)

    @property
    def status(self) -> str:
        found = {check["status"] for check in self.checks}
        return "fail" if "fail" in found else "warn" if "warn" in found else "pass"

    def as_dict(self) -> dict:
        return {"command": self.command, "status": self.status, "checks": self.checks,
                "not_proven": self.not_proven, **self.data}

    def summary(self) -> dict:
        """The short form for standard output: every check that did not pass, and what still needs eyes."""
        return {"command": self.command, "status": self.status,
                "checks": [check for check in self.checks if check["status"] != "pass"],
                "not_proven": self.not_proven}


@contextlib.contextmanager
def publish(out, report: Report | None = None, keep_failed: bool = False):
    """Yield a staging folder that becomes ``out`` in one rename, or disappears.

    ``out`` must not exist. With a report, a failed check raises CHECK_FAILED: nothing is published, or with
    ``keep_failed`` the folder is published for inspection and the error is still raised.
    """
    out = Path(os.path.abspath(out))
    if os.path.lexists(out):
        raise ArtError("OUTPUT_EXISTS", f"{out} already exists; choose a new folder")
    new_parents = [parent for parent in out.parents if not os.path.exists(parent)]  # nearest first
    # os.mkdir, not tempfile.mkdtemp: mkdtemp leaves an owner-only ACL on the published folder on Windows.
    stage = out.parent / f".{out.name}.{secrets.token_hex(6)}.tmp"
    try:
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            os.mkdir(stage)
        except OSError as exc:
            raise ArtError("BAD_OUTPUT", f"cannot create the folder {out}: {exc.strerror}") from exc
        yield stage
        failed = report is not None and report.status == "fail"
        if report is not None:
            write_json(stage / "report.json", report.as_dict())
        if failed and not keep_failed:
            raise ArtError("CHECK_FAILED", "a check failed, so nothing was written; --keep-failed keeps the "
                           "output for inspection", **report.summary())
        if os.path.lexists(out):
            raise ArtError("OUTPUT_EXISTS", f"{out} appeared during the run; nothing was replaced")
        os.rename(stage, out)
        if failed:
            raise ArtError("CHECK_FAILED", "a check failed; the output was kept for inspection only",
                           out=str(out), **report.summary())
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        if not out.exists():
            for parent in new_parents:
                with contextlib.suppress(OSError):  # it was never made, or another run has put something in it
                    parent.rmdir()


def emit(data: dict) -> None:
    """One ASCII JSON line on standard output."""
    sys.stdout.write(json.dumps(data, ensure_ascii=True, allow_nan=False) + "\n")
    sys.stdout.flush()


def note(message: str) -> None:
    """Progress for people, on standard error."""
    print(message.encode("ascii", "backslashreplace").decode("ascii"), file=sys.stderr, flush=True)


def on_grounds(images, *, scale: int = 1, gap: int = 8, columns: int = 8, ground_y: int | None = None) -> Image.Image:
    """Images in rows over a light ground, then the same rows over a dark one, for looking at edges.

    ``ground_y`` draws a line at that height of every image (the shared ground line of frames).
    """
    from PIL import ImageDraw
    images = [image.convert("RGBA") for image in images]
    if scale > 1:
        images = [image.resize((image.width * scale, image.height * scale), Image.NEAREST) for image in images]
    cell_w = max(image.width for image in images)
    cell_h = max(image.height for image in images)
    columns = max(1, min(columns, len(images)))
    rows = -(-len(images) // columns)
    half_h = rows * (cell_h + gap) + gap
    sheet = Image.new("RGBA", (columns * (cell_w + gap) + gap, half_h * 2), LIGHT + (255,))
    sheet.paste(DARK + (255,), (0, half_h, sheet.width, sheet.height))
    draw = ImageDraw.Draw(sheet)
    for part in range(2):
        for index, image in enumerate(images):
            x = gap + (index % columns) * (cell_w + gap)
            y = gap + (index // columns) * (cell_h + gap) + part * half_h
            sheet.alpha_composite(image, (x, y))
            if ground_y is not None:
                line = y + (ground_y + 1) * scale
                draw.line((x, line, x + cell_w - 1, line), fill=(230, 80, 60, 255))
    return sheet.convert("RGB")
