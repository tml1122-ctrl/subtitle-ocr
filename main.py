# main.py

from pathlib import Path

from core.video import get_video_info
from core.yolo import (
    load_yolo_model,
    detect_subtitles,
)
from core.paddleocr import (
    create_ocr,
    ocr_by_detections,
)
from core.subtitle import (
    save_json,
    save_srt,
    load_json,
    parse_srt,
    replace_srt_text,
    json_to_segments_with_stoptime,
)


# =========================
# Paths
# =========================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "model" / "subtitle_yolo.pt"
OUTPUT_DIR = BASE_DIR / "output"


# =========================
# Settings
# =========================

BATCH_SIZE = 25


# =========================
# Processing
# =========================

def process_video(
    video_path,
    interval,
    interval_mode,
    subtitle_roi=None,
    progress=None,
    output_dir=None,
):

    video_path = Path(video_path)

    run_output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    run_output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print("=" * 60)
    print("🎬 Subtitle Extraction")
    print("=" * 60)
    print(f"Video : {video_path.name}")
    print()

    # =========================
    # 1. Video information
    # =========================

    video_info = get_video_info(
        video_path
    )

    fps = video_info["fps"]
    width = video_info["width"]
    height = video_info["height"]

    print("📹 Video info")
    print(
        f"   resolution : "
        f"{width} x {height}"
    )
    print(
        f"   FPS        : "
        f"{fps:.2f}"
    )
    print(
        f"   frames     : "
        f"{video_info['total_frames']:,}"
    )
    print(
        f"   duration   : "
        f"{video_info['duration']:.2f}s"
    )
    print()

    print("⚙️ Settings")
    print(f"   interval   : {interval}")
    print(f"   mode       : {interval_mode}")
    print(f"   ROI        : {subtitle_roi}")
    print()

    # =========================
    # 2. YOLO
    # =========================

    model = load_yolo_model(
        MODEL_PATH
    )

    detection_result = detect_subtitles(
        model=model,
        video_path=video_path,
        fps=fps,
        width=width,
        height=height,
        interval=interval,
        interval_mode=interval_mode,
        subtitle_roi=subtitle_roi,
        batch_size=BATCH_SIZE,
        progress=progress,
    )

    # =========================
    # 3. Save YOLO JSON
    # =========================

    boxes_data = detection_result[
        "boxes"
    ]

    stoptimes = detection_result[
        "stoptimes"
    ]

    save_json(
        boxes_data,
        run_output_dir / "output_v2.json",
    )

    save_json(
        stoptimes,
        run_output_dir / "stoptime.json",
    )

    # =========================
    # 4. Generate placeholder SRT
    # =========================

    segments = (
        json_to_segments_with_stoptime(
            boxes_data,
            stoptimes,
        )
    )

    precise_srt_path = (
        run_output_dir
        / "output_precise.srt"
    )

    save_srt(
        precise_srt_path,
        segments,
    )

    print()
    print(
        f"✅ SRT 建立完成："
        f"{precise_srt_path}"
    )
    print(
        f"   segments: "
        f"{len(segments)}"
    )
    print()

    # =========================
    # 5. PaddleOCR
    # =========================

    print("🔄 載入 PaddleOCR...")

    ocr = create_ocr()

    print("✅ PaddleOCR 載入完成")
    print()

    # =========================
    # 6. OCR
    # =========================

    subtitles = parse_srt(
        precise_srt_path
    )

    detections = load_json(
        run_output_dir
        / "output_v2.json"
    )

    ocr_results = ocr_by_detections(
        video_path=video_path,
        subtitles=subtitles,
        detections=detections,
        fps=fps,
        ocr=ocr,
        max_shift=1,
        progress=progress,
    )

    print()
    print(
        f"✅ OCR 完成"
        f" | results: "
        f"{len(ocr_results)}"
    )
    print()

    # =========================
    # 7. Replace SRT text
    # =========================

    cc_srt_path = (
        run_output_dir
        / "CC.srt"
    )

    replace_srt_text(
        srt_path=precise_srt_path,
        ocr_results=ocr_results,
        output_path=cc_srt_path,
    )

    # =========================
    # 8. Finish
    # =========================

    print()
    print("=" * 60)
    print("🎉 完成")
    print("=" * 60)
    print("Output:")
    print(
        f"  {run_output_dir / 'output_v2.json'}"
    )
    print(
        f"  {run_output_dir / 'stoptime.json'}"
    )
    print(
        f"  {run_output_dir / 'output_precise.srt'}"
    )
    print(
        f"  {run_output_dir / 'CC.srt'}"
    )
    print()

    return cc_srt_path


# =========================
# CLI
# =========================

def main():

    input_dir = BASE_DIR / "input"

    videos = [
        path
        for path in input_dir.iterdir()
        if path.is_file()
        and path.suffix.lower()
        in (
            ".mp4",
            ".mkv",
            ".avi",
            ".mov",
            ".webm",
        )
    ]

    if not videos:
        raise FileNotFoundError(
            f"❌ input 資料夾沒有影片："
            f"{input_dir}"
        )

    video_path = videos[0]

    process_video(
        video_path=video_path,
        interval=0.05,
        interval_mode="seconds",
        subtitle_roi=None,
    )


if __name__ == "__main__":
    main()

