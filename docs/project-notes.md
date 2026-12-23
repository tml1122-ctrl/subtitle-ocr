# Project Notes

## Purpose

Subtitle Studio was developed as an applied project to explore a practical workflow for extracting hard-coded subtitles from video and translating existing SRT files.

The repository is published as a project showcase. It is not currently maintained as a fully packaged, plug-and-play application.

## Current feature scope

### Video subtitle extraction

1. Load a video and inspect its preview.
2. Select a subtitle region (ROI) by marking its top-left and bottom-right corners.
3. Choose frame sampling by elapsed seconds or frame count.
4. Run YOLO subtitle-region detection.
5. Reconstruct subtitle intervals from detection results.
6. Match subtitle intervals to video frames and recognize text with PaddleOCR.
7. Export the recognized subtitles as `CC.srt`.

The extraction pipeline also writes intermediate detection and timing data to the output directory for inspection.

### SRT translation

1. Upload an existing `.srt` file.
2. Select a Google Gemini model and target language.
3. Set the number of subtitle entries per request batch.
4. Translate and validate the resulting subtitle entries.
5. Download the translated SRT.

Google Gemini is the only translation provider currently connected in the UI. Other provider choices are placeholders for possible future extension.

## Runtime assumptions

- The YOLO detection code explicitly requests CUDA and half precision.
- A compatible NVIDIA GPU, CUDA-enabled PyTorch environment, and matching PaddleOCR GPU environment are expected for the recorded setup.
- The trained detection weights are external and are not included in this repository.
- Gemini translation requires a valid API key and network access.

## Known limitations

- The dependency versions are preserved from the development environment and have not been comprehensively validated across operating systems or hardware configurations.
- The trained YOLO model is not distributed with the source code.
- The UI includes extension points and provider placeholders that are not all connected to working features.
- The project has not been packaged with an installer or a complete automated test suite.

