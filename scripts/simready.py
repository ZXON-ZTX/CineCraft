"""Search NVIDIA SimReady package names locally. No network or external commands."""
import argparse
import json
from pathlib import Path
import re

DATASET = "nvidia/simready-assets"
REVISION = "c87614185fef57102b9c9dc1d44b5fa7a2a5d844"
INDEX = Path(__file__).resolve().parents[1] / "resources" / "simready-index.txt"
WORDS = {
    "办公": "office", "椅": "chair", "眼镜": "eyeglasses", "桌": "table",
    "发动机": "engine", "齿轮": "gear", "轮胎": "tire", "制动": "brake",
    "刹车": "brake", "扳手": "wrench", "瓶": "bottle", "玻璃": "glass",
    "杯": "cup", "厨房用具": "kitchenware", "食物": "food", "苹果": "apple",
    "仓库": "warehouse", "托盘": "pallet", "纸箱": "box", "货架": "rack",
    "家具": "furniture", "相机": "camera", "医院": "hospital", "光机": "xray",
    "压缩机": "compressor", "手动工具": "handtool", "灯具": "lighting",
}


def search(query, limit=8):
    terms = re.findall(r"[a-z0-9]+", query.lower())
    terms += [word for key, word in WORDS.items() if key in query]
    if not terms:
        return []
    hits = []
    for name in INDEX.read_text(encoding="utf-8").splitlines():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            raise ValueError("非法资产目录名")
        if all(term in name.lower() for term in terms):
            hits.append(name)
    return sorted(hits, key=lambda n: (len(n), n))[:limit]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--limit", type=int, default=8)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("limit 应为 1–100")
    print(json.dumps({"author": "NVIDIA", "license": "CC BY 4.0", "revision": REVISION,
                      "matches": [{"id": name, "source": f"https://huggingface.co/datasets/{DATASET}/tree/{REVISION}/{name}"}
                                  for name in search(args.query, args.limit)]}, indent=2))
