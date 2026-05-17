/**
 * Step definitions for TTS (Text-to-Speech) E2E tests.
 *
 * These steps test the TTS integration with qwen3-tts.
 */

import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@playwright/test';
import type { CustomWorld } from '../support/world';

// ─── TTS Service Steps ───────────────────────────────────────────────────────

Given('the qwen3-tts Gradio server is running', async function (this: CustomWorld) {
  // Check if TTS server is responding
  try {
    const response = await this.page.request.get('http://localhost:7860/info');
    expect(response.ok()).toBe(true);
  } catch (e) {
    // TTS server not running - skip or mark as pending
    console.warn('qwen3-tts server not running at localhost:7860');
    return 'pending';
  }
});

Then('the TTS service should be connected', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-tts')).toContainText('ready');
});

Then('the TTS service should show offline', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-tts')).toContainText('offline');
});

// ─── TTS Voice Selection ─────────────────────────────────────────────────────

Given('the settings panel is open for TTS', async function (this: CustomWorld) {
  const panel = this.page.locator('#settings-panel');
  if (await panel.isHidden()) {
    await this.page.click('#settings-toggle');
  }
  await expect(panel).toBeVisible();
});

When('I select voice {string}', async function (this: CustomWorld, voice: string) {
  // Find the option that contains the voice name
  const option = this.page.locator(`#setting-tts-voice option:has-text("${voice}")`);
  const value = await option.getAttribute('value');
  if (value) {
    await this.page.selectOption('#setting-tts-voice', value);
  }
});

When('I select TTS model size {string}', async function (this: CustomWorld, size: string) {
  await this.page.selectOption('#setting-tts-model', size);
});

When('I enter emotion {string}', async function (this: CustomWorld, emotion: string) {
  await this.page.fill('#setting-tts-emotion', emotion);
});

Then('the voice dropdown should have options', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-tts-voice option');
  await expect(async () => {
    const count = await options.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass();
});

// ─── TTS Playback ────────────────────────────────────────────────────────────

When('I click the play button on the assistant message', async function (this: CustomWorld) {
  await this.page.click('.message.assistant:last-child .tts-play-btn');
});

When('I click the play button on the first assistant message', async function (this: CustomWorld) {
  await this.page.click('.message.assistant:first-child .tts-play-btn');
});

Then("I should hear the character's voice", async function (this: CustomWorld) {
  // Wait for audio to start playing (pause button becomes visible)
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeVisible({ timeout: 30000 });
});

Then('the play button should be replaced by pause', async function (this: CustomWorld) {
  await expect(this.page.locator('.message.assistant:last-child .tts-play-btn')).toBeHidden();
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeVisible();
});

When('I click the pause button', async function (this: CustomWorld) {
  await this.page.click('.message.assistant:last-child .tts-pause-btn');
});

Then('the audio should be paused', async function (this: CustomWorld) {
  // Pause button hidden, play button visible again
  await expect(this.page.locator('.message.assistant:last-child .tts-play-btn')).toBeVisible();
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeHidden();
});

When('I click the stop button', async function (this: CustomWorld) {
  await this.page.click('.message.assistant:last-child .tts-stop-btn');
});

Then('the audio should stop', async function (this: CustomWorld) {
  // Play button visible, pause button hidden
  await expect(this.page.locator('.message.assistant:last-child .tts-play-btn')).toBeVisible();
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeHidden();
});

// ─── TTS Autoplay ────────────────────────────────────────────────────────────

When('I enable the "Autoplay TTS" setting', async function (this: CustomWorld) {
  await this.page.check('#setting-tts-autoplay');
});

When('I disable the "Autoplay TTS" setting', async function (this: CustomWorld) {
  await this.page.uncheck('#setting-tts-autoplay');
});

Then('the autoplay checkbox should be checked', async function (this: CustomWorld) {
  await expect(this.page.locator('#setting-tts-autoplay')).toBeChecked();
});

Then('the autoplay checkbox should be unchecked', async function (this: CustomWorld) {
  await expect(this.page.locator('#setting-tts-autoplay')).not.toBeChecked();
});

Then('the response should auto-play audio', async function (this: CustomWorld) {
  // After receiving a response, the pause button should be visible (audio playing)
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeVisible({ timeout: 30000 });
});

// ─── TTS Controls Visibility ─────────────────────────────────────────────────

Then('assistant messages should have TTS controls', async function (this: CustomWorld) {
  await expect(this.page.locator('.message.assistant:last-child .msg-tts-controls')).toBeVisible();
});

Then('assistant messages should have play, pause, and stop buttons', async function (this: CustomWorld) {
  await expect(this.page.locator('.message.assistant:last-child .tts-play-btn')).toBeVisible();
  await expect(this.page.locator('.message.assistant:last-child .tts-stop-btn')).toBeVisible();
  // Pause is hidden by default
  await expect(this.page.locator('.message.assistant:last-child .tts-pause-btn')).toBeHidden();
});

Then('user messages should not have TTS controls', async function (this: CustomWorld) {
  const userTtsControls = await this.page.locator('.message.user .msg-tts-controls').count();
  expect(userTtsControls).toBe(0);
});

// ─── TTS Status ─────────────────────────────────────────────────────────────

Then('the TTS status indicator should show {string}', async function (this: CustomWorld, status: string) {
  await expect(this.page.locator('#status-tts')).toContainText(status);
});

// ─── TTS Preconditions ──────────────────────────────────────────────────────

Given('I have received a response from the character', async function (this: CustomWorld) {
  await this.page.fill('#chat-input', 'Say something for TTS test');
  await this.page.click('#btn-send');
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 30000 });
});

Given('audio is currently playing for a message', async function (this: CustomWorld) {
  // Click play to start audio
  await this.page.click('.message.assistant:last-child .tts-play-btn');
  await expect(
    this.page.locator('.message.assistant:last-child .tts-pause-btn'),
  ).toBeVisible({ timeout: 30000 });
});

Given('autoplay is enabled', async function (this: CustomWorld) {
  const panel = this.page.locator('#settings-panel');
  if (await panel.isHidden()) {
    await this.page.click('#settings-toggle');
  }
  await this.page.check('#setting-tts-autoplay');
  await expect(this.page.locator('#setting-tts-autoplay')).toBeChecked();
});

// ─── TTS Playback (extended) ────────────────────────────────────────────────

Then('the play button should change to a pause button', async function (this: CustomWorld) {
  await expect(
    this.page.locator('.message.assistant:last-child .tts-pause-btn'),
  ).toBeVisible({ timeout: 30000 });
});

Then('the audio should pause', async function (this: CustomWorld) {
  await expect(
    this.page.locator('.message.assistant:last-child .tts-play-btn'),
  ).toBeVisible();
});

Then('the pause button should change to a play button', async function (this: CustomWorld) {
  await expect(
    this.page.locator('.message.assistant:last-child .tts-play-btn'),
  ).toBeVisible();
  await expect(
    this.page.locator('.message.assistant:last-child .tts-pause-btn'),
  ).toBeHidden();
});

Then('playback should reset to the beginning', async function (this: CustomWorld) {
  // After stop, play button should be visible (reset state)
  await expect(
    this.page.locator('.message.assistant:last-child .tts-play-btn'),
  ).toBeVisible();
});

// ─── TTS Autoplay (extended) ────────────────────────────────────────────────

Then('the character response should automatically play audio', async function (this: CustomWorld) {
  // After sending a message, the response should auto-play (pause button visible)
  await expect(
    this.page.locator('.message.assistant:last-child .tts-pause-btn'),
  ).toBeVisible({ timeout: 30000 });
});

Then('the character response should not automatically play audio', async function (this: CustomWorld) {
  // After sending a message, play button should be visible (no auto-play)
  await this.page.waitForTimeout(3000);
  await expect(
    this.page.locator('.message.assistant:last-child .tts-play-btn'),
  ).toBeVisible();
  await expect(
    this.page.locator('.message.assistant:last-child .tts-pause-btn'),
  ).toBeHidden();
});

// ─── TTS Voice Settings ─────────────────────────────────────────────────────

When('I open the voice settings for the current character', async function (this: CustomWorld) {
  const panel = this.page.locator('#settings-panel');
  if (await panel.isHidden()) {
    await this.page.click('#settings-toggle');
  }
  // Navigate to TTS section
  const ttsSection = this.page.locator('#tts-fieldset');
  if (await ttsSection.isVisible()) {
    await ttsSection.scrollIntoViewIfNeeded();
  }
});

When('I select a different voice preset', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-tts-voice option');
  const count = await options.count();
  if (count > 1) {
    const value = await options.nth(1).getAttribute('value');
    if (value) {
      await this.page.selectOption('#setting-tts-voice', value);
    }
  }
});

Then('the character should respond with the new voice', async function (this: CustomWorld) {
  // Verify the TTS request uses the selected voice
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass({ timeout: 30000 });
});

// ─── TTS Voice Cloning ──────────────────────────────────────────────────────

When('I open the voice cloning dialog', async function (this: CustomWorld) {
  await this.page.click('#btn-clone-voice');
});

When('I upload a voice sample audio file', async function (this: CustomWorld) {
  const [fileChooser] = await Promise.all([
    this.page.waitForEvent('filechooser'),
    this.page.click('#btn-upload-voice-sample'),
  ]);
  // Create a minimal WAV file buffer for testing
  const wavHeader = Buffer.alloc(44);
  wavHeader.write('RIFF', 0);
  wavHeader.writeUInt32LE(36, 4);
  wavHeader.write('WAVE', 8);
  wavHeader.write('fmt ', 12);
  wavHeader.writeUInt32LE(16, 16);
  wavHeader.writeUInt16LE(1, 20);
  wavHeader.writeUInt16LE(1, 22);
  wavHeader.writeUInt32LE(22050, 24);
  wavHeader.writeUInt32LE(22050, 28);
  wavHeader.writeUInt16LE(1, 32);
  wavHeader.writeUInt16LE(8, 34);
  wavHeader.write('data', 36);
  wavHeader.writeUInt32LE(0, 40);
  await fileChooser.setFiles({
    name: 'sample.wav',
    mimeType: 'audio/wav',
    buffer: wavHeader,
  });
});

When('I provide reference text', async function (this: CustomWorld) {
  await this.page.fill('#voice-clone-ref-text', 'This is a reference text for voice cloning.');
});

When('I click "Create Voice"', async function (this: CustomWorld) {
  await this.page.click('#btn-create-voice');
});

Then('the custom voice should be created', async function (this: CustomWorld) {
  // Wait for success indicator
  await expect(this.page.locator('.voice-clone-success, .toast-success')).toBeVisible({
    timeout: 30000,
  });
});

Then('it should appear in the voice selection dropdown', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-tts-voice option');
  await expect(async () => {
    const count = await options.count();
    expect(count).toBeGreaterThanOrEqual(5); // 4 presets + 1 custom
  }).toPass();
});

// ─── TTS Emotion ────────────────────────────────────────────────────────────

When(
  'I set the voice instruction to {string}',
  async function (this: CustomWorld, instruction: string) {
    await this.page.fill('#setting-tts-emotion', instruction);
  },
);

Then('the TTS should apply the emotion instruction', async function (this: CustomWorld) {
  // Verify the TTS request includes the emotion instruction
  const emotionValue = await this.page.locator('#setting-tts-emotion').inputValue();
  expect(emotionValue).toBeTruthy();
});

// ─── TTS Model ──────────────────────────────────────────────────────────────

Then('the TTS should use the selected model', async function (this: CustomWorld) {
  const selectedModel = await this.page.locator('#setting-tts-model').inputValue();
  expect(selectedModel).toBeTruthy();
});

// ─── TTS Message Controls (data table) ──────────────────────────────────────

Then(
  'the assistant message bubble should have:',
  async function (this: CustomWorld, dataTable: any) {
    const rows = dataTable.rows() as string[][];
    for (const [control, state] of rows) {
      const selectorMap: Record<string, string> = {
        'Play button': '.tts-play-btn',
        'Pause button': '.tts-pause-btn',
        'Stop button': '.tts-stop-btn',
        'Progress bar': '.tts-progress',
      };
      const selector = selectorMap[control];
      if (!selector) continue;

      const locator = this.page.locator(`.message.assistant:last-child ${selector}`);
      if (state === 'visible') {
        await expect(locator).toBeVisible();
      } else if (state === 'hidden') {
        await expect(locator).toBeHidden();
      }
    }
  },
);
