# Configuration

## Gemini API key

SRT translation uses the Google Gemini API. The application can read the API key from either an environment variable or a local JSON configuration file.

### Option 1: environment variable

Set `GEMINI_API_KEY` before launching the application.

PowerShell:

```powershell
$env:GEMINI_API_KEY = "YOUR_API_KEY"
python app.py
```

### Option 2: local JSON file

Copy `user/user.example.json` to `user/user.json`, then add your key:

```json
{
  "api_key": "YOUR_API_KEY",
  "model": "gemini-3.5-flash-lite"
}
```

`user/user.json` is intentionally ignored by Git because it may contain a secret. Never commit an API key or share a populated configuration file.

## YOLO model weights

The extraction pipeline expects the trained weights at:

```text
model/subtitle_yolo.pt
```

The weights are not included in this repository. A model file must be obtained separately and placed at that exact path before running video subtitle extraction.

## Gradio access

The application binds to `127.0.0.1` and has Gradio public sharing disabled by default. It is intended to be opened locally from the same machine.
