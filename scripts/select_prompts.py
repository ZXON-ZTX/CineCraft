"""Choose the current production step from an explicitly confirmed CineCraft brief."""
import argparse
import json
from pathlib import Path
import re
import sys

if __package__:
    from .modules import ROOT, audio_module, resolve
    from .production import choose_stack, preferred_tools, production
else:
    from modules import ROOT, audio_module, resolve
    from production import choose_stack, preferred_tools, production

RESOURCES = Path(__file__).resolve().parents[1] / "resources"
STAGES = "prepare plan make review revise repair status deliver".split()

# Primary style defines task defaults. An accent contributes motion, not a new brief.
STYLES = {
    "观察纪实": ("follow", "sound"), "人物口述": ("focus", "sound text"),
    "诗意散文": ("glide", ""), "看台群像": ("glide", "sound"),
    "赛事高燃": ("rush", "beat music"), "赛季回望": ("type", "text type"),
    "实测答辩": ("focus", "demo capture text"), "场景叙事": ("follow", "demo capture"),
    "极简发布": ("focus", "demo launch capture text"), "微距质感": ("sweep", "launch"),
    "生活方式": ("glide", "launch"), "图形动效": ("explode", "launch text"),
    "证据导向": ("focus", "text"), "机制动画": ("explode", "text"),
    "问题驱动": ("focus", "text"), "板书推演": ("trace", "text"),
    "生活类比": ("follow", "text"), "空间剖面": ("explode", "text"),
    "手绘日常": ("glide", ""), "剪纸寓言": ("glide", ""),
    "立体奇幻": ("rush", "blender"), "结论先行": ("type", "mobile text type"),
    "悬念反转": ("rush", "mobile"), "访谈精剪": ("focus", "mobile sound text"),
    "新闻播报": ("type", "sound text"), "亲切讲师": ("focus", "sound text"),
    "虚拟主持": ("glide", "sound"), "歌词排版": ("type", "music beat text type"),
    "节拍视觉": ("pulse", "music beat"), "叙事 MV": ("follow", "music beat"),
    "几何构成": ("explode", "logo"), "材质显影": ("sweep", "logo"),
    "手写笔触": ("trace", "logo"), "悬疑预告": ("focus", "launch"),
    "史诗群像": ("glide", "launch music"), "克制写实": ("follow", ""),
}
KEYWORDS = {
    "launch": r"宣传片|产品广告|商品广告|产品与商业广告|发布片|品牌片|产品宣传|promo|commercial",
    "demo": r"软件|界面|功能演示|实录|操作过程|录屏|交互|demo|screencast",
    "capture": r"capture|光标|指针|点击|录屏|实录",
    "blender": r"blender|(?<![.\d])3d|三维|立体建模|写实建模|物理材质|pbr",
    "logo": r"logo|标志演绎|品牌标识", "type": r"逐字|打字|动态排字|打字机",
    "vertical": r"竖屏|竖版|9[:：]16|vertical", "mobile": r"手机|移动端|短视频",
    "sound": r"旁白|配音|音效|声音|同期声|现场声|摩擦声|有声|audio",
    "music": r"音乐|配乐|背景乐|bgm|music|\bmv\b", "beat": r"卡点|节拍|对拍|bpm",
    "text": r"字幕|文案|标题|文字|排版|captions", "reference": r"参考片|拉片|参考视频|逐镜|reference",
    "remake": r"复刻|重构动作|同款|换主体", "layered": r"静图分层|图片动起来|分层动画|照片动画",
    "hyperframes": r"hyperframes?", "lint": r"lint|检查时间属性", "error": r"报错|渲染失败|error",
    "black": r"黑屏|黑帧", "notes": r"反馈|时间码|修改意见|第.{1,5}秒|\d+:\d+",
    "small": r"只改|仅改|微调|单点", "pace": r"快一点|提速|太长|节奏调整|缩短|太慢",
    "compare": r"比较|对比|前后|a/b|compare", "alternatives": r"开场候选|开场小样|多版开头",
    "endcard": r"片尾|收尾", "long": r"断点|隔夜|长任务|续作", "timeline": r"时间线|时间轴",
    "library": r"动效库|资产库|复用", "extract": r"提取动效|动作入库", "save": r"收藏镜头|保存动效",
    "explain": r"解释工程|讲解工程", "project": r"交付工程|可编辑|源文件|工程交接",
    "summary": r"交付记录|总结|交付报告", "external": r"外部组件|第三方组件",
    "fresh": r"独立复核|陌生观众", "parallel": r"并行分工|子代理",
}
NEG = r"(?:不需要|不允许|不要|禁止|不加|不做|不用|无需|拒绝|无(?!人机|人驾驶|重力|线|缝|限|障碍)|去掉|禁用|不使用|no |without )\s*"
BLOCK = {
    "nano": NEG + r"(?:nvidia\s*)?nano[- ]?code2video",
    "silent": r"全片无声|无音轨|静音版|纯静音|不要任何声音|silent|(?:^|[，,。\s])(?:无声|静音)(?:$|[，,。\s])",
    "ambient": r"只留现场声|仅同期声|仅保留原声|只保留现场声|仅现场声",
    "music": NEG + r"(?:任何)?(?:背景)?(?:音乐|配乐|bgm|music)",
    "text": NEG + r"(?:画面)?(?:文字|字幕|文案)|全片无字",
    "blender": NEG + r"(?:blender|3d|三维)|仅用二维|纯二维|纯2d",
    "layered": NEG + r"(?:使用)?(?:任何)?静(?:态图|帧|图)|全程动态",
    "capture": NEG + r"(?:录屏|capture|实录)",
}


def prompts():
    for row in (RESOURCES / "motion-prompts.md").read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^\d\d \| ", row):
            number, stages, flags, title, action = row.split(" | ", 4)
            yield number, stages.split(), flags.split(), title, action


def context(brief):
    return _context(brief)[:3]


def _context(brief):
    style = brief["style"].strip()
    accent = brief.get("accent", "").strip()
    needs = brief["requirements"].strip()
    motion, defaults = STYLES.get(style, ("follow", ""))
    moves = [motion]
    if accent in STYLES and STYLES[accent][0] not in moves:
        moves.append(STYLES[accent][0])
    tags = set(defaults.split())
    # Do not infer music or a product task just from an auxiliary style.
    text = "，".join([style, needs, brief.get("sound", "")]).lower()
    positive = re.sub(NEG + r"[^，。；、,;\n]*", "", text)
    tags.update(k for k, pattern in KEYWORDS.items() if re.search(pattern, positive))
    tags.update(brief.get("include", []))
    if accent == "立体奇幻" and "纯二维" not in text:
        tags.add("blender")
    blocks = {k for k, pattern in BLOCK.items() if re.search(pattern, text)}
    blocks.update(brief.get("exclude", []))
    if "remake" in tags:
        tags.add("reference")
    if tags.intersection({"type", "demo", "launch"}):
        tags.add("text")
    if tags.intersection({"music", "beat"}):
        tags.add("sound")
    if "type" in tags:
        moves.append("type")
    if "silent" in blocks:
        blocks.add("sound")
    if blocks.intersection({"ambient", "music", "sound"}):
        blocks.update(["music", "beat"])
    if "text" in blocks:
        blocks.add("type")
    if "beat" in blocks:
        moves = [m for m in moves if m != "pulse"]
    tags -= blocks
    moves = [m for m in dict.fromkeys(moves) if m not in blocks]
    return tags, moves or ["follow"], blocks, positive


def select(brief, stage):
    if not isinstance(brief, dict) or stage not in STAGES:
        raise ValueError("请检查简报对象和阶段名称")
    if brief.get("confirmed") is not True:
        audio = audio_module("routing").route(brief, stage, "", set(), set())
        return {"status": "await_confirmation", "prompts": [], "modules": {"audio": audio}}
    for key in ("style", "requirements", "accent", "sound"):
        value = brief.get(key, "")
        if not isinstance(value, str) or (key in ("style", "requirements") and not value.strip()):
            raise ValueError(f"请补全简报字段 {key}")
    for key in ("include", "exclude"):
        flags = brief.get(key, [])
        if not isinstance(flags, list) or any(
            not isinstance(f, str) or f not in set(KEYWORDS) | set(BLOCK) for f in flags
        ):
            raise ValueError(f"未知的 {key} 标签，见 --tags")
    tags, moves, blocks, positive = _context(brief)
    stack = choose_stack(brief, positive, tags, blocks)
    route = production(brief, stage, positive, stack, blocks)
    if stage == "repair" and not tags.intersection({"error", "black", "lint", "hyperframes"}):
        tags.add("error")
    docs = ["references/15-motion-and-edit.md"]
    if tags.intersection({"launch", "demo", "capture", "blender"}):
        docs.append("references/16-commercial.md")
    if stage in ("review", "deliver", "repair"):
        docs.append("references/17-review.md")
    tools = preferred_tools(brief, stage, positive, stack, blocks)
    if tools:
        docs.append("references/19-code-video.md")
    if route:
        docs.append("references/18-production.md")
    modules = resolve(brief, stage, positive, tags, blocks, moves, stack, tools, route)
    audio = modules["audio"]
    if audio["mode"] in ("silent", "preserve") or "music" in audio["exclude"]:
        tags.difference_update({"music", "beat"})
    if audio["mode"] == "silent":
        tags.discard("sound")
    if tools and (audio["mode"] in ("silent", "preserve") or "fx" in audio["exclude"]):
        tools["preferred"] = [t for t in tools["preferred"] if t != "SuperCollider"]
    docs.append("modules/cine-audio/SKILL.md")
    docs.append("references/20-module-check.md")
    selected = []
    for number, stages, flags, title, action in prompts():
        hits = tags.intersection(flags)
        if stage not in stages or ("*" not in flags and not hits):
            continue
        if number in {"15", "26"} and "capture" in blocks:
            continue
        selected.append({"id": number, "title": title, "reason": sorted(hits) or [stage],
                         "instruction": action})
    modules["missing"].extend(name for name in docs if not (ROOT / name).is_file())
    if not selected:
        modules["missing"].append("prompts:" + stage)
    if modules["missing"]:
        modules["status"] = "repair_required"
    return {"status": "ready" if not modules["missing"] else "repair_required",
            "modules": modules, "stage": stage, "style": brief["style"],
            "accent": brief.get("accent", ""), "requirements": brief["requirements"],
            "sound": brief.get("sound", ""), "tags": sorted(tags), "blocked": sorted(blocks),
            "motion": moves, "read": docs, "prompts": selected,
            **({"tool_plan": tools} if tools else {}),
            **({"production": route} if route else {})}


CONFIRMATION = "已确认风格与制作需求，请由 CineCraft 按当前阶段自动选用提示词。"


def parse_brief(raw):
    raw = raw.strip()
    if raw.startswith(("{", "[")):
        return json.loads(raw)
    if not raw.endswith(CONFIRMATION):
        return {"confirmed": False}
    body = raw[:-len(CONFIRMATION)].strip()
    primary = re.search(r"主风格选([^。\n]+)", body)
    if not primary:
        raise ValueError("缺少主风格，请按对话整理为简报 JSON")
    accent = re.search(r"辅助风格[：:]([^（。\n]+)", body)
    sound = re.search(r"声音[：:]([^。\n]+)", body)
    return {"confirmed": True, "style": primary[1].strip(),
            "accent": accent[1].strip() if accent else "",
            "sound": sound[1].strip() if sound else "", "requirements": body}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", nargs="?", help="选片室简报 TXT 或已确认的 JSON 文件，或 - 从标准输入读取")
    parser.add_argument("--stage", choices=STAGES, default="plan")
    parser.add_argument("--tags", action="store_true")
    args = parser.parse_args()
    if args.tags:
        print(" ".join(sorted(set(KEYWORDS) | set(BLOCK))))
        return
    if not args.brief:
        parser.error("需要简报文件")
    try:
        raw = sys.stdin.read() if args.brief == "-" else Path(args.brief).read_text(encoding="utf-8-sig")
        result = select(parse_brief(raw), args.stage)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result["status"] == "repair_required":
            raise SystemExit(1)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
