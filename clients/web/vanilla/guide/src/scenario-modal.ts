/**
 * Scenario selection modal controller.
 */

export class ScenarioModal {
  private modal: HTMLElement;
  private btnStart: HTMLButtonElement;
  private btnSkip: HTMLButtonElement;
  private checkboxes: NodeListOf<HTMLInputElement>;

  private onStart: ((selectedIds: string[]) => void) | null = null;
  private onSkip: (() => void) | null = null;

  constructor() {
    this.modal = document.getElementById('scenario-modal')!;
    this.btnStart = document.getElementById('btn-start-tutorial') as HTMLButtonElement;
    this.btnSkip = document.getElementById('btn-skip-all') as HTMLButtonElement;
    this.checkboxes = document.querySelectorAll('input[name="scenario"]');

    this.setupEventListeners();
  }

  private setupEventListeners(): void {
    this.btnStart.addEventListener('click', () => {
      const selected = this.getSelectedScenarios();
      if (selected.length > 0) {
        this.onStart?.(selected);
      }
    });

    this.btnSkip.addEventListener('click', () => {
      this.onSkip?.();
    });

    // Update start button state when selection changes
    this.checkboxes.forEach((cb) => {
      cb.addEventListener('change', () => {
        this.updateStartButton();
      });
    });
  }

  private getSelectedScenarios(): string[] {
    const selected: string[] = [];
    this.checkboxes.forEach((cb) => {
      if (cb.checked) {
        selected.push(cb.value);
      }
    });
    return selected;
  }

  private updateStartButton(): void {
    const hasSelection = this.getSelectedScenarios().length > 0;
    this.btnStart.disabled = !hasSelection;
  }

  setCallbacks(callbacks: {
    onStart: (selectedIds: string[]) => void;
    onSkip: () => void;
  }): void {
    this.onStart = callbacks.onStart;
    this.onSkip = callbacks.onSkip;
  }

  show(): void {
    this.modal.classList.remove('hidden');
    this.updateStartButton();
  }

  hide(): void {
    this.modal.classList.add('hidden');
  }
}
