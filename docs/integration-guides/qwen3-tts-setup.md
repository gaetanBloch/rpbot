# qwen3-tts Integration Guide

This guide explains how to set up and integrate qwen3-tts with RPBot for text-to-speech functionality.

## Overview

qwen3-tts is a local TTS solution that provides high-quality voice synthesis. RPBot connects to it via the Gradio client API, enabling:

- Character voice synthesis for chat messages
- Voice cloning from audio samples
- Emotion/style control via text instructions
- Multiple model sizes (0.6B, 1.5B, 1.7B)

## Prerequisites

### Primary Platform: macOS Apple Silicon

1. **Apple Silicon Mac** (M1/M2/M3/M4 with 16GB+ unified memory)
2. **Python 3.10+**

### Secondary Platform: NVIDIA Linux/Windows

1. **NVIDIA GPU** (8GB+ VRAM for 1.7B model, 4GB for smaller models)
2. **CUDA 11.8+ and cuDNN**
3. **Python 3.10+**

## Installation (macOS Apple Silicon)

### 1. Clone qwen3-tts

```bash
git clone https://github.com/THUDM/qwen3-tts
cd qwen3-tts
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Install PyTorch for Apple Silicon (MPS)
pip install torch torchaudio

# Install other dependencies
pip install -r requirements.txt
pip install gradio
```

### 4. Download Models

```bash
# Download the 1.7B model (recommended for quality)
python download_models.py --size 1.7B
```

### 5. Start the Gradio Server

```bash
# MPS acceleration is automatic on Apple Silicon
python app.py --port 7860
```

The server will be available at `http://127.0.0.1:7860`.

## Installation (NVIDIA Linux/Windows)

### 1. Clone qwen3-tts

```bash
git clone https://github.com/THUDM/qwen3-tts
cd qwen3-tts
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # Linux
# or: .\venv\Scripts\activate  # Windows
```

### 3. Install Dependencies

```bash
# Install PyTorch for CUDA
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118

# Install other dependencies
pip install -r requirements.txt
pip install gradio
```

### 4. Download Models

```bash
# Download the 1.7B model (recommended for quality)
python download_models.py --size 1.7B
```

### 5. Start the Gradio Server

```bash
python app.py --port 7860
```

The server will be available at `http://127.0.0.1:7860`.

## RPBot Configuration

Add these settings to your `.env` or environment:

```bash
RPBOT_TTS_PROVIDER=qwen3-tts
RPBOT_TTS_BASE_URL=http://127.0.0.1:7860
RPBOT_TTS_AUTOPLAY=false
RPBOT_TTS_MODEL_SIZE=1.7B
RPBOT_TTS_VOICES_DIR=~/rpbot/voices
```

## API Reference

### Generate Speech

**Endpoint:** `/generate_custom_voice`

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `text` | string | Text to synthesize |
| `language` | string | Language code (English, Chinese, etc.) |
| `speaker` | string | Preset speaker name (Ryan, Samantha, etc.) |
| `instruct` | string | Emotion/style instruction |
| `model_size` | string | Model size (0.6B, 1.5B, 1.7B) |
| `seed` | int | Random seed (-1 for random) |

**Example:**
```typescript
import { Client } from "@gradio/client";

const client = await Client.connect("http://127.0.0.1:7860/");

const result = await client.predict("/generate_custom_voice", {
  text: "Hello! Welcome to RPBot.",
  language: "English",
  speaker: "Ryan",
  instruct: "Speak warmly and friendly",
  model_size: "1.7B",
  seed: -1,
});

// result.data[0] = audio blob (wav format)
// result.data[1] = status string
```

### Voice Cloning

**Endpoint:** `/generate_voice_clone`

Clone a voice from a reference audio sample.

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `ref_audio` | blob | Reference audio file (3-10 seconds) |
| `ref_text` | string | Transcript of reference audio |
| `target_text` | string | Text to synthesize with cloned voice |
| `language` | string | Target language |
| `model_size` | string | Model size |
| `seed` | int | Random seed |

### Model Management

```typescript
// Check available model sizes
await client.predict("/get_available_sizes", {});

// Download a model
await client.predict("/download_model", { model_type: "tts", size: "1.7B" });

// Load model into memory
await client.predict("/load_model_manual", { model_type: "tts", size: "1.7B" });

// Check loaded models
await client.predict("/get_loaded_models_status", {});
```

## UI Integration

RPBot's vanilla UI includes TTS controls on each assistant message:

- **Play button (▶)** — Start audio playback
- **Pause button (⏸)** — Pause playback
- **Stop button (■)** — Stop and reset playback
- **Progress bar** — Shows playback position

### Settings Panel

| Setting | Description |
|---------|-------------|
| Autoplay TTS | Automatically play responses when received |
| Voice | Select preset voice or custom cloned voice |
| Model Size | Choose model size (trade-off: quality vs speed) |
| Emotion | Default emotion/style instruction |

## Character Voice Mapping

Store voice settings in character card extensions:

```json
{
  "data": {
    "name": "Luna",
    "extensions": {
      "voice": {
        "speaker": "Samantha",
        "instruct": "Speak softly with a gentle, caring tone",
        "model_size": "1.7B"
      }
    }
  }
}
```

## Troubleshooting

### "Connection refused" error
- Ensure qwen3-tts Gradio server is running on port 7860
- Check firewall settings

### Audio quality issues
- Use the 1.7B model for best quality
- Ensure reference text matches reference audio for cloning
- Try different speakers for better voice match

### Memory issues
- Use smaller model size (0.6B or 1.5B)
- Unload unused models: `/unload_all_models`

## Performance Tips

1. **Keep models loaded** — First generation is slow due to model loading
2. **Use appropriate model size** — 0.6B for quick previews, 1.7B for final output
3. **Batch generations** — Queue multiple requests when possible
4. **Cache frequent phrases** — Store common greetings/responses

## SillyTavern Integration

RPBot can serve as a TTS backend for SillyTavern, providing qwen3-tts voices to ST's built-in TTS system.

### Configuration in SillyTavern

1. **Open ST Settings** → Extensions → TTS
2. **Select Provider:** "Custom TTS API"
3. **API URL:** `http://localhost:8888/v1/tts`
4. **Enable TTS**

### API Endpoint (SillyTavern Compatible)

**Endpoint:** `POST /v1/tts/generate`

**Request:**
```json
{
  "text": "Hello, how are you?",
  "voice": "Ryan",
  "language": "English",
  "emotion": "friendly"
}
```

**Response:** Audio blob (WAV format)

### Character Voice Mapping in ST

SillyTavern can pass character-specific voice settings through the request:

```json
{
  "text": "Message text",
  "character": "Luna",
  "voice_settings": {
    "speaker": "Samantha",
    "instruct": "Speak softly",
    "model_size": "1.7B"
  }
}
```

RPBot will:
1. Check character card for voice settings
2. Fall back to request voice_settings
3. Use default voice if neither specified

### Autoplay Sync

When ST requests TTS, RPBot respects ST's autoplay settings. The flow:

1. ST sends message to RPBot chat endpoint
2. ST requests TTS for the response
3. RPBot generates audio via qwen3-tts
4. Audio returned to ST for playback

### Voice Gallery

RPBot exposes available voices via `GET /v1/tts/voices`:

```json
{
  "voices": [
    {"id": "ryan", "name": "Ryan", "language": "English", "gender": "male"},
    {"id": "samantha", "name": "Samantha", "language": "English", "gender": "female"}
  ],
  "custom_voices": [
    {"id": "luna-clone", "name": "Luna (Cloned)", "source": "uploaded"}
  ]
}
```

ST can use this to populate voice dropdown for character settings.
