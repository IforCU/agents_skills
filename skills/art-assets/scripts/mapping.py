"""Repeating textures, corner-based tilesets, tile maps with collision checks, and parallax layers."""
from __future__ import annotations

import argparse
import itertools
import math
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import common
from common import ArtError

SEAM_RATIO = 1.25        # a cut may change up to this much more than ordinary neighbors (mean against mean)
# Levels per channel. On generated grass and water, cuts nobody could see measured 2.7-4.0 and visible ones 5.6-39
# (4.3 was a faint one). The mean tells them apart; the 95th percentile did not (12.7 unseen, 14.5 seen).
SEAM_FLOOR = 4.5
MAX_OVERLAP = 256        # widest band searched for a cut; the search costs its square per line
DEFAULT_OVERLAP = 256    # textured test pictures passed more often up to here; bands of 16-64px often failed
MATERIAL_OVERLAP = 128   # 256px tiles measured the same at 128 as at 256, at a fifth of the time
PLACES = 32              # source positions tried per material; the first one often misses the seam limit
MIN_TILE, MAX_TILE = 8, 256  # the proof draws 2x2 tiles 512 times; above 256 it takes minutes
MAX_VARIANTS = 16
CANDIDATES = 64          # random source crops tried for each tile variant
MAX_WOBBLE = 0.45        # above 0.5 noise alone could flip a tile whose four corners agree
TIE = 0.5 + 1e-9         # exact halves round differently in the two mask computations
MAX_OBJECTS = 4096
MAX_REACH = 256          # line-of-sight work grows with the cube of the reach
MIN_POCKET = 16          # standable pixels; smaller unreachable slivers are rounding, not ground
NARROW = 0.75            # a target reached with this fraction of the radius is called too narrow
REVIEW_SIDE = 2048
FLIP = 0x80000000        # Tiled: horizontal flip bit of a global tile id
TILESET_SCHEMA = "art-assets.tileset.v1"
MAP_SCHEMA = "art-assets.map.v1"


# --- shared -----------------------------------------------------------------

def _premultiplied(rgba: np.ndarray) -> np.ndarray:
    """RGB scaled by alpha, plus alpha, so that invisible color never counts as a change."""
    out = rgba.astype(np.int16)
    out[..., :3] = (rgba[..., :3].astype(np.uint16) * rgba[..., 3:].astype(np.uint16) + 127) // 255
    return out


def _change(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """How much two premultiplied pixels differ: mean RGB levels, or the alpha step if larger."""
    delta = np.abs(a - b)
    return np.maximum(delta[..., :3].sum(-1, dtype=np.float32) / 3, delta[..., 3])


def _seam_values(jumps: np.ndarray, ordinary: np.ndarray) -> tuple[float, float]:
    """The mean change across a seam, and the largest value that still passes."""
    value = float(jumps.mean()) if jumps.size else 0.0
    usual = float(ordinary.mean()) if ordinary.size else 0.0
    return round(value, 2), round(max(SEAM_RATIO * usual, SEAM_FLOOR), 2)


def _rgba(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("RGBA"))


def _fit(image: Image.Image, side: int = REVIEW_SIDE) -> Image.Image:
    """Shrink a picture for looking at; never enlarges."""
    scale = side / max(image.size)
    if scale >= 1:
        return image
    return image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.BOX)


def _save_review(images, path) -> None:
    common.save_png(_fit(common.on_grounds(images, columns=1)), path)


def _result(report: common.Report, out) -> dict:
    return {**report.summary(), "out": os.path.abspath(out)}


# --- wrap -------------------------------------------------------------------

def best_cut(cost: np.ndarray, closed: bool = False) -> np.ndarray:
    """The cheapest column per row, moving at most one column per row; ``closed`` also joins last to first."""
    rows, width = cost.shape
    starts = width if closed else 1
    total = np.full((starts, width), np.inf)
    if closed:
        np.fill_diagonal(total, cost[0])
    else:
        total[0] = cost[0]
    back = np.zeros((rows, starts, width), np.int8)
    options = np.empty((3, starts, width))
    for y in range(1, rows):
        options[:] = np.inf
        options[0, :, 1:] = total[:, :-1]
        options[1] = total
        options[2, :, :-1] = total[:, 1:]
        choice = options.argmin(0)
        back[y] = choice - 1
        total = np.take_along_axis(options, choice[None], 0)[0] + cost[y]
    if closed:
        start, end = np.indices(total.shape)
        total = np.where(np.abs(start - end) <= 1, total, np.inf)
    start, column = np.unravel_index(np.argmin(total), total.shape)
    path = np.empty(rows, np.int64)
    for y in range(rows - 1, -1, -1):
        path[y] = column
        column += back[y, start, column]
    return path


def join(strip: np.ndarray, size: int, overlap: int, closed: bool = False):
    """Make rows of ``size + overlap`` pixels repeat every ``size`` pixels without mixing colors.

    Left of the cut a row takes its continuation past ``size``, right of it the original start.
    Returns the picture and the seam's mean change with its limit, measured along the cut.
    """
    pixels = _premultiplied(strip)
    differ = _change(pixels[:, :overlap], pixels[:, size:size + overlap])
    cut = best_cut(differ[:, :-1] + differ[:, 1:], closed) + 1
    take = np.arange(overlap) < cut[:, None]
    out = strip[:, :size].copy()
    out[:, :overlap][take] = strip[:, size:size + overlap][take]

    joined = _premultiplied(out)
    rows = np.arange(len(out))
    across = _change(joined[rows, cut - 1], joined[rows, cut])
    # Where the cut steps sideways, two sources also meet above and below each other.
    upper, lower = (rows, np.roll(rows, -1)) if closed else (rows[:-1], rows[1:])
    step_row, step_col = np.nonzero(take[upper] != take[lower])
    down = _change(joined[upper[step_row], step_col], joined[lower[step_row], step_col])
    ordinary = _change(pixels[:, 1:], pixels[:, :-1])
    return out, _seam_values(np.concatenate([across, down]), ordinary)


def make_repeat(source: np.ndarray, width: int, height: int, overlap: int, axis: str):
    """A ``width`` x ``height`` repeating picture from the top left of ``source``, and its seam measures."""
    seams = {}
    if axis == "x":
        out, seams["x"] = join(source[:height, :width + overlap], width, overlap)
        return out, seams
    out, seams["x"] = join(source[:height + overlap, :width + overlap], width, overlap)
    # The second cut must close on itself, or its two ends would meet as a step at the first seam.
    turned, seams["y"] = join(out.transpose(1, 0, 2), height, overlap, closed=True)
    return turned.transpose(1, 0, 2), seams


def _box_blur(values: np.ndarray, sigma: float) -> np.ndarray:
    """A wide blur at a cost that does not grow with its width, keeping linear ramps up to the edges."""
    size = 2 * int(round(sigma)) + 1
    for axis in (0, 1):
        pad = min(2 * size, values.shape[axis] - 1)
        widths = [(pad, pad) if a == axis else (0, 0) for a in (0, 1)]
        work = np.pad(values, widths, mode="reflect", reflect_type="odd")
        for _ in range(3):
            work = ndimage.uniform_filter1d(work, size, axis=axis, mode="nearest")
        values = np.take(work, np.arange(pad, pad + values.shape[axis]), axis=axis)
    return values


def even_light(source: np.ndarray) -> np.ndarray:
    """Divide out slowly changing brightness, keeping the average color."""
    rgb = source[..., :3].astype(np.float32)
    weight = source[..., 3].astype(np.float32) / 255
    if not weight.any():
        return source
    light = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    sigma = max(4.0, min(light.shape) / 8)
    cover = _box_blur(weight, sigma)
    mean = float((light * weight).sum() / weight.sum())
    local = np.where(cover > 0.05, _box_blur(light * weight, sigma) / np.maximum(cover, 0.05), mean)
    flat = rgb * (mean / np.maximum(local, 4.0))[..., None]
    for channel in range(3):
        have = float((flat[..., channel] * weight).sum())
        if have > 0:
            flat[..., channel] *= float((rgb[..., channel] * weight).sum()) / have
    out = source.copy()
    out[..., :3] = np.clip(flat + 0.5, 0, 255).astype(np.uint8)
    return out


def _size(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d{1,5})x(\d{1,5})", value)
    if not match:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, for example 512x512")
    return int(match.group(1)), int(match.group(2))


def run_wrap(args) -> dict:
    """``wrap``: turn a generated picture into a repeating one."""
    source = _rgba(common.load_image(args.input))
    high, wide = source.shape[:2]
    axes = args.axis
    if args.overlap is not None:
        overlap = args.overlap
    elif args.size:
        overlap = min(DEFAULT_OVERLAP, args.size[0] // 4)
    else:
        overlap = min(DEFAULT_OVERLAP, (min(wide, high) if axes == "xy" else wide) // 5)
    if not 2 <= overlap <= MAX_OVERLAP:
        raise ArtError("BAD_OVERLAP", f"the overlap must be 2 to {MAX_OVERLAP} pixels, not {overlap}")
    width, height = args.size or (wide - overlap, high - overlap if axes == "xy" else high)
    need = (width + overlap, height + (overlap if axes == "xy" else 0))
    if width < overlap or height < (overlap if axes == "xy" else 1) or need[0] > wide or need[1] > high:
        raise ArtError("SOURCE_TOO_SMALL", f"{width}x{height} with overlap {overlap} needs a {need[0]}x{need[1]} "
                       f"picture of at least overlap size; the input is {wide}x{high}")

    report = common.Report("wrap", ["that the repeat is not noticeable as a pattern (look at review.png)",
                                    "that shapes cut by the seam still read as shapes"])
    if args.even_light:
        source = even_light(source)
    out, seams = make_repeat(source, width, height, overlap, axes)
    for axis, (value, limit) in seams.items():
        report.add(f"seam_{axis}", "fail" if value > limit else "pass", value, limit,
                   "the cut shows; try --even-light, a larger --overlap, or another picture" if value > limit else "")
    same = [name for name, a, b in (("columns", out[:, 0], out[:, -1]), ("rows", out[0], out[-1]))
            if (name == "columns" or axes == "xy") and np.array_equal(a, b)]
    report.add("duplicate_edge", "warn" if same else "pass",
               detail=f"first and last {' and '.join(same)} are identical and will show doubled" if same else "")
    report.data.update(size=[width, height], overlap=overlap, axis=axes)

    with common.publish(args.out, report, args.keep_failed) as stage:
        image = Image.fromarray(out)
        common.save_png(image, stage / "image.png")
        repeats = np.tile(out, (3 if axes == "xy" else 1, 3, 1))
        _save_review([Image.fromarray(repeats)], stage / "review.png")
    return _result(report, args.out)


# --- tiles ------------------------------------------------------------------

def periodic_noise(tile: int, wobble: float, seed: int) -> np.ndarray:
    """Smooth noise that repeats every ``tile`` pixels, scaled to at most ``wobble``."""
    rng = np.random.default_rng([seed, 1])
    angle = 2 * np.pi * (np.arange(tile) + 0.5) / tile
    total = np.zeros((tile, tile))
    for fy, fx in itertools.product(range(-3, 4), repeat=2):
        if fx or fy:
            total += rng.normal() / math.hypot(fx, fy) * np.cos(fy * angle[:, None] + fx * angle[None, :]
                                                                 + rng.uniform(0, 2 * np.pi))
    return wobble * total / np.abs(total).max()


def tile_mask(corners, tile: int, plateau: int, bands: tuple, noise: np.ndarray) -> np.ndarray:
    """One tile from its corners (tl, tr, bl, br): 0 first material, 1 second, 2 and up the edge bands.

    ``bands`` holds the distance from the first material at which each band ends. The tile is computed that
    far past its border so that the bands do not stop there.
    """
    edge = max(bands, default=0)
    top_left, top_right, bottom_left, bottom_right = corners
    at = np.arange(-edge, tile + edge) + 0.5
    ramp = np.clip((at - plateau) / (tile - 2 * plateau), 0, 1)
    near = 1 - ramp * ramp * (3 - 2 * ramp)
    top = near * top_left + (1 - near) * top_right
    bottom = near * bottom_left + (1 - near) * bottom_right
    second = near[:, None] * top + (1 - near[:, None]) * bottom + np.pad(noise, edge, mode="wrap") > TIE
    level = second.astype(np.uint8)
    if bands and not second.all():
        distance = ndimage.distance_transform_edt(second)
        for number in reversed(range(len(bands))):
            level[second & (distance <= bands[number])] = 2 + number
    return level[edge:edge + tile, edge:edge + tile]


def world_mask(vertices: np.ndarray, tile: int, plateau: int, bands: tuple, noise: np.ndarray) -> np.ndarray:
    """The same picture computed in world coordinates from the whole vertex grid, used only to prove tiles."""
    high, wide = (vertices.shape[0] - 1) * tile, (vertices.shape[1] - 1) * tile

    def locate(length):
        pixel = np.arange(length)
        cell = pixel // tile
        far = np.minimum(np.maximum(pixel - cell * tile + 0.5 - plateau, 0) / (tile - 2 * plateau), 1)
        return pixel % tile, cell, far * far * (3 - 2 * far)

    phase_y, cell_y, far_y = locate(high)
    phase_x, cell_x, far_x = locate(wide)
    grid = vertices.astype(float)
    # Down each vertex column first, then across: one value per pixel row and vertex column.
    columns = grid[cell_y] + (grid[cell_y + 1] - grid[cell_y]) * far_y[:, None]
    value = columns.take(cell_x + 1, axis=1)
    left = columns.take(cell_x, axis=1)
    value -= left
    value *= far_x
    value += left
    value += noise.take(phase_y, axis=0).take(phase_x, axis=1)
    second = value > TIE
    level = second.view(np.uint8).copy()
    if bands and not second.all():
        # The band of a pixel is the number of band ends it lies beyond.
        band = np.searchsorted(bands, ndimage.distance_transform_edt(second), side="left")
        level[second & (band < len(bands))] = 2 + band[second & (band < len(bands))]
    return level


def prove_seams(tile: int, plateau: int, bands: tuple, noise: np.ndarray) -> tuple[int, int]:
    """Join tiles for all 512 vertex layouts of 2x2 cells and compare with the world computation.

    Returns (layouts that differ, pixels that differ). Pixels as close to the outside as the bands
    are wide have no neighbors here.
    """
    edge = max(bands, default=0)
    tiles = {c: tile_mask(c, tile, plateau, bands, noise) for c in itertools.product((0, 1), repeat=4)}
    inner = slice(edge, 2 * tile - edge)
    layouts = pixels = 0
    for bits in itertools.product((0, 1), repeat=9):
        v = np.array(bits).reshape(3, 3)
        joined = np.block([[tiles[(v[i, j], v[i, j + 1], v[i + 1, j], v[i + 1, j + 1])] for j in range(2)]
                           for i in range(2)])
        wrong = int((joined != world_mask(v, tile, plateau, bands, noise))[inner, inner].sum())
        layouts += wrong > 0
        pixels += wrong
    return layouts, pixels


def _excess(seams: dict) -> tuple[float, float]:
    """The seam measure furthest over (or closest to) its limit."""
    return max(seams.values(), key=lambda pair: pair[0] - pair[1])


def _repeating_material(source: np.ndarray, tile: int, rng):
    """A repeating tile texture from the first source position whose seams pass, else from the best one.

    Returns the texture, its worst seam measure, and the position used.
    """
    overlap = min(tile, MATERIAL_OVERLAP, min(source.shape[:2]) - tile)
    room_y, room_x = source.shape[0] - tile - overlap, source.shape[1] - tile - overlap
    best = None
    for attempt in range(PLACES):
        y, x = (int(rng.integers(room_y + 1)), int(rng.integers(room_x + 1))) if attempt else (0, 0)
        texture, seams = make_repeat(source[y:, x:], tile, tile, overlap, "xy")
        worst = _excess(seams)
        if best is None or worst[0] - worst[1] < best[1][0] - best[1][1]:
            best = texture, worst, (y, x)
        if best[1][0] <= best[1][1] or not (room_y or room_x):
            break
    return best


def _vary(base: np.ndarray, patch: np.ndarray, ring: int):
    """``base`` with its inside replaced by ``patch``, cut where they agree within ``ring`` of each side.

    Returns the texture and the changes across the cut.
    """
    size = len(base)
    old, new = _premultiplied(base), _premultiplied(patch)
    differ = _change(old, new)
    across = np.arange(size)
    inside = np.ones((size, size), bool)
    for turns in range(4):
        band = np.rot90(differ, turns)[:ring + 1]
        depth = best_cut((band[:-1] + band[1:]).T) + 1
        inside &= np.rot90(across[:, None] >= depth[None, :], -turns)
    out = base.copy()
    out[inside] = patch[inside]
    mixed = _premultiplied(out)
    jumps = [_change(mixed[:, 1:], mixed[:, :-1])[inside[:, 1:] != inside[:, :-1]],
             _change(mixed[1:], mixed[:-1])[inside[1:] != inside[:-1]]]
    return out, np.concatenate(jumps)


def _variant_textures(source: np.ndarray, base: np.ndarray, origin, count: int, rng):
    """``count`` textures sharing the border of ``base``, filled from other parts of ``source``."""
    tile = len(base)
    ring = max(2, tile // 4)  # a band of an eighth left the cut no way around features
    room_y, room_x = source.shape[0] - tile, source.shape[1] - tile
    border = np.ones((tile, tile), bool)
    border[ring:-ring, ring:-ring] = False
    edge_of_base = _premultiplied(base)[border]
    used = [origin]
    textures, jumps = [], []
    for _ in range(count):
        best = None
        tried = 0
        for _ in range(CANDIDATES * 50):
            y, x = int(rng.integers(room_y + 1)), int(rng.integers(room_x + 1))
            if any(max(abs(y - a), abs(x - b)) < tile // 4 for a, b in used):
                continue
            cost = float(_change(_premultiplied(source[y:y + tile, x:x + tile])[border], edge_of_base).mean())
            if best is None or cost < best[0]:
                best = (cost, y, x)
            tried += 1
            if tried == CANDIDATES:
                break
        if best is None:
            raise ArtError("SOURCE_TOO_SMALL", f"no unused part of the material is left for {count} variants; "
                           "use a larger picture or fewer --variants")
        _, y, x = best
        used.append((y, x))
        texture, found = _vary(base, source[y:y + tile, x:x + tile], ring)
        textures.append(texture)
        jumps.append(found)
    return textures, np.concatenate(jumps) if jumps else np.zeros(0)


def _material(value: str) -> tuple[str, str]:
    name, separator, path = value.partition("=")
    if not separator or not path:
        raise argparse.ArgumentTypeError("use NAME=FILE, or NAME=none for the second material")
    return name, path


def _edge(value: str):
    color, separator, width = value.rpartition(":")
    if not separator or not width.isdigit() or int(width) < 1:
        raise argparse.ArgumentTypeError('use "#rrggbb:PIXELS"')
    return color, int(width)


def _sheet(vertices: np.ndarray, variants: np.ndarray, lookup: dict, sheet: np.ndarray, tile: int) -> np.ndarray:
    """Draw a layer of tiles from its corner values and chosen variants."""
    rows, cols = variants.shape
    columns = sheet.shape[1] // tile
    out = np.zeros((rows * tile, cols * tile, 4), np.uint8)
    for i in range(rows):
        for j in range(cols):
            index = lookup[_corners(vertices, i, j), int(variants[i, j])]
            y, x = index // columns * tile, index % columns * tile
            out[i * tile:(i + 1) * tile, j * tile:(j + 1) * tile] = sheet[y:y + tile, x:x + tile]
    return out


def _corners(vertices: np.ndarray, i: int, j: int) -> tuple:
    return (int(vertices[i, j]), int(vertices[i, j + 1]), int(vertices[i + 1, j]), int(vertices[i + 1, j + 1]))


def run_tiles(args) -> dict:
    """``tiles``: a 16-tile corner set (times variants) from two materials, proven to join."""
    if len(args.material) != 2:
        raise ArtError("BAD_MATERIAL", "give --material exactly twice")
    names = [common.safe_name(name) for name, _ in args.material]
    if names[0] == names[1]:
        raise ArtError("BAD_MATERIAL", "the two materials need different names")
    if args.material[0][1] == "none":
        raise ArtError("BAD_MATERIAL", "only the second material may be none")
    tile = args.tile
    if not MIN_TILE <= tile <= MAX_TILE:
        raise ArtError("BAD_TILE", f"--tile must be {MIN_TILE} to {MAX_TILE}")
    if not 1 <= args.variants <= MAX_VARIANTS:
        raise ArtError("BAD_VARIANTS", f"--variants must be 1 to {MAX_VARIANTS}")
    if not 0 <= args.wobble <= MAX_WOBBLE:
        raise ArtError("BAD_WOBBLE", f"--wobble must be 0 to {MAX_WOBBLE}")
    if not 0 < args.texture_scale <= 1:
        raise ArtError("BAD_SCALE", "--texture-scale must be over 0 and at most 1")
    if args.seed < 0:
        raise ArtError("BAD_SEED", "--seed must not be negative")
    colors = [common.parse_color(color) for color, _ in args.edge or ()]
    bands = tuple(itertools.accumulate(width for _, width in args.edge or ()))
    edge = max(bands, default=0)
    # The band must stay inside the flat border of a tile (the plateau), which may take a quarter of it.
    if edge > tile // 4:
        raise ArtError("EDGE_TOO_WIDE", f"the edge bands ({edge}px together) are wider than the plateau allows; "
                       f"use at most {tile // 4}px for {tile}px tiles")
    plateau = max(tile // 8, edge)

    report = common.Report("tiles", ["that the materials look right together (look at review.png)",
                                     "that repeated tiles do not form a noticeable pattern"])
    overlap = max(2, tile // 4)
    textures = []
    for slot, (name, (_, path)) in enumerate(zip(names, args.material)):
        if path == "none":
            textures.append([np.zeros((tile, tile, 4), np.uint8)] * args.variants)
            continue
        image = common.load_image(path)
        if args.texture_scale < 1:
            image = image.resize((max(1, round(image.width * args.texture_scale)),
                                  max(1, round(image.height * args.texture_scale))), Image.LANCZOS)
        source = _rgba(image)
        need = tile + overlap if args.variants == 1 else max(tile + overlap, tile * 3 // 2)
        if min(source.shape[:2]) < need:
            raise ArtError("SOURCE_TOO_SMALL", f"material {name} is {source.shape[1]}x{source.shape[0]}; "
                           f"{tile}px tiles need at least {need}x{need}")
        base, worst, origin = _repeating_material(source, tile, np.random.default_rng([args.seed, 4, slot]))
        report.add(f"seam_{name}", "fail" if worst[0] > worst[1] else "pass", worst[0], worst[1],
                   "the material does not repeat; make it repeat with wrap --even-light first"
                   if worst[0] > worst[1] else "")
        others, jumps = _variant_textures(source, base, origin, args.variants - 1,
                                          np.random.default_rng([args.seed, 2, slot]))
        if others:
            value, limit = _seam_values(jumps, _change(_premultiplied(source[:, 1:]), _premultiplied(source[:, :-1])))
            report.add(f"variant_{name}", "warn" if value > limit else "pass", value, limit,
                       "the inside of a variant may show as a patch" if value > limit else "")
        textures.append([base, *others])

    noise = periodic_noise(tile, args.wobble, args.seed)
    common.note("proving that tiles join ...")
    layouts, pixels = prove_seams(tile, plateau, bands, noise)
    report.add("seam_proof", "fail" if layouts else "pass", pixels, 0,
               f"{layouts} of 512 vertex layouts differ between joined tiles and the whole picture"
               if layouts else "")

    sheet = np.zeros((args.variants * tile, 16 * tile, 4), np.uint8)
    materials = np.zeros((args.variants * tile, 16 * tile), np.uint8)
    entries, lookup = [], {}
    for mask in range(16):
        corners = (mask & 1, mask >> 1 & 1, mask >> 2 & 1, mask >> 3 & 1)
        level = tile_mask(corners, tile, plateau, bands, noise)
        for variant in range(args.variants):
            pixels_of = np.where((level > 0)[..., None], textures[1][variant], textures[0][variant])
            for number, color in enumerate(colors):
                pixels_of[level == 2 + number] = (*color, 255)
            y, x = variant * tile, mask * tile
            sheet[y:y + tile, x:x + tile] = pixels_of
            materials[y:y + tile, x:x + tile] = level > 0
            index = variant * 16 + mask
            entries.append({"index": index, "corners": list(corners), "variant": variant})
            lookup[corners, variant] = index

    empty = names[1] if args.material[1][1] == "none" else None
    data = {"schema": TILESET_SCHEMA, "tile": tile, "materials": names, "empty": empty, "tiles": entries}
    report.data.update(tile=tile, plateau=plateau, edge=edge, variants=args.variants)
    rng = np.random.default_rng([args.seed, 3])
    vertices = rng.integers(0, 2, (9, 13))
    preview = _sheet(vertices, rng.integers(0, args.variants, (8, 12)), lookup, sheet, tile)

    with common.publish(args.out, report, args.keep_failed) as stage:
        common.save_png(Image.fromarray(sheet), stage / "tileset.png")
        common.save_png(Image.fromarray(materials), stage / "materials.png")
        common.write_json(stage / "tileset.json", data)
        _save_review([Image.fromarray(preview)], stage / "review.png")
    return _result(report, args.out)


# --- reading spec files -----------------------------------------------------

def _bad(where: str, what: str):
    return ArtError("BAD_SPEC", f"{where}: {what}")


def _object(value, where: str, required=(), optional=()) -> dict:
    """A JSON object with exactly the known keys."""
    if not isinstance(value, dict):
        raise _bad(where, "must be an object")
    missing = [key for key in required if key not in value]
    unknown = [key for key in value if key not in required and key not in optional]
    if missing or unknown:
        raise _bad(where, f"missing keys {missing}, unknown keys {unknown}")
    return value


def _list(value, where: str, limit: int = MAX_OBJECTS) -> list:
    if not isinstance(value, list) or len(value) > limit:
        raise _bad(where, f"must be a list of at most {limit} items")
    return value


def _number(value, where: str, low: float = -1e6, high: float = 1e6):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise _bad(where, f"must be a number from {low:g} to {high:g}")
    return value


def _integer(value, where: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise _bad(where, f"must be a whole number from {low} to {high}")
    return value


def _numbers(value, where: str, count: int, low: float = -1e6, high: float = 1e6) -> list:
    if not isinstance(value, list) or len(value) != count:
        raise _bad(where, f"must be a list of {count} numbers")
    return [_number(item, where, low, high) for item in value]


def _flag(value, where: str) -> bool:
    if not isinstance(value, bool):
        raise _bad(where, "must be true or false")
    return value


def _text(value, where: str) -> str:
    if not isinstance(value, str) or not value:
        raise _bad(where, "must be a non-empty string")
    return value


def _unique_id(value, seen: set, where: str) -> str:
    identifier = _text(value, f"{where}.id")
    if identifier in seen:
        raise _bad(where, f"duplicate id {identifier!r}")
    seen.add(identifier)
    return identifier


def _inside(folder: Path, value, where: str) -> Path:
    """A file named relative to ``folder`` that does not leave it, neither by name nor through a link."""
    text = _text(value, where)
    parts = re.split(r"[\\/]", text)
    if not parts[0] or ".." in parts or ":" in text or "\0" in text:
        raise ArtError("BAD_PATH", f"{where}: {text!r} must be a relative path inside the folder of the file")
    path = folder / Path(*parts)
    if not path.resolve().is_relative_to(folder.resolve()):
        raise ArtError("BAD_PATH", f"{where}: {text!r} leads outside the folder of the file")
    return path


# --- map --------------------------------------------------------------------

def _read_tileset(path: Path, folder: Path) -> dict:
    """A tileset written by ``tiles``: its images and the index of every (corners, variant)."""
    where = path.name
    data = _object(common.read_json(path), where, ("schema", "tile", "materials", "empty", "tiles"))
    if data["schema"] != TILESET_SCHEMA:
        raise _bad(where, f"schema must be {TILESET_SCHEMA}")
    tile = _integer(data["tile"], f"{where}.tile", MIN_TILE, MAX_TILE)
    names = [common.safe_name(_text(n, f"{where}.materials")) for n in _list(data["materials"], where, 2)]
    if len(names) != 2 or names[0] == names[1] or data["empty"] not in (None, names[1]):
        raise _bad(where, "needs two materials, and empty must be null or the second one")
    lookup = {}
    entries = _list(data["tiles"], f"{where}.tiles", 16 * MAX_VARIANTS)
    for entry in entries:
        _object(entry, f"{where}.tiles", ("index", "corners", "variant"))
        corners = tuple(_integer(c, f"{where}.corners", 0, 1) for c in _list(entry["corners"], where, 4))
        variant = _integer(entry["variant"], f"{where}.variant", 0, MAX_VARIANTS - 1)
        lookup[corners, variant] = _integer(entry["index"], f"{where}.index", 0, len(entries) - 1)
    variants = len(entries) // 16
    wanted = set(itertools.product(itertools.product((0, 1), repeat=4), range(variants)))
    if not variants or set(lookup) != wanted or sorted(lookup.values()) != list(range(len(entries))):
        raise _bad(where, "needs all 16 corner combinations for every variant, each with its own index")
    images = {}
    for key, name in (("sheet", "tileset.png"), ("mask", "materials.png")):
        file = _inside(folder, (path.parent / name).relative_to(folder).as_posix(), where)
        images[key] = _rgba(common.load_image(file))
        if images[key].shape[:2] != (variants * tile, 16 * tile):
            raise _bad(name, f"must be {16 * tile}x{variants * tile} pixels")
    return {"tile": tile, "materials": names, "empty": data["empty"], "lookup": lookup, "variants": variants,
            "sheet": images["sheet"], "mask": images["mask"][..., 0]}


def read_map(path) -> dict:
    """Read and validate a map file and everything it names."""
    path = Path(path)
    data = _object(common.read_json(path), "map", ("schema", "size", "collision", "spawns"),
                   ("background", "tile_layers", "props", "objects", "exits", "points", "seed"))
    folder = Path(os.path.abspath(path)).parent
    if data["schema"] != MAP_SCHEMA:
        raise _bad("schema", f"must be {MAP_SCHEMA}")
    size = data["size"]
    if not isinstance(size, list) or len(size) != 2:
        raise _bad("size", "must be [width, height]")
    if any(isinstance(v, int) and v > common.MAX_MAP_SIDE for v in size):
        raise ArtError("TOO_LARGE", f"a map side is at most {common.MAX_MAP_SIDE}px; split the map into parts")
    width, height = (_integer(v, "size", 1, common.MAX_MAP_SIDE) for v in size)
    world = {"size": (width, height), "seed": _integer(data.get("seed", 0), "seed", 0, 2**32 - 1),
             "background": None, "layers": [], "props": {}, "objects": [], "exits": [], "points": []}
    if "background" in data:
        world["background"] = common.load_image(_inside(folder, data["background"], "background"))

    tilesets = {}
    for number, layer in enumerate(_list(data.get("tile_layers", []), "tile_layers", 16)):
        where = f"tile_layers[{number}]"
        _object(layer, where, ("name", "tileset", "vertices"))
        file = _inside(folder, layer["tileset"], f"{where}.tileset")
        key = os.path.normcase(file.resolve())
        if key not in tilesets:
            tilesets[key] = _read_tileset(file, folder)
        tileset = tilesets[key]
        tile = tileset["tile"]
        first = world["layers"][0]["tileset"]["tile"] if world["layers"] else tile
        if tile != first or width % tile or height % tile:
            raise ArtError("TILE_SIZE_MISMATCH", f"{where}: all layers need the same tile size and the map size "
                           f"{width}x{height} must be a multiple of it ({tile}px)")
        rows, cols = height // tile + 1, width // tile + 1
        grid = layer["vertices"]
        if (not isinstance(grid, list) or len(grid) != rows
                or any(not isinstance(row, list) or len(row) != cols for row in grid)):
            raise _bad(f"{where}.vertices", f"must be {rows} rows of {cols} values")
        vertices = np.array([[_integer(v, f"{where}.vertices", 0, 1) for v in row] for row in grid], np.uint8)
        world["layers"].append({"name": _text(layer["name"], f"{where}.name"), "tileset": tileset,
                                "vertices": vertices})

    props = data.get("props", {})
    if not isinstance(props, dict) or len(props) > common.MAX_FRAMES:
        raise _bad("props", f"must be an object of at most {common.MAX_FRAMES} props")
    for name, prop in props.items():
        where = f"props.{common.safe_name(name)}"
        _object(prop, where, ("image", "anchor"), ("solid", "layer", "footprint"))
        entry = {"image": common.load_image(_inside(folder, prop["image"], f"{where}.image")),
                 "anchor": _numbers(prop["anchor"], f"{where}.anchor", 2),
                 "solid": _flag(prop.get("solid", False), f"{where}.solid"),
                 "layer": prop.get("layer", "sorted"), "footprint": None}
        if entry["layer"] not in ("back", "sorted", "front"):
            raise _bad(f"{where}.layer", "must be back, sorted, or front")
        if "footprint" in prop:
            shape = _object(prop["footprint"], f"{where}.footprint", ("shape", "size"), ("offset",))
            if shape["shape"] not in ("ellipse", "rect"):
                raise _bad(f"{where}.footprint.shape", "must be ellipse or rect")
            entry["footprint"] = {"shape": shape["shape"],
                                  "size": _numbers(shape["size"], f"{where}.footprint.size", 2, 0),
                                  "offset": _numbers(shape.get("offset", [0, 0]), f"{where}.footprint.offset", 2)}
        if entry["solid"] and not entry["footprint"]:
            raise _bad(where, "a solid prop needs a footprint")
        world["props"][name] = entry

    seen = set()
    for number, item in enumerate(_list(data.get("objects", []), "objects")):
        where = f"objects[{number}]"
        _object(item, where, ("id", "prop", "at"), ("flip", "scale"))
        if _text(item["prop"], f"{where}.prop") not in world["props"]:
            raise _bad(f"{where}.prop", f"unknown prop {item['prop']!r}")
        world["objects"].append(_place(
            world["props"][item["prop"]], _unique_id(item["id"], seen, where), item["prop"],
            _numbers(item["at"], f"{where}.at", 2), _flag(item.get("flip", False), f"{where}.flip"),
            _number(item.get("scale", 1), f"{where}.scale", 0.01, 16)))

    collision = _object(data["collision"], "collision", ("actor_radius",), ("walk", "solids", "blocked_materials"))
    world["radius"] = _number(collision["actor_radius"], "collision.actor_radius", 0, 512)
    world["walk"] = [_polygon(p, "collision.walk") for p in _list(collision.get("walk", []), "collision.walk")]
    world["solids"] = []
    for number, solid in enumerate(_list(collision.get("solids", []), "collision.solids")):
        where = f"collision.solids[{number}]"
        _object(solid, where, (), ("rect", "ellipse", "polygon"))
        if len(solid) != 1:
            raise _bad(where, "needs exactly one of rect, ellipse, polygon")
        kind, value = next(iter(solid.items()))
        value = _polygon(value, where) if kind == "polygon" else _numbers(value, where, 4)
        if kind != "polygon" and (value[2] <= 0 or value[3] <= 0):
            raise _bad(where, "needs a positive size")
        world["solids"].append((kind, value))
    materials = {name for layer in world["layers"] for name in layer["tileset"]["materials"]
                 if name != layer["tileset"]["empty"]}
    world["blocked_materials"] = [_text(name, "collision.blocked_materials") for name in _list(
        collision.get("blocked_materials", []), "collision.blocked_materials", 64)]
    unknown = [name for name in world["blocked_materials"] if name not in materials]
    if unknown:
        raise _bad("collision.blocked_materials", f"no tile layer has the material {unknown}")

    spawns = data["spawns"]
    if not isinstance(spawns, dict) or "start" not in spawns:
        raise _bad("spawns", "must be an object with a start")
    world["spawns"] = {name: _numbers(at, f"spawns.{name}", 2) for name, at in spawns.items()}
    seen = set()
    for number, item in enumerate(_list(data.get("exits", []), "exits", common.MAX_FRAMES)):
        where = f"exits[{number}]"
        _object(item, where, ("id", "rect"), ("to",))
        rect = _numbers(item["rect"], f"{where}.rect", 4)
        if rect[2] < 1 or rect[3] < 1:
            raise _bad(f"{where}.rect", "needs a width and height of at least 1")
        world["exits"].append({"id": _unique_id(item["id"], seen, where), "rect": rect,
                               "to": _text(item["to"], f"{where}.to") if "to" in item else ""})
    seen = set()
    for number, item in enumerate(_list(data.get("points", []), "points", common.MAX_FRAMES)):
        where = f"points[{number}]"
        _object(item, where, ("id", "at", "reach"))
        world["points"].append({"id": _unique_id(item["id"], seen, where),
                                "at": _numbers(item["at"], f"{where}.at", 2),
                                "reach": _number(item["reach"], f"{where}.reach", 0, MAX_REACH)})
    return world


def _polygon(value, where: str) -> list:
    points = [_numbers(p, where, 2) for p in _list(value, where)]
    if len(points) < 3:
        raise _bad(where, "a polygon needs at least 3 points")
    return points


def _place(prop: dict, identifier: str, name: str, at, flip: bool, scale: float) -> dict:
    """Where an object's picture and footprint land in the world."""
    image = prop["image"]
    width, height = max(1, round(image.width * scale)), max(1, round(image.height * scale))
    if width * height > common.MAX_PIXELS:
        raise ArtError("TOO_LARGE", f"object {identifier!r} is {width}x{height} pixels")
    anchor_x, anchor_y = prop["anchor"]
    if flip:
        anchor_x = image.width - anchor_x
    item = {"id": identifier, "prop": name, "at": at, "flip": flip, "layer": prop["layer"], "solid": prop["solid"],
            "left": round(at[0] - anchor_x * scale), "top": round(at[1] - anchor_y * scale),
            "width": width, "height": height, "footprint": None}
    shape = prop["footprint"]
    if shape:
        offset_x = -shape["offset"][0] if flip else shape["offset"][0]
        wide, high = shape["size"][0] * scale, shape["size"][1] * scale
        center_x, center_y = at[0] + offset_x * scale, at[1] + shape["offset"][1] * scale
        item["footprint"] = ((shape["shape"], [center_x, center_y, wide / 2, high / 2]) if shape["shape"] == "ellipse"
                             else ("rect", [center_x - wide / 2, center_y - high / 2, wide, high]))
    return item


def _raster(kind: str, value, width: int, height: int):
    """The pixels whose centers a shape covers, as (row slice, column slice, mask) inside the world."""
    if kind == "rect":
        x0, y0, x1, y1 = value[0], value[1], value[0] + value[2], value[1] + value[3]
    elif kind == "ellipse":
        x0, y0, x1, y1 = value[0] - value[2], value[1] - value[3], value[0] + value[2], value[1] + value[3]
    else:
        xs, ys = zip(*value)
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    left, right = (int(np.clip(math.floor(v), 0, width)) for v in (x0, x1 + 1))
    top, bottom = (int(np.clip(math.floor(v), 0, height)) for v in (y0, y1 + 1))
    xs = np.arange(left, right) + 0.5
    ys = np.arange(top, bottom) + 0.5
    if kind == "rect":
        mask = ((ys >= y0) & (ys < y1))[:, None] & ((xs >= x0) & (xs < x1))[None, :]
    elif kind == "ellipse":
        mask = ((ys[:, None] - value[1]) / value[3]) ** 2 + ((xs[None, :] - value[0]) / value[2]) ** 2 <= 1
    else:
        # Scan lines: count, per row, how many polygon edges lie left of each pixel center (even-odd rule).
        toggles = np.zeros((len(ys), len(xs) + 1), np.int32)
        for (ax, ay), (bx, by) in zip(value, value[1:] + value[:1]):
            rows = np.nonzero((ys >= min(ay, by)) & (ys < max(ay, by)))[0]
            if rows.size:
                crossing = ax + (ys[rows] - ay) * (bx - ax) / (by - ay)
                np.add.at(toggles, (rows, np.clip(np.ceil(crossing - 0.5) - left, 0, len(xs)).astype(int)), 1)
        mask = np.cumsum(toggles[:, :-1], axis=1) % 2 == 1
    return slice(top, bottom), slice(left, right), mask


def _variants(world: dict, number: int) -> np.ndarray:
    """The tile variant of every cell of a layer; check and export draw from this one function."""
    layer = world["layers"][number]
    rows, cols = (n - 1 for n in layer["vertices"].shape)
    rng = np.random.default_rng([world["seed"], number])
    return rng.integers(0, layer["tileset"]["variants"], (rows, cols))


def _picture(image: Image.Image, width: int, height: int, flip: bool) -> Image.Image:
    if image.size != (width, height):
        image = image.resize((width, height), Image.BILINEAR)
    return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else image


def _paste(canvas: Image.Image, image: Image.Image, left: int, top: int) -> None:
    """Alpha-composite ``image`` at a position that may be partly or fully outside the canvas."""
    if left < canvas.width and top < canvas.height and left + image.width > 0 and top + image.height > 0:
        canvas.alpha_composite(image, (max(left, 0), max(top, 0)), (max(-left, 0), max(-top, 0)))


def draw_order(objects: list) -> list:
    """Back objects, then sorted ones by their anchor row, then front ones; ties keep the list order."""
    layer = {name: [o for o in objects if o["layer"] == name] for name in ("back", "sorted", "front")}
    layer["sorted"].sort(key=lambda o: o["at"][1])
    return layer["back"] + layer["sorted"] + layer["front"]


def render_map(world: dict) -> Image.Image:
    """The map in its drawing order."""
    canvas = Image.new("RGBA", world["size"])
    if world["background"]:
        _paste(canvas, world["background"], 0, 0)
    for number, layer in enumerate(world["layers"]):
        tileset = layer["tileset"]
        drawn = _sheet(layer["vertices"], _variants(world, number), tileset["lookup"], tileset["sheet"],
                       tileset["tile"])
        _paste(canvas, Image.fromarray(drawn), 0, 0)
    for item in draw_order(world["objects"]):
        image = world["props"][item["prop"]]["image"]
        _paste(canvas, _picture(image, item["width"], item["height"], item["flip"]), item["left"], item["top"])
    return canvas


def _blockers(world: dict) -> np.ndarray:
    """How many things block each pixel: outside walk areas, solids, footprints, and blocked materials."""
    width, height = world["size"]
    count = np.zeros((height, width), np.uint16)
    if world["walk"]:
        walkable = np.zeros((height, width), bool)
        for polygon in world["walk"]:
            rows, cols, mask = _raster("polygon", polygon, width, height)
            walkable[rows, cols] |= mask
        count += ~walkable
    shapes = world["solids"] + [o["footprint"] for o in world["objects"] if o["solid"]]
    for kind, value in shapes:
        rows, cols, mask = _raster(kind, value, width, height)
        count[rows, cols] += mask
    if world["blocked_materials"]:
        blocked = np.zeros((height, width), bool)
        for number, layer in enumerate(world["layers"]):  # bottom to top: the highest material decides
            tileset = layer["tileset"]
            sheet = np.repeat(tileset["mask"][..., None], 4, axis=2)
            second = _sheet(layer["vertices"], _variants(world, number), tileset["lookup"], sheet,
                            tileset["tile"])[..., 0].astype(bool)
            for value, name in enumerate(tileset["materials"]):
                if name != tileset["empty"]:
                    blocked[second == value] = name in world["blocked_materials"]
        count += blocked
    return count


def standing_region(blocked: np.ndarray, start, radius: float):
    """Where an actor's center may be, and the part of it that is 4-connected to the start."""
    distance = ndimage.distance_transform_edt(np.pad(~blocked, 1))[1:-1, 1:-1]  # outside the world is blocked
    standable = distance > radius
    del distance
    labels, _ = ndimage.label(standable)
    x, y = math.floor(start[0]), math.floor(start[1])
    inside = 0 <= x < blocked.shape[1] and 0 <= y < blocked.shape[0]
    region = labels == labels[y, x] if inside and standable[y, x] else np.zeros_like(standable)
    return standable, region


def reaches_exit(blocked: np.ndarray, region: np.ndarray, rect, radius: float) -> bool:
    """Whether a reachable point is within radius + 1 of an open pixel of the exit."""
    height, width = blocked.shape
    rows, cols, mask = _raster("rect", rect, width, height)
    target = mask & ~blocked[rows, cols]
    if not target.any():
        return False
    margin = math.ceil(radius) + 2
    top, bottom = max(rows.start - margin, 0), min(rows.stop + margin, height)
    left, right = max(cols.start - margin, 0), min(cols.stop + margin, width)
    window = np.ones((bottom - top, right - left), bool)
    window[rows.start - top:rows.stop - top, cols.start - left:cols.stop - left] = ~target
    near = ndimage.distance_transform_edt(window) <= radius + 1
    return bool((near & region[top:bottom, left:right]).any())


def reaches_point(blocked: np.ndarray, region: np.ndarray, at, reach: float) -> bool:
    """Whether some reachable point within ``reach`` sees the target along a line free of blocked pixels."""
    height, width = blocked.shape
    px, py = at
    left, right = max(int(px - reach - 1), 0), min(int(px + reach + 2), width)
    top, bottom = max(int(py - reach - 1), 0), min(int(py + reach + 2), height)
    if left >= right or top >= bottom or not (0 <= px < width and 0 <= py < height):
        return False
    ys, xs = np.nonzero(region[top:bottom, left:right])
    xs, ys = xs + left + 0.5, ys + top + 0.5
    distance = np.hypot(xs - px, ys - py)
    order = np.argsort(distance)[:int((distance <= reach).sum())]
    along = np.linspace(0, 1, int(4 * reach) + 2)
    for first in range(0, len(order), 256):
        pick = order[first:first + 256]
        line_x = xs[pick, None] + (px - xs[pick, None]) * along
        line_y = ys[pick, None] + (py - ys[pick, None]) * along
        hit = blocked[line_y.astype(int), line_x.astype(int)].any(axis=1)
        if not hit.all():
            return True
    return False


def _covers(footprint, at) -> bool:
    """Whether a point lies on a footprint shape."""
    kind, value = footprint
    if kind == "rect":
        return value[0] <= at[0] <= value[0] + value[2] and value[1] <= at[1] <= value[1] + value[3]
    return ((at[0] - value[0]) / max(value[2], 1e-9)) ** 2 + ((at[1] - value[1]) / max(value[3], 1e-9)) ** 2 <= 1


def check_map(world: dict, command: str):
    """All checks of a map. Returns the report and the masks blocked, standable, region."""
    report = common.Report(command, ["that the collision data matches what the pictures show",
                                     "that the drawing order and art look right (look at preview.png)"])
    count = _blockers(world)
    blocked = count > 0
    height, width = blocked.shape
    radius = world["radius"]
    start = world["spawns"]["start"]
    standable, region = standing_region(blocked, start, radius)

    def stands(at):
        x, y = math.floor(at[0]), math.floor(at[1])
        return 0 <= x < width and 0 <= y < height and bool(standable[y, x])

    for name, at in world["spawns"].items():
        if not stands(at):
            report.add("spawn_blocked", "fail", detail=f"spawn {name!r} at {at}: an actor of radius {radius} "
                       "cannot stand there")

    narrow = []  # the region for a smaller radius, computed only if something is out of reach

    def judge(check, identifier, reached):
        """Record one target; ``reached`` tells whether a region gets there."""
        if reached(region):
            report.add(check, "pass", detail=identifier)
            return
        if not narrow:
            narrow.append(standing_region(blocked, start, radius * NARROW)[1])
        hint = f"; too narrow: reached with radius {radius * NARROW:g}" if reached(narrow[0]) else ""
        report.add(check, "fail", detail=f"{identifier!r} cannot be reached from the start{hint}")

    for item in world["exits"]:
        rows, cols, mask = _raster("rect", item["rect"], width, height)
        if not (mask & ~blocked[rows, cols]).any():
            report.add("exit_blocked", "fail", detail=f"exit {item['id']!r} is entirely blocked")
        else:
            judge("exit", item["id"], lambda area: reaches_exit(blocked, area, item["rect"], radius))

    for item in world["points"]:
        sight = count
        own = [o for o in world["objects"] if o["solid"] and _covers(o["footprint"], item["at"])]
        if own:  # the thing being reached does not hide itself
            sight = count.copy()
            for o in own:
                rows, cols, mask = _raster(*o["footprint"], width, height)
                sight[rows, cols] -= mask
        judge("point", item["id"], lambda area: reaches_point(sight > 0, area, item["at"], item["reach"]))

    labels, found = ndimage.label(standable & ~region)
    pockets = []
    if found:
        sizes = np.bincount(labels.ravel())[1:]
        boxes = ndimage.find_objects(labels)
        for index in np.argsort(-sizes, kind="stable"):
            if sizes[index] < MIN_POCKET or len(pockets) == 5:
                break
            rows, cols = boxes[index]
            pockets.append({"area": int(sizes[index]), "box": [cols.start, rows.start, cols.stop - cols.start,
                                                               rows.stop - rows.start]})
    report.add("unreachable_ground", "warn" if pockets and region.any() else "pass",
               detail="open ground that cannot be walked to, largest first" if pockets else "")
    report.data["unreachable"] = pockets
    outside = [o["id"] for o in world["objects"] if not (0 <= o["at"][0] <= width and 0 <= o["at"][1] <= height)]
    report.add("outside_world", "warn" if outside else "pass", value=len(outside),
               detail=f"objects placed outside the world: {outside[:5]}" if outside else "")
    return report, blocked, standable, region


def _debug_picture(world: dict, preview: Image.Image, blocked, standable, region) -> Image.Image:
    """Red blocked, green reachable, blue cut off; spawns, exits, and points drawn on top."""
    pixels = np.asarray(preview.convert("L").convert("RGB")).copy()  # gray, so blue water cannot read as cut off
    for mask, color in ((blocked, (220, 40, 40)), (region, (40, 200, 70)), (standable & ~region, (40, 90, 230))):
        pixels[mask] = pixels[mask] // 2 + np.array(color, np.uint8) // 2
    image = Image.fromarray(pixels)
    draw = ImageDraw.Draw(image)
    for name, (x, y) in world["spawns"].items():
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 255, 0) if name == "start" else (255, 255, 255),
                     outline=(0, 0, 0))
    for item in world["exits"]:
        x, y, w, h = item["rect"]
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(255, 255, 0), width=2)
    for item in world["points"]:
        x, y = item["at"]
        draw.line((x - 5, y, x + 5, y), fill=(255, 0, 255), width=2)
        draw.line((x, y - 5, x, y + 5), fill=(255, 0, 255), width=2)
    return image


def run_map_check(args) -> dict:
    """``map check``: draw a map and test that its spawns, exits, and points work."""
    world = read_map(args.map)
    report, blocked, standable, region = check_map(world, "map check")
    preview = render_map(world)
    with common.publish(args.out, report, args.keep_failed) as stage:
        common.save_png(preview, stage / "preview.png")
        common.save_png(_debug_picture(world, preview, blocked, standable, region), stage / "debug.png")
        _save_review([preview], stage / "review.png")
    return _result(report, args.out)


def rectangles(mask: np.ndarray) -> list:
    """The set pixels of a mask as [x, y, width, height] boxes: row runs, joined while they repeat."""
    step = np.diff(np.pad(mask, ((0, 0), (1, 1))).astype(np.int8), axis=1)
    y, x0 = np.nonzero(step == 1)
    x1 = np.nonzero(step == -1)[1]
    if not y.size:
        return []
    order = np.lexsort((y, x1, x0))
    y, x0, x1 = y[order], x0[order], x1[order]
    first = np.ones(y.size, bool)
    first[1:] = (x0[1:] != x0[:-1]) | (x1[1:] != x1[:-1]) | (y[1:] != y[:-1] + 1)
    starts = np.nonzero(first)[0]
    counts = np.diff(np.append(starts, y.size))
    return [[int(x0[i]), int(y[i]), int(x1[i] - x0[i]), int(n)] for i, n in zip(starts, counts)]


def _box_object(identifier: int, rect, name: str = "", **extra) -> dict:
    return {"id": identifier, "name": name, "type": "", "x": rect[0], "y": rect[1], "width": rect[2],
            "height": rect[3], "rotation": 0, "visible": True, **extra}


def _object_layer(name: str, objects: list, visible: bool = True) -> dict:
    return {"type": "objectgroup", "name": name, "draworder": "index", "objects": objects, "x": 0, "y": 0,
            "opacity": 1, "visible": visible}


def _tiled_tileset(tileset: dict, image: str, name: str, blocked_materials) -> dict:
    """An embedded Tiled tileset with a corner Wang set and collision boxes of blocked materials."""
    tile = tileset["tile"]
    high, wide = tileset["mask"].shape
    tiles, wangtiles = [], []
    for (corners, _), index in sorted(tileset["lookup"].items(), key=lambda entry: entry[1]):
        top_left, top_right, bottom_left, bottom_right = (c + 1 for c in corners)  # Wang colors count from 1
        # Tiled order: top, top-right, right, bottom-right, bottom, bottom-left, left, top-left
        wangtiles.append({"tileid": index, "wangid": [0, top_right, 0, bottom_right, 0, bottom_left, 0, top_left]})
        y, x = index // 16 * tile, index % 16 * tile
        mask = tileset["mask"][y:y + tile, x:x + tile]
        solid = np.zeros_like(mask, bool)
        for value, material in enumerate(tileset["materials"]):
            if material in blocked_materials and material != tileset["empty"]:
                solid |= mask == value
        boxes = rectangles(solid)
        if boxes:
            objects = [_box_object(number + 1, box) for number, box in enumerate(boxes)]
            tiles.append({"id": index, "objectgroup": _object_layer("", objects)})
    colors = [{"name": material, "color": color, "tile": -1, "probability": 1}
              for material, color in zip(tileset["materials"], ("#3a9a4a", "#3a6ac0"))]
    return {"name": name, "image": image, "imagewidth": wide, "imageheight": high, "tilewidth": tile,
            "tileheight": tile, "columns": wide // tile, "tilecount": wide // tile * (high // tile), "margin": 0,
            "spacing": 0, "tiles": tiles,
            "wangsets": [{"name": name, "type": "corner", "tile": -1, "colors": colors, "wangtiles": wangtiles}]}


def write_tiled(world: dict, blocked: np.ndarray, folder: Path) -> None:
    """``map.tmj`` and its pictures. The collision layer is the resolved result of the check."""
    width, height = world["size"]
    tile = world["layers"][0]["tileset"]["tile"] if world["layers"] else 1
    tilesets, layers, used = [], [], {}
    next_gid = 1
    if world["background"]:
        common.save_png(world["background"], folder / "background.png")
        layers.append({"type": "imagelayer", "name": "background", "image": "background.png",
                       "imagewidth": world["background"].width, "imageheight": world["background"].height,
                       "x": 0, "y": 0, "opacity": 1, "visible": True})
    for number, layer in enumerate(world["layers"]):
        tileset = layer["tileset"]
        if id(tileset) not in used:
            name = f"tiles-{len(tilesets)}"
            common.save_png(Image.fromarray(tileset["sheet"]), folder / f"{name}.png")
            entry = _tiled_tileset(tileset, f"{name}.png", name, world["blocked_materials"])
            tilesets.append({"firstgid": next_gid, **entry})
            used[id(tileset)] = next_gid
            next_gid += entry["tilecount"]
        variants = _variants(world, number)
        rows, cols = variants.shape
        data = [used[id(tileset)] + tileset["lookup"][_corners(layer["vertices"], i, j), int(variants[i, j])]
                for i in range(rows) for j in range(cols)]
        layers.append({"type": "tilelayer", "name": layer["name"], "width": cols, "height": rows, "data": data,
                       "x": 0, "y": 0, "opacity": 1, "visible": True})

    gids = {}
    if world["props"]:
        entries = []
        for index, (name, prop) in enumerate(world["props"].items()):
            common.save_png(prop["image"], folder / f"prop-{name}.png")
            entries.append({"id": index, "image": f"prop-{name}.png", "imagewidth": prop["image"].width,
                            "imageheight": prop["image"].height})
            gids[name] = next_gid + index
        tilesets.append({"firstgid": next_gid, "name": "props", "columns": 0, "margin": 0, "spacing": 0,
                         "objectalignment": "bottomleft", "tiles": entries, "tilecount": len(entries),
                         "tilewidth": max(e["imagewidth"] for e in entries),
                         "tileheight": max(e["imageheight"] for e in entries),
                         "grid": {"orientation": "orthogonal", "width": 1, "height": 1}})

    identifiers = itertools.count(1)
    ordered = draw_order(world["objects"])
    for name in ("back", "sorted", "front"):
        objects = [{"id": next(identifiers), "name": o["id"], "type": "", "rotation": 0, "visible": True,
                    "gid": gids[o["prop"]] | (FLIP if o["flip"] else 0), "x": o["left"],
                    "y": o["top"] + o["height"], "width": o["width"], "height": o["height"]}
                   for o in ordered if o["layer"] == name]
        layers.append(_object_layer(name, objects))
    layers.append(_object_layer("collision", [_box_object(next(identifiers), box) for box in rectangles(blocked)],
                                visible=False))
    layers.append(_object_layer("spawns", [_box_object(next(identifiers), [x, y, 0, 0], name, point=True)
                                           for name, (x, y) in world["spawns"].items()], visible=False))
    layers.append(_object_layer("exits", [
        _box_object(next(identifiers), e["rect"], e["id"],
                    properties=[{"name": "to", "type": "string", "value": e["to"]}])
        for e in world["exits"]], visible=False))
    layers.append(_object_layer("points", [
        _box_object(next(identifiers), [*p["at"], 0, 0], p["id"], point=True,
                    properties=[{"name": "reach", "type": "float", "value": p["reach"]}])
        for p in world["points"]], visible=False))
    for number, layer in enumerate(layers):
        layer["id"] = number + 1

    common.write_json(folder / "map.tmj", {
        "type": "map", "version": "1.10", "orientation": "orthogonal", "renderorder": "right-down",
        "infinite": False, "compressionlevel": -1, "width": width // tile, "height": height // tile,
        "tilewidth": tile, "tileheight": tile, "nextlayerid": len(layers) + 1,
        "nextobjectid": next(identifiers), "tilesets": tilesets, "layers": layers})


def redraw_tiled(folder: Path, size) -> Image.Image:
    """Draw the exported map from its files alone, the way Tiled orders and places things."""
    data = common.read_json(folder / "map.tmj")
    canvas = Image.new("RGBA", size)
    images: dict = {}

    def load(name):
        if name not in images:
            images[name] = common.load_image(folder / name)
        return images[name]

    def picture(gid):
        index = gid & 0x0FFFFFFF
        tileset = max((t for t in data["tilesets"] if t["firstgid"] <= index), key=lambda t: t["firstgid"])
        local = index - tileset["firstgid"]
        if tileset["columns"] == 0:
            return load(next(t["image"] for t in tileset["tiles"] if t["id"] == local)), tileset
        x = local % tileset["columns"] * tileset["tilewidth"]
        y = local // tileset["columns"] * tileset["tileheight"]
        return load(tileset["image"]).crop((x, y, x + tileset["tilewidth"], y + tileset["tileheight"])), tileset

    for layer in data["layers"]:
        if not layer["visible"]:
            continue
        if layer["type"] == "imagelayer":
            _paste(canvas, load(layer["image"]), layer["x"], layer["y"])
        elif layer["type"] == "tilelayer":
            whole = Image.new("RGBA", size)
            for number, gid in enumerate(layer["data"]):
                if gid:
                    y, x = divmod(number, layer["width"])
                    whole.paste(picture(gid)[0], (x * data["tilewidth"], y * data["tileheight"]))
            canvas.alpha_composite(whole)
        else:
            objects = layer["objects"]
            if layer.get("draworder", "topdown") == "topdown":
                objects = sorted(objects, key=lambda o: o["y"])
            for item in objects:
                if "gid" in item:
                    image, tileset = picture(item["gid"])
                    if tileset.get("objectalignment", "bottomleft") != "bottomleft":
                        raise ArtError("BAD_EXPORT", "tile objects must be aligned bottom left")
                    drawn = _picture(image, item["width"], item["height"], bool(item["gid"] & FLIP))
                    _paste(canvas, drawn, item["x"], item["y"] - item["height"])
    return canvas


def run_map_export(args) -> dict:
    """``map export``: write a checked map for Tiled and prove the files redraw the preview."""
    world = read_map(args.map)
    report, blocked, _, _ = check_map(world, "map export")
    report.not_proven.append("that the file opens in the Tiled editor and in the target engine")
    preview = render_map(world)
    with common.publish(args.out, report) as stage:
        if report.status != "fail":
            write_tiled(world, blocked, stage)
            again = redraw_tiled(stage, preview.size)
            wrong = int((np.asarray(again) != np.asarray(preview)).any(axis=2).sum())
            report.add("redraw", "fail" if wrong else "pass", wrong, 0,
                       "pixels differ between the exported map and the preview" if wrong else "")
            _save_review([again], stage / "review.png")
    return _result(report, args.out)


# --- parallax ---------------------------------------------------------------

def _read_parallax(path) -> dict:
    """Read and validate a parallax spec and load its layers."""
    path = Path(path)
    data = _object(common.read_json(path), "spec", ("view", "camera", "layers"), ("aspects",))
    folder = Path(os.path.abspath(path)).parent
    if not isinstance(data["view"], list) or len(data["view"]) != 2:
        raise _bad("view", "must be [width, height]")
    view = [_integer(v, "view", 1, common.MAX_MAP_SIDE) for v in data["view"]]
    camera = _object(data["camera"], "camera", ("x", "y"))
    ranges = {axis: _numbers(camera[axis], f"camera.{axis}", 2) for axis in ("x", "y")}
    if any(low > high for low, high in ranges.values()):
        raise _bad("camera", "each range is [lowest, highest]")
    aspects = []
    for text in _list(data.get("aspects", []), "aspects", 16):
        match = re.fullmatch(r"(\d{1,3}(?:\.\d{1,3})?):(\d{1,3}(?:\.\d{1,3})?)", _text(text, "aspects"))
        ratio = float(match.group(1)) / float(match.group(2)) if match and float(match.group(2)) else 0
        if not 0.25 <= ratio <= 4:
            raise _bad("aspects", f"{text!r} is not a screen ratio such as 19.5:9")
        aspects.append((text, ratio))
    layers, seen = [], set()
    for number, item in enumerate(_list(data["layers"], "layers", 32)):
        where = f"layers[{number}]"
        _object(item, where, ("id", "image", "factor"), ("scale", "offset", "repeat_x", "cover"))
        identifier = _unique_id(item["id"], seen, where)
        image = common.load_image(_inside(folder, item["image"], f"{where}.image"))
        scale = _number(item.get("scale", 1), f"{where}.scale", 0.01, 16)
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        if size[0] * size[1] > common.MAX_PIXELS:
            raise ArtError("TOO_LARGE", f"layer {identifier!r} is {size[0]}x{size[1]} pixels")
        layers.append({"id": identifier, "image": image,
                       "scaled": image if size == image.size else image.resize(size, Image.BILINEAR),
                       "factor": _numbers(item["factor"], f"{where}.factor", 2, -16, 16),
                       "offset": _numbers(item.get("offset", [0, 0]), f"{where}.offset", 2),
                       "repeat_x": _flag(item.get("repeat_x", False), f"{where}.repeat_x"),
                       "cover": _flag(item.get("cover", False), f"{where}.cover")})
    if not layers:
        raise _bad("layers", "needs at least one layer")
    return {"view": view, "camera": ranges, "aspects": aspects, "layers": layers}


def screen_rect(view, ratio: float) -> tuple[int, int, int, int]:
    """What a screen of another ratio shows, in view coordinates: the view grown around its center."""
    width, height = view
    wide, high = width, height
    if ratio > width / height:
        wide = math.ceil(height * ratio - 1e-6)
    else:
        high = math.ceil(width / ratio - 1e-6)
    left, top = -((wide - width) // 2), -((high - height) // 2)
    return left, top, left + wide, top + high


def _layer_position(layer: dict, camera) -> tuple[int, int]:
    return tuple(round(layer["offset"][i] - camera[i] * layer["factor"][i]) for i in (0, 1))


def shortfall(spec: dict, layer: dict):
    """The most pixels a cover layer is short of a screen edge, over all camera ends and ratios."""
    worst, where = 0, ""
    screens = [("view", (0, 0, *spec["view"]))] + [(name, screen_rect(spec["view"], r)) for name, r in spec["aspects"]]
    width, height = layer["scaled"].size
    for name, (left, top, right, bottom) in screens:
        for camera in itertools.product(spec["camera"]["x"], spec["camera"]["y"]):
            x, y = _layer_position(layer, camera)
            gaps = {"top": y - top, "bottom": bottom - (y + height)}
            if not layer["repeat_x"]:
                gaps.update(left=x - left, right=right - (x + width))
            for side, gap in gaps.items():
                if gap > worst:
                    worst, where = gap, f"{side} edge on {name} at camera {list(camera)}"
    return worst, where


def _frame(spec: dict, camera, rect) -> Image.Image:
    """The layers as one screen shows them."""
    left, top, right, bottom = rect
    canvas = Image.new("RGBA", (right - left, bottom - top))
    for layer in spec["layers"]:
        x, y = _layer_position(layer, camera)
        image = layer["scaled"]
        if layer["repeat_x"]:
            first = left + (x - left) % image.width - image.width
            for start in range(first, right, image.width):
                _paste(canvas, image, start - left, y - top)
        else:
            _paste(canvas, image, x - left, y - top)
    return canvas


def run_parallax(args) -> dict:
    """``parallax``: check that scrolling layers cover every screen and repeat cleanly."""
    spec = _read_parallax(args.spec)
    report = common.Report("parallax", ["that the depth and motion feel right in the engine",
                                        "that the layers read well together (look at review.png)"])
    for layer in spec["layers"]:
        if layer["cover"]:
            short, where = shortfall(spec, layer)
            report.add("cover", "fail" if short else "pass", short, 0,
                       f"layer {layer['id']!r} is {short}px short at the {where}" if short else layer["id"])
        if layer["repeat_x"]:
            pixels = _premultiplied(_rgba(layer["image"]))
            value, limit = _seam_values(_change(pixels[:, -1], pixels[:, 0]),
                                        _change(pixels[:, 1:], pixels[:, :-1]))
            report.add("repeat_seam", "fail" if value > limit else "pass", value, limit,
                       f"layer {layer['id']!r} shows a seam where it repeats; see wrap" if value > limit
                       else layer["id"])
    back = spec["layers"][0]
    clear = int((_rgba(back["image"])[..., 3] < 255).sum())
    report.add("back_transparent", "fail" if clear else "pass", clear, 0,
               f"the backmost layer {back['id']!r} has see-through pixels" if clear else "")
    if not back["cover"]:
        report.add("back_not_covered", "warn", detail=f"the backmost layer {back['id']!r} has no \"cover\": true, so "
                   "gaps at its ends were not looked for")

    screens = [(0, 0, *spec["view"])] + [screen_rect(spec["view"], ratio) for _, ratio in spec["aspects"]]
    widest = (min(s[0] for s in screens), min(s[1] for s in screens),
              max(s[2] for s in screens), max(s[3] for s in screens))
    common.check_total([(widest[2] - widest[0], widest[3] - widest[1])])
    low, high = spec["camera"]["x"]
    middle = sum(spec["camera"]["y"]) / 2
    frames = []
    for x in (low, (low + high) / 2, high):
        frame = _frame(spec, (x, middle), widest)
        ImageDraw.Draw(frame).rectangle((-widest[0] - 1, -widest[1] - 1, -widest[0] + spec["view"][0],
                                         -widest[1] + spec["view"][1]), outline=(255, 210, 0, 255))
        frames.append(_fit(frame, REVIEW_SIDE // 2))
    with common.publish(args.out, report, args.keep_failed) as stage:
        _save_review(frames, stage / "review.png")
    return _result(report, args.out)


# --- command line -----------------------------------------------------------

def _output(parser, run, keep_failed: bool = True) -> None:
    parser.add_argument("--out", required=True, help="new folder for the results")
    if keep_failed:
        parser.add_argument("--keep-failed", action="store_true", help="keep output of a failed check for inspection")
    parser.set_defaults(run=run)


def add_commands(commands):
    wrap = commands.add_parser("wrap", help="make a picture repeat")
    wrap.add_argument("--input", required=True)
    wrap.add_argument("--axis", choices=("x", "xy"), default="x")
    wrap.add_argument("--overlap", type=int, help="width of the band searched for the cut")
    wrap.add_argument("--size", type=_size, help="WxH of the result")
    wrap.add_argument("--even-light", action="store_true", help="remove slowly changing brightness first")
    _output(wrap, run_wrap)

    tiles = commands.add_parser("tiles", help="make a corner tileset from two materials")
    tiles.add_argument("--material", action="append", type=_material, required=True, metavar="NAME=FILE")
    tiles.add_argument("--tile", type=int, required=True, help="tile side in pixels")
    tiles.add_argument("--variants", type=int, default=1)
    tiles.add_argument("--edge", type=_edge, action="append", metavar="#HEX:PX",
                       help="band painted where the materials meet; repeat for more, from the first material inward")
    tiles.add_argument("--wobble", type=float, default=0.0, help="unevenness of the border, 0 to 0.45")
    tiles.add_argument("--texture-scale", type=float, default=1.0, help="shrink the materials first")
    tiles.add_argument("--seed", type=int, default=0)
    _output(tiles, run_tiles)

    maps = commands.add_parser("map", help="check or export a tile map").add_subparsers(dest="map_command",
                                                                                      required=True)
    check = maps.add_parser("check", help="draw a map and test reachability")
    check.add_argument("--map", required=True)
    _output(check, run_map_check)
    export = maps.add_parser("export", help="write a checked map for Tiled")
    export.add_argument("--map", required=True)
    export.add_argument("--format", choices=("tiled",), required=True)
    _output(export, run_map_export, keep_failed=False)

    parallax = commands.add_parser("parallax", help="check scrolling background layers")
    parallax.add_argument("--spec", required=True)
    _output(parallax, run_parallax)
