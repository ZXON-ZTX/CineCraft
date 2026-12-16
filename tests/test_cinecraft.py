"""Local regression checks for intent gating, prompt reachability and edit boundaries."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from select_prompts import CONFIRMATION, STAGES, STYLES, parse_brief, prompts, select
from timeline import clip_info, run, target, validate
from media_tools import binary, command


def request(**overrides):
    return dict({"style": "微距质感", "requirements": "三维产品宣传片", "confirmed": True}, **overrides)


def ids(brief, stage="make"):
    return {p["id"] for p in select(brief, stage)["prompts"]}


class RoutingTests(unittest.TestCase):
    def test_confirmation(self):
        for confirmation in (False, "true", 1, None):
            self.assertEqual(ids(request(confirmed=confirmation)), set())
        with self.assertRaises(ValueError):
            ids(request(style=" "))
        with self.assertRaises(ValueError):
            ids(request(requirements=""))
        with self.assertRaises(ValueError):
            ids(request(include=["unrecognized"]))

    def test_all_prompts_reachable(self):
        rows = list(prompts())
        self.assertEqual([n for n, *_ in rows], [f"{i:02}" for i in range(1, 51)])
        for number, stages, flags, title, action in rows:
            self.assertTrue(title and action)
            for stage in stages:
                self.assertIn(stage, STAGES)
                self.assertIn(number, ids(request(include=[] if "*" in flags else flags), stage))

    def test_gallery_parity(self):
        gallery = (ROOT / "resources/style-gallery.html").read_text(encoding="utf-8")
        groups = json.loads(gallery.split("const groups = ")[1].splitlines()[0])
        names = {s.split("，")[0] for row in groups for s in row[1:]}
        self.assertEqual(names, set(STYLES))
        self.assertIn(CONFIRMATION, gallery)
        for name in names:
            self.assertTrue(select(request(style=name), "plan")["motion"])

    def test_gallery_handoff(self):
        text = "产品与商业广告，主风格选微距质感。\n辅助风格：图形动效（借用部件分离）。\n声音：全片无声。\n用 Blender 展示镜组。"
        self.assertFalse(ids(parse_brief(text)))
        job = parse_brief(text + "\n" + CONFIRMATION)
        self.assertEqual(select(job, "make")["motion"], ["sweep", "explode"])
        self.assertIn("47", ids(job))
        self.assertFalse(ids(job) & {"48", "49"})
        self.assertNotIn("37", ids(job, "review"))

    def test_distinct_briefs(self):
        demo = request(style="实测答辩", requirements="操作录屏，动态字幕，Blender 建模")
        self.assertTrue({"15", "26", "29", "47"} <= ids(demo))
        music = request(style="节拍视觉", requirements="音乐卡点，禁止静态图片")
        self.assertTrue({"48", "49"} <= ids(music))
        self.assertFalse(ids(music) & {"08", "26", "47"})
        silent = request(style="歌词排版", requirements="静音版，不要字幕，不用 Blender")
        self.assertFalse(ids(silent) & {"16", "29", "47", "48", "49"})
        local = request(requirements="只改第10秒，对比前后")
        self.assertTrue({"25", "33", "38", "45"} <= ids(local, "revise"))
        self.assertNotIn("25", ids(local, "plan"))


class EditTests(unittest.TestCase):
    def setUp(self):
        self.job = {"version": 1, "fps": "30", "width": 640, "height": 360,
                    "shots": [{"id": str(j), "start": j*30, "end": j*30+30,
                               "entry": "cut", "exit": "cut"} for j in range(3)]}

    def test_boundary(self):
        fps = validate(self.job)
        self.assertEqual(target(self.job, SimpleNamespace(at="00:00:01"), fps), 1)
        for t in ("-1", "3"):
            with self.assertRaises(ValueError):
                target(self.job, SimpleNamespace(at=t), fps)

    def test_invalid_connections(self):
        for key, value in [("entry", {"subject": "镜片", "direction": "left",
                                      "x": .5, "y": .5, "scale": 1}),
                           ("id", "0"), ("start", 29), ("start", 31)]:
            original = self.job["shots"][1].copy()
            self.job["shots"][1][key] = value
            with self.assertRaises(ValueError):
                validate(self.job)
            self.job["shots"][1] = original


class MediaTests(unittest.TestCase):
    def test_fractional_frames_and_cache(self):
        try:
            binary("ffmpeg")
            binary("ffprobe")
        except ValueError:
            self.skipTest("FFmpeg not installed")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clip = root / "input.mp4"
            command("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x90:rate=30000/1001", "-frames:v", "59",
                    "-c:v", "libx264", clip)
            args = SimpleNamespace(project=root / "cuts.json", action="init",
                                   clips=[clip, clip], audio=None, silent=True)
            run(args)
            args.action = "render"
            args.out = root / "joined.mp4"
            self.assertEqual(run(args)["reused"], ["S002"])
            count, fps, *_ = clip_info(args.out)
            self.assertEqual((count, str(fps)), (118, "30000/1001"))
            with self.assertRaises(FileExistsError):
                run(args)


if __name__ == "__main__":
    unittest.main()
