import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'notice-session',
    title: 'Session Created',
    description:
      'Look at the status bar at the bottom. You\'ll see a session ID — this tracks your conversation history.',
    targetSelector: '#status-session',
    action: 'observe',
    completionCheck: (doc) => {
      const status = doc.querySelector('#status-session');
      return status !== null && status.textContent !== '—';
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'view-sessions',
    title: 'View Sessions List',
    description:
      'In the sidebar, look at the "Sessions" section. Your current session should appear here.',
    targetSelector: '#session-list',
    action: 'observe',
    completionCheck: (doc) => {
      const list = doc.querySelector('#session-list');
      return list !== null && list.children.length > 0;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'send-another',
    title: 'Continue the Conversation',
    description: 'Send another message to add to the conversation history.',
    targetSelector: '#chat-input',
    action: 'type',
    typeText: 'Tell me more about yourself.',
    completionCheck: (doc) => {
      const input = doc.querySelector('#chat-input') as HTMLTextAreaElement | null;
      return input !== null && input.value.trim().length > 0;
    },
  },
  {
    id: 'send-message-2',
    title: 'Send Message',
    description: 'Click Send to continue building the conversation.',
    targetSelector: '#btn-send',
    action: 'click',
    completionCheck: (doc) => {
      const userMessages = doc.querySelectorAll('#chat-messages .message.user');
      return userMessages.length >= 2;
    },
  },
  {
    id: 'new-chat',
    title: 'Start a New Chat',
    description:
      'Click "New Chat" to start a fresh conversation with the same character. Your session will be preserved.',
    targetSelector: '#btn-new-chat',
    action: 'click',
    completionCheck: (doc) => {
      // Check that messages were cleared (only greeting remains)
      const messages = doc.querySelectorAll('#chat-messages .message');
      return messages.length <= 1;
    },
  },
  {
    id: 'session-preserved',
    title: 'Session Still Available',
    description:
      'Notice that your previous session is still in the sessions list. You can click it to restore the conversation.',
    targetSelector: '#session-list li:first-child',
    action: 'observe',
    completionCheck: (doc) => {
      const sessions = doc.querySelectorAll('#session-list li');
      return sessions.length > 0;
    },
    autoAdvanceMs: 3000,
  },
];

export const sessionManagementScenario: Scenario = {
  id: 'session-management',
  name: 'Session Management',
  description: 'Learn to manage conversation sessions',
  steps,
};
