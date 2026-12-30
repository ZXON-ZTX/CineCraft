"""Offline stereo compositor. Panning and filtering, not measured HRTF."""
from fractions import Fraction
import os
import shutil
import subprocess
import wave

import numpy as np

RATE = 48000


def read(path, samples, lowpass=False):
    ffmpeg = shutil.which("ffmpeg", path=os.environ.get("CINECRAFT_FFMPEG_DIR"))
    if not ffmpeg:
        raise ValueError("需要 FFmpeg")
    args = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", str(path.resolve(strict=True)),
            "-map", "0:a:0", "-t", str(samples/RATE)]
    if lowpass:
        args.extend(["-af", "lowpass=f=900:p=2"])
    result = subprocess.run([*args, "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
                            capture_output=True)
    if result.returncode or not result.stdout:
        raise ValueError(f"音轨解码失败 {path.name}")
    x = np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2)
    if not np.isfinite(x).all():
        raise ValueError("音轨有非有限采样")
    return x


def fit(x, count, loop):
    if len(x) < 2:
        raise ValueError("音轨为空或偏移超过素材长度")
    if len(x) >= count:
        return x[:count].copy()
    y = np.zeros((count, 2), dtype=np.float32)
    y[:len(x)] = x
    if not loop:
        if count - len(x) > RATE // 20:
            raise ValueError("音频短于事件，请调整结束帧或使用可循环素材")
        return y
    overlap = min(960, len(x)//4)
    fade = np.linspace(0, 1, overlap)[:, None]
    for start in range(len(x)-overlap, count-overlap, len(x)-overlap):
        y[start:start+overlap] *= 1-fade
        y[start:start+overlap] += x[:overlap]*fade
        n = min(count-start, len(x))
        y[start+overlap:start+n] = x[overlap:n]
    return y


def render(plan, folder, dest):
    fps = Fraction(plan["fps"])

    def sample(frame):
        return round(frame * RATE / fps)

    length = sample(plan["frames"])
    master = np.zeros((length, 2), dtype=np.float32)
    # Mix speech last, after lowering music under its scheduled intervals.
    speech = [e for e in plan["tracks"].values() if e["role"] == "speech"]
    for key, event in plan["tracks"].items():
        start, end = sample(event["start"]), sample(event["end"])
        size = end-start
        path = folder / event.get("file", key+".wav")
        offset = sample(event.get("offset", 0))
        loop = event.get("loop", False)
        y = fit(read(path, size+offset)[offset:], size, loop)
        keys = event.get("keys", [])

        def curve(name, default):
            points = [(sample(k["frame"])-start, k[name]) for k in keys if name in k]
            if not points:
                return np.full(size, default, dtype=np.float32)
            times, values = zip(*points)
            return np.interp(np.arange(size), times, values).astype(np.float32)

        gain = 10**(curve("gain_db", 0)/20 + event.get("gain_db", -9)/20)
        gain /= np.maximum(1, curve("distance", 1))
        if any("occlusion" in k for k in keys):
            occ = curve("occlusion", 0)[:, None]
            dull = fit(read(path, size+offset, True)[offset:], size, loop)
            y = y*(1-occ) + .66*dull*occ
        if any("pan" in k for k in keys):
            pan = (curve("pan", 0)+1)*np.pi/4
            mono = y.mean(axis=1)
            y = np.column_stack((mono*np.cos(pan), mono*np.sin(pan)))
        if event["role"] == "music" and speech:
            duck = np.ones(size, dtype=np.float32)
            for line in speech:
                a, b = sample(line["start"])-start, sample(line["end"])-start
                lo, hi = max(0,a-4800), min(size,b+12000)
                if hi > lo:
                    np.minimum(duck[lo:hi], np.interp(np.arange(lo,hi), [a-4800,a,b,b+12000],
                                                     [1,.32,.32,1]), out=duck[lo:hi])
            gain *= duck
        edge = min(192, size//2)
        if edge:
            gain[:edge] *= np.linspace(0,1,edge)
            gain[-edge:] *= np.linspace(1,0,edge)
        master[start:end] += y*gain[:,None]
    peak = float(np.abs(master).max())
    if not np.isfinite(peak) or peak < .00001:
        raise ValueError("混音静音或无效")
    master *= min(1, .84/peak)
    with wave.open(str(dest), "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", "NONE"))
        f.writeframes((master*32767).round().astype("<i2").tobytes())
