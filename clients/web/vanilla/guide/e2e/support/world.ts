/**
 * Playwright-BDD World — shared test context.
 *
 * The World object is created fresh for each scenario and provides
 * access to the Playwright page and common utilities.
 */

import { setWorldConstructor, World, IWorldOptions } from '@cucumber/cucumber';
import { Page, BrowserContext, Browser } from '@playwright/test';

export interface CustomWorld extends World {
  page: Page;
  context: BrowserContext;
  browser: Browser;

  /** Navigate to the vanilla app */
  goToApp(): Promise<void>;

  /** Wait for the app to be fully loaded */
  waitForAppReady(): Promise<void>;

  /** Get the iframe document (for guide tests) */
  getIframeDocument(): Promise<Document | null>;
}

class RPBotWorld extends World implements CustomWorld {
  page!: Page;
  context!: BrowserContext;
  browser!: Browser;

  constructor(options: IWorldOptions) {
    super(options);
  }

  async goToApp(): Promise<void> {
    await this.page.goto('/ui');
  }

  async waitForAppReady(): Promise<void> {
    // Wait for character list to be populated
    await this.page.waitForSelector('#character-list li', { timeout: 10000 });
  }

  async getIframeDocument(): Promise<Document | null> {
    const frame = this.page.frame({ name: 'app-frame' });
    if (!frame) return null;
    return frame.evaluate(() => document);
  }
}

setWorldConstructor(RPBotWorld);
