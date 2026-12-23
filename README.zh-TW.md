繁體中文 | [English](README.md)
<div align="center">

# Subtitle Studio｜字幕工作檯

### 影片硬字幕擷取 · OCR 辨識 · SRT 翻譯

結合 YOLO 字幕區域偵測、PaddleOCR 文字辨識、字幕時間軸重建，以及 Google Gemini SRT 翻譯的整合式工具。

![Python](https://img.shields.io/badge/Python-Application-3776AB?logo=python&logoColor=white)
![Gradio](https://img.shields.io/badge/UI-Gradio-orange?logo=gradio&logoColor=white)
![YOLO](https://img.shields.io/badge/Detection-Ultralytics%20YOLO-7B68EE)
![OCR](https://img.shields.io/badge/OCR-PaddleOCR-0062B1)
![Gemini](https://img.shields.io/badge/Translation-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)

**以實際應用為導向的字幕處理流程整合專題。**

[English README](README.md)

</div>

---

## 專案介紹

Subtitle Studio 將影片字幕擷取與既有字幕翻譯整合在同一個 Gradio 介面中，主要包含兩項功能：

- **影片硬字幕擷取**：偵測影片中的字幕區域、重建字幕時間軸，再從對應影格辨識字幕文字。
- **SRT 字幕翻譯**：將 SRT 字幕分批送交 Google Gemini 翻譯，並保留字幕 ID 與時間資訊。

專案整合了影片處理、物件偵測、OCR、字幕資料處理與大型語言模型翻譯流程。

## 核心功能

| 模組 | 功能 | 主要輸出 |
|---|---|---|
| 影片字幕擷取 | 影片預覽、手動選取字幕 ROI、秒數／影格取樣、YOLO 偵測、時間軸重建、PaddleOCR | `CC.srt` 與中間 JSON／SRT 檔案 |
| SRT 翻譯 | 上傳 SRT、選擇 Gemini 模型與目標語言、設定批次大小、預覽結果 | 翻譯後的 `.srt` |

## 處理流程

### 影片硬字幕擷取

```mermaid
flowchart TD
    A[輸入影片] --> B[讀取影片資訊與影格取樣]
    B --> C[YOLO 字幕區域偵測]
    C --> D[依照使用者選取的 ROI 篩選]
    D --> E[重建字幕時間區間]
    E --> F[配對字幕區間與影片影格]
    F --> G[PaddleOCR 文字辨識]
    G --> H[輸出 CC.srt]
```

### SRT 翻譯

```mermaid
flowchart TD
    A[上傳 SRT] --> B[解析字幕項目]
    B --> C[分批處理]
    C --> D[Google Gemini API]
    D --> E[驗證字幕 ID 與項目]
    E --> F[輸出翻譯後 SRT]
```

## 技術使用

- **Python**：應用程式與主要處理邏輯
- **Gradio**：互動式 Web UI
- **Ultralytics YOLO**：影片硬字幕區域偵測
- **PaddleOCR**：字幕文字辨識
- **OpenCV**：影片資訊、影格讀取與影像處理
- **Google Gemini API**：批次 SRT 翻譯

## 專案結構

```text
subtitle_demo/
├── app.py                  # Gradio 啟動入口
├── main.py                 # 影片字幕擷取主流程
├── core/                   # 影片、YOLO、OCR、SRT 與翻譯邏輯
├── ui/                     # Gradio 版面、事件、樣式與擴充註冊
├── model/                  # YOLO 權重放置位置（未附模型）
├── user/                   # 本機設定（敏感設定不納入版本控制）
├── input/                  # 本機輸入資料
├── output/                 # 處理結果
└── requirements-gpu.txt    # 開發環境使用的 GPU 套件清單
```

## 專案備註與限制

本 Repo 主要作為**專題成果與實作展示**，目前並非完整封裝、開箱即用的發行版本。

- 影片擷取流程預期模型位於 `model/subtitle_yolo.pt`。
- YOLO 訓練權重未包含在 Repo 中，需要另外取得。
- 目前保留開發時使用的套件版本，尚未整理成跨平台安裝矩陣。
- 影片偵測程式目前明確使用 CUDA 與 half precision，設計上以 NVIDIA GPU 環境為主。
- SRT 翻譯需要 Google Gemini API Key。
- UI 中部分翻譯服務選項僅為擴充預留，目前只有 Gemini API 實際接通。

影片偵測與 OCR 在本機執行；使用 Gemini 翻譯時，字幕文字會傳送至 Google Gemini API。

更多資訊：

- [專案範圍與已知限制](docs/project-notes.md)
- [API Key 與模型設定](docs/configuration.md)
- [License 狀態](LICENSE-STATUS.md)

## 致謝

本專案使用以下開源函式庫與服務，實際使用時請遵守各自的文件與授權條款：

- [Gradio](https://www.gradio.app/)
- [Ultralytics](https://github.com/ultralytics/ultralytics)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [OpenCV](https://opencv.org/)
- [Google Gen AI SDK](https://github.com/googleapis/python-genai)

---

<div align="center">

*以影片字幕偵測、OCR 與 AI 輔助翻譯為核心的應用實作專題。*

</div>
