# 表情模型第三轮开发清单冻结记录

> 生成日期：2026-08-23
> 范围：开发数据清单与采样权重
> 训练状态：未执行
> 表情推理状态：未执行

## 1. 结论

第三轮开发候选已固定为 656 张有效对齐人脸。全部文件通过路径和 SHA256 复核，清单行规范化哈希为：

```text
db74985200426abfce2d7ed6d7fb2cec7df743cff9fbeda65fb0f9b8ba8176a1
```

| 来源 | happy | angry | sad | neutral | 合计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| V_Expression 开发部分 | 108 | 108 | 108 | 108 | 432 |
| 已打开的 MUTFER2024 有效对齐部分 | 59 | 52 | 52 | 61 | 224 |
| 合计 | 167 | 160 | 160 | 169 | 656 |

V_Expression 包含 108 名开发主体。MUTFER2024 公开文件没有主体编号，不能证明其 224 张图内部完成身份隔离。

## 2. 固定采样权重

训练采样权重采用两层平衡：

1. V_Expression 与 MUTFER2024 各占总采样权重的 0.5。
2. 每个来源内部，happy、angry、sad 和 neutral 各占该来源权重的 0.25。
3. 因此每个“来源加类别”组合占总权重的 0.125。
4. 组合内每张图片等权。

该规则用于降低受控 V_Expression 图片数量较多带来的支配效应，同时保留 MUTFER 的姿态、光照、背景和设备变化。

## 3. 输入依据

| 输入 | SHA256 |
| --- | --- |
| V_Expression 对齐清单 | `08a156ecae89d473fad5d1a9e64e9470be3e21fe35e9bca6f7dd1164f5c18243` |
| MUTFER YuNet 对齐记录 | `c2c5ec46d73724ca868d8b88a95c176369879b67ad059c0a678e51f690e22de5` |

V_Expression 只读取原 train 与 val，共 432 张。已经打开的原 test 76 张永久排除。MUTFER 只读取 `alignment_status=aligned` 的 224 张，原 288 张正式测试结果已经成为历史证据，不再承担最终测试角色。

## 4. 审稿式限制

1. MUTFER 缺少主体 ID，可能含同一人的相邻或相似图像。
2. 第三轮内部随机拆分会面临潜在身份泄漏，不能作为发布证明。
3. 656 张开发清单已经固定，但模型训练仍需等待新的独立最终留出集完成关闭。
4. 未来内部评估必须分别报告 V_Expression 和 MUTFER 指标，不能只报告混合平均值。
5. 新的 80 张最终留出集不能参与骨干选择、增强选择、停止轮数或门限校准。

## 5. 复核命令

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai

python3 tools/face_expression/prepare_expression_cycle3_manifest.py \
  --v-manifest /home/fx0xm/work/model-cache/public-datasets/v-expression/prepared/v-expression-4class-aligned224-v2/manifest.csv \
  --v-root /home/fx0xm/work/model-cache/public-datasets/v-expression/prepared/v-expression-4class-aligned224-v2 \
  --mutfer-alignment docs/evidence/2026-08-23_mutfer2024-yunet-alignment.json \
  --mutfer-root /home/fx0xm/work/model-cache/public-datasets/mutfer2024/external-final-test-aligned224-v1 \
  --output docs/evidence/2026-08-23_expression-cycle3-development-manifest.json

python3 -m pytest -q tests/host/test_prepare_expression_cycle3_manifest.py
```

## 6. 文件

```text
docs/evidence/2026-08-23_expression-cycle3-development-manifest.json
tools/face_expression/prepare_expression_cycle3_manifest.py
tests/host/test_prepare_expression_cycle3_manifest.py
```
