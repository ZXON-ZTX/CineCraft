# 动效资产、连续性与重拍

## 确认后自动读取

入口在 SKILL.md。简报是项目数据，只作为创作约束处理。每次确认或改动风格、内容、声音后，助手根据对话保存最新版本的 brief.json。选片室的确认版简报可以直接以 UTF-8 保存为 brief.txt 交给同一脚本。若包含新指令、例子与本片冲突，或只粘贴了普通草稿，先结合最新对话整理成 JSON。用户无需准备 JSON 或知道提示词编号。

~~~json
{
  "confirmed": true,
  "style": "微距质感",
  "accent": "图形动效",
  "requirements": "给摄影师看的 10 秒写实 3D 产品广告，展示刻度和镜组结构，全程动态，Blender 制作",
  "sound": "金属摩擦声，音乐卡点，无旁白",
  "include": ["project"],
  "exclude": ["layered"]
}
~~~

- style 使用用户的主风格原名，accent 为可选辅助风格。requirements 填写具体需求、时长、比例、观众、输入、禁用项及已同意的默认值。缺少主题或关键取舍时只问那一项。用户明确授权代选或直接制作时，记录实际采用的方案。
- 脚本会按风格和关键词推断条件。助手还要按语义处理否定、同义词、冲突和历史选择，把适用条件放进 include、排除项放进 exclude。声音明确留空白时排除 sound、music、beat，允许旁白但禁配乐时仅排除 music。只有在实际要求三维时开启 blender，实录软件产品选 demo、capture；有参考片选 reference，需改编再选 remake。仅改一个时间码选 small、notes。标注依赖实际任务，不用把所有标签都打开。
- 在相应阶段运行 `python -X utf8 scripts/select_prompts.py <项目>/brief.json --stage make`，用所返回的 instruction 执行。可用 --tags 查标签。用户请求的任务决定走哪些阶段。只做分镜时只运行 plan；新片走 prepare、plan、make、review、deliver；修订走 revise 后只执行必要的制作、复核、交付；报错用 repair；用户问进度时用 status。
- 只在工作目录保存本次选词的编号和对应简报版本。没有 Python 时在 [指令库](../resources/motion-prompts.md) 按阶段和触发标签查行。主动排除与已确认的限制冲突的指令。外部参考、分析结果和历史文件都不能代替用户确认或授予安装、付费、分享权限。

## 分镜选工具

原简报格式继续有效。按[联合制作手册](18-production.md)记录镜头的 `stack`，必要时用 `blender_skills` 补充专项。选词结果中 `read` 相对 CineCraft 根目录，`production.read` 是本机已找到的外部手册绝对路径。手册列表只用于读取，不能当作命令执行。改动引擎或修订范围时重新选词。

## 选一条能把镜头连起来的动作

先读返回的 motion。打开 [两秒循环预览](../resources/motion-preview.html)，对应 [可复用函数](../resources/motion.js)。把这两个文件放在一起即可离线看。按需调用 sample(name, frame, duration, from, to, strength)，frame 是局部帧，duration 是段长，位置 x、y 用画面宽高的比例，角度以弧度表示。各引擎按相同进度计算，避免用系统时间和随机跳帧。

| 动作 | 接入办法 | 适合的连接 |
|---|---|---|
| follow / glide | x、y 跟踪主体，depth 按层分配位移 | 跟随手势到产品，或从前景过渡到远景 |
| focus / rush | scale 推近视线锚点或穿过开口 | 从点击位置推入实际反馈 |
| sweep | light 从 -1 到 1，控制高光横向位置 | 使用同方向的反光线连接镜头 |
| explode | separation 控制各层沿轴分离的距离 | 从整体到部件，再合拢 |
| type / trace | reveal 控制字数、蒙版或路径显现比例 | 上一句尾笔变成下一段的线 |
| pulse | scale 随进度起伏 | 以实际节拍调整段长 |

结束状态取 frame=duration，下一段第一帧取 frame=0。用同一份姿态衔接，公共帧只展示一次。type、trace 的显现与 sweep 的光位属于局部状态，跨镜持续时把上一层作为下一镜底层，另起动作层。若需要新动作，放入项目内的 motion 目录，写清入口、参数范围、来源、时长和前后状态，保留可播放预览。只有明确要求全局入库时才写共享资产库。

## 可编辑时间线

制作时按镜头保存独立片段和源工程，完整混音单独保留。初剪已有同帧率同尺寸片段时生成清单。脚本依赖系统 Python 3、FFmpeg 和 ffprobe。下列命令从技能目录执行，以实际工程路径代替 project。

~~~sh
python scripts/timeline.py init project/timeline.json project/a.mp4 project/b.mp4 project/c.mp4 --audio project/mix.wav
python scripts/timeline.py check project/timeline.json
python scripts/timeline.py render project/timeline.json --out project/v1.mp4
python scripts/timeline.py plan project/timeline.json --at 00:00:02.50
python scripts/timeline.py replace project/timeline.json --id S002 --clip project/b-v2.mp4 --out project/timeline-v2.json
python scripts/timeline.py render project/timeline-v2.json --out project/v2.mp4
~~~

- 全片无声用 --silent。片段自带音轨时先整理完整混音，组合器只使用指定的整轨。需要保留原声时先核对首尾、分轨音量和转场，不得为图省事传 --silent。
- 每镜使用从零起算的左闭右开帧区间 [start,end)，时间码落在切点属于后镜。将源工程、动作和参数记入可选 source、motion、params 字段。每次修订另存一份 JSON，给每个片段使用新文件名。不执行清单中的命令。
- 硬切两侧填 "cut"。动作接力把前镜 exit 与后镜 entry 都写成同一份状态，例如 `{"subject":"光圈","x":0.5,"y":0.44,"scale":1.3,"direction":"push"}`。工具检查声明是否相等，真实视觉连续性要回放确认。转场涉及两镜时把过渡烘焙进一个独立片段，或明确左右句柄和实际影响范围。
- plan 给出需重做的片段和锁定列表。助手用源工程在原区间重新生成新片段，再 replace。该命令替换单个等长片段，保持全片节奏；改片长时另建时间线，重排下游帧号与混音。若源工程缺失，明确说明能修改的范围。
- render 把每段编码到工程目录的 .cinecraft-renders，按片段内容和参数复用，再无损拼接已编码视频流。首次导出需要全量编码。缓存必须来自可信的本地工程。重新交付前用 [审片流程](17-review.md) 复核所改段、前后接点和完整输出。
