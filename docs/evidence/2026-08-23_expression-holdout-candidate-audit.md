# 第三轮表情最终留出集候选审计

> 审计日期：2026-08-23
> 审计范围：公开元数据、目录、文件名、内容类型、尺寸、SHA256 与小文件魔数
> 表情推理：未执行
> 当前结论：两个候选淘汰，一个候选保持 HOLD

## 1. 结论

| 候选 | 固定版本 | 判定 | 核心原因 |
| --- | --- | --- | --- |
| Emotion Detection Dataset | DOI `10.17632/3n57hnbh4z.1` | REJECT | 公开目录没有声明的主体级 train、validation、test 结构，原图和增强图混放，API 可见部分存在五组跨标签完全重复 |
| SM_Image_Dataset | DOI `10.17632/szv5dymjzj.2` | REJECT | 392 个文件全部为 `.ENCR`，没有公开解密方法，抽查内容无法识别为常见图片格式 |
| BookClub artistic makeup and occlusions face data | DOI `10.17632/yfx9h649wz.3` | HOLD | 许可、主体目录和表情定义具备可用潜力，但表情分区位于外部 Google Drive，文件清单与哈希尚未取得 |

本轮没有下载大型归档，没有运行 YuNet 或表情分类器，也没有打开任何新的最终测试标签。第三轮模型训练暂不启动。

## 2. 可复现方法

审计工具：

```text
tools/face_expression/audit_expression_holdout_candidates.py
```

机器可读结果：

```text
docs/evidence/2026-08-23_expression-holdout-candidate-audit.json
```

复核命令：

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai
python3 tools/face_expression/audit_expression_holdout_candidates.py \
  --output docs/evidence/2026-08-23_expression-holdout-candidate-audit.json
```

工具固定读取 Mendeley 的 snapshot、folders 和 files 公共接口。文件审计仅使用元数据中的名称、扩展名、内容类型、尺寸和 SHA256。SM 候选额外读取一个小文件的前 32 字节，用于判断常见图片魔数。

## 3. Emotion Detection Dataset

官方元数据声明 50 名参与者、2,050 张原图、11,942 张增强后图片，以及主体级 70%、15%、15% 的训练、验证和测试划分。公开 API 的实际结构只有 `emotion_dataset` 及 Anger、Fear、Happy、Neutral、Sad 五个类别目录，没有任何主体或数据分区目录。

文件接口对每类恰好返回 1,000 条，共 5,000 条，其中 81 个 `.heic` 和 4,919 个增强 `.jpg`。返回结果无法证明完整性。可见部分有 4,995 个唯一 SHA256，并发现五组跨标签完全重复：

| 文件时间戳 | 标签冲突 |
| --- | --- |
| `20251012_115324.heic` | Anger 与 Sad |
| `20251012_115326.heic` | Anger 与 Sad |
| `20251012_115330.heic` | Anger 与 Sad |
| `20251012_111309.heic` | Neutral 与 Sad |
| `20251012_111312.heic` | Neutral 与 Sad |

审稿式判断：页面文字中的主体隔离声明无法从交付归档复核，跨标签完全重复又直接破坏标签一致性。该候选不能作为最终留出集，也不进入第三轮开发集。

## 4. SM_Image_Dataset

官方元数据声明 75 名年龄 18 至 22 岁的参与者和 392 张七类表情图片。API 实际返回 Angry 47、Disgust 45、Fear 53、Happy 64、Neutral 70、Sad 51、Surprised 62，共 392 个文件。

全部 392 个文件使用 `.ENCR` 扩展名和 `application/octet-stream` 内容类型。抽查 `01_Ang (10).ENCR` 的前 32 字节为：

```text
a0f7b47c52f28944947e7b31687bdb1a96c5c2a868f488548dade5c4c6d540cd
```

该字节序列不匹配 JPEG、PNG、GIF 或 BMP 魔数。官方说明没有给出解密程序、算法或密钥。392 条记录包含 389 个唯一 SHA256 和三组类内重复，没有发现跨标签完全重复。

审稿式判断：无法使用公开步骤稳定解码，后续训练者也无法独立复现。因此该候选淘汰。

## 5. BookClub 条件候选

BookClub Version 3 由 Stanislav Selitskiy、Natalya Selitskaya 和 Marina Koloeridi 发布，许可证为 CC BY 4.0。官方页面声明 21 名主体，年龄覆盖二十多岁至六十多岁，包含化妆、眼镜、首饰、口罩、头饰、不同头部旋转和曝光。表情后缀定义为 AN、CE、DS、HP、NE、SA、SC 和 SR。

该数据集满足三项关键条件：

1. 文件目录按 `S1` 至 `S21` 表示主体，有条件实现主体级隔离。
2. 目标四类 anger、happiness、neutral 和 sadness 均有明确后缀。
3. CC BY 4.0 允许在署名和变更说明条件下共享与修改数据。

当前仍有四项阻断：

1. 表情分区 `bc2e` 通过单独的 Google Drive 链接提供，没有进入 Mendeley 公共目录接口。
2. 当前网络无法连接该 Drive 下载地址，文件大小、清单和哈希未知。
3. 每名主体的四类覆盖情况未知，尚不能设计无泄漏的 80 张抽样。
4. Mendeley 主归档约 5.19 GB，当前没有证据证明下载主归档可以获得相同的表情分区。

配套 MATLAB 代码仓库已确认公开，审计时 HEAD 为 `7b276d7b4a69aae974e9128099502f4e221ea9f9`，许可证为 GPL 3.0。项目只把它作为数据结构参考，不复制其训练实现。

## 6. BookClub 采用门槛

必须全部满足以下条件，才允许建立新的关闭留出集：

1. 取得 `bc2e` 的稳定直接下载方式并记录原始归档 SHA256。
2. 解压后确认 `S1` 至 `S21` 主体目录和四类表情后缀。
3. 固定若干完整主体作为最终测试，训练和测试不能共享主体或同一拍摄会话。
4. 从关闭主体中确定每类 20 张，共 80 张，优先覆盖正面、侧面、眼镜、遮挡和曝光变化。
5. 运行解码、完全重复、近似重复、尺寸、许可和清单检查。
6. 提交选择脚本、种子和哈希后，再允许一次正式表情推理。

若 Drive 分区无法复现下载，BookClub 直接淘汰并继续寻找带主体编号与可验证许可的数据集。

## 7. 来源

1. Raihan, Abu; Fayaz, Syed Muntasin, 2026, “Emotion Detection Dataset”, Mendeley Data, Version 1, DOI `10.17632/3n57hnbh4z.1`, https://data.mendeley.com/datasets/3n57hnbh4z/1
2. Panchal, Saima; Khan, Manish, 2024, “SM_Image_Dataset”, Mendeley Data, Version 2, DOI `10.17632/szv5dymjzj.2`, https://data.mendeley.com/datasets/szv5dymjzj/2
3. Selitskiy, Stanislav; Selitskaya, Natalya; Koloeridi, Marina, 2021, “BookClub artistic makeup and occlusions face data”, Mendeley Data, Version 3, DOI `10.17632/yfx9h649wz.3`, https://data.mendeley.com/datasets/yfx9h649wz/3
4. Selitskiy, Stanislav, “IJCAI2021”, GitHub repository, audited commit `7b276d7b4a69aae974e9128099502f4e221ea9f9`, https://github.com/Selitskiy/IJCAI2021
