"""art-assets 문서의 명령과 JSON 예시가 실제 스크립트와 맞는지 확인하는 오프라인 테스트."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/art-assets"
SCRIPTS = Path(os.environ.get("ART_ASSETS_SCRIPTS") or SKILL / "scripts").resolve()
DOCUMENTS = (SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md")), ROOT / "docs/ko/skills/art-assets.md")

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


def json_blocks(name):
    text = (SKILL / "references" / name).read_text(encoding="utf-8")
    return [json.loads(block) for block in re.findall(r"^```json\n(.*?)^```", text, re.S | re.M)]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = art_assets.main([str(a) for a in argv])
    return code, json.loads(out.getvalue())


@unittest.skipIf(MISSING, MISSING)
class DocumentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def image(self, name, array):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(array.astype(np.uint8)).save(path)
        return path

    def test_every_command_line_parses(self):
        parser = art_assets.build_parser()
        found = 0
        for path in DOCUMENTS:
            text = path.read_text(encoding="utf-8")
            lines = [line.strip().removeprefix("python scripts/art_assets.py ")
                     for line in text.splitlines() if line.strip().startswith("python scripts/art_assets.py ")]
            # 표 안의 예시는 --out을 생략하고 적는다.
            names = "key-plan|cut|pixelize|palette|clips|wrap|tiles|map check|map export|parallax"
            table = re.findall(rf"^\|[^`\n]*(`(?:{names}) --.*)\|$", text, re.M)
            for cell in table:
                for line in re.findall(r"`([^`]+)`", cell):
                    lines.append(line if line.startswith("key-plan") else line + " --out new")
            for line in lines:
                found += 1
                with self.subTest(document=path.name, line=line), contextlib.redirect_stderr(io.StringIO()) as err:
                    try:
                        parser.parse_args(shlex.split(line.replace(",...", "")))
                    except SystemExit:
                        self.fail(err.getvalue().splitlines()[-1])
        self.assertGreater(found, 20)

    def test_map_example_passes_the_check(self):
        data, _ = json_blocks("maps.md")
        rng = np.random.default_rng(1)
        options = []
        for name, color in (("grass", (90, 150, 70)), ("water", (50, 120, 160))):
            path = self.image(f"{name}.png", np.array(color) + rng.normal(0, 4, (160, 160, 1)))
            options += ["--material", f"{name}={path}"]
        code, result = run("tiles", *options, "--tile", "64", "--out", self.dir / "tiles")
        self.assertEqual(code, 0, result)
        self.image("props/chest.png", np.full((48, 48, 4), (150, 100, 40, 255)))
        (self.dir / "map.json").write_text(json.dumps(data), encoding="utf-8")
        for command in (("map", "check"), ("map", "export", "--format", "tiled")):
            code, result = run(*command, "--map", self.dir / "map.json", "--out", self.dir / command[1])
            self.assertEqual((code, result["status"]), (0, "pass"), result)

    def test_parallax_example_covers_its_screens(self):
        _, data = json_blocks("maps.md")
        self.image("sky.png", np.full((640, 1200, 4), (90, 140, 220, 255)))
        self.image("hills.png", np.full((400, 700, 4), (60, 120, 60, 255)))
        (self.dir / "layers.json").write_text(json.dumps(data), encoding="utf-8")
        code, result = run("parallax", "--spec", self.dir / "layers.json", "--out", self.dir / "out")
        self.assertEqual((code, result["status"]), (0, "pass"), result)

    def test_clip_example_is_a_valid_spec(self):
        data, = json_blocks("sprites.md")
        for number in range(12):
            frame = np.zeros((170, 100, 4))
            frame[20:164, 20 + number * 3:50 + number * 3] = (200, 90, 40, 255)
            self.image(f"frames/{number:03d}.png", frame)
        (self.dir / "clips.json").write_text(json.dumps(data), encoding="utf-8")
        code, result = run("clips", "--frames", self.dir / "frames", "--spec", self.dir / "clips.json",
                           "--out", self.dir / "out")
        self.assertEqual(code, 0, result)
        tags = json.loads((self.dir / "out/sheet.json").read_text(encoding="utf-8"))["meta"]["frameTags"]
        self.assertEqual([tag["name"] for tag in tags], list(data["clips"]))

    def test_codes_and_checks_named_in_the_guide_exist(self):
        """오류 표에 적은 코드와 검사 이름이 스크립트에서 사라지면 표를 고쳐야 한다."""
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        table = text.split("## When it stops", 1)[1]
        source = "\n".join(path.read_text(encoding="utf-8") for path in SCRIPTS.glob("*.py"))
        for row in re.findall(r"^\| (`.*?) \|", table, re.M):
            for name in re.findall(r"`([^`]+)`", row):
                literal = 'f"seam_{' if name.startswith("seam_") else f'"{name}"'  # 이음새는 축과 재질 이름이 붙는다
                with self.subTest(name):
                    self.assertTrue(literal in source, f"{name} is not in the scripts")


if __name__ == "__main__":
    unittest.main()
