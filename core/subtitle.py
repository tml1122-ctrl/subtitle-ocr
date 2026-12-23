# core/subtitle.py

import json
import pysrt


# =========================
# Time
# =========================

def format_srt_time(seconds):

    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    millis = int(
        (seconds - int(seconds)) * 1000
    )

    return (
        f"{hrs:02}:{mins:02}:{secs:02},{millis:03}"
    )


# =========================
# JSON
# =========================

def save_json(data, output_path):

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )


def load_json(input_path):

    with open(
        input_path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


# =========================
# SRT
# =========================

def save_srt(output_path, segments):

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        for i, seg in enumerate(
            segments,
            start=1
        ):

            start = format_srt_time(
                seg["start"]
            )

            end = format_srt_time(
                seg["end"]
            )

            text = (
                seg["text"].strip()
                if seg["text"]
                else ""
            )

            f.write(
                f"{i}\n"
                f"{start} --> {end}\n"
                f"{text}\n\n"
            )


def parse_srt(srt_path):

    subs = pysrt.open(
        str(srt_path),
        encoding="utf-8"
    )

    segments = []

    for sub in subs:

        segments.append({
            "start": (
                sub.start.hours * 3600
                + sub.start.minutes * 60
                + sub.start.seconds
                + sub.start.milliseconds / 1000
            ),

            "end": (
                sub.end.hours * 3600
                + sub.end.minutes * 60
                + sub.end.seconds
                + sub.end.milliseconds / 1000
            ),

            "text": sub.text,
        })

    return segments


# =========================
# YOLO bbox
# =========================

def is_similar_box(
    box1,
    box2,
    threshold=0.9
):

    x1, y1, x2, y2 = box1
    xa, ya, xb, yb = box2

    inter = (
        max(
            0,
            min(x2, xb) - max(x1, xa)
        )
        *
        max(
            0,
            min(y2, yb) - max(y1, ya)
        )
    )

    area1 = (
        (x2 - x1)
        *
        (y2 - y1)
    )

    area2 = (
        (xb - xa)
        *
        (yb - ya)
    )

    iou = inter / (
        area1
        + area2
        - inter
        + 1e-6
    )

    return iou > threshold


def json_to_segments_with_stoptime(
    boxes_data,
    stoptimes,
):

    segments = []

    current_segment = None

    for item in boxes_data:

        timestamp = item["time"]
        boxes = item["boxes"]

        if current_segment is None:

            current_segment = {
                "start": timestamp,
                "end": timestamp,
                "boxes": boxes,
                "text": "[Subtitle detected]",
            }

            continue

        # -------------------------
        # 判斷 bbox 是否仍然相似
        # -------------------------

        similar = False

        for old_box in current_segment["boxes"]:

            for new_box in boxes:

                if is_similar_box(
                    old_box,
                    new_box
                ):
                    similar = True
                    break

            if similar:
                break

        if similar:

            current_segment["end"] = timestamp
            current_segment["boxes"] = boxes

        else:

            segments.append(
                current_segment
            )

            current_segment = {
                "start": timestamp,
                "end": timestamp,
                "boxes": boxes,
                "text": "[Subtitle detected]",
            }

    if current_segment is not None:
        segments.append(
            current_segment
        )

    # -------------------------
    # 套用 stoptime
    # -------------------------

    for segment in segments:

        start = segment["start"]

        candidates = [
            item["time"]
            for item in stoptimes
            if item["time"] >= start
        ]

        if candidates:

            segment["end"] = candidates[0]

    return segments


# =========================
# OCR → SRT
# =========================

def replace_srt_text(
    srt_path,
    ocr_results,
    output_path,
    max_time_diff=1.0,
):

    subs = pysrt.open(
        str(srt_path),
        encoding="utf-8"
    )

    for sub in subs:

        sub_start = (
            sub.start.hours * 3600
            + sub.start.minutes * 60
            + sub.start.seconds
            + sub.start.milliseconds / 1000
        )

        best_result = None
        best_diff = float("inf")

        for timestamp, text in ocr_results:

            diff = abs(
                timestamp - sub_start
            )

            if diff < best_diff:

                best_diff = diff
                best_result = text

        if (
            best_result is not None
            and best_diff <= max_time_diff
        ):
            sub.text = best_result

    subs.save(
        str(output_path),
        encoding="utf-8-sig"
    )