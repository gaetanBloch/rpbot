/**
 * Tutorial overlay controller — manages the spotlight and instruction panel.
 */

import type { TutorialStep } from './scenarios/types';

export class TutorialOverlay {
  private overlay: HTMLElement;
  private spotlight: HTMLElement;
  private panel: HTMLElement;
  private titleEl: HTMLElement;
  private descEl: HTMLElement;
  private progressEl: HTMLElement;
  private btnDoIt: HTMLButtonElement;
  private btnSkip: HTMLButtonElement;
  private btnFinish: HTMLButtonElement;
  private iframe: HTMLIFrameElement;

  private onDoIt: (() => void) | null = null;
  private onSkip: (() => void) | null = null;
  private onFinish: (() => void) | null = null;

  constructor() {
    this.overlay = document.getElementById('tutorial-overlay')!;
    this.spotlight = document.getElementById('spotlight')!;
    this.panel = document.getElementById('tutorial-panel')!;
    this.titleEl = document.getElementById('tutorial-title')!;
    this.descEl = document.getElementById('tutorial-description')!;
    this.progressEl = document.getElementById('tutorial-progress')!;
    this.btnDoIt = document.getElementById('btn-do-it') as HTMLButtonElement;
    this.btnSkip = document.getElementById('btn-skip-step') as HTMLButtonElement;
    this.btnFinish = document.getElementById('btn-finish-early') as HTMLButtonElement;
    this.iframe = document.getElementById('app-frame') as HTMLIFrameElement;

    this.setupEventListeners();
  }

  private setupEventListeners(): void {
    this.btnDoIt.addEventListener('click', () => this.onDoIt?.());
    this.btnSkip.addEventListener('click', () => this.onSkip?.());
    this.btnFinish.addEventListener('click', () => this.onFinish?.());
  }

  show(): void {
    this.overlay.classList.remove('hidden');
  }

  hide(): void {
    this.overlay.classList.add('hidden');
  }

  setCallbacks(callbacks: {
    onDoIt: () => void;
    onSkip: () => void;
    onFinish: () => void;
  }): void {
    this.onDoIt = callbacks.onDoIt;
    this.onSkip = callbacks.onSkip;
    this.onFinish = callbacks.onFinish;
  }

  updateStep(step: TutorialStep, stepNum: number, totalSteps: number): void {
    this.titleEl.textContent = step.title;
    this.descEl.textContent = step.description;
    this.progressEl.textContent = `Step ${stepNum} of ${totalSteps}`;

    // Update button text based on action type
    if (step.action === 'observe') {
      this.btnDoIt.textContent = 'Continue';
    } else if (step.action === 'select') {
      this.btnDoIt.textContent = 'Select It';
    } else {
      this.btnDoIt.textContent = 'Do It Yourself';
    }

    // Position spotlight over target element
    this.positionSpotlight(step.targetSelector);
  }

  private positionSpotlight(selector: string): void {
    try {
      const iframeDoc = this.iframe.contentDocument;
      if (!iframeDoc) return;

      const target = iframeDoc.querySelector(selector);
      if (!target) {
        // Hide spotlight if target not found
        this.spotlight.style.display = 'none';
        return;
      }

      const iframeRect = this.iframe.getBoundingClientRect();
      const targetRect = target.getBoundingClientRect();

      // Calculate position relative to the guide viewport
      const padding = 8;
      this.spotlight.style.display = 'block';
      this.spotlight.style.left = `${iframeRect.left + targetRect.left - padding}px`;
      this.spotlight.style.top = `${iframeRect.top + targetRect.top - padding}px`;
      this.spotlight.style.width = `${targetRect.width + padding * 2}px`;
      this.spotlight.style.height = `${targetRect.height + padding * 2}px`;
    } catch (e) {
      // Cross-origin issues — hide spotlight
      this.spotlight.style.display = 'none';
    }
  }

  /** Programmatically select a value on a <select> element in the iframe */
  performSelectAction(selector: string, value: string): boolean {
    try {
      const doc = this.iframe.contentDocument;
      if (!doc) return false;
      const select = doc.querySelector(selector) as HTMLSelectElement | null;
      if (!select) return false;
      select.value = value;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      return true;
    } catch {
      return false;
    }
  }

  /** Get the iframe's document for step completion checks */
  getIframeDocument(): Document | null {
    try {
      return this.iframe.contentDocument;
    } catch {
      return null;
    }
  }
}
