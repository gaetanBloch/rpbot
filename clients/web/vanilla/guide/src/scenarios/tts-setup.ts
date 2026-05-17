import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'tts-status',
    title: 'TTS Service Status',
    description:
      'Look at the status bar. You should see a TTS indicator showing the qwen3-tts service is connected and ready.',
    targetSelector: '#status-tts',
    action: 'observe',
    completionCheck: (doc) => {
      const status = doc.querySelector('#status-tts');
      return status !== null && status.textContent?.includes('ready');
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'send-message-for-tts',
    title: 'Get a Character Response',
    description:
      'Send a message to the character so we can demonstrate the TTS controls on their response.',
    targetSelector: '#chat-input',
    action: 'type',
    typeText: 'Tell me about your favorite memory.',
    completionCheck: (doc) => {
      const input = doc.querySelector('#chat-input') as HTMLTextAreaElement | null;
      return input !== null && input.value.trim().length > 0;
    },
  },
  {
    id: 'send-for-tts',
    title: 'Send Message',
    description: 'Click Send to get a response.',
    targetSelector: '#btn-send',
    action: 'click',
    completionCheck: (doc) => {
      const userMessages = doc.querySelectorAll('#chat-messages .message.user');
      return userMessages.length > 0;
    },
  },
  {
    id: 'wait-response',
    title: 'Wait for Response',
    description:
      'Wait for the character to respond. Notice the TTS controls that appear on the message bubble.',
    targetSelector: '#chat-messages .message.assistant:last-child',
    action: 'observe',
    completionCheck: (doc) => {
      const assistantBubbles = doc.querySelectorAll('#chat-messages .message.assistant');
      return assistantBubbles.length >= 2;
    },
    autoAdvanceMs: 5000,
  },
  {
    id: 'find-play-button',
    title: 'Find the Play Button',
    description:
      'Look at the assistant message bubble. You\'ll see a play button (▶) that lets you hear the character\'s voice.',
    targetSelector: '.message.assistant .tts-play-btn',
    action: 'observe',
    completionCheck: (doc) => {
      const playBtn = doc.querySelector('.message.assistant .tts-play-btn');
      return playBtn !== null;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'play-tts',
    title: 'Play the Response',
    description:
      'Click the play button to hear the character speak! The button will change to pause while playing.',
    targetSelector: '.message.assistant:last-child .tts-play-btn',
    action: 'click',
    completionCheck: (doc) => {
      // Check if pause button is now visible (indicating playback started)
      const pauseBtn = doc.querySelector('.message.assistant .tts-pause-btn:not(.hidden)');
      return pauseBtn !== null;
    },
  },
  {
    id: 'pause-tts',
    title: 'Pause Playback',
    description: 'Click the pause button to pause the audio. You can resume by clicking play again.',
    targetSelector: '.message.assistant:last-child .tts-pause-btn',
    action: 'click',
    completionCheck: (doc) => {
      // Check if play button is visible again
      const playBtn = doc.querySelector('.message.assistant .tts-play-btn:not(.hidden)');
      return playBtn !== null;
    },
  },
  {
    id: 'stop-tts',
    title: 'Stop Playback',
    description: 'Click the stop button (■) to completely stop and reset playback.',
    targetSelector: '.message.assistant:last-child .tts-stop-btn',
    action: 'click',
    completionCheck: () => true,
  },
  {
    id: 'open-settings-tts',
    title: 'TTS Settings',
    description: 'Open the settings panel to configure TTS options like autoplay and voice selection.',
    targetSelector: '#settings-toggle',
    action: 'click',
    completionCheck: (doc) => {
      const panel = doc.querySelector('#settings-panel');
      return panel !== null && !panel.classList.contains('hidden');
    },
  },
  {
    id: 'autoplay-setting',
    title: 'Enable Autoplay',
    description:
      'Check the "Autoplay TTS" option to automatically play character responses. Great for hands-free listening!',
    targetSelector: '#setting-tts-autoplay',
    action: 'observe',
    completionCheck: (doc) => {
      const checkbox = doc.querySelector('#setting-tts-autoplay');
      return checkbox !== null;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'voice-select',
    title: 'Voice Selection',
    description:
      'Use the voice dropdown to choose different voices for the character. Each character can have a unique voice!',
    targetSelector: '#setting-tts-voice',
    action: 'observe',
    completionCheck: (doc) => {
      const voiceSelect = doc.querySelector('#setting-tts-voice');
      return voiceSelect !== null;
    },
    autoAdvanceMs: 3000,
  },
];

export const ttsSetupScenario: Scenario = {
  id: 'tts-setup',
  name: 'Voice & TTS',
  description: 'Learn to use text-to-speech for immersive audio',
  steps,
};
