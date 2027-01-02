# Zhuque Detector 首次环境与 API 配置引导

仅在首次初始化或脚本返回 `missing_api_key` 时读取本文件。

---

## 一、依赖安装

```bash
pip install requests
```

---

## 二、获取 Zhuque API Key

1. 前往腾讯 **EdgeOne Makers**（AI Gateway · 腾讯朱雀文本检测）申请并获取 API Key。
2. 严禁将密钥硬编码进脚本、文档或提交进 Git 仓库。

---

## 三、配置环境变量

配置永久变量后需重启终端或重新打开会话使其生效：

- **Windows PowerShell**：
  ```powershell
  # 永久写入当前用户环境变量（新开终端生效）
  setx ZHUQUE_API_KEY "<YOUR_ZHUQUE_API_KEY>"

  # 仅当前终端会话立即生效
  $env:ZHUQUE_API_KEY = "<YOUR_ZHUQUE_API_KEY>"
  ```
- **macOS / Linux（bash / zsh）**：
  ```bash
  export ZHUQUE_API_KEY="<YOUR_ZHUQUE_API_KEY>"
  ```

---

## 四、验收命令

配置完成后在技能根目录运行以下只读命令，能正常返回 JSON 账本状态即表示就绪：

```bash
python scripts/verify_zhuque.py --status
```
