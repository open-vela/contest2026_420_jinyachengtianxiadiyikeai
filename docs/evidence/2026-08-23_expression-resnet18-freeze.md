# ResNet18 表情候选冻结记录

> 日期：2026-08-23
> 阶段：PREP
> 结论：候选模型、ONNX、折外门限和 MUTFER 预处理规则已冻结；外部表情测试尚未执行，语音保持关闭。

## 1. 最终训练

最终候选只读取 V_Expression 原训练与验证部分，共 108 名人物、432 张图。旧 76 张测试图和 MUTFER2024 均未进入训练。训练采用官方 ImageNet 初始化的 ResNet18，固定种子 `20260823`，先训练分类头 5 轮，再整体微调 10 轮。

| 项目 | 值 |
| --- | --- |
| 参数量 | 11,178,564 |
| 检查点 SHA256 | `7fcd1b331d6524a6a37cc1b435cb1bfd59b150de0d6ea23f2f653fd5b2efcd0c` |
| ONNX SHA256 | `6f2557451c00fdb6cb3a34ecb92c8917a1d8870adafb2ece93b85d2162b89448` |
| ONNX 大小 | 44,704,780 字节 |
| 输入 | `float32 [1,3,224,224] RGB` |
| 输出 | `float32 [1,4]`，顺序为 happy、angry、sad、neutral |

大文件保存在仓库外缓存 `/home/fx0xm/work/model-cache/runs/expression-resnet18-final-v1`，仓库保存哈希、模型契约、训练记录和复现工具。

## 2. 折外门限

门限只使用三折交叉验证产生的 432 条唯一折外预测，目标选择性精确率为 0.90，每类至少接受 20 个预测。

| 类别 | 门限 | 接受数 | 正确数 | 折外选择性精确率 |
| --- | ---: | ---: | ---: | ---: |
| happy | 0.47147286 | 101 | 98 | 0.970297 |
| angry | 0.40166593 | 110 | 103 | 0.936364 |
| sad | 0.44231266 | 104 | 94 | 0.903846 |
| neutral | 0.73530030 | 81 | 73 | 0.901235 |

门限文件 SHA256 为 `5e3a437df34d319b304d051ab5521499c9d42fdf030922d45aaa0fe344102eac`。

## 3. CUDA 与 ONNX 一致性

RTX 4060 上对同一输入运行 100 次。PyTorch CUDA 与 ONNX Runtime CUDA 输出类别一致，最大绝对 logit 误差为 `3.337860107421875e-06`，通过 `1e-4` 容差。模型单次前向中位耗时分别为 1.936050 ms 和 1.527084 ms，均不含解码、YuNet 和预处理。

ONNX checker 通过。图包含 49 个节点，算子集合为 Add、Conv、Flatten、Gemm、GlobalAveragePool、MaxPool 和 Relu。该结果只证明 x86 主机 CUDA 链路；K1 运行时兼容性仍待板端后端验证。

## 4. MUTFER 预处理冻结

在运行任何表情分类前，使用 SHA256 固定的 YuNet 进行人脸检测和五点对齐。固定规则为：检测分数至少 0.60；必须恰好一张人脸；最短边至少 48 像素；面积至少占画面 2%；宽高比在 0.60 到 1.67；五点关键点均在画面内；检测框至少 85% 面积可见。

预处理结果只描述输入质量：

| 状态 | 数量 |
| --- | ---: |
| 成功对齐 | 224 |
| 裁剪过重 | 25 |
| 多张人脸 | 32 |
| 未检测到人脸 | 6 |
| 关键点越界 | 1 |

64 张拒绝样本将在最终端到端指标中计为未识别，不会从总分母删除。预处理证据 SHA256 为 `c2c5ec46d73724ca868d8b88a95c176369879b67ad059c0a678e51f690e22de5`，其中明确记录 `expression_inference_executed: false`。

## 5. 冻结边界

1. 后续正式测试必须读取上述模型、ONNX、门限、YuNet 和对齐证据的固定哈希。
2. MUTFER 只允许执行一次正式表情推理。
3. 正式结果无论通过或失败，均原样提交，不得回调本轮模型、门限或质量规则。
4. 当前所有表情类别与 neutral 主动闲聊均保持静默。

## 6. 关联证据

```text
docs/evidence/2026-08-23_expression-backbone-cv.json
docs/evidence/2026-08-23_expression-resnet18-final-training.json
docs/evidence/2026-08-23_expression-resnet18-cuda-onnx-parity.json
docs/evidence/2026-08-23_expression-resnet18-onnx-audit.json
docs/evidence/2026-08-23_mutfer2024-yunet-alignment.json
models/expression-resnet18/model.yaml
models/expression-resnet18/thresholds.json
```
