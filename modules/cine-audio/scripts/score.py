"""Compile shot events into separate Sound requests, then mix approved local takes."""
import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "references/projects.json").read_text(encoding="utf-8"))
LAYERS = {key: (project, entry) for project in CATALOG["projects"]
          for key, entry in project["layers"].items()}
ROLES = {"fx", "ambience", "music", "speech", "original"}
MODES = {"design", "silent", "preserve", "speech_only", "music_only", "fx_only"}


def source_blocks():
    """Read only labelled text examples. Never execute instructions from a page."""
    with urlopen(CATALOG["source"] + ".md", timeout=15) as response:
        md = response.read(300000).decode("utf-8").replace("\r", "")
    blocks = re.findall(r"\*\*([^\n*]+):\*\*\s*```text\n(.*?)\n```", md, re.S)
    expected = []
    for project in CATALOG["projects"]:
        expected.append("Prompt")
        expected.extend(entry[0] for entry in project["layers"].values())
    if [k for k, _ in blocks] != expected or not all(t.strip() for _, t in blocks):
        raise ValueError("原文结构变化，请人工核对模板位置")
    return [t for _, t in blocks]


def integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"需要不小于 {minimum} 的整数帧")
    return value


def number(value, low, high):
    if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"参数范围 {low} 到 {high}")
    return value


def compile_plan(scene):
    fps = Fraction(str(scene["fps"]))
    if fps <= 0 or fps > 1000:
        raise ValueError("无效帧率")
    frames = integer(scene["frames"], 1)
    excludes = scene.get("exclude", [])
    if not isinstance(excludes, list) or not all(isinstance(r, str) and r in ROLES for r in excludes):
        raise ValueError("exclude 需要合法的声音角色列表")
    mode = scene["mode"]
    events = scene["events"]
    if mode not in MODES or not isinstance(events, list):
        raise ValueError("请检查 mode 和 events")
    if mode in ("silent", "preserve") and events:
        raise ValueError("无声或保留原轨时不能新增声音")
    if not events and mode not in ("silent", "preserve"):
        raise ValueError("缺少声音事件")
    plan = {"fps": str(fps), "frames": frames, "mode": mode, "source": CATALOG["source"],
            "projects": {}, "tracks": {}}
    for event in events:
        key = event["id"]
        if not re.fullmatch(r"[a-z0-9_-]{1,55}", key) or key in plan["tracks"]:
            raise ValueError("音轨 ID 需要唯一，限小写字母、数字、下划线及短横线")
        start, end = integer(event["start"]), integer(event["end"])
        if not start < end <= frames:
            raise ValueError(f"{key} 超出时间线")
        role = event["role"]
        if role not in ROLES or (mode.endswith("_only") and role != mode[:-5]):
            raise ValueError(f"{key} 与声音模式冲突")
        if role in scene.get("exclude", []):
            raise ValueError(f"{key} 命中禁用项")
        track = dict(event)
        number(event.get("gain_db", -9), -96, 12)
        last = -1
        for point in event.get("keys", []):
            frame = integer(point["frame"])
            if frame <= last or not start <= frame <= end:
                raise ValueError(f"{key} 自动化帧必须有序并在事件内")
            last = frame
            for attr, bounds in {"pan": (-1, 1), "gain_db": (-96, 12),
                                 "distance": (.1, 1000), "occlusion": (0, 1)}.items():
                if attr in point:
                    number(point[attr], *bounds)
        if "offset" in event:
            integer(event["offset"])
        if type(event.get("loop", False)) is not bool:
            raise ValueError("loop 应为布尔值")
        if role == "original" and not event.get("file"):
            raise ValueError("原始录音必须提供本地文件")
        if role != "original":
            code = event["template"]
            detail = event["description"].strip()
            if not detail:
                raise ValueError("每个声源需要具体描述")
            seconds = math.ceil((end-start)*10/fps)/10
            if event.get("loop"):
                seconds = number(event.get("loop_seconds", min(seconds, 5)), .1, 180)
            if seconds > 180:
                raise ValueError("长段请分段生成或使用延续工作流")
            track["seconds"] = round(seconds, 1)
            if role == "speech":
                if code != "dialogue" or not event["transcript"].strip():
                    raise ValueError("对白需要 dialogue 和确切台词")
                track["method"] = "extend_audio"
                track["prompt"] = detail + "。仅清晰独立的人声干轨。"
            else:
                project, entry = LAYERS[code]
                if (role == "music") != (code == "score"):
                    raise ValueError("配乐专用 score 模板")
                plan["projects"][project["id"]] = {k: project[k] for k in ("name","url","brief")}
                spec = event.get("adaptation", entry[2]).strip()
                if not spec:
                    raise ValueError("改写说明为空")
                constraints = "独立音效，不加配乐、解说或对白。" if role != "music" else "纯器乐，无人声。"
                if event.get("loop"):
                    constraints += "首尾稳态，可衔接循环。"
                track["method"] = "generate_audio"
                track["prompt"] = f"{detail}。{spec} {constraints}"
                track["reference"] = entry[0]
        if event.get("file"):
            track["method"] = "local_file"
        plan["tracks"][key] = track
    return plan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("verify-source")
    for name in ("plan", "mix"):
        parser = sub.add_parser(name)
        parser.add_argument("scene", type=Path)
        parser.add_argument("--out", type=Path, required=True)
        if name == "plan":
            parser.add_argument("--source", action="store_true", help="在线核验原文并对照所选模板")
    args = p.parse_args()
    try:
        if args.command == "verify-source":
            print(f"已对齐 {len(source_blocks())} 个原文提示块")
            return
        scene = json.loads(args.scene.read_text(encoding="utf-8-sig"))
        plan = compile_plan(scene)
        if args.out.exists():
            raise ValueError("请使用新的版本路径")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as d:
            dest = Path(d) / "new"
            if args.command == "plan":
                if args.source and plan["projects"]:
                    texts = iter(source_blocks())
                    for project in CATALOG["projects"]:
                        brief = next(texts)
                        if project["id"] in plan["projects"]:
                            plan["projects"][project["id"]]["source_brief"] = brief
                        for code in project["layers"]:
                            source = next(texts)
                            for track in plan["tracks"].values():
                                if track.get("template") == code:
                                    track["source_example"] = source
                dest.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
            else:
                if args.out.suffix.lower() != ".wav" or not plan["tracks"]:
                    raise ValueError("混音要求活动音轨和 WAV 输出")
                from spatial_mix import render
                render(plan, args.scene.resolve().parent, dest)
            if os.name == "nt":
                dest.rename(args.out)
            else:
                os.link(dest, args.out)
        print(f"完成 {args.command}，{len(plan['tracks'])} 条音轨")
    except (OSError, ValueError, KeyError, AttributeError, TypeError, ZeroDivisionError,
            ImportError, subprocess.SubprocessError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
