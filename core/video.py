# core/video.py

import cv2


def get_video_info(video_path):
    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(
            f"❌ 無法開啟影片：{video_path}"
        )

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )
    width = int(
        cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    )
    height = int(
        cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    cap.release()

    if fps <= 0:
        raise ValueError("❌ 無法取得影片 FPS")

    duration = total_frames / fps

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "total_frames": total_frames,
        "duration": duration,
    }


# =========================
# Frame / timestamp
# =========================

def timestamp_to_frame(timestamp, fps):
    return int(timestamp * fps)


def frame_to_timestamp(frame_idx, fps):
    return frame_idx / fps


# =========================
# Sampling
# =========================

def calculate_vid_stride(interval, mode, fps):

    if interval <= 0:
        raise ValueError(
            "❌ frame interval 必須大於 0"
        )

    if fps <= 0:
        raise ValueError(
            "❌ FPS 必須大於 0"
        )

    if mode == "seconds":
        vid_stride = max(
            1,
            int(interval * fps)
        )

    elif mode == "frames":
        vid_stride = max(
            1,
            int(interval)
        )

    else:
        raise ValueError(
            "❌ mode 必須是 'seconds' 或 'frames'"
        )

    return vid_stride


# =========================
# Subtitle ROI
# =========================

def create_default_roi(width, height):
    """
    預設字幕區域：影片下方 25%。
    """

    return (
        0,
        int(height * 0.75),
        width,
        height,
    )


def normalize_roi(roi, width, height):
    """
    將 ROI 限制在影片範圍內。

    roi:
        (x1, y1, x2, y2)

    roi=None:
        使用預設字幕區域。
    """

    if roi is None:
        return create_default_roi(
            width,
            height,
        )

    if len(roi) != 4:
        raise ValueError(
            "❌ ROI 必須包含 x1, y1, x2, y2"
        )

    x1, y1, x2, y2 = map(int, roi)

    x1 = max(0, min(x1, width))
    x2 = max(0, min(x2, width))
    y1 = max(0, min(y1, height))
    y2 = max(0, min(y2, height))

    if x2 <= x1 or y2 <= y1:
        raise ValueError(
            "❌ ROI 範圍無效"
        )

    return (
        x1,
        y1,
        x2,
        y2,
    )


def box_center_in_roi(box, roi):
    x1, y1, x2, y2 = box
    roi_x1, roi_y1, roi_x2, roi_y2 = roi

    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2

    return (
        roi_x1 <= center_x <= roi_x2
        and roi_y1 <= center_y <= roi_y2
    )


# =========================
# Frame reading
# =========================

def read_frame(video_path, frame_idx):
    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(
            f"❌ 無法開啟影片：{video_path}"
        )

    cap.set(
        cv2.CAP_PROP_POS_FRAMES,
        frame_idx,
    )

    success, frame = cap.read()

    cap.release()

    if not success:
        raise ValueError(
            f"❌ 無法讀取 frame：{frame_idx}"
        )

    return frame


def read_frame_at_timestamp(video_path, timestamp, fps):
    """
    根據 timestamp 讀取影片 frame。
    """

    frame_idx = timestamp_to_frame(
        timestamp,
        fps,
    )

    return read_frame(
        video_path,
        frame_idx,
    )