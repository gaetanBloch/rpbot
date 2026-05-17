/**
 * Step definitions for guide-specific E2E tests.
 *
 * These steps test the interactive guide overlay functionality.
 */

import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@playwright/test';
import type { CustomWorld } from '../support/world';

// ─── Guide Loading ──────────────────────────────────────────────────────────

Given('the guide is loaded', async function (this: CustomWorld) {
  await this.page.goto('/guide/');
  await expect(this.page.locator('#scenario-modal')).toBeVisible();
});

Given('I have started the tutorial', async function (this: CustomWorld) {
  await this.page.goto('/guide/');
  await this.page.click('#btn-start-tutorial');
  await expect(this.page.locator('#tutorial-overlay')).toBeVisible();
});

// ─── Scenario Modal ─────────────────────────────────────────────────────────

Then('I should see the scenario selection modal', async function (this: CustomWorld) {
  await expect(this.page.locator('#scenario-modal')).toBeVisible();
});

When('I select scenario {string}', async function (this: CustomWorld, scenarioName: string) {
  const checkbox = this.page.locator(`input[value="${scenarioName}"]`);
  await checkbox.check();
});

When('I deselect scenario {string}', async function (this: CustomWorld, scenarioName: string) {
  const checkbox = this.page.locator(`input[value="${scenarioName}"]`);
  await checkbox.uncheck();
});

When('I click Start Tutorial', async function (this: CustomWorld) {
  await this.page.click('#btn-start-tutorial');
});

When('I click Skip to App', async function (this: CustomWorld) {
  await this.page.click('#btn-skip-all');
});

Then('the modal should be hidden', async function (this: CustomWorld) {
  await expect(this.page.locator('#scenario-modal')).toBeHidden();
});

// ─── Tutorial Overlay ───────────────────────────────────────────────────────

Then('I should see the tutorial overlay', async function (this: CustomWorld) {
  await expect(this.page.locator('#tutorial-overlay')).toBeVisible();
});

Then('I should see the spotlight highlighting an element', async function (this: CustomWorld) {
  await expect(this.page.locator('#spotlight')).toBeVisible();
});

Then('I should see step {int} of {int}', async function (this: CustomWorld, current: number, total: number) {
  await expect(this.page.locator('#tutorial-progress')).toContainText(`Step ${current} of ${total}`);
});

Then('I should see the step title {string}', async function (this: CustomWorld, title: string) {
  await expect(this.page.locator('#tutorial-title')).toContainText(title);
});

When('I click Do It Yourself', async function (this: CustomWorld) {
  await this.page.click('#btn-do-it');
});

When('I click Skip Step', async function (this: CustomWorld) {
  await this.page.click('#btn-skip-step');
});

When('I click Finish Early', async function (this: CustomWorld) {
  await this.page.click('#btn-finish-early');
});

Then('the tutorial overlay should be hidden', async function (this: CustomWorld) {
  await expect(this.page.locator('#tutorial-overlay')).toBeHidden();
});

// ─── Iframe Interaction ─────────────────────────────────────────────────────

Then('the vanilla app should be visible in the iframe', async function (this: CustomWorld) {
  const iframe = this.page.frameLocator('#app-frame');
  await expect(iframe.locator('#character-list')).toBeVisible();
});
