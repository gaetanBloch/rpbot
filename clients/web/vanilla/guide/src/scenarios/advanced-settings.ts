import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'open-settings',
    title: 'Open Settings Panel',
    description:
      'Click the "Settings" button in the sidebar to reveal the advanced settings panel.',
    targetSelector: '#settings-toggle',
    action: 'click',
    completionCheck: (doc) => {
      const panel = doc.querySelector('#settings-panel');
      return panel !== null && !panel.classList.contains('hidden');
    },
  },
  {
    id: 'adjust-temperature',
    title: 'Adjust Temperature',
    description:
      'The temperature slider controls response creativity. Higher values (0.8-1.0) produce more varied responses, lower values (0.3-0.5) are more focused.',
    targetSelector: '#setting-temp',
    action: 'observe',
    completionCheck: () => true,
    autoAdvanceMs: 3000,
  },
  {
    id: 'set-temperature',
    title: 'Try Changing Temperature',
    description: 'Drag the temperature slider to a different value and see the change reflected.',
    targetSelector: '#setting-temp',
    action: 'click',
    completionCheck: (doc) => {
      const slider = doc.querySelector('#setting-temp') as HTMLInputElement | null;
      return slider !== null && slider.value !== '0.7';
    },
  },
  {
    id: 'view-lore',
    title: 'Lorebook Settings',
    description:
      'Scroll down to see the Lore section. Lorebooks add world-building context to your conversations.',
    targetSelector: '#lore-checks',
    action: 'observe',
    completionCheck: (doc) => {
      const loreSection = doc.querySelector('#lore-checks');
      return loreSection !== null;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'view-sysprompt',
    title: 'System Prompts',
    description:
      'System prompts let you customize the AI\'s behavior. You can create, edit, and switch between different prompts.',
    targetSelector: '#sysprompt-fieldset',
    action: 'observe',
    completionCheck: (doc) => {
      const fieldset = doc.querySelector('#sysprompt-fieldset');
      return fieldset !== null;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'close-settings',
    title: 'Close Settings',
    description: 'Click the Settings button again to close the panel.',
    targetSelector: '#settings-toggle',
    action: 'click',
    completionCheck: (doc) => {
      const panel = doc.querySelector('#settings-panel');
      return panel !== null && panel.classList.contains('hidden');
    },
  },
];

export const advancedSettingsScenario: Scenario = {
  id: 'advanced-settings',
  name: 'Advanced Settings',
  description: 'Learn to customize generation settings',
  steps,
};
