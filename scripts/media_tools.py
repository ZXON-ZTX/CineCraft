"""Local video utilities shared by CineCraft commands."""
from fractions import Fraction
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from contextlib import contextmanager


def binary(name):
    folder = os.environ.get("CINECRAFT_FFMPEG_DIR")
    executable = shutil.which(name, path=folder)
    if not executable:
        raise ValueError(f"找不到 {name}，请设置 PATH 或 CINECRAFT_FFMPEG_DIR")
    return executable


def command(name, *args):
    result = subprocess.run([binary(name), *map(str, args)], capture_output=True,
                            encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError(f"{name} 失败，退出码 {result.returncode}")
    return result


def probe(path, count=False):
    source = Path(path).resolve(strict=True)
    opts = ["-count_frames"] if count else []
    raw = command("ffprobe", "-v", "error", *opts, "-show_streams", "-show_format",
                  "-of", "json", source)
    data = json.loads(raw.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    return video, audio, data.get("format", {})


def frames(video):
    if not video:
        raise ValueError("缺少视频流")
    return int(video.get("nb_read_frames") or video.get("nb_frames") or 0)


def rate(video):
    fps = video.get("avg_frame_rate", "0/0")
    if fps == "0/0":
        fps = video.get("r_frame_rate", "0/0")
    if fps == "0/0" or Fraction(fps) <= 0:
        raise ValueError("无法确定帧率")
    return Fraction(fps)


@contextmanager
def new_output(target):
    """Publish only complete new files. Never replace a concurrent writer's result."""
    target = Path(target).absolute()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"文件已存在，请使用新版本名 {target.name}")
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        temp = Path(folder) / target.name
        yield temp
        if not temp.stat().st_size:
            raise ValueError("输出为空")
        if os.name == "nt":
            temp.rename(target)
        else:
            os.link(temp, target)


def save_json(path, data):
    with new_output(path) as tmp:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
