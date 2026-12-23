"""事件層：把 Subtitle Studio UI 接到 test2 既有核心，不複製核心演算法。"""
from __future__ import annotations

import html
import os
import re
from datetime import datetime
from pathlib import Path

import cv2
import gradio as gr
from PIL import Image, ImageDraw

from . import views as v

CANVAS_MAX_W = 960
ROI_COLOR = (207, 42, 107)
def build_prompt(language: str, source: str | None = None) -> str:
    text = f"請將字幕翻譯成自然、流暢的{language}，保留原意、語氣與上下文，不要額外解釋。"
    return text + (f"\n原文語言：{source}" if source else "")


LANGUAGE_CODES = {
    "繁體中文（台灣）": "cht",
    "简体中文": "chs",
    "English": "en",
    "日本語": "jp",
    "한국어": "ko",
}


def _path(value):
    if isinstance(value, dict):
        return value.get("path") or value.get("name")
    return value


def _read_video(path: str):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("無法讀取影片，請確認格式或編碼")
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    # 用影片中段畫面作為 ROI 預覽，避免只看到黑畫面或片頭轉場
    if count > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, count // 2)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise ValueError("無法讀取影片預覽影格")
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    original_size = (width, height)
    scale_x = scale_y = 1.0
    if image.width > CANVAS_MAX_W:
        new_w = CANVAS_MAX_W
        new_h = round(image.height * new_w / image.width)
        scale_x = image.width / new_w
        scale_y = image.height / new_h
        image = image.resize((new_w, new_h))
    duration = count / fps if fps > 0 and count > 0 else 0
    meta = {"w": width, "h": height, "fps": fps, "dur": duration,
            "scale_x": scale_x, "scale_y": scale_y, "original_size": original_size}
    return image, meta


def _fmt_dur(sec):
    if not sec:
        return "未知"
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _roi_readout(frame, points):
    if not frame:
        return v.empty("選好影片後，才能在畫面上框選字幕區域。")
    if len(points) == 0:
        return v.empty("請在預覽畫面點兩下：左上角，再右下角。")
    if len(points) == 1:
        return v.status("working", "已選第一點，請再點選右下角。")
    x1, y1, x2, y2 = _points_to_original(frame, points)
    return v.status("done", f"ROI：({x1}, {y1}) – ({x2}, {y2})，大小 {x2-x1}×{y2-y1} px")


def _points_to_original(frame, points):
    (xa, ya), (xb, yb) = points
    sx, sy = frame["meta"]["scale_x"], frame["meta"]["scale_y"]
    x1, x2 = sorted((round(xa * sx), round(xb * sx)))
    y1, y2 = sorted((round(ya * sy), round(yb * sy)))
    return x1, y1, x2, y2


def _draw_roi(frame, points):
    if not frame:
        return None
    img = frame["img"].copy()
    if not points:
        return img
    draw = ImageDraw.Draw(img)
    if len(points) == 1:
        x, y = points[0]
        draw.ellipse((x-7, y-7, x+7, y+7), outline=ROI_COLOR, width=3)
        return img
    (x1, y1), (x2, y2) = points
    box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    draw.rectangle(box, outline=ROI_COLOR, width=4)
    return img


def on_video_change(path):
    path = _path(path)
    if not path:
        return v.empty("尚未選擇影片"), None, None, [], _roi_readout(None, []), v.status("idle", "選擇影片後即可設定")
    try:
        img, meta = _read_video(path)
        frame = {"img": img, "meta": meta}
        size_mb = os.path.getsize(path) / 1024 / 1024
        rows = [("大小", f"{size_mb:.1f} MB"), ("長度", _fmt_dur(meta["dur"])),
                ("解析度", f"{meta['w']}×{meta['h']}"), ("幀率", f"{meta['fps']:.2f} fps")]
        return (v.file_card(os.path.basename(path), rows), img, frame, [], _roi_readout(frame, []),
                v.status("idle", "影片已載入，請框選字幕區域並設定取樣方式"))
    except Exception as exc:
        return v.empty("影片讀取失敗"), None, None, [], _roi_readout(None, []), v.status("error", str(exc))


def on_roi_select(frame, points, evt: gr.SelectData):
    if not frame:
        gr.Warning("請先選擇影片")
        return gr.skip(), points, gr.skip()
    x, y = evt.index[0], evt.index[1]
    points = [(x, y)] if len(points) != 1 else [points[0], (x, y)]
    return _draw_roi(frame, points), points, _roi_readout(frame, points)


def on_roi_reset(frame):
    return (frame["img"] if frame else None), [], _roi_readout(frame, [])


def on_mode_change(mode):
    is_seconds = mode == "每 N 秒"
    label = "取樣間隔（秒）" if is_seconds else "取樣間隔（影格數）"
    desc = "每 N 秒取樣一次。" if is_seconds else "每 N 幀取樣一次。"
    return gr.update(visible=True, minimum=0.2 if is_seconds else 1, maximum=10 if is_seconds else 300, step=0.1 if is_seconds else 1, label=label), gr.update(visible=False), f'<p class="mode-desc">{desc}</p>'


def _preview_srt(path, limit=5):
    content = Path(path).read_text(encoding="utf-8-sig")
    blocks = [b for b in re.split(r"\r?\n\s*\r?\n", content.strip()) if "-->" in b]
    rows = []
    for block in blocks[:limit]:
        lines = block.splitlines()
        if len(lines) >= 3:
            rows.append((lines[0], lines[1], " ".join(lines[2:])))
    return blocks, rows


def _result_html(title, rows, translated=False):
    if not rows:
        return v.empty("SRT 沒有可顯示的字幕內容。")
    items = []
    for sid, timing, text in rows:
        items.append(f"<li><b>{html.escape(sid)}</b> <small>{html.escape(timing)}</small><br>{html.escape(text)}</li>")
    return '<div class="result live"><h4>' + html.escape(title) + '</h4><ol>' + "".join(items) + '</ol></div>'


def on_start_extract(video, frame, points, mode, interval, sensitivity, progress=gr.Progress()):
    video = _path(video)
    if not video:
        yield v.status("error", "請先選擇影片"), v.empty("沒有可顯示的結果"), gr.update(value=None, interactive=False)
        return
    if not frame:
        yield v.status("error", "影片預覽尚未成功載入"), v.empty("沒有可顯示的結果"), gr.update(value=None, interactive=False)
        return
    if len(points) != 2:
        yield v.status("error", "請先在預覽畫面點選 ROI 左上角與右下角"), v.empty("沒有可顯示的結果"), gr.update(value=None, interactive=False)
        return
    roi = _points_to_original(frame, points)
    if roi[2] <= roi[0] or roi[3] <= roi[1]:
        yield v.status("error", "ROI 範圍無效，請重新框選"), v.empty("沒有可顯示的結果"), gr.update(value=None, interactive=False)
        return
    mode_key = "seconds" if mode == "每 N 秒" else "frames"
    interval = float(interval) if mode_key == "seconds" else int(interval)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(__file__).resolve().parents[1] / "output" / Path(video).stem / stamp
    yield v.status("working", "正在執行 YOLO 偵測、字幕時間軸重建與 PaddleOCR…"), v.empty("處理中，請稍候。"), gr.update(value=None, interactive=False)
    try:
        from main import process_video
        output_path = process_video(video_path=video, interval=float(interval), interval_mode=mode_key,
                                    subtitle_roi=roi, progress=progress, output_dir=out_dir)
        blocks, rows = _preview_srt(output_path)
        yield (v.status("done", f"字幕擷取完成，共 {len(blocks)} 條字幕。輸出位置：{out_dir.name}"),
               _result_html("字幕預覽（前 5 條）", rows), gr.update(value=str(output_path), interactive=True))
    except Exception as exc:
        yield v.status("error", f"擷取失敗：{exc}"), v.empty("請檢查終端機錯誤訊息。"), gr.update(value=None, interactive=False)


def on_srt_change(path):
    path = _path(path)
    if not path:
        return v.empty("尚未選擇 SRT 檔案"), v.status("idle", "選擇 SRT 後即可設定翻譯選項")
    try:
        blocks, _ = _preview_srt(path)
        size = os.path.getsize(path) / 1024
        return (v.file_card(os.path.basename(path), [("字幕條數", str(len(blocks))), ("大小", f"{size:.1f} KB")]),
                v.status("idle", "SRT 已載入，選擇 Gemini 模型與目標語言後即可翻譯"))
    except Exception as exc:
        return v.empty("無法讀取 SRT"), v.status("error", str(exc))


def on_provider_change(provider):
    available = provider == "gemini"
    note = ("目前 Gemini API 已接通；其他供應商為擴充預留。" if available
            else "此服務目前僅作為擴充展示，尚未接入 API。請選擇 Google Gemini 使用翻譯功能。")
    return gr.update(interactive=available), f'<div class="slot-more">{html.escape(note)}</div>'


def on_translate(srt, provider, model, language, batch, progress=gr.Progress()):
    srt = _path(srt)
    if not srt:
        return v.status("error", "請先選擇 SRT 檔案"), v.empty("沒有翻譯結果"), gr.update(value=None, interactive=False)
    if provider != "gemini":
        return v.status("error", "目前只有 Google Gemini API 已接通"), v.empty("請切換至 Gemini"), gr.update(value=None, interactive=False)
    if language not in LANGUAGE_CODES:
        return v.status("error", "不支援的目標語言"), v.empty("請重新選擇語言"), gr.update(value=None, interactive=False)
    try:
        from core.trans import translate_srt
        count = 0
        def report(message):
            nonlocal count
            count += 1
            progress(min(0.95, 0.08 + count * 0.12), desc=message[:90])
        out = translate_srt(input_path=srt, trans_batch=int(batch), language=LANGUAGE_CODES[language],
                            model=model, progress=report)
        blocks, rows = _preview_srt(out)
        return (v.status("done", f"翻譯完成：{len(blocks)} 條字幕，模型 {model}。"),
                _result_html("翻譯結果預覽（前 5 條）", rows, translated=True),
                gr.update(value=str(out), interactive=True))
    except Exception as exc:
        return v.status("error", f"翻譯失敗：{exc}"), v.empty("請確認 API Key、模型設定與網路連線。"), gr.update(value=None, interactive=False)


def on_language_change(language):
    return f"目標語言：{language}\n保留 SRT 字幕 ID 與時間軸；每批送出指定數量字幕。"


def bind_events(ui):
    ui.video.change(on_video_change, ui.video,
                    [ui.video_info, ui.roi_image, ui.frame_state, ui.points_state, ui.roi_readout, ui.extract_status])
    ui.roi_image.select(on_roi_select, [ui.frame_state, ui.points_state],
                        [ui.roi_image, ui.points_state, ui.roi_readout])
    ui.roi_reset.click(on_roi_reset, ui.frame_state, [ui.roi_image, ui.points_state, ui.roi_readout])
    ui.mode.change(on_mode_change, ui.mode, [ui.interval, ui.sensitivity, ui.mode_desc])
    ui.start_btn.click(on_start_extract,
                       [ui.video, ui.frame_state, ui.points_state, ui.mode, ui.interval, ui.sensitivity],
                       [ui.extract_status, ui.extract_result, ui.extract_file])
    ui.srt.change(on_srt_change, ui.srt, [ui.srt_info, ui.trans_status])
    ui.provider.change(on_provider_change, ui.provider, [ui.model, ui.provider_note])
    ui.language.change(on_language_change, ui.language, ui.prompt_preview)
    ui.trans_btn.click(on_translate, [ui.srt, ui.provider, ui.model, ui.language, ui.batch],
                       [ui.trans_status, ui.trans_result, ui.trans_file])
