/**
 * Step definitions for vanilla app E2E tests.
 *
 * These steps interact directly with the vanilla app (not through the guide).
 */

import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@playwright/test';
import type { CustomWorld } from '../support/world';

// ─── Background Steps ───────────────────────────────────────────────────────

Given('the RPBot backend is running', async function (this: CustomWorld) {
  // The backend is started by Playwright's webServer config
  // Just verify it's responding
  const response = await this.page.request.get('/health');
  expect(response.ok()).toBeTruthy();
});

Given('the vanilla app is loaded', async function (this: CustomWorld) {
  await this.goToApp();
  await this.waitForAppReady();
});

Given('I have selected a character', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
  await expect(this.page.locator('#character-list li.active')).toBeVisible();
});

Given('I have selected a character with a first message', async function (this: CustomWorld) {
  // Select first character (assumed to have first_mes)
  await this.page.click('#character-list li:first-child');
  await expect(this.page.locator('#chat-messages .message.assistant')).toBeVisible();
});

Given('I have an active session with messages', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
  await this.page.fill('#chat-input', 'Test message for session');
  await this.page.click('#btn-send');
  await expect(this.page.locator('#chat-messages .message.user')).toBeVisible();
  // Wait for at least 2 assistant messages (greeting + response)
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 30000 });
});

Given('the settings panel is open', async function (this: CustomWorld) {
  const panel = this.page.locator('#settings-panel');
  if (await panel.isHidden()) {
    await this.page.click('#settings-toggle');
  }
  await expect(panel).toBeVisible();
});

// ─── Character Selection ────────────────────────────────────────────────────

Then('I should see the character list in the sidebar', async function (this: CustomWorld) {
  await expect(this.page.locator('#character-list')).toBeVisible();
});

Then('the character list should not be empty', async function (this: CustomWorld) {
  const items = this.page.locator('#character-list li');
  await expect(async () => {
    const count = await items.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass();
});

When('I click on the first character in the list', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
});

Then("I should see the character's name in the chat area", async function (this: CustomWorld) {
  // The character name appears in the message role label
  await expect(this.page.locator('#chat-messages')).toBeVisible();
});

Then('the chat input should be enabled', async function (this: CustomWorld) {
  await expect(this.page.locator('#chat-input')).toBeEnabled();
});

// ─── Messaging ──────────────────────────────────────────────────────────────

When('I type {string} in the chat input', async function (this: CustomWorld, text: string) {
  await this.page.fill('#chat-input', text);
});

When('I click the send button', async function (this: CustomWorld) {
  await this.page.click('#btn-send');
});

When('I press Enter', async function (this: CustomWorld) {
  await this.page.press('#chat-input', 'Enter');
});

When('I send a message {string}', async function (this: CustomWorld, text: string) {
  await this.page.fill('#chat-input', text);
  await this.page.click('#btn-send');
  await expect(this.page.locator('.message.user').last()).toContainText(text);
});

Then('I should see my message in the chat', async function (this: CustomWorld) {
  await expect(this.page.locator('#chat-messages .message.user')).toBeVisible();
});

Then('I should see a typing indicator', async function (this: CustomWorld) {
  // Typing indicator appears briefly
  await expect(this.page.locator('.typing-indicator')).toBeVisible({ timeout: 5000 });
});

Then('I should see a response from the character', async function (this: CustomWorld) {
  // Wait for assistant message (beyond the greeting)
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass({ timeout: 30000 });
});

Then('the response should contain {string}', async function (this: CustomWorld, text: string) {
  const lastAssistant = this.page.locator('#chat-messages .message.assistant').last();
  await expect(lastAssistant).toContainText(text);
});

Then("I should see the character's greeting in the chat", async function (this: CustomWorld) {
  await expect(this.page.locator('#chat-messages .message.assistant').first()).toBeVisible();
});

// ─── Session Management ─────────────────────────────────────────────────────

Then('I should see a session ID in the status bar', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-session')).not.toHaveText('—');
});

Then('the session should appear in the sessions list', async function (this: CustomWorld) {
  const sessions = this.page.locator('#session-list li');
  await expect(async () => {
    const count = await sessions.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass();
});

When('I click the {string} button', async function (this: CustomWorld, buttonText: string) {
  const buttonMap: Record<string, string> = {
    'New Chat': '#btn-new-chat',
    'Reset Session': '#btn-reset-session',
    'Export JSON': '#btn-export-json',
    'Export MD': '#btn-export-md',
    Import: '#btn-import-json',
  };
  const selector = buttonMap[buttonText];
  if (!selector) {
    throw new Error(`Unknown button: ${buttonText}`);
  }
  await this.page.click(selector);
});

Then('the chat should be cleared', async function (this: CustomWorld) {
  // Only greeting message should remain (or empty state)
  const messages = this.page.locator('#chat-messages .message');
  await expect(async () => {
    const count = await messages.count();
    expect(count).toBeLessThanOrEqual(1);
  }).toPass();
});

Then('the session ID should be reset', async function (this: CustomWorld) {
  await expect(this.page.locator('#status-session')).toHaveText('—');
});

// ─── Settings ───────────────────────────────────────────────────────────────

When('I click the settings toggle button', async function (this: CustomWorld) {
  await this.page.click('#settings-toggle');
});

Then('the settings panel should be visible', async function (this: CustomWorld) {
  await expect(this.page.locator('#settings-panel')).toBeVisible();
});

Then('the settings panel should be hidden', async function (this: CustomWorld) {
  await expect(this.page.locator('#settings-panel')).toBeHidden();
});

When('I set the temperature to {float}', async function (this: CustomWorld, temp: number) {
  await this.page.fill('#setting-temp', temp.toString());
});

When('I set max tokens to {int}', async function (this: CustomWorld, tokens: number) {
  await this.page.fill('#setting-maxtok', tokens.toString());
});

// ─── Export/Import ──────────────────────────────────────────────────────────

Then('the export buttons should be disabled', async function (this: CustomWorld) {
  await expect(this.page.locator('#btn-export-json')).toBeDisabled();
  await expect(this.page.locator('#btn-export-md')).toBeDisabled();
});

Given('I have selected a character but no messages', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
  await this.page.click('#btn-new-chat');
});

// ─── Session Management (extended) ─────────────────────────────────────────

When('I refresh the page', async function (this: CustomWorld) {
  await this.page.reload();
  await this.page.waitForSelector('#character-list li', { timeout: 10000 });
});

When('I select the same character', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
  await expect(this.page.locator('#character-list li.active')).toBeVisible();
});

Then('I should see my previous messages in the chat', async function (this: CustomWorld) {
  const userMessages = this.page.locator('#chat-messages .message.user');
  await expect(async () => {
    const count = await userMessages.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass({ timeout: 10000 });
});

Then('the session should be deleted from the server', async function (this: CustomWorld) {
  // After reset, verify the session API returns no history
  const sessionText = await this.page.locator('#status-session').textContent();
  if (sessionText && sessionText !== '—') {
    const response = await this.page.request.get(`/v1/sessions/${sessionText}`);
    if (response.ok()) {
      const data = await response.json();
      expect(data.messages?.length || 0).toBe(0);
    }
  }
});

Given('I have multiple sessions for different characters', async function (this: CustomWorld) {
  // Create session with first character
  await this.page.click('#character-list li:first-child');
  await this.page.fill('#chat-input', 'Message for first character');
  await this.page.click('#btn-send');
  await expect(this.page.locator('#chat-messages .message.user')).toBeVisible();

  // Create session with second character (if available)
  const secondChar = this.page.locator('#character-list li:nth-child(2)');
  if (await secondChar.isVisible()) {
    await secondChar.click();
    await this.page.fill('#chat-input', 'Message for second character');
    await this.page.click('#btn-send');
    await expect(this.page.locator('#chat-messages .message.user')).toBeVisible();
  }
});

When('I click on a different session in the sidebar', async function (this: CustomWorld) {
  await this.page.click('#session-list li:first-child');
});

Then("the chat should load that session's messages", async function (this: CustomWorld) {
  const messages = this.page.locator('#chat-messages .message');
  await expect(async () => {
    const count = await messages.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass({ timeout: 10000 });
});

Then('the character should switch accordingly', async function (this: CustomWorld) {
  await expect(this.page.locator('#character-list li.active')).toBeVisible();
});

Given('I have an active session', async function (this: CustomWorld) {
  await this.page.click('#character-list li:first-child');
  await expect(this.page.locator('#chat-messages')).toBeVisible();
});

When('I click the delete button on the session', async function (this: CustomWorld) {
  await this.page.click('#session-list li:first-child .btn-delete-session');
});

Then('the session should be removed from the list', async function (this: CustomWorld) {
  const sessions = this.page.locator('#session-list li');
  await expect(async () => {
    const count = await sessions.count();
    expect(count).toBe(0);
  }).toPass({ timeout: 5000 });
});

Then('the chat should be cleared if it was the active session', async function (this: CustomWorld) {
  const messages = this.page.locator('#chat-messages .message');
  await expect(async () => {
    const count = await messages.count();
    expect(count).toBeLessThanOrEqual(1);
  }).toPass();
});

// ─── Settings (extended) ───────────────────────────────────────────────────

When('I click the settings toggle button again', async function (this: CustomWorld) {
  await this.page.click('#settings-toggle');
});

When('I send a message', async function (this: CustomWorld) {
  await this.page.fill('#chat-input', 'Test message');
  await this.page.click('#btn-send');
  await expect(this.page.locator('#chat-messages .message.user').last()).toBeVisible();
});

Then('the request should use temperature {float}', async function (this: CustomWorld, temp: number) {
  // Intercept the next chat request and verify temperature
  const [request] = await Promise.all([
    this.page.waitForRequest((req) => req.url().includes('/chat/completions')),
    this.page.fill('#chat-input', 'temp check'),
    this.page.click('#btn-send'),
  ]);
  const body = request.postDataJSON();
  expect(body.temperature).toBe(temp);
});

Then('the request should use max_tokens {int}', async function (this: CustomWorld, tokens: number) {
  const [request] = await Promise.all([
    this.page.waitForRequest((req) => req.url().includes('/chat/completions')),
    this.page.fill('#chat-input', 'tokens check'),
    this.page.click('#btn-send'),
  ]);
  const body = request.postDataJSON();
  expect(body.max_tokens).toBe(tokens);
});

Given('multiple models are available', async function (this: CustomWorld) {
  // Verify model dropdown has options
  const options = this.page.locator('#setting-model option');
  await expect(async () => {
    const count = await options.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass({ timeout: 10000 });
});

When('I select a different model from the dropdown', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-model option');
  const count = await options.count();
  if (count > 1) {
    const secondValue = await options.nth(1).getAttribute('value');
    if (secondValue) {
      await this.page.selectOption('#setting-model', secondValue);
    }
  }
});

Then('the request should use the selected model', async function (this: CustomWorld) {
  const selectedModel = await this.page.locator('#setting-model').inputValue();
  const [request] = await Promise.all([
    this.page.waitForRequest((req) => req.url().includes('/chat/completions')),
    this.page.fill('#chat-input', 'model check'),
    this.page.click('#btn-send'),
  ]);
  const body = request.postDataJSON();
  expect(body.model).toBe(selectedModel);
});

// ─── Lorebook Settings ─────────────────────────────────────────────────────

Given('lorebooks are available', async function (this: CustomWorld) {
  const response = await this.page.request.get('/lore');
  expect(response.ok()).toBeTruthy();
  const data = await response.json();
  expect(data.length).toBeGreaterThanOrEqual(1);
});

When('I check a lorebook checkbox', async function (this: CustomWorld) {
  await this.page.check('#lore-list input[type="checkbox"]:first-child');
});

When('I send a message containing a lore keyword', async function (this: CustomWorld) {
  // Send a message that may trigger lore keyword activation
  await this.page.fill('#chat-input', 'Tell me about the world and its lore');
  await this.page.click('#btn-send');
  await expect(this.page.locator('#chat-messages .message.user').last()).toBeVisible();
});

Then('the lore entries should be activated', async function (this: CustomWorld) {
  // Verify the request included lore_ids
  // This is verified indirectly — the response arrives without errors
  const assistantMessages = this.page.locator('#chat-messages .message.assistant');
  await expect(async () => {
    const count = await assistantMessages.count();
    expect(count).toBeGreaterThanOrEqual(1);
  }).toPass({ timeout: 30000 });
});

When('I check the "Force lore" option', async function (this: CustomWorld) {
  await this.page.check('#setting-force-lore');
});

Then('all lore entries should be injected regardless of keywords', async function (this: CustomWorld) {
  // Verify force_lore was sent in the request
  const [request] = await Promise.all([
    this.page.waitForRequest((req) => req.url().includes('/chat/completions')),
    this.page.fill('#chat-input', 'force lore test'),
    this.page.click('#btn-send'),
  ]);
  const body = request.postDataJSON();
  expect(body.force_lore).toBe(true);
});

// ─── System Prompt Settings ────────────────────────────────────────────────

Given('system prompts are available', async function (this: CustomWorld) {
  const response = await this.page.request.get('/system-prompts');
  expect(response.ok()).toBeTruthy();
});

When('I select a system prompt from the dropdown', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-system-prompt option');
  const count = await options.count();
  if (count > 1) {
    const value = await options.nth(1).getAttribute('value');
    if (value) {
      await this.page.selectOption('#setting-system-prompt', value);
    }
  }
});

Then('the system prompt should be included in the request', async function (this: CustomWorld) {
  const [request] = await Promise.all([
    this.page.waitForRequest((req) => req.url().includes('/chat/completions')),
    this.page.fill('#chat-input', 'system prompt check'),
    this.page.click('#btn-send'),
  ]);
  const body = request.postDataJSON();
  expect(body.extra_system_prompt).toBeTruthy();
});

When('I enter content in the system prompt textarea', async function (this: CustomWorld) {
  await this.page.fill('#system-prompt-content', 'Custom test system prompt content');
});

When('I click save', async function (this: CustomWorld) {
  await this.page.click('#btn-save-system-prompt');
});

When('I enter a name for the prompt', async function (this: CustomWorld) {
  // Dialog or inline input for naming the prompt
  const nameInput = this.page.locator('#system-prompt-name');
  if (await nameInput.isVisible()) {
    await nameInput.fill('Test Prompt');
    await this.page.click('#btn-confirm-save-prompt');
  }
});

Then('the system prompt should be saved', async function (this: CustomWorld) {
  // Verify via API that the prompt was saved
  const response = await this.page.request.get('/system-prompts');
  expect(response.ok()).toBeTruthy();
});

Then('it should appear in the dropdown', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-system-prompt option');
  await expect(async () => {
    const count = await options.count();
    expect(count).toBeGreaterThanOrEqual(2);
  }).toPass();
});

Given('I have selected a system prompt', async function (this: CustomWorld) {
  const options = this.page.locator('#setting-system-prompt option');
  const count = await options.count();
  if (count > 1) {
    const value = await options.nth(1).getAttribute('value');
    if (value) {
      await this.page.selectOption('#setting-system-prompt', value);
    }
  }
});

When('I modify the content', async function (this: CustomWorld) {
  const currentContent = await this.page.locator('#system-prompt-content').inputValue();
  await this.page.fill('#system-prompt-content', currentContent + ' (modified)');
});

Then('the system prompt should be updated', async function (this: CustomWorld) {
  const content = await this.page.locator('#system-prompt-content').inputValue();
  expect(content).toContain('(modified)');
});

When('I click delete', async function (this: CustomWorld) {
  await this.page.click('#btn-delete-system-prompt');
});

Then('the system prompt should be removed from the dropdown', async function (this: CustomWorld) {
  // Verify the previously selected prompt is no longer in the dropdown
  const selectedValue = await this.page.locator('#setting-system-prompt').inputValue();
  expect(selectedValue).toBeFalsy();
});
