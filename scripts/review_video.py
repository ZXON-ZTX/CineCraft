"""Decode the delivery, compare it with the brief and flag scenes for human review."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess

from media_tools import binary, probe, rate, save_json


def inspect(args):
    source = args.video.resolve(strict=True)
    v, a, fmt = probe(source)
    if not v:
        raise ValueError("未找到视频流")
    fps = rate(v)
    errors, cues = [], []
    cmd = [binary("ffmpeg"), "-hide_banner", "-nostdin", "-nostats", "-xerror",
           "-progress", "pipe:2", "-i", str(source), "-map", f"0:{v['index']}",
           "-vf", f"blackdetect=d=0.2:pix_th=0.08,freezedetect=n=-52dB:d={args.freeze}",
           "-fps_mode", "passthrough"]
    if a:
        cmd += ["-map", f"0:{a['index']}", "-af",
                "silencedetect=n=-45dB:d=1.5,ebur128=peak=true:framelog=verbose"]
    cmd += ["-f", "null", "-"]
    decoded, freeze_start, silence_start = 0, None, None
    loudness, peak = None, None
    with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace") as proc:
        for line in proc.stderr:
            progress = re.fullmatch(r"frame=(\d+)\s*", line)
            if progress:
                decoded = int(progress[1])
            if "black_start:" in line:
                m = re.search(r"black_start:([\d.e+-]+) black_end:([\d.e+-]+)", line)
                if m:
                    cues.append(["black", float(m[1]), float(m[2])])
            if "lavfi.freezedetect.freeze_start:" in line:
                freeze_start = float(line.split()[-1])
            if "lavfi.freezedetect.freeze_end:" in line and freeze_start is not None:
                cues.append(["freeze", freeze_start, float(line.split()[-1])])
                freeze_start = None
            if "silence_start: " in line:
                silence_start = float(line.split()[-1])
            if "silence_end: " in line and silence_start is not None:
                cues.append(["silence", silence_start, float(line.split("silence_end: ")[1].split()[0])])
                silence_start = None
            m = re.search(r"^\s*(I|Peak):\s+(-?\d+\.?\d*|-inf)\s+(LUFS|dBFS)", line)
            if m:
                value = float(m[2]) if m[2] != "-inf" else None
                if m[1] == "I":
                    loudness = value
                else:
                    peak = value
        if proc.wait() or decoded < 1:
            errors.append("解码失败或文件中断")
    duration = float(v.get("duration") or fmt.get("duration") or decoded/fps)
    if freeze_start is not None:
        cues.append(["freeze", freeze_start, duration])
    if silence_start is not None:
        cues.append(["silence", silence_start, duration])
    if v.get("nb_frames") and decoded != int(v["nb_frames"]):
        errors.append("解码帧数与容器声明不一致")
    if args.frames is not None and args.frames != decoded:
        errors.append("解码帧数与约定不符")
    if args.seconds and abs(args.seconds - duration) > 1/float(fps) + .001:
        errors.append("时长与约定相差超过一帧")
    if args.size and args.size != f"{v['width']}x{v['height']}":
        errors.append("画面尺寸不符")
    if args.fps and abs(float(fps - args.fps)) > .0001:
        errors.append("平均帧率不符")
    if args.audio != "auto" and bool(a) != (args.audio == "required"):
        errors.append("音轨存在性不符合约定")
    if args.mp4:
        if "mp4" not in fmt["format_name"] or v["codec_name"] != "h264" or v["pix_fmt"] != "yuv420p":
            errors.append("需要 MP4、H.264 与 yuv420p")
        if a and (a["codec_name"] != "aac" or a.get("sample_rate") != "48000" or a.get("channels") != 2):
            errors.append("需要 AAC 48kHz 立体声")
    if a:
        if args.audio == "required" and peak is None:
            errors.append("音轨静音或无法测量真峰值")
        if peak is None or loudness is None:
            cues.append(["audio_unmeasured_or_silent", 0, duration])
        elif peak > -.5:
            cues.append(["true_peak_above_-0.5", 0, duration])
        if a.get("duration"):
            start_diff = float(a.get("start_time", 0)) - float(v.get("start_time", 0))
            end_diff = start_diff + float(a["duration"]) - duration
            if max(abs(start_diff), abs(end_diff)) > max(.08, 2/float(fps)):
                cues.append(["check_audio_offsets", 0, duration])
    if args.dynamic and any(c[0] == "freeze" for c in cues):
        errors.append("连续动态要求下检出停帧候选，需复查")
    return {"video": source.name, "technical_status": "failed" if errors else "decoded",
            "frames": decoded, "seconds": duration, "fps": str(fps),
            "size": [v["width"], v["height"]], "video_codec": v["codec_name"],
            "pixel_format": v["pix_fmt"], "audio": a and a["codec_name"],
            "sample_rate": a and a.get("sample_rate"), "channels": a and a.get("channels"),
            "integrated_lufs": loudness, "true_peak_dbtp": peak,
            "errors": errors, "review_ranges_seconds": sorted(cues, key=lambda c:c[1]),
            "human_review": "pending"}


def positive(s):
    value = float(s)
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("需要正数")
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--seconds", type=positive)
    p.add_argument("--frames", type=int)
    p.add_argument("--fps", type=Fraction)
    p.add_argument("--size", help="1920x1080")
    p.add_argument("--audio", choices=["auto", "silent", "required"], default="auto")
    p.add_argument("--mp4", action="store_true", help="核对默认成片编码")
    p.add_argument("--dynamic", action="store_true")
    p.add_argument("--freeze", type=positive, default=.55)
    args = p.parse_args()
    if args.frames is not None and args.frames <= 0:
        p.error("帧数应为正整数")
    if args.fps is not None and args.fps <= 0:
        p.error("帧率应为正数")
    if args.size and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", args.size):
        p.error("尺寸应为宽x高")
    try:
        report = inspect(args)
        if args.out:
            save_json(args.out, report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError) as exc:
        p.error(str(exc))
    raise SystemExit(1 if report["errors"] else 0)


if __name__ == "__main__":
    main()
