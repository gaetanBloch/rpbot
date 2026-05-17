# ComfyUI Workflows for RPBot

This directory contains ComfyUI workflow templates used by RPBot for image generation.

## Available Workflows

| Workflow | Model | Description | Steps | Quality |
|----------|-------|-------------|-------|---------|
| `zimage-turbo.json` | SDXL Turbo | Fast SDXL generation with turbo distillation | 4 | Good |

## Workflow Variables

RPBot replaces these placeholders when submitting to ComfyUI:

| Placeholder | Description | Default |
|-------------|-------------|---------|
| `{{enhanced_prompt}}` | The enhanced prompt from RPBot | Required |
| `{{negative_prompt}}` | Negative prompt to avoid unwanted elements | "blurry, low quality, text, watermark" |
| `{{seed}}` | Random seed for reproducibility | Random |
| `{{width}}` | Image width in pixels | 1024 |
| `{{height}}` | Image height in pixels | 1024 |

## Model Downloads

### SDXL Turbo (Default Workflow)

The default `zimage-turbo.json` workflow requires SDXL Turbo:

**Download from:**
- [Hugging Face - SDXL Turbo](https://huggingface.co/stabilityai/sdxl-turbo/blob/main/sd_xl_turbo_1.0_fp16.safetensors)

**Installation:**
1. Download `sd_xl_turbo_1.0_fp16.safetensors`
2. Rename to `sdxl_turbo.safetensors`
3. Place in `ComfyUI/models/checkpoints/`

### Alternative Models

You can modify workflows to use other models:

| Model | Resolution | Steps | Download |
|-------|-----------|-------|----------|
| SDXL Lightning | 1024x1024 | 4 | [ByteDance/SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning) |
| SD 1.5 | 512x512 | 20 | [runwayml/stable-diffusion-v1-5](https://huggingface.co/runwayml/stable-diffusion-v1-5) |
| Flux.1 | 1024x1024 | 20 | [black-forest-labs/FLUX.1-schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) |

## Creating Custom Workflows

1. **Design in ComfyUI** — Use the visual editor to create your workflow
2. **Export API Format** — Click "Save" > "Save (API Format)"
3. **Add Placeholders** — Replace the positive prompt text with `{{enhanced_prompt}}`
4. **Add Metadata** — Include `_meta` object with name and description
5. **Save Here** — Place the JSON file in this directory

### Example: Adding Metadata

```json
{
  "_meta": {
    "name": "My Custom Workflow",
    "description": "Description shown in RPBot UI",
    "version": "1.0.0",
    "author": "Your Name",
    "notes": "Any setup requirements"
  },
  // ... rest of workflow nodes
}
```

### Required Placeholders

At minimum, your workflow must have a node with `{{enhanced_prompt}}` as the text input:

```json
{
  "positive_prompt_node": {
    "inputs": {
      "text": "{{enhanced_prompt}}"
    },
    "class_type": "CLIPTextEncode"
  }
}
```

## Troubleshooting

### "Missing checkpoint" error
Ensure the checkpoint file specified in the workflow exists in ComfyUI's models directory.

### "Invalid workflow" error
Verify the JSON is valid and all node IDs are properly linked. Use a JSON validator.

### Generation hangs
Check ComfyUI console for errors. Common issues:
- Insufficient VRAM/memory
- Missing custom nodes
- Incompatible model versions

### Different results than ComfyUI UI
Ensure you exported using "Save (API Format)" — the regular save format has different structure.

## Performance Notes

- **Turbo models** (4 steps) are ideal for quick previews
- **Standard SDXL** (20-30 steps) provides higher quality
- **Apple Silicon** — MPS acceleration is automatic, no config needed
- **NVIDIA** — CUDA acceleration is automatic with proper PyTorch install
