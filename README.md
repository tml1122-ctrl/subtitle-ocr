[繁體中文](README.zh-TW.md) | English
<div align="center">

# Subtitle Studio

### Hard-subtitle extraction · OCR · SRT translation

A video subtitle workflow that combines YOLO detection, PaddleOCR recognition, timestamp reconstruction, and Gemini-powered SRT translation in a Gradio interface.

<br />

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Gradio](https://img.shields.io/badge/UI-Gradio-orange?logo=gradio&logoColor=white)
![YOLO](https://img.shields.io/badge/Detection-Ultralytics%20YOLO-7B68EE)
![OCR](https://img.shields.io/badge/OCR-PaddleOCR-0062B1)
![Translation](https://img.shields.io/badge/Translation-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)

**A project showcase for an end-to-end subtitle processing workflow.**

</div>

---

## Overview

Subtitle Studio is a desktop-oriented web interface for two subtitle tasks:

- **Extract hard subtitles from video** — detect subtitle regions, reconstruct subtitle timing, and recognize the text in the corresponding video frames.
- **Translate existing SRT files** — send subtitle batches to Google Gemini while preserving subtitle IDs and timestamps.

The project brings video processing, object detection, OCR, subtitle data handling, and LLM translation together behind one Gradio interface.

## What it does

| Workflow | Main capabilities | Output |
|---|---|---|
| Video subtitle extraction | Video preview, manually selected subtitle ROI, configurable sampling by seconds or frames, YOLO detection, timestamp reconstruction, PaddleOCR | `CC.srt` plus intermediate JSON/SRT files |
| SRT translation | Upload an SRT file, choose a Gemini model and target language, configure batch size, preview the result | Translated `.srt` file |

### Extraction pipeline

```mermaid
flowchart TD
    A[Input video] --> B[Video metadata & frame sampling]
    B --> C[YOLO subtitle-region detection]
    C --> D[Filter detections by selected ROI]
    D --> E[Reconstruct subtitle time ranges]
    E --> F[Match subtitle intervals to video frames]
    F --> G[PaddleOCR text recognition]
    G --> H[Write CC.srt]
```

### Translation workflow

```mermaid
flowchart TD
    A[Upload SRT] --> B[Parse subtitle entries]
    B --> C[Split entries into batches]
    C --> D[Google Gemini API]
    D --> E[Validate subtitle IDs & entries]
    E --> F[Export translated SRT]
```

## Interface

The interface is organized around two workspaces:

1. **Subtitle File Translation** — upload an SRT, select a Gemini model and target language, then export the translated subtitle file.
2. **Video Subtitle Extraction** — preview a video, mark the subtitle region with two points, choose a sampling mode, and run detection plus OCR.

> Video detection and OCR run locally. When Gemini translation is used, subtitle text is sent to the Google Gemini API. Do not submit content unless you are comfortable with that data being processed by the selected provider.

## Screenshots

### System architecture

The overall workflow combines hard-subtitle extraction with AI-assisted SRT translation.

![System architecture](docs/img1.jpg)

### Main interface

The Gradio interface provides separate workspaces for video subtitle extraction and SRT translation.

![Main interface](docs/img2.jpg)

### OCR extraction result

Recognized subtitle text and reconstructed timestamps are displayed for review.

![OCR extraction result](docs/img3.jpg)

### Gemini translation result

The translation workspace previews the translated subtitle entries before the SRT file is exported.

![Gemini translation result](docs/img4.jpg)

## Tech stack

- **Python** — application and processing logic
- **Gradio** — interactive web UI
- **Ultralytics YOLO** — hard-subtitle region detection
- **PaddleOCR** — subtitle text recognition
- **OpenCV** — video metadata, frame access, and image processing
- **Google Gemini API** — batched SRT translation

## Project structure

```text
subtitle_demo/
├── app.py                  # Gradio application entry point
├── main.py                 # Video subtitle extraction pipeline
├── core/
│   ├── video.py            # Video metadata, frame and ROI utilities
│   ├── yolo.py             # YOLO model loading and detection
│   ├── paddleocr.py        # OCR and detection-to-subtitle matching
│   ├── subtitle.py         # JSON / SRT parsing and generation
│   └── trans.py            # Gemini SRT translation
├── ui/
│   ├── layout.py           # Gradio component layout
│   ├── events.py           # UI event handlers
│   ├── views.py            # HTML view fragments
│   ├── registry.py         # UI extension registry
│   └── style.css           # Interface styling
├── docs/                   # Screenshots, configuration, and project notes
├── model/                  # Place model weights here (not included)
├── user/                   # Local configuration (secrets excluded)
├── input/                  # Local input workspace
├── output/                 # Generated output workspace
├── requirements-gpu.txt    # Recorded GPU environment dependencies
└── LICENSE-STATUS.md       # Project license status
```

## Project notes

This repository is primarily a **project and implementation showcase**, rather than a polished, one-command distribution. Some runtime assets — especially the trained YOLO weights — are intentionally not bundled.

- The extraction pipeline currently expects `model/subtitle_yolo.pt`.
- The model weights are not included in this repository.
- The recorded dependency list reflects the environment used during development; it has not been reworked into a cross-platform installation matrix.
- The video detection path currently uses CUDA through Ultralytics and is designed around an NVIDIA GPU environment.
- Gemini translation requires a Google Gemini API key.

See [Project notes](docs/project-notes.md) for the current scope and known limitations, and [Configuration](docs/configuration.md) for local API-key setup.

## Acknowledgements

This project is built on top of several open-source libraries and services. Please refer to their respective documentation and licenses for usage terms:

- [Gradio](https://www.gradio.app/)
- [Ultralytics](https://github.com/ultralytics/ultralytics)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [OpenCV](https://opencv.org/)
- [Google Gen AI SDK](https://github.com/googleapis/python-genai)

---

<div align="center">

*Built as an applied project exploring video subtitle detection, OCR, and AI-assisted translation.*

</div>

## License

No project-level license has been added yet. Please do not assume that the original code is licensed for reuse or redistribution. See [License status](LICENSE-STATUS.md).
