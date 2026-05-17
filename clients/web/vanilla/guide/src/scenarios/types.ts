/**
 * Tutorial scenario and step type definitions.
 */

export interface TutorialStep {
  /** Unique step ID within the scenario */
  id: string;
  /** Step title shown in the tutorial panel */
  title: string;
  /** Detailed description of what to do */
  description: string;
  /** CSS selector for the element to highlight (in the iframe) */
  targetSelector: string;
  /** Action the user should take */
  action: 'click' | 'type' | 'select' | 'observe';
  /** For 'type' actions, the text to enter */
  typeText?: string;
  /** For 'select' actions, the value to select */
  selectValue?: string;
  /** Condition to check if step is complete */
  completionCheck: (iframeDoc: Document) => boolean;
  /** Optional: auto-advance after this many ms (for 'observe' actions) */
  autoAdvanceMs?: number;
}

export interface Scenario {
  /** Unique scenario ID */
  id: string;
  /** Human-readable name */
  name: string;
  /** Brief description */
  description: string;
  /** Ordered list of tutorial steps */
  steps: TutorialStep[];
}

export interface TutorialState {
  /** Currently active scenarios (user selection) */
  activeScenarios: string[];
  /** Current scenario index */
  currentScenarioIndex: number;
  /** Current step index within the scenario */
  currentStepIndex: number;
  /** Whether the tutorial is currently running */
  isRunning: boolean;
  /** Whether the modal is visible */
  modalVisible: boolean;
}
