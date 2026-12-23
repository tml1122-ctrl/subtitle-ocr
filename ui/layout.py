"""layout.py — 介面元件與版面配置。只建立元件，不寫事件；事件在 events.py 綁定。"""
from __future__ import annotations

from types import SimpleNamespace

import gradio as gr

from . import registry, views as v
from .events import build_prompt
from ui import registry


def _extract_tab(ui):
    modes = list(registry.SAMPLING_MODES)
    first = registry.SAMPLING_MODES[modes[0]]
    with gr.Row(elem_classes="stack-sm", equal_height=False):
        with gr.Column(scale=7, min_width=340):
            gr.HTML(v.cue("影片預覽", "建議 MP4（H.264）；預覽無法播放不影響框選"))
            ui.video = gr.Video(show_label=False, sources=["upload"], height=330, elem_id="video-box")
            ui.video_info = gr.HTML(v.empty("尚未選擇影片"))
            gr.HTML(v.cue("字幕區域", "在畫面上點兩下：左上角，再右下角"))
            ui.roi_image = gr.Image(show_label=False, interactive=False, buttons=[], elem_id="roi-canvas",
                                    placeholder="選好影片後，這裡會出現一張畫面讓你框選")
            with gr.Row(elem_classes="roi-bar"):
                ui.roi_readout = gr.HTML(v.empty("選好影片後，才能在畫面上框選字幕區域。"))
                ui.roi_reset = gr.Button("重設框選", variant="secondary", size="sm", scale=0, min_width=110)
        with gr.Column(scale=4, min_width=300, elem_classes="sticky-panel"):
            gr.HTML(v.cue("取樣設定"))
            ui.mode = gr.Radio(modes, value=modes[0], show_label=False, elem_id="mode-pick")
            ui.mode_desc = gr.HTML(f'<p class="mode-desc">{v.e(first.desc)}</p>')
            ui.interval = gr.Slider(0.2, 10, value=1.0, step=0.1, label="取樣間隔（秒／影格）",
                                    visible="interval" in first.controls)
            ui.sensitivity = gr.Slider(1, 10, value=5, step=1, label="變化敏感度（預留）",
                                       visible=False)
            ui.start_btn = gr.Button("開始提取", variant="primary", size="lg", elem_id="start-btn")
            ui.extract_status = gr.HTML(v.status("idle", "選擇影片後即可開始設定"))
    gr.HTML(v.cue("提取結果"))
    ui.extract_result = gr.HTML(v.empty("尚未執行。提取完成後，字幕預覽會顯示在這裡。"))
    ui.extract_file = gr.DownloadButton("下載 SRT", interactive=False, variant="secondary",
                                        elem_classes="dl-slot")


def _translate_tab(ui):
    models = [(m.label, k) for k, m in registry.MODELS.items()]
    default_lang = registry.LANGUAGES[0]
    with gr.Row(elem_classes="stack-sm", equal_height=False):
        with gr.Column(scale=5, min_width=320):
            gr.HTML(v.cue("字幕檔"))
            ui.srt = gr.File(label="選擇要翻譯的 SRT", file_types=[".srt"], height=130)
            ui.srt_info = gr.HTML(v.empty("尚未選擇 SRT 檔案"))
            gr.HTML(v.cue("LLM 服務"))
            ui.provider = gr.Dropdown(
                [("Google Gemini（目前可用）", "gemini"), ("OpenAI（預留）", "openai"),
                 ("Anthropic Claude（預留）", "anthropic")],
                value="gemini", label="服務提供者", filterable=False)
            gr.HTML(v.cue("模型選擇"))
            ui.model = gr.Dropdown(
                choices=registry.get_models(),
                value=registry.get_default_model(),
                show_label=False,
                filterable=False,
                elem_id="model-pick"
            )
            ui.provider_note = gr.HTML('<div class="slot-more">目前僅 Gemini API 已接通；其他服務為後續擴充預留</div>')
            gr.HTML(v.cue("目標語言"))
            ui.language = gr.Dropdown(registry.LANGUAGES, value=default_lang, show_label=False,
                                      filterable=False, elem_id="lang-pick")
            ui.batch = gr.Slider(1, 100, value=25, step=1, label="每批翻譯字幕數")
            ui.trans_btn = gr.Button("翻譯", variant="primary", size="lg", elem_id="trans-btn")
        with gr.Column(scale=6, min_width=320):
            gr.HTML(v.cue("翻譯狀態"))
            ui.trans_status = gr.HTML(v.status("idle", "選擇 SRT 後即可設定翻譯選項"))
            gr.HTML(v.cue("翻譯結果"))
            ui.trans_result = gr.HTML(v.empty("尚未執行。翻譯完成後，字幕預覽會顯示在這裡。"))
            ui.trans_file = gr.DownloadButton("下載 SRT", interactive=False, variant="secondary",
                                              elem_classes="dl-slot")
            with gr.Accordion("翻譯設定說明", open=False):
                ui.prompt_preview = gr.Textbox(value="保留字幕 ID 與時間軸；以自然、流暢的目標語言翻譯。", show_label=False,
                                               lines=4, interactive=False)


def _text_tab(ui):
    """Google 翻譯式版面：輸入格 | 中間的語言選單 | 輸出格。"""
    models = [(m.label, k) for k, m in registry.MODELS.items()]
    with gr.Row(elem_classes="stack-sm translate-row", equal_height=False):
        with gr.Column(scale=5, min_width=300):
            gr.HTML(v.cue("輸入"))
            ui.text_in = gr.Textbox(show_label=False, lines=12, max_lines=24, elem_id="text-in",
                                    placeholder="在這裡輸入或貼上要翻譯的文字…")
            ui.text_count = gr.HTML('<div class="count">0 / 20000 字</div>')
        with gr.Column(scale=2, min_width=230, elem_classes="mid-col"):
            gr.HTML(v.cue("翻譯成"))
            ui.text_lang = gr.Dropdown(registry.LANGUAGES, value=registry.LANGUAGES[0], show_label=False,
                                       filterable=False, elem_id="text-lang")
            ui.text_btn = gr.Button("翻譯", variant="primary", size="lg", elem_id="text-btn")
            ui.text_clear = gr.Button("清除", variant="secondary", size="sm")
            with gr.Accordion("進階設定", open=False):
                ui.text_source = gr.Dropdown(registry.SOURCES, value=registry.SOURCES[0], label="原文語言",
                                             filterable=False, elem_id="text-source")
                ui.text_model = gr.Dropdown(models, value=models[0][1], label="翻譯模型",
                                            filterable=False, elem_id="text-model")
        with gr.Column(scale=5, min_width=300):
            gr.HTML(v.cue("輸出"))
            ui.text_out = gr.Textbox(show_label=False, lines=12, max_lines=24, interactive=False,
                                     elem_id="text-out", placeholder="譯文會顯示在這裡")
            with gr.Row(elem_classes="out-bar"):
                ui.text_status = gr.HTML(v.status("idle", "輸入文字後按「翻譯」"))
                ui.text_copy = gr.Button("複製譯文", variant="secondary", size="sm", scale=0, min_width=110,
                                         elem_id="text-copy")


def build_layout() -> SimpleNamespace:
    ui = SimpleNamespace()
    ui.frame_state = gr.State(None)
    ui.points_state = gr.State([])
    gr.HTML(v.TOPBAR)
    gr.HTML(v.HEADER)
    with gr.Tabs(elem_id="main-tabs"):
        with gr.Tab("字幕檔翻譯"):
            _translate_tab(ui)
        with gr.Tab("影片字幕提取"):
            _extract_tab(ui)
        for title, build in registry.EXTRA_TABS:  # 外掛新增的功能頁籤
            with gr.Tab(title):
                build()
    gr.HTML(v.FOOTER)
    return ui
