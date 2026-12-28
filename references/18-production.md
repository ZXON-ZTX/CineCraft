# 联合制作与画质验收

## 取舍

CineCraft 保留简报、风格、参考片分析、分镜、动效、录制、剪辑、配音配乐、可编辑工程和交付验收的决定权。以用户确认的画面、动作、声音、时长和交付要求为准。画质优先，效率其次。技术建议冲突时，按以下顺序处理。

1. 保留构图、真实结构和材质细节、人物动作、镜头连贯性、时间精度和输出规格。保留对应的源工程、素材授权、复现说明和重拍入口。
2. 用 Blender Skills 解决镜头中的具体造型、运动、灯光与渲染问题。第 47 条的写实表面细节只用于写实镜头。风格化镜头按已选美术方案核对轮廓、材质、运动与遮挡。按影视镜头可见细节分配面数、纹理、模拟精度和采样。仅在另有游戏或引擎交付需求时执行相应的低模、碰撞体和导出流程。
3. 用 NVIDIA nano-code2video 精简实现。复用几何、材质和运镜函数，合并重复代码，按镜头和组件固定随机种子。保持代码可读。其文件数、行数、单次渲染、预览张数和上下文预算均为建议。保留调试、分段、缓存、测试和项目所需的依赖说明。

## 按镜头选手册

运行 [select_prompts.py](../scripts/select_prompts.py)。旧版简报和选片室粘贴文本照常使用。助手在技术选型后可为每个镜头补充下列字段，用户无需填写。

~~~json
{
  "confirmed": true,
  "style": "微距质感",
  "requirements": "摄影镜头的光圈叶片联动，微距跟焦，保留可编辑工程",
  "sound": "全片无声",
  "stack": "blender",
  "blender_skills": ["hard-surface", "rigging"]
}
~~~

| stack | 适用范围 |
|---|---|
| auto 或省略 | 从主题和已有标签推断。未明确引擎的三维沿用 Blender，其他未定路线由 CineCraft 选型后补填 |
| blender | Blender Skills 和 NVIDIA 的 bpy 手册 |
| threejs、moderngl、python2d、cpp | 分别读取浏览器 Canvas 或 Three.js、GLSL、Python 2D 或 Manim、C++ 对应的 NVIDIA 手册 |
| remotion、hyperframes、native | 保留原框架流程。native 也适用于纯剪辑、实录和无代码的镜头 |

- 混合项目保持一份总简报和时间线。按镜头复制简报并限定该段的内容和 stack，继承全片禁用项及声音要求。实录作为独立素材保留。局部重拍继承原镜头的技术栈，先用 timeline.py plan 锁定范围。项目中记录技术栈、种子、源文件和参数，别写入本机技能绝对路径。
- 禁用项优先。排除 blender 时不得启动 Blender。排除 nano 时保留 CineCraft 和适用的 Blender 技能。显式要求其它引擎时按确认方案更新 stack。助手按语义修正关键词误判，尤其注意否定、参考片提到的工具和已有工程的实际引擎。
- 只做方案时停在 plan。status 只报进度。prepare 核对依赖，plan、make、revise、repair 按任务查代码手册，review、deliver 以 CineCraft 审片为准。未返回 production 时沿用原流程。没有 Python 时按本表手工选择。
- production.read 按先后列出需要参考的文件，第一次使用时读取，已读内容可复用。production.missing 逐项列出缺少的文件。优先查宿主技能清单和对应安装目录，缺失时说明影响，按现有 CineCraft 手册完成可行部分。用户指定的工具无法使用时明确说明，保留原规格。选词成功只表示已生成工作指引。
- [NVIDIA nano-code2video](https://github.com/NVlabs/nanolize/tree/main/nano-code2video/skill) 和 [Blender Skills](https://github.com/arjun988/blender-skills) 独立安装在 CineCraft 同级技能目录。Blender 包的九份共享手册保存在该目录的 references 下。按当前环境读取，避免复制过时副本。两者不改变原 662 条历史索引。

## Blender 操作

每次调用 Blender 前先参考 blender-director，再参考当前操作所需专项，包括后台 bpy、试渲染、修片和导出。结合其 Skill Routing 表补充手册。可用 blender_skills 指定包内任一专项的目录名，按需选取，保留未自动命中的风格与工种。检查 MCP 可用性。已有项目使用适合该工程的 MCP 或后台进程，在副本上操作。外部服务、付费渲染、发送资产与安装工具仍按用户授权处理。

- 开工前记录主体、尺度、轴心、材质、镜头焦距、动画和渲染目标。有参考图时读共享 reference-image-match、reference-analysis-template 和 visual-match-checklist，先对齐相机与轮廓，再做细节。按需要补看资产管线、命名和 MCP 手册。
- 建模阶段确定结构、拓扑和运动约束。近景检查接缝、接触、倒角、纹理尺度和反射。机位、布光、动画与合成按镜头复核。沿用[三处试渲染与动态小样](16-commercial.md)，试片简化参数只用于定位问题。审片阶段结合 lookdev 和 qa-review。只改局部时只处理相关对象、帧和相邻衔接。
- 分镜表按 [start,end) 保存帧区间，映射到 Blender 从 1 起算的闭区间时使用 [start+1,end]。固定帧率和采样时钟，局部重拍保持全局时间和未改镜头的种子。模拟需保留预滚与有效缓存。音频遵从简报，默认 MP4 有声交付沿用 48 kHz 立体声，全片无声时去掉音轨。

## 优化与复核

可以优先缓存未改镜头、复用材质和避免重复加载。涉及画面改变的优化，先固定同一镜头、种子、帧号、画幅、色彩变换和显示大小，对比最重材质近景、动作峰值、暗部与快速转场。正常速度回放检查闪烁、穿模、拖影和焦点。出现可见退化时恢复原设置再验证。无法证明不损失细节时保留较高质量版本。

全量渲染前保留 8–12 张代表性 PNG 逐张复核，合图用于快速定位。高风险处补查原尺寸局部和连续帧。按 [时间线](15-motion-and-edit.md) 复核目标段与两侧接点。最终按 [成片验收](17-review.md) 做全片解码、声音与画面复核。保留审片证据，区分脚本检测、实际观看和待确认项。
