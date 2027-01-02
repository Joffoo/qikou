# Qikou · 中文去 AI 味与检测 Agent Skills 套件

[中文](#中文) | [English](#english)

---

## 中文

本仓库整合了围绕中文写作“**检测 → 写给人看 → 写给检测器**”完整闭环的三个独立 Agent Skill：

| 技能 | 定位 | 核心机制 | 规范入口 |
| :--- | :--- | :--- | :--- |
| **`qikou`（气口）** | 写给人看 | 平实转述防照抄（禁四字以上原话搭配） + 双轨拟人语音盲听重述 | [skills/qikou/SKILL.md](skills/qikou/SKILL.md) |
| **`tuoke`（脱壳）** | 写给检测器 | 无 TTS 纯文本 ASD-STE100 原子剥壳 + 严格盲写重装，专攻极限压低 AI 率 | [skills/tuoke/SKILL.md](skills/tuoke/SKILL.md) |
| **`zhuque-detector`（朱雀检测）** | 验分与定位 | 自动清洗 Markdown / Obsidian 标记、按 `##` 分章缓存检测与额度保护 | [skills/zhuque-detector/SKILL.md](skills/zhuque-detector/SKILL.md) |

### 仓库结构

```text
qikou/
├── .gitignore
├── LICENSE
├── README.md
└── skills/
    ├── qikou/                        # 气口：听感去 AI 味（write for humans）
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── prompt-templates.md
    │   │   └── setup-guide.md        # 首次初始化与 API 配置引导
    │   └── scripts/
    │       └── text_to_wav.py        # 双轨 TTS（Gemini 3.8 Flash TTS / Windows SAPI）
    ├── tuoke/                        # 脱壳：极限过检（write for detectors）
    │   ├── SKILL.md
    │   └── references/
    │       └── prompt-templates.md
    └── zhuque-detector/              # 朱雀检测：分章检测与缓存账本
        ├── SKILL.md
        ├── references/
        │   ├── api-reference.md
        │   └── setup-guide.md        # 首次初始化与 API 配置引导
        └── scripts/
            └── verify_zhuque.py
```

### 环境配置

按需安装依赖与配置环境变量（均通过环境变量读取，仓库不含任何内置密钥；首次触发对应技能时 Agent 也会自动按需引导完成配置）：

- **`qikou`（双轨语音合成）**：
  - 推荐（高拟人语音轨道）：`pip install google-genai`，设置 `GEMINI_API_KEY`（或 `GOOGLE_API_KEY`）
  - 兜底（Windows 本地 SAPI）：`pip install pywin32`
- **`zhuque-detector`（朱雀检测）**：
  - 安装 `pip install requests`，设置 `ZHUQUE_API_KEY`
- **`tuoke`（纯文本脱壳）**：
  - 纯双子 Agent 协作，无额外脚本依赖

### 快速开始

#### 1. 安装三个 Skill 到本地项目

```bash
git clone https://github.com/Joffoo/qikou.git _tmp_qikou
cp -r _tmp_qikou/skills/* .agents/skills/
rm -rf _tmp_qikou
```

#### 2. 单独调用内置脚本

```bash
# qikou：生成盲听音频（自动优先 Gemini TTS，失败回退 Windows SAPI）
python skills/qikou/scripts/text_to_wav.py <input_text_path> [output_wav_path]

# zhuque-detector：按 ## 分章检测并输出加权 AI 率
python skills/zhuque-detector/scripts/verify_zhuque.py <input_text_path>

# zhuque-detector：查看本地额度账本估算（不发网络请求）
python skills/zhuque-detector/scripts/verify_zhuque.py --status
```

---

## English

This repository consolidates three Agent Skills forming a complete Chinese de-AI writing and verification suite:

- **[`skills/qikou`](skills/qikou/SKILL.md)** (**Write for humans**): Plain first-person fact paraphrasing (blocking 4+ char verbatim copying) paired with dual-track TTS blind auditory reconstruction (`gemini-3.8-flash-tts` with Windows SAPI fallback).
- **[`skills/tuoke`](skills/tuoke/SKILL.md)** (**Write for detectors**): Zero-TTS, pure-text ASD-STE100 atomic stripping + isolated blind reconstruction engineered to minimize AIGC detector confidence scores.
- **[`skills/zhuque-detector`](skills/zhuque-detector/SKILL.md)** (**Verify scores**): Tencent Zhuque AIGC detector CLI with automatic Markdown/Obsidian stripping, per-section `##` caching, and local quota safeguards.

### Quick Start

```bash
# Dependencies & environment variables
pip install google-genai pywin32 requests
export GEMINI_API_KEY="your-gemini-api-key"
export ZHUQUE_API_KEY="your-zhuque-api-key"

# Clone and install all three skills
git clone https://github.com/Joffoo/qikou.git _tmp_qikou
cp -r _tmp_qikou/skills/* .agents/skills/
rm -rf _tmp_qikou
```

---

## License

[MIT](LICENSE)
