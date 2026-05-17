import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'view-characters',
    title: 'View Available Characters',
    description:
      'Look at the sidebar on the left. You\'ll see a list of available characters. Each character has a unique personality and backstory.',
    targetSelector: '#character-list',
    action: 'observe',
    completionCheck: (doc) => {
      const list = doc.querySelector('#character-list');
      return list !== null && list.children.length > 0;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'select-character',
    title: 'Select a Character',
    description:
      'Click on any character in the list to select them. This will load their details and enable the chat.',
    targetSelector: '#character-list li:first-child',
    action: 'click',
    completionCheck: (doc) => {
      const activeChar = doc.querySelector('#character-list li.active');
      return activeChar !== null;
    },
  },
  {
    id: 'see-greeting',
    title: 'Character Greeting',
    description:
      'Notice the character\'s greeting message in the chat area. This is their introduction — they\'re ready to roleplay!',
    targetSelector: '#chat-messages',
    action: 'observe',
    completionCheck: (doc) => {
      const messages = doc.querySelectorAll('#chat-messages .message');
      return messages.length > 0;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'type-message',
    title: 'Type Your Message',
    description:
      'Click the text area at the bottom and type your first message. Try something like "Hello! Nice to meet you."',
    targetSelector: '#chat-input',
    action: 'type',
    typeText: 'Hello! Nice to meet you.',
    completionCheck: (doc) => {
      const input = doc.querySelector('#chat-input') as HTMLTextAreaElement | null;
      return input !== null && input.value.trim().length > 0;
    },
  },
  {
    id: 'send-message',
    title: 'Send Your Message',
    description:
      'Click the "Send" button or press Enter to send your message. Watch as the character responds!',
    targetSelector: '#btn-send',
    action: 'click',
    completionCheck: (doc) => {
      // Check for user message bubble
      const userMessages = doc.querySelectorAll('#chat-messages .message.user');
      return userMessages.length > 0;
    },
  },
  {
    id: 'see-response',
    title: 'Character Response',
    description:
      'The character is typing their response. In a moment, you\'ll see their reply appear in the chat.',
    targetSelector: '#chat-messages .message.assistant:last-child',
    action: 'observe',
    completionCheck: (doc) => {
      // Check for at least one assistant message (beyond greeting)
      const assistantMessages = doc.querySelectorAll('#chat-messages .message.assistant');
      return assistantMessages.length > 1;
    },
    autoAdvanceMs: 5000,
  },
];

export const gettingStartedScenario: Scenario = {
  id: 'getting-started',
  name: 'Getting Started',
  description: 'Learn to select a character and send your first message',
  steps,
};
