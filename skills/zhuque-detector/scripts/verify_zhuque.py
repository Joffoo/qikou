import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ.get("ZHUQUE_API_KEY", "").strip()
URL = "https://ai-gateway.edgeone.link/v1/providers/zhuque-text/classify"

LEDGER_PATH = Path(__file__).resolve().parent.parent / "quota_ledger.json"
MONTHLY_QUOTA_LIMIT = 500_000
MONTHLY_WARN_RATIO = 0.80
DAILY_GUARD_LIMIT = 80_000
MAX_CACHE_ENTRIES = 120
MIN_SECTION_CHARS = 200


def clean_markdown_for_detection(text: str, keep_code: bool = False) -> str:
    """
    清洗 Markdown / Obsidian 文本，剥离全部非正文与排版标记，仅保留纯文本：
    1. YAML Frontmatter（--- ... ---）
    2. Obsidian Wiki 链接与嵌入（![[...]]、[[...|别名]]、[[...]]）
    3. 标准 Markdown 图片与超链接（保留链接显示文字）
    4. 默认剥离多行围栏代码块内容（keep_code=True 时仅去围栏标记保留内容）与行内反引号
    5. 标题井号（# ）、引用/Callout 标记（> / > [!type]）、水平分割线（---/***）
    6. 列表符号（- / * / + / 1.）与任务复选框（[ ] / [x]）
    7. 表格分隔符与对齐线
    8. 行内强调标记（**bold**、__bold__、*italic*、_italic_、~~strike~~、==highlight==）
    9. HTML 标签及注释、转义反斜杠
    """
    text = re.sub(r"^\ufeff?---\s*\r?\n.*?\r?\n---\s*(?:\r?\n|$)", "", text, flags=re.DOTALL)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)

    text = re.sub(r"!\[\[.*?\]\]", "", text)
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"^\s*\[[^\]]+\]:\s+\S+.*$", "", text, flags=re.MULTILINE)

    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r'https?://[^\s)>\]"]+', "", text)

    if keep_code:
        text = re.sub(r"^\s*(?:`{3,}|~{3,})[^\n]*$", "", text, flags=re.MULTILINE)
    else:
        text = re.sub(r"(?ms)^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1\s*$", "", text)
        text = re.sub(r"^\s*(?:`{3,}|~{3,})[^\n]*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"`([^`\n]+)`", r"\1", text)

    text = re.sub(r"^\s*>\s*\[![^\]]+\][+-]?\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*(?:>\s*)+", "", text, flags=re.MULTILINE)

    text = re.sub(r"^\s*(?:[-*_]\s*){3,}$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$", "", text, flags=re.MULTILINE)

    text = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+(?:\[[ xX]\]\s+)?", "", text, flags=re.MULTILINE)

    text = re.sub(r"^\s*\|+|\|+\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\s*\|\s*", " ", text)

    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(\*|_|~~|==)(.+?)\1", r"\2", text)
    text = re.sub(r"\[\^[^\]]+\]", "", text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|>~])", r"\1", text)

    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_markdown_sections(raw_text: str, keep_code: bool = False) -> list[dict]:
    """按二级标题 ## 切分章节并清洗，过短章节（<200字）自动向相邻章节合并。"""
    body = re.sub(r"^\ufeff?---\s*\r?\n.*?\r?\n---\s*(?:\r?\n|$)", "", raw_text, flags=re.DOTALL)
    matches = list(re.finditer(r"^##\s+(.+)$", body, flags=re.MULTILINE))

    if not matches:
        cleaned = clean_markdown_for_detection(body, keep_code=keep_code)
        return [{"title": "全文", "text": cleaned}] if cleaned else []

    raw_sections = []
    if matches[0].start() > 0:
        intro = body[: matches[0].start()].strip()
        if intro:
            raw_sections.append({"title": "导语", "raw": intro})

    for idx, m in enumerate(matches):
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        chunk = body[m.start() : end].strip()
        raw_sections.append({"title": m.group(1).strip(), "raw": chunk})

    cleaned_sections = []
    for sec in raw_sections:
        c = clean_markdown_for_detection(sec["raw"], keep_code=keep_code)
        if c:
            cleaned_sections.append({"title": sec["title"], "text": c})

    if len(cleaned_sections) <= 1:
        return cleaned_sections

    # 合并过短章节，防止样本过小导致分类器抖动
    merged = []
    for sec in cleaned_sections:
        if merged and len(merged[-1]["text"]) < MIN_SECTION_CHARS:
            merged[-1]["title"] = f"{merged[-1]['title']} + {sec['title']}"
            merged[-1]["text"] = f"{merged[-1]['text']}\n\n{sec['text']}"
        else:
            merged.append(sec)

    if len(merged) > 1 and len(merged[-1]["text"]) < MIN_SECTION_CHARS:
        tail = merged.pop()
        merged[-1]["title"] = f"{merged[-1]['title']} + {tail['title']}"
        merged[-1]["text"] = f"{merged[-1]['text']}\n\n{tail['text']}"

    return merged


def load_ledger() -> dict:
    now = datetime.now()
    month_key = now.strftime("%Y-%m")
    day_key = now.strftime("%Y-%m-%d")
    default_data = {
        "month": month_key,
        "monthly_tokens": 0,
        "daily": {"date": day_key, "tokens": 0, "calls": 0},
        "cache": {},
    }
    if not LEDGER_PATH.exists():
        return default_data
    try:
        data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default_data

    if data.get("month") != month_key:
        data["month"] = month_key
        data["monthly_tokens"] = 0
    if data.get("daily", {}).get("date") != day_key:
        data["daily"] = {"date": day_key, "tokens": 0, "calls": 0}
    data.setdefault("cache", {})
    return data


def save_ledger(data: dict) -> None:
    cache = data.get("cache", {})
    if len(cache) > MAX_CACHE_ENTRIES:
        sorted_keys = sorted(cache.keys(), key=lambda k: cache[k].get("cached_at", ""))
        for old_k in sorted_keys[: len(cache) - MAX_CACHE_ENTRIES]:
            cache.pop(old_k, None)
    LEDGER_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def attach_quota_meta(result: dict, ledger: dict, from_cache: bool) -> dict:
    monthly_used = ledger.get("monthly_tokens", 0)
    daily_used = ledger.get("daily", {}).get("tokens", 0)
    remaining_est = max(0, MONTHLY_QUOTA_LIMIT - monthly_used)
    meta = {
        "from_cache": from_cache,
        "month": ledger.get("month"),
        "monthly_tokens_used": monthly_used,
        "monthly_tokens_limit": MONTHLY_QUOTA_LIMIT,
        "monthly_tokens_remaining_est": remaining_est,
        "daily_tokens_used": daily_used,
        "daily_guard_limit": DAILY_GUARD_LIMIT,
    }
    if monthly_used >= int(MONTHLY_QUOTA_LIMIT * MONTHLY_WARN_RATIO):
        meta["warning"] = f"本月本地账本已消耗 {monthly_used}/{MONTHLY_QUOTA_LIMIT} Token（超过 80% 预警线），请谨慎调用。"
    result["local_quota"] = meta
    return result


def check_zhuque(text: str) -> dict:
    if not API_KEY:
        return {
            "status": "error",
            "error": {
                "code": "missing_api_key",
                "message": "Missing ZHUQUE_API_KEY environment variable.",
            },
        }
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {"text": text}
    res = requests.post(URL, json=payload, headers=headers, timeout=20)
    return res.json()


def detect_single_text(clean_text: str, ledger: dict, force: bool) -> tuple[dict, bool, bool]:
    """检测单段文本，返回 (result_dict, from_cache, guard_blocked)。"""
    content_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()[:16]
    if not force and content_hash in ledger["cache"]:
        cached = dict(ledger["cache"][content_hash]["result"])
        cached["cleaned_char_count"] = len(clean_text)
        return cached, True, False

    if not force and ledger["daily"]["tokens"] >= DAILY_GUARD_LIMIT:
        err = {
            "error": {
                "code": "daily_guard_limit_reached",
                "message": f"今日已消耗 {ledger['daily']['tokens']} Token，触发单日防失控软闸（上限 {DAILY_GUARD_LIMIT} Token）。如确需继续测试，请追加 --force 参数。",
            },
            "cleaned_char_count": len(clean_text),
        }
        return err, False, True

    result = check_zhuque(clean_text)
    result["cleaned_char_count"] = len(clean_text)
    if result.get("status") == "success":
        actual_tokens = (
            result.get("makers_models_usage", {}).get("total_tokens")
            or result.get("usage", {}).get("total_tokens")
            or len(clean_text)
        )
        ledger["monthly_tokens"] += int(actual_tokens)
        ledger["daily"]["tokens"] += int(actual_tokens)
        ledger["daily"]["calls"] += 1
        ledger["cache"][content_hash] = {
            "cached_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "result": result,
        }
        save_ledger(ledger)
    return result, False, False


def parse_args():
    parser = argparse.ArgumentParser(description="腾讯朱雀 AIGC 文本检测（默认按章节检测+本地加权汇总，含清洗、缓存与额度保护）")
    parser.add_argument("file", nargs="?", help="待检测文本文件路径（省略则从标准输入读取）")
    parser.add_argument("--whole", action="store_true", help="整篇合并直接送检（不按 ## 章节切分）")
    parser.add_argument("--keep-code", action="store_true", help="保留围栏代码块内部文本（默认整段剥离以节省 Token）")
    parser.add_argument("--force", action="store_true", help="跳过同文哈希缓存与单日防呆软闸（8万 Token/天）")
    parser.add_argument("--status", action="store_true", help="仅查看当前本地额度账本，不发送请求")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    ledger = load_ledger()

    if args.status:
        print(json.dumps(attach_quota_meta({"status": "ledger_only"}, ledger, from_cache=False), ensure_ascii=False, indent=2))
        sys.exit(0)

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            raw_content = f.read()
    else:
        raw_content = sys.stdin.read()

    if args.whole:
        clean_content = clean_markdown_for_detection(raw_content, keep_code=args.keep_code)
        if not clean_content.strip():
            print("错误：清洗后未找到有效检测文本。")
            sys.exit(1)
        result, from_cache, blocked = detect_single_text(clean_content, ledger, args.force)
        print(json.dumps(attach_quota_meta(result, ledger, from_cache=from_cache), ensure_ascii=False, indent=2))
        sys.exit(2 if blocked else 0)

    sections = split_markdown_sections(raw_content, keep_code=args.keep_code)
    if not sections:
        print("错误：清洗后未找到有效检测文本。")
        sys.exit(1)

    if len(sections) == 1:
        result, from_cache, blocked = detect_single_text(sections[0]["text"], ledger, args.force)
        print(json.dumps(attach_quota_meta(result, ledger, from_cache=from_cache), ensure_ascii=False, indent=2))
        sys.exit(2 if blocked else 0)

    # 默认分章检测 + 字数加权汇总
    section_reports = []
    total_chars = 0
    weighted_softmax = 0.0
    weighted_labels = {"0": 0.0, "1": 0.0, "2": 0.0}
    all_cached = True

    for sec in sections:
        res, from_cache, blocked = detect_single_text(sec["text"], ledger, args.force)
        if blocked or res.get("status") != "success":
            err_out = {
                "mode": "by_section",
                "failed_section": sec["title"],
                "completed_sections": section_reports,
                "error_detail": res,
            }
            print(json.dumps(attach_quota_meta(err_out, ledger, from_cache=False), ensure_ascii=False, indent=2))
            sys.exit(2 if blocked else 1)

        if not from_cache:
            all_cached = False
        char_len = len(sec["text"])
        total_chars += char_len
        conf = float(res.get("softmax_confidence", 0.0))
        lr = res.get("labels_ratio", {})
        weighted_softmax += char_len * conf
        for k in ("0", "1", "2"):
            weighted_labels[k] += char_len * float(lr.get(k, 0.0))

        section_reports.append({
            "section": sec["title"],
            "chars": char_len,
            "softmax_confidence": round(conf, 4),
            "labels_ratio": lr,
            "from_cache": from_cache,
        })

    agg_labels = {k: round(weighted_labels[k] / total_chars, 4) for k in ("0", "1", "2")}
    summary = {
        "status": "success",
        "mode": "by_section_weighted",
        "softmax_confidence": round(weighted_softmax / total_chars, 4),
        "labels_ratio": agg_labels,
        "cleaned_char_count": total_chars,
        "section_results": section_reports,
    }
    print(json.dumps(attach_quota_meta(summary, ledger, from_cache=all_cached), ensure_ascii=False, indent=2))
