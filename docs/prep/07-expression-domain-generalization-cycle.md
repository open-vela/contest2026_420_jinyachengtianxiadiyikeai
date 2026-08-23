# 表情模型第三轮跨域开发协议

> 制定日期：2026-08-23
> 状态：HOLD，等待新外部数据归档与许可核验
> 语音状态：全部表情类别与 neutral 主动闲聊关闭

## 1. 结论

第二轮 ResNet18 在 V_Expression 的人物分组三折 macro F1 为 0.910135，在 MUTFER2024 的 288 张端到端外部测试上降至 0.394654。主要问题是数据域偏移，继续扩大骨干或修改当前门限缺乏证据。

第三轮开发集拟固定为 656 张有效对齐图：

| 来源 | 角色 | 数量 |
| --- | --- | ---: |
| V_Expression 原 train 与 val | 受控正面域 | 432 |
| 已打开的 MUTFER2024 有效对齐部分 | 非受控真实域 | 224 |
| 合计 | 第三轮开发候选 | 656 |

该规模符合 500 到 800 张约束。旧 V_Expression test 76 张和 MUTFER 288 张正式测试结果只保留作历史评估，不能再作为第三轮发布证明。

## 2. 新外部留出集候选

首选候选为 Abu Raihan 与 Syed Muntasin Fayaz 于 2026 年 8 月 19 日发布的 “Emotion Detection Dataset”，DOI `10.17632/3n57hnbh4z.1`。官方页面声明：

1. 原始集包含 2,050 张图片，来自 50 名参与者。
2. 使用手机拍摄，覆盖变化光照、脸部方向和背景。
3. 类别包含 anger、fear、happy、neutral 和 sad。
4. 按参与者划分 train、validation 和 test，比例为 70%、15% 和 15%。
5. 许可证标记为 CC BY 4.0。

本项目只需要 anger、happy、neutral 和 sad。若归档检查通过，计划从官方 test 分区固定抽取每类 20 张，共 80 张，使第三轮开发与最终测试总量为 736 张。

候选当前保持 HOLD。发布日期很新，官方 API 在 2026 年 8 月 23 日核验时超时，尚未确认归档内部文件名、人物编号、分区文件、原始图与增强图边界、每类 test 数量和逐文件哈希。

## 3. 采用前硬门槛

以下项目全部通过后，才能下载并建立关闭留出集：

1. 官方归档可以稳定下载，版本固定为 1。
2. 许可证文本与页面的 CC BY 4.0 一致，且原始图片来源确由发布者采集。
3. test 分区确实按人物隔离，能够从文件结构或官方清单复核。
4. 四个目标类别各至少有 20 张原始图片。
5. 原始图片与增强图片可明确区分，最终测试只使用原始图片。
6. 80 张候选图通过 SHA256、解码、完全重复和近似重复检查。
7. 选择工具只读取文件名、分区、尺寸和哈希，不运行任何表情模型。
8. 清单、种子、下载工具和哈希提交后，才允许一次性正式推理。

任一门槛失败时放弃该候选，继续寻找许可证和人物分区同样清楚的来源。

## 4. 第三轮训练原则

1. 保持 YuNet 0.60 和当前质量规则，防止同时改变检测与分类变量。
2. 先用相同 ResNet18 骨干训练跨域基线，判断数据多样性带来的增益。
3. 训练采样按来源和类别平衡，防止 432 张 V_Expression 压过 224 张 MUTFER。
4. 阈值只从开发集折外预测校准，新外部 80 张不得参与任何门限选择。
5. 报告 V_Expression 域、MUTFER 域和混合域的分项指标，避免单一平均值掩盖失败类别。
6. 若新外部测试仍失败，继续保持语音静默并原样保留结果。

## 5. 当前限制

MUTFER 公开文件名没有人物编号，因此 224 张 MUTFER 开发图无法做可靠的人物分组折叠。第三轮内部指标仍可能乐观。最终判断必须依赖候选新数据中明确按人物隔离的 test 分区。

## 6. 来源

* Raihan, Abu; Fayaz, Syed Muntasin, 2026, “Emotion Detection Dataset”, Mendeley Data, Version 1, DOI `10.17632/3n57hnbh4z.1`, https://data.mendeley.com/datasets/3n57hnbh4z/1
* Tshibangu, Rogerant; Tapamo, Jules, 2025, “MUTFER2024: A new dataset for South African emotion recognition”, Data in Brief 60, article 111592, DOI `10.1016/j.dib.2025.111592`, https://pmc.ncbi.nlm.nih.gov/articles/PMC12136705/pdf/main.pdf
* He, Kaiming; Zhang, Xiangyu; Ren, Shaoqing; Sun, Jian, 2016, “Deep Residual Learning for Image Recognition”, IEEE/CVF CVPR, https://arxiv.org/pdf/1512.03385
