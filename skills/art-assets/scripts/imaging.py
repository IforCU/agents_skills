"""Image commands: key-plan, cut, pixelize, palette, and clips."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image
from scipy import ndimage

import common
from common import ArtError

CANDIDATES = {"magenta": (255, 0, 255), "green": (0, 255, 0), "blue": (0, 0, 255)}
PROMPT = ("Background: solid flat pure {name} {color} everywhere outside the subject, "
          "no shadow, no ground, no glow on the background.")
EIGHT = np.ones((3, 3), dtype=bool)

# Background removal. Distances are Euclidean in 8-bit RGB; "lean" is how far a color tilts to the key.
PLAN_LEAN, PLAN_SHARE = 40, 0.005       # a candidate key is refused when this much of the design leans to it
SEED_DISTANCE, KEY_DISTANCE = 160, 48   # search radius for the key; anything closer than 48 is background
FLAT_SHARE = 0.60                       # share of the 8 px border that must match the key
NAMED_SHARE = 0.15                       # enough for a key the user named: scenery fills the lower border
CHROMA_LEAN = 60                        # keys that lean less (white, gray) only remove what touches the border
NOISE_MIN, NOISE_MAX = 6.0, 24.0        # bounds of the measured background noise, below which nothing is kept
EDGE_WIDTH = 3                          # anti-aliasing is solved within this distance of the background
FIT_OFFSET, FIT_SLACK = 32.0, 4.0       # off-line distance that still explains a mix (JPEG bends it), and ties
FIT_NOISE = 10.0                        # misses this small are noise: among them the farthest color wins
SOFT_LEAN = 40                          # pixels leaning more than this can be a wide translucent effect
SOFT_MIN_ALPHA = 0.03                   # and at least this opaque by their lean
SOFT_DEEP_SHARE, SOFT_MIN_PIXELS = 0.2, 16  # an effect reaches well past the edge width, an edge does not
SAME_DIRECTION = 0.99                   # cosine of colors that are mixes of one color with the key (8 degrees)
SOLID_SHARE = 0.5                       # a leaning region mostly at its own peak color is paint, not a glow
FAINT_REACH = 80                        # closer to the key than this, a pixel's own color direction is noise
RAMP_STEP = 32                          # largest 3x3 channel range still counted as a smooth fade
NEARLY_OPAQUE = 0.96                    # soft alpha snaps to 1 above this, so flat cores stay solid
GAP_PIXELS = 120                        # largest leftover in a narrow gap (real images had 1 to 52)
GAP_LEAN = 0.6                          # share of the key's own lean that no design color reaches after key-plan
DESPILL_MARGIN = 4                      # 10 left a visible purple rim on dark outlines
UNMIX_SLACK = 24
GLOW_BORDER = 12
PROTECT_DISTANCE = 0.03                 # OKLab

# Splitting and alignment.
VISIBLE = 8                             # alpha above this joins connected parts
SPECK, SPECK_ALPHA = 6, 128             # smaller and fainter parts are noise (up to 38 in JPEGs); a spark is opaque
MERGED_SHARE, CROSS_SHARE = 0.25, 0.05
SHIFT_GAIN = 1.05                       # a horizontal shift must beat standing still by 5 percent
COLOR_MATCH = 96.0                      # color difference at which overlapping pixels stop counting
VERTICAL_SHARE, HEIGHT_VARIATION = 0.08, 0.08
FOOT_SHARE = 0.08

# Grid reading and palettes.
CELL_RANGE = (4.0, 64.0)
MIN_CELL = 6.0
SPECTRUM_BINS = 1 << 16
SPECTRUM_STRIPS = 32
LOWER_PEAK = 0.7                        # a peak this strong at a lower frequency means larger cells
GRID_CONTRAST = 4.0                     # step at cell lines over step inside cells; generated pixel art 7-12, other art below 3
STEP_NOISE = 24                         # step (sum of 3 channels) counted as noise; noise std 3 + JPEG 90 stays below
STEP_FLOOR = 2.0                        # weakest mean step that can be a cell line
AGREE_DISTANCE, AGREE_SHARE = 24.0, 0.90
SQUARE_WARN, SQUARE_FAIL = 0.04, 0.12
LINE_FLOOR = 0.4                        # of a typical line's step: weaker ones never count in full (0.1 to 0.7 read alike)
EDGE_CAP = 150.0                        # a step this large is a full edge; stronger ones pull no harder
LEAVE_COST = 0.5                        # half a cell off the straight line costs an eighth of a full edge
BEND_COST = 1.0
EVEN_COST = 3.0                         # for the straight lines: at 1 extra lines pay for themselves, above 3 real art lost rows
CLEAR_CELL = 0.75                       # share of a cell's inner half that must show its color
UNCLEAR_SHARE = 0.02
MAX_UNIQUE = 20_000
PALETTE_ALPHA = 64                      # fainter pixels do not vote for palette colors
SAME_COLOR = 4e-4                       # squared OKLab distance at which two colors look the same
CHUNK = 1 << 15

# Clips.
MAX_FRAME_SIDE = 16_383                 # of a WebP preview
MAX_FRAME_MS = 600_000                  # WebP adds the times of all frames up in 31 bits
MAX_ANCHOR = 1_000_000

NOT_PROVEN_CUT = ["that edges and translucent parts look right on light and dark grounds (review.png)",
                  "that no part of the design was taken for background"]


# ---------------------------------------------------------------- color

def oklab(rgb) -> np.ndarray:
    """OKLab coordinates of 8-bit sRGB colors (last axis is RGB)."""
    value = np.asarray(rgb, dtype=np.float32) / 255
    linear = np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)
    to_lms = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                       [0.0883024619, 0.2817188376, 0.6299787005]], dtype=np.float32)
    to_lab = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                       [0.0259040371, 0.7827717662, -0.8086757660]], dtype=np.float32)
    return np.cbrt(linear @ to_lms.T) @ to_lab.T


def key_channels(key) -> tuple[list[int], list[int]]:
    """The channels a key color turns on and off; a gray key has none on."""
    middle = (max(key) + min(key)) / 2
    return [i for i in range(3) if key[i] > middle], [i for i in range(3) if key[i] <= middle]


def lean(colors: np.ndarray, key) -> np.ndarray:
    """How far colors tilt toward the key: weakest on-channel minus strongest off-channel."""
    on, off = key_channels(key)
    if not on:
        return np.zeros(colors.shape[:-1], dtype=np.float32)
    low = colors[..., on[0]]
    for i in on[1:]:
        low = np.minimum(low, colors[..., i])
    high = colors[..., off[0]]
    for i in off[1:]:
        high = np.maximum(high, colors[..., i])
    return low.astype(np.float32) - high


def distance_to(colors: np.ndarray, color) -> np.ndarray:
    """Euclidean RGB distance of every pixel to one color."""
    total = np.zeros(colors.shape[:-1], dtype=np.float32)
    for i in range(3):
        total += (colors[..., i].astype(np.float32) - float(color[i])) ** 2
    return np.sqrt(total)


def parse_colors(text: str | None) -> list[tuple[int, int, int]]:
    """A comma-separated list of #rrggbb colors."""
    return [common.parse_color(part) for part in text.split(",") if part.strip()] if text else []


# ---------------------------------------------------------------- background removal

def border_mask(shape, width: int = 8) -> np.ndarray:
    """True on the outer ``width`` pixels of an image."""
    mask = np.ones(shape[:2], dtype=bool)
    mask[width:-width, width:-width] = False
    return mask


def is_cut_out(alpha: np.ndarray) -> bool:
    """Whether the picture is see-through anywhere, even if only at the rounded corners of an icon."""
    return bool((alpha < 128).any())


def laid_on(rgba: np.ndarray, color) -> np.ndarray:
    """RGB of a picture on a flat color."""
    opacity = rgba[..., 3:].astype(np.float32) / 255
    return np.rint(rgba[..., :3] * opacity + np.array(color) * (1 - opacity)).astype(np.uint8)


def looks_like_checkerboard(rgb: np.ndarray) -> bool:
    """A painted 'transparency' grid: the border alternates between two neutral colors."""
    pixels = rgb[border_mask(rgb.shape)].astype(np.int16)
    neutral = (pixels.max(1) - pixels.min(1)) <= 10
    if neutral.mean() < 0.95:
        return False
    gray = pixels.mean(1)
    low, high = np.percentile(gray, [10, 90])
    if high - low < 12:
        return False
    two = (np.abs(gray - low) <= 8) | (np.abs(gray - high) <= 8)
    if two.mean() < 0.9 or min((np.abs(gray - low) <= 8).mean(), (np.abs(gray - high) <= 8).mean()) < 0.25:
        return False
    flips = []
    for line in (rgb[2], rgb[-3], rgb[:, 2], rgb[:, -3]):
        light = line.astype(np.int16).mean(1) > (low + high) / 2
        flips.append(int(np.count_nonzero(light[1:] != light[:-1])))
    return sum(count >= 4 for count in flips) >= 3


def estimate_key(rgb: np.ndarray, key: str):
    """The background color from the border, and the noise level around it."""
    pixels = rgb[border_mask(rgb.shape)]
    if key == "auto":
        seeds = [*CANDIDATES.values(), np.median(pixels, axis=0)]
    else:
        seeds = [CANDIDATES[key] if key in CANDIDATES else common.parse_color(key)]
    best = None
    for seed in seeds:
        near = pixels[distance_to(pixels, seed) <= SEED_DISTANCE]
        if not len(near):
            continue
        color = np.median(near, axis=0)
        close = near[distance_to(near, color) <= KEY_DISTANCE]
        if len(close):
            color = np.median(close, axis=0)
        distance = distance_to(pixels, color)
        share = float((distance <= KEY_DISTANCE).mean())
        if best is None or share > best[0]:
            noise = np.percentile(distance[distance <= KEY_DISTANCE], 99) if share else NOISE_MIN
            best = share, color, float(np.clip(noise + 2, NOISE_MIN, NOISE_MAX))
    if best is None or best[0] < (FLAT_SHARE if key == "auto" else NAMED_SHARE):
        raise ArtError("BACKGROUND_NOT_FLAT", "the border is not one flat color; regenerate on a flat key "
                       "color, name it with --key, or use --key none")
    return tuple(int(round(float(v))) for v in best[1]), best[2]


def far_ends(vectors: np.ndarray) -> np.ndarray:
    """For every direction away from the key, the index of the vector reaching farthest."""
    length = np.linalg.norm(vectors, axis=1)
    bins = np.round(vectors / np.maximum(length, 1e-6)[:, None] * 12).astype(np.int16)
    code = (bins[:, 0] + 16) * 1089 + (bins[:, 1] + 16) * 33 + (bins[:, 2] + 16)
    order = np.lexsort((length, code))
    last = np.append(code[order][1:] != code[order][:-1], True)
    return order[last]


def match_direction(vectors: np.ndarray, references: np.ndarray) -> np.ndarray:
    """Per vector, the index of the longest reference pointing the same way, or -1."""
    result = np.full(len(vectors), -1)
    if not len(references):
        return result
    length = np.linalg.norm(references, axis=1)
    order = np.argsort(-length, kind="stable")
    units = references[order] / np.maximum(length[order], 1e-6)[:, None]
    for start in range(0, len(vectors), CHUNK):
        part = vectors[start:start + CHUNK]
        cosine = (part / np.maximum(np.linalg.norm(part, axis=1), 1e-6)[:, None]) @ units.T
        same = cosine >= SAME_DIRECTION
        found = same.any(axis=1)
        result[start:start + CHUNK][found] = order[same.argmax(axis=1)[found]]
    return result


def soft_colors(rgb, key, comp, opaque, leans) -> tuple[np.ndarray, np.ndarray]:
    """For the pixels of one wide leaning region, the color (minus key) each is a fade of.

    First an opaque color of the same object that lies the same way from the key, otherwise the most opaque
    pixel of the region itself with the key taken out. Returns (vectors, usable).
    """
    k = np.array(key, dtype=np.float32)
    v = rgb[comp].astype(np.float32) - k
    full = np.zeros_like(v)
    usable = np.zeros(len(v), dtype=bool)
    refs = rgb[opaque].astype(np.float32) - k
    if len(refs):
        refs = refs[far_ends(refs)]
        found = match_direction(v, refs)
        usable = found >= 0
        full[usable] = refs[found[usable]]
    rest = np.flatnonzero(~usable)
    if len(rest):
        ends = far_ends(v[rest])
        peaks = v[rest][ends]
        alpha = np.clip(1 - leans[comp][rest][ends] / float(lean(k[None], key)[0]), 0.05, 1)
        found = match_direction(v[rest], peaks)
        reach = np.linalg.norm(peaks, axis=1)[found]
        # Paint of a leaning color sits at its peak almost everywhere; a glow only at its heart.
        if (np.linalg.norm(v[rest], axis=1)[found >= 0] >= 0.9 * reach[found >= 0]).mean() <= SOLID_SHARE:
            members = rest[found >= 0]
            index = found[found >= 0]
            full[members] = np.clip(peaks[index] / alpha[index][:, None] + k, 0, 255) - k
            usable[members] = True
    return full, usable


def _borrow_faint(rgb, key, ys, xs, vectors, usable) -> None:
    """Noise decides the direction of a nearly clear pixel, so it takes the color of the nearest stronger one."""
    faint = np.linalg.norm(rgb[ys, xs].astype(np.float32) - np.array(key, dtype=np.float32), axis=1) < FAINT_REACH
    strong = np.flatnonzero(usable & ~faint)
    if not len(strong) or not faint.any():
        return
    y, x = ys - ys.min(), xs - xs.min()
    source = np.full((y.max() + 1, x.max() + 1), -1)
    source[y[strong], x[strong]] = strong
    _, (iy, ix) = ndimage.distance_transform_edt(source < 0, return_indices=True)
    vectors[faint] = vectors[source[iy[y[faint], x[faint]], ix[y[faint], x[faint]]]]
    usable[faint] = True


def soft_regions(rgb, key, distance, leans, depth, noise, protected):
    """Wide translucent effects (glow, smoke, soft shadow) connected to the background.

    Returns a mask and, inside it, the full-strength color of every pixel as a vector from the key.
    """
    soft = np.zeros(distance.shape, dtype=bool)
    full = np.zeros(rgb.shape, dtype=np.float32)
    # Noise can push background pixels past the key; those lean as much as it does or more.
    fade = leans < (1 - SOFT_MIN_ALPHA) * float(lean(np.array(key, dtype=np.float32), key))
    leaning = (leans > SOFT_LEAN) & (distance > noise) & fade & ~protected
    labels, count = ndimage.label(leaning, EIGHT)
    if not count:
        return soft, full
    index = np.arange(1, count + 1)
    # A few deep pixels in a corner do not make the soft edge around a whole silhouette an effect.
    deep = np.bincount(labels[depth > EDGE_WIDTH], minlength=count + 1)[1:]
    wide = deep >= np.maximum(SOFT_MIN_PIXELS, SOFT_DEEP_SHARE * np.bincount(labels.ravel())[1:])
    touching = np.zeros(count + 1, dtype=bool)
    touching[labels[ndimage.binary_dilation(distance <= noise, EIGHT, border_value=1)]] = True
    chosen = index[wide & touching[1:]]
    if not len(chosen):
        return soft, full
    blobs, _ = ndimage.label(distance > noise, EIGHT)
    blob_slices = ndimage.find_objects(blobs)
    slices = ndimage.find_objects(labels)
    for number in chosen:
        inside = labels[slices[number - 1]] == number
        ys, xs = np.nonzero(inside)
        ys, xs = ys + slices[number - 1][0].start, xs + slices[number - 1][1].start
        blob = blobs[ys[0], xs[0]]
        window = blob_slices[blob - 1]
        opaque = (blobs[window] == blob) & (leans[window] <= SOFT_LEAN) & (distance[window] > KEY_DISTANCE)
        comp = (ys, xs)
        vectors, usable = soft_colors(rgb, key, comp, _lift(opaque, window, distance.shape), leans)
        _borrow_faint(rgb, key, ys, xs, vectors, usable)
        soft[ys[usable], xs[usable]] = True
        full[ys[usable], xs[usable]] = vectors[usable]
    if not soft.any():
        return soft, full
    # The fade continues past the leaning part (an orange glow stops leaning long before it is opaque).
    smooth = np.ones(distance.shape, dtype=bool)
    for i in range(3):
        channel = rgb[..., i].astype(np.int16)
        smooth &= ndimage.maximum_filter(channel, 3) - ndimage.minimum_filter(channel, 3) <= RAMP_STEP
    candidates = smooth & (distance > noise) & ~protected & ~soft
    _, (iy, ix) = ndimage.distance_transform_edt(~soft, return_indices=True)
    ys, xs = np.nonzero(candidates)
    v = rgb[ys, xs].astype(np.float32) - np.array(key, dtype=np.float32)
    f = full[iy[ys, xs], ix[ys, xs]]
    norm_v, norm_f = np.linalg.norm(v, axis=1), np.linalg.norm(f, axis=1)
    fits = ((v * f).sum(1) >= SAME_DIRECTION * norm_v * norm_f) & (norm_v < norm_f)
    ramp = np.zeros(distance.shape, dtype=bool)
    ramp[ys[fits], xs[fits]] = True
    grown = ndimage.binary_propagation(soft, structure=EIGHT, mask=soft | ramp)
    new = grown & ~soft
    full[new] = full[iy[new], ix[new]]
    return grown, full


def _lift(local: np.ndarray, window, shape) -> np.ndarray:
    """A mask of one window placed into a full-size mask."""
    mask = np.zeros(shape, dtype=bool)
    mask[window] = local
    return mask


def solve_gaps(rgb, key, color, alpha, background, leans, skip):
    """Key color left in narrow gaps (between strands of hair, between legs) that the edge band cannot solve.

    Only small, thin groups count, and only if they lead to the background or come close to the key itself;
    any other tinted area may be the design. Returns (ys, xs, alpha, foreground).
    """
    left = (lean(color, key) > SOFT_LEAN) & (alpha > 0) & ~skip
    labels, count = ndimage.label(left, EIGHT)
    if count:
        index = np.arange(1, count + 1)
        width = ndimage.maximum(ndimage.distance_transform_edt(left), labels, index)
        path = ndimage.binary_propagation(background, structure=EIGHT, mask=background | (leans > SOFT_LEAN))
        linked = ndimage.maximum(path, labels, index).astype(bool)
        strong = ndimage.maximum(leans, labels, index) >= GAP_LEAN * float(lean(np.array(key, np.float32), key))
        small = (np.bincount(labels.ravel())[1:] <= GAP_PIXELS) & (width <= EDGE_WIDTH)
        left = np.concatenate([[False], small & (linked | strong)])[labels]
    clean = (alpha > 0) & ~background & (leans <= SOFT_LEAN / 2) & \
        ~ndimage.binary_dilation(left, EIGHT, iterations=EDGE_WIDTH)
    ys, xs = np.nonzero(left)
    if not len(ys) or not clean.any():
        return ys[:0], xs[:0], np.zeros(0, np.float32), np.zeros((0, 3), np.float32)
    _, (iy, ix) = ndimage.distance_transform_edt(~clean, return_indices=True)
    k = np.array(key, dtype=np.float32)
    front = rgb[iy[ys, xs], ix[ys, xs]].astype(np.float32)
    f = front - k
    share = ((rgb[ys, xs].astype(np.float32) - k) * f).sum(1) / np.maximum((f * f).sum(1), 1e-6)
    return ys, xs, np.clip(share, 0, 1), front


def solve_edges(rgb, key, depth, band):
    """Alpha and foreground color of the anti-aliased pixels in ``band``.

    The foreground is the color of a deeper neighbor whose line to the key passes closest to the pixel, so an
    outline color wins over the fill behind it. Returns (ys, xs, alpha, fitted, foreground).
    """
    ys, xs = np.nonzero(band)
    k = np.array(key, dtype=np.float32)
    c = rgb[ys, xs].astype(np.float32) - k
    height, width = depth.shape
    own = depth[ys, xs]
    offsets = [(dy, dx) for dy in range(-EDGE_WIDTH, EDGE_WIDTH + 1) for dx in range(-EDGE_WIDTH, EDGE_WIDTH + 1)
               if dy or dx]

    def candidate(dy, dx):
        ny, nx = np.clip(ys + dy, 0, height - 1), np.clip(xs + dx, 0, width - 1)
        f = rgb[ny, nx].astype(np.float32) - k
        t = (c * f).sum(1) / np.maximum((f * f).sum(1), 1e-6)
        miss = np.linalg.norm(c - np.clip(t, 0, 1)[:, None] * f, axis=1)
        return depth[ny, nx] > own, f, t, miss

    best = np.full(len(ys), np.inf, dtype=np.float32)
    deeper = np.zeros(len(ys), dtype=bool)
    for dy, dx in offsets:
        valid, _, _, miss = candidate(dy, dx)
        deeper |= valid
        best = np.where(valid & (miss < best), miss, best)
    limit = np.clip(best + FIT_SLACK, FIT_NOISE, FIT_OFFSET)
    alpha = np.full(len(ys), np.inf, dtype=np.float32)
    front = np.zeros((len(ys), 3), dtype=np.float32)
    for dy, dx in offsets:
        valid, f, t, miss = candidate(dy, dx)
        take = valid & (miss <= limit) & (t < alpha)
        alpha = np.where(take, t, alpha)
        front[take] = f[take]
    fitted = np.isfinite(alpha)
    # A thin line has no deeper neighbor: take the color farthest from the key around it.
    thin = np.flatnonzero(~deeper)
    if len(thin):
        reach = np.full(len(thin), -1.0, dtype=np.float32)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                ny, nx = np.clip(ys[thin] + dy, 0, height - 1), np.clip(xs[thin] + dx, 0, width - 1)
                f = rgb[ny, nx].astype(np.float32) - k
                length = np.linalg.norm(f, axis=1)
                longer = length > reach
                reach = np.where(longer, length, reach)
                front[thin[longer]] = f[longer]
        f = front[thin]
        alpha[thin] = (c[thin] * f).sum(1) / np.maximum((f * f).sum(1), 1e-6)
        fitted[thin] = True
    return ys, xs, np.clip(np.where(fitted, alpha, 1), 0, 1), fitted, front + k


def shield(a, ys, xs, depth, alpha):
    """A pixel behind nothing but opaque pixels is opaque: its mix is an inner edge, not transparency."""
    a = a.copy()
    seen = alpha.copy()
    seen[ys, xs] = a
    own = depth[ys, xs]
    for level in np.unique(own[own > 1]):
        at = np.flatnonzero(own == level)
        lowest = np.ones(len(at), dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny = np.clip(ys[at] + dy, 0, depth.shape[0] - 1)
                nx = np.clip(xs[at] + dx, 0, depth.shape[1] - 1)
                lowest = np.minimum(lowest, np.where(depth[ny, nx] < level, seen[ny, nx], 1))
        a[at[lowest >= NEARLY_OPAQUE]] = 1
        seen[ys[at], xs[at]] = a[at]
    return a


def remove_glow(rgb: np.ndarray):
    """Light painted on pure black: brightness becomes alpha."""
    if (np.median(rgb[border_mask(rgb.shape)], axis=0) > GLOW_BORDER).any():
        raise ArtError("BACKGROUND_NOT_FLAT", "--key glow needs a pure black background")
    peak = rgb.max(axis=2).astype(np.float32)
    color = rgb.astype(np.float32) * (255 / np.maximum(peak, 1))[..., None]
    alpha = np.where(peak <= NOISE_MIN, 0, peak)
    return color, alpha / 255


def remove_background(rgba: np.ndarray, key: str, protect, hard: bool, report) -> tuple[np.ndarray, dict]:
    """Cut the background out of an RGBA array. Adds the checks of the result to ``report``."""
    rgb, source_alpha = rgba[..., :3], rgba[..., 3]
    if key == "none" or key == "auto" and is_cut_out(source_alpha):
        alpha = source_alpha.astype(np.float32) / 255
        if key != "none":
            alpha[source_alpha <= 4] = 0
            filled = float((source_alpha[border_mask(source_alpha.shape)] > VISIBLE).mean())
            if filled > 0.5:
                report.add("background_kept", "warn", value=round(filled, 3), limit=0.5,
                           detail="the picture has see-through parts, so nothing was removed, but most of its border "
                                  "is filled; if that is a background, name its color with --key")
        return _finish(rgb.astype(np.float32), alpha, hard), {"mode": "none" if key == "none" else "alpha"}
    if key != "auto" and source_alpha.min() < 255:  # colors hidden under see-through pixels must not come back
        rgb = laid_on(rgba, (0, 0, 0) if key == "glow" else CANDIDATES.get(key) or common.parse_color(key))
    if key == "glow":
        color, alpha = remove_glow(rgb)
        return _finish(color, alpha, hard), {"mode": "glow"}
    if looks_like_checkerboard(rgb):
        raise ArtError("FAKE_TRANSPARENCY", "the background is a painted transparency checkerboard; regenerate "
                       "on a flat key color (see key-plan)")
    color_key, noise = estimate_key(rgb, key)
    chroma = bool(lean(np.array([color_key], dtype=np.float32), color_key)[0] >= CHROMA_LEAN)
    protected = np.zeros(source_alpha.shape, dtype=bool)
    if protect:
        lab = oklab(rgb)
        for wanted in protect:
            protected |= np.linalg.norm(lab - oklab(wanted), axis=-1) <= PROTECT_DISTANCE
    distance = distance_to(rgb, color_key)
    background = (distance <= KEY_DISTANCE) & ~protected
    if not chroma:
        labels, _ = ndimage.label(background, EIGHT)
        edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
        background = np.isin(labels, edge[edge > 0])
    depth = ndimage.distance_transform_edt(~background).astype(np.float32)
    leans = lean(rgb, color_key)
    soft = np.zeros(background.shape, dtype=bool)
    full = None
    if chroma:
        soft, full = soft_regions(rgb, color_key, distance, leans, depth, noise, protected)

    color = rgb.astype(np.float32).copy()
    alpha = np.where(background, 0.0, 1.0).astype(np.float32)
    # Background pixels touching the subject may still hold a little of it.
    fringe = background & (distance > noise) & ndimage.binary_dilation(~background, EIGHT)
    band = ((~background & (depth <= EDGE_WIDTH)) | fringe) & ~protected & ~soft
    ys, xs, a, fitted, front = solve_edges(rgb, color_key, depth, band)
    inside = ~background[ys, xs]
    a = np.where(inside, a, np.where(fitted, np.minimum(a, 0.9), 0))
    a = np.where(a >= NEARLY_OPAQUE, 1, a)
    a = shield(a, ys, xs, depth, alpha)
    k = np.array(color_key, dtype=np.float32)
    mixed = rgb[ys, xs].astype(np.float32)
    unmixed = k + (mixed - k) / np.maximum(a, 1e-3)[:, None]
    # Unmixing divides noise by alpha, so it may not stray far from the color it was solved against.
    solved = np.where((a < 0.25)[:, None], front, np.clip(unmixed, front - UNMIX_SLACK, front + UNMIX_SLACK))
    solved = np.where((a >= 1)[:, None], mixed, solved)
    alpha[ys, xs] = a
    color[ys, xs] = solved
    if chroma:
        _despill(color, color_key, depth > EDGE_WIDTH, ys, xs)
        ys, xs, a, front = solve_gaps(rgb, color_key, color, alpha, background, leans, soft | protected)
        alpha[ys, xs] = a
        color[ys, xs] = front
        if len(ys):  # the walls of the gap are tinted too
            gaps = np.zeros(background.shape, dtype=bool)
            gaps[ys, xs] = True
            around = ndimage.binary_dilation(gaps, EIGHT, iterations=EDGE_WIDTH)
            _despill(color, color_key, (depth > EDGE_WIDTH) & ~around,
                     *np.nonzero(around & ~background & ~protected & ~soft))

    if soft.any():
        v = rgb[soft].astype(np.float32) - k
        f = full[soft]
        t = np.clip((v * f).sum(1) / np.maximum((f * f).sum(1), 1e-6), 0, 1)
        t = np.where(t >= NEARLY_OPAQUE, 1, t)
        alpha[soft] = t
        color[soft] = np.where((t >= 1)[:, None], rgb[soft], np.clip(k + f, 0, 255))

    if source_alpha.min() < 255 and key != "auto":
        # Opacity that the picture brought along is known: it is solved again only where the key color is in it.
        given = np.where(source_alpha <= 4, 0, source_alpha).astype(np.float32) / 255
        own = (given < 1) & (distance_to(rgba, color_key) > KEY_DISTANCE) & \
            (lean(rgba[..., :3], color_key) <= SOFT_LEAN / 2)
        alpha = np.where(own, given, np.minimum(alpha, given))
        color[own] = rgba[own][:, :3]

    result = _finish(color, alpha, hard)
    _check_key(result, color_key, chroma, protected, report)
    return result, {"mode": "chroma" if chroma else "neutral", "color": common.hex_color(color_key)}


def _despill(color, key, deep, ys, xs) -> None:
    """Edge pixels may not lean to the key more than the nearest ``deep`` pixels, those just inside, do."""
    if not deep.any():
        return
    away, (iy, ix) = ndimage.distance_transform_edt(~deep, return_indices=True)
    near = away[ys, xs] <= 2 * EDGE_WIDTH
    ys, xs = ys[near], xs[near]
    limit = np.maximum(lean(color[iy[ys, xs], ix[ys, xs]], key), 0) + DESPILL_MARGIN
    excess = np.maximum(lean(color[ys, xs], key) - limit, 0)
    for channel in key_channels(key)[0]:
        color[ys, xs, channel] = np.clip(color[ys, xs, channel] - excess, 0, 255)


def _finish(color, alpha, hard: bool) -> np.ndarray:
    """8-bit RGBA; fully transparent pixels carry no color."""
    if hard:
        alpha = (alpha >= 0.5).astype(np.float32)
    result = np.empty((*alpha.shape, 4), dtype=np.uint8)
    result[..., :3] = np.clip(np.rint(color), 0, 255)
    result[..., 3] = np.clip(np.rint(alpha * 255), 0, 255)
    result[result[..., 3] == 0] = 0
    return result


def _check_key(result, key, chroma: bool, protected, report) -> None:
    """What is left of the key color in the result."""
    color, alpha = result[..., :3], result[..., 3]
    close = (distance_to(color, key) <= KEY_DISTANCE) & ~protected
    labels, count = ndimage.label(close & (alpha >= 128), EIGHT)
    blobs = []
    if count:
        sizes = np.bincount(labels.ravel())[1:]
        boxes = ndimage.find_objects(labels)
        blobs = [[boxes[i][1].start, boxes[i][0].start, int(sizes[i])] for i in np.flatnonzero(sizes >= 16)]
    if not chroma:
        if blobs:
            report.add("enclosed_background", "warn", value=len(blobs), limit=0,
                       detail=f"background-colored areas inside the subject were kept (x, y, pixels): {blobs[:8]}")
        return
    left = int(np.count_nonzero(close & (alpha >= 250)))
    report.add("opaque_key_pixels", "fail" if left else "pass", value=left, limit=0)
    report.add("enclosed_key_areas", "fail" if blobs else "pass", value=len(blobs), limit=0,
               detail=f"(x, y, pixels): {blobs[:8]}" if blobs else "")
    visible = alpha > 0
    leans = lean(color, key)
    spill = (leans > SOFT_LEAN) & (alpha >= 250) & ~protected
    share = float(np.count_nonzero(spill) / max(np.count_nonzero(visible), 1))
    detail = ""
    if share > 0.005:
        rows, cols = np.nonzero(spill)
        detail = (f"opaque pixels tinted like the key, around x {cols.min()}-{cols.max()}, y {rows.min()}-"
                  f"{rows.max()}; use another key color (key-plan) or --protect the design color")
    report.add("key_tinted_pixels", "fail" if share > 0.005 else "pass", value=round(share, 5), limit=0.005,
               detail=detail)
    outer = visible & ndimage.binary_dilation(~visible, EIGHT)
    inside = ndimage.distance_transform_edt(np.pad(visible, 1))[1:-1, 1:-1]
    ring = (inside > EDGE_WIDTH + 1) & (inside <= 2 * EDGE_WIDTH + 1)
    own = max(float(np.median(leans[ring])), 0) if ring.any() else 0  # a purplish outline is not spill
    fringe = float(np.count_nonzero(outer & (leans > 20 + own) & ~protected) / max(np.count_nonzero(outer), 1))
    report.add("key_fringe", "warn" if fringe > 0.01 else "pass", value=round(fringe, 5), limit=0.01)


# ---------------------------------------------------------------- key-plan

def run_key_plan(args) -> dict:
    """Choose the key color that the design leans to the least."""
    names = [name.strip() for name in args.candidates.split(",") if name.strip()]
    if not names or any(name not in CANDIDATES for name in names):
        raise ArtError("BAD_CANDIDATES", f"choose candidates from {', '.join(CANDIDATES)}")
    if args.colors is not None:
        design = np.array(parse_colors(args.colors), dtype=np.uint8)
    else:
        rgba = np.asarray(common.load_image(args.image))
        if is_cut_out(rgba[..., 3]):
            design = rgba[rgba[..., 3] > 4][:, :3]
        else:
            border = rgba[..., :3][border_mask(rgba.shape)]
            ground = np.median(border, axis=0)
            flat = (distance_to(border, ground) <= KEY_DISTANCE).mean() >= FLAT_SHARE
            keep = distance_to(rgba[..., :3], ground) > KEY_DISTANCE if flat else np.ones(rgba.shape[:2], bool)
            inner = ndimage.binary_erosion(keep, EIGHT, iterations=EDGE_WIDTH)  # edges are mixed with the ground
            keep = inner if flat and inner.any() else keep
            design = rgba[..., :3][keep]
    if not len(design):
        raise ArtError("NO_DESIGN", "there are no design pixels to judge")
    shares = {name: float((lean(design, CANDIDATES[name]) >= PLAN_LEAN).mean()) for name in names}
    usable = [name for name in names if shares[name] <= PLAN_SHARE]
    chosen = usable[0] if usable else min(names, key=lambda name: shares[name])
    color = common.hex_color(CANDIDATES[chosen]).upper()
    return {"command": "key-plan", "status": "pass" if usable else "conflict", "key": chosen, "color": color,
            "leaning_share": {name: round(share, 5) for name, share in shares.items()},
            "prompt": PROMPT.format(name=chosen, color=color)}


# ---------------------------------------------------------------- cut

def split_cells(alpha, rows: int, cols: int, skipped: set, check_edge: bool, allow_edge: bool, report):
    """Give every connected part whole to the cell that holds most of its pixels.

    Returns an owner map (cell number per pixel, -1 for none) and the cell origins (x, y).
    """
    height, width = alpha.shape
    xs = [round(i * width / cols) for i in range(cols + 1)]
    ys = [round(i * height / rows) for i in range(rows + 1)]
    owner = np.full(alpha.shape, -1, dtype=np.int16)
    labels, count = ndimage.label(alpha > VISIBLE, EIGHT)
    cell_of = np.searchsorted(ys, np.arange(height), side="right") - 1
    cell_of = (cell_of[:, None] * cols + (np.searchsorted(xs, np.arange(width), side="right") - 1)[None, :])
    cells = rows * cols
    lit = labels > 0
    table = np.bincount(labels[lit] * cells + cell_of[lit], minlength=(count + 1) * cells).reshape(count + 1, cells)
    sizes = table.sum(1)
    home = table.argmax(1)
    outside = 1 - table.max(1) / np.maximum(sizes, 1)
    large = sizes >= SPECK
    real = large | (ndimage.maximum(alpha, labels, np.arange(count + 1)) >= SPECK_ALPHA)
    merged = np.flatnonzero(large & (outside >= MERGED_SHARE))
    crossing = np.flatnonzero(large & (outside >= CROSS_SHARE) & (outside < MERGED_SHARE))
    for check, found, status in (("merged_cells", merged, "fail"), ("crosses_cell", crossing, "warn")):
        if len(found):
            report.add(check, status, value=len(found), limit=0,
                       detail="cells (row, column): " + str(sorted({divmod(int(home[i]), cols) for i in found})))
    assign = np.where(real & ~np.isin(home, list(skipped)), home, -1)
    assign[0] = -1
    owner[lit] = assign[labels[lit]]
    edge = np.concatenate([owner[0], owner[-1], owner[:, 0], owner[:, -1]])
    touching = sorted({divmod(int(cell), cols) for cell in np.unique(edge) if cell >= 0})
    if check_edge and touching:
        report.add("touches_edge", "warn" if allow_edge else "fail", value=len(touching), limit=0,
                   detail=f"cut off at the image edge, cells (row, column): {touching}")
    empty = [divmod(cell, cols) for cell in range(cells) if cell not in skipped and not (assign == cell).any()]
    if empty:
        report.add("empty_cell", "fail", value=len(empty), limit=0, detail=f"cells (row, column): {empty}")
    filled = np.bincount(home[real], sizes[real], minlength=cells)
    dust = [divmod(cell, cols) for cell in range(cells) if cell not in skipped and 0 < filled[cell] < SPECK]
    if dust:
        report.add("nearly_empty_cell", "warn", value=len(dust), limit=0,
                   detail=f"cells (row, column) that hold under {SPECK} pixels, a tiny spark or only dust: {dust}")
    # Very faint pixels follow the nearest part.
    faint = (alpha > 0) & ~lit
    if faint.any() and lit.any():
        away, (iy, ix) = ndimage.distance_transform_edt(~lit, return_indices=True)
        faint &= away <= 8
        owner[faint] = owner[iy[faint], ix[faint]]
    origins = [(xs[cell % cols], ys[cell // cols]) for cell in range(cells)]
    return owner, origins


def resample(pixels: np.ndarray, size, box, sampling: str) -> np.ndarray:
    """Resize RGBA with premultiplied alpha; ``box`` is the source area that fills ``size``."""
    image = Image.fromarray(pixels).convert("RGBa")
    scale = size[0] / (box[2] - box[0])
    method = Image.NEAREST if sampling == "nearest" else Image.BOX if scale <= 1 else Image.BICUBIC
    result = np.asarray(image.resize(size, method, box=box).convert("RGBA")).copy()
    result[result[..., 3] == 0] = 0
    return result


def check_scale(scale: float, args) -> None:
    """Refuse enlargement and non-integer nearest sampling."""
    if scale > 1 + 1e-9 and not args.allow_upscale:
        raise ArtError("UPSCALE", f"the output would be {scale:.2f} times the drawing; ask for a smaller size "
                       "or pass --allow-upscale")
    if args.sampling == "nearest":
        ratio = scale if scale >= 1 else 1 / scale
        if abs(ratio - round(ratio)) > 1e-6:
            raise ArtError("NOT_INTEGER_SCALE", f"--sampling nearest needs a whole-number ratio, not {scale:.4f}")


def extent(mask: np.ndarray):
    """(x0, y0, x1, y1) around the True pixels."""
    rows, cols = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    if not len(rows):
        return 0, 0, 1, 1
    return int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1


def largest_part(mask: np.ndarray) -> np.ndarray:
    """The biggest connected part of a mask."""
    labels, count = ndimage.label(mask, EIGHT)
    if count < 2:
        return mask
    return labels == np.bincount(labels.ravel())[1:].argmax() + 1


def scaled_size(pixels, scale: float) -> tuple[int, int]:
    """(width, height) of a trimmed picture at a scale."""
    return max(1, round(pixels.shape[1] * scale)), max(1, round(pixels.shape[0] * scale))


def scale_one(pixels, scale: float, args) -> np.ndarray:
    """One trimmed picture at a scale."""
    if abs(scale - 1) < 1e-9:
        return pixels
    height, width = pixels.shape[:2]
    return resample(pixels, scaled_size(pixels, scale), (0, 0, width, height), args.sampling)


def canvas_with(pixels, size, x: int, y: int) -> np.ndarray:
    """A transparent canvas with ``pixels`` placed at (x, y), clipped to the canvas."""
    canvas = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    h, w = pixels.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, size[0]), min(y + h, size[1])
    if x1 > x0 and y1 > y0:
        canvas[y0:y1, x0:x1] = pixels[y0 - y:y1 - y, x0 - x:x1 - x]
    return canvas


def cut_items(parts, args) -> list:
    """Trim every item, scale them, and find where each stands."""
    tall = max(part.shape[0] for part in parts)
    wide = max(part.shape[1] for part in parts)
    room = (max(args.size[0] - 2 * args.margin, 1), max(args.size[1] - 2 * args.margin, 1)) if args.size else None
    scales = []
    for part in parts:
        if args.height:
            scale = args.height / tall
        elif room:
            w, h = (part.shape[1], part.shape[0]) if args.scale_each else (wide, tall)
            scale = min(room[0] / w, room[1] / h)
            scale = scale if args.scale_each or args.allow_upscale else min(scale, 1)
        else:
            scale = 1.0
        check_scale(scale, args)
        scales.append(scale)
    common.check_total(args.size or scaled_size(*pair) for pair in zip(parts, scales))
    results = []
    for part, scale in zip(parts, scales):
        small = scale_one(part, scale, args)
        h, w = small.shape[:2]
        size = args.size or (w + 2 * args.margin, h + 2 * args.margin)
        x, y = (size[0] - w) // 2, size[1] - args.margin - h
        image = canvas_with(small, size, x, y)
        solid = image[..., 3] >= 128
        if not solid.any():
            solid = image[..., 3] > 0
        _, top, _, bottom = extent(solid)
        band = max(1, round((bottom - top) * FOOT_SHARE))
        left, _, right, _ = extent(solid[bottom - band:bottom])
        depth = max(1, round((right - left) * 0.5))
        results.append({"image": image, "scale": round(scale, 6), "anchor": [(left + right) // 2, bottom],
                        "footprint": {"shape": "ellipse", "size": [right - left, depth],
                                      "offset": [0, -(depth // 2)]}})
    return results


def best_shift(frame: np.ndarray, reference: np.ndarray) -> int:
    """The whole-pixel horizontal shift at which a frame covers the reference best (0 unless clearly better)."""
    width = max(frame.shape[1], reference.shape[1])
    ref = np.zeros((reference.shape[0], width * 2, 4), dtype=np.float32)
    ref[:, width // 2:width // 2 + reference.shape[1]] = reference
    x0, _, x1, _ = extent(frame[..., 3] > 0)
    part = frame[:, x0:x1].astype(np.float32)

    def score(shift):
        start = width // 2 + x0 + shift
        if start < 0 or start + part.shape[1] > ref.shape[1]:
            return 0.0
        other = ref[:, start:start + part.shape[1]]
        both = np.minimum(part[..., 3], other[..., 3])
        alike = np.clip(1 - np.linalg.norm(part[..., :3] - other[..., :3], axis=2) / COLOR_MATCH, 0, 1)
        return float((both * alike).sum())

    reach = width // 2
    best = max(range(-reach, reach + 1), key=lambda shift: (score(shift), -abs(shift)))
    return best if score(best) >= score(0) * SHIFT_GAIN else 0


def cut_frames(result, owner, origins, cells, args, report):
    """Scale all frames on one sampling grid per cell origin, then move them by whole pixels only."""
    boxes = [extent(owner == cell) for cell in cells]
    heights = np.array([box[3] - box[1] for box in boxes], dtype=float)
    rest = args.rest_frame
    if rest is not None and not 0 <= rest < len(cells):
        raise ArtError("BAD_REST_FRAME", f"--rest-frame must be 0 to {len(cells) - 1}")
    base = 0 if rest is None else rest
    reference_height = heights[rest] if rest is not None else float(np.median(heights))
    variation = float(heights.std() / heights.mean())
    report.add("height_varies", "warn" if variation > HEIGHT_VARIATION else "pass", value=round(variation, 4),
               limit=HEIGHT_VARIATION)

    # One source window, relative to each cell origin, that holds every frame.
    left = min(box[0] - origins[c][0] for box, c in zip(boxes, cells))
    top = min(box[1] - origins[c][1] for box, c in zip(boxes, cells))
    right = max(box[2] - origins[c][0] for box, c in zip(boxes, cells))
    bottom = max(box[3] - origins[c][1] for box, c in zip(boxes, cells))
    room = (max(args.size[0] - 2 * args.margin, 1), max(args.size[1] - 2 * args.margin, 1)) if args.size else None
    if args.size:
        common.check_total([args.size] * len(cells))
    if args.height:
        scale = args.height / reference_height
    elif room:
        scale = min(room[0] / max(box[2] - box[0] for box in boxes), room[1] / heights.max())
        scale = scale if args.allow_upscale else min(scale, 1.0)
    else:
        scale = 1.0

    for _ in range(8):
        check_scale(scale, args)
        frames = _sample_frames(result, owner, origins, cells, (left, top, right, bottom), scale, args.sampling)
        shifts = _align(frames, base, args.lock)
        inked = [extent(f[..., 3] > 0) for f in frames]
        x0 = min(b[0] + dx for b, (dx, _) in zip(inked, shifts))
        y0 = min(b[1] + dy for b, (_, dy) in zip(inked, shifts))
        x1 = max(b[2] + dx for b, (dx, _) in zip(inked, shifts))
        y1 = max(b[3] + dy for b, (_, dy) in zip(inked, shifts))
        if not room or (x1 - x0 <= room[0] and y1 - y0 <= room[1]):
            break
        scale *= min(room[0] / (x1 - x0), room[1] / (y1 - y0))  # the alignment moved frames apart
    else:
        raise ArtError("DOES_NOT_FIT", "the frames do not fit --size; give a larger one")

    size = args.size or (x1 - x0 + 2 * args.margin, y1 - y0 + 2 * args.margin)
    offset_x = (size[0] - (x1 - x0)) // 2 - x0
    offset_y = size[1] - args.margin - y1
    images = [canvas_with(f, size, offset_x + dx, offset_y + dy) for f, (dx, dy) in zip(frames, shifts)]

    body = largest_part(images[base][..., 3] >= 128)
    _, by0, _, by1 = extent(body)
    feet = extent(body[by1 - max(1, round((by1 - by0) * FOOT_SHARE)):by1])
    anchor = [(feet[0] + feet[2]) // 2, by1]  # under the feet: a raised weapon does not move it
    moved = max(dy for _, dy in shifts) - min(dy for _, dy in shifts)
    limit = VERTICAL_SHARE * (by1 - by0)
    report.add("vertical_motion_removed", "warn" if moved > limit else "pass", value=moved, limit=round(limit, 1),
               detail="if the action has a jump, use --lock x" if moved > limit else "")
    return images, shifts, boxes, scale, anchor


def _sample_frames(result, owner, origins, cells, window, scale, sampling) -> list:
    """Every frame resized with the identical mapping from cell coordinates to output pixels."""
    left, top, right, bottom = window
    pad = int(np.ceil(1 / scale)) + 1
    out_w = int(np.ceil((right - left + 2 * pad) * scale))
    out_h = int(np.ceil((bottom - top + 2 * pad) * scale))
    common.check_total([(out_w, out_h)] * len(cells))
    box = (0.0, 0.0, out_w / scale, out_h / scale)
    size = int(np.ceil(box[2])) + 1, int(np.ceil(box[3])) + 1
    frames = []
    for cell in cells:
        x0, y0, x1, y1 = extent(owner == cell)
        part = result[y0:y1, x0:x1].copy()
        part[owner[y0:y1, x0:x1] != cell] = 0
        source = canvas_with(part, size, x0 - origins[cell][0] - left + pad, y0 - origins[cell][1] - top + pad)
        if abs(scale - 1) < 1e-9:
            frames.append(source[:out_h, :out_w])
        else:
            frames.append(resample(source, (out_w, out_h), box, sampling))
    return frames


def _align(frames, base: int, lock: str) -> list:
    """Whole-pixel (dx, dy) of every frame: feet on the reference's ground line, body over the reference."""
    bottoms = [extent(largest_part(f[..., 3] >= 128))[3] for f in frames]
    reference = frames[base]
    shifts = []
    for index, frame in enumerate(frames):
        dy = bottoms[base] - bottoms[index] if "y" in lock else 0
        dx = 0
        if "x" in lock and index != base:
            moved = frame if not dy else canvas_with(frame, (frame.shape[1], frame.shape[0]), 0, dy)
            dx = best_shift(moved, reference)
        shifts.append((dx, dy))
    return shifts


def parse_size(text: str) -> tuple[int, int]:
    """WxH in pixels."""
    parts = text.lower().split("x")
    if len(parts) != 2 or not all(p.isdigit() and 0 < int(p) <= common.MAX_MAP_SIDE for p in parts):
        raise ArtError("BAD_SIZE", f"{text!r}: give WxH, each 1 to {common.MAX_MAP_SIDE}")
    return int(parts[0]), int(parts[1])


def run_cut(args) -> dict:
    """Cut stills, item sheets, and animation frames out of one picture."""
    args.size = parse_size(args.size) if args.size else None
    if args.height is not None and not 0 < args.height <= common.MAX_MAP_SIDE:
        raise ArtError("BAD_SIZE", f"--height must be 1 to {common.MAX_MAP_SIDE}")
    if args.margin < 0 or args.margin > 256:
        raise ArtError("BAD_SIZE", "--margin must be 0 to 256")
    rows, cols = (1, 1) if args.layout == "still" else (args.rows or 1, args.cols or 1)
    if rows < 1 or cols < 1 or rows * cols > common.MAX_FRAMES:
        raise ArtError("TOO_MANY", f"--rows times --cols must be 1 to {common.MAX_FRAMES}")
    if args.scale_each and not (args.layout == "items" and args.size):
        raise ArtError("BAD_OPTION", "--scale-each needs --layout items and --size")
    names = [n.strip() for n in args.names.split(",")] if args.names else [f"{i:03d}" for i in range(rows * cols)]
    if len(names) != rows * cols:
        raise ArtError("BAD_NAME", f"--names needs {rows * cols} entries, one per cell ('-' skips a cell)")
    cells = [i for i, name in enumerate(names) if name != "-"]
    used = [common.safe_name(names[i]) for i in cells]
    if not cells or len(set(used)) != len(used):
        raise ArtError("BAD_NAME", "--names must be unique and keep at least one cell")

    report = common.Report("cut", NOT_PROVEN_CUT)
    rgba = np.asarray(common.load_image(args.input))
    result, key = remove_background(rgba, args.key, parse_colors(args.protect), args.hard, report)
    owner, origins = split_cells(result[..., 3], rows, cols, set(range(rows * cols)) - set(cells),
                                 key["mode"] != "none", args.allow_edge_touch, report)
    # Cells without any drawing cannot be processed; the empty_cell check has already failed them.
    present = [(name, cell) for name, cell in zip(used, cells) if (owner == cell).any()]
    if not present:
        raise ArtError("EMPTY", "nothing is left after removing the background")

    report.data.update({"input_size": [rgba.shape[1], rgba.shape[0]], "layout": args.layout, "background": key})
    ground = None
    outputs = {}
    records = []
    if args.layout == "frames":
        images, shifts, boxes, scale, anchor = cut_frames(result, owner, origins, [c for _, c in present],
                                                          args, report)
        for index, (image, shift, box, (_, cell)) in enumerate(zip(images, shifts, boxes, present)):
            outputs[f"frames/{index:03d}.png"] = image
            records.append({"file": f"frames/{index:03d}.png", "cell": list(divmod(cell, cols)),
                            "source_box": list(box), "shift": list(shift)})
        report.data.update({"scale": round(scale, 6), "anchor": anchor, "frames": records,
                            "size": [images[0].shape[1], images[0].shape[0]]})
        ground = anchor[1] - 1
    else:
        parts, boxes = [], []
        for _, cell in present:
            x0, y0, x1, y1 = extent(owner == cell)
            part = result[y0:y1, x0:x1].copy()
            part[owner[y0:y1, x0:x1] != cell] = 0
            parts.append(part)
            boxes.append([x0, y0, x1, y1])
        items = cut_items(parts, args)
        for item, box, (name, cell) in zip(items, boxes, present):
            path = "image.png" if args.layout == "still" else f"items/{name}.png"
            image = item.pop("image")
            outputs[path] = image
            records.append({"name": name, "file": path, "cell": list(divmod(cell, cols)), "source_box": box,
                            "size": [image.shape[1], image.shape[0]], **item})
        report.data["items"] = records

    with common.publish(args.out, report, args.keep_failed) as stage:
        for path, image in outputs.items():
            (stage / path).parent.mkdir(exist_ok=True)
            common.save_png(Image.fromarray(image), stage / path)
        if args.layout == "items":
            keys = ("name", "file", "anchor", "footprint")
            common.write_json(stage / "items.json", {"items": [{k: r[k] for k in keys} for r in records]})
        review(list(outputs.values()), ground).save(stage / "review.png")
    return {**report.summary(), "out": str(Path(args.out).resolve()), "files": len(outputs)}


def review(images, ground=None, limit: int = 384) -> Image.Image:
    """Outputs on light and dark grounds, shrunk or enlarged to a size that can be looked at."""
    pictures = [Image.fromarray(image) if isinstance(image, np.ndarray) else image for image in images[:64]]
    longest = max(max(p.size) for p in pictures)
    if longest > limit:
        shrink = limit / longest
        pictures = [p.resize((max(1, round(p.width * shrink)), max(1, round(p.height * shrink))), Image.LANCZOS)
                    for p in pictures]
        ground = None if ground is None else round((ground + 1) * shrink) - 1
    scale = max(1, min(4, limit // max(max(p.size) for p in pictures)))
    return common.on_grounds(pictures, scale=scale, ground_y=ground,
                             columns=4 if max(p.width for p in pictures) * scale > 200 else 8)


# ---------------------------------------------------------------- palettes

def unpack(codes: np.ndarray) -> np.ndarray:
    """RGB rows of 24-bit color codes."""
    return np.stack([codes >> 16, (codes >> 8) & 255, codes & 255], axis=1).astype(np.uint8)


def bin_colors(colors: np.ndarray, counts: np.ndarray, drop: int):
    """Group colors that share their top bits: (mean color and total per group, group of every color)."""
    bins = colors.astype(np.int64) >> drop
    _, group = np.unique((bins[:, 0] << 16) | (bins[:, 1] << 8) | bins[:, 2], return_inverse=True)
    total = np.bincount(group, counts)
    means = np.stack([np.bincount(group, colors[:, i] * counts) / total for i in range(3)], axis=1)
    return np.rint(means).astype(np.uint8), total, group


def unique_colors(colors: np.ndarray, counts: np.ndarray | None = None):
    """Distinct colors, their totals, and the entry of every input color."""
    codes = (colors[:, 0].astype(np.int64) << 16) | (colors[:, 1].astype(np.int64) << 8) | colors[:, 2]
    codes, inverse = np.unique(codes, return_inverse=True)
    return unpack(codes), np.bincount(inverse, counts).astype(np.float64), inverse


def color_counts(colors: np.ndarray, counts: np.ndarray | None = None):
    """Colors and weights to build a palette from: over MAX_UNIQUE they are counted in six-bit bins."""
    values, total, _ = unique_colors(colors, counts)
    if len(values) <= MAX_UNIQUE:
        return values, total
    binned, weight, _ = bin_colors(values, total, 2)
    if len(binned) > 2 * MAX_UNIQUE:  # noise can fill most of the six-bit space; k-means would crawl
        binned, weight, _ = bin_colors(values, total, 3)
    return binned, weight


def nearest(lab: np.ndarray, palette_lab: np.ndarray):
    """Index and squared OKLab distance of the closest palette color, computed in chunks."""
    index = np.empty(len(lab), dtype=np.int32)
    best = np.empty(len(lab), dtype=np.float32)
    for start in range(0, len(lab), CHUNK):
        table = ((lab[start:start + CHUNK, None, :] - palette_lab[None, :, :]) ** 2).sum(-1)
        index[start:start + CHUNK] = table.argmin(1)
        best[start:start + CHUNK] = table.min(1)
    return index, best


def build_palette(colors, counts, limit: int, reserved=()) -> np.ndarray:
    """At most ``limit`` colors by OKLab k-means from farthest-point starts (no random numbers)."""
    fixed = np.array(list(reserved), dtype=np.uint8).reshape(-1, 3)
    if len(fixed) > limit:
        raise ArtError("TOO_MANY", f"{len(fixed)} reserved colors do not fit {limit}")
    if len(colors) + len(fixed) <= limit:
        return np.unique(np.concatenate([fixed, colors]), axis=0)
    lab = oklab(colors)
    centers = list(oklab(fixed)) if len(fixed) else [lab[counts.argmax()]]
    far = np.full(len(lab), np.inf, dtype=np.float32)
    for center in centers:
        far = np.minimum(far, ((lab - center) ** 2).sum(1))
    while len(centers) < limit:
        pick = int(far.argmax())
        if far[pick] <= SAME_COLOR:  # noise in the drawing would become colors that nobody can tell apart
            break
        centers.append(lab[pick])
        far = np.minimum(far, ((lab - lab[pick]) ** 2).sum(1))
    centers = np.array(centers, dtype=np.float32)
    for _ in range(20):
        index, _ = nearest(lab, centers)
        total = np.bincount(index, counts, minlength=len(centers))
        updated = centers.copy()
        for i in range(3):
            sums = np.bincount(index, lab[:, i] * counts, minlength=len(centers))
            updated[:, i] = np.where(total > 0, sums / np.maximum(total, 1), centers[:, i])
        updated[:len(fixed)] = centers[:len(fixed)]
        if np.abs(updated - centers).max() < 1e-5:
            break
        centers = updated
    index, _ = nearest(lab, centers)
    total = np.bincount(index, counts, minlength=len(centers))
    means = np.stack([np.bincount(index, colors[:, i] * counts, minlength=len(centers)) for i in range(3)], 1)
    means = np.rint(means / np.maximum(total, 1)[:, None]).astype(np.uint8)[len(fixed):]
    return np.unique(np.concatenate([fixed, means[total[len(fixed):] > 0]]), axis=0)


def load_palette(path) -> np.ndarray:
    """Read {"colors": ["#rrggbb", ...]}."""
    data = common.read_json(path)
    colors = data.get("colors") if isinstance(data, dict) else None
    if not isinstance(colors, list) or not 0 < len(colors) <= common.MAX_COLORS or \
            not all(isinstance(c, str) for c in colors):
        raise ArtError("BAD_PALETTE", f'a palette file is {{"colors": [...]}} with 1 to {common.MAX_COLORS} colors')
    return np.array([common.parse_color(c) for c in colors], dtype=np.uint8)


def write_palette(stage, palette) -> None:
    """palette.json and palette.hex."""
    names = [common.hex_color(c) for c in palette]
    common.write_json(stage / "palette.json", {"colors": names})
    (stage / "palette.hex").write_text("".join(n[1:] + "\n" for n in names), encoding="ascii", newline="\n")


def palette_labels(pixels: np.ndarray, palette_lab: np.ndarray):
    """For every visible pixel: its (binned) OKLab color and the nearest palette index."""
    values, counts, inverse = unique_colors(pixels[..., :3].reshape(-1, 3))
    if len(values) > MAX_UNIQUE:
        values, _, group = bin_colors(values, counts, 2)
        inverse = group[inverse]
    lab = oklab(values)
    index, best = nearest(lab, palette_lab)
    shape = pixels.shape[:2]
    return lab[inverse].reshape(*shape, 3), index[inverse].reshape(shape), best[inverse].reshape(shape)


def color_count(args) -> int:
    """--colors within range."""
    if not 1 <= args.colors <= common.MAX_COLORS:
        raise ArtError("BAD_OPTION", f"--colors must be 1 to {common.MAX_COLORS}")
    return args.colors


def run_palette(args) -> dict:
    """One palette for a set of pictures, applied to all of them."""
    files = []
    for item in args.input:
        files.extend(common.list_images(item) if Path(item).is_dir() else [Path(item)])
    if len(files) > common.MAX_FRAMES:
        raise ArtError("TOO_MANY", f"{len(files)} images; the limit is {common.MAX_FRAMES}")
    if len({f.stem.lower() for f in files}) != len(files):
        raise ArtError("BAD_NAME", "two inputs have the same name")
    reserved = parse_colors(args.reserve)
    colors, counts, sizes = [], [], []
    for path in files:
        pixels = np.asarray(common.load_image(path))
        sizes.append(pixels.shape[:2])
        # Nearly invisible pixels have arbitrary colors; they must not claim palette entries.
        solid = pixels[..., 3] >= PALETTE_ALPHA
        visible = pixels[solid if solid.any() else pixels[..., 3] > 0][:, :3]
        if len(visible):
            found, number = color_counts(visible)
            colors.append(found)
            counts.append(number)
    if args.sequence and len(set(sizes)) != 1:
        raise ArtError("SIZE_MISMATCH", "--sequence needs pictures of one size")
    if args.palette:
        palette = np.unique(np.concatenate([load_palette(args.palette),
                                            np.array(reserved, dtype=np.uint8).reshape(-1, 3)]), axis=0)
        if len(palette) > common.MAX_COLORS:
            raise ArtError("TOO_MANY", f"over {common.MAX_COLORS} colors")
    else:
        if not colors:
            raise ArtError("EMPTY", "no visible pixels in the inputs")
        joined = color_counts(np.concatenate(colors), np.concatenate(counts))
        palette = build_palette(*joined, color_count(args), reserved)
    palette_lab = oklab(palette)

    previous, start = None, None
    if args.sequence == "cycle":  # one pass to learn what the first frame follows
        for path in files:
            previous = _keep(np.asarray(common.load_image(path)), palette_lab, previous)
        start = previous

    report = common.Report("palette", ["that the shared palette keeps the colors that matter (review.png)"])
    report.add("palette_size", "pass", value=len(palette))
    report.data.update({"colors": len(palette), "images": [f.name for f in files], "sequence": args.sequence})
    shown = []
    with common.publish(args.out, report, args.keep_failed) as stage:
        (stage / "images").mkdir()
        previous = start
        for path in files:
            pixels = np.asarray(common.load_image(path))
            if args.sequence:
                previous = _keep(pixels, palette_lab, previous)
                index = previous[0]
            else:
                index = palette_labels(pixels, palette_lab)[1]
            out = np.dstack([palette[index], pixels[..., 3]])
            out[out[..., 3] == 0] = 0
            common.save_png(Image.fromarray(out), stage / "images" / f"{path.stem}.png")
            if len(shown) < 32:
                picture = Image.fromarray(out)
                picture.thumbnail((256, 256), Image.NEAREST)
                shown.append(picture)
        write_palette(stage, palette)
        review(shown).save(stage / "review.png")
    return {**report.summary(), "out": str(Path(args.out).resolve()), "colors": len(palette)}


def _keep(pixels, palette_lab, previous):
    """Palette indices of one frame, holding the previous frame's color where it is nearly as close."""
    lab, index, best = palette_labels(pixels, palette_lab)
    visible = pixels[..., 3] > 0
    if previous is not None:
        old, shown = previous
        away = ((lab - palette_lab[old]) ** 2).sum(-1)
        index = np.where(visible & shown & (away <= best + SAME_COLOR), old, index)
    return index, visible


# ---------------------------------------------------------------- pixelize

def change_profile(rgb: np.ndarray, used: np.ndarray, axis: int) -> np.ndarray:
    """Mean color step between neighbors along ``axis``, over the lines that hold the subject."""
    step = edge_steps(rgb, axis)  # with noise left in, JPEG blocks pull the lines around
    lines = used.any(axis=axis)
    return step[lines].mean(0) if axis == 1 else step[:, lines].mean(1)


def edge_steps(rgb: np.ndarray, axis: int) -> np.ndarray:
    """Color change between neighbors along ``axis`` at every pixel, without noise."""
    return np.maximum(np.abs(np.diff(rgb.astype(np.int16), axis=axis)).sum(-1) - STEP_NOISE, 0)


def cell_spectrum(steps: np.ndarray) -> np.ndarray:
    """Strength of every repeat frequency in the color changes along the rows of ``steps``, strongest 1.

    Every strip of rows is measured alone: parts drawn a fraction of a cell apart would cancel in one sum.
    """
    strips = np.stack([strip.mean(0) for strip in np.array_split(steps, min(SPECTRUM_STRIPS, len(steps)))])
    signal = (strips - ndimage.uniform_filter1d(strips, 65, axis=1)) * np.hanning(strips.shape[1])
    spectrum = np.abs(np.fft.rfft(signal, SPECTRUM_BINS, axis=1)).sum(0)
    frequency = np.arange(len(spectrum)) / SPECTRUM_BINS
    spectrum[(frequency < 1 / CELL_RANGE[1]) | (frequency > 1 / CELL_RANGE[0])] = 0
    top = spectrum.max()
    return spectrum / top if top > 0 else spectrum


def find_cell(spectrum: np.ndarray) -> float:
    """Cell size at the strongest frequency, or its largest multiple that repeats as strongly.

    Sharp cell lines are as strong at two, three, or four times their frequency. A large shape in the drawing
    can be strong at one lower frequency too, but not at all the ones between.
    """
    peak = int(np.argmax(spectrum))
    if spectrum[peak] <= 0:
        return 0.0

    def near(position):  # drawn grids drift, so 4 percent around the exact frequency
        low = int(position * 0.96)
        return low + int(np.argmax(spectrum[low:int(position * 1.04) + 1]))

    for multiple in (4, 3, 2):
        lower = [near(peak * k / multiple) for k in range(1, multiple)]
        if spectrum[lower].min() > LOWER_PEAK * spectrum[peak]:
            return SPECTRUM_BINS / lower[0]
    return SPECTRUM_BINS / peak


def grid_lines(profile: np.ndarray, cell: float) -> np.ndarray:
    """Pixel boundaries: the lines about one cell apart that together meet the most change.

    Solved for the whole axis at once; following edges one by one drifts off after the first wrong one.
    """
    length = len(profile) + 1
    strong = np.percentile(profile[profile > 0], 90) if (profile > 0).any() else 1.0
    # With large cells fewer than a tenth of the pixels lie on lines, and the value above is only noise.
    strong = max(strong, LINE_FLOOR * np.percentile(profile, 100 * (1 - 0.5 / cell)))
    gain = np.concatenate([[0], np.minimum(profile / strong, 1)])  # gain[p]: a line before pixel p
    gaps = np.arange(max(2, int(np.ceil(0.6 * cell))), int(1.4 * cell) + 1)
    price = EVEN_COST * (gaps / cell - 1) ** 2
    total = np.full(length + 1, -np.inf)
    back = np.zeros(length + 1, dtype=int)
    first = int(np.ceil(1.4 * cell))
    total[:first + 1] = np.concatenate([[0], gain[1:first + 1]])  # the first cell may be cut by the picture edge
    for position in range(gaps[0], length):
        reach = gaps[:np.searchsorted(gaps, position, side="right")]
        options = total[position - reach] - price[:len(reach)]
        best = int(np.argmax(options))
        if options[best] + gain[position] > total[position]:
            total[position] = options[best] + gain[position]
            back[position] = position - reach[best]
    tail = max(1, length - first)
    position = tail + int(np.argmax(total[tail:length]))
    lines = [position]
    while back[position] > 0:
        position = back[position]
        lines.append(position)
    lines = [0, *[line for line in reversed(lines) if line >= 0.5 * cell], length]
    if lines[-1] - lines[-2] < 0.5 * cell and len(lines) > 2:
        del lines[-2]
    return np.array(lines)


def bend_lines(steps: np.ndarray, lines: np.ndarray, bands: np.ndarray, cell: float) -> np.ndarray:
    """The grid lines of one axis, bent to the edges drawn in each band of cells of the other axis.

    Generated pixel art keeps one cell size but not one grid: parts sit half a cell apart. ``steps`` holds the
    color change before every pixel, bands along its rows. Returns one row of line positions per band: the
    positions that meet the most change, paying for uneven cells and for leaving the straight line.
    """
    count, length = len(lines) - 2, steps.shape[1]
    result = np.repeat(lines[None], len(bands) - 1, axis=0)
    if count < 1:
        return result
    reach = int(cell // 2)
    moves = np.arange(-reach, reach + 1)
    gain = np.minimum(steps, EDGE_CAP).astype(np.float32) / EDGE_CAP
    gain = np.stack([gain[a:b].mean(0) for a, b in zip(bands, bands[1:])])
    place = lines[1:-1, None] + moves
    leave = LEAVE_COST * (moves / cell) ** 2
    for band, row in enumerate(gain):
        value = row[np.clip(place - 1, 0, length - 1)] - leave
        total, back = value[0] - BEND_COST * ((place[0] - lines[0]) / cell - 1) ** 2, []
        for i in range(1, count):
            width = (place[i][:, None] - place[i - 1][None]) / cell
            score = total[None] - BEND_COST * (width - 1) ** 2 - np.where(width < 0.5, 1e6, 0)
            back.append(score.argmax(1))
            total = score.max(1) + value[i]
        at = int(np.argmax(total - BEND_COST * ((lines[-1] - place[-1]) / cell - 1) ** 2))
        for i in range(count - 1, -1, -1):
            result[band, i + 1] = place[i, at]
            at = back[i - 1][at] if i else at
    return np.maximum.accumulate(np.clip(result, 0, lines[-1]), axis=1)


def line_contrast(profile: np.ndarray, lines: np.ndarray) -> float:
    """Change on the cell lines over change in the middle of the cells."""
    inner = lines[1:-1]
    if not len(inner):
        return 0.0
    around = np.stack([profile[np.clip(inner - 1 + k, 0, len(profile) - 1)] for k in (-1, 0, 1)])
    middle = np.clip((lines[:-1] + lines[1:]) // 2 - 1, 0, len(profile) - 1)
    return float(around.max(0).mean() / max(profile[middle].mean(), STEP_FLOOR))


def grouped_median(values: np.ndarray, group: np.ndarray, groups: int):
    """Median of each column of ``values`` per group, without a Python loop over groups."""
    count = np.bincount(group, minlength=groups)
    start = np.cumsum(count) - count
    result = np.zeros((groups, values.shape[1]), dtype=np.float32)
    filled = count > 0
    for column in range(values.shape[1]):
        ordered = values[np.lexsort((values[:, column], group)), column].astype(np.float32)
        low = start[filled] + (count[filled] - 1) // 2
        high = start[filled] + count[filled] // 2
        result[filled, column] = (ordered[low] + ordered[high]) / 2
    return result, count


def bent_cells(lines: np.ndarray, bands: np.ndarray):
    """For every pixel of the picture: its cell along one axis and whether it lies in the inner half."""
    cell = np.empty((bands[-1], lines[0, -1]), dtype=np.int32)
    inner = np.empty(cell.shape, dtype=bool)
    for row, start, stop in zip(lines, bands, bands[1:]):
        size = np.diff(row)
        index = np.repeat(np.arange(len(size)), size)
        place = np.arange(row[-1]) + 0.5 - row[:-1][index]
        cell[start:stop] = index
        inner[start:stop] = (place >= size[index] / 4) & (place <= size[index] * 3 / 4)
    return cell, inner


class Grid(NamedTuple):
    """One reading of the picture at one cell size."""

    cells: list      # mean cell size across and down
    contrast: list   # line contrast across and down
    colors: np.ndarray
    covered: np.ndarray
    unclear: np.ndarray  # covered cells whose inner half holds two colors
    agreement: float


def read_cells(rgb, used, steps, profiles, cell: float) -> Grid:
    """Read the picture as cells of about ``cell`` pixels."""
    lines = [grid_lines(profile, cell) for profile in profiles]
    cells = [float(np.diff(edges)[1:-1].mean()) if len(edges) > 3 else cell for edges in lines]
    contrast = [line_contrast(profile, edges) for profile, edges in zip(profiles, lines)]
    width, height = len(lines[0]) - 1, len(lines[1]) - 1
    across = bend_lines(steps[0], lines[0], lines[1], cells[0])
    down = bend_lines(steps[1].T, lines[1], lines[0], cells[1])
    (column, inner_x), (row, inner_y) = bent_cells(across, lines[1]), bent_cells(down, lines[0])
    index = row.T * width + column
    inner = inner_y.T & inner_x
    solid = inner & used
    total = width * height
    covered = np.bincount(index[solid], minlength=total) * 2 >= np.bincount(index[inner], minlength=total)
    values, group = rgb[solid], index[solid]
    medians, _ = grouped_median(values, group, total)
    match = np.linalg.norm(values - medians[group], axis=1) <= AGREE_DISTANCE
    keep = covered[group]
    agreement = float(match[keep].mean()) if keep.any() else 0.0
    flat = np.bincount(group, weights=match, minlength=total) >= CLEAR_CELL * np.bincount(group, minlength=total)
    shape = height, width
    return Grid(cells, contrast, medians.reshape(*shape, 3), covered.reshape(shape),
                (covered & ~flat).reshape(shape), agreement)


def read_grid(rgb: np.ndarray, pixels: np.ndarray, forced: float | None, report):
    """The sprite drawn by a picture of enlarged pixels: one color per grid cell."""
    used = pixels[..., 3] >= 128
    if not used.any():
        raise ArtError("EMPTY", "nothing is left after removing the background")
    advice = "give --height to redraw it at a chosen size instead"
    profiles = [change_profile(rgb, used, axis) for axis in (1, 0)]
    if min(map(len, profiles)) < 2 * CELL_RANGE[0]:
        raise ArtError("NO_GRID", f"the picture is too small to hold a grid; {advice}")
    steps = [edge_steps(rgb, axis) for axis in (1, 0)]
    cell = forced or find_cell(cell_spectrum(steps[0]) + cell_spectrum(steps[1].T))  # pixels are square: both vote
    if not cell:
        raise ArtError("NO_GRID", f"no pixel grid found; {advice}")
    grid = read_cells(rgb, used, steps, profiles, cell)
    cells, contrast = grid.cells, grid.contrast
    if min(contrast) < GRID_CONTRAST:
        raise ArtError("NO_GRID", f"no pixel grid found (line contrast {min(contrast):.1f}, needs "
                       f"{GRID_CONTRAST:.0f}); {advice}", contrast=[round(c, 2) for c in contrast])
    if grid.agreement < AGREE_SHARE:
        raise ArtError("NO_GRID", f"cells are not flat ({grid.agreement:.0%} of their pixels agree, needs "
                       f"{AGREE_SHARE:.0%}); {advice}")
    difference = abs(cells[0] - cells[1]) / min(cells)
    if difference > SQUARE_FAIL:
        raise ArtError("NO_GRID", f"cells would be {cells[0]:.1f} by {cells[1]:.1f} pixels; {advice}")
    if min(cells) < MIN_CELL:
        raise ArtError("CELL_TOO_SMALL", f"cells of {min(cells):.1f} pixels are too small to read; {advice}")
    report.add("cells_not_square", "warn" if difference > SQUARE_WARN else "pass", value=round(difference, 4),
               limit=SQUARE_WARN)
    rows, columns = np.nonzero(grid.unclear)
    limit = int(UNCLEAR_SHARE * grid.covered.sum())
    where = [[int(x), int(y)] for x, y in zip(columns[:12], rows[:12])]
    report.add("unclear_cells", "warn" if len(rows) > limit else "pass", value=len(rows), limit=limit,
               detail=f"cells that hold two colors, so one was dropped; compare with the source (x, y): {where}"
               if len(rows) else "")
    report.data["grid"] = {"cell": [round(c, 3) for c in cells], "contrast": [round(c, 2) for c in contrast],
                           "inner_agreement": round(grid.agreement, 4)}
    sprite = np.zeros((*grid.covered.shape, 4), dtype=np.uint8)
    sprite[..., :3] = np.rint(grid.colors)
    sprite[..., 3] = np.where(grid.covered, 255, 0)
    sprite[sprite[..., 3] == 0] = 0
    return sprite


def redraw(pixels: np.ndarray, height: int, limit: int, palette):
    """Shrink to ``height``: every cell takes its most common palette color; half covered cells stay."""
    x0, y0, x1, y1 = extent(pixels[..., 3] >= 128)
    part = pixels[y0:y1, x0:x1]
    scale = height / part.shape[0]
    if scale > 1:
        raise ArtError("UPSCALE", f"the subject is {part.shape[0]} pixels tall; --height must not be larger")
    width = max(1, round(part.shape[1] * scale))
    solid = part[..., 3] >= 128
    if not solid.any():
        raise ArtError("EMPTY", "nothing is left after removing the background")
    if palette is None:
        palette = build_palette(*color_counts(part[solid][:, :3]), limit)
    labels = palette_labels(part, oklab(palette))[1]
    rows = np.minimum(((np.arange(part.shape[0]) + 0.5) * scale).astype(int), height - 1)
    columns = np.minimum(((np.arange(part.shape[1]) + 0.5) * width / part.shape[1]).astype(int), width - 1)
    cell = rows[:, None] * width + columns[None, :]
    total = np.bincount(cell.ravel(), minlength=width * height)
    covered = np.bincount(cell[solid], minlength=width * height) * 2 >= total
    codes, counts = np.unique(cell[solid].astype(np.int64) * len(palette) + labels[solid], return_counts=True)
    owner = codes // len(palette)
    order = np.lexsort((-counts, owner))
    first = order[np.append(True, owner[order][1:] != owner[order][:-1])]
    sprite = np.zeros((height * width, 4), dtype=np.uint8)
    sprite[owner[first], :3] = palette[codes[first] % len(palette)]
    sprite[covered, 3] = 255
    sprite[~covered] = 0
    return sprite.reshape(height, width, 4), palette


def run_pixelize(args) -> dict:
    """True pixel art: read the grid of an enlarged drawing, or redraw a picture at a chosen height."""
    if args.height is not None and not 0 < args.height <= common.MAX_MAP_SIDE:
        raise ArtError("BAD_SIZE", f"--height must be 1 to {common.MAX_MAP_SIDE}")
    if args.cell is not None and (args.height is not None or not CELL_RANGE[0] <= args.cell <= CELL_RANGE[1]):
        raise ArtError("BAD_OPTION", "--cell is a cell size of 4 to 64 for grid reading, without --height")
    limit = color_count(args)
    palette = load_palette(args.palette) if args.palette else None
    report = common.Report("pixelize", ["that the sprite reads as the intended drawing (preview.png)",
                                        "that no part of the design was taken for background"])
    source = np.asarray(common.load_image(args.input))
    pixels, key = remove_background(source, args.key, parse_colors(args.protect), False, report)
    report.data["background"] = key
    if args.height:
        sprite, palette = redraw(pixels, args.height, limit, palette)
    else:
        rgb = source[..., :3]
        if source[..., 3].min() < 255:  # on a far color, or a dark outline would have no edge against nothing
            rgb = laid_on(source, CANDIDATES["magenta"])
        sprite = read_grid(rgb, pixels, args.cell, report)
        solid = sprite[..., 3] > 0
        if not solid.any():
            raise ArtError("EMPTY", "nothing is left after removing the background")
        if palette is None:
            palette = build_palette(*color_counts(sprite[solid][:, :3]), limit)
        index = palette_labels(sprite, oklab(palette))[1]
        sprite[..., :3] = palette[index]
        sprite[~solid] = 0
    height, width = sprite.shape[:2]
    zoom = max(1, min(16, 512 // max(width, height)))
    preview = Image.fromarray(sprite).resize((width * zoom, height * zoom), Image.NEAREST)
    report.data.update({"size": [width, height], "colors": len(palette), "preview_scale": zoom})
    with common.publish(args.out, report, args.keep_failed) as stage:
        common.save_png(Image.fromarray(sprite), stage / "sprite.png")
        common.save_png(preview, stage / "preview.png")
        write_palette(stage, palette)
        original = Image.fromarray(source)
        original.thumbnail((max(preview.size), preview.height), Image.LANCZOS)
        common.on_grounds([original, preview]).save(stage / "review.png")
    return {**report.summary(), "out": str(Path(args.out).resolve()), "size": [width, height]}


# ---------------------------------------------------------------- clips

def is_int(value, low: int) -> bool:
    """A JSON integer (not a boolean) of at least ``low``."""
    return type(value) is int and value >= low


def read_clips(path):
    """The clip spec, fully validated."""
    def require(ok, message):
        if not ok:
            raise ArtError("BAD_SPEC", message)

    spec = common.read_json(path)
    require(isinstance(spec, dict) and set(spec) == {"tick_hz", "anchor", "clips"},
            "the spec has exactly tick_hz, anchor, and clips")
    require(is_int(spec["tick_hz"], 1) and spec["tick_hz"] <= 1000, "tick_hz is 1 to 1000")
    anchor = spec["anchor"]
    require(isinstance(anchor, list) and len(anchor) == 2
            and all(type(v) is int and abs(v) <= MAX_ANCHOR for v in anchor), "anchor is [x, y] in pixels")
    require(isinstance(spec["clips"], dict) and spec["clips"], "clips is a non-empty object")
    total = 0
    for name, clip in spec["clips"].items():
        common.safe_name(name)
        require(isinstance(clip, dict) and set(clip) <= {"frames", "ticks", "loop", "gait", "role", "events"}
                and {"frames", "ticks", "loop"} <= set(clip), f"{name}: frames, ticks, loop, gait, role, events")
        frames = clip["frames"]
        require(isinstance(frames, list) and frames and all(is_int(f, 0) for f in frames),
                f"{name}: frames is a list of frame numbers")
        total += len(frames)
        ticks = clip["ticks"] if isinstance(clip["ticks"], list) else [clip["ticks"]] * len(frames)
        require(len(ticks) == len(frames) and all(is_int(t, 1) for t in ticks),
                f"{name}: ticks is one positive number, or one per frame")
        require(max(ticks) * 1000 <= MAX_FRAME_MS * spec["tick_hz"],
                f"{name}: a frame lasts at most {MAX_FRAME_MS // 60_000} minutes; check ticks and tick_hz")
        clip["ticks"] = ticks
        require(clip["loop"] in ("cycle", "pingpong", "once"), f"{name}: loop is cycle, pingpong, or once")
        require(isinstance(clip.get("gait", False), bool), f"{name}: gait is true or false")
        require(clip.get("role") is None or isinstance(clip["role"], str), f"{name}: role is text")
        events = clip.get("events", [])
        require(isinstance(events, list) and all(
            isinstance(e, dict) and set(e) == {"at", "name"} and is_int(e["at"], 0) and e["at"] < len(frames)
            and isinstance(e["name"], str) for e in events), f'{name}: events are {{"at": index, "name": text}}')
    require(total <= common.MAX_FRAMES, f"the clips hold {total} frames; the limit is {common.MAX_FRAMES}")
    return spec


def premultiplied(pixels: np.ndarray) -> np.ndarray:
    """RGBA as floats with color weighted by alpha, so hidden colors do not count."""
    values = pixels.astype(np.float32)
    values[..., :3] *= values[..., 3:] / 255
    return values


def change(a: np.ndarray, b: np.ndarray) -> float:
    """Mean difference of two frames over the pixels either one shows."""
    shown = (a[..., 3] > 0) | (b[..., 3] > 0)
    if not shown.any():
        return 0.0
    return float(np.abs(premultiplied(a) - premultiplied(b))[shown].mean())


def differs(a: np.ndarray, b: np.ndarray) -> float:
    """Share of shown pixels that visibly differ."""
    shown = (a[..., 3] > 0) | (b[..., 3] > 0)
    apart = np.abs(premultiplied(a) - premultiplied(b)).max(-1) > 24
    return float(np.count_nonzero(apart) / max(np.count_nonzero(shown), 1))


def check_clip(name: str, clip: dict, frames: dict, report) -> None:
    """Warnings about one clip's motion and timing."""
    order = clip["frames"]
    count = len(order)
    pairs = [(i, i + 1) for i in range(count - 1)]
    if clip["loop"] == "cycle" and count > 2:
        pairs.append((count - 1, 0))
    same = [list(p) for p in pairs if differs(frames[order[p[0]]], frames[order[p[1]]]) < 0.005]
    if same:
        report.add("near_duplicate", "warn", detail=f"{name}: frames at {same} are almost the same")
    if clip.get("gait") and count >= 2 and count % 2 == 0:
        # Only copies can be found by measuring: with the other leg in front the silhouette is the same too.
        half = count // 2
        alike = [[i, i + half] for i in range(half) if differs(frames[order[i]], frames[order[i + half]]) < 0.02]
        if alike:
            report.add("gait_repeats", "warn",
                       detail=f"{name}: frames at {alike} are copies, so the legs do not alternate")
    if clip["loop"] == "cycle" and count > 2:
        steps = [change(frames[order[i]], frames[order[i + 1]]) for i in range(count - 1)]
        seam = change(frames[order[-1]], frames[order[0]])
        mean = float(np.mean(steps))
        if seam > 2 * max(mean, 1e-6):
            report.add("loop_seam", "warn", value=round(seam, 2), limit=round(2 * mean, 2),
                       detail=f"{name}: the jump from the last frame to the first is large")
    if clip.get("role") == "enemy":
        starts = np.concatenate([[0], np.cumsum(clip["ticks"])])
        times = {e["name"]: int(starts[e["at"]]) for e in clip.get("events", [])}
        if "tell" in times and "hit" in times and times["hit"] - times["tell"] < 28:
            report.add("short_tell", "warn", value=times["hit"] - times["tell"], limit=28,
                       detail=f"{name}: too few ticks from tell to hit to react to")


def gait_pairs(clip: dict, frames: dict) -> Image.Image:
    """Legs of the first half cycle over those of the second, enlarged: the front leg must differ in each column."""
    order, half = clip["frames"], len(clip["frames"]) // 2
    legs = [frames[f][int(frames[f].shape[0] * 0.55):] for f in order[:2 * half]]
    scale = max(1, 200 // max(legs[0].shape[0], 1))
    return common.on_grounds([Image.fromarray(part) for part in legs], scale=scale, columns=half)


def run_clips(args) -> dict:
    """Pack frames into a sheet with timing data and previews."""
    spec = read_clips(args.spec)
    files = common.list_images(args.frames)
    wanted = sorted({f for clip in spec["clips"].values() for f in clip["frames"]})
    report = common.Report("clips", ["that the motion reads well (preview-*.webp)",
                                     "that event times match what is drawn"])
    missing = [f for f in wanted if f >= len(files)]
    report.add("frame_numbers", "fail" if missing else "pass", value=len(missing), limit=0,
               detail=f"no frame {missing}; {len(files)} frames, numbered from 0" if missing else "")
    frames, loaded = {}, 0
    for f in wanted:
        if f < len(files):
            frames[f] = np.asarray(common.load_image(files[f]))
            loaded += frames[f].shape[0] * frames[f].shape[1]
            if loaded > common.MAX_PIXELS or max(frames[f].shape) > MAX_FRAME_SIDE:
                raise ArtError("TOO_LARGE", f"the frames are too large for one sheet of {common.MAX_PIXELS:,} pixels "
                               f"or over {MAX_FRAME_SIDE:,} pixels a side; use smaller frames or split the clips")
    sizes = sorted({(p.shape[1], p.shape[0]) for p in frames.values()})
    report.add("canvas_size", "fail" if len(sizes) > 1 else "pass", value=len(sizes), limit=1,
               detail=f"frame sizes differ: {sizes}" if len(sizes) > 1 else "")
    out = str(Path(args.out).resolve())
    if missing or len(sizes) > 1:
        with common.publish(args.out, report, args.keep_failed):
            pass
        return {**report.summary(), "out": out}

    edge = [f for f, p in frames.items() if p[0, :, 3].any() or p[-1, :, 3].any()
            or p[:, 0, 3].any() or p[:, -1, 3].any()]
    if edge:
        report.add("touches_edge", "warn", detail=f"frames {edge} touch the canvas edge")
    for name, clip in spec["clips"].items():
        check_clip(name, clip, frames, report)
        if clip.get("gait"):
            report.not_proven.append(f"that the legs alternate: in each column of gait-{name}.png, the leg in front "
                                     "must be a different one in the upper and the lower row")

    width, height = sizes[0]
    total = sum(len(c["frames"]) for c in spec["clips"].values())
    columns = int(np.ceil(np.sqrt(total)))
    sheet_size = columns * width, -(-total // columns) * height
    if sheet_size[0] * sheet_size[1] > common.MAX_PIXELS:
        raise ArtError("TOO_LARGE", f"the sheet would be {sheet_size[0]}x{sheet_size[1]}; split the clips")
    sheet = Image.new("RGBA", sheet_size)
    entries, tags, timing = [], [], {}
    hz = spec["tick_hz"]
    for name, clip in spec["clips"].items():
        ticks = clip["ticks"]
        starts = [0]
        for value in ticks:
            starts.append(starts[-1] + value)
        times = [round(t * 1000 / hz) for t in starts]  # rounding the running total keeps errors from adding up
        milliseconds = [b - a for a, b in zip(times, times[1:])]
        first = len(entries)
        for position, (frame, duration) in enumerate(zip(clip["frames"], milliseconds)):
            index = len(entries)
            x, y = (index % columns) * width, (index // columns) * height
            sheet.paste(Image.fromarray(frames[frame]), (x, y))
            whole = {"x": 0, "y": 0, "w": width, "h": height}
            entries.append({"filename": f"{name} {position}", "frame": {**whole, "x": x, "y": y},
                            "rotated": False, "trimmed": False, "spriteSourceSize": whole,
                            "sourceSize": {"w": width, "h": height}, "duration": duration})
        tags.append({"name": name, "from": first, "to": len(entries) - 1,
                     "direction": "pingpong" if clip["loop"] == "pingpong" else "forward"})
        timing[name] = {"loop": clip["loop"], "frames": list(range(first, len(entries))),
                        "source_frames": clip["frames"], "ticks": ticks, "ms": milliseconds,
                        "total_ticks": starts[-1], "total_ms": times[-1],
                        "events": [{**e, "tick": starts[e["at"]], "ms": times[e["at"]]}
                                   for e in clip.get("events", [])]}

    report.data.update({"size": [width, height], "sheet": list(sheet_size), "files": [f.name for f in files]})
    with common.publish(args.out, report, args.keep_failed) as stage:
        common.save_png(sheet, stage / "sheet.png")
        common.write_json(stage / "sheet.json", {"frames": entries, "meta": {
            "image": "sheet.png", "size": {"w": sheet_size[0], "h": sheet_size[1]}, "scale": "1",
            "format": "RGBA8888", "frameTags": tags}})
        common.write_json(stage / "clips.json", {"tick_hz": hz, "anchor": spec["anchor"], "clips": timing})
        for name, clip in spec["clips"].items():
            order = list(range(len(clip["frames"])))
            if clip["loop"] == "pingpong":
                order += order[-2:0:-1]
            pictures = [Image.fromarray(frames[clip["frames"][i]]) for i in order]
            durations = [timing[name]["ms"][i] for i in order]
            pictures[0].save(stage / f"preview-{name}.webp", save_all=True, append_images=pictures[1:],
                             duration=durations, loop=1 if clip["loop"] == "once" else 0, lossless=True)
            if clip.get("gait"):
                gait_pairs(clip, frames).save(stage / f"gait-{name}.png")
        shown = [frames[f] for clip in spec["clips"].values() for f in clip["frames"]]
        review(shown, spec["anchor"][1] - 1).save(stage / "review.png")
    return {**report.summary(), "out": out}


# ---------------------------------------------------------------- command line

def add_commands(commands):
    """Register key-plan, cut, pixelize, palette, and clips."""
    plan = commands.add_parser("key-plan", help="choose a background key color for a design")
    source = plan.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", help="a picture of the design")
    source.add_argument("--colors", help='design colors, "#rrggbb,#rrggbb"')
    plan.add_argument("--candidates", default=",".join(CANDIDATES), help="key colors to consider, in order")
    plan.set_defaults(run=run_key_plan)

    cut = commands.add_parser("cut", help="remove the background and cut stills, items, or frames")
    cut.add_argument("--input", required=True)
    cut.add_argument("--layout", required=True, choices=("still", "items", "frames"))
    cut.add_argument("--rows", type=int)
    cut.add_argument("--cols", type=int)
    cut.add_argument("--names", help="one name per cell; '-' skips a cell")
    size = cut.add_mutually_exclusive_group()
    size.add_argument("--height", type=int, help="height of the reference frame or tallest item")
    size.add_argument("--size", help="canvas WxH")
    cut.add_argument("--scale-each", action="store_true", help="items: fit every item to --size")
    cut.add_argument("--lock", choices=("xy", "x", "y", "none"), default="xy", help="frames: axes to align")
    cut.add_argument("--rest-frame", type=int, help="frames: the reference frame")
    cut.add_argument("--margin", type=int, default=2)
    cut.add_argument("--sampling", choices=("smooth", "nearest"), default="smooth")
    cut.add_argument("--allow-upscale", action="store_true")
    cut.add_argument("--allow-edge-touch", action="store_true")
    cut.add_argument("--hard", action="store_true", help="edges fully opaque or fully transparent")
    cut.set_defaults(run=run_cut)

    pixelize = commands.add_parser("pixelize", help="make true pixel art with a small palette")
    pixelize.add_argument("--input", required=True)
    pixelize.add_argument("--height", type=int, help="redraw at this height; omit to read the drawn grid")
    colors = pixelize.add_mutually_exclusive_group()
    colors.add_argument("--colors", type=int, default=32)
    colors.add_argument("--palette", help="palette.json to use")
    pixelize.add_argument("--cell", type=float, help="cell size of the drawn grid")
    pixelize.set_defaults(run=run_pixelize)

    for parser in (cut, pixelize):
        parser.add_argument("--key", default="auto", help="auto, none, magenta, green, blue, #rrggbb, or glow")
        parser.add_argument("--protect", help='design colors that are never background, "#rrggbb,..."')

    palette = commands.add_parser("palette", help="give a set of pictures one palette")
    palette.add_argument("--input", required=True, nargs="+", help="files or folders")
    colors = palette.add_mutually_exclusive_group()
    colors.add_argument("--colors", type=int, default=32)
    colors.add_argument("--palette", help="palette.json to use")
    palette.add_argument("--reserve", help='colors that must be in the palette, "#rrggbb,..."')
    palette.add_argument("--sequence", choices=("once", "cycle"), help="keep colors steady between frames")
    palette.set_defaults(run=run_palette)

    clips = commands.add_parser("clips", help="pack frames into a sheet with timing data")
    clips.add_argument("--frames", required=True, help="folder of equally sized frames")
    clips.add_argument("--spec", required=True, help="clip spec JSON")
    clips.set_defaults(run=run_clips)

    for parser in (cut, pixelize, palette, clips):
        parser.add_argument("--out", required=True, help="new output folder")
        parser.add_argument("--keep-failed", action="store_true", help="keep output of a failed check")
