# VelaK1 EdgeVision 表情感知与语音陪伴方案

> 制定日期：2026-08-22
> 当前阶段：PREP
> 方案状态：三批授权静态图片基线与主机决策层完成，真实多人和实时序列待执行
> 首版原则：只估计摄像头中可观察到的面部表情，不判断真实心理状态或医学状态

## 1. 结论

首版采用两级视觉流水线：

1. YuNet 定位人脸并输出五个人脸关键点。
2. 对人脸进行裁剪与对齐。
3. MobileFaceNet 表情模型对 `112 × 112` 人脸图像分类。
4. 对连续帧结果进行置信度门限、时间平滑和冷却控制。
5. 将稳定事件交给语音策略，播放本地提示语或触发后续 Agent 对话。

首版无需 YOLO。OpenCV 在主机阶段负责摄像头读取、颜色转换、人脸检测模型调用、裁剪、对齐和结果可视化。真正输出表情类别的是神经网络模型，OpenCV 本身不提供可靠的心理状态判断。

## 2. 为什么首版不选 YOLO

| 需求 | YuNet 加表情分类器 | YOLO 人脸检测加表情分类器 |
| --- | --- | --- |
| 近距离单人场景 | 直接适用 | 能实现，但检测器更重 |
| 人脸关键点 | 官方 YuNet 输出五点 | 需要选择或训练带关键点的变体 |
| 人脸对齐 | 可直接使用五点结果 | 普通目标检测输出框不足以稳定对齐 |
| 表情分类 | 仍需要独立分类器 | 仍需要独立分类器 |
| 许可路径 | YuNet MIT，OpenCV Zoo FER 目录 Apache 2.0 | YOLO11 与 YOLOv8 官方 Ultralytics 路线存在 AGPL-3.0 提交风险 |
| K1 首版复杂度 | 较低 | 较高 |

YOLO 可以作为后续扩展，用于远距离多人、人脸与其他目标联合检测，或者安全帽、烟火和设备状态等复合场景。它不应成为当前表情识别闭环的前置条件。

## 3. 首版模型候选

### 3.1 人脸检测

* 模型：OpenCV Zoo YuNet。
* 作用：输出人脸框、置信度和五个人脸关键点。
* 许可：该模型目录包含 MIT License。
* 首版输入：主机测试可从摄像头原始分辨率缩放；正式输入尺寸在导出图审计后冻结。

### 3.2 表情分类

* 模型：OpenCV Zoo Facial Expression Recognition with Progressive Teacher。
* 骨干：MobileFaceNet。
* 输入：`112 × 112`。
* 官方类别：`angry`、`disgust`、`fearful`、`happy`、`neutral`、`sad`、`surprised`。
* 官方仓库给出的 RAF-DB 评估准确率：`88.27%`。
* 许可：该模型目录声明全部文件采用 Apache License 2.0。

准确率来自特定数据集评估，不能直接当作本项目在本人、不同光照、遮挡和摄像头条件下的准确率。本项目必须建立独立的自测集。

## 4. 数据流

```text
USB 摄像头或静态图片
        ↓
OpenCV 读取与 RGB 转换
        ↓
YuNet 人脸框和五点关键点
        ↓
最大人脸选择与人脸对齐
        ↓
112 × 112 表情分类
        ↓
连续帧概率平滑
        ↓
稳定表情事件
        ↓
本地语音规则或 ai_agent
        ↓
扬声器播报与可选追问
```

## 5. 首版交互策略

首版只对持续稳定的可见表情做温和反馈，禁止把单帧分类结果描述为用户真实情绪。

| 稳定标签 | 首版行为示例 |
| --- | --- |
| `happy` | “看起来你在微笑，有什么开心的事愿意分享吗？” |
| `sad` | “我看到你的表情有些低落，要不要听个轻松的笑话？” |
| `surprised` | “好像发生了让你惊讶的事，愿意和我说说吗？” |
| `neutral` | 默认不主动打扰 |
| `angry`、`fearful`、`disgust` | 统一使用低侵扰问候，首版不细分心理含义 |

建议初始控制参数：

* 单帧最低置信度：`0.70`，最终值根据自测调整。
* 稳定要求：相同候选连续 `3` 个推理帧。
* 实时阶段还需加入最短持续秒数，避免推理频率变化改变触发体验。
* 开心播报冷却：`60` 秒；负向表情冷却：`120` 秒；正常状态和多人冷却：`300` 秒。
* 正常状态稳定后等待 `30` 秒，可以发起一次低侵扰闲聊。
* 多人时逐类别取有效人脸概率的中位数，并要求严格多数支持情绪类别；分歧时只做群体问候。
* 人脸过小、遮挡严重、裁剪异常或置信度不足时输出 `unknown`，不触发语音。

## 6. 能力边界和隐私

1. 系统输出是面部表情类别估计，不能诊断抑郁、焦虑、痛苦、危险程度或真实意图。
2. 用户可能在表演、抑制表情或因文化与个体差异呈现不同表情。
3. 演示前需要取得被拍摄者同意，并提供明显的摄像头工作指示。
4. 首版默认本地处理，不上传视频，不进行身份识别，不建立人脸身份库。
5. 调试证据优先保存模型输出、时间戳和匿名统计。保存人脸图片时必须由参与者明确选择，并登记用途和删除方式。
6. 语音文案使用“看起来”“我观察到”等不确定表达，避免断言用户心理状态。

## 7. 板卡到货前执行顺序

### 阶段 F0：许可证和模型固定

1. 固定 OpenCV Zoo 提交 revision。
2. 保存 YuNet 和表情模型各自的 LICENSE。
3. 下载 ONNX 权重到工作区外的模型缓存。
4. 计算模型大小和 SHA256。
5. 审计 ONNX 输入、输出、算子和动态维度。

### 阶段 F1：静态图片主机基线

1. [x] 使用三张本人授权的正脸图片验证 YuNet。
2. [x] 保存人脸框、关键点和对齐后 `112 × 112` 图像哈希，图片本体留在仓库外。
3. [x] 运行表情分类并保存七类概率。
4. [x] 每个输入连续运行三次，验证结果确定性。
5. [x] 覆盖无脸、侧脸、低光、模糊、遮挡和闭眼场景。
6. [x] 覆盖未戴眼镜正面与侧面微笑。
7. [ ] 覆盖多人和错误文件场景。

### 阶段 F2：摄像头和时间平滑

1. 使用 Windows 或 WSL 可访问的 USB 摄像头建立实时输入。
2. 记录每级耗时、总帧率和峰值内存。
3. [x] 在主机决策层加入 `unknown`、三帧稳定和冷却控制。
4. 将已测试决策层接入实时摄像头，并增加最短持续秒数。
5. 使用本地 WAV 文件完成语音播报闭环。

### 阶段 F3：目标运行时审计

1. 检查 openvela 当前是否有可用 OpenCV DNN 或 ONNX 推理路径。
2. 若没有完整 OpenCV，保留相同模型，将预处理、推理和后处理拆成可移植模块。
3. 根据算子清单评估 TFLM、厂商后端、CPU 或 RVV 路线。
4. 只有板端静态图片结果与主机参考结果一致后，才接入摄像头和语音。

## 8. 首版验收标准

* 静态图片能输出人脸框、五点关键点、对齐图和七类概率。
* 固定输入连续运行三次，最高类别和概率差满足记录的容差。
* 无脸和低置信度输入不会触发语音。
* 稳定窗口能够过滤短暂误判。
* 同一表情在冷却期内不会重复播报。
* 语音规则、模型版本、阈值、测试图片授权和所有 SHA256 均有记录。
* 主机结果与板端结果的差异可以量化。

## 9. 主要风险

| 风险 | 当前处理 |
| --- | --- |
| 表情与真实感受不一致 | 只描述可见表情，使用不确定文案 |
| 单帧误判触发频繁 | 时间平滑、持续时间和冷却控制 |
| 训练数据偏差 | 建立本人和实际光照条件下的独立测试集 |
| 模型算子无法在 openvela 运行 | 先完成 ONNX 算子审计，再选择目标运行时 |
| 摄像头到货前不可验证板端 | 静态图片和主机摄像头先建立参考结果 |
| 许可证或权重来源不完整 | 固定 revision、LICENSE、下载地址和 SHA256 |

## 10. 官方来源和论文

* OpenCV, `opencv_zoo`, Facial Expression Recognition with Progressive Teacher, Apache 2.0 directory declaration and model interface, accessed 2026-08-22: https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition
* OpenCV, `opencv_zoo`, YuNet face detector model directory and MIT License, accessed 2026-08-22: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
* OpenCV, `opencv_zoo`, project license and model-specific-license notice, accessed 2026-08-22: https://github.com/opencv/opencv_zoo
* Jiang et al., 2021, “Progressive Teacher: Boosting Facial Expression Recognition by A Semi-Supervised Progressive Teacher”, IEEE International Conference on Computer Vision, DOI: 10.1109/ICCV48922.2021.00366.
* Barsoum, Zhang, Canton Ferrer, and Zhang, 2016, “Training Deep Networks for Facial Expression Recognition with Crowd-Sourced Label Distribution”, ACM International Conference on Multimodal Interaction, DOI: 10.1145/2993148.2993165, preprint: https://arxiv.org/abs/1608.01041
* Mollahosseini, Hasani, and Mahoor, 2017, “AffectNet: A Database for Facial Expression, Valence, and Arousal Computing in the Wild”, IEEE Transactions on Affective Computing, DOI: 10.1109/TAFFC.2017.2740923, preprint: https://arxiv.org/abs/1708.03985

## 11. 下一步

显式 `unknown`、人脸质量门控、多人中位数、三帧稳定、正常闲聊等待和冷却策略已经实现并通过主机单元测试。下一步补充真实多人和错误文件，再接入主机 USB 摄像头与本地语音；板端语音动作必须等待真机视觉、音频和资源测试通过。
