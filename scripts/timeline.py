"""Frame-accurate CineCraft shot manifests with separate master audio."""
import argparse
import hashlib
from fractions import Fraction
import json
import math
import os
import shutil
import tempfile
from pathlib import Path

from media_tools import command, frames, new_output, probe, rate, save_json


def clip_info(source):
    video, audio, _ = probe(source, count=True)
    count = frames(video)
    if count <= 0:
        raise ValueError("镜头没有可解码帧")
    fps = rate(video)
    if video.get("r_frame_rate") not in (None, "0/0", str(fps), f"{fps}/1"):
        if Fraction(video["r_frame_rate"]) != fps:
            raise ValueError("先按目标帧率生成恒定帧率的工作片")
    return count, fps, audio is not None, video["width"], video["height"]


def relative(path, folder):
    try:
        return os.path.relpath(Path(path).resolve(strict=True), folder)
    except ValueError:  # Different Windows volumes
        return str(Path(path).resolve(strict=True))


def init(args, folder):
    cursor = 0
    shots = []
    for index, clip in enumerate(args.clips, 1):
        n, fps, audio, w, h = clip_info(clip)
        if audio and not (args.audio or args.silent):
            raise ValueError("素材含音轨，请指定 --audio 全片混音，或明确使用 --silent")
        if index == 1:
            project = {"version": 1, "fps": str(fps), "width": w, "height": h,
                       "audio": relative(args.audio, folder) if args.audio else None,
                       "shots": shots}
        if (fps, w, h) != (Fraction(project["fps"]), project["width"], project["height"]):
            raise ValueError("素材帧率或尺寸不一致，请先统一")
        shots.append({"id": f"S{index:03}", "start": cursor, "end": cursor + n,
                      "clip": relative(clip, folder), "entry": "cut", "exit": "cut"})
        cursor += n
    return project


def validate(project):
    if not isinstance(project, dict) or project.get("version") != 1:
        raise ValueError("不支持的时间线版本")
    fps = Fraction(str(project["fps"]))
    if fps <= 0 or not all(type(project[k]) is int and project[k] > 0 and project[k] % 2 == 0
                            for k in ("width", "height")):
        raise ValueError("帧率须为正数，宽高须为正偶数")
    shots = project["shots"]
    if not isinstance(shots, list) or not shots:
        raise ValueError("镜头列表不能为空")
    prev = None
    ids = set()
    for shot in shots:
        sid = shot["id"]
        if not isinstance(sid, str) or not sid.strip() or sid in ids:
            raise ValueError("镜头 ID 为空或重复")
        ids.add(sid)
        if not all(type(shot[k]) is int for k in ("start", "end")):
            raise ValueError(f"{sid} 需要整数帧")
        if shot["start"] != (prev["end"] if prev else 0) or shot["end"] <= shot["start"]:
            raise ValueError(f"{sid} 帧区间有空洞、重叠或长度错误")
        for key in ("entry", "exit"):
            state = shot[key]
            if state == "cut":
                continue
            if not isinstance(state, dict) or not state.get("subject") or not state.get("direction"):
                raise ValueError(f"{sid} 衔接需要 subject 和 direction")
            for coord in ("x", "y", "scale"):
                val = state[coord]
                if type(val) not in (int, float) or not math.isfinite(val):
                    raise ValueError(f"{sid} 衔接坐标无效")
                if coord == "scale" and val <= 0:
                    raise ValueError(f"{sid} scale 应为正数")
        if prev and prev["exit"] != shot["entry"]:
            raise ValueError(f"{prev['id']} → {sid} 接力元素或出入状态不一致")
        prev = shot
    return fps


def sources(project, folder, fps):
    for shot in project["shots"]:
        path = (folder / shot["clip"]).resolve(strict=True)
        n, actual, _, w, h = clip_info(path)
        if (n, actual, w, h) != (shot["end"]-shot["start"], fps, project["width"], project["height"]):
            raise ValueError(f"{shot['id']} 片段长度、帧率或尺寸不符")
        yield path


def target(project, args, fps):
    shots = project["shots"]
    if args.at is not None:
        parts = args.at.split(":")
        values = [Fraction(p) for p in parts]
        if len(parts) > 3 or min(values) < 0 or any(v >= 60 for v in values[1:]):
            raise ValueError("时间码格式为秒或 HH:MM:SS.sss")
        seconds = sum(v * 60**i for i, v in enumerate(reversed(values)))
        f = int(seconds * fps)
        index = next((i for i, s in enumerate(shots) if s["start"] <= f < s["end"]), None)
    else:
        index = next((i for i, s in enumerate(shots) if s["id"] == args.id), None)
    if index is None:
        raise ValueError("时间码越界或镜头 ID 不存在")
    return index


def encode_clip(source, fps, cache, count, size):
    options = ["-an", "-vf", "setsar=1,format=yuv420p", "-c:v", "libx264", "-r", str(fps),
               "-crf", "16", "-bf", "0", "-video_track_timescale", str(fps.numerator * 100)]
    digest = hashlib.sha256(json.dumps(options).encode())
    with source.open("rb") as data:
        for chunk in iter(lambda: data.read(1024 * 1024), b""):
            digest.update(chunk)
    target = cache / (digest.hexdigest() + ".mp4")
    reused = target.exists()
    if not reused:
        try:
            with new_output(target) as tmp:
                command("ffmpeg", "-v", "error", "-xerror", "-i", source, "-map", "0:V:0", *options, tmp)
                verify_clip(tmp, fps, count, size)
        except FileExistsError:
            # Another export may have published the same complete clip first.
            if not target.is_file():
                raise
            reused = True
    if reused:
        verify_clip(target, fps, count, size)
    return target, reused


def verify_clip(path, fps, count, size):
    video, _, _ = probe(path, count=True)
    if (frames(video) != count or rate(video) != fps or
            (video["width"], video["height"]) != size or video["codec_name"] != "h264"):
        raise ValueError(f"分段校验失败，请检查缓存 {path.name}")


def render(project, fps, paths, audio, output, folder):
    if output.suffix.lower() != ".mp4":
        raise ValueError("导出使用 .mp4")
    cache = folder / ".cinecraft-renders"
    cache.mkdir(exist_ok=True)
    size = (project["width"], project["height"])
    encoded, reused = [], []
    with new_output(output) as tmp, tempfile.TemporaryDirectory(dir=cache) as stage:
        for i, (shot, path) in enumerate(zip(project["shots"], paths)):
            file, cached = encode_clip(path, fps, cache, shot["end"] - shot["start"], size)
            # Fixed ASCII basenames keep the concat manifest independent of user paths.
            link = Path(stage) / f"part{i}.mp4"
            try:
                os.link(file, link)
            except OSError:
                shutil.copyfile(file, link)
            encoded.append(f"file '{link.name}'\n")
            if cached:
                reused.append(shot["id"])
        manifest = Path(stage) / "cuts.txt"
        manifest.write_text("".join(encoded), encoding="ascii")
        opts = ["-map", "0:v:0", "-an"]
        if audio:
            opts = ["-i", audio, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac",
                    "-ar", "48000", "-ac", "2", "-b:a", "256k"]
        # Container durations can be rounded at each concatenation. Restore the
        # exact CFR grid on the same timescale used by our no-B-frame segments.
        tick = fps.denominator * 100
        timestamps = f"setts=pts=N*{tick}:dts=N*{tick}:duration={tick}"
        command("ffmpeg", "-v", "error", "-xerror", "-f", "concat", "-safe", "1",
                "-i", manifest, *opts, "-c:v", "copy", "-bsf:v", timestamps,
                "-video_track_timescale", str(fps.numerator * 100), "-movflags", "+faststart", tmp)
        v, a, _ = probe(tmp, count=True)
        if frames(v) != project["shots"][-1]["end"] or rate(v) != fps or bool(a) != bool(audio):
            raise ValueError("导出后帧数、帧率或音轨校验失败")
    return reused



def run(args):
    folder = args.project.resolve().parent
    if args.action == "init":
        project = init(args, folder)
    else:
        project = json.loads(args.project.read_text(encoding="utf-8-sig"))
    fps = validate(project)
    shots = project["shots"]
    total = shots[-1]["end"]
    if args.action in ("plan", "replace"):
        j = target(project, args, fps)
        shot = shots[j]
        if args.action == "plan":
            return {"shot": shot, "render_frames": shot["end"] - shot["start"],
                    "check_neighbors": [s["id"] for s in shots[max(j-1,0):j+2] if s is not shot],
                    "locked": [s["id"] for s in shots if s is not shot], "master_audio": project.get("audio")}
        if args.out.resolve().parent != folder:
            raise ValueError("新版时间线请保存在原工程目录，以保留相对路径")
        shot["clip"] = relative(args.clip, folder)
    if args.action != "init":
        paths = list(sources(project, folder, fps))
    audio = project.get("audio")
    if audio:
        audio = (folder / audio).resolve(strict=True)
        _, stream, fmt = probe(audio)
        if not stream or abs(float(stream.get("duration") or fmt.get("duration", 0))-total/fps) > max(.05,1/fps):
            raise ValueError("全片混音与画面长度不符")
    if args.action == "init":
        save_json(args.project, project)
    if args.action == "replace":
        save_json(args.out, project)
    if args.action == "render":
        reused = render(project, fps, paths, audio, args.out, folder)
    return {"reused": reused if args.action == "render" else [], "shots": len(shots), "frames": total, "fps": str(fps), "seconds": float(total/fps)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "check", "plan", "replace", "render"):
        p = actions.add_parser(action)
        p.add_argument("project", type=Path)
        if action == "init":
            p.add_argument("clips", nargs="+")
            mix = p.add_mutually_exclusive_group()
            mix.add_argument("--audio")
            mix.add_argument("--silent", action="store_true")
        if action in ("plan", "replace"):
            location = p.add_mutually_exclusive_group(required=True)
            location.add_argument("--at")
            location.add_argument("--id")
        if action == "replace":
            p.add_argument("--clip", required=True)
        if action in ("replace", "render"):
            p.add_argument("--out", required=True, type=Path)
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, ZeroDivisionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
