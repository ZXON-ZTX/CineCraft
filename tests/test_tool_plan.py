from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from select_prompts import select
from simready import INDEX, search


def route(request):
    return select({"style": "自定义", "confirmed": True, "requirements": request}, "make")


class ToolPlanTests(unittest.TestCase):
    def test_code_with_physics(self):
        result = route("用代码做 3D 办公椅重力碰撞，配合成音效")
        self.assertEqual(result["tool_plan"]["preferred"],
                         ["Three.js", "TSL Textures", "Ammo.js", "Anime.js",
                          "Tween.js", "SuperCollider", "Remotion", "FFmpeg"])
        self.assertIn("nvidia/simready-assets", result["tool_plan"]["assets_first"])

    def test_exceptions(self):
        plan = route("纯二维动画，全片无声")["tool_plan"]
        self.assertEqual(plan["preferred"], ["Anime.js", "Tween.js", "Remotion", "FFmpeg"])
        self.assertNotIn("assets_first", plan)
        self.assertNotIn("tool_plan", route("只剪辑已有录屏"))
        self.assertNotIn("Anime.js", route("用代码生成视频，不用 Anime.js")["tool_plan"]["preferred"])
        self.assertIn("assets_first", route("Blender 写实产品")["tool_plan"])

    def test_local_index(self):
        self.assertEqual(len(set(INDEX.read_text(encoding="utf-8").splitlines())), 3285)
        self.assertIn("chair_office_amf_black_a01", search("办公椅"))
        self.assertIn("engineAssembly_v12_engine_a01", search("V12 engine"))
        self.assertEqual(search("未知名词"), [])
