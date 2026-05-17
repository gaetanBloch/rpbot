/**
 * Main guide application controller.
 *
 * Orchestrates the scenario modal, tutorial overlay, and step execution.
 */

import { ScenarioModal } from './scenario-modal';
import { TutorialOverlay } from './tutorial-overlay';
import { allScenarios, getScenarioById } from './scenarios';
import type { Scenario, TutorialStep, TutorialState } from './scenarios/types';

export class GuideApp {
  private modal: ScenarioModal;
  private overlay: TutorialOverlay;
  private state: TutorialState;
  private scenarios: Scenario[] = [];
  private autoAdvanceTimer: ReturnType<typeof setTimeout> | null = null;
  private completionPollTimer: ReturnType<typeof setInterval> | null = null;

  constructor() {
    this.modal = new ScenarioModal();
    this.overlay = new TutorialOverlay();
    this.state = {
      activeScenarios: [],
      currentScenarioIndex: 0,
      currentStepIndex: 0,
      isRunning: false,
      modalVisible: true,
    };

    this.setupCallbacks();
  }

  private setupCallbacks(): void {
    this.modal.setCallbacks({
      onStart: (selectedIds) => this.startTutorial(selectedIds),
      onSkip: () => this.skipToApp(),
    });

    this.overlay.setCallbacks({
      onDoIt: () => this.completeCurrentStep(),
      onSkip: () => this.skipCurrentStep(),
      onFinish: () => this.finishEarly(),
    });
  }

  init(): void {
    // Check localStorage for first-time visit
    const hasSeenTutorial = localStorage.getItem('rpbot-guide-seen');
    if (hasSeenTutorial) {
      // Show modal but don't auto-start
      this.modal.show();
    } else {
      this.modal.show();
    }
  }

  private startTutorial(selectedIds: string[]): void {
    this.scenarios = selectedIds
      .map((id) => getScenarioById(id))
      .filter((s): s is Scenario => s !== undefined);

    if (this.scenarios.length === 0) {
      this.skipToApp();
      return;
    }

    this.state = {
      activeScenarios: selectedIds,
      currentScenarioIndex: 0,
      currentStepIndex: 0,
      isRunning: true,
      modalVisible: false,
    };

    this.modal.hide();
    this.overlay.show();
    this.showCurrentStep();
  }

  private skipToApp(): void {
    this.state.isRunning = false;
    this.state.modalVisible = false;
    this.modal.hide();
    this.overlay.hide();
    localStorage.setItem('rpbot-guide-seen', 'true');
  }

  private showCurrentStep(): void {
    const scenario = this.scenarios[this.state.currentScenarioIndex];
    if (!scenario) {
      this.completeTutorial();
      return;
    }

    const step = scenario.steps[this.state.currentStepIndex];
    if (!step) {
      // Move to next scenario
      this.state.currentScenarioIndex++;
      this.state.currentStepIndex = 0;
      this.showCurrentStep();
      return;
    }

    // Calculate total steps across all selected scenarios
    const totalSteps = this.scenarios.reduce((sum, s) => sum + s.steps.length, 0);
    const currentStepNum =
      this.scenarios
        .slice(0, this.state.currentScenarioIndex)
        .reduce((sum, s) => sum + s.steps.length, 0) +
      this.state.currentStepIndex +
      1;

    this.overlay.updateStep(step, currentStepNum, totalSteps);

    // Clear any existing timers
    this.clearTimers();

    // Set up auto-advance for observe steps
    if (step.autoAdvanceMs) {
      this.autoAdvanceTimer = setTimeout(() => {
        this.advanceToNextStep();
      }, step.autoAdvanceMs);
    }

    // Set up completion polling for interactive steps
    if (step.action !== 'observe') {
      this.startCompletionPolling(step);
    }
  }

  private startCompletionPolling(step: TutorialStep): void {
    this.completionPollTimer = setInterval(() => {
      const doc = this.overlay.getIframeDocument();
      if (doc && step.completionCheck(doc)) {
        this.advanceToNextStep();
      }
    }, 500);
  }

  private clearTimers(): void {
    if (this.autoAdvanceTimer) {
      clearTimeout(this.autoAdvanceTimer);
      this.autoAdvanceTimer = null;
    }
    if (this.completionPollTimer) {
      clearInterval(this.completionPollTimer);
      this.completionPollTimer = null;
    }
  }

  private completeCurrentStep(): void {
    // For select actions, programmatically set the value before advancing
    const scenario = this.scenarios[this.state.currentScenarioIndex];
    const step = scenario?.steps[this.state.currentStepIndex];
    if (step?.action === 'select' && step.selectValue) {
      this.overlay.performSelectAction(step.targetSelector, step.selectValue);
    }
    this.advanceToNextStep();
  }

  private skipCurrentStep(): void {
    this.advanceToNextStep();
  }

  private advanceToNextStep(): void {
    this.clearTimers();
    this.state.currentStepIndex++;

    const scenario = this.scenarios[this.state.currentScenarioIndex];
    if (!scenario || this.state.currentStepIndex >= scenario.steps.length) {
      // Move to next scenario
      this.state.currentScenarioIndex++;
      this.state.currentStepIndex = 0;
    }

    if (this.state.currentScenarioIndex >= this.scenarios.length) {
      this.completeTutorial();
    } else {
      this.showCurrentStep();
    }
  }

  private finishEarly(): void {
    this.clearTimers();
    this.completeTutorial();
  }

  private completeTutorial(): void {
    this.state.isRunning = false;
    this.overlay.hide();
    localStorage.setItem('rpbot-guide-seen', 'true');

    // Show completion message
    console.log('Tutorial completed!');
  }
}
