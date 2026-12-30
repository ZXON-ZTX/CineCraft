# 联合调用与故障修复

每次进入 CineCraft 都调用 [Cine Audio](../modules/cine-audio/SKILL.md) 和相关模块。助手负责运行，用户不需要另行指定。以当前用户授权为边界，分析或进度查询不触发生成，未确认时只检查入口和声音约束。单纯检索执行 query_skills.py，单纯拆片执行 reverse_video_probe.py 并加入声源分析。进入制作则走下面的流程。

## 项目工作流

1. 先执行 select_prompts.py。检查 modules.audio、catalog、motion、simready、production.read、missing。音频未命中时按功能迁移参考手法。核对生成模式和排除项，尤其是旁白、音乐、已有音轨和静音。结合用户简报用自然语言校正，禁止擅自覆盖禁用项。
2. 每次有声制作必须读取 [项目模板](../modules/cine-audio/references/production.md)，根据听者和画面写 scene.json，并按所选项目的声音层生成请求。可在线时用 score.py plan --source 对照原文。使用 Sound 或用户指定的工作流实际获得音轨，逐轨复听。所选的原项目是设计依据，演示视频不作采样。已有音轨可记作 original，记录授权文件路径。静音走 silent 并验无音轨；原声锁定走 preserve 并对比原声。
3. 工具索引优先检查匹配的实际用途和许可。对三维镜头提供明确 assets 列表，例如 ["办公椅","glass bottle"]。先查项目和已授权缓存，再看 simready 结果。unmatched_assets 非空时换英文词、拆分产品与部件、去掉型号重新检索，再评估其它授权库或补建。不能把搜索结果数量当成资产已使用。
4. 用选定的动效和实际技术栈制作，不适用时写明具体原因。涉及 Blender 时先执行导演与专项指引和三处试渲染；软件拍摄用 Capture 实录；分镜接力、局部重拍、音频事件和导出同步走同一帧率。使用时间线时必传 --timeline。每个阶段对已有输入运行下方工具并读取输出。
5. 对照用户要求和分镜表，检查每个必要模块的实际产物。交付时必须用 --video 检查最终文件，有声合成还要提供 --scene。收到 human_review_pending 后继续逐段审听和画面复核，保留结论，才能交付。仅返回模块名称、生成提示词、路径或检索命中都不代表制作完成。

## 可执行入口

示例在技能根目录运行，路径是项目工作区占位。缺少对应输入时略去该可选参数。输出使用新的版本名。报告保存在工作目录内，公开前检查其中的本地路径与创作数据。

~~~sh
python -X utf8 scripts/pipeline.py brief.json --stage prepare --reference ref.mp4 --probe-dir probe-v1 --out prep-v1.json
python -X utf8 modules/cine-audio/scripts/score.py plan scene.json --source --out requests-v1.json
python -X utf8 scripts/pipeline.py brief.json --stage make --scene scene.json --mix-out master.wav --out mix-v1.json
python -X utf8 scripts/timeline.py init timeline.json shot1.mp4 shot2.mp4 --audio master.wav
python -X utf8 scripts/timeline.py render timeline.json --out movie.mp4
python -X utf8 scripts/pipeline.py brief.json --stage deliver --timeline timeline.json --scene scene.json --video movie.mp4 --mp4 --size 1920x1080 --dynamic --out check-v1.json
~~~

## 发现问题当场修复

- 检查返回码和状态。缺少手册、索引、分轨、解码器、输出或出现 repair_required 时，追查源文件、当前技能安装位置、工具路径与版本，先在临时目录复现。修复本地可逆故障后按同一个输入重跑。不得伪造文件、删掉必需模块、放宽验收条件或伪造通过。
- 声音过轻时先听独奏、测峰值，再提高有效信号，必要时按生成工具规则重做该轨。语言、材质、空间运动错误先改对应提示词或控制点。确认播放头、单位、资产结构与射线遮挡，检查跨切点连续性。
- 真正缺少外部能力时，优先完整利用仍可用的环节。按用户指定的授权处理替代、联网、费用和安装。未完成的部分要明确告知。
