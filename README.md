# 光影编导 · CineCraft

**AI 视频创作与智能导演工作室**

> 以代码绘光影，以镜头讲故事。

给出一个题材，CineCraft 会提出三种开场。你可以对比镜头节奏，选定叙事视角和声音，再让 AI 助手把选择写进分镜、制作代码动画或分析参考片。

[下载离线选片室](https://github.com/ZXON-ZTX/CineCraft/raw/refs/heads/main/resources/style-gallery.html) · [查看技能入口](SKILL.md) · [下载完整技能](https://github.com/ZXON-ZTX/CineCraft/archive/refs/heads/main.zip)

![36 种动态分镜的代表画面](resources/style-preview.png)

## 先试一次选片

用浏览器打开下载的 HTML 文件。选片室内置 12 个领域、36 段原创无声动态分镜，每段 4 秒。预览包含 Blender 实际渲染片段、界面实录、AI 画面运镜示意和实时绘制的动效。点「同步播放三组」或拖动时间条比较同一时刻，点「放大」切换审片，展开镜头配方查看运镜和声音建议。视频内嵌在 HTML 中，建议使用支持 H.264 的 Chrome 或 Edge。选好主风格后，还可以借用另一个领域的镜头手法。

复制简报，粘贴到助手对话里。例如

> 用 CineCraft 做一条 10 秒的《末班地铁》。以克制写实为主，借用诗意散文的光影。镜头跟着最后一班车缓慢横移，车尾离开后停在站台，保留雨声，不加旁白。

也可以直接在对话里选。助手会沿用已有要求，只追问影响成片的选择。详见[分层提问手册](references/14-style-interview.md)。

## 确认后自动选词

在对话中确定题材和风格，或在选片室点击“确认风格与需求并复制”并把简报粘贴回来。助手将简报交给[选词脚本](scripts/select_prompts.py)，从[50 条制作提示词](resources/motion-prompts.md)中选出当前步骤要用的内容。后续改风格、重拍或审片时重新匹配。离线页面无需联网，只有粘贴回来的内容会交给助手。

| 需要完成的工作 | 入口 |
|---|---|
| 选择动作并保证前后镜头衔接 | [9 种动效预览](resources/motion-preview.html)和[调用说明](references/15-motion-and-edit.md)，下载时请同时保留同目录的 motion.js |
| 动态产品广告、真实软件操作和材质试渲染 | [产品片与 Blender](references/16-commercial.md) |
| 单镜头替换与缓存复用 | [时间线和重拍](references/15-motion-and-edit.md) |
| 程序化镜头、Blender 专项分工与同帧比较 | [联合制作与画质验收](references/18-production.md) |
| 解码、黑屏、停帧、静音与声画复查 | [自动检查与专业审片](references/17-review.md) |

制作脚本使用 Python 3 标准库。媒体检查、时间线组合需要 FFmpeg 与 ffprobe，默认在 PATH 中查找，也可将 CINECRAFT_FFMPEG_DIR 指向包含它们的目录。Blender 试渲染脚本仅在 Blender 中运行。自动检查后由助手复核创意、交互真实性和可读性。

## 代码视频与模型复用

CineCraft 按镜头需求优先组合 Three.js、Anime.js、Tween.js、Ammo.js、TSL Textures、SuperCollider、Remotion 和 FFmpeg。建模前先查本地资产与 NVIDIA SimReady 的 3,285 条目录名，按需下载并记录授权。详见[默认工具与素材工作流](references/19-code-video.md)。

## 独立音频技能

[Cine Audio](modules/cine-audio/SKILL.md) 随 CineCraft 一起提供。它把 [OpenAI 的三维声景案例](https://developers.openai.com/zh-Hans/blog/how-to-make-your-3d-worlds-sound-better) 整理为四组场景和十三个分轨模板。可单独将 modules/cine-audio 安装到技能目录，或直接由 CineCraft 调度。离线可用改写版；联网时按选中的模板读取原文。实际音频由助手结合 Sound、用户指定工具或已有素材生成，离线空间混音使用 NumPy 和 FFmpeg。

[联合调用与复查](references/20-module-check.md) 包括参考片探测、素材检索、动效检查、声音计划、分轨混合和最终解码。缺失必需文件或验证失败时先排查并复测。

## 安装

在终端运行下列命令，任选一种。已下载完整压缩包时，也可以解压后将包含 SKILL.md 的目录改名为 cinecraft，放入对应的技能目录。

### Codex

~~~sh
git clone https://github.com/ZXON-ZTX/CineCraft.git ~/.codex/skills/cinecraft
~~~

### Claude Code

~~~sh
git clone https://github.com/ZXON-ZTX/CineCraft.git ~/.claude/skills/cinecraft
~~~

Windows PowerShell 用户可将目标路径写成 "$env:USERPROFILE\.codex\skills\cinecraft" 或 "$env:USERPROFILE\.claude\skills\cinecraft"。重新打开助手会话后，用技能名 cinecraft 调用。

## 制作与分析

| 想做什么 | 入口与依赖 |
|---|---|
| 选择风格 | [离线选片室](resources/style-gallery.html)，现代浏览器即可运行 |
| 检索工具 | Python 3 标准库，支持分类、星数及历史评级筛选 |
| 拆解参考片 | Python 3、FFmpeg 和 ffprobe，输出故事板、逐镜关键帧、JSON 清单与 VIDEO.md 骨架 |
| 生成代码动画 | 助手按题材选择 Canvas、Remotion、HyperFrames、Manim 或 Three.js 等路线，需另备对应渲染环境 |

在技能根目录执行以下命令。Windows 可用本机的 Python 3 解释器替换 python3。

~~~sh
python3 scripts/query_skills.py --stats
python3 scripts/query_skills.py -c promo --safe-only -n 5
python3 scripts/reverse_video_probe.py ref.mp4 -o out/ref
~~~

请使用新的输出目录。制作方式和提示词需结合抽帧画面复核，推断的提示词只表示可行的生成方案。

## 来源与许可

本项目基于 [zhenbai123/GPT-code-video-skills](https://github.com/zhenbai123/GPT-code-video-skills) 改编，新增离线选片室、跨领域风格混搭、分层提问与导演简报交接。保留原项目的 [MIT 许可](LICENSE) 和[第三方声明](NOTICE)。

- 逆向分析方法参考 [rea-video](https://github.com/JuneYaooo/rea-video)，随附 [Apache 2.0 许可](LICENSES/rea-video-LICENSE.txt)及[声明](LICENSES/rea-video-NOTICE.txt)。
- [视频工具目录](https://github.com/zhuyansen/awesome-claude-video-skills)采用 2026-12-11 快照，包含 662 条索引。清单采用 CC0，各项目适用各自许可。星数、评级和[基准结果](references/00-benchmarks-and-opus-showcase.md)来自上游历史记录。基准表列出 16 项，当前索引中 15 条标记为已测。
