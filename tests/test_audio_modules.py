"""Behavioral checks for mandatory sound routing and project module dispatch."""
import sys
from pathlib import Path
import tempfile
import unittest
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from modules import audio_module
from select_prompts import select
from media_tools import binary


def job(text, **options):
    brief = dict(confirmed=True, style="自定义", requirements=text)
    brief.update(options)
    return select(brief, "make")


class Integration(unittest.TestCase):
    def test_confirmation(self):
        waiting = job("制作三维影片", confirmed=False)
        self.assertFalse(waiting["modules"]["audio"]["generation_allowed"])
        self.assertEqual(waiting["prompts"], [])

    def test_sound_every_time(self):
        for text, mode in (("全片无声", "silent"), ("只保留原声", "preserve"),
                           ("仅旁白", "speech_only"), ("只要音效", "fx_only")):
            route = job(text)["modules"]["audio"]
            self.assertEqual(route["mode"], mode)
            self.assertEqual(route["generation_allowed"], mode.endswith("only"))

    def test_multilayer(self):
        route = job("飞行中头盔暴雨、雷声、恐慌、屏息、释然，不要配乐")
        audio = route["modules"]["audio"]
        self.assertEqual(set(audio["templates"]), {"rain","thunder","panic","hold","release"})
        self.assertIn("music", audio["exclude"])
        self.assertFalse({"48","49"} & {p["id"] for p in route["prompts"]})
        self.assertTrue({"motor","fan","tick"} <= set(job("空间站泵、无人机与计时器")["modules"]["audio"]["templates"]))
        self.assertTrue({"room","dive"} <= set(job("泳池潜水")["modules"]["audio"]["templates"]))
        self.assertTrue({"score","lift","impact"} <= set(job("水球升空落下，管弦配乐")["modules"]["audio"]["templates"]))

    def test_materials(self):
        result = job("Three.js 三维产品演示，办公椅转动，电机声", assets=["办公椅","unknownpart999"])
        modules = result["modules"]
        self.assertTrue(modules["catalog"]["candidates"])
        self.assertTrue(modules["simready"]["办公椅"])
        self.assertEqual(modules["unmatched_assets"], ["unknownpart999"])
        self.assertTrue(all(modules["motion"].values()))
        self.assertIn("motor", modules["audio"]["templates"])

    def test_invalid(self):
        score = audio_module("score")
        event = dict(id="s", start=0, end=30, template="tick", role="fx", description="手表")
        scene = dict(frames=30, fps=30, mode="design", events=[event])
        for change in ({"mode":"silent"}, {"exclude":["fx"]}, {"frames":29},
                       {"events":[event,event]}, {"events":[dict(event, keys=[dict(frame=3,pan=2)])]}):
            with self.assertRaises(ValueError):
                score.compile_plan(dict(scene, **change))

    def test_mix_positions(self):
        try:
            binary("ffmpeg")
            import numpy as np
        except (ImportError, ValueError):
            self.skipTest("Needs NumPy and FFmpeg")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with wave.open(str(root/"s.wav"), "wb") as f:
                f.setparams((1,2,48000,0,"NONE","NONE"))
                f.writeframes((np.sin(np.arange(2400)*.1)*9000).astype("<i2").tobytes())
            event = dict(id="s", start=1, end=29, template="motor", role="fx", loop=True,
                         description="电机", keys=[dict(frame=1,pan=-1),dict(frame=29,pan=1,occlusion=.6)])
            plan = audio_module("score").compile_plan(dict(frames=30, fps="30000/1001",
                                                        mode="design", events=[event]))
            audio_module("spatial_mix").render(plan,root,root/"out.wav")
            with wave.open(str(root/"out.wav")) as f:
                self.assertEqual(f.getnframes(),48048)
                x=np.abs(np.frombuffer(f.readframes(48048),"<i2").reshape(-1,2))
            self.assertFalse(x[:1601].any())
            self.assertGreater(x[:10000,0].sum(),x[:10000,1].sum())
            self.assertGreater(x[-10000:,1].sum(),x[-10000:,0].sum())
