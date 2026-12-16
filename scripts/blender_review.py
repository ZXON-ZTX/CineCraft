"""Run inside Blender in background mode to inspect a trusted product scene."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frames", type=int, nargs="+")
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--width", type=int, default=1280)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background or args.out.exists():
        parser.error("仅使用 Blender 后台进程和全新的审片目录")
    if not 1 <= args.samples <= 4096 or not 64 <= args.width <= 8192:
        parser.error("采样范围 1–4096，宽度范围 64–8192")

    scene = bpy.context.scene
    lo, hi = scene.frame_start, scene.frame_end
    frames = sorted(set(args.frames or [lo, (lo + hi) // 2, hi]))
    if min(frames) < lo or max(frames) > hi or not scene.camera:
        parser.error("请先检查活动相机和帧范围")
    objects = [o for o in scene.objects if not o.hide_render]
    meshes = [o for o in objects if o.type == "MESH"]
    report = {
        "engine": scene.render.engine,
        "units": scene.unit_settings.system,
        "scale_length": scene.unit_settings.scale_length,
        "lights": sum(o.type == "LIGHT" for o in objects),
        "mesh_count": len(meshes),
        "negative_scale": [o.name for o in meshes if min(o.scale) < 0],
        "no_material": [o.name for o in meshes if not o.data.materials],
        "missing_images": [
            image.name for image in bpy.data.images
            if image.source == "FILE" and image.users and not image.packed_file
            and not Path(bpy.path.abspath(image.filepath, library=image.library)).is_file()
        ],
        "frames": [], "human_review": "pending",
    }
    # Only adjust this background process. Never save into the original file.
    scene.render.resolution_percentage = 100
    scene.render.resolution_y = max(1, round(scene.render.resolution_y * args.width /
                                             scene.render.resolution_x))
    scene.render.resolution_x = args.width
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_file_extension = True
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = args.samples
    if scene.use_nodes and scene.node_tree:
        for node in scene.node_tree.nodes:
            if node.type == "OUTPUT_FILE":
                node.mute = True

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp) / "preview"
        stage.mkdir()
        for frame in frames:
            scene.frame_set(frame)
            target = stage / f"frame-{frame:06}.png"
            scene.render.filepath = str(target.absolute())
            result = bpy.ops.render.render(write_still=True)
            if "FINISHED" not in result or not target.is_file() or not target.stat().st_size:
                raise RuntimeError(f"第 {frame} 帧渲染失败")
            report["frames"].append({"frame": frame, "png": target.name,
                                     "lens_mm": scene.camera.data.lens,
                                     "focus": scene.camera.data.dof.focus_distance})
        (stage / "review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
        stage.rename(args.out)


if __name__ == "__main__":
    main()
