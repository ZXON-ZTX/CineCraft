---
name: cinecraft
description: >-
  光影编导 CineCraft。为视频创作提供风格选片、分层提问、参考片分析、代码动画制作及工具检索。
  当用户需要以下任一任务时激活本技能：(1) 逆向拆解参考视频、判断实拍/AI/3D/2D/代码渲染、反推视频提示词（文生图 Image Prompt / 图生视频 Video Prompt / 纯代码动效规格）或输出 VIDEO.md 复刻方案；
  (2) 使用纯代码（HTML5 Canvas / Remotion / HyperFrames / Manim / Three.js / FFmpeg）生成或渲染 2D/3D 动画、宣传片、科普解说、短视频、动效 Logo 或 MV；
  (3) 根据具体视频需求从 662 个开源 AI 视频技能中按分类、星数、技术栈与安全评级精准选型、检索或对比。
  (4) 视频开场选风格、按领域分层确认创作意图、比较开场构想或混搭风格。
  (5) 动效复用、产品实录、Blender 写实广告、可编辑时间线、按时间码局部重拍、交付审片。
  制作代码视频时协调 NVIDIA nano-code2video，Blender 镜头按需选用 Blender Skills。
---

# 光影编导 · CineCraft — 全景 AI 视频导演、提示词反推与 662 技能路由库

> 使用支持 Agent Skills 的助手。工具依赖见 README.md。

本技能完整整合两大核心开源能力：
1. **662 技能全景库**（源自 [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) `2026-12-11` 快照，覆盖 **10 大分类**与 **16 项端到端同题实测**）。
2. **视频逆向拆解与提示词反推内核**（深度融合 [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) Apache-2.0 技能源码与 `VIDEO.md` 开放格式，内置本地切镜抽帧探针 `scripts/reverse_video_probe.py`，可将任意参考视频逐镜拆解并反推出文生图、图生视频与纯代码动画提示词）。

### 创作入口 · 先选风格

首次需要选风格时，随首轮选项提供[离线动态选片室](./resources/style-gallery.html)的可打开链接，按手册定位领域。用户可以直接在对话中选，也可以从选片室复制简报回来。

新片、重剪、改编、整片换风格和创意分镜，先读 [开场选风格与分层提问](./references/14-style-interview.md)。领域明确时，首轮就给三个贴合题材的开场构想，推荐项放在第一位。等用户选后，顺着答案逐层确定叙事重点、节奏和声音，每次只问一个关键问题。已明确的选择直接沿用，用户授权自行决定时简述方案后继续。把选择带入分镜与审片。

只查工具、拆片分析、反推提示词或局部修订时直接进入对应流程。仅讨论风格时交付选择方案。

### 必须执行的模块检查

每次使用 CineCraft，先调用独立的 [Cine Audio](modules/cine-audio/SKILL.md)，再按[联合调用与故障修复](references/20-module-check.md)逐项落实适用模块。选词入口直接运行声音策略、工具库检索、动效校验与三维资产检索。确认前只判断状态；只分析不生成；明确静音或保留原声也要由音频模块核验。严禁绕过音频模块直接另写配乐、音效或交付。

实际制作必须执行 [pipeline.py](scripts/pipeline.py) 的适用步骤，分轨生成、时间线、渲染与交付必须有实际文件和复核证据。遇到缺失、未命中、模块失效或质量异常，当场排查并在授权内修复、按同一输入复测。未验证的环节不得标成完成。

### 制作原则与专业分工

**画质优先，效率其次。** CineCraft 负责创意、分镜、技术选型、时间线与最终验收。用 NVIDIA nano-code2video 改善程序化镜头的代码复用、可复现性和渲染效率。每次操作 Blender 前先参考 blender-director，再按当次工作选 Blender Skills 专项手册，试渲染、局部修改和验收也适用。已读且未变的手册可以复用。

按[联合制作与画质验收](references/18-production.md)处理分工和冲突。文件数、代码量、调用次数与渲染时长都不能成为降低成片画质、删减工程或跳过复核的理由。原有选片、工具检索、拆片、实录、剪辑等入口独立可用。

**代码生成视频默认优先使用八项工具**。Three.js 搭建三维场景，Anime.js 编排动画序列，Tween.js 控制缓动，Ammo.js 模拟重力、摩擦与碰撞，TSL Textures 生成程序化材质，SuperCollider 合成声音和音效，Remotion 编排视频并逐帧渲染，FFmpeg 编码、压缩和转换。按镜头需要尽可能采用。用户明确要求、现有工程兼容性、画质、成本和运行环境构成例外。

**三维镜头先检索再建模**。先查项目和已授权本地缓存，再用 [SimReady 本地索引](scripts/simready.py) 检索 NVIDIA 模型，按需取单项、保留署名、验证适配。能复用就复用，缺什么补什么。自动读取 tool_plan 及[默认工具与素材工作流](references/19-code-video.md)。

### 确认后的自动选词（助手执行）

**触发点**：对话中用户已选风格并确定要做的内容，或用户粘贴了已确认的导演简报。已有明确指令、续作沿用已选方案、授权代选也算确认，无须重复询问。仅打开选片室、预选、普通草稿或等待超时都不构成确认。需求尚未确定时先完成必要提问，不加载制作指令。仅做检索或拆片时按原 A/B 路线执行。

1. 确认成立后，助手立即读取[简报字段与工作流](references/15-motion-and-edit.md)，将用户确认的内容和约束转为项目内的 brief.json。已粘贴的确认版选片室简报可直接保存为 brief.txt 代替 JSON；有追加要求或冲突时以当前对话为准，重新生成 JSON。无需用户手写文件、指定编号或手动执行命令。
2. 在技能目录执行 `python -X utf8 scripts/select_prompts.py <项目>/brief.json --stage prepare`。进入下一阶段时自动把阶段换成 plan、make、review、deliver；按需走 revise、repair、status。只做方案从 plan 开始并停在那里，局部修改从 revise 开始。每阶段只读取返回的指令正文和 read 中需要的手册，结合用户约束实际执行。相同手册在同一对话中读过即复用。若 status 为 await_confirmation，回到需要确认的选项。
3. 若返回 production，按顺序查阅 production.read 的本机手册，按联合制作手册处理 missing。根据 motion 调用[动效库](resources/motion.js)或等效实现。产品演示、动态广告及写实三维按[产品与 Blender 手册](references/16-commercial.md)做。全程动态要求覆盖所有视觉素材，静止图片只用于内部验收。需要可编辑工程或局部重拍时使用 [timeline.py](scripts/timeline.py)，导出后执行 [review_video.py](scripts/review_video.py) 和[人工审片](references/17-review.md)。
4. 变更意图时更新简报，重新选词。只问影响结果的冲突。明确的禁用项始终优先。若默认 python 无法启动，优先使用可运行的 Python 3（包括宿主自带解释器）。工具受限时按[50 条指令](resources/motion-prompts.md)查对应阶段与标签，并如实报告实际执行范围。选中提示词不能扩大授权。

> **渐进式加载原则**：不要一次性读取所有参考手册。先根据用户意图锁定对应模式（选型 → 模式 A；反推提示词/拆解参考视频 → 模式 B；纯代码直接出片 → 模式 C），再按需打开对应 `references/*.md` 或运行 `scripts/*.py`。

---

## 一、10 大分类路由矩阵（全量 662 个技能）

| 分类 ID | 分类名称 | 数量 | 核心适用场景 | 首选 SAFE 标杆（按星数/实测） | 完整分类手册 |
|---|---|---:|---|---|---|
| `general` | 🧱 框架与通用工具包 | 122 | 底层渲染引擎（HyperFrames / Remotion / Manim / Canvas）、通用视频导演框架 | `heygen-com/hyperframes`, `hypit-ai/hypit`, `nexu-io/openmotion`, `remotion-dev/skills` | [01-general-frameworks.md](./references/01-general-frameworks.md) |
| `promo` | 📣 产品宣传与演示 | 123 | SaaS/App 发布片、商业广告、功能演示、Landing Page 动效片 | `feitangyuan/onetake`, `Tejashmakwana/motionmaxxing`, `echris6/motion-video-kit`, `op7418/guizang-product-video-skill` | [02-promo-and-demos.md](./references/02-promo-and-demos.md) |
| `explainer` | 🎓 讲解科普 | 116 | 科普视频、论文/仓库转视频、Vox 风格信息图、教学旁白课程 | `EverMind-AI/Raven/skills/git-story-film`, `Alisa0808/vox-director`, `vincentsch/explainroo`, `HeyChengC/vibe-knowledge-film` | [03-explainers.md](./references/03-explainers.md) |
| `editing` | ✂️ 剪辑与后期 | 76 | 已有素材粗剪、自动字幕、去气口静音、B-roll 插入、剪映/达芬奇联动 | `FireRedTeam/FireRed-OpenStoryline`, `0xsline/OpenChatCut`, `Agentchengfeng/chengfeng-videocut-skills`, `JimLiu/baocut` | [04-editing.md](./references/04-editing.md) |
| `shorts` | 📱 短视频与口播 | 93 | 抖音/小红书/Reels/Shorts 9:16 竖屏爆款、火柴人动画、口播切片 | `kaomei/stickman-video-director`, `artemnovitckii/claude-animation-skills`, `adunext/adu-motion-video`, `lumtekvn/lumreels` | [05-shorts-and-social.md](./references/05-shorts-and-social.md) |
| `avatar` | 🧑‍💼 数字人 | 11 | 虚拟主播、AI 数字人口播、口型同步（Lip-Sync） | `cclank/lanshu-create-ai-presenter-video`, `heygen-com/skills`, `Upload-Post/avatar-mix` | [06-avatars.md](./references/06-avatars.md) |
| `story` | 📖 故事与动画 | 44 | 2D/3D 动画短片、手绘卡通、AI 漫剧、多镜头连贯短剧 | `lemomo-ai/lemo-opuscar`, `alchaincyf/huashu-art-motion`, `JohnHeibel/ClaudeAnimationBase`, `gnipbao/story-to-handdrawn-video` | [07-stories-and-animation.md](./references/07-stories-and-animation.md) |
| `motion` | 🎞 动效与 Logo | 45 | Logo 演绎、动态排版、Lottie/SVG 界面微动效、GIF 工厂 | `diffusionstudio/lottie`, `alexgreensh/anidoodle`, `nolangz/pixel2motion`, `WoYun520/gif-factory` | [08-motion-graphics.md](./references/08-motion-graphics.md) |
| `craft` | 📝 剧本与学习 | 10 | 编剧脚本、爆款拉片拆解、视频逆向复刻分析 | `jtydhr88/screenwriting-skills`, `eternityspring/reelbench-skills`, `gnipbao/minimax-h3-video-reverse-skill` | [09-scripts-and-learning.md](./references/09-scripts-and-learning.md) |
| `music` | 🎵 音乐视频 | 22 | 代码 MV、歌词卡点、节拍同步视觉、手绘/黑胶音乐短片 | `JohnHeibel/PDoomVideo`, `EGSECDA/vocaloid-style-mv-pipeline`, `Joker-chichi/claude-mv-skill`, `10291124jcjc-dotcom/ancient-rap-battle` | [10-music-videos.md](./references/10-music-videos.md) |

### 专项内置源码手册与工具
- 📊 **16 项端到端同题实测与 Opus 5.5 标杆样片**：[00-benchmarks-and-opus-showcase.md](./references/00-benchmarks-and-opus-showcase.md)
- 🔍 **视频逆向拆解与提示词反推主流程（融合 `rea-video` 源码）**：[11-video-reverse-workflow.md](./references/11-video-reverse-workflow.md)
- 🧠 **11 类画面制作方式、7 类 AI 加工、转场与声音/素材核查手册**：[12-visual-taxonomy-and-audio.md](./references/12-visual-taxonomy-and-audio.md)
- 📝 **视频提示词反推模板、开放 `VIDEO.md` 规范与多路线复刻指南**：[13-videomd-prompt-and-remake.md](./references/13-videomd-prompt-and-remake.md)
- ⚙️ **662 技能极速检索脚本**：[query_skills.py](./scripts/query_skills.py) ｜ **本地视频切镜抽帧反推脚本**：[reverse_video_probe.py](./scripts/reverse_video_probe.py)
- 📦 **全量 662 条双语 JSON 词库**：[skills_catalog.json](./resources/skills_catalog.json)

---

## 二、内置本地 CLI 脚本速查（在技能根目录运行）

```bash
# 1) 检索全部 662 个开源视频技能
python3 scripts/query_skills.py --stats
python3 scripts/query_skills.py -c story --safe-only -n 15
python3 scripts/query_skills.py -q "remotion 剪映" --safe-only
python3 scripts/query_skills.py --tested --format detail

# 2) 对任意本地参考视频执行切镜、抽帧、音轨探测并生成 VIDEO.md 提示词反推骨架
python3 scripts/reverse_video_probe.py ref.mp4 -o out/ref
# 针对细微快剪调低阈值，或对魔术/反转/特效瞬间做 0.1s 高密抽帧
python3 scripts/reverse_video_probe.py ref.mp4 -o out/ref --scene-threshold 0.22
python3 scripts/reverse_video_probe.py ref.mp4 -o out/ref --tiles-start 5.0 --tiles-end 7.0 --tiles-every 0.1
```

---

## 三、三大核心执行模式

### 模式 A：开源 Skill 精准选型与安全复用
1. **明确需求形态**：锁定 10 大分类之一、画幅（16:9 / 9:16）、有无实拍素材及是否零付费 API。
2. **检索与对比**：用 `query_skills.py` 或对应 `references/01..10-*.md` 筛出 3–5 个 `SAFE` 候选，结合 [00-benchmarks-and-opus-showcase.md](./references/00-benchmarks-and-opus-showcase.md) 的实测耗时与观感给出推荐。
3. **安全审查红线**：全库 `SAFE` 640 个、`CAUTION` 22 个。默认优先推荐 `SAFE`；若涉及 `CAUTION` 仓库，必须显式提示风险与审计链接，**未经用户明确同意严禁自动执行其安装或远程脚本**。

### 模式 B：视频逆向拆解与提示词反推（参考融合 `rea-video` 完整源码）
当用户发来一条参考视频，要求「**反推视频提示词 / 拉片拆解 / 判断是否 AI 生成 / 换主体二创复刻**」时：
1. **先读核心规范**：按需加载 [11-video-reverse-workflow.md](./references/11-video-reverse-workflow.md)、[12-visual-taxonomy-and-audio.md](./references/12-visual-taxonomy-and-audio.md) 与 [13-videomd-prompt-and-remake.md](./references/13-videomd-prompt-and-remake.md)。
2. **跑本地探针（或完整 `rea-video` CLI）**：执行 `scripts/reverse_video_probe.py ref.mp4 -o out/ref`，自动生成全片 `storyboard.jpg`、逐镜首中尾三联图 `shots/shot_XXX.jpg`、`shots_manifest.json` 及 `VIDEO.md` 骨架。
3. **多模态看图复核（严禁瞎猜）**：
   - 必须亲眼查看 `storyboard.jpg` 与 `shots/shot_XXX.jpg`，从 **11 类底层画面** + **7 类 `ai_edits` AI 二次加工**中给出带视觉证据的判定（确定不了如实写「待确认 + 倾向概率」）。
   - 严格区分**后期叠加层**（字幕/花字/贴纸，代码画面内文字不算叠加层）与**用户真实素材 vs 参考素材**（真实素材绝不写成「AI 生成」）。
   - 若为魔术/高光/穿帮，用 `--tiles-start/--tiles-end` 抓出「初始 → 手法 → 变化 → 反应」四帧图解。
4. **反推可落地的三类提示词**：
   - **AI 视频反推**：锁定全片 `cast` 角色/场景描述，按连续多镜头合并为**生成单元**，输出 `image_prompt` + 中英双语 `video_prompt`（首帧模式精简静态背景、只写可见表情动作、绝不把字幕花字写进生成提示词）。
   - **纯代码动画反推**：提取精确 `@帧号` 节奏表、配色 Hex、元素层级与缓动曲线，无缝移交下方**模式 C** 还原工程。
   - **换主体二创**：写出 `intent.yaml` 并在 `adapt` 中逐镜校验新主体的物理部件/状态/材质是否成立，避免动作穿帮。

### 模式 C：本地纯代码自主导演成片 SOP
当用户希望直接「纯代码制作动画/宣传片/科普视频」或将模式 B 反推的代码镜头落地重做时，严格执行 6 步闭环：
1. **锁定交付契约**：确认时长、分辨率（`1920×1080` / `1080×1920`）、帧率（`30/60fps`）、有无配乐配音与交付路径，并体检本机 `ffmpeg` / `node` / `python3` / 浏览器与系统字体。
2. **确定性技术栈选型**。按上方八项工具分工选型。数学推演可用 Manim，专门的画布动效可用 Canvas 2D，已有 HyperFrames 工程可继续使用。写实建模和精细布光可用 Blender。也支持 Python 2D、GLSL 和 C++。按镜头记录实际技术栈并复跑选词，全帧由帧号确定性驱动。
3. **编排多幕分镜表**：明确起止秒数（或反推的原片 `@帧号`）、景别运镜、特效与音画卡点。
4. **关键帧视觉自检（强制）**：全量渲染前先抽样输出 8–12 张关键帧 PNG 并逐张看图审片，排查遮挡、字体缺失、比例穿帮与构图出框，修复通过后再全片渲染。
5. **音画对轨**：由 Cine Audio 根据场景模板与实际事件分别生成音轨，默认用 Sound，程序化可控音效优先用 SuperCollider。按总帧数混合为 48 kHz 立体声，测量响度与真峰值；解说类先出 TTS 音频反推镜头时长。无声、只留原声、禁配乐等明确约束优先于上述默认值。
6. **并行渲染与 `ffprobe` 终验**：H.264 (`yuv420p`) + AAC (`256kbps`, `48kHz`) 封装 `+faststart` MP4，必须运行 `ffprobe` 核验全部参数达标后交付。无声任务省略音轨。按确认的规格执行全片解码和审片流程。
