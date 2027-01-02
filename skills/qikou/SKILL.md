---
name: qikou
description: "写给人看的听感去 AI 味双子 Agent 工作流（平实转述防照抄 + 双轨 TTS 盲听重述）。触发：听感去AI、语音去AI味、朗读测去AI、气口改文、qikou。不用于极限压低朱雀检测分（tuoke）、纯文本规则润色（humanizer-zh）或普通配音。"
---

# Qikou（气口）· 听觉节奏去 AI 工作流

通过高拟人 TTS 朗读将二维平面文字拉入真实时间流，借助大模型的多模态听觉理解自然语流停顿与说话语气，消除文字层面的八股套路、公文说明书腔与机械自回归节奏。

---

## 一、核心底线

1. **真实 TTS 发声**
   文本必须通过 `scripts/text_to_wav.py` 合成真实的 `.wav` 音频文件，严禁跳过发声环节。默认采用双轨路由：优先调用 `gemini-3.8-flash-tts` 合成高拟人朗读；无配置、无网络或调用失败时自动回退至本地 Windows SAPI 兜底。
2. **子 Agent 盲听隔离**
   负责重述的子 Agent 2 **严禁接收原稿文本底稿**。其输入仅包含三项：
   - 原稿的真实 TTS 音频文件（`.wav`，通过 `read_file` 直接读入聆听）；
   - 子 Agent 1 整理出的纯平实事实要点清单（保留第一人称、严禁照抄原句四字以上搭配，也严禁提取比喻、排比与假对立句式，彻底阻断句式传染）；
   - 目标字数参考 `{TARGET_CHARS}`（按原片段正文字数设置，防止重述注水扩写）。
3. **真实子 Agent 调度**
   事实整理（子 Agent 1）与盲听重述（子 Agent 2）均必须显式拉起独立子 Agent 执行，并下放给轻量或默认模型完成，无需锁死重型模型。

---

## 二、工作流架构

入口不设强行拦截门禁，将“要点卡片梳理”作为工作流前置的可选步骤：当输入是空泛想法或干瘪初稿时，可先走一轮要点卡片梳理充实真实经历与个人判断；若底稿信息量已足够，则直接从步骤 1 进入。

```
[可选步骤 · 要点卡片梳理]（按需通过访谈或卡片抽丝剥茧，补足个人立场与具体事实）
       │
       ▼
[步骤 1 · 子 Agent 1（轻量/默认模型）]：套用模板一，抽出平实事实要点清单
       │
       ▼
[步骤 2 · 双轨 TTS 发声]：text_to_wav.py（优先 Gemini 3.8 Flash TTS，Windows SAPI 兜底）
       │
       ▼
[步骤 3 · 子 Agent 2（轻量/默认模型）]：盲听隔离重述（read_file 听 wav + 事实要点 + 字数上限）
       │
       ▼
    交付成段正文
```

---

## 三、执行步骤与提示词模板

首次运行或未检测到 `GEMINI_API_KEY` / `GOOGLE_API_KEY` 时，先询问用户是否启用高拟人 Gemini TTS；若需要配置，**必须先读取** `[references/setup-guide.md](references/setup-guide.md)` 引导完成环境变量配置后再继续，否则直接走 Windows SAPI 兜底。

开始调度子 Agent 前，**必须先读取** `[references/prompt-templates.md](references/prompt-templates.md)`，获取 `模板一 · 事实整理` 与 `模板二 · 盲听重述` 及占位符（`{TEXT}`、`{WAV_PATH}`、`{TARGET_CHARS}`、`{FACT_SHEET}`）。

1. **按需梳理要点卡片**（可选）：若待改文本本身为空泛套话，先整理出一版高信息密度的事实与观点提纲形成底稿，形成含具体事实、数字与立场的底稿后进入下一步。
2. **事实整理**：拉起子 Agent 1，套用 `模板一 · 事实整理`，传入待改文本（`{TEXT}`）获取事实要点清单，同时统计待改片段的纯正文字数作为 `{TARGET_CHARS}`。
3. **双轨 TTS 发声**：在技能根目录运行 `python scripts/text_to_wav.py <待测文本路径> <wav输出路径>`（建议显式指定临时目录输出 `.wav`，避免落在工作区根目录）。
4. **盲听重述**：拉起子 Agent 2，套用 `模板二 · 盲听重述`（仅传入 `WAV_PATH`、`TARGET_CHARS` 与 `FACT_SHEET`，严禁传入原文文本）。子 Agent 2 调用 `read_file` 听音频并输出成段正文。

---

## 四、工具脚本

```bash
# 默认双轨模式（自动优先 gemini-3.8-flash-tts，失败自动回退 Windows SAPI）
python scripts/text_to_wav.py <待测文本文件路径> [wav输出路径]

# 强制指定引擎或音色
python scripts/text_to_wav.py <待测文本文件路径> [wav输出路径] --engine gemini --voice Aoede
python scripts/text_to_wav.py <待测文本文件路径> [wav输出路径] --engine sapi
```
