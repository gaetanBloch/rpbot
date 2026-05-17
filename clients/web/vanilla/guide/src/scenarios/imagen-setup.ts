import type { Scenario, TutorialStep } from './types';

const steps: TutorialStep[] = [
  {
    id: 'imagen-status',
    title: 'ComfyUI Service Status',
    description:
      'Look at the status bar. You should see an ImageGen indicator showing ComfyUI is connected.',
    targetSelector: '#status-imagen',
    action: 'observe',
    completionCheck: (doc) => {
      const status = doc.querySelector('#status-imagen');
      return status !== null && status.textContent?.includes('ready');
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'have-conversation',
    title: 'Start a Conversation',
    description:
      'Image generation works best with conversation context. Send a message to set the scene.',
    targetSelector: '#chat-input',
    action: 'type',
    typeText: 'Describe the beautiful garden we are standing in.',
    completionCheck: (doc) => {
      const input = doc.querySelector('#chat-input') as HTMLTextAreaElement | null;
      return input !== null && input.value.trim().length > 0;
    },
  },
  {
    id: 'send-for-context',
    title: 'Send Message',
    description: 'Click Send to build the scene context for image generation.',
    targetSelector: '#btn-send',
    action: 'click',
    completionCheck: (doc) => {
      const assistantMessages = doc.querySelectorAll('#chat-messages .message.assistant');
      return assistantMessages.length >= 2;
    },
  },
  {
    id: 'find-imagen-button',
    title: 'Find Generate Image Button',
    description:
      'Look for the "Generate Image" button in the chat actions area. This opens the image generation panel.',
    targetSelector: '#btn-generate-image',
    action: 'observe',
    completionCheck: (doc) => {
      const btn = doc.querySelector('#btn-generate-image');
      return btn !== null;
    },
    autoAdvanceMs: 2000,
  },
  {
    id: 'open-imagen-panel',
    title: 'Open Image Generation',
    description: 'Click "Generate Image" to open the generation options.',
    targetSelector: '#btn-generate-image',
    action: 'click',
    completionCheck: (doc) => {
      const panel = doc.querySelector('#imagen-panel');
      return panel !== null && !panel.classList.contains('hidden');
    },
  },
  {
    id: 'generation-modes',
    title: 'Generation Modes',
    description:
      'Notice the different generation modes. Each mode focuses on different aspects of your scene.',
    targetSelector: '#imagen-mode-select',
    action: 'observe',
    completionCheck: (doc) => {
      const select = doc.querySelector('#imagen-mode-select');
      return select !== null;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'explain-modes',
    title: 'Understanding Modes',
    description: `
      Generation modes determine what's included in the image:
      • Scene Only — Just the environment/setting
      • Character Only — The character's appearance
      • User Only — Your persona's appearance
      • Character + User — Both people together
      • Full Scene — Everything combined
    `,
    targetSelector: '#imagen-mode-select',
    action: 'observe',
    completionCheck: () => true,
    autoAdvanceMs: 5000,
  },
  {
    id: 'select-scene-mode',
    title: 'Select Full Scene Mode',
    description: 'Select "Full Scene" to generate a complete image of your current roleplay moment.',
    targetSelector: '#imagen-mode-select',
    action: 'select',
    selectValue: 'full',
    completionCheck: (doc) => {
      const select = doc.querySelector('#imagen-mode-select') as HTMLSelectElement | null;
      return select !== null && select.value === 'full';
    },
  },
  {
    id: 'prompt-enhancement',
    title: 'Prompt Enhancement',
    description:
      'RPBot automatically enhances your prompt for better results. The LLM adds composition, lighting, and detail descriptions.',
    targetSelector: '#imagen-enhance-toggle',
    action: 'observe',
    completionCheck: (doc) => {
      const toggle = doc.querySelector('#imagen-enhance-toggle');
      return toggle !== null;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'generate-image',
    title: 'Generate the Image',
    description:
      'Click "Generate" to send the enhanced prompt to ComfyUI. This may take a moment depending on your GPU.',
    targetSelector: '#btn-imagen-generate',
    action: 'click',
    completionCheck: (doc) => {
      // Check for loading indicator or generated image
      const loading = doc.querySelector('#imagen-loading');
      const image = doc.querySelector('#chat-messages .message-image');
      return loading !== null || image !== null;
    },
  },
  {
    id: 'view-result',
    title: 'View Generated Image',
    description:
      'The generated image appears in the chat! Click on it to expand and view full size.',
    targetSelector: '#chat-messages .message-image',
    action: 'observe',
    completionCheck: (doc) => {
      const image = doc.querySelector('#chat-messages .message-image');
      return image !== null;
    },
    autoAdvanceMs: 5000,
  },
  {
    id: 'regenerate-option',
    title: 'Regenerate with Same Prompt',
    description:
      'Don\'t like the result? Hover over the image and click "Regenerate" to try again with the same prompt.',
    targetSelector: '.message-image .btn-regenerate',
    action: 'observe',
    completionCheck: (doc) => {
      const btn = doc.querySelector('.message-image .btn-regenerate');
      return btn !== null;
    },
    autoAdvanceMs: 3000,
  },
  {
    id: 'custom-prompt',
    title: 'Custom Prompts',
    description:
      'You can also type a custom prompt instead of using the conversation context. Try describing exactly what you want to see!',
    targetSelector: '#imagen-custom-prompt',
    action: 'observe',
    completionCheck: (doc) => {
      const input = doc.querySelector('#imagen-custom-prompt');
      return input !== null;
    },
    autoAdvanceMs: 3000,
  },
];

export const imagenSetupScenario: Scenario = {
  id: 'imagen-setup',
  name: 'Image Generation',
  description: 'Learn to generate images with ComfyUI',
  steps,
};
