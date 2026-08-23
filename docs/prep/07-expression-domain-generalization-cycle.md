# 表情模型第三轮跨域开发协议

> 制定日期：2026-08-23
> 状态：HOLD，两个候选已淘汰，BookClub 等待表情分区复现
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

656 张开发清单已经逐文件生成并冻结。V_Expression 四类各 108 张；MUTFER 的 happy、angry、sad 和 neutral 分别为 59、52、52 和 61 张。采样时两个来源各占 0.5 总权重，每个来源内四类等权。训练继续保持关闭，等待新的独立最终留出集先完成固定。

## 2. 新外部留出集候选

第一候选 “Emotion Detection Dataset” 已淘汰。官方元数据声明主体级 train、validation 和 test 划分，公开 API 实际只暴露一个按类别组织的目录。API 可见的 5,000 条记录混合 81 个 HEIC 原图和 4,919 个增强 JPG，没有主体编号和分区目录，并发现五组跨标签完全重复。页面声明无法从交付结构复核。

第二候选 “SM_Image_Dataset” 已淘汰。它的 392 个公开文件全部使用 `.ENCR`，没有公开解密步骤。抽查内容也不匹配常见图片魔数，训练与评测无法复现。

当前条件候选为 BookClub artistic makeup and occlusions face data Version 3，DOI `10.17632/yfx9h649wz.3`。官方页面声明 21 名主体，目录使用 `S1` 至 `S21`，并给出 AN、HP、NE 和 SA 等表情后缀，许可证为 CC BY 4.0。该结构有条件支持主体级最终留出。

BookClub 的表情分区 `bc2e` 放在独立 Google Drive 链接中。当前网络没有取得该文件，Mendeley 公共 API 也没有返回表情分区文件。因此其归档大小、逐文件哈希、四类覆盖和直接下载可复现性仍未知。当前继续保持 HOLD，不下载约 5.19 GB 的主归档，也不运行表情推理。

若 BookClub 门槛通过，计划从完全关闭的主体中固定选择 anger、happy、neutral 和 sad 各 20 张，共 80 张，使第三轮开发与最终测试总量为 736 张。

## 3. 采用前硬门槛

以下项目全部通过后，才能下载并建立关闭留出集：

1. BookClub `bc2e` 表情归档可以稳定下载，数据版本固定为 3。
2. 许可证文本与页面的 CC BY 4.0 一致，且原始图片来源确由发布者采集。
3. 最终测试按完整人物隔离，能够从 `S1` 至 `S21` 目录和清单复核。
4. 四个目标类别各至少有 20 张原始图片。
5. 原始图片与增强图片可明确区分，最终测试只使用原始图片。
6. 80 张候选图通过 SHA256、解码、完全重复和近似重复检查。
7. 选择工具只读取文件名、分区、尺寸和哈希，不运行任何表情模型。
8. 清单、关闭主体、种子、下载工具和哈希提交后，才允许一次性正式推理。

任一门槛失败时放弃该候选，继续寻找许可证和人物分区同样清楚的来源。

## 4. 第三轮训练原则

1. 保持 YuNet 0.60 和当前质量规则，防止同时改变检测与分类变量。
2. 先用相同 ResNet18 骨干训练跨域基线，判断数据多样性带来的增益。
3. 训练采样按来源和类别平衡，防止 432 张 V_Expression 压过 224 张 MUTFER。
4. 阈值只从开发集折外预测校准，新外部 80 张不得参与任何门限选择。
5. 报告 V_Expression 域、MUTFER 域和混合域的分项指标，避免单一平均值掩盖失败类别。
6. 若新外部测试仍失败，继续保持语音静默并原样保留结果。

机器可读开发清单位于 `docs/evidence/2026-08-23_expression-cycle3-development-manifest.json`，规范化行哈希为 `db74985200426abfce2d7ed6d7fb2cec7df743cff9fbeda65fb0f9b8ba8176a1`。

## 5. 当前限制

MUTFER 公开文件名没有人物编号，因此 224 张 MUTFER 开发图无法做可靠的人物分组折叠。第三轮内部指标仍可能乐观。最终判断必须依赖候选新数据中明确按人物隔离的 test 分区。

## 6. 来源

1. Raihan, Abu; Fayaz, Syed Muntasin, 2026, “Emotion Detection Dataset”, Mendeley Data, Version 1, DOI `10.17632/3n57hnbh4z.1`, https://data.mendeley.com/datasets/3n57hnbh4z/1
2. Panchal, Saima; Khan, Manish, 2024, “SM_Image_Dataset”, Mendeley Data, Version 2, DOI `10.17632/szv5dymjzj.2`, https://data.mendeley.com/datasets/szv5dymjzj/2
3. Selitskiy, Stanislav; Selitskaya, Natalya; Koloeridi, Marina, 2021, “BookClub artistic makeup and occlusions face data”, Mendeley Data, Version 3, DOI `10.17632/yfx9h649wz.3`, https://data.mendeley.com/datasets/yfx9h649wz/3
4. Tshibangu, Rogerant; Tapamo, Jules, 2025, “MUTFER2024: A new dataset for South African emotion recognition”, Data in Brief 60, article 111592, DOI `10.1016/j.dib.2025.111592`, https://pmc.ncbi.nlm.nih.gov/articles/PMC12136705/pdf/main.pdf
5. He, Kaiming; Zhang, Xiangyu; Ren, Shaoqing; Sun, Jian, 2016, “Deep Residual Learning for Image Recognition”, IEEE/CVF CVPR, https://arxiv.org/pdf/1512.03385
