import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'ensure-messages',
    title: 'Have a Conversation First',
    description:
      'Make sure you have at least one message exchange. The export buttons are disabled when there\'s no conversation.',
    targetSelector: '#chat-messages',
    action: 'observe',
    completionCheck: (doc) => {
      const messages = doc.querySelectorAll('#chat-messages .message');
      return messages.length >= 2;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'locate-export',
    title: 'Find Export Buttons',
    description:
      'Look at the action buttons above the chat input. You\'ll see "Export JSON" and "Export MD" buttons.',
    targetSelector: '#btn-export-json',
    action: 'observe',
    completionCheck: (doc) => {
      const btn = doc.querySelector('#btn-export-json');
      return btn !== null;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'export-json',
    title: 'Export as JSON',
    description:
      'Click "Export JSON" to download your conversation. This format preserves all data including settings and metadata.',
    targetSelector: '#btn-export-json',
    action: 'click',
    completionCheck: () => true, // Can't easily detect download, just advance
  },
  {
    id: 'export-md',
    title: 'Export as Markdown',
    description:
      'Click "Export MD" to download a readable Markdown version. This is great for sharing or archiving.',
    targetSelector: '#btn-export-md',
    action: 'click',
    completionCheck: () => true,
  },
  {
    id: 'locate-import',
    title: 'Find Import Button',
    description:
      'The "Import" button lets you load a previously exported conversation. Click it to open the file picker.',
    targetSelector: '#btn-import-json',
    action: 'observe',
    completionCheck: (doc) => {
      const btn = doc.querySelector('#btn-import-json');
      return btn !== null;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'single-message-export',
    title: 'Export Single Message',
    description:
      'Hover over any message to reveal the export button (↓). Click it to export just that message with its metadata.',
    targetSelector: '.message .msg-edit-btn:nth-child(2)',
    action: 'observe',
    completionCheck: (doc) => {
      const btn = doc.querySelector('.message .msg-edit-btn');
      return btn !== null;
    },
    autoAdvanceMs: 3000,
  },
];

export const exportImportScenario: Scenario = {
  id: 'export-import',
  name: 'Export & Import',
  description: 'Learn to save and load conversations',
  steps,
};
