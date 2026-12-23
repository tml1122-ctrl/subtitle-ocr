"""registry.py — 擴充登錄處（核心，之後新增功能不需要修改此檔）。

新增模型、語言、取樣模式或整個功能頁籤時，只要在 plugins/ 資料夾放一個 .py 檔，
呼叫下面的 register_* 函式即可；app 啟動時會自動載入（檔名以 _ 開頭的會略過）。
"""
from __future__ import annotations

import importlib.util
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List

PLUGIN_DIR = Path(__file__).parent / "plugins"


@dataclass
class ModelInfo:
    key: str
    label: str
    note: str = ""


@dataclass
class SamplingMode:
    label: str
    desc: str
    controls: tuple  # 這個模式要顯示的參數控制項：可用 "interval"、"sensitivity"


@dataclass
class Direction:
    key: str
    label: str
    source: str | None  # None 表示由模型自動判斷
    target: str | None  # None 表示讓使用者自選目標語言
    model: str | None = None  # 選了這個方向時自動切換到的模型（None 表示不切換）


MODELS: Dict[str, ModelInfo] = {}
DIRECTIONS: Dict[str, Direction] = {}
LANGUAGES: List[str] = []
SOURCES: List[str] = []  # 原文語言選項；第一個是「自動偵測」
SAMPLING_MODES: Dict[str, SamplingMode] = {}
EXTRA_TABS: List[tuple] = []
HANDLERS: Dict[str, Callable | None] = {"translate": None, "translate_text": None}  # 真實翻譯的掛接點（見 register_translate_handler）  # (標題, 在 gr.Tab 內建構內容的函式)


def register_model(key: str, label: str, note: str = "") -> None:
    MODELS[key] = ModelInfo(key, label, note)

def get_models():
    """取得所有已註冊模型，供 UI Dropdown 使用。"""
    return [(model.label, model.key) for model in MODELS.values()]

def get_default_model():
    """取得預設模型；未指定時使用第一個註冊的模型。"""
    return next(iter(MODELS), None)

def register_direction(key: str, label: str, source: str | None, target: str | None,
                       model: str | None = None) -> None:
    DIRECTIONS[key] = Direction(key, label, source, target, model)


def register_translate_handler(fn: Callable) -> None:
    """掛上真實翻譯：fn(srt_path, model_key, language, source) -> 譯文 SRT 的路徑。
    沒有掛的時候，「翻譯」按鈕只跑 Demo 流程。"""
    HANDLERS["translate"] = fn


def register_source(name: str) -> None:
    if name not in SOURCES:
        SOURCES.append(name)


def register_text_handler(fn: Callable) -> None:
    """掛上文字翻譯（輸入格→輸出格）：fn(text, model_key, language, source) -> 譯文字串。"""
    HANDLERS["translate_text"] = fn


def register_language(name: str) -> None:
    if name not in LANGUAGES:
        LANGUAGES.append(name)


def register_sampling_mode(label: str, desc: str, controls: tuple = ()) -> None:
    SAMPLING_MODES[label] = SamplingMode(label, desc, tuple(controls))


def register_tab(title: str, build: Callable[[], None]) -> None:
    EXTRA_TABS.append((title, build))


def load_plugins() -> None:
    """依檔名排序載入 plugins/*.py；單一外掛出錯不會讓整個介面無法啟動。"""
    for path in sorted(PLUGIN_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        name = f"ui_plugin_{path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(name, path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
        except Exception:  # noqa: BLE001
            print(f"[外掛載入失敗] {path.name}\n{traceback.format_exc()}", file=sys.stderr)
