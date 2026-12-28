"""Select local production manuals for one confirmed shot. Never execute a skill."""
import os
from pathlib import Path
import re


# One stack per shot. Keep UI recording, editing and framework-specific work intact.
STACKS = {
    "blender": r"blender|bpy|\.blend\b|cycles|eevee",
    "remotion": r"remotion",
    "hyperframes": r"hyperframes?",
    "threejs": r"three\.?js|webgl|canvas|画布动画",
    "moderngl": r"moderngl|opengl|glsl|着色器|shader",
    "cpp": r"c\+\+",
    "python2d": r"manim|matplotlib|pillow|cairo|python\s*(?:2d|二维)",
}
NANO = {"blender", "python2d", "moderngl", "threejs", "cpp"}
# The director's full catalog remains addressable for unusual assets and art directions.
SPECIALISTS = frozenset("""
animation archviz asset-optimization blender-modeler camera-cinematography character-archetypes
character-artist cloth-sim collision-proxy compositing creature-artist environment-artist
export-pipeline geometry-nodes godot-export hair-groom hard-surface lighting lod-pipeline
lookdev materials meshy-3d physics-sim procedural-modeling prop-artist qa-review rendering
retopology rigging scene-assembly sculpting set-dressing texture-workflow unity-export
unreal-export uv-workflow vegetation-artist vehicle-artist vfx-fx
analog-found-footage-horror anime-style apocalypse-worlds biome-worlds body-horror-style
brutalist-mood cartoon-style chibi-style comic-book-style cosmic-eldritch-horror
cozy-wholesome-mood dark-gritty-mood dream-surreal-mood dream-weirdcore-style fantasy-worlds
folk-horror-style frutiger-aero-style hand-painted-style hd-2d-style historical-worlds
horror-style indie-horror-aesthetics isometric-style liminal-space-style lowpoly-style
manga-style mascot-puppet-horror minimalist-style neon-retrofuturism noir-style painterly-style
pixel-art-style psx-horror-style realistic-style retro-16bit-style retro-8bit-style
sci-fi-punk-worlds stop-motion-craft-style stylized-style vector-style visual-console-eras voxel-style
genre-action-combat genre-card-party-idle genre-metroidvania-roguelike genre-narrative-vn
genre-open-world-sandbox genre-puzzle-platformer genre-racing-sports genre-rpg genre-shooter
genre-soulslike genre-stealth genre-strategy-sim genre-survival
""".split())

# High-confidence shortcuts. Use the director for the long tail, not a bulk read.
SIGNALS = {
    "realistic-style": r"写实|拟真|photoreal",
    "stylized-style": r"风格化|stylized",
    "anime-style": r"二次元|赛璐璐|anime",
    "lowpoly-style": r"低多边形|low.?poly",
    "vehicle-artist": r"汽车|赛车|车辆|列车|火车|飞船|载具|vehicle",
    "environment-artist": r"街道|森林|地形|山谷|城市|环境搭建|environment",
    "archviz": r"建筑|室内|archviz",
    "vegetation-artist": r"植被|树木|草丛",
    "character-artist": r"人物|角色|人体|character",
    "creature-artist": r"生物建模|怪物|creature",
    "hard-surface": r"硬表面|机械|镜组|工业|齿轮|hard.surface",
    "prop-artist": r"道具|家具|产品|商品|product",
    "geometry-nodes": r"几何节点|geometry nodes",
    "uv-workflow": r"uv展开|展uv|\buv\b",
    "texture-workflow": r"贴图|纹理|texture",
    "rigging": r"骨骼|绑定|rigging",
    "cloth-sim": r"布料|衣物|cloth",
    "hair-groom": r"毛发|头发",
    "physics-sim": r"碰撞|物理模拟|刚体|破碎|动力学|physics",
    "vfx-fx": r"烟雾|火焰|粒子|烟尘|vfx",
    "animation": r"动画|运动|行驶|转动|旋转|拆解|分离|步态|animation",
    "compositing": r"合成|调色|composit",
    "export-pipeline": r"导出模型|fbx|gltf|glb|usdz?",
}
PHOTO = r"参考图|参考照片|概念图|对照照片|match (?:a |the )?(?:photo|image)"


def choose_stack(brief, positive, tags, blocks):
    stack = brief.get("stack", "auto")
    if not isinstance(stack, str) or stack not in {*STACKS, "auto", "native"}:
        raise ValueError("不支持的 stack，见 references/18-production.md")
    extra = brief.get("blender_skills", [])
    if not isinstance(extra, list) or any(not isinstance(k, str) or k not in SPECIALISTS for k in extra):
        raise ValueError("blender_skills 只能指定 Blender Skills 包内的专项名称")
    # Blender may be the application on screen, not the renderer.
    if re.search(r"(?:只|仅)(?:做|需|要)?(?:剪辑|剪切|剪现有|剪已有|做后期)|(?:只|仅)用已有(?:素材|录屏)|edit only", positive):
        tags.discard("capture")
        blocks.add("capture")
        if stack == "auto":
            stack = "native"
    recording = r"blender\s*(?:操作|界面|软件)?(?:录屏|实录)|录制\s*blender\s*(?:操作|界面)"
    if re.search(recording, positive):
        tags.update({"demo", "capture"} - blocks)
        if stack == "auto":
            stack = "native"
    if stack == "auto":
        stack = next((k for k, rx in STACKS.items() if re.search(rx, positive)), None)
        if not stack:
            if extra and "blender" not in blocks:
                stack = "blender"
            elif "blender" in tags and "blender" not in blocks:
                stack = "blender" if re.search(r"写实|拟真|精细建模|微距质感|photoreal", positive) else "threejs"
            elif re.search(r"三维|3d|webgpu|ammo\.js|tsl textures|立体奇幻|刚体碰撞", positive) and not re.search(r"纯二维|纯2d", positive):
                stack = "threejs"
            elif re.search(r"纯代码|代码动画|程序化动画|代码视频|代码生成视频|用代码|code2video|二维动画|2d动画|anime\.js|tween\.js", positive):
                stack = "remotion"
            else:
                stack = "native"
    if stack == "blender" and "blender" in blocks:
        stack = "native"
    if stack == "blender":
        tags.add("blender")
    else:
        tags.discard("blender")  # A Three.js 3D shot must not receive Blender prompt 47.
    return stack


def preferred_tools(brief, stage, positive, stack, blocks):
    """Recommend roles separately from the shot's primary renderer."""
    if stack == "native" or stage == "status":
        return None
    text = "，".join(brief.get(k, "") for k in ("requirements", "sound")).lower()
    tools = []
    spatial = stack == "blender" or (
        stack in {"threejs", "remotion", "hyperframes"}
        and re.search(r"三维|3d|three\.?js|webgl|webgpu|ammo\.js|tsl textures|立体奇幻|刚体碰撞", positive)
        and not re.search(r"纯二维|纯2d", text))
    if spatial and stack != "blender":
        tools.extend(["Three.js", "TSL Textures"])
        if re.search(r"碰撞|摩擦力|重力|刚体|物理模拟|动力学|gravity|collision|friction|physics|ammo\.js", positive):
            tools.append("Ammo.js")
    if stack in {"threejs", "remotion", "hyperframes"}:
        tools.extend(["Anime.js", "Tween.js"])
    if not blocks.intersection({"silent", "ambient", "sound"}) and not re.search(
            r"无音效|不要音效|仅旁白|仅配音|只用原声|不要声音|无声|静音|不要音频", text):
        tools.append("SuperCollider")
    if stack != "hyperframes":
        tools.append("Remotion")
    tools.append("FFmpeg")
    tools = [name for name in tools if not re.search(
        r"(?:不要|不用|禁用|禁止|不使用|无需|without |no )\s*" + re.escape(name.lower()), text)]
    result = {"preferred": tools}
    if spatial:
        result["assets_first"] = ["project", "local_cache", "nvidia/simready-assets"]
        result["search"] = "scripts/simready.py"
    return result


def skill_roots():
    # Preserve the lexical parent for junctions. Also support running from their real target.
    local = Path(__file__).absolute().parents[2]
    codex = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills"
    return list(dict.fromkeys([local, codex, Path.home() / ".agents" / "skills"]))


def production(brief, stage, positive, stack, blocks):
    if stack not in NANO or stage == "status":
        return None
    if stack != "blender" and ("nano" in blocks or stage in {"prepare", "review", "deliver"}):
        return None
    files, missing = [], []
    roots = skill_roots()

    def handbook(skill, references=()):
        root = next((r for r in roots if (r / skill / "SKILL.md").is_file()), roots[0])
        for rel in ["SKILL.md", *references]:
            path = root / skill / rel
            if path.is_file():
                files.append(os.path.normpath(path))
            else:
                missing.append(skill + "/" + rel)

    if stack == "blender":
        refs = ["../references/asset-pipeline.md"]
        if re.search(PHOTO, positive):
            refs += ["../references/reference-image-match.md",
                     "../references/reference-analysis-template.md",
                     "../references/visual-match-checklist.md"]
        if stage in {"review", "deliver"}:
            refs.append("../references/validation-checklist.md")
        handbook("blender-director", refs)
    if stage in {"plan", "make", "revise", "repair"} and "nano" not in blocks:
        refs = [f"references/{stack}.md"]
        if not blocks.intersection({"silent", "ambient", "sound"}) and re.search(
                r"程序化音效|合成音效|procedural audio", positive):
            refs.append("references/audio.md")
        handbook("nano-code2video", refs)
    if stack == "blender":
        if stage in {"review", "deliver"}:
            specialists = ["lookdev", "qa-review"]
        elif stage == "prepare":
            specialists = ["rendering"]
        else:
            specialists = [k for k, rx in SIGNALS.items() if re.search(rx, positive)]
            specialists.extend(brief.get("blender_skills", []))
            if not specialists:
                specialists.append("blender-modeler")
            specialists.extend(["materials", "camera-cinematography", "lighting", "rendering"])
        for name in dict.fromkeys(specialists):
            handbook(name)
    return {"stack": stack, "priority": "quality_first", "read": files, "missing": missing}
