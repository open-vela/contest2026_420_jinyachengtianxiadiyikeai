# VelaK1 EdgeVision 表情模型替换协议

> 冻结日期：2026-08-23
> 当前阶段：PREP
> 协议状态：一次性 MUTFER 外部测试已执行并失败，本轮结果永久冻结

## 1. 结论

旧 MobileNetV3 Small 模型、旧验证门限和已打开的 76 张 V_Expression 测试结果作为历史失败基线永久保留。该批 76 张图片不得再参与模型选择、增强选择、超参数调整、阈值校准或新模型发布判断。

新一轮采用以下数据边界：

| 用途 | 数据 | 数量 | 可见范围 |
| --- | --- | ---: | --- |
| 开发与模型选择 | V_Expression 原 train 加 val | 432 | 可训练，可做固定协议交叉验证 |
| 历史测试 | V_Expression 原 test | 76 | 已打开，只保留历史记录 |
| 新外部最终测试 | MUTFER2024 四类均衡子集 | 288 | 文件可做完整性审计，标签推理结果保持关闭 |

新实验实际使用 432 张开发图片和 288 张新外部测试图片，共 720 张，符合 500 到 800 张的项目约束。历史测试图不计入新实验。

## 2. 模型比较范围

第一轮比较三个 ImageNet 初始化的轻量或常见卷积骨干：

1. MobileNetV3 Small 1.0。
2. ResNet18。
3. EfficientNet-B0。

三者使用相同的 YuNet 五点对齐图、固定四类顺序、固定图像增强、固定交叉验证折叠和相同的 macro F1 选择规则。模型选择只读取 V_Expression 的 432 张开发图片。

三折比较已经完成。ResNet18 的平均 macro F1 为 `0.910135`，EfficientNet-B0 为 `0.796694`，MobileNetV3 Small 为 `0.665927`。ResNet18 的领先幅度超过 0.02，现按冻结规则选为替换候选骨干。MUTFER2024 在本轮比较中保持关闭。

最终候选模型和所有类别门限提交到 Git 后，才允许运行一次 288 张 MUTFER2024 外部测试。外部测试结果无论成败都不得用于同一轮回调参数。

最终 ResNet18 已使用 432 张开发图完成固定预算训练。检查点 SHA256 为 `7fcd1b331d6524a6a37cc1b435cb1bfd59b150de0d6ea23f2f653fd5b2efcd0c`，ONNX SHA256 为 `6f2557451c00fdb6cb3a34ecb92c8917a1d8870adafb2ece93b85d2162b89448`。四类门限来自 432 条唯一折外预测，门限文件 SHA256 为 `5e3a437df34d319b304d051ab5521499c9d42fdf030922d45aaa0fe344102eac`。

## 3. 新外部最终测试集

数据源为 Tshibangu 和 Tapamo 发布的 MUTFER2024 Version 2：

* DOI：`10.17632/vxtwysdsjw.2`。
* 发布日期：2025-04-02。
* 许可证：CC BY 4.0。
* 官方描述规模：13,032 张，七类。
* 本项目使用：`angry`、`happy`、`neutral`、`sad` 各 72 张，共 288 张。
* 固定抽样种子：`20260823`。
* 抽样规则：各类在官方 API 返回清单中固定种子无放回抽样，并跨类别排除相同 SHA256。
* 存储：仓库外 WSL 模型缓存，Git 仓只保存下载工具和完整清单。

缓存位置：

```text
/home/fx0xm/work/model-cache/public-datasets/mutfer2024/external-final-test
```

## 4. 泄漏控制

MUTFER2024 当前公开文件名只包含类别和时间戳，没有人物编号。当前无法证明 288 张图片内部的身份完全隔离，也无法基于官方元数据统计人物数。因此采用以下限制：

1. 288 张图片全部只作外部最终测试，不抽取任何图片加入开发集。
2. 不查看现有模型对这 288 张图的类别、概率、混淆矩阵或准确率。
3. 文件解码、尺寸、哈希和重复内容审计不属于模型结果查看，可以在测试打开前执行。
4. 最终报告必须注明人物身份元数据缺失，不能声称完成了人物隔离外部测试。
5. 当前 dHash 距离不大于 4 的近似图像对有 3 组。它们仅占全部两两组合的极小部分，但会轻微降低有效独立样本量，正式结果需同时披露。
6. YuNet 预处理可以在正式推理前运行，但只能产生检测、几何质量和对齐结果，不得加载任何表情分类模型。
7. 正式端到端指标的分母固定为 288。无人脸、多脸、裁剪过重或关键点异常样本均计作未识别，不能从分母删除。

## 5. 固定模型选择协议

1. 将 432 张 V_Expression 开发图按人物做固定分组交叉验证。
2. 三个骨干使用完全相同的折叠、损失函数、增强、优化器候选和最大训练轮数。
3. 主指标为折叠汇总 macro F1，次指标为最低类别召回率。
4. 若主指标差异小于 0.02，优先选择参数量更小、ONNX 算子更简单、目标运行时更容易支持的模型。
5. 模型骨干、训练参数、ONNX 文件和阈值文件提交后，才打开 MUTFER2024。
6. 正式外部测试发布门槛继续使用 macro F1 至少 0.75、每类召回率至少 0.65、允许播报类别的选择性精确率至少 0.90。
7. 任何类别未通过门槛时，对应语音动作保持关闭。

## 6. 冻结的预处理规则

YuNet SHA256 为 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`，检测阈值为 0.60。样本必须恰好含一张有效人脸，最短边至少 48 像素，面积至少占画面 2%，宽高比在 0.60 到 1.67，五点关键点均位于画面内，检测框可见面积比例至少为 0.85。

在没有运行表情分类的前提下，288 张中有 224 张成功对齐，25 张裁剪过重，32 张多脸，6 张无人脸，1 张关键点越界。预处理证据 SHA256 为 `c2c5ec46d73724ca868d8b88a95c176369879b67ad059c0a678e51f690e22de5`。

## 7. 复现命令

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai

/home/fx0xm/.venvs/velak1-yolo/bin/python \
  tools/face_expression/prepare_mutfer_holdout.py \
  --output /home/fx0xm/work/model-cache/public-datasets/mutfer2024/external-final-test \
  --evidence docs/evidence/2026-08-23_mutfer2024-external-holdout-manifest.json \
  --per-class 72 \
  --seed 20260823 \
  --workers 8
```

重复执行会复用哈希一致的文件。需要重新抽样时必须新建协议版本、修改种子并说明原因，不能在看过正式结果后静默替换图片。

冻结预处理命令：

```bash
/home/fx0xm/.venvs/velak1-yolo/bin/python \
  tools/face_expression/align_mutfer_holdout.py \
  --manifest docs/evidence/2026-08-23_mutfer2024-external-holdout-manifest.json \
  --source-root /home/fx0xm/work/model-cache/public-datasets \
  --yunet /home/fx0xm/work/model-cache/weights/face_detection_yunet_2023mar.onnx \
  --output /home/fx0xm/work/model-cache/public-datasets/mutfer2024/external-final-test-aligned224-v1 \
  --evidence docs/evidence/2026-08-23_mutfer2024-yunet-alignment.json \
  --score-threshold 0.60
```

## 8. 来源

* Tshibangu, Rogerant; Tapamo, Jules, 2025, “MUTFER2024”, Mendeley Data, Version 2, DOI `10.17632/vxtwysdsjw.2`, https://doi.org/10.17632/vxtwysdsjw.2
* Howard et al., 2019, “Searching for MobileNetV3”, IEEE/CVF ICCV, DOI `10.1109/ICCV.2019.00140`, https://arxiv.org/pdf/1905.02244
* He et al., 2016, “Deep Residual Learning for Image Recognition”, IEEE/CVF CVPR, DOI `10.1109/CVPR.2016.90`, https://arxiv.org/pdf/1512.03385
* Tan and Le, 2019, “EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks”, ICML, PMLR 97, https://proceedings.mlr.press/v97/tan19a/tan19a.pdf

## 9. 一次性外部测试结果

冻结提交 `7276c68` 后，MUTFER2024 于 2026 年 8 月 23 日执行一次正式表情推理。224 张有效对齐图片的 macro F1 为 `0.446489`；将 64 张质量拒绝输入保留在 288 张分母后，端到端 macro F1 为 `0.394654`。四类端到端召回率均低于 0.65，冻结门限的跨域选择性精确率均低于 0.90，三个发布门槛全部失败。

本轮模型、门限和结果不再调整。下一轮如继续训练，可把已打开的 MUTFER 当作开发资料，但必须另建全新的独立最终留出集。所有表情类别与 neutral 闲聊继续保持静默。
