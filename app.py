print("🚀 啟動 Hard Subtitle Extractor...")
print("📦 載入 Python modules...")
from pathlib import Path
import inspect

import gradio as gr

from ui import registry

# UI 設定：保留模型擴充欄位，目前只接通 Gemini 3.5 系列。
registry.register_model("gemini-3.5-flash", "Gemini 3.5 Flash")
registry.register_model("gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite")
registry.register_model("gemini-3.5-pro", "Gemini 3.5 Pro")
registry.register_language("繁體中文（台灣）")
registry.register_language("简体中文")
registry.register_language("English")
registry.register_language("日本語")
registry.register_language("한국어")
registry.register_source("自動偵測")
registry.register_sampling_mode("每 N 秒", "固定間隔：每 N 秒取樣一次。", ("interval",))
registry.register_sampling_mode("每 N 幀", "固定影格：每 N 幀取樣一次。", ("interval",))

from ui.layout import build_layout
from ui.events import bind_events

CSS_PATH = Path(__file__).resolve().parent / "ui" / "style.css"
CSS = CSS_PATH.read_text(encoding="utf-8") if CSS_PATH.exists() else ""

BLOCKS_KW = {"title": "字幕工作檯"}
if "css" in inspect.signature(gr.Blocks.__init__).parameters and int(gr.__version__.split(".")[0]) < 6:
    BLOCKS_KW.update(theme=gr.themes.Soft(), css=CSS)

with gr.Blocks(fill_width=True, **BLOCKS_KW) as demo:
    ui = build_layout()
    bind_events(ui)


def main():
    print("✅ Python modules 載入完成")
    print("🎨 正在建立字幕工作檯...")

    launch_kwargs = {
        "server_name": "127.0.0.1",
        "inbrowser": True,
        "share": False,
    }

    if int(gr.__version__.split(".")[0]) >= 6:
        launch_kwargs.update(
            theme=gr.themes.Soft(),
            css=CSS
        )

    print("✅ UI 初始化完成")
    print("🌐 正在啟動 Gradio...")
    print("🔗 本機網址：http://127.0.0.1:7860")
    print("🔒 公開分享：已停用（僅限本機存取）")
    print("-" * 50)

    demo.queue().launch(**launch_kwargs)


if __name__ == "__main__":
    main()
