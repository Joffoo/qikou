# Qikou 首次环境与 API 配置引导

仅在首次初始化或环境缺少 `GEMINI_API_KEY` / `GOOGLE_API_KEY` 时读取本文件。

---

## 一、依赖安装

```bash
# 推荐：高拟人语音轨道（Gemini 3.8 Flash TTS）
pip install google-genai

# 兜底：Windows 本地 SAPI 机械音轨道
pip install pywin32
```

---

## 二、获取 Gemini API Key

1. 登录 **Google AI Studio** 创建并复制一条 API Key。
2. 严禁将密钥直接写入脚本、Markdown 笔记或提交进 Git 仓库。

---

## 三、配置环境变量

脚本会自动读取 `GEMINI_API_KEY` 或 `GOOGLE_API_KEY`。配置永久变量后需重启终端或重新打开会话使其生效：

- **Windows PowerShell**：
  ```powershell
  # 永久写入当前用户环境变量（新开终端生效）
  setx GEMINI_API_KEY "<YOUR_GEMINI_API_KEY>"

  # 仅当前终端会话立即生效
  $env:GEMINI_API_KEY = "<YOUR_GEMINI_API_KEY>"
  ```
- **macOS / Linux（bash / zsh）**：
  ```bash
  export GEMINI_API_KEY="<YOUR_GEMINI_API_KEY>"
  ```

---

## 四、跳过配置的兜底行为

若用户暂不方便配置 `GEMINI_API_KEY`，明确告知：`text_to_wav.py` 将自动回退至 **Windows 本地 SAPI 机械音**。流程可照常跑通，但拟人停顿与语势弱于 Gemini 3.8 Flash TTS。
