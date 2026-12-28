"""Offline behavior of CineCraft's optional production manuals."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from production import SPECIALISTS, NANO
from select_prompts import CONFIRMATION, parse_brief, select


def job(text, stage="make", **options):
    return select(dict(confirmed=True, style="微距质感", requirements=text, **options), stage)


def ids(result):
    return {p["id"] for p in result["prompts"]}


class ProductionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        stub = patch("production.skill_roots", return_value=[self.root])
        stub.start()
        self.addCleanup(stub.stop)
        for name in SPECIALISTS | {"blender-director", "nano-code2video"}:
            self.manual(name + "/SKILL.md")
        for name in NANO | {"audio"}:
            self.manual(f"nano-code2video/references/{name}.md")
        for name in ("asset-pipeline", "reference-image-match", "reference-analysis-template",
                     "visual-match-checklist", "validation-checklist"):
            self.manual(f"references/{name}.md")

    def manual(self, name):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.touch()

    def reads(self, result):
        route = result["production"]
        self.assertFalse(route["missing"])
        paths = [Path(p).relative_to(self.root).as_posix() for p in route["read"]]
        self.assertEqual(len(paths), len(set(paths)))
        return paths

    def test_confirmed_gallery_photo(self):
        text = "主风格选微距质感。参考图，Blender 写实赛车机械拆解动画，全片无声，可编辑。"
        self.assertNotIn("production", select(parse_brief(text), "make"))
        result = select(parse_brief(text + CONFIRMATION), "make")
        self.assertEqual(result["production"]["priority"], "quality_first")
        paths = self.reads(result)
        self.assertEqual(paths[0], "blender-director/SKILL.md")
        self.assertTrue({"references/reference-image-match.md", "vehicle-artist/SKILL.md",
                         "hard-surface/SKILL.md", "animation/SKILL.md",
                         "nano-code2video/references/blender.md"} <= set(paths))
        self.assertIn("47", ids(result))
        self.assertNotIn("nano-code2video/references/audio.md", paths)
        self.assertNotIn("meshy-3d/SKILL.md", paths)

    def test_stack_specific(self):
        for text, name in [("Three.js 3D", "threejs"), ("Canvas 动画", "threejs"),
                           ("GLSL 着色器", "moderngl"), ("Manim 数学", "python2d"),
                           ("C++ 绘制", "cpp")]:
            result = job(text)
            self.assertEqual(self.reads(result), ["nano-code2video/SKILL.md",
                                                  f"nano-code2video/references/{name}.md"])
            self.assertNotIn("47", ids(result))

    def test_existing_routes(self):
        for text in ("HyperFrames 3D", "Remotion 3D", "实录软件", "剪辑字幕"):
            self.assertNotIn("production", job(text))
        self.assertIn("26", ids(job("录制 Blender 操作")))
        for opts in ({}, {"stack": "native"}):
            cut = job("只剪辑已有 Blender 操作录屏，禁止重新建模", **opts)
            self.assertNotIn("production", cut)
            self.assertFalse({"15", "26", "47"} & ids(cut))
            self.assertIn("demo", cut["tags"])

    def test_negative_constraints(self):
        result = job("3D 旋转，不用 Blender", stack="blender")
        self.assertNotIn("production", result)
        self.assertNotIn("47", ids(result))
        no_nano = self.reads(job("Blender 3D", exclude=["nano"]))
        self.assertIn("blender-director/SKILL.md", no_nano)
        self.assertFalse(any("nano-code2video" in p for p in no_nano))
        silent = job("Canvas 程序化音效", sound="全片无声")
        self.assertNotIn("nano-code2video/references/audio.md", self.reads(silent))
        self.assertIn("nano-code2video/references/audio.md", self.reads(job("Canvas 程序化音效")))

    def test_revise_and_review(self):
        edit = job("只改第10秒，保留时间线", "revise", stack="blender", blender_skills=["rigging"])
        self.assertTrue({"25", "33", "45"} <= ids(edit))
        self.assertIn("rigging/SKILL.md", self.reads(edit))
        review = job("Blender", "review")
        self.assertIn("references/17-review.md", review["read"])
        self.assertIn("qa-review/SKILL.md", self.reads(review))
        self.assertTrue({"31", "32", "36"} <= ids(review))
        self.assertNotIn("production", job("Blender", "status"))

    def test_missing_files_reported(self):
        with patch("production.skill_roots", return_value=[self.root / "absent"]):
            result = job("Blender")
            self.assertIn("47", ids(result))
            self.assertEqual(result["production"]["read"], [])
            self.assertIn("blender-director/SKILL.md", result["production"]["missing"])

    def test_validate_and_allowlist(self):
        for opts in ({"stack": []}, {"stack": "../x"}, {"blender_skills": ["../x"]},
                     {"blender_skills": [None]}, {"blender_skills": "animation"}):
            with self.assertRaises(ValueError):
                job("三维", **opts)
        self.assertEqual(len(SPECIALISTS), 94)
        names = self.reads(job("三维", blender_skills=sorted(SPECIALISTS)))
        self.assertTrue(all(k + "/SKILL.md" in names for k in SPECIALISTS))
