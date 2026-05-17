# ComfyUI Integration Guide

This guide explains how to set up and integrate ComfyUI with RPBot for image generation.

## Overview

ComfyUI is a powerful node-based interface for diffusion models. RPBot integrates with ComfyUI to:

- Generate images from roleplay scenes
- Visualize characters based on their card descriptions
- Create atmosphere/setting images
- Support prompt enhancement for better results

## Prerequisites

### Primary Platform: macOS Apple Silicon

- **Apple Silicon Mac** (M1/M2/M3/M4 with 16GB+ unified memory)
- **Python 3.10+**
- **Homebrew** (for dependencies)

### Secondary Platform: NVIDIA Linux/Windows

- **NVIDIA GPU** (6GB+ VRAM recommended)
- **CUDA 11.8+ and cuDNN**
- **Python 3.10+**

## Installation (macOS Apple Silicon)

### 1. Install Dependencies

```bash
# Install Python via pyenv (recommended)
brew install pyenv
pyenv install 3.11.7
pyenv global 3.11.7

# Verify Python
python --version  # Should show 3.11.x
```

### 2. Clone and Setup ComfyUI

```bash
# Clone ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI
cd ComfyUI

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install PyTorch for Apple Silicon (MPS)
pip install torch torchvision torchaudio

# Install ComfyUI dependencies
pip install -r requirements.txt
```

### 3. Start ComfyUI

```bash
# Start with default settings (MPS acceleration is automatic)
python main.py --listen 0.0.0.0 --port 8188
```

Open `http://localhost:8188` in your browser to verify the UI loads.

## Installation (NVIDIA Linux/Windows)

### 1. Install CUDA and cuDNN

Follow NVIDIA's official installation guide for your OS:
- [CUDA Toolkit](https://developer.nvidia.com/cuda-toolkit)
- [cuDNN](https://developer.nvidia.com/cudnn)

### 2. Clone and Setup ComfyUI

```bash
# Clone ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI
cd ComfyUI

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux
# or: .\venv\Scripts\activate  # Windows

# Install PyTorch for CUDA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Install ComfyUI dependencies
pip install -r requirements.txt
```

### 3. Start ComfyUI

```bash
python main.py --listen 0.0.0.0 --port 8188
```

## Downloading Models

RPBot workflows support various checkpoint models. Here are recommended options:

### For Fast Generation (Turbo/Lightning Models)

| Model | Parameters | Speed | Quality | VRAM |
|-------|------------|-------|---------|------|
| SDXL Turbo | 3.5B | 4 steps | Good | 8GB |
| SDXL Lightning | 3.5B | 4 steps | Better | 8GB |
| SD 1.5 Turbo | 860M | 4 steps | Good | 4GB |

### Download Locations

- [Hugging Face - SDXL Turbo](https://huggingface.co/stabilityai/sdxl-turbo)
- [Hugging Face - SDXL Lightning](https://huggingface.co/ByteDance/SDXL-Lightning)
- [Civitai - Community Models](https://civitai.com/models)

### Model Placement

Place downloaded `.safetensors` files in:
```
ComfyUI/models/checkpoints/
```

## Building Your First Workflow (UI)

This section walks you through creating a basic image generation workflow visually in ComfyUI.

### Step 1: Open ComfyUI

Navigate to `http://localhost:8188` in your browser. You'll see the node editor.

### Step 2: Clear the Canvas

Right-click anywhere and select "Clear" to start fresh, or press `Ctrl+Shift+N`.

### Step 3: Add Nodes

Right-click to open the node menu and add these nodes:

1. **Load Checkpoint** (`loaders` > `Load Checkpoint`)
   - Select your checkpoint model (e.g., `sdxl_turbo.safetensors`)

2. **CLIP Text Encode (Positive)** (`conditioning` > `CLIP Text Encode`)
   - This is for your positive prompt

3. **CLIP Text Encode (Negative)** (`conditioning` > `CLIP Text Encode`)
   - This is for your negative prompt

4. **Empty Latent Image** (`latent` > `Empty Latent Image`)
   - Set width/height (e.g., 1024x1024 for SDXL)

5. **KSampler** (`sampling` > `KSampler`)
   - Configure: steps=4, cfg=1.0, sampler=euler_ancestral (for turbo models)

6. **VAE Decode** (`latent` > `VAE Decode`)

7. **Save Image** (`image` > `Save Image`)

### Step 4: Connect Nodes

Connect the nodes as follows:

```
[Load Checkpoint]
  ├── MODEL ──────────────────────> [KSampler] model
  ├── CLIP ───> [CLIP Encode +] ──> [KSampler] positive
  ├── CLIP ───> [CLIP Encode -] ──> [KSampler] negative
  └── VAE ────────────────────────> [VAE Decode] vae

[Empty Latent Image] ─────────────> [KSampler] latent_image

[KSampler] LATENT ────────────────> [VAE Decode] samples

[VAE Decode] IMAGE ───────────────> [Save Image] images
```

### Step 5: Test the Workflow

1. Enter a prompt in the positive CLIP Text Encode node (e.g., "a beautiful sunset over mountains")
2. Enter a negative prompt (e.g., "blurry, low quality, text, watermark")
3. Click "Queue Prompt" or press `Ctrl+Enter`
4. Watch the image generate in the Save Image node

### Step 6: Save the Workflow

- Click "Save" in the menu to save as a workflow file
- For API use: Click "Save (API Format)" to export the JSON structure

## Creating RPBot-Compatible Workflows

RPBot uses workflows with placeholder variables that get replaced at runtime.

### Step 1: Export Your Workflow

After creating and testing your workflow in ComfyUI:
1. Click the menu button (hamburger icon)
2. Select "Save (API Format)"
3. Save the JSON file

### Step 2: Add Placeholders

Edit the exported JSON to replace hardcoded values with placeholders:

```json
{
  "_meta": {
    "name": "My Custom Workflow",
    "description": "Custom SDXL workflow for RPBot"
  },
  "6": {
    "inputs": {
      "text": "{{enhanced_prompt}}",
      "clip": ["4", 1]
    },
    "class_type": "CLIPTextEncode"
  },
  "7": {
    "inputs": {
      "text": "{{negative_prompt}}",
      "clip": ["4", 1]
    },
    "class_type": "CLIPTextEncode"
  },
  "3": {
    "inputs": {
      "seed": "{{seed}}",
      "steps": 4,
      "cfg": 1.0,
      "sampler_name": "euler_ancestral",
      "scheduler": "normal",
      "denoise": 1.0,
      "model": ["4", 0],
      "positive": ["6", 0],
      "negative": ["7", 0],
      "latent_image": ["5", 0]
    },
    "class_type": "KSampler"
  },
  "5": {
    "inputs": {
      "width": "{{width}}",
      "height": "{{height}}",
      "batch_size": 1
    },
    "class_type": "EmptyLatentImage"
  }
}
```

### Step 3: Add Metadata

Add a `_meta` object at the root level:

```json
{
  "_meta": {
    "name": "My Workflow",
    "description": "Description for the UI",
    "version": "1.0.0",
    "author": "Your Name"
  },
  // ... rest of workflow
}
```

### Step 4: Save to Workflows Directory

Save the JSON file to your RPBot workflows directory:

```bash
# Default location
~/rpbot/workflows/my-workflow.json
```

### Workflow Variables Reference

| Placeholder | Description | Default |
|-------------|-------------|---------|
| `{{enhanced_prompt}}` | The enhanced prompt from RPBot | Required |
| `{{negative_prompt}}` | Negative prompt | "blurry, low quality, text, watermark" |
| `{{seed}}` | Random seed for reproducibility | Random |
| `{{width}}` | Image width in pixels | 1024 |
| `{{height}}` | Image height in pixels | 1024 |

## RPBot Configuration

Add these settings to your `.env` or environment:

```bash
RPBOT_COMFYUI_BASE_URL=http://localhost:8188
RPBOT_COMFYUI_WORKFLOW=sdxl-turbo
RPBOT_COMFYUI_WORKFLOW_DIR=~/rpbot/workflows
RPBOT_IMAGEN_ENHANCER_MODEL=default
RPBOT_IMAGEN_AUTO_ENHANCE=true
```

## Testing the Integration

### 1. Start Services

```bash
# Terminal 1: Start ComfyUI
cd ~/ComfyUI && source venv/bin/activate && python main.py --listen 0.0.0.0 --port 8188

# Terminal 2: Start RPBot
cd ~/rpbot && uv run uvicorn rpbot.app:app --reload
```

### 2. Check Status

Open RPBot's vanilla UI at `http://localhost:8888/ui`:
- The status bar should show "IMG: ready" when ComfyUI is connected
- If it shows "IMG: offline", check that ComfyUI is running on port 8188

### 3. Generate an Image

1. Select a character
2. Have a conversation to establish context
3. Click the "Generate Image" button in the chat actions
4. Select a generation mode and click "Generate"
5. The image will appear in the chat

## Generation Modes

RPBot builds prompts differently based on the selected mode:

| Mode | Description | Prompt Source |
|------|-------------|---------------|
| `scene` | Environment/setting only | Conversation context |
| `character` | Character appearance | Character card description |
| `user` | User persona appearance | User persona settings |
| `both` | Character + user together | Both character and user descriptions |
| `full` | Complete scene with all elements | All sources combined |
| `custom` | Use prompt as-is | User-provided prompt |

## Prompt Enhancement

Before sending to ComfyUI, prompts are enhanced using the template at `assets/prompts/image-enhancer.txt`.

The enhancer:
1. Preserves core elements (subject, action, state)
2. Adds composition details
3. Describes lighting and atmosphere
4. Specifies material textures
5. Defines color schemes

**Disable enhancement:** Set `RPBOT_IMAGEN_AUTO_ENHANCE=false` to send raw prompts.

## SillyTavern Integration

RPBot can serve as an image generation backend for SillyTavern.

### Configuration in SillyTavern

1. **Open ST Settings** > Extensions > Image Generation
2. **Select Provider:** "Custom Image API"
3. **API URL:** `http://localhost:8888/v1/images`
4. **Enable Image Generation**

### API Endpoint

**Endpoint:** `POST /v1/images/generate`

**Request:**
```json
{
  "prompt": "A beautiful sunset over mountains",
  "mode": "scene",
  "character_name": "Luna",
  "user_name": "User",
  "enhance": true,
  "width": 1024,
  "height": 1024,
  "seed": -1
}
```

**Response:**
```json
{
  "image_base64": "iVBORw0KGgo...",
  "prompt_used": "Enhanced prompt text...",
  "seed": 42,
  "workflow": "sdxl-turbo",
  "width": 1024,
  "height": 1024
}
```

### Generation Modes for SillyTavern

| Mode | ST Trigger | Description |
|------|------------|-------------|
| `scene` | `/imagine scene` | Current conversation setting |
| `character` | `/imagine char` | Character appearance only |
| `user` | `/imagine user` | User persona appearance |
| `both` | `/imagine both` | Character + user together |
| `full` | `/imagine` | Complete scene with all |
| `custom` | `/imagine <prompt>` | Custom prompt |

## Troubleshooting

### "Connection refused" error
- Ensure ComfyUI is running with `--listen 0.0.0.0`
- Check port 8188 is not blocked
- Verify with: `curl http://localhost:8188/system_stats`

### Generation fails silently
- Check ComfyUI console for errors
- Verify workflow JSON is valid
- Ensure checkpoint model is loaded

### Low quality images
- Use more sampling steps (8-20 for non-turbo models)
- Try different checkpoint models
- Enable prompt enhancement
- Use higher resolution

### Memory errors on Apple Silicon
- Close other GPU-intensive applications
- Reduce image resolution
- Use smaller checkpoint models
- Monitor Activity Monitor for memory pressure

### Memory errors on NVIDIA
- Reduce image resolution
- Use smaller checkpoint models
- Enable model offloading: `--lowvram` flag
- Close other GPU applications

## Command-Line Reference

### Starting ComfyUI

```bash
# Basic start
python main.py --listen 0.0.0.0 --port 8188

# With low VRAM mode (NVIDIA)
python main.py --listen 0.0.0.0 --port 8188 --lowvram

# With CPU offloading (NVIDIA)
python main.py --listen 0.0.0.0 --port 8188 --cpu

# Disable preview (faster)
python main.py --listen 0.0.0.0 --port 8188 --disable-previews
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `COMFYUI_MODEL_DIR` | Custom models directory | `./models` |
| `COMFYUI_OUTPUT_DIR` | Custom output directory | `./output` |

### API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/prompt` | POST | Submit workflow for execution |
| `/history/{prompt_id}` | GET | Get generation result |
| `/queue` | GET | Check queue status |
| `/system_stats` | GET | Get system information |
| `/view?filename=X&type=output` | GET | Retrieve generated image |

## Performance Tips

1. **Keep models loaded** — Don't unload between generations
2. **Use turbo models** — SDXL Turbo, Lightning for 4-step generation
3. **Match resolution to model** — SD 1.5 = 512x512, SDXL = 1024x1024
4. **Queue efficiently** — RPBot batches requests when possible
5. **Use appropriate resolution** — 512x512 for previews, higher for final

## Apple Silicon Performance Notes

Apple Silicon Macs with unified memory have excellent performance characteristics:

- **M1/M2/M3 16GB**: Good for SD 1.5, acceptable for SDXL
- **M1/M2/M3 32GB+**: Excellent for SDXL, good for larger models
- **M4 Max 128GB**: Excellent for all models including Flux

MPS (Metal Performance Shaders) acceleration is automatic — no special configuration needed.
