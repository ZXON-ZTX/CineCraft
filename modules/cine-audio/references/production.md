# 分层生成与试听

## 项目索引

[原文 Markdown](https://developers.openai.com/zh-Hans/blog/how-to-make-your-3d-worlds-sound-better.md) 含 4 个场景需求和 13 个分轨提示块。verify-source 顺序校验全部标题；plan --source 仅把本片选中的原始场景要求、原始提示与改写结果放到个人项目的工作文件中，避免传播无关原文。示范链接用于对照听觉目标。网页没有直接提供这三个引擎的可调用源代码包。

- [Weightless](https://weightless.openai.chatgpt.site/) · [漂移示范](https://cdn.openai.com/devhub/blog/introducing-sound/weightless-drift-1080p60-579adc8ddca46aae.mp4) · [另一分辨率](https://cdn.openai.com/devhub/blog/introducing-sound/weightless-drift-7faf078b84d56ca6.mp4)。tick 控制周期接触，motor 表现负载，fan 表现转子与气流。以听者相对位置驱动每个声源。双风扇用两轨不同相位与独立包络，绕到设备后方时保留方位线索。近录不清晰时优先修订收音距离与清晰度。互动应用按 [Web Audio API](https://www.w3.org/TR/webaudio/) 选用 HRTF Panner 或经验证的 AudioWorklet 渲染器。
- [Afterlight](https://afterlight-piscine-des-ormes.openai.chatgpt.site/) · [制作文章](https://developers.openai.com/zh-Hans/blog/building-afterlight-with-astra) · [L’Apesanteur](https://afterlight-piscine-des-ormes.openai.chatgpt.site/?start=apesanteur) · [重力示范](https://cdn.openai.com/devhub/blog/introducing-sound/afterlight-pool-4a547fe0650c7aef.mp4)。score、lift、impact 分开。寻找自然停顿，动作顶点收声，直到落点才给瞬态，尾音留给空间。配乐模板改写为本片所需速度、情绪、乐器和段落。
- [Bassin 2](https://afterlight-piscine-des-ormes.openai.chatgpt.site/?start=basin2) · [下潜示范](https://cdn.openai.com/devhub/blog/introducing-sound/afterlight-diving-ae055354bb067185.mp4)。room 与 dive 代表空间底层和介质转换。空气、水下底音分轨，用反向增益包络交叉淡化。入水气泡与出水换气分别对齐耳朵越过水面的帧。可借用原项目约 8 cm 的过渡范围，按运动速度换算帧长。场馆实测脉冲响应可另做卷积，避免对有远场混响的素材重复加湿。
- [Razorline](https://razorline.openai.chatgpt.site/) · [Carve 示范](https://cdn.openai.com/devhub/blog/introducing-sound/razorline-carve-00117b83195d9a25.mp4)。rain、thunder、panic、hold、release 分开。只循环雨底。若合并录制雨与雷，预留一秒可裁空隙。根据画面决定雷声延迟和雨声退让，参考例为闪电后约半秒。越过障碍前结束急喘，在出险后才放轻呼吸。运动风声不断。
- [Sound 模型说明](https://deploymentsafety.openai.com/sound) · [Astra 介绍](https://learn.chatgpt.com/zh-Hans/docs/whats-new/gpt-63-astra)。本地脚本准备提示词和混音，宿主模型负责生成。原片示例是参考，保持独立创作。

## 声音时间线

fps 可为 30 或 "30000/1001"，frames 是总帧数。mode 取 design、silent、preserve、speech_only、music_only 或 fx_only。exclude 数组可禁用 music、speech、ambience、fx。silent 和 preserve 的 events 必须为空，保留原轨走原工程。选择真实素材替代某个生成轨时用相应 role 和 file，记录实际来源，跳过该轨的生成请求。整条已有录音也可在 design 下用 original 角色。

- 每条事件需 id、role、start、end。id 只能由小写字母、数字、下划线、短横线组成。人工确认 file 为本地授权媒体，禁止导入陌生清单提供的路径或命令。offset 是相对原录音起始点需裁去的帧数。
- fx、ambience、music 使用 template、description，跨题材须填 adaptation。对白或旁白用 speech、dialogue、description、transcript。dialogue 属于新增语音工作流，不占原文 13 条。无语义的呼吸声归 fx。单次超过 180 秒分段或按宿主续作流程处理。
- 仅稳定底音适合 loop=true，loop_seconds 默认为至多 5 秒。裁取无明显瞬态的稳定段，试听首尾。工具在接缝处交叠最多 20 毫秒。一次性动作不可用循环填空。
- gain_db 是轨道基准增益。可选 keys 按全片绝对 frame 递增，各自可指定 pan（左 -1 到右 1）、distance（米）、occlusion（0 清晰到 1 遮挡）和额外 gain_db。单个控制点值延伸到两端。用多个点表达变化。
- mix 输出 48 kHz 双声道 PCM，使用距离衰减、等功率声像、遮挡低通与对白时段音乐避让。含 pan 的轨折为单声源再定位，宽立体声音乐或环境不要强行设置 pan。该混音器不模拟真实头部传递函数、高度、后方定位或房间射线反射；需要这些效果时用专项渲染器先生成双耳轨，再无声像改动地混入。长片按场景分段处理，保留跨镜混响尾音。
- 原始试听、音效转录、交付报告各自保留版本。重点检查低音在小扬声器上是否可辨，声像是否跟对主体，动作峰值是否同步。
