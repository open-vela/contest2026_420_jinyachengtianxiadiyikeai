# 表情感知闲聊助手事件策略

> 冻结日期：2026-08-22
> 状态：主机决策层已实现并通过单元测试，实时摄像头与语音尚未接入

## 1. 当前结论

系统由四层组成：视觉感知、质量门控、事件状态机、语音或 Agent 对话。模型只提供人脸框和七类可见表情概率。决策层负责判断是否允许开口，语音层只能消费已经通过质量与时间门控的结构化事件。

首版默认规则如下：

1. 没有人脸时保持静默并清空候选状态。
2. 人脸过小、越界、比例异常、检测分数不足或裁剪异常时保持静默。
3. 单人 FER 最高概率低于 0.70 时保持静默。
4. 相同候选类别连续三次出现后才允许生成事件。
5. 同一类别遵守冷却时间，持续稳定时也不会逐帧重复播报。
6. 多人场景对每个表情类别的逐人概率取中位数。存在严格多数且中位数达到 0.70 时生成群体表情事件。意见分裂时只生成不带情绪判断的群体问候。
7. 正常状态连续稳定后等待至少 30 秒，再允许发起一次低侵扰闲聊。

## 2. 决策流程

```text
一帧中的人脸候选
        ↓
检测分数、尺寸、面积、边界、比例、裁剪质量检查
        ↓
无有效人脸 ──→ 静默并重置连续计数
        ↓
逐人七类概率
        ↓
单人取本人的概率，多人逐类别取中位数
        ↓
置信度与多人一致性检查
        ↓
连续三帧候选一致
        ↓
正常状态额外等待闲聊空闲期
        ↓
同类冷却检查
        ↓
结构化 SpeechEvent
        ↓
本地固定语音或 openvela AI Agent
```

## 3. 多人聚合细节

假设有效人脸数量为 `N`，第 `i` 张人脸对类别 `c` 的概率为 `p(i,c)`。群体分数定义为：

```text
group_score(c) = median(p(1,c), p(2,c), ..., p(N,c))
```

中位数降低单个异常高分对群体结论的影响。群体表情事件还要求该类别成为超过一半有效人脸的逐人最高类别。两人一喜一悲时没有严格多数，系统只问候多人，不声称群体情绪。

多人播报成立需要至少两张通过质量门控的人脸。检测器报告多人、有效脸少于两张时保持静默，以免把被截断或远处人脸当成有效参与者。

## 4. 默认参数

| 参数 | 默认值 | 原因 |
| --- | ---: | --- |
| YuNet 最低分数 | 0.60 | 现有 16 图阈值扫描中，降低阈值出现危险恢复结果和无脸误检 |
| FER 最低概率 | 0.70 | 低于此值先输出不确定，不驱动语音 |
| 最小人脸边长 | 48 px | 拒绝细节不足的远处人脸 |
| 最小画面面积占比 | 2% | 拒绝过小裁剪 |
| 人脸宽高比 | 0.60 至 1.67 | 拒绝明显异常框 |
| 稳定要求 | 连续 3 个推理帧 | 过滤单帧与两帧跳变 |
| 开心冷却 | 60 秒 | 保留及时庆祝感，同时限制重复 |
| 负向表情冷却 | 120 秒 | 降低打扰与误判影响 |
| 正常闲聊等待 | 30 秒 | 让正常状态可以发起对话 |
| 正常与多人冷却 | 300 秒 | 避免设备持续主动搭话 |

这些值属于首版工程起点。实时视频测试必须记录推理采样频率。若每秒只推理一帧，三帧意味着约三秒；若每秒推理五帧，三帧约为 0.6 秒。最终验收应同时固定帧数与最短持续时间。

## 5. 对话策略

| 事件 | 对话方向 | 限制 |
| --- | --- | --- |
| `happy` | 询问开心的事，邀请分享或共同庆祝 | 不断言快乐原因 |
| `neutral` | 轻量闲聊，例如询问今天发生的事 | 需要更长空闲期与冷却 |
| `sad` | 温和询问是否愿意说说 | 不诊断，不持续追问 |
| `angry` | 建议缓一缓，询问是否愿意聊 | 不评价行为或责任 |
| `fearful` | 询问是否需要陪伴或帮助 | 不判断危险程度 |
| `disgust` | 询问是否对眼前情况不舒服 | 不推断对象或原因 |
| `surprised` | 询问是否发生意外的事 | 保持开放表达 |
| `group_presence` | 对多人做普通问候 | 不输出群体情绪标签 |
| `group_happy` | 邀请大家分享好消息 | 需要严格多数与中位数门限 |

首版应提供静音开关、摄像头指示、语音打断、取消词、冷却时间配置和安静时段。模型输出不用于身份识别、心理诊断、医疗建议或自动联系第三方。

## 6. GitHub 同类项目调研

### 6.1 openvela AI Agent

官方仓库 [open-vela/packages_ai_agent](https://github.com/open-vela/packages_ai_agent) 已提供 openvela 上的 Agent 框架、多模型后端、工具、Skills、V4L2 摄像头视觉输入、语音通道、ASR、TTS 和主动说话能力。它适合作为本项目后期的对话与设备工具层。首版视觉状态机应保留在本项目中，向 Agent 发送结构化事件，避免让大模型直接依据每一帧决定是否播报。

### 6.2 Open-LLM-VTuber

[Open-LLM-VTuber/Open-LLM-VTuber](https://github.com/Open-LLM-VTuber/Open-LLM-VTuber) 是支持摄像头视觉、语音中断、主动说话和多种 ASR、TTS、LLM 后端的桌面陪伴项目。可以参考其对话交互和可打断语音设计。该项目面向桌面级运行环境，不能直接证明 openvela 或 K1 的资源可行性。

### 6.3 SoulSync

[shivapreetham/SoulSync](https://github.com/shivapreetham/SoulSync) 展示了表情分析、文本情感、语音识别、TTS 和上下文记忆的组合思路。它可作为功能拆分先例。仓库规模较小，工程成熟度和嵌入式适配需要独立评估，本项目不复制其实现。

### 6.4 DeepFace

[serengil/deepface](https://github.com/serengil/deepface) 展示了人脸检测、对齐、归一化与实时表情分析的完整主机端流程，并列出包括 YuNet 在内的检测后端。它适合交叉核对主机流程。其 Python 依赖和模型封装面向桌面环境，本项目只参考流水线结构和验证方法。

## 7. 代码与测试位置

| 内容 | 路径 |
| --- | --- |
| 决策状态机 | `app/companion/decision_policy.py` |
| 主机单元测试 | `tests/host/test_companion_policy.py` |
| 无眼镜笑脸证据 | `docs/evidence/2026-08-22_face-expression-smile-batch3.md` 和 `.json` |

当前九项测试覆盖无人脸静默、异常人脸静默、三帧稳定、状态变化重置、冷却、正常闲聊等待、多人中位数、多人数值冲突和单人低置信度静默。

主机复测命令：

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai
/home/fx0xm/.venvs/velak1-yolo/bin/python -m unittest -v \
  tests.host.test_companion_policy
```

2026 年 8 月 22 日结果：`Ran 9 tests`，`OK`。

## 8. 下一步

1. 准备两人或三人的授权静态图，验证 YuNet 能否稳定输出多张脸。
2. 将每张有效脸分别对齐和分类，补充真实多人中位数证据。
3. 接入主机摄像头，将推理采样率固定为 3 至 5 FPS，同时加入最短稳定秒数。
4. 先用本地 WAV 或主机 TTS 验证事件到语音的闭环。
5. 板卡到货后确认音频、摄像头和目标推理后端，再接入 openvela AI Agent。

## 9. 来源与许可边界

1. openvela AI Agent，Apache License 2.0，访问日期 2026-08-22：<https://github.com/open-vela/packages_ai_agent>
2. Open-LLM-VTuber，访问日期 2026-08-22：<https://github.com/Open-LLM-VTuber/Open-LLM-VTuber>
3. SoulSync，MIT License，访问日期 2026-08-22：<https://github.com/shivapreetham/SoulSync>
4. DeepFace，MIT License，模型许可证需逐项核查，访问日期 2026-08-22：<https://github.com/serengil/deepface>
5. OpenCV Zoo YuNet：<https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet>
6. OpenCV Zoo FER：<https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition>

所有外部项目只作为公开架构先例和风险检查来源。本仓决策层独立编写，未复制上述项目源码。
