# 朱雀 AIGC 检测接口参考

仅在需要直接调用 HTTP API 或排查完整返回字段与标签定义时读取本文件。日常使用推荐直接运行 `scripts/verify_zhuque.py`。

---

## 一、直接请求 HTTP API

- **接口地址**：`https://ai-gateway.edgeone.link/v1/providers/zhuque-text/classify`
- **请求方式**：`POST`
- **Header**：
  - `Content-Type: application/json`
  - `Authorization: Bearer <ZHUQUE_API_KEY>`（需自行从环境变量 `ZHUQUE_API_KEY` 提供）
- **Body**：
  ```json
  {
    "text": "待检测的中文文本内容..."
  }
  ```

---

## 二、返回参数说明

### 返回示例

```json
{
  "status": "success",
  "softmax_confidence": 0.0035,
  "ratio_confidence": 1,
  "labels_ratio": {
    "0": 1.0,
    "1": 0.0,
    "2": 0.0
  },
  "segment_labels": [
    {
      "text": "文本片段...",
      "label": 0,
      "conf": 0.9965,
      "order": 1,
      "position": [0, 150]
    }
  ],
  "usage": {
    "total_tokens": 150
  },
  "msg": ""
}
```

### 参数字段含义

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `status` | string | 请求状态，通常为 `"success"`。 |
| `softmax_confidence` | float | **核心指标**。整体 AI 置信度得分，范围 `0.0 ~ 1.0`。<br>• 越接近 `1.0`：大模型生成概率越高；<br>• 越接近 `0.0`：人类手写概率越高；<br>• 行业通常以 **`< 0.50`** 作为判断为人类写作的安全合格线。 |
| `ratio_confidence` | float | 判定分类的占比置信度。 |
| `labels_ratio` | object | 全文中三种分类标签的比例分布，格式为 `{"0": 比例, "1": 比例, "2": 比例}`。 |
| `segment_labels` | array | 分段检测详情，当输入长文本时按段落分别输出判定：<br>• `text`: 当前段落文本；<br>• `label`: 该段的判定标签（见下方 Label 说明）；<br>• `conf`: 该段落针对当前 label 的置信度；<br>• `order`: 段落序号；<br>• `position`: `[起始字符偏移, 结束字符偏移]`。 |
| `usage.total_tokens` | int | 当前文本消耗的 token / 字符数。 |

### Label 分类定义

| 标签 (Label) | 名称 | 含义与判定依据 |
| :---: | :--- | :--- |
| **Label 0** | **纯人类创作 (Human)** | 文本具备典型的人类书写特征（词频起伏大、长短句方差高、逻辑自然），模型判定为人类独立撰写。 |
| **Label 1** | **纯 AI 生成 (AI Generated)** | 文本表现出典型的大模型自回归生成规律（用词概率平滑、句长高度均匀、常见八股连接词），判定为大模型直接生成。 |
| **Label 2** | **疑似 AI / 混合改写 (Suspected / Mixed)** | 介于纯人类与纯 AI 之间，常见于经过人工润色、提示词降重、去 AI 味流程处理后的过渡状态。 |
