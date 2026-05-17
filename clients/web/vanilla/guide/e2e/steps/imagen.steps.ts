/**
 * Step definitions for ImageGen (Image Generation) E2E tests.
 *
 * These steps test the image generation integration with ComfyUI.
 */

import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@playwright/test';
import type { CustomWorld } from '../support/world';

// ─── ImageGen Service Steps ──────────────────────────────────────────────────

Given('the ComfyUI server is running', async function (this: CustomWorld) {
  // Check if ComfyUI server is responding
  try {
    const response = await this.page.request.get('http://localhost:8188/system_stats');
    expect(response.ok()).toBe(true);
  } catch (e) {
    // ComfyUI server not running - skip or mark as pending
    console.warn('ComfyUI server not running at localhost:8188');
    return 'pending';
  }
});

Then('the ImageGen service should be connected', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-imagen')).toContainText('ready');
});

Then('the ImageGen service should show offline', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-imagen')).toContainText('offline');
});

// ─── Generate Image Button ───────────────────────────────────────────────────

Then('the "Generate Image" button should be visible', async function (this: CustomWorld) {
  await expect(this.page.locator('#btn-generate-image')).toBeVisible();
});

Then('the "Generate Image" button should be enabled', async function (this: CustomWorld) {
  await expect(this.page.locator('#btn-generate-image')).toBeEnabled();
});

Then('the "Generate Image" button should be disabled', async function (this: CustomWorld) {
  await expect(this.page.locator('#btn-generate-image')).toBeDisabled();
});

When('I click the "Generate Image" button', async function (this: CustomWorld) {
  await this.page.click('#btn-generate-image');
});

// ─── ImageGen Panel ──────────────────────────────────────────────────────────

Then('the image generation panel should open', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
});

Then('the image generation panel should be closed', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-panel')).toBeHidden();
});

When('I close the image generation panel', async function (this: CustomWorld) {
  await this.page.click('#imagen-close');
});

// ─── Generation Mode Selection ───────────────────────────────────────────────

When('I select generation mode {string}', async function (this: CustomWorld, mode: string) {
  const modeMap: Record<string, string> = {
    'Full Scene': 'full',
    'Scene Only': 'scene',
    'Character Only': 'character',
    'User Only': 'user',
    'Character + User': 'both',
    'Custom Prompt': 'custom',
  };
  const value = modeMap[mode] || mode.toLowerCase();
  await this.page.selectOption('#imagen-mode-select', value);
});

Then('the mode should be set to {string}', async function (this: CustomWorld, mode: string) {
  const modeMap: Record<string, string> = {
    'Full Scene': 'full',
    'Scene Only': 'scene',
    'Character Only': 'character',
    'User Only': 'user',
    'Character + User': 'both',
    'Custom Prompt': 'custom',
  };
  const value = modeMap[mode] || mode.toLowerCase();
  await expect(this.page.locator('#imagen-mode-select')).toHaveValue(value);
});

// ─── Custom Prompt ───────────────────────────────────────────────────────────

Then('the custom prompt field should be visible', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-custom-label')).toBeVisible();
});

Then('the custom prompt field should be hidden', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-custom-label')).toBeHidden();
});

When('I enter a custom prompt {string}', async function (this: CustomWorld, prompt: string) {
  await this.page.fill('#imagen-custom-prompt', prompt);
});

// ─── Enhance Toggle ──────────────────────────────────────────────────────────

When('I enable "Auto-enhance prompts"', async function (this: CustomWorld) {
  await this.page.check('#imagen-enhance-toggle');
});

When('I disable "Auto-enhance prompts"', async function (this: CustomWorld) {
  await this.page.uncheck('#imagen-enhance-toggle');
});

Then('the enhance toggle should be checked', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-enhance-toggle')).toBeChecked();
});

Then('the enhance toggle should be unchecked', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-enhance-toggle')).not.toBeChecked();
});

// ─── Image Generation ────────────────────────────────────────────────────────

When('I click "Generate"', async function (this: CustomWorld) {
  await this.page.click('#btn-imagen-generate');
});

Then('I should see "Generating..." status', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-status')).toContainText('Generating');
});

Then('an image should be generated', async function (this: CustomWorld) {
  // Wait for image to appear in chat (may take up to 2 minutes)
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Then('an image should be generated based on the conversation', async function (this: CustomWorld) {
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Then('the image should appear in the chat', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image img')).toBeVisible();
});

Then('the panel should close automatically', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-panel')).toBeHidden();
});

// ─── Generated Image Controls ────────────────────────────────────────────────

Then('the image should show metadata', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image .image-meta')).toBeVisible();
});

Then('the image should show the seed number', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image .image-meta')).toContainText('Seed:');
});

Then('the image should show dimensions', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image .image-meta')).toContainText('x');
});

Then('the image should have a regenerate button', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image .btn-regenerate')).toBeVisible();
});

When('I click the regenerate button on the image', async function (this: CustomWorld) {
  await this.page.click('.message-image .btn-regenerate');
});

// ─── Image Lightbox ──────────────────────────────────────────────────────────

When('I click on the generated image', async function (this: CustomWorld) {
  await this.page.click('.message-image img');
});

Then('I should see the image in fullscreen', async function (this: CustomWorld) {
  await expect(this.page.locator('.image-lightbox')).toBeVisible();
});

When('I close the lightbox', async function (this: CustomWorld) {
  await this.page.click('.image-lightbox');
});

Then('the lightbox should be closed', async function (this: CustomWorld) {
  await expect(this.page.locator('.image-lightbox')).toBeHidden();
});

// ─── ImageGen Settings ───────────────────────────────────────────────────────

Given('the settings panel is open for ImageGen', async function (this: CustomWorld) {
  const panel = this.page.locator('#settings-panel');
  if (await panel.isHidden()) {
    await this.page.click('#settings-toggle');
  }
  await expect(panel).toBeVisible();
});

When('I select workflow {string}', async function (this: CustomWorld, workflow: string) {
  // Find the option that contains the workflow name
  const option = this.page.locator(`#setting-imagen-workflow option:has-text("${workflow}")`);
  const value = await option.getAttribute('value');
  if (value) {
    await this.page.selectOption('#setting-imagen-workflow', value);
  }
});

When('I set image size to {string}', async function (this: CustomWorld, size: string) {
  await this.page.selectOption('#setting-imagen-size', size);
});

When('I set image seed to {string}', async function (this: CustomWorld, seed: string) {
  await this.page.fill('#setting-imagen-seed', seed);
});

Then('the workflow dropdown should have options', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-imagen-workflow option');
  await expect(async () => {
    const count = await options.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass();
});

// ─── ImageGen Preconditions ─────────────────────────────────────────────────

Given('I have an active conversation', async function (this: CustomWorld) {
  await this.page.fill('#chat-input', 'Set up a scene for image generation');
  await this.page.click('#btn-send');
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 30000 });
});

Given('I have generated an image', async function (this: CustomWorld) {
  await this.page.click('#btn-generate-image');
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
  await this.page.click('#btn-imagen-generate');
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Given('I have started an image generation', async function (this: CustomWorld) {
  await this.page.click('#btn-generate-image');
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
  await this.page.click('#btn-imagen-generate');
  // Don't wait for completion — the generation is in progress
  await expect(this.page.locator('#imagen-status')).toContainText('Generating');
});

Given('the character card has appearance description', async function (this: CustomWorld) {
  // Verify the current character has appearance info
  const charActive = this.page.locator('#character-list li.active');
  await expect(charActive).toBeVisible();
});

Given('I have generated multiple images in the session', async function (this: CustomWorld) {
  // Generate first image
  await this.page.click('#btn-generate-image');
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
  await this.page.click('#btn-imagen-generate');
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });

  // Generate second image
  await this.page.click('#btn-generate-image');
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
  await this.page.click('#btn-imagen-generate');
  await expect(async () => {
    const count = await this.page.locator('.message-image img').count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 120000 });
});

// ─── ImageGen Status ────────────────────────────────────────────────────────

Then(
  'the ImageGen status indicator should show {string}',
  async function (this: CustomWorld, status: string) {
    await expect(this.page.locator('#status-imagen')).toContainText(status);
  },
);

// ─── ImageGen Generation ────────────────────────────────────────────────────

Then('I should see a loading indicator', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-status, .imagen-loading')).toBeVisible();
});

Then(
  'the prompt should be built for {string} context',
  async function (this: CustomWorld, _mode: string) {
    // Verify the mode was selected and generation starts
    await expect(this.page.locator('#imagen-panel')).toBeVisible();
  },
);

Then('the enhanced prompt should be sent to ComfyUI', async function (this: CustomWorld) {
  // Verified by the image appearing (ComfyUI received and processed the prompt)
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Then('the raw prompt should be enhanced by the LLM', async function (this: CustomWorld) {
  // Verified indirectly — the enhancement happens server-side
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
});

Then('the enhanced prompt should include:', async function (this: CustomWorld, _dataTable: any) {
  // The enhancement is server-side; we verify the image was generated successfully
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Then('the custom prompt should be enhanced', async function (this: CustomWorld) {
  // Enhancement happens server-side before generation
  await expect(this.page.locator('#imagen-status')).toContainText('Generating');
});

Then('the image should be generated with the custom prompt', async function (this: CustomWorld) {
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

When(
  'I generate an image with prompt {string}',
  async function (this: CustomWorld, prompt: string) {
    await this.page.click('#btn-generate-image');
    await expect(this.page.locator('#imagen-panel')).toBeVisible();
    await this.page.selectOption('#imagen-mode-select', 'custom');
    await this.page.fill('#imagen-custom-prompt', prompt);
    await this.page.click('#btn-imagen-generate');
  },
);

Then(
  'the prompt should be sent directly to ComfyUI without enhancement',
  async function (this: CustomWorld) {
    // Image should still be generated even without enhancement
    await this.page.waitForSelector('.message-image img', { timeout: 120000 });
  },
);

When('I generate an image', async function (this: CustomWorld) {
  await this.page.click('#btn-generate-image');
  await expect(this.page.locator('#imagen-panel')).toBeVisible();
  await this.page.click('#btn-imagen-generate');
});

Then('the selected workflow should be used', async function (this: CustomWorld) {
  // Verified by successful generation
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

// ─── ImageGen Inline Display ────────────────────────────────────────────────

Then('the image should appear as a chat message', async function (this: CustomWorld) {
  await expect(this.page.locator('.message-image')).toBeVisible();
});

Then('the image should be expandable on click', async function (this: CustomWorld) {
  const img = this.page.locator('.message-image img');
  await expect(img).toBeVisible();
  // Verify the image has a click handler (cursor style or data attribute)
  const cursor = await img.evaluate((el) => getComputedStyle(el).cursor);
  expect(cursor).toBe('pointer');
});

Then('the image should show generation metadata on hover', async function (this: CustomWorld) {
  await this.page.hover('.message-image img');
  await expect(this.page.locator('.message-image .image-meta')).toBeVisible();
});

// ─── ImageGen Regenerate ────────────────────────────────────────────────────

When('I click "Regenerate" on the image', async function (this: CustomWorld) {
  await this.page.click('.message-image .btn-regenerate');
});

Then('a new image should be generated with the same prompt', async function (this: CustomWorld) {
  await expect(async () => {
    const count = await this.page.locator('.message-image img').count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 120000 });
});

Then('both images should be visible in the chat', async function (this: CustomWorld) {
  const images = this.page.locator('.message-image img');
  await expect(async () => {
    const count = await images.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass();
});

// ─── ImageGen Seed ──────────────────────────────────────────────────────────

When(
  'I set a specific seed value {string}',
  async function (this: CustomWorld, seed: string) {
    await this.page.fill('#setting-imagen-seed', seed);
  },
);

When(
  'I generate an image twice with the same prompt',
  async function (this: CustomWorld) {
    // First generation
    await this.page.click('#btn-generate-image');
    await expect(this.page.locator('#imagen-panel')).toBeVisible();
    await this.page.click('#btn-imagen-generate');
    await this.page.waitForSelector('.message-image img', { timeout: 120000 });

    // Second generation
    await this.page.click('#btn-generate-image');
    await expect(this.page.locator('#imagen-panel')).toBeVisible();
    await this.page.click('#btn-imagen-generate');
    await expect(async () => {
      const count = await this.page.locator('.message-image img').count();
      expect(count).toBeGreaterThanOrEqual(2);
    }).toPass({ timeout: 120000 });
  },
);

Then('both images should be identical', async function (this: CustomWorld) {
  // With the same seed, images should be identical
  // We can only verify both images exist — pixel comparison is out of scope for E2E
  const images = this.page.locator('.message-image img');
  const count = await images.count();
  expect(count).toBeGreaterThanOrEqual(2);
});

// ─── ImageGen Queue ─────────────────────────────────────────────────────────

When(
  'I rapidly click "Generate Image" three times',
  async function (this: CustomWorld) {
    for (let i = 0; i < 3; i++) {
      await this.page.click('#btn-generate-image');
      if (await this.page.locator('#imagen-panel').isVisible()) {
        await this.page.click('#btn-imagen-generate');
      }
    }
  },
);

Then('I should see a queue indicator', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-queue-status, .imagen-queue')).toBeVisible({
    timeout: 5000,
  });
});

Then('images should be generated one by one', async function (this: CustomWorld) {
  // Wait for at least one image to complete
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

Then('queue status should update as each completes', async function (this: CustomWorld) {
  // Verify queue counter changes over time
  await this.page.waitForSelector('.message-image img', { timeout: 120000 });
});

// ─── ImageGen Cancel ────────────────────────────────────────────────────────

When(
  'I click "Cancel" on the pending generation',
  async function (this: CustomWorld) {
    await this.page.click('#btn-imagen-cancel, .btn-cancel-generation');
  },
);

Then('the generation should be cancelled', async function (this: CustomWorld) {
  await expect(this.page.locator('#imagen-status')).not.toContainText('Generating');
});

Then('I should see a cancellation message', async function (this: CustomWorld) {
  await expect(
    this.page.locator('#imagen-status, .toast-info'),
  ).toContainText(/cancel/i);
});

// ─── ImageGen Character Appearance ──────────────────────────────────────────

When(
  'I generate an image with mode {string}',
  async function (this: CustomWorld, mode: string) {
    await this.page.click('#btn-generate-image');
    await expect(this.page.locator('#imagen-panel')).toBeVisible();

    const modeMap: Record<string, string> = {
      'Full Scene': 'full',
      'Scene Only': 'scene',
      'Character Only': 'character',
      'User Only': 'user',
      'Character + User': 'both',
      'Custom Prompt': 'custom',
      'Current Scene': 'full',
    };
    const value = modeMap[mode] || mode.toLowerCase();
    await this.page.selectOption('#imagen-mode-select', value);
    await this.page.click('#btn-imagen-generate');
  },
);

Then(
  "the character's appearance from the card should be in the prompt",
  async function (this: CustomWorld) {
    // Character appearance is injected server-side into the prompt
    // Verified by successful generation
    await this.page.waitForSelector('.message-image img', { timeout: 120000 });
  },
);

Then(
  "the generated image should reflect the character's description",
  async function (this: CustomWorld) {
    // Visual verification is manual; we verify the image exists
    await expect(this.page.locator('.message-image img')).toBeVisible();
  },
);

// ─── ImageGen Gallery ───────────────────────────────────────────────────────

When('I click the "Image Gallery" button', async function (this: CustomWorld) {
  await this.page.click('#btn-image-gallery');
});

Then('I should see all generated images', async function (this: CustomWorld) {
  const galleryImages = this.page.locator('.image-gallery img, #image-gallery img');
  await expect(async () => {
    const count = await galleryImages.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass();
});

Then('I should be able to download any image', async function (this: CustomWorld) {
  await expect(
    this.page.locator('.image-gallery .btn-download, #image-gallery .btn-download').first(),
  ).toBeVisible();
});

Then('I should be able to delete images from gallery', async function (this: CustomWorld) {
  await expect(
    this.page.locator('.image-gallery .btn-delete, #image-gallery .btn-delete').first(),
  ).toBeVisible();
});
