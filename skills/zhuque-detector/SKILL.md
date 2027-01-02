---
name: zhuque-detector
description: "调用腾讯朱雀 AIGC 文本检测接口评估中文文本机器生成概率与章节分布。触发：朱雀检测、测AI率、查AIGC率、zhuque。仅负责检测打分，不负责改写去AI味（改写请用 qikou 或 tuoke）。"
---

# Zhuque Detector（朱雀 AIGC 文本检测）

评估中文文本的机器生成概率与章节分布。调用前需确保已配置环境变量 `ZHUQUE_API_KEY`。

---

## 一、脚本调用（在技能根目录执行）

首次调用或脚本返回 `missing_api_key` 时，**必须先读取** `[references/setup-guide.md](references/setup-guide.md)` 引导用户获取并配置 `ZHUQUE_API_KEY` 环境变量（严禁硬编码写入文件），确认生效后再执行检测。

内置脚本会自动清洗 YAML Frontmatter 与全部 Markdown / Obsidian 排版标记，默认按二级标题 `##` 分章检测（`<200` 字过短章节自动合并）并加权汇总整篇 AI 率，同时默认剥离多行围栏代码块：

```bash
# 默认模式：按 ## 分章检测 + 字数加权汇总（未改动章节 0 消耗命中缓存）
python scripts/verify_zhuque.py <待测文本文件路径>

# 最终定稿盖章：整篇合并直接送检
python scripts/verify_zhuque.py <待测文本文件路径> --whole

# 连同代码块一起检测
python scripts/verify_zhuque.py <待测文本文件路径> --keep-code

# 查看本地账本剩余额度估算（不发请求）
python scripts/verify_zhuque.py --status

# 通过标准输入检测
type input.txt | python scripts/verify_zhuque.py
```

---

## 二、额度保护与调用纪律

EdgeOne Makers 平台每月提供 **50 万 Token** 免费额度（约 `1.67×` 计费倍率）：

1. **四重本地保护**（账本位于技能目录 `quota_ledger.json`）：分章缓存复用（未改章节 0 消耗）、默认剥离代码块、月度 80% 预警 + 单日 8 万 Token 防呆软闸（`--force` 可强制跳过缓存与软闸）、`--whole` 留作临界区（`0.45 ~ 0.55`）终审。
2. **Agent 调用纪律**：单篇文章任务最多调用 **2 次**（改前初测 + 改后终测），严禁微调字句后反复刷接口；仅修改标题、增删图片、调整 Markdown 格式或个别错别字时禁止重测。

---

## 三、判读速查与完成标准

- **安全线**：`softmax_confidence < 0.50` 为人类写作安全线（越接近 `0.0` 越像人写，越接近 `1.0` 越像大模型生成）。
- **标签含义**：`Label 0` = 纯人类创作、`Label 1` = 纯 AI 生成、`Label 2` = 疑似 AI / 混合改写。
- **完成标准**：每次检测后必须向用户明确汇报整篇加权 `softmax_confidence`、`labels_ratio`、异常高分章节与剩余额度估算。
- **按需查阅**：仅当需要直接调用 HTTP API 或排查完整返回字段与标签定义时，再读取 `[references/api-reference.md](references/api-reference.md)`。
