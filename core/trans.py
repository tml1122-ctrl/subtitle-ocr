#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gemini SRT translation module.

CLI:
    py trans.py "CC.srt" 50 en
    py trans.py "CC.srt" 20 cht
    py trans.py "CC.srt" 20 chs
    py trans.py "CC.srt" 20 jp
    py trans.py "CC.srt" 20 ko

Python API:
    from trans import translate_srt
    output_path = translate_srt(
        input_path="CC.srt",
        trans_batch=25,
        language="cht",
        api_key="...",   # optional; otherwise env/user.json
        model="...",     # optional; otherwise env/user.json/default
    )

Configuration lookup order:
    API key: explicit api_key argument -> GEMINI_API_KEY -> GOOGLE_API_KEY
             -> project_root/user/user.json
    Model:   explicit model argument -> GEMINI_MODEL -> user.json -> default

user.json is stored at project_root/user/user.json. It may contain a plaintext
API key; do not commit it to Git or share it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Callable, Optional

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None


DEFAULT_MODEL = "gemini-3.5-flash-lite"
CONFIG_PATH = Path(__file__).resolve().parent.parent / "user" / "user.json"

LANGUAGES = {
    "en": "英文",
    "cht": "繁體中文（台灣）",
    "chs": "简体中文",
    "jp": "日文",
    "ko": "韓文",
}

# Use short codes in the CLI, while also accepting language labels from app.py.
LANGUAGE_ALIASES = {
    "english": "en",
    "英文": "en",
    "traditional chinese": "cht",
    "繁體中文": "cht",
    "繁體中文（台灣）": "cht",
    "繁體中文(台灣)": "cht",
    "traditional chinese (taiwan)": "cht",
    "simplified chinese": "chs",
    "简体中文": "chs",
    "簡體中文": "chs",
    "japanese": "jp",
    "日文": "jp",
    "日本語": "jp",
    "korean": "ko",
    "韓文": "ko",
    "한국어": "ko",
}


def normalize_language(language: str) -> str:
    value = str(language or "en").strip()
    if value in LANGUAGES:
        return value
    alias = LANGUAGE_ALIASES.get(value.lower())
    if alias:
        return alias
    raise ValueError(
        f"不支援的目標語言：{language!r}。請使用："
        + ", ".join(f"{code} ({name})" for code, name in LANGUAGES.items())
    )


def _read_config() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        raise RuntimeError(
            f"user.json 無法讀取或不是有效 JSON：{CONFIG_PATH}\n{exc}"
        ) from exc


def _get_config_value(config: dict, key: str, default=None):
    # Support both a flat format and a nested {"gemini": {...}} format.
    if key in config:
        return config[key]
    gemini_config = config.get("gemini", {})
    if isinstance(gemini_config, dict) and key in gemini_config:
        return gemini_config[key]
    return default


def resolve_settings(api_key: Optional[str] = None,
                     model: Optional[str] = None) -> tuple[str, str]:
    config = _read_config()

    resolved_key = (
        api_key
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or _get_config_value(config, "api_key")
    )
    resolved_model = (
        model
        or os.getenv("GEMINI_MODEL")
        or _get_config_value(config, "model")
        or DEFAULT_MODEL
    )

    if not resolved_key or not str(resolved_key).strip():
        raise RuntimeError(
            "找不到 Gemini API Key。\n"
            f"請在 {CONFIG_PATH} 設定 api_key，或設定環境變數 "
            "GEMINI_API_KEY / GOOGLE_API_KEY。"
        )

    return str(resolved_key).strip(), str(resolved_model).strip()


def read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp950", "big5", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeError(
        f"無法辨識字幕檔編碼：{path}。請先將檔案轉成 UTF-8。"
    )


def parse_srt(content: str) -> list[dict]:
    """Parse standard SRT blocks, preserving original IDs and timestamps."""
    blocks = re.split(r"\r?\n\s*\r?\n", content.strip())
    entries = []

    for block in blocks:
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue

        time_index = next(
            (i for i, line in enumerate(lines) if "-->" in line),
            None,
        )
        if time_index is None or time_index == 0 or time_index + 1 >= len(lines):
            continue

        subtitle_id = lines[time_index - 1].strip()
        timestamp = lines[time_index].strip()
        subtitle_text = "\n".join(lines[time_index + 1:]).strip()

        if not subtitle_id.isdigit() or not subtitle_text:
            continue

        entries.append({
            "index": subtitle_id,
            "timestamp": timestamp,
            "text": subtitle_text,
        })

    if not entries:
        raise ValueError("找不到有效字幕，請確認輸入檔是標準 SRT 格式。")

    ids = [item["index"] for item in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("原始 SRT 存在重複字幕 ID，請先檢查檔案。")

    return entries


def is_chinese_source(entries: list[dict]) -> bool:
    """
    Heuristic to avoid translating Chinese subtitles into Chinese again.
    Returns True when a majority of meaningful subtitle entries contain
    Chinese Han characters and Chinese characters dominate Latin letters.
    """
    meaningful = []
    for entry in entries:
        text = entry["text"]
        han_count = len(re.findall(r"[\u3400-\u4DBF\u4E00-\u9FFF]", text))
        latin_count = len(re.findall(r"[A-Za-z]", text))
        if han_count + latin_count >= 4:
            meaningful.append((han_count, latin_count))

    if not meaningful:
        return False

    chinese_entries = sum(
        1 for han, latin in meaningful
        if han >= 2 and han >= latin * 0.6
    )
    return chinese_entries / len(meaningful) >= 0.5


def _parse_plain_text_translations(response_text: str,
                                  expected_ids: set[str]) -> dict[str, str]:
    """
    Expected output, one subtitle per line:
        [1]"Translated text"
        [2]"Translated text"

    Parsing is ID-based, not position-based.
    """
    mapping: dict[str, str] = {}

    for raw_line in response_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("```"):
            continue

        match = re.fullmatch(r'\[(\d+)\]"(.*)"', line)
        if not match:
            raise ValueError(f"回傳格式錯誤：{line[:180]}")

        subtitle_id = match.group(1)
        translated = match.group(2).strip()

        if subtitle_id in mapping:
            raise ValueError(f"回傳重複 ID：{subtitle_id}")
        if not translated:
            raise ValueError(f"ID {subtitle_id} 的翻譯是空白。")

        mapping[subtitle_id] = translated

    actual_ids = set(mapping)
    if actual_ids != expected_ids:
        missing = sorted(expected_ids - actual_ids, key=int)
        extra = sorted(actual_ids - expected_ids, key=int)
        raise ValueError(f"ID 不一致；缺少：{missing}；多出：{extra}")

    return mapping


def _translate_batch(client, model: str, batch: list[dict],
                     language_code: str, max_retries: int) -> dict[str, str]:
    expected_ids = {item["index"] for item in batch}
    target_name = LANGUAGES[language_code]

    # Keep one subtitle per line in the request. Embedded source line breaks
    # are normalized to spaces so they cannot be mistaken for new ID records.
    payload = "\n".join(
        f"[{item['index']}]{re.sub(r'\\s+', ' ', item['text']).strip()}"
        for item in batch
    )

    prompt = f"""
You are a professional subtitle translator. Translate the following subtitles
into {target_name}.

Rules:
1. Use natural, fluent language suitable for subtitles.
2. Preserve the meaning; do not add or omit information.
3. Preserve names and proper nouns as accurately as possible.
4. Output every input ID exactly once. Do not change, omit, duplicate, or invent IDs.
5. Output exactly one subtitle per line in this format:
[ID]"translated text"
6. Do not output the source text, explanations, headings, Markdown, or code fences.
7. Do not use ASCII double quotation marks inside translated text. Rephrase or use other punctuation if needed.
8. Do not merge different subtitle IDs into one line.
9. If the source text is already in the target language, return that subtitle's original text unchanged.
10. Do not copy sample translations from elsewhere; translate into the specified target language.

Subtitles to translate:
{payload}
"""

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2),
            )
            if not getattr(response, "text", None):
                raise ValueError("模型回傳空內容。")
            return _parse_plain_text_translations(response.text, expected_ids)
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                print(
                    f"  批次失敗，重試 {attempt + 1}/{max_retries}：{exc}",
                    flush=True,
                )
                time.sleep(1.5)

    raise RuntimeError(
        f"批次翻譯失敗，已重試 {max_retries} 次：{last_error}"
    )


def translate_srt(
    input_path,
    trans_batch: int = 20,
    language: str = "en",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    max_retries: int = 2,
    progress: Optional[Callable[[str], None]] = None,
    force_translate: bool = False,
) -> str:
    """
    Translate an SRT file and save <stem>_trans.srt beside the input.

    Args:
        input_path: Source SRT path.
        trans_batch: Number of subtitle entries per API request.
        language: One of en, cht, chs, jp, ko.
        api_key: Optional API key; otherwise env/user.json is used.
        model: Optional model ID; otherwise env/user.json/default is used.
        max_retries: Number of retries for API/format failures.
        progress: Optional callback receiving human-readable status strings.
        force_translate: If False, Chinese source -> cht/chs returns original
                          subtitle text without calling the API.

    Returns:
        Output SRT path as a string.
    """
    if genai is None:
        raise RuntimeError(
            "尚未安裝 google-genai。請執行：python -m pip install -U google-genai"
        )

    source_path = Path(input_path).expanduser().resolve()
    if not source_path.exists():
        raise FileNotFoundError(f"找不到字幕檔：{source_path}")
    if source_path.suffix.lower() != ".srt":
        raise ValueError("輸入檔必須是 .srt。")
    if not isinstance(trans_batch, int) or trans_batch < 1:
        raise ValueError("trans_batch 必須是大於 0 的整數。")

    language_code = normalize_language(language)
    original_content = read_text_file(source_path)
    entries = parse_srt(original_content)

    output_path = source_path.with_name(source_path.stem + "_trans.srt")

    # If the source is Chinese and the target is either Chinese variant,
    # preserve the original subtitle text and timestamps; no API call needed.
    if (
        not force_translate
        and language_code in ("cht", "chs")
        and is_chinese_source(entries)
    ):
        output_path.write_text(original_content, encoding="utf-8-sig")
        message = (
            f"偵測到原始字幕主要為中文，目標語言為 {LANGUAGES[language_code]}；"
            "依設定保留原文，不呼叫翻譯 API。"
        )
        print(message, flush=True)
        if progress:
            progress(message)
        return str(output_path)

    resolved_key, resolved_model = resolve_settings(api_key, model)
    client = genai.Client(api_key=resolved_key)

    translated_by_id: dict[str, str] = {}
    total_batches = (len(entries) + trans_batch - 1) // trans_batch
    started = time.perf_counter()

    for batch_no, start in enumerate(
        range(0, len(entries), trans_batch), start=1
    ):
        batch = entries[start:start + trans_batch]
        message = (
            f"翻譯批次 {batch_no}/{total_batches} "
            f"（ID {batch[0]['index']}–{batch[-1]['index']}，"
            f"共 {len(batch)} 句）"
        )
        print(message, flush=True)
        if progress:
            progress(message)

        batch_started = time.perf_counter()
        result = _translate_batch(
            client=client,
            model=resolved_model,
            batch=batch,
            language_code=language_code,
            max_retries=max_retries,
        )
        translated_by_id.update(result)

        done_message = (
            f"  完成，耗時 {time.perf_counter() - batch_started:.2f} 秒"
        )
        print(done_message, flush=True)
        if progress:
            progress(done_message)

    expected_all_ids = {item["index"] for item in entries}
    if set(translated_by_id) != expected_all_ids:
        missing = sorted(expected_all_ids - set(translated_by_id), key=int)
        extra = sorted(set(translated_by_id) - expected_all_ids, key=int)
        raise RuntimeError(
            f"最終 ID 驗證失敗；缺少：{missing}；多出：{extra}"
        )

    output_blocks = [
        f"{entry['index']}\n{entry['timestamp']}\n"
        f"{translated_by_id[entry['index']]}"
        for entry in entries
    ]
    output_content = "\n\n".join(output_blocks) + "\n"
    output_path.write_text(output_content, encoding="utf-8-sig")

    # Validate that output can be parsed and IDs/timestamps remain unchanged.
    written_entries = parse_srt(read_text_file(output_path))
    original_ids = [item["index"] for item in entries]
    written_ids = [item["index"] for item in written_entries]
    original_timestamps = [item["timestamp"] for item in entries]
    written_timestamps = [item["timestamp"] for item in written_entries]

    if original_ids != written_ids:
        raise RuntimeError("輸出檔案的字幕 ID 驗證失敗。")
    if original_timestamps != written_timestamps:
        raise RuntimeError("輸出檔案的時間軸驗證失敗。")

    elapsed = time.perf_counter() - started
    print("\n翻譯完成")
    print(f"字幕數量：{len(entries)}")
    print("字幕 ID／數量一致：True")
    print("時間軸一致：True")
    print(f"總耗時：{elapsed:.2f} 秒")
    print(f"輸出檔案：{output_path}")

    if progress:
        progress(
            f"完成：{len(entries)} 句；時間軸一致；輸出：{output_path}"
        )

    return str(output_path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="使用 Gemini API 批次翻譯 SRT 字幕。",
        epilog=(
            '範例：py trans.py "CC.srt" 50 en\n'
            '語言代碼：en、cht、chs、jp、ko'
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("srt_path", help="輸入 SRT 檔案路徑")
    parser.add_argument(
        "trans_batch",
        nargs="?",
        type=int,
        default=20,
        help="每批翻譯字幕數，預設 20",
    )
    parser.add_argument(
        "language",
        nargs="?",
        default="en",
        choices=list(LANGUAGES.keys()),
        help="目標語言代碼：en/cht/chs/jp/ko，預設 en",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="覆寫模型 ID；未指定時讀取環境變數或 user.json",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="覆寫 API Key（不建議直接寫在命令列歷史中）",
    )
    parser.add_argument(
        "--force-translate",
        action="store_true",
        help="即使偵測到中文原文翻成中文，也強制呼叫 API",
    )
    args = parser.parse_args()

    try:
        output_path = translate_srt(
            input_path=args.srt_path,
            trans_batch=args.trans_batch,
            language=args.language,
            api_key=args.api_key,
            model=args.model,
            force_translate=args.force_translate,
        )
        print(f"\n輸出：{output_path}")
        return 0
    except KeyboardInterrupt:
        print("\n已中止。", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"\n錯誤：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
