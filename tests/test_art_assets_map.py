"""art-assets의 wrap, tiles, map, parallax 오프라인 테스트.

자료는 코드로 만들고 임시 폴더에서만 쓴다.
ART_ASSETS_SCRIPTS 환경 변수로 검사할 스크립트 폴더를 바꿀 수 있다.
"""
import contextlib
import io
import itertools
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(os.environ.get("ART_ASSETS_SCRIPTS") or ROOT / "skills/art-assets/scripts").resolve()

try:
    import numpy as np
    from PIL import Image
    import scipy  # noqa: F401
except ImportError as exc:
    MISSING = f"missing Python package: {exc.name}"
else:
    MISSING = ""
    sys.dont_write_bytecode = True  # 설치 시 복사되는 스킬 폴더에 캐시를 남기지 않는다
    sys.path.insert(0, str(SCRIPTS))
    import art_assets
    import mapping


def run(*argv):
    """명령을 실행해 (종료 코드, 표준 출력 JSON)을 돌려준다."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = art_assets.main([str(a) for a in argv])
        except SystemExit as exc:
            return exc.code, None
    return code, json.loads(out.getvalue())


def noise_texture(width, height, base=(110, 140, 90), sigma=4.0, seed=0, ramp=0):
    """잡음 낀 단색 재질. ramp는 왼쪽에서 오른쪽으로 더해지는 밝기."""
    rng = np.random.default_rng(seed)
    pixels = np.array(base, float) + rng.normal(0, sigma, (height, width, 1))
    pixels = pixels + np.linspace(0, ramp, width)[None, :, None]
    return np.clip(pixels, 0, 255).astype(np.uint8)


def solid(width, height, rgba):
    return np.full((height, width, 4), rgba, np.uint8)


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def image(self, name, array):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(array).save(path)
        return path

    def write(self, name, data):
        path = self.dir / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def report(self, folder):
        return json.loads((folder / "report.json").read_text(encoding="utf-8"))

    def check(self, result, name):
        found = [c for c in result["checks"] if c["id"] == name]
        self.assertTrue(found, f"no check {name}: {result}")
        return found[0]

    def assertNothingPublished(self, out):
        self.assertFalse(out.exists())
        self.assertEqual([p.name for p in out.parent.iterdir() if p.name.endswith(".tmp")], [])


# --- wrap -------------------------------------------------------------------

@unittest.skipIf(MISSING, MISSING)
class WrapTests(Case):
    def wrap(self, array, *options):
        out = self.dir / "out"
        code, result = run("wrap", "--input", self.image("in.png", array), "--out", out, *options)
        return code, result, out

    def test_textured_picture_repeats_without_new_colors(self):
        source = noise_texture(320, 200)
        code, result, out = self.wrap(source, "--size", "256x200", "--overlap", "64")
        self.assertEqual((code, result["status"]), (0, "pass"), result)
        image = np.array(Image.open(out / "image.png"))
        self.assertEqual(image.shape, (200, 256, 4))
        self.assertLessEqual(set(np.unique(image[..., :3])), set(np.unique(source)))
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["image.png", "report.json", "review.png"])

    def test_one_sided_light_fails_and_even_light_passes(self):
        source = noise_texture(320, 256, base=(60, 60, 60), ramp=140)
        code, result, out = self.wrap(source, "--size", "256x256", "--overlap", "64")
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        seam = self.check(result, "seam_x")
        self.assertGreater(seam["value"], seam["limit"])
        self.assertIn("--even-light", seam["detail"])
        self.assertNothingPublished(out)

        code, result = run("wrap", "--input", self.dir / "in.png", "--size", "256x256", "--overlap", "64",
                           "--even-light", "--out", out)
        self.assertEqual((code, result["status"]), (0, "pass"), result)
        mean = np.array(Image.open(out / "image.png"))[..., :3].mean()
        self.assertAlmostEqual(mean, source.mean(), delta=8)

    def test_seam_is_measured_along_the_cut_not_at_the_edge(self):
        # 밝기가 한쪽으로 기울면 마지막 열과 첫 열은 원래 이웃이라 매끈하고, 고른 경계에서만 층이 진다.
        source = noise_texture(96, 64, base=(60, 60, 60), ramp=90)
        code, result, out = self.wrap(source, "--size", "64x64", "--overlap", "32", "--keep-failed")
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        image = np.array(Image.open(out / "image.png"))[..., :3].astype(int)
        self.assertLess(np.abs(image[:, 0] - image[:, -1]).mean(), 12)
        self.assertEqual(self.report(out)["status"], "fail")

    def test_faint_step_passes_and_a_visible_one_fails(self):
        """매끈한 재질의 이음새 기준. 값은 실제로 그린 풀·물에서 안 보인 이음(4.0 이하)과 보인 이음(5.6 이상)이다."""
        smooth = np.zeros((40, 8), np.float32)
        for step, passes in ((4.0, True), (5.6, False)):
            value, limit = mapping._seam_values(np.full(40, step, np.float32), smooth)
            self.assertEqual(value <= limit, passes, (value, limit))
        rough = np.full((40, 8), 10, np.float32)  # 거친 재질은 평소 이웃 차이만큼 봐준다
        for step, passes in ((12.0, True), (13.0, False)):
            value, limit = mapping._seam_values(np.full(40, step, np.float32), rough)
            self.assertEqual(value <= limit, passes, (value, limit))

    def test_both_axes_close_the_second_cut(self):
        source = noise_texture(160, 160, sigma=12, seed=3)
        code, result, out = self.wrap(source, "--axis", "xy", "--size", "128x128", "--overlap", "32")
        self.assertEqual(code, 0, result)
        self.assertEqual({c["id"] for c in self.report(out)["checks"]}, {"seam_x", "seam_y", "duplicate_edge"})
        with Image.open(out / "image.png") as image:
            self.assertEqual(image.size, (128, 128))
        cost = np.random.default_rng(1).random((40, 9))
        cost[0, 0] = cost[-1, 8] = -5  # 끝이 멀수록 싼 경우에도 닫힌 경로는 두 끝이 붙는다
        path = mapping.best_cut(cost, closed=True)
        self.assertLessEqual(abs(int(path[0] - path[-1])), 1)
        self.assertLessEqual(np.abs(np.diff(path)).max(), 1)

    def test_second_cut_of_both_axes_is_closed(self):
        source = np.dstack([noise_texture(160, 160, sigma=30, seed=9), np.full((160, 160), 255, np.uint8)])
        real, paths = mapping.best_cut, []

        def spy(cost, closed=False):
            paths.append(real(cost, closed))
            return paths[-1]

        for seed in range(6):
            paths.clear()
            with mock.patch.object(mapping, "best_cut", spy):
                mapping.make_repeat(np.roll(source, seed * 17, axis=0), 128, 128, 32, "xy")
            self.assertLessEqual(abs(int(paths[1][0] - paths[1][-1])), 1, seed)

    def test_identical_first_and_last_columns_warn(self):
        code, result, _ = self.wrap(noise_texture(96, 32, sigma=0), "--size", "64x32")
        self.assertEqual((code, result["status"]), (0, "warn"), result)
        self.assertEqual(self.check(result, "duplicate_edge")["status"], "warn")

    def test_errors(self):
        source = noise_texture(64, 64)
        code, result, out = self.wrap(source, "--size", "64x64")
        self.assertEqual((code, result["code"]), (1, "SOURCE_TOO_SMALL"), result)
        self.assertNothingPublished(out)
        out.mkdir()
        (out / "keep.txt").write_text("x")
        code, result = run("wrap", "--input", self.dir / "in.png", "--out", out)
        self.assertEqual((code, result["code"]), (1, "OUTPUT_EXISTS"))
        self.assertEqual([p.name for p in out.iterdir()], ["keep.txt"])
        self.assertEqual(run("wrap", "--input", "x.png")[0], 2)


# --- tiles ------------------------------------------------------------------

@unittest.skipIf(MISSING, MISSING)
class TileTests(Case):
    def tiles(self, *options, second=True, out="set"):
        a = self.image("grass.png", noise_texture(128, 128, (90, 150, 70), seed=1))
        b = self.image("water.png", noise_texture(128, 128, (60, 100, 190), seed=2))
        folder = self.dir / out
        code, result = run("tiles", "--material", f"grass={a}", "--material",
                           f"water={b}" if second else "path=none", "--tile", "32", "--out", folder, *options)
        return code, result, folder

    def test_every_layout_joins(self):
        for tile, plateau, bands, wobble in ((32, 4, (), 0.0), (32, 4, (2,), 0.3), (33, 4, (4,), 0.45),
                                            (33, 4, (), 0.0), (32, 6, (2, 6), 0.45), (32, 8, (1, 3, 8), 0.2)):
            noise = mapping.periodic_noise(tile, wobble, 5)
            self.assertEqual(mapping.prove_seams(tile, plateau, bands, noise), (0, 0), (tile, bands, wobble))

    def test_proof_is_not_blind(self):
        noise = mapping.periodic_noise(32, 0.45, 5)
        right = mapping.tile_mask

        def swapped(corners, *args):  # 꼭짓점 순서가 바뀐 구현
            top_left, top_right, bottom_left, bottom_right = corners
            return right((top_right, top_left, bottom_left, bottom_right), *args)

        def shifted(corners, tile, plateau, bands, values):  # 잡음 주기가 어긋난 구현
            return right(corners, tile, plateau, bands, np.roll(values, 3, axis=1))

        def unpadded(corners, tile, plateau, bands, values):  # 타일 밖을 넓히지 않고 띠를 계산
            level = right(corners, tile, plateau, (), values)
            if bands and (level == 0).any():
                from scipy import ndimage
                level[(level == 1) & (ndimage.distance_transform_edt(level) <= bands[0])] = 2
            return level

        def reversed_bands(corners, tile, plateau, bands, values):  # 띠 순서가 뒤집힌 구현
            level = right(corners, tile, plateau, bands, values)
            return np.where(level > 1, 5 - level, level)

        for broken, bands in ((swapped, ()), (shifted, ()), (unpadded, (6,)), (reversed_bands, (2, 6))):
            with mock.patch.object(mapping, "tile_mask", broken):
                layouts, pixels = mapping.prove_seams(32, max(4, *bands, 0), bands, noise)
            self.assertGreater(layouts, 0, broken.__name__)
            self.assertGreater(pixels, 0, broken.__name__)

    def test_weights_are_exact_near_the_border(self):
        noise = np.zeros((32, 32))
        for corners in itertools.product((0, 1), repeat=4):
            level = mapping.tile_mask(corners, 32, 4, (), noise)
            self.assertEqual([level[0, 0], level[0, -1], level[-1, 0], level[-1, -1]], list(corners))
            for y, x in itertools.product((0, -1), (0, -1)):  # 꼭짓점의 plateau 안은 한 재질
                block = level[slice(0, 4) if y == 0 else slice(-4, None), slice(0, 4) if x == 0 else slice(-4, None)]
                self.assertEqual(len(np.unique(block)), 1)

    def test_tileset_files(self):
        code, result, out = self.tiles("--variants", "3", "--edge", "#f0e0a0:2", "--wobble", "0.2")
        self.assertEqual(code, 0, result)
        data = json.loads((out / "tileset.json").read_text(encoding="utf-8"))
        self.assertEqual((data["tile"], data["materials"], data["empty"], len(data["tiles"])),
                         (32, ["grass", "water"], None, 48))
        sheet = np.array(Image.open(out / "tileset.png"))
        materials = np.array(Image.open(out / "materials.png"))
        self.assertEqual(sheet.shape, (96, 512, 4))
        self.assertEqual(sorted(np.unique(materials)), [0, 1])
        self.assertTrue((sheet[..., :3] == (240, 224, 160)).all(axis=2).any())
        self.assertTrue((out / "review.png").is_file())
        self.assertEqual(self.check(self.report(out), "seam_proof")["value"], 0)
        # 변형은 바깥 테두리가 기본과 같고 안쪽은 다르다
        for entry in data["tiles"]:
            if entry["variant"]:
                y, x = entry["index"] // 16 * 32, entry["index"] % 16 * 32
                tile, base = sheet[y:y + 32, x:x + 32], sheet[0:32, x:x + 32]
                for side in (tile[0] - base[0], tile[-1] - base[-1], tile[:, 0] - base[:, 0],
                             tile[:, -1] - base[:, -1]):
                    self.assertFalse(side.any())
                self.assertTrue((tile != base).any())
        again = self.tiles("--variants", "3", "--edge", "#f0e0a0:2", "--wobble", "0.2", out="again")[2]
        self.assertTrue(np.array_equal(sheet, np.array(Image.open(again / "tileset.png"))))

    def test_edge_bands_go_from_the_first_material_inward(self):
        code, result, out = self.tiles("--edge", "#102030:2", "--edge", "#f0e0a0:3")
        self.assertEqual(code, 0, result)
        sheet = np.array(Image.open(out / "tileset.png"))[..., :3]
        half = 1 + 4  # 왼쪽 두 꼭짓점이 물인 타일: 왼쪽부터 물, 밝은 띠, 어두운 띠, 풀
        row = sheet[16, half * 32:(half + 1) * 32]
        dark = np.nonzero((row == (16, 32, 48)).all(axis=1))[0]
        light = np.nonzero((row == (240, 224, 160)).all(axis=1))[0]
        self.assertEqual((len(dark), len(light)), (2, 3))
        self.assertEqual(light.max() + 1, dark.min())
        code, result, out = self.tiles("--edge", "#102030:5", "--edge", "#f0e0a0:4", out="wide")
        self.assertEqual((code, result["code"]), (1, "EDGE_TOO_WIDE"), result)

    def test_widest_edge_still_joins(self):
        """띠가 타일의 8분의 1보다 넓으면 평평한 테두리도 그만큼 넓어져야 이웃 타일과 이어진다."""
        code, result, out = self.tiles("--edge", "#102030:8", "--wobble", "0.3")
        self.assertEqual(code, 0, result)
        self.assertEqual((self.report(out)["plateau"], self.report(out)["edge"]), (8, 8))
        sheet = np.array(Image.open(out / "tileset.png"))[..., :3]
        band = (sheet == (16, 32, 48)).all(axis=2)
        # 꼭짓점 하나만 물인 타일에서, 물이 닿지 않는 두 변의 테두리에는 띠가 없어야 한다.
        for mask, sides in ((1, ("bottom", "right")), (8, ("top", "left"))):
            tile = band[:, mask * 32:(mask + 1) * 32]
            for side in sides:
                line = {"top": tile[0], "bottom": tile[-1], "left": tile[:, 0], "right": tile[:, -1]}[side]
                self.assertFalse(line.any(), (mask, side))

    def test_none_is_transparent(self):
        code, result, out = self.tiles(second=False)
        self.assertEqual(code, 0, result)
        sheet = np.array(Image.open(out / "tileset.png"))
        self.assertTrue((sheet[0:32, 15 * 32:16 * 32, 3] == 0).all())
        self.assertTrue((sheet[0:32, 0:32, 3] == 255).all())
        self.assertEqual(json.loads((out / "tileset.json").read_text())["empty"], "path")

    def test_failed_proof_publishes_nothing(self):
        right = mapping.tile_mask
        with mock.patch.object(mapping, "tile_mask", lambda c, *a: right(c[::-1], *a)):
            code, result, out = self.tiles()
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        self.assertEqual(self.check(result, "seam_proof")["status"], "fail")
        self.assertNothingPublished(out)

    def test_input_errors(self):
        for options, code_name in ((("--edge", "#000000:9"), "EDGE_TOO_WIDE"), (("--wobble", "0.6"), "BAD_WOBBLE"),
                                   (("--texture-scale", "0.2"), "SOURCE_TOO_SMALL")):
            code, result, out = self.tiles(*options)
            self.assertEqual((code, result["code"]), (1, code_name), result)
            self.assertNothingPublished(out)

    def test_uneven_material_fails(self):
        path = self.image("lit.png", noise_texture(128, 128, (60, 60, 60), ramp=160))
        code, result = run("tiles", "--material", f"lit={path}", "--material", "path=none", "--tile", "64",
                           "--out", self.dir / "lit")
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        self.assertEqual(self.check(result, "seam_lit")["status"], "fail")


# --- map --------------------------------------------------------------------

@unittest.skipIf(MISSING, MISSING)
class MapTests(Case):
    def map(self, **changes):
        data = {"schema": "art-assets.map.v1", "size": [128, 96],
                "collision": {"actor_radius": 6}, "spawns": {"start": [20, 48]}}
        data.update(changes)
        return self.write("map.json", data)

    def check_map(self, out="check", **changes):
        folder = self.dir / out
        code, result = run("map", "check", "--map", self.map(**changes), "--out", folder)
        return code, result, folder

    def tileset(self, name, a, b, second=True):
        """단색 두 재질로 만든 타일셋의 맵 상대 경로."""
        first = self.image(f"{name}-a.png", noise_texture(64, 64, a, sigma=0))
        other = self.image(f"{name}-b.png", noise_texture(64, 64, b, sigma=0))
        code, result = run("tiles", "--material", f"{name}a={first}", "--material",
                           f"{name}b={other}" if second else f"{name}b=none", "--tile", "16",
                           "--out", self.dir / name)
        self.assertEqual(code, 0, result)
        return f"{name}/tileset.json"

    def prop(self, name, rgba, size, anchor, **more):
        self.image(f"{name}.png", solid(*size, rgba))
        return {"image": f"{name}.png", "anchor": anchor, **more}

    def wall(self, gap):
        """x 60..63의 벽. 위에서 30px 아래에 gap px의 틈이 있다."""
        return {"actor_radius": 6, "solids": [{"rect": [60, 0, 4, 30]}, {"rect": [60, 30 + gap, 4, 96]}]}

    def test_gap_narrower_than_the_actor(self):
        exits = [{"id": "east", "rect": [120, 30, 8, 20], "to": "cave:west"}]
        code, result, out = self.check_map(collision=self.wall(11), exits=exits)
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        self.assertIn("too narrow", self.check(result, "exit")["detail"])
        self.assertNothingPublished(out)
        code, result, out = self.check_map(collision=self.wall(14), exits=exits)
        self.assertEqual((code, result["status"]), (0, "pass"), result)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["debug.png", "preview.png", "report.json", "review.png"])
        report = self.report(out)
        self.assertTrue(any("collision data matches" in text for text in report["not_proven"]))

        # 반지름을 4분의 3으로 줄여도 지나지 못하는 틈은 "조금 좁다"고 말하지 않는다.
        code, result, out = self.check_map("tiny", collision=self.wall(6), exits=exits)
        self.assertEqual(code, 1)
        self.assertNotIn("too narrow", self.check(result, "exit")["detail"])

    def test_exit_behind_a_thin_wall(self):
        """출구에 닿는 거리는 반지름보다 1px 더 넉넉할 뿐이라, 얇은 벽 너머의 출구는 닿지 않는다."""
        wall = {"actor_radius": 6, "solids": [{"rect": [60, 0, 1, 96]}]}  # 가장 가까운 자리는 x 53, 출구까지 8px
        code, result, _ = self.check_map(collision=wall, exits=[{"id": "east", "rect": [61, 30, 8, 20]}])
        self.assertEqual((code, self.check(result, "exit")["status"]), (1, "fail"), result)
        code, result, _ = self.check_map("edge", collision={"actor_radius": 6},
                                         exits=[{"id": "east", "rect": [127, 30, 1, 20]}])
        self.assertEqual((code, result["status"]), (0, "pass"), result)

    def test_blocked_start_and_outside_walk_area(self):
        code, result, _ = self.check_map(collision={"actor_radius": 6, "walk": [[[40, 0], [128, 0], [128, 96]]]})
        self.assertEqual(code, 1)
        self.assertEqual(self.check(result, "spawn_blocked")["status"], "fail")
        walk = [[[0, 0], [70, 0], [70, 96], [0, 96]]]
        code, result, _ = self.check_map(collision={"actor_radius": 6, "walk": walk},
                                         points=[{"id": "far", "at": [100, 50], "reach": 8}])
        self.assertIn("'far'", self.check(result, "point")["detail"])

    def test_unreachable_ground_warns(self):
        code, result, out = self.check_map(collision={"actor_radius": 6, "solids": [{"rect": [60, 0, 4, 96]}]})
        self.assertEqual((code, result["status"]), (0, "warn"), result)
        pocket = self.report(out)["unreachable"][0]
        self.assertEqual(pocket["box"], [70, 6, 52, 84])

    def test_water_exit_and_bridge(self):
        ground = self.tileset("land", (90, 150, 70), (60, 100, 190))
        bridge = self.tileset("deck", (150, 110, 60), (0, 0, 0), second=False)
        water = [[int(c >= 4) for c in range(9)] for _ in range(7)]  # 오른쪽 절반이 물
        collision = {"actor_radius": 6, "blocked_materials": ["landb"]}
        exits = [{"id": "east", "rect": [116, 32, 12, 32], "to": "cave:west"}]
        layers = [{"name": "ground", "tileset": ground, "vertices": water}]
        code, result, _ = self.check_map(tile_layers=layers, collision=collision, exits=exits)
        self.assertEqual(code, 1)
        self.assertIn("entirely blocked", self.check(result, "exit_blocked")["detail"])
        # 다리: decka가 있는 칸은 아래의 물보다 위 층의 재질로 판정한다
        deck = [[0 if 2 <= r <= 4 else 1 for _ in range(9)] for r in range(7)]
        layers.append({"name": "bridge", "tileset": bridge, "vertices": deck})
        code, result, out = self.check_map(out="bridge", tile_layers=layers, collision=collision, exits=exits)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.check(self.report(out), "exit")["status"], "pass")

    def test_chest_behind_a_wall_and_its_own_footprint(self):
        points = [{"id": "chest", "at": [88, 48], "reach": 32}]  # 벽 왼쪽에서도 거리는 닿는다
        sealed = {"actor_radius": 6, "solids": [{"rect": [70, 0, 4, 96]}]}
        code, result, _ = self.check_map(collision=sealed, points=points)
        self.assertEqual(code, 1, result)
        self.assertIn("cannot be reached", self.check(result, "point")["detail"])
        props = {"chest": self.prop("chest", (150, 90, 30, 255), (20, 16), [10, 16], solid=True,
                                    footprint={"shape": "rect", "size": [20, 16], "offset": [0, -8]})}
        objects = [{"id": "c1", "prop": "chest", "at": [88, 56]}]
        code, result, _ = self.check_map(out="own", props=props, objects=objects, points=points)
        self.assertEqual((code, result["status"]), (0, "pass"), result)

    def test_footprint_scales_and_flips(self):
        props = {"rock": self.prop("rock", (90, 90, 90, 255), (20, 20), [4, 20], solid=True,
                                   footprint={"shape": "rect", "size": [10, 4], "offset": [6, -2]})}
        for flip, left in ((False, 52), (True, 28)):
            path = self.map(props=props, objects=[{"id": "r", "prop": "rock", "at": [50, 60], "flip": flip,
                                                   "scale": 2}])
            world = mapping.read_map(path)
            blocked = mapping._blockers(world) > 0
            ys, xs = np.nonzero(blocked)
            self.assertEqual((xs.min(), xs.max(), ys.min(), ys.max()), (left, left + 19, 52, 59), flip)
            self.assertEqual(world["objects"][0]["left"], 50 - (32 if flip else 8))

    def overlapping_props(self):
        """기준점이 그림 맨 아래가 아닌 두 물건: 그림 아래 끝의 순서와 기준점 순서가 다르다."""
        props = {"tall": self.prop("tall", (200, 0, 0, 255), (20, 64), [10, 56]),
                 "short": self.prop("short", (0, 0, 200, 255), (20, 32), [10, 32])}
        objects = [{"id": "b", "prop": "short", "at": [64, 52]}, {"id": "a", "prop": "tall", "at": [64, 48]}]
        return props, objects

    def test_sorted_by_anchor(self):
        props, objects = self.overlapping_props()
        code, result, out = self.check_map(props=props, objects=objects)
        self.assertEqual(code, 0, result)
        pixel = Image.open(out / "preview.png").getpixel((64, 40))
        self.assertEqual(pixel[:3], (0, 0, 200))

    def test_tiled_export_redraws_the_preview(self):
        ground = self.tileset("land", (90, 150, 70), (60, 100, 190))
        rng = np.random.default_rng(4)
        vertices = rng.integers(0, 2, (7, 9)).tolist()
        vertices[2:5] = [[0] * 9] * 3
        props, objects = self.overlapping_props()
        flag = solid(20, 24, (250, 220, 0, 200))
        flag[:, 10:] = 0
        self.image("flag.png", flag)
        props["flag"] = {"image": "flag.png", "anchor": [2, 20], "layer": "front"}
        objects.append({"id": "f", "prop": "flag", "at": [30, 40], "flip": True, "scale": 1.5})
        self.image("back.png", solid(128, 96, (30, 30, 30, 255)))
        path = self.map(background="back.png", props=props, objects=objects, seed=7,
                        tile_layers=[{"name": "ground", "tileset": ground, "vertices": vertices}],
                        collision={"actor_radius": 4, "blocked_materials": ["landb"]},
                        exits=[{"id": "w", "rect": [0, 40, 4, 16], "to": "town:east"}])
        check, export = self.dir / "c", self.dir / "e"
        self.assertEqual(run("map", "check", "--map", path, "--out", check)[0], 0)
        code, result = run("map", "export", "--map", path, "--format", "tiled", "--out", export)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.check(self.report(export), "redraw")["value"], 0)

        preview = np.array(Image.open(check / "preview.png"))
        tmj = json.loads((export / "map.tmj").read_text(encoding="utf-8"))
        redrawn = mapping.redraw_tiled(export, (128, 96))
        self.assertTrue(np.array_equal(np.array(redrawn), preview))
        layers = {layer["name"]: layer for layer in tmj["layers"]}
        self.assertEqual((tmj["width"], tmj["height"], tmj["tilewidth"]), (8, 6, 16))
        self.assertEqual(layers["background"]["type"], "imagelayer")
        self.assertEqual([o["name"] for o in layers["sorted"]["objects"]], ["a", "b"])
        self.assertEqual(layers["sorted"]["draworder"], "index")
        flag = layers["front"]["objects"][0]
        self.assertEqual(flag["gid"] >> 31, 1)
        self.assertEqual((flag["x"], flag["y"], flag["width"], flag["height"]), (30 - 27, 40 - 30 + 36, 30, 36))
        props_set = tmj["tilesets"][-1]
        self.assertEqual((props_set["columns"], props_set["objectalignment"]), (0, "bottomleft"))
        tiles_set = tmj["tilesets"][0]
        self.assertEqual(tiles_set["wangsets"][0]["type"], "corner")
        # wangid는 위에서부터 시계 방향이고 꼭짓점은 1, 3, 5, 7번 자리다. 색 번호는 1부터.
        wang = {w["tileid"]: w["wangid"] for w in tiles_set["wangsets"][0]["wangtiles"]}
        self.assertEqual(wang[1 + 0 * 2], [0, 1, 0, 1, 0, 1, 0, 2])  # 왼쪽 위만 둘째 재질
        self.assertEqual(wang[2], [0, 2, 0, 1, 0, 1, 0, 1])
        self.assertEqual(wang[4], [0, 1, 0, 1, 0, 2, 0, 1])
        self.assertEqual(wang[8], [0, 1, 0, 2, 0, 1, 0, 1])
        solid_tile = next(t for t in tiles_set["tiles"] if t["id"] == 15)
        box = solid_tile["objectgroup"]["objects"][0]
        self.assertEqual((box["x"], box["y"], box["width"], box["height"]), (0, 0, 16, 16))
        self.assertNotIn(0, [t["id"] for t in tiles_set["tiles"]])
        # 충돌 객체를 다시 칠하면 검사에 쓴 막힘과 같다
        world = mapping.read_map(path)
        painted = np.zeros((96, 128), bool)
        for box in layers["collision"]["objects"]:
            painted[box["y"]:box["y"] + box["height"], box["x"]:box["x"] + box["width"]] = True
        self.assertTrue(np.array_equal(painted, mapping._blockers(world) > 0))
        self.assertTrue(painted.any())

    def test_redraw_follows_the_draworder_of_the_file(self):
        props, objects = self.overlapping_props()
        out = self.dir / "e"
        code, result = run("map", "export", "--map", self.map(props=props, objects=objects), "--format", "tiled",
                           "--out", out)
        self.assertEqual(code, 0, result)
        path = out / "map.tmj"
        tmj = json.loads(path.read_text(encoding="utf-8"))
        for layer in tmj["layers"]:
            layer["draworder"] = "topdown"
        path.write_text(json.dumps(tmj), encoding="utf-8")
        preview = mapping.render_map(mapping.read_map(self.dir / "map.json"))
        self.assertFalse(np.array_equal(np.array(mapping.redraw_tiled(out, (128, 96))), np.array(preview)))

    def test_failed_check_is_not_exported(self):
        out = self.dir / "e"
        path = self.map(collision=self.wall(11), exits=[{"id": "east", "rect": [120, 30, 8, 20]}])
        code, result = run("map", "export", "--map", path, "--format", "tiled", "--out", out)
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        self.assertNothingPublished(out)

    def test_bad_map_files(self):
        self.image("sub/inner.png", solid(4, 4, (1, 2, 3, 255)))
        outside = self.dir / "outside.png"
        Image.fromarray(solid(4, 4, (1, 2, 3, 255))).save(outside)
        home = self.dir / "sub"
        base = {"schema": "art-assets.map.v1", "size": [128, 96], "collision": {"actor_radius": 6},
                "spawns": {"start": [20, 48]}}
        cases = [({"background": "../outside.png"}, "BAD_PATH"), ({"background": str(outside)}, "BAD_PATH"),
                 ({"background": "/outside.png"}, "BAD_PATH"), ({"colour": 1}, "BAD_SPEC"),
                 ({"points": [{"id": "a", "at": [1, 1], "reach": 4}] * 2}, "BAD_SPEC"),
                 ({"collision": {"actor_radius": 6, "solid": []}}, "BAD_SPEC"),
                 ({"size": [8192, 96]}, "TOO_LARGE"),
                 ({"objects": [{"id": "a", "prop": ["box"], "at": [1, 1]}]}, "BAD_SPEC"),
                 ({"collision": {"actor_radius": 6, "blocked_materials": [{"a": 1}]}}, "BAD_SPEC"),
                 ({"exits": [{"id": "\ud800", "rect": [1, 1, 4, 4]}]}, "BAD_JSON"),
                 ({"exits": [{"id": "e", "rect": [1, 1, 0.5, 4]}]}, "BAD_SPEC")]
        for changes, expected in cases:
            path = home / "map.json"
            path.write_text(json.dumps({**base, **changes}), encoding="utf-8")
            code, result = run("map", "check", "--map", path, "--out", self.dir / "no")
            self.assertEqual((code, result["code"]), (1, expected), (changes, result))
            self.assertNothingPublished(self.dir / "no")

    def test_link_that_leaves_the_folder(self):
        home, away = self.dir / "home", self.dir / "away"
        home.mkdir()
        away.mkdir()
        Image.fromarray(solid(4, 4, (1, 2, 3, 255))).save(away / "a.png")
        try:
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(away), str(home / "link"))
            else:
                os.symlink(away, home / "link")
        except OSError as exc:
            self.skipTest(f"cannot make a link: {exc}")
        path = self.write("home/map.json", {"schema": "art-assets.map.v1", "size": [128, 96],
                                            "background": "link/a.png", "collision": {"actor_radius": 6},
                                            "spawns": {"start": [20, 48]}})
        code, result = run("map", "check", "--map", path, "--out", self.dir / "no")
        self.assertEqual((code, result["code"]), (1, "BAD_PATH"), result)

    def test_tile_size_must_divide_the_map(self):
        ground = self.tileset("land", (90, 150, 70), (60, 100, 190))
        code, result, _ = self.check_map(size=[120, 96], tile_layers=[
            {"name": "g", "tileset": ground, "vertices": [[0] * 8] * 7}])
        self.assertEqual(result["code"], "TILE_SIZE_MISMATCH")
        code, result, _ = self.check_map(tile_layers=[{"name": "g", "tileset": ground, "vertices": [[0] * 8] * 7}])
        self.assertEqual(result["code"], "BAD_SPEC")


# --- parallax ---------------------------------------------------------------

@unittest.skipIf(MISSING, MISSING)
class ParallaxTests(Case):
    def parallax(self, layers, out="out", **changes):
        data = {"view": [160, 90], "camera": {"x": [0, 200], "y": [0, 0]}, "aspects": ["16:9", "19.5:9", "4:3"],
                "layers": layers}
        data.update(changes)
        folder = self.dir / out
        code, result = run("parallax", "--spec", self.write("p.json", data), "--out", folder)
        return code, result, folder

    def sky(self, width=196, height=120, **more):
        # 가장 넓은 화면은 195px, 가장 높은 화면은 120px이다.
        self.image("sky.png", solid(width, height, (90, 140, 220, 255)))
        return {"id": "sky", "image": "sky.png", "factor": [0, 0], "offset": [-18, -15], "cover": True, **more}

    def test_exact_cover_passes_and_one_pixel_short_fails(self):
        code, result, out = self.parallax([self.sky()])
        self.assertEqual((code, result["status"]), (0, "pass"), result)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["report.json", "review.png"])
        for name, size in (("w", (195, 120)), ("h", (196, 119))):
            code, result, out = self.parallax([self.sky(*size)], out=name)
            self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
            self.assertEqual(self.check(result, "cover")["value"], 1)
            self.assertNothingPublished(out)

    def test_camera_ends_are_checked(self):
        layer = self.sky(296, factor=[0.5, 0])
        self.assertEqual(self.parallax([layer])[0], 0)
        code, result, _ = self.parallax([{**layer, "factor": [0.505, 0]}], out="far")
        self.assertEqual((code, self.check(result, "cover")["value"]), (1, 1), result)

    def test_repeating_layer_seam(self):
        hills = np.zeros((40, 64, 4), np.uint8)
        hills[20:] = (60, 120, 60, 255)
        self.image("hills.png", hills)
        layer = {"id": "hills", "image": "hills.png", "factor": [0.5, 0], "offset": [0, 50], "repeat_x": True}
        code, result, _ = self.parallax([self.sky(), layer])
        self.assertEqual(code, 0, result)
        ramp = noise_texture(64, 40, (60, 60, 60), ramp=120)
        self.image("hills.png", ramp)
        code, result, out = self.parallax([self.sky(), layer], out="seam")
        self.assertEqual((code, result["code"]), (1, "CHECK_FAILED"), result)
        self.assertEqual(self.check(result, "repeat_seam")["status"], "fail")
        self.assertNothingPublished(out)

    def test_backmost_layer_must_be_opaque(self):
        layer = self.sky()
        pixels = solid(196, 120, (90, 140, 220, 255))
        pixels[5, 5, 3] = 254
        self.image("sky.png", pixels)
        code, result, _ = self.parallax([layer])
        self.assertEqual((code, self.check(result, "back_transparent")["value"]), (1, 1), result)

    def test_backmost_layer_without_cover_warns(self):
        layer = self.sky(60)
        del layer["cover"]
        code, result, _ = self.parallax([layer])
        self.assertEqual((code, self.check(result, "back_not_covered")["status"]), (0, "warn"), result)

    def test_bad_specs(self):
        layer = self.sky()
        for layers, changes, expected in (([layer, layer], {}, "BAD_SPEC"), ([{**layer, "speed": 1}], {}, "BAD_SPEC"),
                                          ([{**layer, "image": "../sky.png"}], {}, "BAD_PATH"),
                                          ([layer], {"aspects": ["wide"]}, "BAD_SPEC"),
                                          ([layer], {"view": [4096, 4096], "aspects": ["4:1", "1:4"]}, "TOO_LARGE")):
            code, result, out = self.parallax(layers, **changes)
            self.assertEqual((code, result["code"]), (1, expected), result)
            self.assertNothingPublished(out)


if __name__ == "__main__":
    unittest.main()
