"""Offline tests of the art-assets image commands (key-plan, cut, pixelize, palette, clips).

All pictures are drawn in code. ART_ASSETS_SCRIPTS points the tests at another copy of the scripts.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock
import warnings
import zlib

sys.dont_write_bytecode = True  # keep caches out of the skill folder, which installers copy and compare

try:
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    MISSING = ""
except ModuleNotFoundError as exc:
    MISSING = f"missing Python package: {exc.name} (the art-assets skill needs numpy, Pillow, and scipy)"

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("ART_ASSETS_SCRIPTS") or ROOT / "skills/art-assets/scripts")

if not MISSING:
    sys.path.insert(0, str(SCRIPTS))
    import art_assets
    import common
    import imaging

KEY = (249, 5, 249)
DARK_LINE, SKIN, BLUE, WHITE = (25, 20, 30), (240, 200, 170), (40, 80, 200), (255, 255, 255)


def run(*argv):
    """(exit status, JSON result) of one command."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = art_assets.main([str(a) for a in argv])
        except SystemExit as exc:
            return exc.code, {}
    return status, json.loads(out.getvalue())


def smooth_mask(size, inside, samples=6):
    """Coverage of each pixel by a shape given as a function of (x, y)."""
    height, width = size
    y, x = np.mgrid[0:height * samples, 0:width * samples]
    hit = inside((x + 0.5) / samples, (y + 0.5) / samples).astype(np.float64)
    return hit.reshape(height, samples, width, samples).mean((1, 3))


def circle(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 < r * r


def box(x0, y0, x1, y1):
    return lambda x, y: (x >= x0) & (x < x1) & (y >= y0) & (y < y1)


def compose(size, layers, ground=KEY):
    """Layers of (coverage, color) over a flat ground; returns the picture and the true alpha."""
    image = np.zeros((*size, 3)) + ground
    alpha = np.zeros(size)
    for cover, color in layers:
        image = image * (1 - cover[..., None]) + np.array(color, float) * cover[..., None]
        alpha = alpha + cover - alpha * cover
    return np.clip(np.rint(image), 0, 255).astype(np.uint8), alpha


def rgb_of(color_index, table):
    return np.array(table, dtype=np.uint8)[color_index]


@unittest.skipIf(MISSING, MISSING)
class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.count = 0

    def save(self, array, name=None):
        self.count += 1
        path = self.tmp / (name or f"in{self.count}.png")
        path.parent.mkdir(exist_ok=True)
        Image.fromarray(np.asarray(array, dtype=np.uint8)).save(path)
        return path

    def run_to(self, *argv):
        """Run a command with a fresh --out folder."""
        self.count += 1
        out = self.tmp / f"out{self.count}"
        status, result = run(*argv, "--out", out)
        return status, result, out

    def cut(self, picture, *options, layout="still"):
        return self.run_to("cut", "--input", self.save(picture), "--layout", layout, *options)

    def matte(self, picture, *options):
        """RGBA of the whole picture as the background removal leaves it."""
        report = common.Report("t", [])
        rgba = np.dstack([picture, np.full(picture.shape[:2], 255, np.uint8)])
        key = options[0] if options else "auto"
        result, _ = imaging.remove_background(rgba, key, [], False, report)
        return result, report

    def checks(self, result):
        return {c["id"]: c["status"] for c in result.get("checks", [])}


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def edge_error(result, truth):
    partial = (truth > 0.02) & (truth < 0.98)
    return float(np.abs(result[..., 3] / 255 - truth)[partial].mean())


def outlined_disc(width, line=DARK_LINE, fill=SKIN, radius=30):
    size = (96, 96)
    return compose(size, [(smooth_mask(size, circle(48, 48, radius)), line),
                          (smooth_mask(size, circle(48, 48, radius - width)), fill)])


class BackgroundTest(Base):
    def test_edge_alpha_of_fills_outlines_and_stickers(self):
        shapes = {"flat": compose((96, 96), [(smooth_mask((96, 96), circle(48, 48, 30)), SKIN)]),
                  "outline 2px": outlined_disc(2), "outline 3px": outlined_disc(3),
                  "white sticker": outlined_disc(3, WHITE, BLUE)}
        for name, (picture, truth) in shapes.items():
            result, report = self.matte(picture)
            with self.subTest(name):
                self.assertLess(edge_error(result, truth), 0.05)
                self.assertEqual(report.status, "pass")
                solid = truth > 0.999
                self.assertTrue((result[..., 3][solid] == 255).all())
                self.assertTrue((result[..., 3][truth < 0.001] == 0).all())

    def test_edges_survive_jpeg_chroma_bleed(self):
        # Halved color resolution bends edge colors off the line to the key; measured 0.15 flat, 0.12 sticker.
        for name, (picture, truth), limit in (("flat", compose((96, 96), [(smooth_mask((96, 96), circle(48, 48, 30)),
                                                                          SKIN)]), 0.2),
                                              ("sticker", outlined_disc(3, WHITE, BLUE), 0.16)):
            blurred = ndimage.gaussian_filter(picture.astype(float), (0.6, 0.6, 0))
            blurred = np.clip(np.rint(blurred + np.random.default_rng(1).normal(0, 2, blurred.shape)), 0, 255)
            buffer = io.BytesIO()
            Image.fromarray(blurred.astype(np.uint8)).save(buffer, "JPEG", quality=90)
            result, report = self.matte(np.asarray(Image.open(buffer).convert("RGB")))
            with self.subTest(name):
                self.assertLess(edge_error(result, ndimage.gaussian_filter(truth, 0.6)), limit)
                self.assertNotEqual(report.status, "fail")

    def test_one_pixel_outline_stays_close(self):
        # A 1 px line cannot be solved exactly; measured mean error is 0.20 (2 px and wider: under 0.05).
        picture, truth = outlined_disc(1)
        result, _ = self.matte(picture)
        self.assertLess(edge_error(result, truth), 0.25)

    def test_blurred_outline_with_tight_corners_stays_opaque(self):
        size = (160, 160)
        layers = []
        for grow, color in ((0, DARK_LINE), (-4, SKIN)):
            for shape in (box(30 - grow, 30 - grow, 130 + grow, 100 + grow),
                          box(50 - grow, 100, 70 + grow, 140 + grow), box(80 - grow, 100, 100 + grow, 140 + grow)):
                layers.append((smooth_mask(size, shape, 2), color))
        picture, truth = compose(size, layers)
        soft = ndimage.gaussian_filter(picture.astype(float), (0.8, 0.8, 0))
        result, _ = self.matte(np.clip(np.rint(soft), 0, 255).astype(np.uint8))
        line = (truth > 0.999) & ndimage.binary_erosion(truth > 0.999, iterations=2) & (picture.sum(-1) < 100)
        self.assertGreater(int(line.sum()), 100)
        self.assertTrue((result[..., 3][line] == 255).all())

    def test_narrow_wedge_does_not_turn_the_outline_into_a_glow(self):
        # Head over body: background reaches into a thin wedge, a few leaning pixels deep in a JPEG.
        size = (128, 128)
        layers = [(smooth_mask(size, shape, 3), color) for grow, color in ((0, DARK_LINE), (-5, SKIN))
                  for shape in (circle(64, 44, 28 + grow),)]
        layers += [(smooth_mask(size, box(30 - g, 71 - g, 98 + g, 116 + g), 3), color)
                   for g, color in ((0, DARK_LINE), (-5, BLUE))]
        picture, truth = compose(size, layers)
        blurred = ndimage.gaussian_filter(picture.astype(float), (0.6, 0.6, 0))
        blurred = np.clip(np.rint(blurred + np.random.default_rng(1).normal(0, 2, blurred.shape)), 0, 255)
        buffer = io.BytesIO()
        Image.fromarray(blurred.astype(np.uint8)).save(buffer, "JPEG", quality=90)
        result, _ = self.matte(np.asarray(Image.open(buffer).convert("RGB")))
        line = (ndimage.gaussian_filter(truth, 0.6) > 0.999) & (picture.sum(-1) < 100)
        self.assertGreater(int(line.sum()), 500)
        self.assertTrue((result[..., 3][line] >= 250).all())

    def test_edge_color_is_not_pink(self):
        picture, _ = outlined_disc(2)
        result, _ = self.matte(picture)
        shown = result[..., 3] > 40
        self.assertEqual(int((imaging.lean(result[..., :3], KEY)[shown] > 40).sum()), 0)

    def test_purple_design_keeps_its_color(self):
        picture, truth = outlined_disc(2, (90, 30, 120), (170, 90, 210))
        result, _ = self.matte(picture)
        inner = truth > 0.999
        self.assertLess(np.abs(result[..., :3][inner].astype(int) - picture[inner]).max(), 3)
        self.assertTrue((result[..., 3][inner] == 255).all())

    def test_flat_purple_without_outline_stays_opaque(self):
        picture, truth = compose((96, 96), [(smooth_mask((96, 96), circle(48, 48, 30)), (150, 60, 200))])
        result, _ = self.matte(picture)
        self.assertTrue((result[..., 3][truth > 0.999] == 255).all())

    def glow(self, color, peak=1.0, core=True):
        y, x = np.mgrid[0:96, 0:96] + 0.5
        radius = np.hypot(x - 48, y - 48)
        alpha = np.clip(1 - (radius - (8 if core else 0)) / (30 if core else 38), 0, 1) ** 1.5 * peak
        picture = np.rint(np.array(color, float) * alpha[..., None] + np.array(KEY, float) * (1 - alpha[..., None]))
        return picture.astype(np.uint8), alpha

    def test_wide_glow_alpha(self):
        for name, color, limit in (("white", WHITE, 0.03), ("gray", (120, 120, 120), 0.03),
                                   ("orange", (255, 170, 40), 0.10), ("cyan", (60, 220, 255), 0.10)):
            picture, truth = self.glow(color)
            result, report = self.matte(picture)
            soft = (truth > 0.05) & (truth < 0.95)
            with self.subTest(name):
                self.assertLess(float(np.abs(result[..., 3] / 255 - truth)[soft].mean()), limit)
                tinted = (imaging.lean(result[..., :3], KEY) > 40) & (result[..., 3] >= 250)
                self.assertEqual(int(tinted.sum()), 0)
                self.assertNotEqual(report.status, "fail")

    def test_glow_without_an_opaque_heart(self):
        picture, truth = self.glow(WHITE, peak=0.7, core=False)
        result, _ = self.matte(picture)
        soft = truth > 0.05
        self.assertLess(float(np.abs(result[..., 3] / 255 - truth)[soft].mean()), 0.03)

    def test_outlined_subject_with_glow(self):
        size = (96, 96)
        picture, truth = self.glow((255, 170, 40))
        for cover, color in ((smooth_mask(size, box(40, 30, 56, 70)), DARK_LINE),
                             (smooth_mask(size, box(42, 32, 54, 68)), SKIN)):
            picture = np.rint(picture * (1 - cover[..., None]) + np.array(color) * cover[..., None]).astype(np.uint8)
            truth = truth + cover - truth * cover
        result, _ = self.matte(picture)
        self.assertLess(float(np.abs(result[..., 3] / 255 - truth).mean()), 0.03)
        self.assertEqual(tuple(result[50, 48]), (*SKIN, 255))

    def test_glow_key_on_black(self):
        y, x = np.mgrid[0:64, 0:64] + 0.5
        alpha = np.clip(1 - np.hypot(x - 32, y - 32) / 24, 0, 1)
        picture = np.rint(np.array((255, 180, 60.0)) * alpha[..., None]).astype(np.uint8)
        status, _, out = self.cut(picture, "--key", "glow", "--margin", "0")
        self.assertEqual(status, 0)
        image = load(out / "image.png")
        self.assertLess(abs(int(image[..., 3].max()) - int(alpha.max() * 255)), 3)
        bright = image[..., 3] > 128
        self.assertLess(np.abs(image[..., :3][bright].astype(int) - (255, 180, 60)).max(), 8)
        status, result, out = self.cut(np.full((32, 32, 3), 80, np.uint8), "--key", "glow")
        self.assertEqual((status, result["code"], out.exists()), (1, "BACKGROUND_NOT_FLAT", False))

    def test_holes_between_limbs_are_removed(self):
        size = (64, 64)
        picture, truth = compose(size, [(smooth_mask(size, box(10, 10, 54, 54)), BLUE)])
        picture[26:38, 26:38] = KEY
        result, report = self.matte(picture)
        self.assertTrue((result[28:36, 28:36, 3] == 0).all())
        self.assertEqual(report.status, "pass")

    def test_narrow_gap_keeps_no_key_color_at_its_end(self):
        """A slit between two dark strands: its last pixels are mixed with the key and lie deep inside."""
        size = (96, 96)
        picture, truth = compose(size, [(smooth_mask(size, box(10, 10, 86, 86)), DARK_LINE)])
        gap = np.zeros(size)
        for step, share in enumerate((1, 1, 1, .8, .5, .45, .42, .4, .4, .35, .35, .3)):
            gap[10 + step * 2:12 + step * 2, 48] = share
        gap[24:36, [47, 49]] = 0.14  # the walls are tinted, too little to count as gap
        picture = np.rint(picture * (1 - gap[..., None]) + np.array(KEY) * gap[..., None]).astype(np.uint8)
        self.assertGreater(imaging.lean(picture[33:34, 48:49], KEY)[0, 0], imaging.SOFT_LEAN)
        result, report = self.matte(picture)
        self.assertEqual(report.status, "pass")
        visible = result[..., 3] > 0
        self.assertLess(imaging.lean(result[..., :3], KEY)[visible].max(), 20)
        self.assertLess(abs(result[30, 48, 3] / 255 - (1 - gap[30, 48])), 0.1)
        self.assertTrue((result[60:80, 30:70, 3] == 255).all())

    def test_tiny_enclosed_gap_is_opened(self):
        """A gap between two legs, too small to hold one pixel of pure key and cut off from the background."""
        size = (64, 64)
        picture, _ = compose(size, [(smooth_mask(size, box(10, 10, 54, 54)), DARK_LINE)])
        picture[30:34, 31:33] = np.rint(np.array(KEY) * 0.75 + np.array(DARK_LINE) * 0.25)
        result, report = self.matte(picture)
        self.assertLess(imaging.lean(result[..., :3], KEY).max(), 20)
        self.assertLess(result[31, 31, 3], 90)
        self.assertEqual(report.status, "pass")

    def test_pink_paint_at_the_outline_is_reported_not_dissolved(self):
        size = (96, 96)
        for left, height in ((60, 30), (69, 10)):
            with self.subTest(width=80 - left):
                picture, _ = compose(size, [(smooth_mask(size, box(16, 16, 80, 80)), WHITE),
                                            (smooth_mask(size, box(left, 30, 80, 30 + height)), (255, 105, 180))])
                result, report = self.matte(picture)
                self.assertEqual({c["id"]: c["status"] for c in report.checks}["key_tinted_pixels"], "fail")
                self.assertEqual(int(result[35, 73, 3]), 255)

    def test_white_background_keeps_inner_white_and_warns(self):
        size = (96, 96)
        picture, _ = compose(size, [(smooth_mask(size, circle(48, 48, 30)), DARK_LINE),
                                    (smooth_mask(size, circle(48, 48, 27)), WHITE),
                                    (smooth_mask(size, circle(48, 48, 8)), (200, 60, 60))], ground=WHITE)
        status, result, out = self.cut(picture)
        self.assertEqual(status, 0)
        self.assertEqual(self.checks(result).get("enclosed_background"), "warn")
        image = load(out / "image.png")
        self.assertEqual(int(image[image.shape[0] // 2 - 18, image.shape[1] // 2, 3]), 255)
        self.assertEqual(int(image[0, 0, 3]), 0)

    def test_pink_inside_the_design_fails_loudly(self):
        size = (96, 96)
        picture, _ = compose(size, [(smooth_mask(size, box(16, 16, 80, 80)), WHITE),
                                    (smooth_mask(size, box(32, 32, 64, 64)), (255, 105, 180))])
        status, result, out = self.cut(picture)
        self.assertEqual((status, result["code"], out.exists()), (1, "CHECK_FAILED", False))
        self.assertEqual(self.checks(result)["key_tinted_pixels"], "fail")
        status, result, out = self.cut(picture, "--keep-failed")
        self.assertEqual(status, 1)
        self.assertEqual(json.loads((out / "report.json").read_text())["status"], "fail")
        status, _, out = self.cut(picture, "--protect", "#ff69b4")
        self.assertEqual(status, 0)
        image = load(out / "image.png")
        self.assertEqual(tuple(image[image.shape[0] // 2, image.shape[1] // 2]), (255, 105, 180, 255))

    def test_protected_key_color_is_not_removed(self):
        picture, _ = compose((64, 64), [(smooth_mask((64, 64), box(16, 16, 48, 48)), BLUE)])
        picture[28:36, 28:36] = (225, 30, 225)  # within 48 of the key, so only --protect saves it
        status, _, out = self.cut(picture, "--protect", "#e11ee1", "--margin", "0")
        self.assertEqual(status, 0)
        self.assertTrue((load(out / "image.png")[14:18, 14:18, 3] == 255).all())

    def test_hard_edges_and_existing_alpha(self):
        picture, truth = outlined_disc(2)
        status, _, out = self.cut(picture, "--hard")
        self.assertEqual(status, 0)
        self.assertEqual(set(np.unique(load(out / "image.png")[..., 3])), {0, 255})
        rgba = np.dstack([picture, np.rint(truth * 255)]).astype(np.uint8)
        rgba[0, 0] = (9, 9, 9, 3)
        status, result, out = self.cut(rgba, "--margin", "0")
        self.assertEqual(status, 0)
        report = json.loads((out / "report.json").read_text())
        self.assertEqual(report["background"]["mode"], "alpha")
        self.assertEqual(report["items"][0]["source_box"], [18, 18, 78, 78])

    def test_icon_that_fills_its_picture_is_not_taken_for_background(self):
        """Only the rounded corners are see-through; the blue between them is the design."""
        cover = smooth_mask((120, 120), lambda x, y: np.hypot(np.clip(np.abs(x - 60) - 40, 0, None),
                                                              np.clip(np.abs(y - 60) - 40, 0, None)) < 20)
        icon = np.dstack([np.full((120, 120, 3), (70, 120, 200)), cover * 255]).astype(np.uint8)
        icon[40:80, 40:80, :3] = 240
        for command in (("cut", "--layout", "still", "--allow-edge-touch", "--margin", "0"),
                        ("pixelize", "--height", "60")):
            status, result, out = self.run_to(command[0], "--input", self.save(icon), *command[1:])
            with self.subTest(command[0]):
                self.assertEqual((status, self.checks(result)["background_kept"]), (0, "warn"), result)
                image = load(out / ("image.png" if command[0] == "cut" else "sprite.png"))
                self.assertAlmostEqual(float((image[..., 3] >= 128).mean()), float((cover >= 0.5).mean()), delta=0.01)
        status, result = run("key-plan", "--image", self.save(icon), "--candidates", "blue,magenta")
        self.assertEqual((status, result["key"]), (0, "magenta"), result)

    def test_named_key_also_fills_see_through_parts(self):
        """A hole in a picture on magenta: its hidden color must not come back, and the magenta must go."""
        picture, _ = compose((64, 64), [(smooth_mask((64, 64), box(16, 16, 48, 48)), BLUE)])
        rgba = np.dstack([picture, np.full((64, 64), 255)]).astype(np.uint8)
        rgba[2:8, 2:8] = (9, 9, 9, 0)
        rgba[28:36, 28:36] = (9, 9, 9, 0)
        status, _, out = self.cut(rgba, "--key", "magenta", "--margin", "0")
        self.assertEqual(status, 0)
        image = load(out / "image.png")
        self.assertEqual(image.shape[:2], (32, 32))
        self.assertTrue((image[13:19, 13:19, 3] == 0).all())
        self.assertTrue((image[2:8, 2:8] == (*BLUE, 255)).all())
        status, result, _ = self.cut(rgba)
        self.assertEqual((status, self.checks(result)), (1, {"background_kept": "warn", "touches_edge": "fail"}))

    def test_named_key_keeps_the_opacity_a_picture_brought_along(self):
        """A soft light, a ring, and a shadow, already cut out: naming a color must not fill them in."""
        y, x = np.mgrid[0:96, 0:96] + 0.5
        radius = np.hypot(x - 48, y - 48)
        light = np.zeros((96, 96, 4), np.uint8) + np.array((255, 170, 40, 0), np.uint8)
        light[..., 3] = np.clip(1 - radius / 40, 0, 1) * 255
        ring = np.zeros((96, 96, 4), np.uint8)
        ring[(radius < 40) & (radius > 20)] = (*BLUE, 255)
        shadow = np.zeros((96, 96, 4), np.uint8)
        shadow[..., 3] = np.clip(1 - np.hypot((x - 48) / 36, (y - 76) / 14), 0, 1) * 170
        shadow[16:76, 36:60] = (200, 60, 40, 255)
        for name, picture in (("light", light), ("ring", ring), ("shadow", shadow)):
            for key in ("#ffffff", "#808080", "magenta", "green"):
                report = common.Report("t", [])
                result, _ = imaging.remove_background(picture, key, [], False, report)
                with self.subTest(name, key=key):
                    off = np.abs(result[..., 3].astype(int) - picture[..., 3])[picture[..., 3] < 255]
                    self.assertLessEqual(int(off.max()), 4)  # fainter than that is dropped
                    seen = (result[..., 3] > 0) & (picture[..., 3] < 255)
                    np.testing.assert_array_equal(result[seen], picture[seen])
        # A background that is itself half see-through still goes.
        for key, color in (("magenta", (255, 0, 255)), ("#ffffff", WHITE)):
            tinted = np.zeros((64, 64, 4), np.uint8) + np.array((*color, 120), np.uint8)
            tinted[16:48, 16:48] = (*BLUE, 255)
            result, _ = imaging.remove_background(tinted, key, [], False, common.Report("t", []))
            self.assertEqual(int((result[..., 3] > 0).sum()), 32 * 32, key)

    def test_one_opaque_pixel_of_key_color_fails(self):
        result = np.zeros((20, 20, 4), np.uint8)
        result[5:15, 5:15] = (*BLUE, 255)
        for color, expected in ((BLUE, "pass"), (KEY, "fail")):
            result[9, 9, :3] = color
            report = common.Report("t", [])
            imaging._check_key(result, KEY, True, np.zeros((20, 20), bool), report)
            self.assertEqual({c["id"]: c["status"] for c in report.checks}["opaque_key_pixels"], expected)

    def test_scenery_on_a_named_key(self):
        """A layer that reaches three edges leaves too little key for a guess, enough for a name."""
        picture = np.zeros((64, 96, 3), np.uint8) + np.array(KEY, np.uint8)
        picture[24:] = (40, 90, 60)
        options = ("--allow-edge-touch", "--margin", "0")
        self.assertEqual(self.cut(picture, *options)[1]["code"], "BACKGROUND_NOT_FLAT")
        self.assertEqual(self.cut(picture, "--key", "green", *options)[1]["code"], "BACKGROUND_NOT_FLAT")
        status, _, out = self.cut(picture, "--key", "magenta", *options)
        self.assertEqual((status, load(out / "image.png").shape), (0, (40, 96, 4)))

    def test_refused_backgrounds(self):
        y, x = np.mgrid[0:64, 0:64]
        checker = np.where(((x // 8 + y // 8) % 2)[..., None], 204, 255).repeat(3, 2).astype(np.uint8)
        checker[20:44, 20:44] = BLUE
        gradient = np.dstack([x * 4, y * 4, np.full_like(x, 90)]).astype(np.uint8)
        for picture, code in ((checker, "FAKE_TRANSPARENCY"), (gradient, "BACKGROUND_NOT_FLAT")):
            status, result, out = self.cut(picture)
            self.assertEqual((status, result["code"], out.exists()), (1, code, False))


class KeyPlanTest(Base):
    def test_magenta_design_gets_green(self):
        status, result = run("key-plan", "--colors", "#ff00ff,#202020")
        self.assertEqual((status, result["key"], result["status"]), (0, "green", "pass"))
        self.assertIn("pure green #00FF00", result["prompt"])

    def test_image_design_and_conflict(self):
        picture, _ = compose((64, 64), [(smooth_mask((64, 64), box(16, 16, 48, 48)), (200, 30, 210))],
                             ground=WHITE)
        status, result = run("key-plan", "--image", self.save(picture))
        self.assertEqual(result["key"], "green")
        # The blurred edge of a picture already on magenta is not a magenta design.
        picture, _ = compose((64, 64), [(ndimage.gaussian_filter(smooth_mask((64, 64), box(16, 16, 48, 48)), 1), BLUE)])
        self.assertEqual(run("key-plan", "--image", self.save(picture))[1]["key"], "magenta")
        status, result = run("key-plan", "--colors", "#ff00ff,#00ff00,#0000ff")
        self.assertEqual((status, result["status"]), (0, "conflict"))
        status, result = run("key-plan", "--colors", "#202020")
        self.assertEqual(result["key"], "magenta")


class SplitTest(Base):
    def sheet(self, shapes, size=(64, 128)):
        return compose(size, [(smooth_mask(size, s, 4), BLUE) for s in shapes])[0]

    def items(self, picture, *options, rows=1, cols=2):
        return self.cut(picture, "--rows", rows, "--cols", cols, *options, layout="items")

    def test_tail_over_the_cell_line_is_not_cut(self):
        picture = self.sheet([box(10, 10, 60, 50), box(60, 28, 72, 32), box(90, 10, 120, 50)])
        status, _, out = self.items(picture)
        self.assertEqual(status, 0)
        items = json.loads((out / "report.json").read_text())["items"]
        self.assertEqual(items[0]["source_box"], [10, 10, 72, 50])
        self.assertEqual(items[1]["source_box"], [90, 10, 120, 50])

    def test_merged_cropped_and_empty_cells(self):
        merged = self.sheet([box(10, 10, 118, 40)])
        cropped = self.sheet([box(0, 10, 40, 50), box(80, 10, 120, 50)])
        empty = self.sheet([box(10, 10, 50, 50)])
        for picture, check in ((merged, "merged_cells"), (cropped, "touches_edge"), (empty, "empty_cell")):
            status, result, out = self.items(picture)
            with self.subTest(check):
                self.assertEqual((status, out.exists()), (1, False))
                self.assertEqual(self.checks(result)[check], "fail")
        status, result, _ = self.items(cropped, "--allow-edge-touch")
        self.assertEqual((status, self.checks(result)["touches_edge"]), (0, "warn"))
        status, _, out = self.items(empty, "--names", "tree,-")
        self.assertEqual(status, 0)
        self.assertEqual([p.name for p in (out / "items").iterdir()], ["tree.png"])

    def test_slight_crossing_warns(self):
        picture = self.sheet([box(14, 10, 68, 50), box(90, 10, 120, 50)])
        status, result, _ = self.items(picture)
        self.assertEqual((status, self.checks(result)["crosses_cell"]), (0, "warn"))

    def test_small_opaque_parts_stay_and_faint_ones_go(self):
        """Pixel art at its real size has two-pixel sparks; compression leaves faint dots of the same size."""
        sheet = np.zeros((24, 60, 4), np.uint8)
        sheet[8:20, 8:20] = sheet[8:20, 38:50] = (*BLUE, 255)
        sheet[3, 24:26] = (255, 240, 80, 255)     # opaque, 2 pixels
        sheet[3, 53:55] = (255, 240, 80, 60)      # faint, 2 pixels
        sheet[14:17, 53:57] = (120, 240, 80, 60)  # faint, 12 pixels
        status, result, out = self.cut(sheet, "--rows", "1", "--cols", "2", "--margin", "0", layout="items")
        self.assertEqual((status, result["checks"]), (0, []), result)
        first, second = load(out / "items/000.png"), load(out / "items/001.png")
        self.assertEqual(first.shape[:2], (17, 18))
        self.assertTrue((first[0, 16:18] == (255, 240, 80, 255)).all())
        self.assertEqual(second.shape[:2], (12, 19))
        sheet[:, 30:] = 0
        sheet[12, 45:47] = (*BLUE, 255)
        status, result, out = self.cut(sheet, "--rows", "1", "--cols", "2", layout="items")
        self.assertEqual((status, self.checks(result)), (0, {"nearly_empty_cell": "warn"}))
        self.assertTrue((out / "items/001.png").exists())
        on_key = np.zeros((24, 30, 3), np.uint8) + np.array(KEY, np.uint8)
        on_key[8:20, 8:20] = BLUE
        on_key[3:5, 24:26] = (255, 240, 80)
        status, _, out = self.cut(on_key, "--margin", "0")
        self.assertEqual((status, load(out / "image.png").shape[:2]), (0, (17, 18)))

    def test_result_too_large_for_memory(self):
        sheet = np.zeros((40, 40, 4), np.uint8)
        for cell in range(4):
            sheet[cell // 2 * 20 + 5:cell // 2 * 20 + 15, cell % 2 * 20 + 5:cell % 2 * 20 + 15] = (*BLUE, 255)
        with mock.patch.object(common, "MAX_OUTPUT_PIXELS", 4 * 150 * 150):
            for layout in ("items", "frames"):
                for option, value, code in (("--size", "100x100", None), ("--size", "151x150", "TOO_LARGE"),
                                            ("--height", "151", "TOO_LARGE")):
                    status, result, out = self.cut(sheet, "--rows", "2", "--cols", "2", option, value,
                                                   "--allow-upscale", layout=layout)
                    with self.subTest(layout=layout, option=option, value=value):
                        self.assertEqual((status, result.get("code")), (1 if code else 0, code), result)
                        self.assertEqual(out.exists(), not code)
                status, result, _ = self.cut(sheet, "--rows", "2", "--cols", "2", "--size", "151x150", layout=layout)
                self.assertEqual((status, result["code"]), (1, "TOO_LARGE"), "small figures on a large canvas")

    def test_large_sheet_and_item_data(self):
        size = 1254
        picture = np.zeros((size, size, 3), np.uint8) + KEY
        for cx, cy, h in ((313, 313, 400), (940, 313, 200), (313, 940, 300), (940, 940, 100)):
            picture[cy - h // 2:cy + h // 2, cx - 60:cx + 60] = BLUE
        status, _, out = self.cut(picture, "--rows", 2, "--cols", 2, "--names", "a,b,c,d", "--height", 100,
                                  layout="items")
        self.assertEqual(status, 0)
        data = json.loads((out / "items.json").read_text())["items"]
        heights = [load(out / item["file"]).shape[0] for item in data]
        self.assertEqual(heights, [104, 54, 79, 29])  # one scale for the sheet, margin 2
        first = load(out / "items/a.png")
        self.assertEqual(data[0]["anchor"], [first.shape[1] // 2, first.shape[0] - 2])
        self.assertEqual(data[0]["footprint"]["size"][0], 30)
        status, _, out = self.cut(picture, "--rows", 2, "--cols", 2, "--size", "64x64", "--scale-each",
                                  layout="items")
        self.assertEqual(status, 0)
        for path in (out / "items").iterdir():
            image = load(path)
            self.assertEqual(image.shape[:2], (64, 64))
            self.assertEqual(max(int(image[..., 3].any(axis).sum()) for axis in (0, 1)), 60)

    def test_scale_rules(self):
        picture = self.sheet([box(10, 10, 50, 50)], (64, 64))
        for options, code in ((("--height", 80), "UPSCALE"),
                              (("--height", 27, "--sampling", "nearest"), "NOT_INTEGER_SCALE")):
            status, result, out = self.cut(picture, *options)
            self.assertEqual((status, result["code"], out.exists()), (1, code, False))
        for options in (("--height", 80, "--allow-upscale"), ("--height", 20, "--sampling", "nearest")):
            self.assertEqual(self.cut(picture, *options)[0], 0)


def walker(angle=None, lift=0, drop=0, squat=0, cell=200):
    """One frame cell: a body that stands still unless asked, with an optional long sword."""
    size = (cell, cell)
    dy = drop - lift
    layers = [(circle(90, 52 + dy + squat, 20), SKIN), (box(70, 72 + dy + squat, 110, 130 + dy), BLUE),
              (box(72, 130 + dy, 84, 170 + dy), DARK_LINE), (box(96, 130 + dy, 108, 170 + dy), DARK_LINE),
              (box(94, 84 + dy, 104, 96 + dy), WHITE)]
    if angle is not None:
        rad = np.radians(angle)
        ux, uy = np.cos(rad), np.sin(rad)

        def sword(x, y):
            along = (x - 100) * ux + (y - 100 - dy) * uy
            return (along >= 0) & (along <= 80) & (np.abs((x - 100) * uy - (y - 100 - dy) * ux) <= 4)
        layers.append((sword, (200, 205, 215)))
    return compose(size, [(smooth_mask(size, shape, 4), color) for shape, color in layers])[0]


class FramesTest(Base):
    def frames(self, cells, *options):
        status, result, out = self.cut(np.hstack(cells), "--rows", 1, "--cols", len(cells), *options,
                                       layout="frames")
        report = json.loads((out / "report.json").read_text()) if out.exists() else {}
        images = [load(p) for p in sorted((out / "frames").glob("*.png"))] if out.exists() else []
        return status, result, report, images

    def test_still_body_stays_still_while_the_sword_turns(self):
        cells = [walker(a) for a in (-80, -40, 0, 50)]
        status, _, report, images = self.frames(cells, "--height", 80)
        self.assertEqual(status, 0)
        self.assertEqual([f["shift"] for f in report["frames"]], [[0, 0]] * 4)
        self.assertEqual(len({image.shape for image in images}), 1)
        # The left half of the body, out of the sword's way, is pixel-identical in every frame.
        anchor_x, ground = report["anchor"]
        body = [image[ground - 70:ground, anchor_x - 11:anchor_x - 1] for image in images]
        for other in body[1:]:
            np.testing.assert_array_equal(body[0], other)
        self.assertTrue((body[0][..., 3] > 0).any())

    def test_drawn_drift_is_removed_by_whole_pixels(self):
        cells = [walker(), np.roll(walker(), 17, axis=1), np.roll(np.roll(walker(), -12, axis=1), 9, axis=0)]
        status, _, report, images = self.frames(cells)
        self.assertEqual(status, 0)
        self.assertEqual([f["shift"] for f in report["frames"]], [[0, 0], [-17, 0], [12, -9]])
        for other in images[1:]:
            np.testing.assert_array_equal(images[0], other)

    def test_jump_height_survives_lock_x(self):
        cells = [walker(), walker(lift=30), walker()]
        status, result, report, _ = self.frames(cells, "--lock", "x")
        self.assertEqual([f["shift"] for f in report["frames"]], [[0, 0]] * 3)
        self.assertEqual(report["frames"][1]["source_box"][3], report["frames"][0]["source_box"][3] - 30)
        self.assertNotIn("vertical_motion_removed", self.checks(result))
        heights = [load_box[..., 3].any(1).nonzero()[0].max() for load_box in self.frames(cells, "--lock", "x")[3]]
        self.assertEqual(heights[0] - heights[1], 30)
        status, result, report, _ = self.frames(cells)
        self.assertEqual(self.checks(result)["vertical_motion_removed"], "warn")
        self.assertEqual(report["frames"][1]["shift"], [0, 30])
        status, _, report, _ = self.frames(cells, "--lock", "none")
        self.assertEqual([f["shift"] for f in report["frames"]], [[0, 0]] * 3)

    def test_crouch_is_not_enlarged(self):
        cells = [walker(), walker(squat=30), walker()]
        status, result, report, images = self.frames(cells, "--height", 100, "--rest-frame", 0)
        self.assertEqual(status, 0)
        self.assertEqual(self.checks(result)["height_varies"], "warn")
        heights = [int(image[..., 3].any(1).sum()) for image in images]
        self.assertEqual(heights[0], 100)
        self.assertLess(heights[1], 82)
        self.assertAlmostEqual(report["scale"], 100 / 138, places=3)

    def test_fixed_canvas(self):
        status, _, report, images = self.frames([walker(a) for a in (-60, 0)], "--size", "96x96")
        self.assertEqual(status, 0)
        self.assertEqual({image.shape[:2] for image in images}, {(96, 96)})
        self.assertEqual(report["anchor"][1], 94)


def small_sprite(seed):
    """32x40 pixel art of 12 colors on the key."""
    rng = np.random.default_rng(seed)
    palette = rng.integers(20, 235, (12, 3))
    palette[:, 1] = np.maximum(palette[:, 1], palette[:, 0])  # no pinks, not even where two colors blend
    index = rng.integers(0, 12, (40, 32))
    index = np.array([ndimage.gaussian_filter((index == k).astype(float), 1.2) for k in range(12)]).argmax(0)
    sprite = palette[index].astype(np.uint8)
    y, x = np.mgrid[0:40, 0:32]
    sprite[((x - 16) / 12) ** 2 + ((y - 20) / 17) ** 2 > 1] = KEY
    return sprite


def enlarge(sprite, factor, seed=1, noise=3):
    height, width = sprite.shape[:2]
    big_h, big_w = round(height * factor), round(width * factor)
    rows = np.minimum((np.arange(big_h) + 0.5) / factor, height - 1e-6).astype(int)
    cols = np.minimum((np.arange(big_w) + 0.5) / factor, width - 1e-6).astype(int)
    big = sprite[rows][:, cols] + np.random.default_rng(seed).normal(0, noise, (big_h, big_w, 3))
    return np.clip(np.rint(big), 0, 255).astype(np.uint8)


def smooth_character():
    """A softly shaded figure on the key, slightly blurred and noisy."""
    y, x = np.mgrid[0:512, 0:512]
    inside = ((x - 256) / 150) ** 2 + ((y - 256) / 200) ** 2 < 1
    shade = np.stack([200 - y / 5, 150 - x / 8, 90 + y / 10], -1)
    image = np.where(inside[..., None], shade, np.array(KEY, float))
    image = ndimage.gaussian_filter(image, (1, 1, 0)) + np.random.default_rng(2).normal(0, 3, image.shape)
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


class PixelizeTest(Base):
    def jpeg(self, picture, quality=90):
        self.count += 1
        path = self.tmp / f"in{self.count}.jpg"
        Image.fromarray(picture).save(path, quality=quality)
        return path

    def pixelize(self, path, *options):
        return self.run_to("pixelize", "--input", path, *options)

    def test_grid_is_read_exactly(self):
        for seed in range(3):
            sprite = small_sprite(seed)
            status, result, out = self.pixelize(self.jpeg(enlarge(sprite, 9.7)))
            with self.subTest(seed=seed):
                self.assertEqual(status, 0, result)
                image = load(out / "sprite.png")
                self.assertEqual(image.shape[:2], (40, 32))
                truth = (sprite != KEY).any(-1)
                np.testing.assert_array_equal(image[..., 3] > 0, truth)
                gap = np.linalg.norm(imaging.oklab(image[..., :3]) - imaging.oklab(sprite), axis=-1)
                self.assertGreaterEqual(float((gap[truth] <= 0.03).mean()), 0.99)
                self.assertLessEqual(set(np.unique(image[..., 3])), {0, 255})
                palette = json.loads((out / "palette.json").read_text())["colors"]
                self.assertLessEqual(len(palette), 32)
                self.assertEqual(load(out / "preview.png").shape[:2], (480, 384))

    def test_large_cells(self):
        """With 16 pixels or more to a cell, noise in the empty background once pulled the lines around."""
        for factor in (16, 23.5, 40):
            sprite = small_sprite(1)
            status, result, out = self.pixelize(self.save(enlarge(sprite, factor)))
            with self.subTest(factor=factor):
                self.assertEqual(status, 0, result)
                image = load(out / "sprite.png")
                self.assertEqual(image.shape[:2], (40, 32))
                np.testing.assert_array_equal(image[..., 3] > 0, (sprite != KEY).any(-1))

    def test_grid_that_bends_is_read_cell_by_cell(self):
        """Generated pixel art keeps the cell size but shifts its lines; here by 0.4 cells across the picture."""
        rng = np.random.default_rng(5)
        table = np.array([(30, 24, 36), (240, 226, 190), (20, 140, 120), (240, 130, 20), (110, 70, 40)], np.uint8)
        cells = np.zeros((40, 32), int) - 1
        cells[4:36, 4:28] = rng.integers(0, 5, (32, 24))
        def edges(count, phase):
            return np.rint(19.4 * np.arange(count + 1) + 4 * np.sin(np.arange(count + 1) / 5 + phase)).astype(int) + 10
        picture = np.zeros((820, 660, 3), np.uint8) + np.array(KEY, np.uint8)
        for y in range(40):
            for x in range(32):
                if cells[y, x] >= 0:
                    xs, ys = edges(32, y / 12), edges(40, x / 12)
                    picture[ys[y]:ys[y + 1], xs[x]:xs[x + 1]] = table[cells[y, x]]
        status, result, out = self.run_to("pixelize", "--input", self.save(picture))
        self.assertEqual(status, 0, result)
        sprite = load(out / "sprite.png")
        rows, cols = np.nonzero(sprite[..., 3])
        shown = sprite[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
        self.assertEqual(shown.shape[:2], (32, 24))
        right = (np.abs(shown[..., :3].astype(int) - table[cells[4:36, 4:28]]).max(-1) <= 6).mean()
        self.assertGreater(right, 0.97)

    def test_parts_drawn_a_third_of_a_cell_apart(self):
        table = np.array([(30, 24, 36), (240, 226, 190), (20, 140, 120), (240, 130, 20)], np.uint8)
        parts = [table[np.random.default_rng(seed).integers(0, 4, (12, 20))] for seed in (1, 2)]
        for cell, shift in ((20, 4), (20, 7), (13, 4), (13, 5)):
            picture = np.zeros((30 * cell, 28 * cell, 3), np.uint8) + np.array(KEY, np.uint8)
            for number, (part, moved) in enumerate(zip(parts, (0, shift))):
                top = (3 + number * 12) * cell
                picture[top:top + 12 * cell, 3 * cell + moved:23 * cell + moved] = \
                    np.kron(part, np.ones((cell, cell, 1), np.uint8))
            status, result, out = self.run_to("pixelize", "--input", self.save(picture))
            with self.subTest(cell=cell, shift=shift):
                self.assertEqual(status, 0, result)
                sprite = load(out / "sprite.png")
                for number, part in enumerate(parts):
                    block = sprite[3 + number * 12:15 + number * 12, 3:23, :3].astype(int)
                    self.assertEqual(block.shape, part.shape)
                    self.assertTrue((np.abs(block - part) <= 6).all())
                grid = json.loads((out / "report.json").read_text(encoding="utf-8"))["grid"]
                self.assertGreater(grid["inner_agreement"], 0.99)  # the lines follow both parts

    def test_large_shapes_are_not_cells(self):
        """Sharp lines are strong at every multiple of their frequency; a large shape only at its own."""
        def spectrum(*peaks):
            result = np.zeros(imaging.SPECTRUM_BINS // 2 + 1)
            for cell, strength in peaks:
                result[round(imaging.SPECTRUM_BINS / cell)] = strength
            return result
        cases = {"lines of 36": (36, (36, .9), (18, .95), (12, .9), (9, 1)), "lines of 27": (27, (27, .9), (13.5, .95), (9, 1)),
                 "shape of 36": (9, (36, .9), (9, 1)), "shape of 27": (9, (27, .9), (9, 1))}
        for name, (cell, *peaks) in cases.items():
            with self.subTest(name):
                self.assertAlmostEqual(imaging.find_cell(spectrum(*peaks)), cell, delta=0.1)

    def test_black_shape_on_transparency(self):
        """The outline meets nothing: its edge must still count as a line."""
        shape = np.zeros((26, 22), bool)
        shape[3:23, 3:19] = np.random.default_rng(4).random((20, 16)) < 0.7
        big = np.kron(shape, np.ones((14, 14), bool))
        picture = np.dstack([np.zeros((*big.shape, 3), np.uint8), np.where(big, 255, 0).astype(np.uint8)])
        status, result, out = self.run_to("pixelize", "--input", self.save(picture))
        self.assertEqual(status, 0, result)
        np.testing.assert_array_equal(load(out / "sprite.png")[..., 3] > 0, shape)

    def test_pixel_sheet_becomes_frames(self):
        """The documented order for pixel art motion: read the whole sheet, then cut it at scale 1."""
        poses = [small_sprite(6) for _ in range(4)]
        for number, pose in enumerate(poses):
            pose[8:11, 12 + number:15 + number] = (250, 250, 60)  # only this moves
        sheet = np.vstack([np.hstack(poses[:2]), np.hstack(poses[2:])])
        status, result, out = self.run_to("pixelize", "--input", self.save(enlarge(sheet, 9.7)))
        self.assertEqual(status, 0, result)
        status, result, cut = self.run_to("cut", "--input", out / "sprite.png", "--layout", "frames",
                                          "--rows", "2", "--cols", "2")
        self.assertEqual(status, 0, result)
        frames = [load(path) for path in sorted((cut / "frames").iterdir())]
        self.assertEqual((len(frames), len({f.shape for f in frames})), (4, 1))
        for number, frame in enumerate(frames[1:], 1):
            changed = (frame != frames[0]).any(-1)
            self.assertTrue(0 < changed.sum() <= 3 * 2 * number, changed.sum())

    def test_both_axes_vote_for_the_cell(self):
        """Rows drawn in pairs look like cells twice as tall; the columns say otherwise."""
        cells = small_sprite(3)[::2].repeat(2, axis=0)
        status, result, out = self.run_to("pixelize", "--input", self.save(np.kron(cells, np.ones((16, 16, 1), np.uint8))))
        self.assertEqual(status, 0, result)
        self.assertEqual(load(out / "sprite.png").shape[:2], cells.shape[:2])

    def test_cells_with_two_colors_are_counted(self):
        cells = np.random.default_rng(2).integers(0, 2, (24, 24))
        picture = np.kron(np.where(cells[..., None] > 0, 230, 40), np.ones((16, 16, 1))).repeat(3, 2).astype(np.uint8)
        picture = np.pad(picture, ((32, 32), (32, 32), (0, 0)))
        ground = np.pad(np.zeros((384, 384), bool), 32, constant_values=True)
        picture[ground] = KEY
        for i in range(12):  # twelve of 576 cells are half one color, half the other
            y, x = 32 + 16 * (2 * i), 32 + 16 * (2 * i)
            picture[y:y + 16, x:x + 8], picture[y:y + 16, x + 8:x + 16] = (200, 60, 60), (60, 160, 60)
        status, result, _ = self.run_to("pixelize", "--input", self.save(picture))
        self.assertEqual((status, self.checks(result).get("unclear_cells")), (0, "warn"), result)

    def test_smooth_art_has_no_grid(self):
        smooth = smooth_character()
        low = np.clip(np.stack([128 + 90 * np.sin(np.mgrid[0:512, 0:512][1] / 60 + i) for i in range(3)], -1),
                      0, 255).astype(np.uint8)
        cases = {"png": (self.save(smooth), ()), "jpeg": (self.jpeg(smooth), ()),
                 "jpeg blocks": (self.jpeg(low, 40), ("--key", "none"))}
        for name, (path, options) in cases.items():
            status, result, out = self.pixelize(path, *options)
            with self.subTest(name):
                self.assertEqual((status, result.get("code"), out.exists()), (1, "NO_GRID", False), result)
                self.assertIn("--height", result["message"])

    def test_shaded_cells_are_not_pixels(self):
        """Clear cell lines, but every cell is a color ramp: one color per cell would lose the drawing."""
        flat = enlarge(small_sprite(1), 16, noise=0)
        width = flat.shape[1]
        ramp = ((np.arange(width) % 16 - 8) * 7)[None, :, None] * (flat != KEY).any(-1)[..., None]
        status, result, out = self.pixelize(self.save(flat))
        self.assertEqual(status, 0, result)
        status, result, out = self.pixelize(self.save(np.clip(flat + ramp, 0, 255)))
        self.assertEqual((status, result["code"], out.exists()), (1, "NO_GRID", False), result)
        self.assertIn("not flat", result["message"])

    def test_uneven_and_tiny_cells(self):
        sprite = small_sprite(3)
        stretched = np.asarray(Image.fromarray(enlarge(sprite, 10, noise=0)).resize((320, 428), Image.NEAREST))
        status, result, _ = self.pixelize(self.save(stretched))
        self.assertEqual((status, self.checks(result)["cells_not_square"]), (0, "warn"), result)
        status, result, _ = self.pixelize(self.save(enlarge(sprite, 5, noise=0)))
        self.assertEqual((status, result["code"]), (1, "CELL_TOO_SMALL"), result)

    def test_redraw_takes_the_most_common_color_of_a_cell(self):
        # The color border crosses the fifth cell 7 to 3.
        picture, _ = compose((200, 120), [(smooth_mask((200, 120), box(20, 20, 100, 180), 2), BLUE),
                                          (smooth_mask((200, 120), box(20, 20, 100, 67), 2), SKIN)])
        status, _, out = self.pixelize(self.save(picture), "--height", 16, "--colors", 4)
        image = load(out / "sprite.png")
        self.assertEqual([tuple(c[:3]) for c in image[3:6, 4]], [SKIN, SKIN, BLUE])

    def test_redraw_at_a_height(self):
        picture, _ = compose((200, 120), [(smooth_mask((200, 120), box(20, 20, 100, 180), 2), BLUE),
                                          (smooth_mask((200, 120), box(20, 20, 100, 60), 2), SKIN)])
        status, result, out = self.pixelize(self.save(picture), "--height", 16, "--colors", 4)
        self.assertEqual(status, 0, result)
        image = load(out / "sprite.png")
        self.assertEqual(image.shape[:2], (16, 8))
        # The most common color of each cell wins: no blends at the border between the two.
        self.assertEqual({tuple(c) for c in image.reshape(-1, 4)}, {(*SKIN, 255), (*BLUE, 255)})
        given = self.tmp / "p.json"
        given.write_text('{"colors": ["#000000", "#ffffff"]}')
        status, _, out = self.pixelize(self.save(picture), "--height", 16, "--palette", given)
        self.assertEqual({tuple(c[:3]) for c in load(out / "sprite.png").reshape(-1, 4)},
                         {(0, 0, 0), (255, 255, 255)})


class PaletteTest(Base):
    def loop(self, seed=0):
        rng = np.random.default_rng(seed)
        base = rng.integers(30, 225, (64, 64, 3)).astype(float)
        base = np.stack([ndimage.gaussian_filter(base[..., i], 5) for i in range(3)], -1)
        base = (base - base.min()) / (base.max() - base.min()) * 200 + 20
        folder = self.tmp / f"loop{seed}"
        for i in range(8):
            frame = np.clip(np.rint(base + rng.normal(0, 2, base.shape)), 0, 255).astype(np.uint8)
            self.save(np.dstack([frame, np.full((64, 64), 255)]), f"loop{seed}/{i:03d}.png")
        return folder

    def changes(self, out):
        frames = [load(p) for p in sorted((out / "images").glob("*.png"))]
        return np.mean([(frames[i] != frames[(i + 1) % 8]).any(-1).mean() for i in range(8)])

    def test_same_input_same_output_and_steady_sequence(self):
        folder = self.loop()
        results = [self.run_to("palette", "--input", folder, "--colors", 24) for _ in range(2)]
        for status, _, _ in results:
            self.assertEqual(status, 0)
        for name in ("images/000.png", "images/007.png"):
            np.testing.assert_array_equal(load(results[0][2] / name), load(results[1][2] / name))
        status, _, kept = self.run_to("palette", "--input", folder, "--colors", 24, "--sequence", "cycle")
        self.assertEqual(status, 0)
        self.assertLessEqual(self.changes(kept), 0.5 * self.changes(results[0][2]))
        # The last frame leads into the first one.
        first, last = load(kept / "images/000.png"), load(kept / "images/007.png")
        _, _, once = self.run_to("palette", "--input", folder, "--colors", 24, "--sequence", "once")
        self.assertLess((first != last).mean(), (load(once / "images/000.png") != load(once / "images/007.png")).mean())

    def test_palette_files_reserve_and_bounds(self):
        folder = self.loop(1)
        status, result, out = self.run_to("palette", "--input", folder, "--colors", 8, "--reserve", "#ff0000")
        self.assertEqual(status, 0)
        colors = json.loads((out / "palette.json").read_text())["colors"]
        self.assertIn("#ff0000", colors)
        self.assertLessEqual(len(colors), 8)
        self.assertEqual((out / "palette.hex").read_text().split(), [c[1:] for c in colors])
        used = {tuple(c) for c in load(out / "images/003.png")[..., :3].reshape(-1, 3)}
        self.assertLessEqual(used, {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in colors})
        status, _, again = self.run_to("palette", "--input", folder, "--palette", out / "palette.json")
        np.testing.assert_array_equal(load(again / "images/003.png"), load(out / "images/003.png"))

    def test_reserved_color_stays_put_while_the_rest_is_fitted(self):
        # A fixed reserved gray holds only the dark group; if it drifted, the middle group would change sides.
        picture = np.zeros((10, 22, 4), np.uint8) + 255
        picture[:, :20, :3], picture[:, 20, :3], picture[:, 21, :3] = 40, 130, 220
        status, _, out = self.run_to("palette", "--input", self.save(picture), "--colors", 2, "--reserve", "#646464")
        self.assertEqual(status, 0)
        self.assertEqual(json.loads((out / "palette.json").read_text())["colors"], ["#646464", "#dcdcdc"])

    def test_faint_pixels_claim_no_palette_color(self):
        picture = np.zeros((32, 32, 4), np.uint8)
        picture[8:24, 8:24] = (*BLUE, 255)
        picture[8:16, 8:24] = (*SKIN, 255)
        for i, color in enumerate(((0, 255, 255), (255, 0, 0), (0, 255, 0), (0, 0, 0), (255, 255, 0))):
            picture[2, 4 + i] = (*color, 8)
        status, _, out = self.run_to("palette", "--input", self.save(picture), "--colors", 2)
        self.assertEqual(status, 0)
        self.assertEqual(json.loads((out / "palette.json").read_text())["colors"], ["#2850c8", "#f0c8aa"])

    def test_noisy_blurred_outline_keeps_its_hue(self):
        picture, truth = outlined_disc(3)
        noisy = ndimage.gaussian_filter(picture.astype(float), (0.7, 0.7, 0))
        noisy = np.clip(np.rint(noisy + np.random.default_rng(5).normal(0, 3, noisy.shape)), 0, 255).astype(np.uint8)
        status, result, out = self.cut(noisy, "--margin", "0")
        self.assertEqual(status, 0, result)
        image = load(out / "image.png").astype(int)
        inside = ndimage.binary_erosion(image[..., 3] > 0, iterations=4)
        rim = (image[..., 3] > 64) & ~inside
        self.assertLess(float(np.percentile(image[..., 1][rim] - np.maximum(image[..., 0], image[..., 2])[rim], 99)),
                        25)
        self.assertEqual(int(((image[..., 3] >= 250) & (imaging.distance_to(image[..., :3], KEY) <= 48)).sum()), 0)

    def test_many_colors_and_alpha(self):
        y, x = np.mgrid[0:256, 0:256]
        picture = np.dstack([x, y, (x * 7 + y * 3) % 256, np.where(x < 10, 0, 200)]).astype(np.uint8)
        status, _, out = self.run_to("palette", "--input", self.save(picture, "a.png"), "--colors", 16)
        self.assertEqual(status, 0)
        image = load(out / "images/a.png")
        np.testing.assert_array_equal(image[..., 3], picture[..., 3])
        self.assertLessEqual(len({tuple(c) for c in image[..., :3][image[..., 3] > 0]}), 16)


def dot(x, size=(32, 32), legs=0):
    frame = np.zeros((*size, 4), np.uint8)
    frame[8:24, x:x + 8] = (*BLUE, 255)
    frame[24:28, x + legs:x + legs + 3] = (*SKIN, 255)
    return frame


class ClipsTest(Base):
    def clips(self, frames, clips, tick_hz=60):
        self.count += 1
        name = f"frames{self.count}"
        folder = self.tmp / name
        for i, frame in enumerate(frames):
            self.save(frame, f"{name}/{i:03d}.png")
        spec = self.tmp / f"spec-{name}.json"
        spec.write_text(json.dumps({"tick_hz": tick_hz, "anchor": [16, 28], "clips": clips}))
        return self.run_to("clips", "--frames", folder, "--spec", spec)

    def test_timing_tags_and_files(self):
        frames = [dot(4 + i * 3, legs=i % 3) for i in range(4)]
        status, result, out = self.clips(frames, {
            "long": {"frames": [0, 1, 2, 3] * 25, "ticks": 7, "loop": "once"},
            "back": {"frames": [0, 1, 2], "ticks": [30, 4, 12], "loop": "pingpong",
                     "events": [{"at": 0, "name": "tell"}, {"at": 1, "name": "hit"}]}})
        self.assertEqual(status, 0, result)
        data = json.loads((out / "clips.json").read_text())["clips"]
        total = 0
        for i, duration in enumerate(data["long"]["ms"]):
            total += duration
            self.assertLessEqual(abs(total - (i + 1) * 7 * 1000 / 60), 0.5)
        self.assertEqual(data["back"]["events"][1], {"at": 1, "name": "hit", "tick": 30, "ms": 500})
        sheet = json.loads((out / "sheet.json").read_text())
        self.assertEqual(sheet["meta"]["frameTags"],
                         [{"name": "long", "from": 0, "to": 99, "direction": "forward"},
                          {"name": "back", "from": 100, "to": 102, "direction": "pingpong"}])
        self.assertEqual(len(sheet["frames"]), 103)
        entry = sheet["frames"][101]
        self.assertEqual(set(entry), {"filename", "frame", "rotated", "trimmed", "spriteSourceSize",
                                      "sourceSize", "duration"})
        picture = load(out / "sheet.png")
        area = entry["frame"]
        np.testing.assert_array_equal(picture[area["y"]:area["y"] + 32, area["x"]:area["x"] + 32], frames[1])
        with Image.open(out / "preview-back.webp") as preview:
            self.assertEqual(preview.n_frames, 4)

    def test_each_warning_once(self):
        def one(check, frames, clip):
            status, result, _ = self.clips(frames, {"a": clip})
            found = [c["id"] for c in result["checks"]]
            with self.subTest(check):
                self.assertEqual(status, 0)
                self.assertEqual(found, [check])

        moving = [dot(4 + i * 3, legs=i) for i in range(4)]
        step = {"ticks": 6, "loop": "once"}
        one("near_duplicate", [moving[0], moving[0], moving[2]], {"frames": [0, 1, 2], **step})
        one("gait_repeats", [dot(8), dot(14), dot(8), dot(14)], {"frames": [0, 1, 2, 3], "gait": True, **step})
        one("loop_seam", [dot(2), dot(3), dot(4), dot(5)], {"frames": [0, 1, 2, 3], "ticks": 6, "loop": "cycle"})
        attack = {"frames": [0, 1], "ticks": [27, 5], "loop": "once", "role": "enemy",
                  "events": [{"at": 0, "name": "tell"}, {"at": 1, "name": "hit"}]}
        one("short_tell", moving[:2], attack)
        one("touches_edge", [dot(0), dot(8)], {"frames": [0, 1], **step})

    def test_gait_is_left_to_the_eye_with_a_comparison_picture(self):
        """The other leg in front gives the same silhouette, so a match is no finding; the pairs are shown."""
        near, far = dot(8), dot(8)
        far[20:28, 8:14, :3] = 90
        status, result, out = self.clips([near, dot(14), far, dot(15)],
                                         {"walk": {"frames": [0, 1, 2, 3], "gait": True, "ticks": 6, "loop": "once"}})
        self.assertEqual(status, 0)
        self.assertNotIn("gait_repeats", [c["id"] for c in result["checks"]])
        self.assertTrue(any("gait-walk.png" in text for text in result["not_proven"]))
        with Image.open(out / "gait-walk.png") as picture:
            self.assertGreater(picture.width, 32 * 2 * 4)

    def test_failures_publish_nothing(self):
        for frames, clip, check in (([dot(4), dot(8, (32, 40))], [0, 1], "canvas_size"),
                                    ([dot(4), dot(8)], [0, 5], "frame_numbers")):
            status, result, out = self.clips(frames, {"a": {"frames": clip, "ticks": 6, "loop": "once"}})
            self.assertEqual((status, self.checks(result)[check], out.exists()), (1, "fail", False))
        status, result, out = self.clips([dot(4)], {"Bad Name": {"frames": [0], "ticks": 6, "loop": "once"}})
        self.assertEqual((status, result["code"], out.exists()), (1, "BAD_NAME", False))
        status, result, out = self.clips([dot(4)], {"a": {"frames": [0], "ticks": 0, "loop": "once"}})
        self.assertEqual((status, result["code"]), (1, "BAD_SPEC"))

    def test_values_that_would_break_the_preview(self):
        one = {"frames": [0], "ticks": 6, "loop": "once"}
        self.assertEqual(self.clips([dot(4)], {"a": {**one, "ticks": 600}}, tick_hz=1)[0], 0)
        for clip, hz, code in (({**one, "ticks": 601}, 1, "BAD_SPEC"), ({**one, "ticks": 10**12}, 60, "BAD_SPEC"),
                               ({**one, "events": [{"at": 0, "name": "\ud800"}]}, 60, "BAD_JSON")):
            status, result, out = self.clips([dot(4)], {"a": clip}, tick_hz=hz)
            self.assertEqual((status, result["code"], out.exists()), (1, code, False), result)
        folder = self.save(dot(4), "anchored/0.png").parent
        spec = self.tmp / "anchor.json"
        spec.write_text(json.dumps({"tick_hz": 60, "anchor": [0, 10**12], "clips": {"a": one}}))
        self.assertEqual(self.run_to("clips", "--frames", folder, "--spec", spec)[1]["code"], "BAD_SPEC")
        self.assertEqual(self.clips([dot(4, (4, 16384))], {"a": one})[1]["code"], "TOO_LARGE")
        with mock.patch.object(common, "MAX_PIXELS", 32 * 32):
            self.assertEqual(self.clips([dot(4)], {"a": one})[0], 0)
            with mock.patch.object(common, "load_image", wraps=common.load_image) as reading:
                status, result, _ = self.clips([dot(4), dot(8), dot(12)], {"a": {**one, "frames": [0, 1, 2]}})
        self.assertEqual((status, result["code"], reading.call_count), (1, "TOO_LARGE", 2))


def png16(path, width, height):
    """A 16-bit color PNG, which Pillow can open but not write."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = (b"\0" + b"\x12\x34" * 3 * width) * height
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 16, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class CommonTest(Base):
    def refused(self, path, code):
        status, result, out = self.run_to("cut", "--input", path, "--layout", "still", "--key", "none")
        self.assertEqual((status, result["code"], out.exists()), (1, code, False), result)

    def test_pictures_over_the_pixel_limit(self):
        for size in ((8000, 5001), (10000, 8001)):  # over the limit, and over the double where Pillow itself stops
            path = self.tmp / f"{size[0]}.png"
            Image.new("1", size).save(path)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                self.refused(path, "TOO_LARGE")

    def test_sixteen_bit_pictures(self):
        gray, color = self.tmp / "gray.png", self.tmp / "color.png"
        Image.fromarray(np.full((8, 8), 5000, np.uint16)).save(gray)
        png16(color, 8, 8)
        self.refused(gray, "BIT_DEPTH")
        self.refused(color, "BIT_DEPTH")

    def test_camera_rotation_is_applied(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # shown turned a quarter clockwise: the top row becomes the right column
        picture = np.zeros((10, 20, 3), np.uint8)
        picture[0] = 255
        path = self.tmp / "turned.png"
        Image.fromarray(picture).save(path, exif=exif)
        status, _, out = self.run_to("cut", "--input", path, "--layout", "still", "--key", "none", "--margin", "0")
        image = load(out / "image.png")
        self.assertEqual((status, image.shape[:2]), (0, (20, 10)))
        self.assertTrue((image[:, 9, :3] == 255).all() and (image[:, :9, :3] == 0).all())

    def test_damaged_files(self):
        exif = Image.Exif()
        exif[0x0112] = 6
        exif[0x010E] = "text"
        good = self.tmp / "good.jpg"
        Image.new("RGB", (8, 8)).save(good, exif=exif)
        data = good.read_bytes()
        at = data.index(b"MM\0*") + 4
        for number, broken in enumerate((data[:at] + b"\xff" * 4 + data[at + 4:],  # EXIF that points nowhere
                                         data[:at + 5] + b"\xff" * 30 + data[at + 35:], data[:40], b"")):
            path = self.tmp / f"broken{number}.jpg"
            path.write_bytes(broken)
            status, result, _ = self.run_to("cut", "--input", path, "--layout", "still", "--key", "none")
            self.assertIn(result.get("code"), (None, "BAD_IMAGE"), result)  # Pillow may ignore damaged EXIF
        for error in (struct.error("x"), TypeError("x"), KeyError("x"), zlib.error("x")):
            with mock.patch.object(common.ImageOps, "exif_transpose", side_effect=error):
                self.refused(good, "BAD_IMAGE")

    def test_output_folder_that_cannot_be_made(self):
        source = self.save(outlined_disc(2)[0])
        before = sorted(p.name for p in self.tmp.iterdir())
        for out in (source / "below", self.tmp / ("n" * 300), self.tmp / "new" / ("n" * 300),
                    self.tmp / "new" / "deep" / ("n" * 300) / "out"):
            status, result = run("cut", "--input", source, "--layout", "still", "--out", out)
            self.assertEqual((status, result["code"]), (1, "BAD_OUTPUT"), result)
            self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), before)

    def test_failed_run_leaves_no_new_folders(self):
        source = self.save(np.zeros((8, 8, 4), np.uint8) + np.uint8(255))
        (self.tmp / "old").mkdir()
        for out in ("old/a/b", "new/a/b"):
            status, result = run("cut", "--input", source, "--layout", "still", "--key", "auto", "--rows", "1",
                                 "--out", self.tmp / out)
            self.assertEqual(status, 1, result)
        report = common.Report("t", [])
        report.add("x", "fail")
        for out in ("old/a/b", "new/a/b"):
            with self.assertRaises(common.ArtError), common.publish(self.tmp / out, report):
                pass
        self.assertEqual(list((self.tmp / "old").iterdir()), [])
        self.assertFalse((self.tmp / "new").exists())
        with common.publish(self.tmp / "new/a/b"):
            pass
        self.assertTrue((self.tmp / "new/a/b").is_dir())

    def test_faults_still_print_one_json_line(self):
        for error, code in ((PermissionError(13, "denied", "x.png"), "FILE_ERROR"), (KeyError("x"), "INTERNAL_ERROR")):
            with mock.patch.object(common, "load_image", side_effect=error):
                status, result, _ = self.cut(outlined_disc(2)[0])
            self.assertEqual((status, result["status"], result["code"]), (1, "error", code))

    def test_existing_folder_is_refused_and_usage_exits_2(self):
        picture, _ = outlined_disc(2)
        out = self.tmp / "taken"
        out.mkdir()
        (out / "keep.txt").write_text("x")
        status, result = run("cut", "--input", self.save(picture), "--layout", "still", "--out", out)
        self.assertEqual((status, result["code"]), (1, "OUTPUT_EXISTS"))
        self.assertEqual([p.name for p in out.iterdir()], ["keep.txt"])
        self.assertEqual(run("cut", "--layout", "still")[0], 2)
        before = sorted(p.name for p in self.tmp.iterdir())
        status, result = run("cut", "--input", self.tmp / "none.png", "--layout", "still", "--out", self.tmp / "o")
        self.assertEqual((status, result["code"]), (1, "NOT_FOUND"))
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
