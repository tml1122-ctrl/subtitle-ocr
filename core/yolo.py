# core/yolo.py

import gc
import time
from pathlib import Path
from tqdm import tqdm

from ultralytics import YOLO

from .video import (
    calculate_vid_stride,
    normalize_roi,
    box_center_in_roi,
    get_video_info,
)


def load_yolo_model(model_path):
    model_path = Path(model_path)
    if not model_path.is_file():
        raise FileNotFoundError(
            "找不到 YOLO 字幕偵測模型：\n"
            f"{model_path}\n\n"
            "請將模型權重放入 model 資料夾，並命名為 subtitle_yolo.pt。"
        )

    print("🔄 載入 YOLO 模型...")

    model = YOLO(str(model_path))

    print("✅ YOLO 模型載入完成")

    return model


def detect_subtitles(
    model,
    video_path,
    fps,
    width,
    height,
    interval=0.05,
    interval_mode="seconds",
    subtitle_roi=None,
    batch_size=25,
    progress=None,
):
    # -------------------------
    # 影片取樣設定
    # -------------------------
    vid_stride = calculate_vid_stride(
        interval=interval,
        mode=interval_mode,
        fps=fps,
    )

    video_info = get_video_info(video_path)

    total_frames = video_info["total_frames"]

    total_sampled_frames = (
        total_frames + vid_stride - 1
    ) // vid_stride

    # -------------------------
    # Subtitle ROI
    # -------------------------

    subtitle_roi = normalize_roi(
        subtitle_roi,
        width,
        height,
    )

    # -------------------------
    # Detection
    # -------------------------

    boxes_data = []
    end_timing = []

    last_detect = False

    t0 = time.time()

    print()
    print("🚀 開始 YOLO 偵測")
    print(
        f"   interval: "
        f"{interval} {interval_mode}"
    )
    print(
        f"   vid_stride: "
        f"{vid_stride}"
    )
    print(
        f"   subtitle ROI: "
        f"{subtitle_roi}"
    )
    print()

    try:
        results = model.predict(
            source=str(video_path),
            device="cuda",
            vid_stride=vid_stride,
            batch=batch_size,
            half=True,
            stream=True,
            verbose=False,
        )

        with tqdm(
            total=total_frames,
            desc="YOLO",
            unit="frame",
            dynamic_ncols=True,
        ) as pbar:

            for idx, result in enumerate(results):

                timestamp = (
                    idx * vid_stride / fps
                )

                # -------------------------
                # 取得 YOLO bbox
                # -------------------------

                if (
                    result.boxes is not None
                    and len(result.boxes) > 0
                ):
                    xyxy = (
                        result.boxes
                        .xyxy
                        .cpu()
                        .numpy()
                    )
                else:
                    xyxy = []

                # -------------------------
                # ROI filtering
                # -------------------------

                detections = []

                for box in xyxy:

                    x1, y1, x2, y2 = map(
                        int,
                        box[:4],
                    )

                    if box_center_in_roi(
                        (x1, y1, x2, y2),
                        subtitle_roi,
                    ):
                        detections.append(
                            [x1, y1, x2, y2]
                        )

                # -------------------------
                # 記錄 detection / stoptime
                # -------------------------

                if detections:

                    boxes_data.append({
                        "time": timestamp,
                        "boxes": detections,
                    })

                    last_detect = True

                else:

                    if last_detect:
                        end_timing.append({
                            "time": timestamp,
                        })

                    last_detect = False


                pbar.update(vid_stride)

                if progress and (
                    idx % 100 == 0
                    or idx == total_sampled_frames - 1
                ):
                    progress(
                        min(
                            (idx + 1)
                            / total_sampled_frames,
                            1.0,
                        ),
                        desc=(
                            f"🔄 YOLO Detection "
                            f"({idx + 1}/"
                            f"{total_sampled_frames} frames)"
                        ),
                    )

        print()

        elapsed = time.time() - t0

        print(
            "✅ 完成 YOLO 偵測"
            f" | sampled frames: "
            f"{len(boxes_data):,}"
            f" | elapsed: "
            f"{elapsed:.1f}s"
        )

        return {
            "boxes": boxes_data,
            "stoptimes": end_timing,
            "vid_stride": vid_stride,
            "roi": subtitle_roi,
        }

    finally:
        gc.collect()