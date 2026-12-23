# core/paddleocr.py

import bisect

from paddleocr import PaddleOCR

from .video import (
    timestamp_to_frame,
    read_frame,
)


def create_ocr():
    return PaddleOCR(
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        engine="paddle",
    )


def ocr_image(ocr, image):
    """
    對單張圖片進行 OCR。

    Returns:
        list[str]
    """

    result = ocr.predict(image)

    texts = []

    for res in result:

        rec_texts = res.get(
            "rec_texts",
            [],
        )

        texts.extend(rec_texts)

    return texts


def ocr_by_detections(
    video_path,
    subtitles,
    detections,
    fps,
    ocr,
    max_shift=1,
    progress=None,
):
    if not detections:
        return []

    detections = sorted(
        detections,
        key=lambda x: x["time"],
    )

    detection_times = [
        item["time"]
        for item in detections
    ]

    results = []

    total_subtitles = len(subtitles)


    for sub_idx, sub in enumerate(
        subtitles,
        start=1,
    ):

        start_time = sub["start"]

        idx = bisect.bisect_left(
            detection_times,
            start_time,
        )

        if idx >= len(detections):

            if progress:
                progress(
                    sub_idx / total_subtitles,
                    desc=(
                        f"🔄 PaddleOCR "
                        f"({sub_idx}/{total_subtitles} subtitles)"
                    ),
                )

            continue

        # -------------------------
        # 往後嘗試 max_shift 筆
        # -------------------------

        for offset in range(
            max_shift + 1
        ):

            current_idx = idx + offset

            if current_idx >= len(
                detections
            ):
                break

            detection = detections[
                current_idx
            ]


            frame_idx = timestamp_to_frame(
                detection["time"],
                fps,
            )

            frame = read_frame(
                video_path,
                frame_idx,
            )

            # -------------------------
            # bbox → OCR
            # -------------------------

            texts = []

            boxes = sorted(
                detection["boxes"],
                key=lambda box: box[1],
            )

            for box in boxes:

                x1, y1, x2, y2 = box

                roi_img = frame[
                    y1:y2,
                    x1:x2,
                ]

                if roi_img.size == 0:
                    continue

                ocr_texts = ocr_image(
                    ocr,
                    roi_img,
                )

                texts.extend(
                    ocr_texts
                )

            if texts:

                text = "\n".join(texts)

                results.append(
                    (
                        start_time,
                        text,
                    )
                )

                break


        if progress:
            progress(
                sub_idx / total_subtitles,
                desc=(
                    f"🔄 PaddleOCR "
                    f"({sub_idx}/{total_subtitles} subtitles)"
                ),
            )

    return results
