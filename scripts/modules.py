"""Run local selection modules and verify the dependencies of each active stage."""
import importlib.util
from pathlib import Path
import re
from types import SimpleNamespace

if __package__:
    from . import query_skills, simready
else:
    import query_skills
    import simready

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "modules/cine-audio"
CATEGORIES = {"demo": "promo", "launch": "promo", "logo": "motion",
              "mobile": "shorts", "avatar": "avatar", "music": "music",
              "timeline": "editing", "reference": "craft"}
FIELDS = {"产品与商业广告": "promo", "比赛与软件演示": "promo", "科研与论文": "explainer",
          "教学与科普": "explainer", "主播与数字人": "avatar", "故事与动画": "story",
          "短视频与口播": "shorts", "品牌与 Logo": "motion", "音乐与 MV": "music"}


def audio_module(name):
    # Resolve only bundled modules. A brief cannot point this loader at arbitrary code.
    if name not in ("routing", "score", "spatial_mix"):
        raise ValueError("音频模块名称无效")
    spec = importlib.util.spec_from_file_location("cine_" + name, AUDIO / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def catalog_matches(brief, tags, stack):
    catalog = query_skills.load_catalog()
    if not catalog["skills"] or len(catalog["skills"]) != catalog["total_skills"]:
        raise ValueError("视频目录条数异常")
    category = next((v for k, v in FIELDS.items() if k in brief["requirements"]), None)
    if not category:
        category = next((v for k, v in CATEGORIES.items() if k in tags), None)
    keyword = {"threejs": "three.js", "python2d": "python", "native": "",
               "moderngl": "glsl", "cpp": "c++"}.get(stack, stack)
    for kind, term in dict.fromkeys([(category, keyword), (None, keyword), (category, ""), (None, "")]):
        opts = SimpleNamespace(category=kind, query=term, safe_only=True, caution_only=False,
                               min_stars=0, tested=False, opus=False, lang=None)
        matches = query_skills.filter_skills(catalog, opts)
        if matches:
            return {"category": kind, "keyword": term, "matches": len(matches),
                    "broadened": (category, keyword) != (kind, term),
                    "candidates": [{"id": s["id"], "url": s["url"],
                                    "use": s["description_zh"]} for s in matches[:3]]}
    raise ValueError("未找到可用工具，请人工核查索引")


def resolve(brief, stage, positive, tags, blocks, moves, stack, tools, route):
    audio = audio_module("routing").route(brief, stage, positive, blocks, tags)
    result = {"audio": audio, "missing": list(route["missing"]) if route else []}
    files = [AUDIO / "SKILL.md", AUDIO / "scripts/score.py", AUDIO / "scripts/spatial_mix.py"]
    if stage != "status":
        if route:
            result["manuals"] = []
            for filename in route["read"]:
                content = Path(filename).read_text(encoding="utf-8-sig")
                if not content.strip():
                    result["missing"].append(filename)
                else:
                    result["manuals"].append(Path(filename).name)
        result["catalog"] = catalog_matches(brief, tags, stack)
        assets = (ROOT / "resources/motion.js").read_text(encoding="utf-8")
        result["motion"] = {m: bool(re.search(r"\b" + re.escape(m) + r":\s*\"", assets)) for m in moves}
        result["missing"].extend("motion:" + m for m, ok in result["motion"].items() if not ok)
        files.extend(ROOT / "scripts" / n for n in ("timeline.py", "review_video.py", "media_tools.py"))
        if "reference" in tags:
            files.append(ROOT / "scripts/reverse_video_probe.py")
        if stack == "blender":
            files.append(ROOT / "scripts/blender_review.py")
        if tools and tools.get("assets_first"):
            queries = brief.get("assets", [])
            if not isinstance(queries, list) or not all(isinstance(q, str) and q.strip() for q in queries):
                raise ValueError("assets 应为非空物件名组成的列表")
            if not queries:
                queries = re.findall(r"办公椅|玻璃瓶|[a-z0-9]+ engine|" + "|".join(simready.WORDS), positive)
            if not queries:
                queries = [positive.strip() or brief["style"]]
            result["simready"] = {q: simready.search(q, 4) for q in dict.fromkeys(queries)}
            result["unmatched_assets"] = [q for q, hits in result["simready"].items() if not hits]
    result["missing"].extend(str(p) for p in files if not p.is_file())
    result["status"] = "repair_required" if result["missing"] else "selected"
    return result
