"""No network or generation here. Select the sound policy and project material."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def policy(text, blocks):
    if "silent" in blocks or re.search(r"不要声音|不要音频|无声版|全程静音|完全静音|无配音无配乐无音效", text):
        return "silent", []
    if blocks.intersection({"ambient", "sound"}) or re.search(
            r"只用原声|仅原声|只保留原声|仅保留原音|保留原音轨|音轨不变|仅使用原声|已有完整混音|原声不动|不改声音", text):
        return "preserve", []
    excluded = {"music"} if "music" in blocks else set()
    for role, pattern in {
        "speech": r"无旁白|无配音|不要旁白|不要配音|不加旁白|无人声|禁用旁白|纯器乐",
        "music": r"禁配乐|不配乐|禁用配乐|不要背景音乐|无背景音乐",
        "fx": r"无音效|禁止音效|不要音效|不加音效",
        "ambience": r"无环境声|不要环境声|不加环境声",
    }.items():
        if re.search(pattern, text):
            excluded.add(role)
    for role, pattern in [("speech", r"仅旁白|只要旁白|仅配音|只要配音"),
                          ("music", r"仅配乐|只要配乐|只要音乐"),
                          ("fx", r"仅音效|只要音效")]:
        if re.search(pattern, text):
            if role in excluded:
                raise ValueError("请核对相互冲突的音轨要求")
            return role + "_only", sorted({"speech", "fx", "ambience", "music"} - {role})
    return "design", sorted(excluded)


def route(brief, stage, positive, blocks, tags):
    if brief.get("confirmed") is not True:
        return {"skill": "cine-audio", "mode": "await_confirmation", "generation_allowed": False}
    text = "，".join([brief["requirements"], brief.get("sound", "")]).lower()
    mode, excluded = policy(text, blocks)
    data = json.loads((ROOT / "references/projects.json").read_text(encoding="utf-8"))
    if len(data["projects"]) != 4 or sum(len(p["layers"]) for p in data["projects"]) != 13:
        raise ValueError("请修复 cine-audio 的项目与分轨模板库")
    result = {"skill": "cine-audio", "entry": str(ROOT / "SKILL.md"), "stage": stage,
              "mode": mode, "exclude": excluded, "templates": {}, "projects": {},
              "generation_allowed": stage in ("make", "revise") and mode not in ("silent", "preserve")}
    if mode in ("silent", "preserve") or stage == "status":
        return result
    patterns = {"score": "music", "room": "ambience", "rain": "ambience"}
    for project in data["projects"]:
        scene_match = re.search(project["match"], positive)
        for code, (label, pattern, prompt) in project["layers"].items():
            if patterns.get(code, "fx") in excluded:
                continue
            matched = re.search(pattern, positive)
            if code == "score":
                matched = "music" in tags or mode == "music_only"
            if code == "room" and scene_match:
                matched = True
            if matched:
                result["templates"][code] = {"name": label, "adapt": prompt}
                result["projects"][project["id"]] = project["brief"]
    if "speech" not in excluded and (mode == "speech_only" or re.search(r"旁白|人声|配音|对白|narration", positive)):
        result["templates"]["dialogue"] = {"adapt": "以确认的台词与声音逐角色单独录制干轨，核对时长和读音。"}
    if not result["templates"]:
        result["adapt_to_scene"] = True
        for project in data["projects"]:
            for code, (label, _, prompt) in project["layers"].items():
                if code in ("tick", "impact") and "fx" not in excluded:
                    result["templates"][code] = {"name": label, "adapt": prompt}
                    result["projects"][project["id"]] = project["brief"]
    return result
