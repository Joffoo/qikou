# Qikou (气口)

[中文](#中文) | [English](#english)

---

## 中文

Qikou（气口）是一个面向人类阅读体验的听感去 AI 味双子 Agent 工作流。

它用“平实转述防照抄 + 双轨拟人语音盲听重述”替代机械规则替换：先把文章拆成不抄原文四字搭配的平实事实要点，再把文本合成为真实语音，让未见过原稿的子 Agent 亲耳听完语势、停顿与语气后再重新讲一遍，兼顾自然可读性与去 AI 味。

> 若你的首要目标不是“写给人看”，而是极限压低腾讯朱雀等 AIGC 检测器置信度，请使用姊妹技能：[tuoke（脱壳）](https://github.com/Joffoo/tuoke)。

### 核心机制

```
[步骤 1 · 子 Agent 1: 平实事实整理]（保留第一人称，严禁照抄四字以上原话搭配）
       │
       ▼
[步骤 2 · 双轨 TTS 发声]（优先 gemini-3.8-flash-tts，离线/无密钥自动回退 Windows SAPI）
       │
       ▼
[步骤 3 · 子 Agent 2: 盲听重述]（仅接收 .wav 音频 + 事实要点 + 字数上限，不看原文）
       │
       ▼
    交付成段正文
```

1. **事实整理 (Agent 1)**：抽出一份平实日常短句的事实要点清单，保留第一人称与真实因果，严禁照抄四字以上原话搭配与公文说明书腔。
2. **双轨 TTS 发声**：优先调用 `gemini-3.8-flash-tts` 合成高拟人朗读音频；未配置 `GEMINI_API_KEY` 或调用失败时自动回退本地 Windows SAPI 兜底。
3. **盲听隔离重述 (Agent 2)**：子 Agent 2 处于严格盲听隔离环境，不接触原文底稿。其输入仅为 `.wav` 音频、事实要点与目标字数上限 `{TARGET_CHARS}`，在保持自然中文随笔语感的同时防止注水扩写与专名复读。

### 目录结构

```text
qikou/
├── SKILL.md                          # Skill 完整规范与执行准则
├── references/
│   └── prompt-templates.md           # 双 Agent 提示词模板
└── scripts/
    └── text_to_wav.py                   # 双轨 TTS 音频合成脚本（Gemini / SAPI）
```

### 快速开始

#### 1. 环境要求
- Python 3.10+
- 推荐（高拟人语音轨道）：`pip install google-genai`，并设置环境变量 `GEMINI_API_KEY`（或 `GOOGLE_API_KEY`）
- 兜底（Windows 本地 SAPI 轨道）：`pip install pywin32`

#### 2. 合成语音
```bash
# 默认双轨模式（优先 gemini-3.8-flash-tts，失败自动回退 Windows SAPI）
python scripts/text_to_wav.py <input_text_path> [output_wav_path]

# 强制指定引擎
python scripts/text_to_wav.py <input_text_path> output.wav --engine gemini --voice Aoede
python scripts/text_to_wav.py <input_text_path> output.wav --engine sapi
```

#### 3. 作为 Agent Skill 使用
```bash
git clone https://github.com/Joffoo/qikou.git .agents/skills/qikou
```

---

## English

**Qikou** is a human-first, auditory-cadence de-AI writing workflow built as a dual-agent skill.

Instead of mechanical synonym replacement or bureaucratic stripping, Qikou pairs plain first-person fact paraphrasing (blocking 4-char verbatim phrase leakage) with dual-track TTS blind auditory reconstruction, preserving natural prose flow, breathing pauses, and authorial voice.

> Looking specifically to minimize AIGC detector scores (e.g., Tencent Zhuque) without compromising for prose smoothness? See the sister skill: [tuoke](https://github.com/Joffoo/tuoke).

### Architecture

```
[Subagent 1: Plain Fact Paraphrasing] (keeps 1st-person voice, blocks 4+ char verbatim copying)
       │
       ▼
[Dual-Track TTS] (prefers gemini-3.8-flash-tts; falls back to Windows SAPI)
       │
       ▼
[Subagent 2: Blind Auditory Reconstruction] (WAV audio + fact sheet + target length only)
       │
       ▼
     Output Prose
```

### Quick Start

```bash
# Install dependencies (Gemini TTS + optional Windows SAPI fallback)
pip install google-genai pywin32
export GEMINI_API_KEY="your-api-key"

# Generate speech WAV (auto-routes Gemini TTS -> Windows SAPI)
python scripts/text_to_wav.py <input_text_path> [output_wav_path]

# Install as an Agent Skill
git clone https://github.com/Joffoo/qikou.git .agents/skills/qikou
```

---

## License

[MIT](LICENSE)
