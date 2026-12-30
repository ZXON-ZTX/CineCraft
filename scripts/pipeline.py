"""Execute media steps on explicit project inputs using the selected CineCraft modules."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from media_tools import new_output, save_json
from modules import ROOT, audio_module
from review_video import inspect
from select_prompts import select, parse_brief
from timeline import run as timeline_run


def execute(args):
    brief = parse_brief(args.brief.read_text(encoding="utf-8-sig"))
    selected = select(brief, args.stage)
    if selected["status"] != "ready":
        return selected
    policy = selected["modules"]["audio"]
    report = {"status": "checked", "selection": selected}
    if args.reference:
        if not args.probe_dir or args.probe_dir.exists():
            raise ValueError("拆片需要全新的 --probe-dir")
        subprocess.run([sys.executable, "-X", "utf8", ROOT / "scripts/reverse_video_probe.py",
                        args.reference.resolve(strict=True), "-o", args.probe_dir], check=True,
                       stdout=subprocess.DEVNULL)
        manifest = json.loads((args.probe_dir/"shots_manifest.json").read_text(encoding="utf-8"))
        required = ["storyboard.jpg", "VIDEO.md"] + [
            f"shots/shot_{s['index']:03}.jpg" for s in manifest["shots"]]
        if not manifest["shots"] or not all((args.probe_dir/f).stat().st_size for f in required):
            raise ValueError("拆片输出缺失，请重新检查源片与解码器")
        report["shots"] = manifest["shots"]
    if args.timeline:
        report["timeline"] = timeline_run(SimpleNamespace(action="check", project=args.timeline))
    mode = policy["mode"]
    if args.scene:
        scene = json.loads(args.scene.read_text(encoding="utf-8-sig"))
        if mode != "design" and scene["mode"] != mode:
            raise ValueError("声音时间线与简报约束不符")
        if mode == "design" and scene["mode"] == "silent":
            raise ValueError("静音交付需先同步更新简报")
        if not isinstance(scene.get("exclude", []), list):
            raise ValueError("exclude 必须为列表")
        scene["exclude"] = sorted(set(scene.get("exclude", [])) | set(policy["exclude"]))
        plan = audio_module("score").compile_plan(scene)
        report["audio_plan"] = plan
        report["audio_action"] = "verify_only" if not plan["tracks"] else "use_or_generate_stems"
        if args.stage == "deliver":
            for name, track in plan["tracks"].items():
                file = args.scene.resolve().parent / track.get("file", name + ".wav")
                if not file.is_file() or not file.stat().st_size:
                    raise ValueError(f"缺少实际分轨 {name}")
        if args.timeline:
            tl = report["timeline"]
            if (plan["frames"], plan["fps"]) != (tl["frames"], tl["fps"]):
                raise ValueError("视频与音频时间线不一致")
    if args.mix_out:
        if not args.scene or not policy["generation_allowed"] or not plan["tracks"]:
            raise ValueError("混音需要 make/revise 阶段和可用分轨")
        if args.mix_out.suffix.lower() != ".wav":
            raise ValueError("混音要求 WAV 路径")
        with new_output(args.mix_out) as dest:
            audio_module("spatial_mix").render(plan, args.scene.resolve().parent, dest)
        report["mixed"] = args.mix_out.name
    if args.stage in ("review", "deliver") and not args.video:
        raise ValueError("审片或交付时需要 --video 进行最终解码")
    if args.video:
        if args.stage == "deliver" and mode not in ("silent", "preserve") and not args.scene:
            raise ValueError("有声交付缺少 --scene 音频事件记录")
        timing = report.get("audio_plan") or report.get("timeline") or {}
        fps = Fraction(str(timing["fps"])) if timing else None
        report["review"] = inspect(SimpleNamespace(
            video=args.video, seconds=None, frames=timing.get("frames"), fps=fps, size=args.size,
            audio="silent" if mode == "silent" else "required",
            dynamic=args.dynamic or "layered" in selected["blocked"], mp4=args.mp4, freeze=.55))
        if report["review"]["errors"]:
            report["status"] = "repair_required"
        else:
            report["status"] = "human_review_pending"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--stage", required=True,
                        choices=["prepare", "plan", "make", "revise", "review", "deliver", "repair"])
    for name in ("reference", "probe-dir", "timeline", "scene", "mix-out", "video"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size")
    parser.add_argument("--dynamic", action="store_true")
    parser.add_argument("--mp4", action="store_true")
    options = parser.parse_args()
    try:
        if options.out.exists():
            raise ValueError("请使用新报告路径")
        result = execute(options)
        save_json(options.out, result)
        print(result["status"])
        if result["status"] == "repair_required":
            sys.exit(1)
    except (ValueError, KeyError, TypeError, OSError, ImportError, ZeroDivisionError,
            subprocess.SubprocessError) as exc:
        parser.error(str(exc))
