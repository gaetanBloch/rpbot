/* RPBot — Vanilla Web UI
 * No frameworks, no build step, no external dependencies.
 */

// ─── Browser TTS Voice Presets ───────────────────────────────────────────────

const BROWSER_TTS_PRESETS = {
  man:       { pitch: 0.85, rate: 1.0,  gender: 'male',   label: 'Man' },
  woman:     { pitch: 1.1,  rate: 1.0,  gender: 'female', label: 'Woman' },
  boy:       { pitch: 1.4,  rate: 1.15, gender: 'male',   label: 'Boy' },
  girl:      { pitch: 1.5,  rate: 1.15, gender: 'female', label: 'Girl' },
  old_man:   { pitch: 0.7,  rate: 0.85, gender: 'male',   label: 'Old Man' },
  old_woman: { pitch: 0.95, rate: 0.85, gender: 'female', label: 'Old Woman' },
};

// ─── State ──────────────────────────────────────────────────────────────────

const state = {
  characters: [],       // CharacterSummary[]
  currentCharacter: null, // { id, uuid, name, data, ... }
  originalCharData: null, // snapshot of character data for reset
  characterOverrides: null, // { description, personality, ... } — session-scoped edits
  currentSession: null, // session_id string
  currentModel: '',     // model id
  userName: 'Gaëtan',
  messages: [],         // { role, content }[]
  exchanges: [],        // inspectData[] — one per assistant response (each has swipes[])
  inspectIndex: -1,     // currently inspected exchange index (-1 = closed)
  serverMsgOffset: 0,   // offset between state.messages indices and server session indices
  isStreaming: false,
  userScrolledUp: false,
  settings: {
    temperature: 0.7,
    maxTokens: 0,       // 0 = server default
    topP: null,         // null = not set (server default)
    topK: null,
    minP: null,
    repeatPenalty: null,
    frequencyPenalty: null,
    presencePenalty: null,
    seed: null,
    loreIds: [],
    forceLore: false,
    systemPromptId: null,
    systemPromptContent: '',
  },
  tts: {
    mode: 'browser',           // 'browser' | 'server'
    available: false,           // server TTS available
    serverProvider: '',         // provider name from backend (e.g. 'qwen3-tts', 'kokoro')
    browserAvailable: false,    // Web Speech API detected
    browserVoices: [],          // SpeechSynthesisVoice[]
    browserPreset: 'woman',     // current preset key
    browserRawVoice: '',        // override: specific browser voice name
    voices: [],                 // server voices
    autoplay: false,
    currentAudio: null,         // HTMLAudioElement (server mode)
    currentUtterance: null,     // SpeechSynthesisUtterance (browser mode)
    currentBubble: null,
  },
  imagen: {
    available: false,
    workflows: [],
    generating: false,
  },
  pendingImages: [],  // [{ dataUrl, mimeType }]
};

// ─── DOM refs ───────────────────────────────────────────────────────────────

const $ = (sel) => document.querySelector(sel);
const dom = {
  modelSelect:    $('#model-select'),
  userName:       $('#user-name'),
  characterList:  $('#character-list'),
  sessionList:    $('#session-list'),
  chatMessages:   $('#chat-messages'),
  chatInput:      $('#chat-input'),
  btnSend:        $('#btn-send'),
  btnNewChat:     $('#btn-new-chat'),
  btnResetSession:$('#btn-reset-session'),
  settingsToggle: $('#settings-toggle'),
  settingsPanel:  $('#settings-panel'),
  settingTemp:    $('#setting-temp'),
  settingMaxtok:  $('#setting-maxtok'),
  settingTopp:    $('#setting-topp'),
  settingTopk:    $('#setting-topk'),
  settingMinp:    $('#setting-minp'),
  settingReppen:  $('#setting-reppen'),
  settingFreqpen: $('#setting-freqpen'),
  settingPrespen: $('#setting-prespen'),
  settingSeed:    $('#setting-seed'),
  tempVal:        $('#temp-val'),
  maxtokVal:      $('#maxtok-val'),
  toppVal:        $('#topp-val'),
  topkVal:        $('#topk-val'),
  minpVal:        $('#minp-val'),
  reppenVal:      $('#reppen-val'),
  freqpenVal:     $('#freqpen-val'),
  prespenVal:     $('#prespen-val'),
  seedVal:        $('#seed-val'),
  loreChecks:     $('#lore-checks'),
  forceLore:      $('#setting-force-lore'),
  syspromptSelect:  $('#sysprompt-select'),
  syspromptContent: $('#sysprompt-content'),
  syspromptSave:    $('#sysprompt-save'),
  syspromptDelete:  $('#sysprompt-delete'),
  btnExportJson:    $('#btn-export-json'),
  btnExportMd:      $('#btn-export-md'),
  btnImportJson:    $('#btn-import-json'),
  fileImportJson:   $('#file-import-json'),
  fileImageAttach:  $('#file-image-attach'),
  btnAttachImage:   $('#btn-attach-image'),
  imagePreviewArea: $('#image-preview-area'),
  dropCharacter:    $('#drop-character'),
  fileCharacter:    $('#file-character'),
  dropLore:         $('#drop-lore'),
  fileLore:         $('#file-lore'),
  sidebarToggle:  $('#sidebar-toggle'),
  sidebar:        $('#sidebar'),
  sidebarBackdrop: $('#sidebar-backdrop'),
  rightPanelBackdrop: $('#right-panel-backdrop'),
  btnChatMenu:    $('#btn-chat-menu'),
  chatMenuPopover: $('#chat-menu-popover'),
  btnCharEditor:  $('#btn-char-editor'),
  statusConn:     $('#status-connection'),
  statusModel:    $('#status-model'),
  statusSession:  $('#status-session'),
  rightPanel:     $('#right-panel'),
  charEditor:     $('#char-editor'),
  charEditorTitle: $('#char-editor-title'),
  charEditorReset: $('#char-editor-reset'),
  charEditorClose: $('#char-editor-close'),
  charEditDescription:  $('#char-edit-description'),
  charEditPersonality:  $('#char-edit-personality'),
  charEditScenario:     $('#char-edit-scenario'),
  charEditSystemPrompt: $('#char-edit-system-prompt'),
  charEditFirstMes:     $('#char-edit-first-mes'),
  charEditPostHistory:  $('#char-edit-post-history'),
  charEditMesExample:   $('#char-edit-mes-example'),
  inspectPanel:   $('#inspect-panel'),
  inspectBack:    $('#inspect-back'),
  inspectMeta:    $('#inspect-meta'),
  inspectSysprompt: $('#inspect-sysprompt'),
  inspectLore:    $('#inspect-lore'),
  inspectContext: $('#inspect-context'),
  inspectUserMsg: $('#inspect-user-msg'),
  inspectBotResp: $('#inspect-bot-resp'),
  // Status bar TTS/ImageGen
  statusTts:      $('#status-tts'),
  statusImagen:   $('#status-imagen'),
  // TTS settings
  settingTtsAutoplay: $('#setting-tts-autoplay'),
  settingTtsMode:          $('#setting-tts-mode'),
  ttsBrowserSettings:      $('#tts-browser-settings'),
  ttsServerSettings:       $('#tts-server-settings'),
  settingTtsBrowserPreset: $('#setting-tts-browser-preset'),
  settingTtsBrowserRaw:    $('#setting-tts-browser-raw'),
  ttsAutoplayWarning:      $('#tts-autoplay-warning'),
  settingTtsVoice:    $('#setting-tts-voice'),
  settingTtsModel:    $('#setting-tts-model'),
  settingTtsEmotion:  $('#setting-tts-emotion'),
  // ImageGen settings
  settingImagenEnhance:  $('#setting-imagen-enhance'),
  settingImagenWorkflow: $('#setting-imagen-workflow'),
  settingImagenSeed:     $('#setting-imagen-seed'),
  settingImagenSize:     $('#setting-imagen-size'),
  // ImageGen panel
  btnGenerateImage:   $('#btn-generate-image'),
  imagenPanel:        $('#imagen-panel'),
  imagenClose:        $('#imagen-close'),
  imagenModeSelect:   $('#imagen-mode-select'),
  imagenCustomLabel:  $('#imagen-custom-label'),
  imagenCustomPrompt: $('#imagen-custom-prompt'),
  imagenEnhanceToggle: $('#imagen-enhance-toggle'),
  btnImagenGenerate:  $('#btn-imagen-generate'),
  imagenStatus:       $('#imagen-status'),
};

// ─── API Layer ──────────────────────────────────────────────────────────────

const API_BASE = window.location.origin;

const api = {
  async getHealth() {
    const r = await fetch(`${API_BASE}/health`);
    return r.ok;
  },

  async getDefaults() {
    const r = await fetch(`${API_BASE}/v1/defaults`);
    if (!r.ok) return null;
    return r.json();
  },

  async getModels() {
    const r = await fetch(`${API_BASE}/v1/models`);
    if (!r.ok) throw new Error('Failed to fetch models');
    const data = await r.json();
    return data.data || [];
  },

  async getCharacters() {
    const r = await fetch(`${API_BASE}/characters`);
    if (!r.ok) throw new Error('Failed to fetch characters');
    return r.json();
  },

  async getCharacter(id) {
    const r = await fetch(`${API_BASE}/characters/${encodeURIComponent(id)}`);
    if (!r.ok) throw new Error(`Failed to fetch character ${id}`);
    return r.json();
  },

  async chatStream(charUuid, messages, opts = {}) {
    const body = {
      messages,
      stream: true,
      user_name: state.userName,
    };
    if (state.currentModel) body.model = state.currentModel;
    if (state.settings.temperature !== 0.7) body.temperature = state.settings.temperature;
    if (state.settings.maxTokens > 0) body.max_tokens = state.settings.maxTokens;
    if (state.settings.topP !== null) body.top_p = state.settings.topP;
    if (state.settings.topK !== null) body.top_k = state.settings.topK;
    if (state.settings.minP !== null) body.min_p = state.settings.minP;
    if (state.settings.repeatPenalty !== null) body.repeat_penalty = state.settings.repeatPenalty;
    if (state.settings.frequencyPenalty !== null) body.frequency_penalty = state.settings.frequencyPenalty;
    if (state.settings.presencePenalty !== null) body.presence_penalty = state.settings.presencePenalty;
    if (state.settings.seed !== null) body.seed = state.settings.seed;
    if (state.settings.loreIds.length) body.lore_ids = state.settings.loreIds;
    if (state.settings.forceLore) body.force_lore = true;
    if (state.settings.systemPromptContent) body.extra_system_prompt = state.settings.systemPromptContent;
    if (opts.resetSession) body.reset_session = true;
    if (opts.sessionId) body.session_id = opts.sessionId;
    if (state.characterOverrides) body.character_overrides = state.characterOverrides;

    const r = await fetch(`${API_BASE}/v1/characters/${charUuid}/chat/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const err = await r.text();
      throw new Error(`Chat failed (${r.status}): ${err}`);
    }
    return r;
  },

  async chatNonStream(charUuid, messages, opts = {}) {
    const body = {
      messages,
      stream: false,
      user_name: state.userName,
    };
    if (state.currentModel) body.model = state.currentModel;
    if (state.settings.temperature !== 0.7) body.temperature = state.settings.temperature;
    if (state.settings.maxTokens > 0) body.max_tokens = state.settings.maxTokens;
    if (state.settings.topP !== null) body.top_p = state.settings.topP;
    if (state.settings.topK !== null) body.top_k = state.settings.topK;
    if (state.settings.minP !== null) body.min_p = state.settings.minP;
    if (state.settings.repeatPenalty !== null) body.repeat_penalty = state.settings.repeatPenalty;
    if (state.settings.frequencyPenalty !== null) body.frequency_penalty = state.settings.frequencyPenalty;
    if (state.settings.presencePenalty !== null) body.presence_penalty = state.settings.presencePenalty;
    if (state.settings.seed !== null) body.seed = state.settings.seed;
    if (state.settings.loreIds.length) body.lore_ids = state.settings.loreIds;
    if (state.settings.forceLore) body.force_lore = true;
    if (state.settings.systemPromptContent) body.extra_system_prompt = state.settings.systemPromptContent;
    if (opts.resetSession) body.reset_session = true;
    if (opts.sessionId) body.session_id = opts.sessionId;
    if (state.characterOverrides) body.character_overrides = state.characterOverrides;

    const r = await fetch(`${API_BASE}/v1/characters/${charUuid}/chat/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const err = await r.text();
      throw new Error(`Chat failed (${r.status}): ${err}`);
    }
    return r.json();
  },

  async getSessions(charUuid) {
    let url = `${API_BASE}/v1/sessions`;
    if (charUuid) url += `?character_uuid=${encodeURIComponent(charUuid)}`;
    const r = await fetch(url);
    if (!r.ok) return [];
    return r.json();
  },

  async getSession(id) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(id)}`);
    if (!r.ok) return null;
    return r.json();
  },

  async deleteSession(id) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' });
    return r.ok;
  },

  async createSession(body) {
    const r = await fetch(`${API_BASE}/v1/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  async updateSession(id, fields) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fields),
    });
    if (!r.ok) return null;
    return r.json();
  },

  async truncateSessionMessages(sessionId, count) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(sessionId)}/truncate`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ count }),
    });
    if (!r.ok) return null;
    return r.json();
  },

  async deleteSessionMessage(sessionId, messageIndex) {
    const r = await fetch(
      `${API_BASE}/v1/sessions/${encodeURIComponent(sessionId)}/messages/${messageIndex}`,
      { method: 'DELETE' },
    );
    if (!r.ok) return null;
    return r.json();
  },

  async editSessionMessage(sessionId, messageIndex, content) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(sessionId)}/messages`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message_index: messageIndex, content }),
    });
    if (!r.ok) return null;
    return r.json();
  },

  async getLorebooks() {
    const r = await fetch(`${API_BASE}/lore`);
    if (!r.ok) return [];
    return r.json();
  },

  async uploadCharacter(file) {
    const form = new FormData();
    form.append('file', file);
    const r = await fetch(`${API_BASE}/characters/upload`, { method: 'POST', body: form });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  async uploadLorebook(file) {
    const form = new FormData();
    form.append('file', file);
    const r = await fetch(`${API_BASE}/lore/upload`, { method: 'POST', body: form });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  async getSystemPrompts() {
    const r = await fetch(`${API_BASE}/system-prompts`);
    if (!r.ok) return [];
    return r.json();
  },

  async getSystemPrompt(id) {
    const r = await fetch(`${API_BASE}/system-prompts/${encodeURIComponent(id)}`);
    if (!r.ok) return null;
    return r.json();
  },

  async createSystemPrompt(name, content) {
    const r = await fetch(`${API_BASE}/system-prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, content }),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  async updateSystemPrompt(id, name, content) {
    const r = await fetch(`${API_BASE}/system-prompts/${encodeURIComponent(id)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, content }),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  async deleteSystemPrompt(id) {
    const r = await fetch(`${API_BASE}/system-prompts/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    });
    return r.ok;
  },

  // TTS API
  async getTTSStatus() {
    const r = await fetch(`${API_BASE}/v1/tts/status`);
    if (!r.ok) throw new Error('TTS status check failed');
    return r.json();
  },

  async getTTSVoices() {
    const r = await fetch(`${API_BASE}/v1/tts/voices`);
    if (!r.ok) throw new Error('Failed to fetch TTS voices');
    return r.json();
  },

  async generateTTS(text, voice, emotion, modelSize) {
    const body = { text };
    if (voice) body.voice = voice;
    if (emotion) body.emotion = emotion;
    if (modelSize) body.model_size = modelSize;

    const r = await fetch(`${API_BASE}/v1/tts/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.blob(); // Returns WAV audio
  },

  // ImageGen API
  async getImagenStatus() {
    const r = await fetch(`${API_BASE}/v1/images/status`);
    if (!r.ok) throw new Error('ImageGen status check failed');
    return r.json();
  },

  async getImagenWorkflows() {
    const r = await fetch(`${API_BASE}/v1/images/workflows`);
    if (!r.ok) throw new Error('Failed to fetch workflows');
    return r.json();
  },

  async generateImage(prompt, mode, options = {}) {
    const body = { prompt, mode, ...options };
    const r = await fetch(`${API_BASE}/v1/images/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json(); // Returns { image_base64, prompt_used, seed, ... }
  },
};

// ─── Formatting ─────────────────────────────────────────────────────────────

function resolveMacros(text) {
  if (!text) return text;
  const charName = state.currentCharacter?.data?.name
    || state.currentCharacter?.data?.data?.name || 'Character';
  const userName = state.userName || 'User';
  return text
    .replace(/\{\{char\}\}/gi, charName)
    .replace(/\{\{user\}\}/gi, userName);
}

function contentToText(content) {
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return String(content);
  return content
    .filter(p => p.type === 'text')
    .map(p => p.text)
    .join(' ')
    .trim();
}

function formatMessage(content) {
  if (Array.isArray(content)) {
    // Multimodal content array — render text parts and image parts
    let html = '';
    for (const part of content) {
      if (part.type === 'text') {
        html += formatTextContent(part.text);
      } else if (part.type === 'image_url' && part.image_url) {
        const url = part.image_url.url;
        // Only render data: URIs for safety
        if (url.startsWith('data:image/')) {
          html += `<img class="chat-image" src="${url}" loading="lazy" onclick="openImageLightbox(this.src)">`;
        } else {
          html += '<em>[image]</em>';
        }
      }
    }
    return html;
  }
  return formatTextContent(content);
}

function formatTextContent(text) {
  // Resolve {{char}} / {{user}} macros before display
  let s = resolveMacros(text);
  // Escape HTML
  s = s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  // ![alt](url) — markdown images (before bold/italic to avoid conflicts)
  s = s.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" loading="lazy">');
  // **bold**
  s = s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  // *italic* (RP action text)
  s = s.replace(/\*(.+?)\*/g, '<em>$1</em>');
  return s;
}

function openImageLightbox(src) {
  const lb = document.createElement('div');
  lb.className = 'image-lightbox';
  lb.innerHTML = `<img src="${src}">`;
  lb.addEventListener('click', () => lb.remove());
  document.body.appendChild(lb);
}

// ─── UI Rendering ───────────────────────────────────────────────────────────

function renderCharacterList() {
  dom.characterList.innerHTML = '';
  if (!state.characters.length) {
    dom.characterList.innerHTML = '<li class="empty-hint">No characters found</li>';
    return;
  }
  for (const char of state.characters) {
    const li = document.createElement('li');
    li.dataset.id = char.id;
    if (state.currentCharacter && state.currentCharacter.id === char.id) {
      li.classList.add('active');
    }
    const name = document.createElement('span');
    name.textContent = char.name;
    li.appendChild(name);
    if (char.tags && char.tags.length) {
      const tags = document.createElement('span');
      tags.className = 'char-tags';
      tags.textContent = char.tags.slice(0, 3).join(', ');
      li.appendChild(tags);
    }
    li.addEventListener('click', () => selectCharacter(char));
    dom.characterList.appendChild(li);
  }
}

function renderSessionList(sessions) {
  dom.sessionList.innerHTML = '';
  if (!sessions || !sessions.length) {
    dom.sessionList.innerHTML = '<li class="empty-hint">No sessions</li>';
    return;
  }
  for (const sess of sessions) {
    const li = document.createElement('li');
    li.dataset.id = sess.id;
    if (state.currentSession === sess.id) li.classList.add('active');

    const info = document.createElement('span');
    info.textContent = `${sess.character_id}/${sess.user_name} (${sess.message_count})`;
    li.appendChild(info);

    const del = document.createElement('button');
    del.className = 'session-delete';
    del.textContent = '\u00d7';
    del.title = 'Delete session';
    del.addEventListener('click', async (e) => {
      e.stopPropagation();
      await api.deleteSession(sess.id);
      if (state.currentSession === sess.id) {
        state.currentSession = null;
        state.messages = [];
        renderChatMessages();
        updateStatusBar();
      }
      await refreshSessions();
    });
    li.appendChild(del);

    li.addEventListener('click', () => loadSession(sess.id));
    dom.sessionList.appendChild(li);
  }
}

function renderChatMessages() {
  dom.chatMessages.innerHTML = '';
  if (!state.messages.length && !state.currentCharacter) {
    dom.chatMessages.innerHTML = '<div class="empty-state">Select a character to start chatting</div>';
    return;
  }
  if (!state.messages.length && state.currentCharacter) {
    dom.chatMessages.innerHTML = '<div class="empty-state">Send a message to begin</div>';
    return;
  }
  let exchangeCounter = 0;
  for (let i = 0; i < state.messages.length; i++) {
    const msg = state.messages[i];
    if (msg.role === 'assistant') {
      appendMessageBubble(msg.role, msg.content, exchangeCounter, i);
      exchangeCounter++;
    } else {
      appendMessageBubble(msg.role, msg.content, undefined, i);
    }
  }
  scrollToBottom(true);
}

function appendMessageBubble(role, content, exchangeIdx, msgIdx) {
  const div = document.createElement('div');
  div.className = `message ${role}`;
  if (msgIdx !== undefined) div.dataset.msgIdx = msgIdx;

  const header = document.createElement('div');
  header.className = 'msg-header';

  const roleLabel = document.createElement('span');
  roleLabel.className = 'msg-role';
  if (role === 'user') {
    roleLabel.textContent = state.userName;
  } else if (role === 'assistant' && state.currentCharacter) {
    roleLabel.textContent = state.currentCharacter.name || 'Assistant';
  } else {
    roleLabel.textContent = role;
  }
  header.appendChild(roleLabel);

  // Bubble action buttons
  if (msgIdx !== undefined) {
    const btnGroup = document.createElement('span');
    btnGroup.className = 'msg-btn-group';

    const editBtn = document.createElement('button');
    editBtn.className = 'msg-edit-btn';
    editBtn.title = 'Edit message';
    editBtn.innerHTML = '&#9998;';
    editBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      startEditMessage(div, msgIdx);
    });
    btnGroup.appendChild(editBtn);

    const exportBtn = document.createElement('button');
    exportBtn.className = 'msg-edit-btn';
    exportBtn.title = 'Export message';
    exportBtn.innerHTML = '&#8615;';
    exportBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      exportSingleMessage(msgIdx, exchangeIdx);
    });
    btnGroup.appendChild(exportBtn);

    const copyBtn = document.createElement('button');
    copyBtn.className = 'msg-edit-btn';
    copyBtn.title = 'Copy message';
    copyBtn.innerHTML = '&#128203;'; // 📋
    copyBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const msg = state.messages[msgIdx];
      if (msg) {
        navigator.clipboard.writeText(contentToText(msg.content)).then(() => {
          copyBtn.innerHTML = '&#10003;'; // ✓
          setTimeout(() => { copyBtn.innerHTML = '&#128203;'; }, 1200);
        });
      }
    });
    btnGroup.appendChild(copyBtn);

    const deleteBtn = document.createElement('button');
    deleteBtn.className = 'msg-edit-btn msg-delete-btn';
    deleteBtn.title = 'Delete message';
    deleteBtn.innerHTML = '&#10005;'; // ✕
    deleteBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      deleteMessage(msgIdx, exchangeIdx);
    });
    btnGroup.appendChild(deleteBtn);

    // TTS controls (play/pause/restart) — assistant messages only, when TTS available
    if (role === 'assistant' && isTTSEnabled()) {
      const ttsSep = document.createElement('span');
      ttsSep.className = 'msg-btn-sep';
      btnGroup.appendChild(ttsSep);

      const ttsPlayBtn = document.createElement('button');
      ttsPlayBtn.className = 'msg-edit-btn tts-play-btn';
      ttsPlayBtn.title = 'Play TTS';
      ttsPlayBtn.innerHTML = '&#9654;'; // ▶
      ttsPlayBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const isCurrent = state.tts.currentBubble === div;
        // Check if currently playing this bubble
        if (isCurrent && state.tts.mode === 'browser' && speechSynthesis.speaking && !speechSynthesis.paused) {
          pauseTTS();
        } else if (isCurrent && state.tts.mode === 'browser' && speechSynthesis.paused) {
          resumeTTS();
        } else if (isCurrent && state.tts.currentAudio && !state.tts.currentAudio.paused) {
          pauseTTS();
        } else if (isCurrent && state.tts.currentAudio && state.tts.currentAudio.paused && state.tts.currentAudio.currentTime > 0) {
          resumeTTS();
        } else {
          // Play new
          const msgContent = contentToText(state.messages[msgIdx]?.content || content);
          playTTS(msgContent, div);
        }
      });
      btnGroup.appendChild(ttsPlayBtn);

      const ttsStopBtn = document.createElement('button');
      ttsStopBtn.className = 'msg-edit-btn tts-stop-btn';
      ttsStopBtn.title = 'Stop & restart';
      ttsStopBtn.innerHTML = '&#9632;'; // ■
      ttsStopBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        stopTTS();
      });
      btnGroup.appendChild(ttsStopBtn);
    }

    header.appendChild(btnGroup);
  }

  div.appendChild(header);

  const body = document.createElement('div');
  body.className = 'msg-body';
  body.innerHTML = formatMessage(content);
  div.appendChild(body);

  // Swipe controls for assistant messages (only for exchanges with actual LLM data)
  if (role === 'assistant' && exchangeIdx !== undefined && exchangeIdx >= 0 && state.exchanges[exchangeIdx]) {
    const swipeBar = document.createElement('div');
    swipeBar.className = 'swipe-controls';

    const swipeLeft = document.createElement('button');
    swipeLeft.className = 'swipe-btn swipe-left';
    swipeLeft.title = 'Previous response';
    swipeLeft.innerHTML = '&#9664;'; // ◀
    swipeLeft.addEventListener('click', (e) => {
      e.stopPropagation();
      navigateSwipe(parseInt(div.dataset.exchangeIdx, 10), -1);
    });
    swipeBar.appendChild(swipeLeft);

    const swipeCounter = document.createElement('span');
    swipeCounter.className = 'swipe-counter';
    const ex = state.exchanges[exchangeIdx];
    const total = ex ? (ex.swipes ? ex.swipes.length : 1) : 1;
    const current = ex ? (ex.currentSwipeIndex !== undefined ? ex.currentSwipeIndex + 1 : 1) : 1;
    swipeCounter.textContent = `${current}/${total}`;
    swipeBar.appendChild(swipeCounter);

    const swipeRight = document.createElement('button');
    swipeRight.className = 'swipe-btn swipe-right';
    swipeRight.title = 'Next response / Regenerate';
    swipeRight.innerHTML = '&#9654;'; // ▶
    swipeRight.addEventListener('click', (e) => {
      e.stopPropagation();
      navigateSwipe(parseInt(div.dataset.exchangeIdx, 10), 1);
    });
    swipeBar.appendChild(swipeRight);

    div.appendChild(swipeBar);
  }

  // Assistant bubbles are clickable for inspect
  if (role === 'assistant' && exchangeIdx !== undefined && exchangeIdx >= 0) {
    div.dataset.exchangeIdx = exchangeIdx;
    div.addEventListener('click', () => openInspect(parseInt(div.dataset.exchangeIdx, 10)));
  }

  dom.chatMessages.appendChild(div);
  return div;
}

function startEditMessage(bubbleDiv, msgIdx) {
  const msg = state.messages[msgIdx];
  if (!msg) return;

  // Prevent double-editing
  if (bubbleDiv.classList.contains('editing')) return;
  bubbleDiv.classList.add('editing');

  const body = bubbleDiv.querySelector('.msg-body');
  const originalHtml = body.innerHTML;

  const textContent = contentToText(msg.content);
  const hasImages = Array.isArray(msg.content);

  const textarea = document.createElement('textarea');
  textarea.className = 'msg-edit-textarea';
  textarea.value = textContent;
  textarea.rows = Math.max(3, textContent.split('\n').length);
  if (hasImages) textarea.placeholder = 'Text only — attached images cannot be edited';

  const actions = document.createElement('div');
  actions.className = 'msg-edit-actions';

  const saveBtn = document.createElement('button');
  saveBtn.className = 'msg-edit-save';
  saveBtn.textContent = 'Save';

  const cancelBtn = document.createElement('button');
  cancelBtn.className = 'msg-edit-cancel';
  cancelBtn.textContent = 'Cancel';

  actions.appendChild(saveBtn);
  actions.appendChild(cancelBtn);

  body.innerHTML = '';
  body.appendChild(textarea);
  body.appendChild(actions);
  textarea.focus();

  cancelBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    body.innerHTML = originalHtml;
    bubbleDiv.classList.remove('editing');
  });

  saveBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const newContent = textarea.value;
    state.messages[msgIdx] = { role: msg.role, content: newContent };

    // Update server-side session — adjust index for client-only first_mes
    if (state.currentSession) {
      const serverIdx = msgIdx - state.serverMsgOffset;
      if (serverIdx >= 0) {
        await api.editSessionMessage(state.currentSession, serverIdx, newContent);
      }
    }

    body.innerHTML = formatMessage(newContent);
    bubbleDiv.classList.remove('editing');
  });
}

async function deleteMessage(msgIdx, exchangeIdx) {
  const msg = state.messages[msgIdx];
  if (!msg) return;

  // Remove from server session
  if (state.currentSession) {
    const serverIdx = msgIdx - state.serverMsgOffset;
    if (serverIdx >= 0) {
      await api.deleteSessionMessage(state.currentSession, serverIdx);
    }
  }

  // Remove from local state
  state.messages.splice(msgIdx, 1);

  // If it was an assistant message, remove the exchange
  if (msg.role === 'assistant' && exchangeIdx !== undefined && exchangeIdx >= 0) {
    state.exchanges.splice(exchangeIdx, 1);
  }

  // Close inspect if viewing the deleted exchange
  if (state.inspectIndex === exchangeIdx) {
    closeInspect();
  } else if (state.inspectIndex > exchangeIdx) {
    state.inspectIndex--;
  }

  renderChatMessages();
}

// ─── Export / Import ─────────────────────────────────────────────────────────

function downloadFile(filename, content, mime) {
  const blob = new Blob([content], { type: mime });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}

function buildConversationJson() {
  const charName = state.currentCharacter?.name || 'Unknown';
  const charId = state.currentCharacter?.id || '';
  const charUuid = state.currentCharacter?.uuid || '';
  return {
    rpbot_export: true,
    version: 1,
    exported_at: new Date().toISOString(),
    character: { id: charId, uuid: charUuid, name: charName },
    user_name: state.userName,
    session_id: state.currentSession || null,
    settings: { ...state.settings },
    character_overrides: state.characterOverrides || null,
    messages: state.messages.map(m => ({ role: m.role, content: m.content })),
    exchanges: state.exchanges.map(ex => ({
      index: ex.index,
      characterName: ex.characterName,
      userMessage: ex.userMessage,
      assistantResponse: ex.assistantResponse,
      llmParams: ex.llmParams || {},
      tokenCounts: ex.tokenCounts || null,
      timing: ex.timing || null,
      loreInfo: ex.loreInfo || null,
      systemPrompt: ex.systemPrompt || '',
      contextMessages: ex.contextMessages || null,
    })),
  };
}

function buildConversationMd() {
  const charName = state.currentCharacter?.name || 'Unknown';
  const ts = new Date().toISOString().slice(0, 19).replace('T', ' ');
  const lines = [];

  lines.push(`# RPBot Conversation Export`);
  lines.push('');
  lines.push(`- **Character:** ${charName}`);
  lines.push(`- **User:** ${state.userName}`);
  lines.push(`- **Session:** \`${state.currentSession || 'none'}\``);
  lines.push(`- **Exported:** ${ts}`);
  lines.push('');

  // Settings summary
  const s = state.settings;
  const params = [`Temperature: ${s.temperature}`];
  if (s.maxTokens) params.push(`Max tokens: ${s.maxTokens}`);
  if (s.topP != null) params.push(`Top P: ${s.topP}`);
  if (s.topK != null) params.push(`Top K: ${s.topK}`);
  if (s.minP != null) params.push(`Min P: ${s.minP}`);
  if (s.repeatPenalty != null) params.push(`Repeat Penalty: ${s.repeatPenalty}`);
  if (s.frequencyPenalty != null) params.push(`Frequency Penalty: ${s.frequencyPenalty}`);
  if (s.presencePenalty != null) params.push(`Presence Penalty: ${s.presencePenalty}`);
  if (s.seed != null) params.push(`Seed: ${s.seed}`);
  if (s.loreIds.length) params.push(`Lore: ${s.loreIds.join(', ')}`);
  lines.push(`## Settings`);
  lines.push('');
  lines.push(params.join(' | '));
  lines.push('');

  lines.push(`## Conversation`);
  lines.push('');

  let exIdx = 0;
  for (const msg of state.messages) {
    const label = msg.role === 'user' ? state.userName : charName;
    const msgText = contentToText(msg.content);
    const hasImages = Array.isArray(msg.content) && msg.content.some(p => p.type === 'image_url');
    lines.push(`### ${label}`);
    lines.push('');
    if (hasImages) lines.push('*[image attached]*\n');
    lines.push(msgText);
    lines.push('');

    // Append exchange metadata for assistant messages
    if (msg.role === 'assistant' && exIdx < state.exchanges.length) {
      const ex = state.exchanges[exIdx];
      const meta = [];
      if (ex.llmParams?.model) meta.push(`Model: ${ex.llmParams.model}`);
      if (ex.timing?.duration_ms) meta.push(`Duration: ${ex.timing.duration_ms}ms`);
      if (ex.tokenCounts?.grand_total) meta.push(`Tokens: ${ex.tokenCounts.grand_total}`);
      if (meta.length) {
        lines.push(`> ${meta.join(' | ')}`);
        lines.push('');
      }
      exIdx++;
    }

    lines.push('---');
    lines.push('');
  }

  return lines.join('\n');
}

function exportSingleMessage(msgIdx, exchangeIdx) {
  const msg = state.messages[msgIdx];
  if (!msg) return;

  const charName = state.currentCharacter?.name || 'Unknown';
  const label = msg.role === 'user' ? state.userName : charName;
  const exchange = (msg.role === 'assistant' && exchangeIdx !== undefined && exchangeIdx >= 0)
    ? state.exchanges[exchangeIdx] || null : null;

  const json = {
    rpbot_export: true,
    version: 1,
    type: 'single_message',
    exported_at: new Date().toISOString(),
    character: {
      id: state.currentCharacter?.id || '',
      name: charName,
    },
    user_name: state.userName,
    message: { role: msg.role, content: msg.content },
    exchange: exchange ? {
      llmParams: exchange.llmParams || {},
      tokenCounts: exchange.tokenCounts || null,
      timing: exchange.timing || null,
      loreInfo: exchange.loreInfo || null,
      systemPrompt: exchange.systemPrompt || '',
      contextMessages: exchange.contextMessages || null,
    } : null,
  };

  const slug = `${charName.toLowerCase().replace(/\s+/g, '-')}-msg${msgIdx}`;
  downloadFile(`${slug}.json`, JSON.stringify(json, null, 2), 'application/json');

  // Also generate a small MD
  const mdLines = [`# ${label}`, '', msg.content, ''];
  if (exchange) {
    const meta = [];
    if (exchange.llmParams?.model) meta.push(`Model: ${exchange.llmParams.model}`);
    if (exchange.timing?.duration_ms) meta.push(`Duration: ${exchange.timing.duration_ms}ms`);
    if (exchange.tokenCounts?.grand_total) meta.push(`Tokens: ${exchange.tokenCounts.grand_total}`);
    if (meta.length) mdLines.push(`> ${meta.join(' | ')}`, '');
    if (exchange.systemPrompt) {
      mdLines.push('## System Prompt', '', exchange.systemPrompt, '');
    }
    if (exchange.contextMessages?.length) {
      mdLines.push('## Context Sent', '');
      for (const cm of exchange.contextMessages) {
        mdLines.push(`**[${cm.role}]**`, '', contentToText(cm.content), '');
      }
    }
  }
  downloadFile(`${slug}.md`, mdLines.join('\n'), 'text/markdown');
}

function exportConversationJson() {
  const data = buildConversationJson();
  const charName = (state.currentCharacter?.name || 'conversation').toLowerCase().replace(/\s+/g, '-');
  const ts = new Date().toISOString().slice(0, 10);
  downloadFile(`rpbot-${charName}-${ts}.json`, JSON.stringify(data, null, 2), 'application/json');
}

function exportConversationMd() {
  const md = buildConversationMd();
  const charName = (state.currentCharacter?.name || 'conversation').toLowerCase().replace(/\s+/g, '-');
  const ts = new Date().toISOString().slice(0, 10);
  downloadFile(`rpbot-${charName}-${ts}.md`, md, 'text/markdown');
}

async function importConversationJson(file) {
  try {
    const text = await file.text();
    const data = JSON.parse(text);

    if (!data.rpbot_export || !data.messages) {
      alert('Invalid RPBot export file.');
      return;
    }

    // If it's a single message export, just append it
    if (data.type === 'single_message' && data.message) {
      state.messages.push({ role: data.message.role, content: data.message.content });
      renderChatMessages();
      return;
    }

    // Full conversation import
    state.messages = (data.messages || []).map(m => ({ role: m.role, content: m.content }));
    state.exchanges = (data.exchanges || []).map(ex => {
      const d = {
        index: ex.index || 0,
        characterName: ex.characterName || data.character?.name || '',
        characterId: ex.characterId || data.character?.id || '',
        userMessage: ex.userMessage || '',
        assistantResponse: ex.assistantResponse || '',
        contextMessages: ex.contextMessages || null,
        llmParams: ex.llmParams || {},
        tokenCounts: ex.tokenCounts || null,
        timing: ex.timing || null,
        loreInfo: ex.loreInfo || null,
        systemPrompt: ex.systemPrompt || '',
      };
      d.swipes = ex.swipes || [{ ...d }];
      d.currentSwipeIndex = ex.currentSwipeIndex || 0;
      return d;
    });
    state.serverMsgOffset = 0;
    state.currentSession = null;

    // Restore settings if present
    if (data.settings) {
      const ds = data.settings;
      if (ds.temperature != null) { state.settings.temperature = ds.temperature; dom.settingTemp.value = ds.temperature; dom.tempVal.textContent = ds.temperature; }
      if (ds.maxTokens != null) { state.settings.maxTokens = ds.maxTokens; dom.settingMaxtok.value = ds.maxTokens; dom.maxtokVal.textContent = ds.maxTokens || 'default'; }
    }

    // Restore user name
    if (data.user_name) {
      state.userName = data.user_name;
      dom.userName.value = data.user_name;
    }

    // Restore character overrides if present
    if (data.character_overrides && state.currentCharacter) {
      state.characterOverrides = data.character_overrides;
      for (const f of CHAR_EDIT_FIELDS) {
        if (data.character_overrides[f.key] !== undefined) {
          dom[f.dom].value = data.character_overrides[f.key];
          dom[f.dom].classList.toggle('modified', dom[f.dom].value !== dom[f.dom].dataset.original);
        }
      }
      const key = `rpbot_overrides_${state.currentCharacter.id}`;
      localStorage.setItem(key, JSON.stringify(data.character_overrides));
    }

    // Sync imported conversation to server so LLM has context
    if (state.currentCharacter && state.messages.length > 0) {
      try {
        const result = await api.createSession({
          character_uuid: state.currentCharacter.uuid,
          character_id: state.currentCharacter.id,
          user_name: state.userName,
          messages: state.messages.map(m => ({ role: m.role, content: m.content })),
        });
        state.currentSession = result.id;
        state.serverMsgOffset = 0;
      } catch (e) {
        console.error('Failed to create session from import:', e);
      }
    }

    closeInspect();
    renderChatMessages();
    updateStatusBar();
  } catch (e) {
    console.error('Import failed:', e);
    alert('Failed to import: ' + e.message);
  }
}

// ─── Typing Indicator ────────────────────────────────────────────────────────

function showTypingIndicator() {
  const div = document.createElement('div');
  div.className = 'typing-indicator';
  div.id = 'typing-indicator';
  div.innerHTML = '<span></span><span></span><span></span>';
  dom.chatMessages.appendChild(div);
  scrollToBottom();
}

function removeTypingIndicator() {
  const el = document.getElementById('typing-indicator');
  if (el) el.remove();
}

function scrollToBottom(force) {
  if (force || !state.userScrolledUp) {
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
  }
}

function updateStatusBar() {
  dom.statusModel.textContent = state.currentModel || '—';
  dom.statusSession.textContent = state.currentSession
    ? `Session: ${state.currentSession.substring(0, 8)}..`
    : '—';
}

function setConnectionStatus(ok) {
  dom.statusConn.textContent = ok ? 'Connected \u25cf' : 'Disconnected \u25cf';
  dom.statusConn.className = ok ? 'connected' : 'error';
}

function setAvatarBackground(characterId) {
  if (characterId) {
    const url = `${API_BASE}/characters/${encodeURIComponent(characterId)}/avatar`;
    dom.chatMessages.style.backgroundImage = `url('${url}')`;
    dom.chatMessages.classList.add('has-avatar');
  } else {
    dom.chatMessages.style.backgroundImage = '';
    dom.chatMessages.classList.remove('has-avatar');
  }
}

function setInputEnabled(enabled) {
  dom.chatInput.disabled = !enabled;
  dom.btnSend.disabled = !enabled;
  dom.btnAttachImage.disabled = !enabled || !state.currentCharacter;
  dom.btnNewChat.disabled = !state.currentCharacter;
  dom.btnResetSession.disabled = !state.currentSession;
  const hasMessages = state.messages.length > 0;
  dom.btnExportJson.disabled = !hasMessages;
  dom.btnExportMd.disabled = !hasMessages;
  // Char editor button enabled when character is selected
  dom.btnCharEditor.disabled = !state.currentCharacter;
  // ImageGen button enabled when: service available, character selected, and input enabled
  dom.btnGenerateImage.disabled = !state.imagen.available || !state.currentCharacter || !enabled;
}

// ─── Mobile Helpers ─────────────────────────────────────────────────────────

function isMobileLayout() { return window.innerWidth <= 1023; }

function openSidebar() {
  dom.sidebar.classList.remove('collapsed');
  if (window.innerWidth <= 767) dom.sidebarBackdrop?.classList.remove('hidden');
}

function closeSidebar() {
  dom.sidebar.classList.add('collapsed');
  dom.sidebarBackdrop?.classList.add('hidden');
}

// ─── Core Actions ───────────────────────────────────────────────────────────

async function selectCharacter(charSummary) {
  // Load full detail
  try {
    const detail = await api.getCharacter(charSummary.id);
    state.currentCharacter = {
      id: detail.id,
      uuid: detail.uuid,
      name: detail.data.name || detail.id,
      data: detail.data,
      spec: detail.spec,
    };
  } catch (e) {
    console.error('Failed to load character:', e);
    return;
  }

  state.originalCharData = JSON.parse(JSON.stringify(state.currentCharacter.data));
  renderCharacterList();
  state.messages = [];
  state.exchanges = [];
  state.currentSession = null;
  closeInspect();

  // Populate and show character editor (skip auto-open on mobile — takes over screen)
  populateCharEditor();
  if (!isMobileLayout()) showCharEditor();

  // Auto-close sidebar on mobile after character selection
  if (isMobileLayout()) closeSidebar();

  // Set avatar background
  setAvatarBackground(state.currentCharacter.id);

  // Show first_mes if available
  const firstMes = state.currentCharacter.data.first_mes
    || (state.currentCharacter.data.data && state.currentCharacter.data.data.first_mes);
  state.serverMsgOffset = firstMes ? 1 : 0;
  if (firstMes) {
    state.messages.push({ role: 'assistant', content: resolveMacros(firstMes) });
  }

  renderChatMessages();
  setInputEnabled(true);
  updateStatusBar();

  // Check for existing sessions for this character
  await refreshSessions();

  // Try to auto-resume an existing session
  const sessions = await api.getSessions(state.currentCharacter.uuid);
  const matching = sessions.find(s => s.user_name === state.userName);
  if (matching) {
    await loadSession(matching.id);
  }
}

async function loadSession(sessionId) {
  const session = await api.getSession(sessionId);
  if (!session) return;

  state.currentSession = session.id;
  state.messages = session.messages || [];
  state.serverMsgOffset = 0;

  // Rebuild exchanges from server-side exchange records
  state.exchanges = (session.exchanges || []).map((ex, i) => {
    const data = {
      index: i,
      characterName: state.currentCharacter ? state.currentCharacter.name : session.character_id,
      characterId: session.character_id,
      userMessage: ex.user_message || '',
      assistantResponse: ex.assistant_response || '',
      contextMessages: ex.context_messages || null,
      llmParams: ex.llm_params || {},
      tokenCounts: ex.token_counts || null,
      timing: ex.timing || null,
      loreInfo: ex.lore_info || null,
      systemPrompt: ex.system_prompt || '',
    };
    data.swipes = [{ ...data }];
    data.currentSwipeIndex = 0;
    return data;
  });

  closeInspect();
  renderChatMessages();
  updateStatusBar();
  await refreshSessions();

  // Auto-close sidebar on mobile after session load
  if (isMobileLayout()) closeSidebar();
}

async function refreshSessions() {
  if (!state.currentCharacter) return;
  const sessions = await api.getSessions(state.currentCharacter.uuid);
  renderSessionList(sessions);
}

async function sendMessage() {
  const text = dom.chatInput.value.trim();
  const hasImages = state.pendingImages.length > 0;
  if ((!text && !hasImages) || state.isStreaming || !state.currentCharacter) return;

  // Build message content: plain string or content array with images
  let msgContent;
  if (hasImages) {
    const parts = [];
    // Always include a text part — some LLM templates require it
    parts.push({ type: 'text', text: text || 'What do you see in this image?' });
    for (const img of state.pendingImages) {
      parts.push({ type: 'image_url', image_url: { url: img.dataUrl } });
    }
    msgContent = parts;
    clearImagePreviews();
  } else {
    msgContent = text;
  }

  // Add user message
  state.messages.push({ role: 'user', content: msgContent });
  appendMessageBubble('user', msgContent, undefined, state.messages.length - 1);
  dom.chatInput.value = '';
  autoResizeInput();
  scrollToBottom(true);

  state.isStreaming = true;
  setInputEnabled(false);
  showTypingIndicator();

  try {
    // Only send the latest user message — server handles history via session
    const outMessages = [{ role: 'user', content: msgContent }];

    const response = await api.chatStream(
      state.currentCharacter.uuid,
      outMessages,
      { sessionId: state.currentSession }
    );

    removeTypingIndicator();

    // Create assistant bubble for streaming — assign next exchange index
    const exchangeIdx = state.exchanges.length;
    const assistantContent = { text: '' };
    const assistantMsgIdx = state.messages.length; // index where assistant msg will be pushed
    const bubble = appendMessageBubble('assistant', '', exchangeIdx, assistantMsgIdx);
    const bodyEl = bubble.querySelector('.msg-body');

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let serverExchange = null;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop(); // keep incomplete line in buffer

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed || !trimmed.startsWith('data: ')) continue;
        const payload = trimmed.slice(6);
        if (payload === '[DONE]') {
          // Extract session_id if present in rpbot extension
          continue;
        }
        try {
          const chunk = JSON.parse(payload);
          const delta = chunk.choices && chunk.choices[0] && chunk.choices[0].delta;
          if (delta && delta.content) {
            assistantContent.text += delta.content;
            bodyEl.innerHTML = formatMessage(assistantContent.text);
            scrollToBottom();
          }
          // Capture session_id from rpbot extension if present
          if (chunk.rpbot && chunk.rpbot.session_id) {
            state.currentSession = chunk.rpbot.session_id;
          }
          // Capture inline exchange record emitted after stream completes
          if (chunk.rpbot_exchange) {
            serverExchange = chunk.rpbot_exchange;
          }
        } catch (_) {
          // Skip unparseable lines
        }
      }
    }

    // Store assistant message
    state.messages.push({ role: 'assistant', content: assistantContent.text });

    // If no session_id from stream, try to get it from sessions list
    if (!state.currentSession) {
      const sessions = await api.getSessions(state.currentCharacter.uuid);
      const matching = sessions.find(s => s.user_name === state.userName);
      if (matching) state.currentSession = matching.id;
    }

    const exchangeData = {
      index: exchangeIdx,
      characterName: state.currentCharacter.name,
      characterId: state.currentCharacter.id,
      userMessage: text,
      assistantResponse: assistantContent.text,
      contextMessages: serverExchange ? serverExchange.context_messages : null,
      llmParams: serverExchange ? serverExchange.llm_params : {
        model: state.currentModel,
        temperature: state.settings.temperature,
        max_tokens: state.settings.maxTokens || null,
      },
      tokenCounts: serverExchange ? serverExchange.token_counts : null,
      timing: serverExchange ? serverExchange.timing : null,
      loreInfo: serverExchange ? serverExchange.lore_info : null,
      systemPrompt: serverExchange ? serverExchange.system_prompt : '',
    };
    exchangeData.swipes = [{ ...exchangeData }];
    exchangeData.currentSwipeIndex = 0;
    state.exchanges.push(exchangeData);

    // Attach swipe controls now that the exchange exists
    attachSwipeControls(bubble, exchangeIdx);

    // Autoplay TTS if enabled
    if (state.tts.autoplay && isTTSEnabled() && assistantContent.text) {
      playTTS(assistantContent.text, bubble);
    }

    updateStatusBar();
    await refreshSessions();
  } catch (e) {
    removeTypingIndicator();
    appendMessageBubble('assistant', `[Error: ${e.message}]`);
    console.error('Stream error:', e);
  } finally {
    state.isStreaming = false;
    setInputEnabled(true);
    dom.chatInput.focus();
  }
}

async function newChat() {
  if (!state.currentCharacter) return;

  state.messages = [];
  state.exchanges = [];
  state.currentSession = null;
  closeInspect();

  // Show first_mes again
  const firstMes = state.currentCharacter.data.first_mes
    || (state.currentCharacter.data.data && state.currentCharacter.data.data.first_mes);
  state.serverMsgOffset = firstMes ? 1 : 0;
  if (firstMes) {
    state.messages.push({ role: 'assistant', content: resolveMacros(firstMes) });
  }

  renderChatMessages();
  updateStatusBar();
  setInputEnabled(true);
}

async function resetSession() {
  if (!state.currentCharacter || !state.currentSession) return;

  await api.deleteSession(state.currentSession);
  state.currentSession = null;
  state.messages = [];
  state.exchanges = [];
  closeInspect();

  // Show first_mes again
  const firstMes = state.currentCharacter.data.first_mes
    || (state.currentCharacter.data.data && state.currentCharacter.data.data.first_mes);
  state.serverMsgOffset = firstMes ? 1 : 0;
  if (firstMes) {
    state.messages.push({ role: 'assistant', content: resolveMacros(firstMes) });
  }

  renderChatMessages();
  updateStatusBar();
  await refreshSessions();
}

// ─── Inspect Panel ──────────────────────────────────────────────────────────

function openInspect(exchangeIdx) {
  const exchange = state.exchanges[exchangeIdx];
  if (!exchange) return;

  // Remove previous highlight
  const prev = dom.chatMessages.querySelector('.message.inspecting');
  if (prev) prev.classList.remove('inspecting');

  // Highlight the clicked bubble
  const bubble = dom.chatMessages.querySelector(`.message.assistant[data-exchange-idx="${exchangeIdx}"]`);
  if (bubble) bubble.classList.add('inspecting');

  state.inspectIndex = exchangeIdx;
  renderInspectPanel(exchange);
  dom.inspectPanel.classList.remove('hidden');
}

function closeInspect() {
  const prev = dom.chatMessages.querySelector('.message.inspecting');
  if (prev) prev.classList.remove('inspecting');
  state.inspectIndex = -1;
  dom.inspectPanel.classList.add('hidden');
}

// ─── Character Editor ────────────────────────────────────────────────────────

const CHAR_EDIT_FIELDS = [
  { dom: 'charEditDescription',  key: 'description' },
  { dom: 'charEditPersonality',  key: 'personality' },
  { dom: 'charEditScenario',     key: 'scenario' },
  { dom: 'charEditSystemPrompt', key: 'system_prompt' },
  { dom: 'charEditFirstMes',     key: 'first_mes' },
  { dom: 'charEditPostHistory',  key: 'post_history_instructions' },
  { dom: 'charEditMesExample',   key: 'mes_example' },
];

function getCharV2Data() {
  // Get the v2 data block from character (handles both v1 flat and v2 nested)
  if (!state.currentCharacter) return null;
  const d = state.currentCharacter.data;
  return d.data || d; // v2 has data.data, v1 is flat
}

function populateCharEditor() {
  const v2 = getCharV2Data();
  if (!v2) return;
  dom.charEditorTitle.textContent = v2.name || state.currentCharacter.id;
  for (const f of CHAR_EDIT_FIELDS) {
    const el = dom[f.dom];
    el.value = v2[f.key] || '';
    el.classList.remove('modified');
    el.dataset.original = el.value;
  }
  state.characterOverrides = null;

  // Restore saved overrides from localStorage
  if (state.currentCharacter) {
    const key = `rpbot_overrides_${state.currentCharacter.id}`;
    const saved = localStorage.getItem(key);
    if (saved) {
      try {
        const overrides = JSON.parse(saved);
        for (const f of CHAR_EDIT_FIELDS) {
          if (overrides[f.key] !== undefined) {
            dom[f.dom].value = overrides[f.key];
            dom[f.dom].classList.toggle('modified', dom[f.dom].value !== dom[f.dom].dataset.original);
          }
        }
        state.characterOverrides = overrides;
      } catch (e) { console.error('Failed to restore overrides:', e); }
    }
  }
}

function collectCharOverrides() {
  const overrides = {};
  let hasOverrides = false;
  for (const f of CHAR_EDIT_FIELDS) {
    const el = dom[f.dom];
    if (el.value !== el.dataset.original) {
      overrides[f.key] = el.value;
      hasOverrides = true;
    }
  }
  state.characterOverrides = hasOverrides ? overrides : null;

  // Persist to localStorage
  if (state.currentCharacter) {
    const key = `rpbot_overrides_${state.currentCharacter.id}`;
    if (state.characterOverrides) {
      localStorage.setItem(key, JSON.stringify(state.characterOverrides));
    } else {
      localStorage.removeItem(key);
    }
  }
}

function resetCharacterOverrides() {
  for (const f of CHAR_EDIT_FIELDS) {
    const el = dom[f.dom];
    el.value = el.dataset.original || '';
    el.classList.remove('modified');
  }
  state.characterOverrides = null;
  if (state.currentCharacter) {
    localStorage.removeItem(`rpbot_overrides_${state.currentCharacter.id}`);
  }
}

function showCharEditor() {
  dom.rightPanel.classList.remove('hidden');
  if (isMobileLayout()) dom.rightPanelBackdrop?.classList.remove('hidden');
}

function hideCharEditor() {
  dom.rightPanel.classList.add('hidden');
  dom.rightPanelBackdrop?.classList.add('hidden');
  closeInspect();
}

// Wire up input change tracking on char editor fields
for (const f of CHAR_EDIT_FIELDS) {
  dom[f.dom].addEventListener('input', () => {
    const el = dom[f.dom];
    el.classList.toggle('modified', el.value !== el.dataset.original);
    collectCharOverrides();
  });
}

function formatTimestamp(ts) {
  if (!ts) return '—';
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function renderInspectPanel(exchange) {
  const p = exchange.llmParams || {};
  const tc = exchange.tokenCounts || {};
  const timing = exchange.timing || {};

  // Meta section — timing + tokens + LLM params
  let metaHtml = '';

  // Timing row
  if (timing.started_at) {
    const duration = timing.duration_ms ? `${(timing.duration_ms / 1000).toFixed(1)}s` : '—';
    metaHtml += `<div class="meta-timing">`;
    metaHtml += `<span class="meta-label">Time:</span> <span class="meta-value">${formatTimestamp(timing.started_at)}</span>`;
    metaHtml += ` → <span class="meta-value">${formatTimestamp(timing.completed_at)}</span>`;
    metaHtml += ` <span class="meta-badge">${duration}</span>`;
    metaHtml += `</div>`;
  }

  // Token summary row
  if (tc.grand_total) {
    metaHtml += `<div class="meta-tokens">`;
    metaHtml += `<span class="meta-label">Tokens:</span> `;
    metaHtml += `<span class="meta-badge" title="Context (all messages sent to LLM)">ctx ${tc.context_total || 0}</span> `;
    metaHtml += `<span class="meta-badge" title="Assistant response">resp ${tc.assistant_response || 0}</span> `;
    metaHtml += `<span class="meta-badge meta-badge-total" title="Grand total">total ${tc.grand_total}</span>`;
    metaHtml += `</div>`;
  }

  // LLM params
  const lines = [
    ['Model', p.model || '—'],
    ['Temperature', p.temperature ?? '—'],
    ['Max Tokens', p.max_tokens || 'default'],
    ['Top P', p.top_p ?? '—'],
    ['Top K', p.top_k ?? '—'],
    ['Min P', p.min_p ?? '—'],
    ['Repeat Penalty', p.repeat_penalty ?? '—'],
    ['Freq Penalty', p.frequency_penalty ?? '—'],
    ['Presence Penalty', p.presence_penalty ?? '—'],
    ['Seed', p.seed ?? '—'],
    ['Stop', p.stop ? (Array.isArray(p.stop) ? p.stop.join(', ') : p.stop) : '—'],
    ['N', p.n ?? '—'],
    ['Stream', p.stream ?? '—'],
    ['Character', exchange.characterName],
  ];
  const alwaysShow = new Set(['Model', 'Temperature', 'Max Tokens', 'Character']);
  metaHtml += lines
    .filter(([k, v]) => alwaysShow.has(k) || (v !== '—' && v !== null && v !== undefined))
    .map(([k, v]) => `<div><span class="meta-label">${k}:</span> <span class="meta-value">${escapeHtml(String(v))}</span></div>`)
    .join('');

  dom.inspectMeta.innerHTML = metaHtml;

  // System prompt section
  const sysContent = dom.inspectSysprompt.querySelector('.inspect-section-content');
  if (exchange.systemPrompt) {
    dom.inspectSysprompt.querySelector('summary').textContent = `System Prompt (~${Math.ceil(exchange.systemPrompt.length / 4)} tok)`;
    sysContent.innerHTML = `<div class="inspect-msg">${escapeHtml(exchange.systemPrompt)}</div>`;
    dom.inspectSysprompt.open = true;
  } else {
    dom.inspectSysprompt.querySelector('summary').textContent = 'System Prompt';
    sysContent.innerHTML = '<div class="inspect-msg" style="color:var(--text-muted)">None</div>';
    dom.inspectSysprompt.open = false;
  }

  // Lore section
  const loreContent = dom.inspectLore.querySelector('.inspect-section-content');
  const lore = exchange.loreInfo || {};
  if (lore.entries && lore.entries.length) {
    dom.inspectLore.querySelector('summary').textContent =
      `Lore (${lore.activated_entries}/${lore.available_entries} activated)`;
    loreContent.innerHTML = lore.entries.map(e => {
      const status = e.activated ? '●' : '○';
      const statusClass = e.activated ? 'color:var(--accent)' : 'color:var(--text-muted)';
      const keys = e.keys.length ? e.keys.join(', ') : '(no keys)';
      const constLabel = e.constant ? ' <span class="meta-badge">constant</span>' : '';
      return `<div class="inspect-msg">` +
        `<span style="${statusClass};font-weight:700">${status}</span>${constLabel} ` +
        `<span style="color:var(--accent-dim);font-size:10px">keys: ${escapeHtml(keys)}</span>\n` +
        `${escapeHtml(e.content_preview)}</div>`;
    }).join('');
    dom.inspectLore.open = true;
  } else if (lore.requested_ids && lore.requested_ids.length) {
    dom.inspectLore.querySelector('summary').textContent = `Lore (0 activated)`;
    loreContent.innerHTML = `<div class="inspect-msg" style="color:var(--text-muted)">Requested: ${escapeHtml(lore.requested_ids.join(', '))}<br>No entries matched keywords</div>`;
    dom.inspectLore.open = true;
  } else {
    dom.inspectLore.querySelector('summary').textContent = 'Lore';
    loreContent.innerHTML = '<div class="inspect-msg" style="color:var(--text-muted)">No lore selected</div>';
    dom.inspectLore.open = false;
  }

  // Context section — with per-message token counts
  const ctxContent = dom.inspectContext.querySelector('.inspect-section-content');
  const perMsg = tc.per_message || [];
  if (exchange.contextMessages && exchange.contextMessages.length) {
    const count = exchange.contextMessages.length;
    const ctxTotal = tc.context_total || '?';
    dom.inspectContext.querySelector('summary').textContent = `Context Sent (${count} msgs · ~${ctxTotal} tok)`;
    ctxContent.innerHTML = exchange.contextMessages
      .map((m, i) => {
        const roleClass = `inspect-role-${m.role}`;
        const tokBadge = perMsg[i] !== undefined ? `<span class="inspect-tok">${perMsg[i]} tok</span>` : '';
        return `<div class="inspect-msg"><span class="inspect-role ${roleClass}">${m.role}</span>${tokBadge}\n${escapeHtml(contentToText(m.content))}</div>`;
      })
      .join('');
  } else {
    dom.inspectContext.querySelector('summary').textContent = 'Context Sent';
    ctxContent.innerHTML = '<div class="inspect-msg" style="color:var(--text-muted)">No context data available</div>';
  }

  // User message section
  const userTok = tc.user_message ? ` (~${tc.user_message} tok)` : '';
  const userContent = dom.inspectUserMsg.querySelector('.inspect-section-content');
  dom.inspectUserMsg.querySelector('summary').textContent = `User Message${userTok}`;
  userContent.innerHTML = `<div class="inspect-msg">${escapeHtml(exchange.userMessage)}</div>`;

  // Bot response section
  const botTok = tc.assistant_response ? ` (~${tc.assistant_response} tok)` : '';
  const botContent = dom.inspectBotResp.querySelector('.inspect-section-content');
  dom.inspectBotResp.querySelector('summary').textContent = `Bot Response${botTok}`;
  botContent.innerHTML = `<div class="inspect-msg">${escapeHtml(exchange.assistantResponse)}</div>`;
}

function escapeHtml(text) {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

async function loadSystemPrompts() {
  try {
    const prompts = await api.getSystemPrompts();
    dom.syspromptSelect.innerHTML = '<option value="">None</option>';
    for (const sp of prompts) {
      const opt = document.createElement('option');
      opt.value = sp.id;
      opt.textContent = `${sp.name} (${sp.content_length} chars)`;
      dom.syspromptSelect.appendChild(opt);
    }
    if (state.settings.systemPromptId) {
      dom.syspromptSelect.value = state.settings.systemPromptId;
    }
  } catch (e) {
    console.error('Failed to load system prompts:', e);
  }
}

// ─── TTS / ImageGen Service Status ──────────────────────────────────────────

async function checkServiceStatus() {
  // Check server TTS status
  try {
    const tts = await api.getTTSStatus();
    state.tts.available = tts.available;
    state.tts.serverProvider = tts.provider || 'server';
    if (tts.available) await loadTTSVoices();
  } catch (e) {
    state.tts.available = false;
  }
  updateTTSStatus();

  // Check ImageGen status
  try {
    const img = await api.getImagenStatus();
    state.imagen.available = img.available;
    dom.statusImagen.textContent = `IMG: ${img.available ? 'ready' : 'offline'}`;
    dom.statusImagen.className = img.available ? 'status-ok' : 'status-err';
    dom.btnGenerateImage.disabled = !img.available || !state.currentCharacter;
    if (img.available) await loadImagenWorkflows();
  } catch (e) {
    state.imagen.available = false;
    dom.statusImagen.textContent = 'IMG: err';
    dom.statusImagen.className = 'status-err';
    dom.btnGenerateImage.disabled = true;
  }
}

async function loadTTSVoices() {
  try {
    const data = await api.getTTSVoices();
    state.tts.voices = data.voices || [];
    dom.settingTtsVoice.innerHTML = '';
    if (!state.tts.voices.length) {
      dom.settingTtsVoice.innerHTML = '<option value="">No voices</option>';
      return;
    }
    for (const v of state.tts.voices) {
      const opt = document.createElement('option');
      opt.value = v.id || v.name;
      opt.textContent = `${v.name}${v.language ? ` (${v.language})` : ''}`;
      dom.settingTtsVoice.appendChild(opt);
    }
  } catch (e) {
    console.error('Failed to load TTS voices:', e);
    dom.settingTtsVoice.innerHTML = '<option value="">Error loading</option>';
  }
}

async function loadImagenWorkflows() {
  try {
    const data = await api.getImagenWorkflows();
    state.imagen.workflows = data.workflows || [];
    dom.settingImagenWorkflow.innerHTML = '';
    if (!state.imagen.workflows.length) {
      dom.settingImagenWorkflow.innerHTML = '<option value="">No workflows</option>';
      return;
    }
    for (const w of state.imagen.workflows) {
      const opt = document.createElement('option');
      opt.value = w.id || w.name;
      opt.textContent = w.name || w.id;
      dom.settingImagenWorkflow.appendChild(opt);
    }
  } catch (e) {
    console.error('Failed to load ImageGen workflows:', e);
    dom.settingImagenWorkflow.innerHTML = '<option value="">Error loading</option>';
  }
}

// ─── Browser TTS ────────────────────────────────────────────────────────────

function isTTSEnabled() {
  return state.tts.mode === 'browser' ? state.tts.browserAvailable : state.tts.available;
}

function initBrowserTTS() {
  if (!('speechSynthesis' in window)) { state.tts.browserAvailable = false; return; }
  state.tts.browserAvailable = true;
  const loadVoices = () => {
    const voices = speechSynthesis.getVoices();
    if (voices.length) { state.tts.browserVoices = voices; populateBrowserVoiceUI(); }
  };
  loadVoices();
  speechSynthesis.onvoiceschanged = loadVoices;
}

function pickBrowserVoice(preset) {
  const config = BROWSER_TTS_PRESETS[preset];
  if (!config || !state.tts.browserVoices.length) return null;
  const langPrefix = (navigator.language || 'en-US').split('-')[0];
  const genderKw = config.gender === 'female'
    ? ['female','woman','samantha','karen','victoria','fiona','moira','tessa','zira','hazel']
    : ['male','daniel','james','thomas','alex','fred','david','mark','ralph'];
  const langVoices = state.tts.browserVoices.filter(v => v.lang.startsWith(langPrefix));
  const pool = langVoices.length ? langVoices : state.tts.browserVoices;
  let best = pool[0], bestScore = -1;
  for (const v of pool) {
    let score = 0;
    const n = v.name.toLowerCase();
    if (genderKw.some(kw => n.includes(kw))) score += 10;
    if (v.localService) score += 2;
    if (v.default) score += 1;
    if (score > bestScore) { bestScore = score; best = v; }
  }
  return best;
}

function populateBrowserVoiceUI() {
  const select = dom.settingTtsBrowserRaw;
  if (!select) return;
  select.innerHTML = '<option value="">Use preset</option>';
  for (const v of state.tts.browserVoices) {
    const opt = document.createElement('option');
    opt.value = v.name;
    opt.textContent = `${v.name} (${v.lang})${v.localService ? '' : ' [remote]'}`;
    select.appendChild(opt);
  }
}

function updateTTSStatus() {
  if (state.tts.mode === 'browser') {
    dom.statusTts.textContent = state.tts.browserAvailable ? 'TTS: browser' : 'TTS: unsupported';
    dom.statusTts.className = state.tts.browserAvailable ? 'status-ok' : 'status-err';
  } else {
    const name = state.tts.serverProvider || 'server';
    dom.statusTts.textContent = `TTS: ${state.tts.available ? name : 'offline'}`;
    dom.statusTts.className = state.tts.available ? 'status-ok' : 'status-err';
  }
}

// ─── TTS Playback ───────────────────────────────────────────────────────────

async function playTTS(text, bubble) {
  if (!isTTSEnabled()) return;

  // Stop any currently playing audio first
  stopTTS();

  state.tts.currentBubble = bubble;
  bubble.classList.add('tts-active');

  const playBtn = bubble.querySelector('.tts-play-btn');

  if (state.tts.mode === 'browser') {
    playBrowserTTS(text, bubble, playBtn);
  } else {
    await playServerTTS(text, bubble, playBtn);
  }
}

function playBrowserTTS(text, bubble, playBtn) {
  const preset = state.tts.browserPreset || 'woman';
  const config = BROWSER_TTS_PRESETS[preset] || BROWSER_TTS_PRESETS.woman;

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.pitch = config.pitch;
  utterance.rate = config.rate;

  // Use raw voice override if set, otherwise pick best match for preset
  if (state.tts.browserRawVoice) {
    const rawVoice = state.tts.browserVoices.find(v => v.name === state.tts.browserRawVoice);
    if (rawVoice) utterance.voice = rawVoice;
  } else {
    const voice = pickBrowserVoice(preset);
    if (voice) utterance.voice = voice;
  }

  state.tts.currentUtterance = utterance;

  if (playBtn) {
    playBtn.innerHTML = '&#9208;'; // ⏸
    playBtn.title = 'Pause TTS';
  }

  utterance.onend = () => {
    state.tts.currentUtterance = null;
    state.tts.currentBubble = null;
    bubble.classList.remove('tts-active');
    resetTTSButtons();
    clearInterval(utterance._keepAlive);
  };

  utterance.onerror = (e) => {
    if (e.error === 'canceled') return; // normal stop
    console.error('Browser TTS error:', e);
    state.tts.currentUtterance = null;
    state.tts.currentBubble = null;
    bubble.classList.remove('tts-active');
    resetTTSButtons();
    clearInterval(utterance._keepAlive);
  };

  speechSynthesis.speak(utterance);

  // iOS Safari workaround: pause/resume every 10s to prevent speech engine timeout
  utterance._keepAlive = setInterval(() => {
    if (speechSynthesis.speaking && !speechSynthesis.paused) {
      speechSynthesis.pause();
      speechSynthesis.resume();
    } else {
      clearInterval(utterance._keepAlive);
    }
  }, 10000);
}

async function playServerTTS(text, bubble, playBtn) {
  try {
    if (playBtn) {
      playBtn.disabled = true;
      playBtn.innerHTML = '&#8987;'; // ⏳ loading
    }

    const voice = dom.settingTtsVoice?.value || '';
    const emotion = dom.settingTtsEmotion?.value || '';
    const modelSize = dom.settingTtsModel?.value || '1.7B';

    const blob = await api.generateTTS(text, voice, emotion, modelSize);
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    state.tts.currentAudio = audio;

    // Show pause icon while playing
    if (playBtn) {
      playBtn.disabled = false;
      playBtn.innerHTML = '&#9208;'; // ⏸
      playBtn.title = 'Pause TTS';
    }

    audio.play();

    audio.onended = () => {
      URL.revokeObjectURL(url);
      state.tts.currentAudio = null;
      state.tts.currentBubble = null;
      bubble.classList.remove('tts-active');
      resetTTSButtons();
    };

    audio.onerror = () => {
      URL.revokeObjectURL(url);
      state.tts.currentAudio = null;
      state.tts.currentBubble = null;
      bubble.classList.remove('tts-active');
      resetTTSButtons();
    };

  } catch (e) {
    console.error('TTS playback failed:', e);
    state.tts.currentAudio = null;
    state.tts.currentBubble = null;
    bubble.classList.remove('tts-active');
    resetTTSButtons();
  }
}

function pauseTTS() {
  if (state.tts.mode === 'browser') {
    if (speechSynthesis.speaking && !speechSynthesis.paused) {
      speechSynthesis.pause();
      const playBtn = state.tts.currentBubble?.querySelector('.tts-play-btn');
      if (playBtn) { playBtn.innerHTML = '&#9654;'; playBtn.title = 'Resume TTS'; }
    }
  } else if (state.tts.currentAudio) {
    state.tts.currentAudio.pause();
    const playBtn = state.tts.currentBubble?.querySelector('.tts-play-btn');
    if (playBtn) { playBtn.innerHTML = '&#9654;'; playBtn.title = 'Resume TTS'; }
  }
}

function resumeTTS() {
  if (state.tts.mode === 'browser') {
    if (speechSynthesis.paused) {
      speechSynthesis.resume();
      const playBtn = state.tts.currentBubble?.querySelector('.tts-play-btn');
      if (playBtn) { playBtn.innerHTML = '&#9208;'; playBtn.title = 'Pause TTS'; }
    }
  } else if (state.tts.currentAudio) {
    state.tts.currentAudio.play();
    const playBtn = state.tts.currentBubble?.querySelector('.tts-play-btn');
    if (playBtn) { playBtn.innerHTML = '&#9208;'; playBtn.title = 'Pause TTS'; }
  }
}

function stopTTS() {
  // Browser mode
  if (state.tts.currentUtterance) {
    clearInterval(state.tts.currentUtterance._keepAlive);
    state.tts.currentUtterance = null;
  }
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  // Server mode
  if (state.tts.currentAudio) {
    state.tts.currentAudio.pause();
    state.tts.currentAudio.currentTime = 0;
    state.tts.currentAudio = null;
  }
  if (state.tts.currentBubble) {
    state.tts.currentBubble.classList.remove('tts-active');
  }
  state.tts.currentBubble = null;
  resetTTSButtons();
}

function resetTTSButtons() {
  document.querySelectorAll('.tts-play-btn').forEach(btn => {
    btn.innerHTML = '&#9654;'; // ▶
    btn.title = 'Play TTS';
    btn.disabled = false;
  });
}

// ─── Swipe / Regenerate ─────────────────────────────────────────────────────

function attachSwipeControls(bubble, exchangeIdx) {
  // Remove existing swipe controls if any
  const existing = bubble.querySelector('.swipe-controls');
  if (existing) existing.remove();

  const exchange = state.exchanges[exchangeIdx];
  if (!exchange) return;

  const swipeBar = document.createElement('div');
  swipeBar.className = 'swipe-controls';

  const swipeLeft = document.createElement('button');
  swipeLeft.className = 'swipe-btn swipe-left';
  swipeLeft.title = 'Previous response';
  swipeLeft.innerHTML = '&#9664;';
  swipeLeft.addEventListener('click', (e) => {
    e.stopPropagation();
    navigateSwipe(parseInt(bubble.dataset.exchangeIdx, 10), -1);
  });
  swipeBar.appendChild(swipeLeft);

  const swipeCounter = document.createElement('span');
  swipeCounter.className = 'swipe-counter';
  const total = exchange.swipes ? exchange.swipes.length : 1;
  const current = exchange.currentSwipeIndex !== undefined ? exchange.currentSwipeIndex + 1 : 1;
  swipeCounter.textContent = `${current}/${total}`;
  swipeBar.appendChild(swipeCounter);

  const swipeRight = document.createElement('button');
  swipeRight.className = 'swipe-btn swipe-right';
  swipeRight.title = 'Next response / Regenerate';
  swipeRight.innerHTML = '&#9654;';
  swipeRight.addEventListener('click', (e) => {
    e.stopPropagation();
    navigateSwipe(parseInt(bubble.dataset.exchangeIdx, 10), 1);
  });
  swipeBar.appendChild(swipeRight);

  bubble.appendChild(swipeBar);
}

function navigateSwipe(exchangeIdx, direction) {
  const exchange = state.exchanges[exchangeIdx];
  if (!exchange || !exchange.swipes) return;

  const newIdx = exchange.currentSwipeIndex + direction;

  // Left boundary
  if (newIdx < 0) return;

  // Right: if past last swipe, trigger regeneration (only for last exchange)
  if (newIdx >= exchange.swipes.length) {
    if (exchangeIdx === state.exchanges.length - 1) {
      regenerateResponse(exchangeIdx);
    }
    return;
  }

  // Navigate to existing swipe
  exchange.currentSwipeIndex = newIdx;
  const swipe = exchange.swipes[newIdx];
  exchange.assistantResponse = swipe.assistantResponse;
  exchange.contextMessages = swipe.contextMessages;
  exchange.llmParams = swipe.llmParams;
  exchange.tokenCounts = swipe.tokenCounts;
  exchange.timing = swipe.timing;
  exchange.loreInfo = swipe.loreInfo;
  exchange.systemPrompt = swipe.systemPrompt;

  // Update the message in state.messages
  const msgIdx = findAssistantMsgIdx(exchangeIdx);
  if (msgIdx >= 0) {
    state.messages[msgIdx] = { role: 'assistant', content: swipe.assistantResponse };
  }

  // Update server-side session message
  if (state.currentSession && msgIdx >= 0) {
    const serverIdx = msgIdx - state.serverMsgOffset;
    if (serverIdx >= 0) {
      api.editSessionMessage(state.currentSession, serverIdx, swipe.assistantResponse);
    }
  }

  // Re-render the bubble
  updateSwipeBubble(exchangeIdx);
}

function findAssistantMsgIdx(exchangeIdx) {
  let counter = 0;
  for (let i = 0; i < state.messages.length; i++) {
    if (state.messages[i].role === 'assistant') {
      if (counter === exchangeIdx) return i;
      counter++;
    }
  }
  return -1;
}

function updateSwipeBubble(exchangeIdx) {
  const bubble = dom.chatMessages.querySelector(`.message.assistant[data-exchange-idx="${exchangeIdx}"]`);
  if (!bubble) return;

  const exchange = state.exchanges[exchangeIdx];
  const body = bubble.querySelector('.msg-body');
  if (body) {
    body.innerHTML = formatMessage(exchange.assistantResponse);
  }

  const counter = bubble.querySelector('.swipe-counter');
  if (counter) {
    counter.textContent = `${exchange.currentSwipeIndex + 1}/${exchange.swipes.length}`;
  }

  // Update inspect panel if this exchange is being inspected
  if (state.inspectIndex === exchangeIdx) {
    renderInspectPanel(exchange);
  }
}

async function regenerateResponse(exchangeIdx) {
  const exchange = state.exchanges[exchangeIdx];
  if (!exchange || !state.currentCharacter || state.isStreaming) return;

  // Only allow regeneration on the last exchange
  if (exchangeIdx !== state.exchanges.length - 1) return;

  state.isStreaming = true;
  setInputEnabled(false);

  // Find the assistant bubble
  const bubble = dom.chatMessages.querySelector(`.message.assistant[data-exchange-idx="${exchangeIdx}"]`);
  if (!bubble) {
    state.isStreaming = false;
    setInputEnabled(true);
    return;
  }

  const bodyEl = bubble.querySelector('.msg-body');
  const counterEl = bubble.querySelector('.swipe-counter');
  bodyEl.innerHTML = '<span class="swipe-loading">Generating...</span>';

  try {
    // Re-send the same user message
    const outMessages = [{ role: 'user', content: exchange.userMessage }];

    const response = await api.chatStream(
      state.currentCharacter.uuid,
      outMessages,
      { sessionId: state.currentSession }
    );

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    const collected = [];
    let serverExchange = null;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed || !trimmed.startsWith('data: ')) continue;
        const payload = trimmed.slice(6);
        if (payload === '[DONE]') continue;
        try {
          const chunk = JSON.parse(payload);
          const delta = chunk.choices && chunk.choices[0] && chunk.choices[0].delta;
          if (delta && delta.content) {
            collected.push(delta.content);
            bodyEl.innerHTML = formatMessage(collected.join(''));
            scrollToBottom();
          }
          if (chunk.rpbot && chunk.rpbot.session_id) {
            state.currentSession = chunk.rpbot.session_id;
          }
          if (chunk.rpbot_exchange) {
            serverExchange = chunk.rpbot_exchange;
          }
        } catch (_) {}
      }
    }

    const newText = collected.join('');

    // Build new swipe entry
    const swipeData = {
      assistantResponse: newText,
      contextMessages: serverExchange ? serverExchange.context_messages : null,
      llmParams: serverExchange ? serverExchange.llm_params : {
        model: state.currentModel,
        temperature: state.settings.temperature,
        max_tokens: state.settings.maxTokens || null,
      },
      tokenCounts: serverExchange ? serverExchange.token_counts : null,
      timing: serverExchange ? serverExchange.timing : null,
      loreInfo: serverExchange ? serverExchange.lore_info : null,
      systemPrompt: serverExchange ? serverExchange.system_prompt : '',
    };

    exchange.swipes.push(swipeData);
    exchange.currentSwipeIndex = exchange.swipes.length - 1;
    exchange.assistantResponse = newText;
    exchange.contextMessages = swipeData.contextMessages;
    exchange.llmParams = swipeData.llmParams;
    exchange.tokenCounts = swipeData.tokenCounts;
    exchange.timing = swipeData.timing;
    exchange.loreInfo = swipeData.loreInfo;
    exchange.systemPrompt = swipeData.systemPrompt;

    // Update the message in state.messages
    const msgIdx = findAssistantMsgIdx(exchangeIdx);
    if (msgIdx >= 0) {
      state.messages[msgIdx] = { role: 'assistant', content: newText };
    }

    // Fix server-side session: append_exchange added a duplicate user+assistant pair.
    // 1. Edit the original assistant message to the new swipe content
    // 2. Truncate to remove the duplicate user+assistant pair at the end
    if (state.currentSession && msgIdx >= 0) {
      const serverAssistantIdx = msgIdx - state.serverMsgOffset;
      if (serverAssistantIdx >= 0) {
        // Edit the original assistant message to new content
        await api.editSessionMessage(state.currentSession, serverAssistantIdx, newText);
        // Truncate: keep only messages up to (and including) the original assistant message
        // The session now has: [...original_msgs, dup_user, dup_assistant]
        // We want to keep just [...original_msgs] where original_msgs ends at serverAssistantIdx
        const keepCount = serverAssistantIdx + 1;
        await api.truncateSessionMessages(state.currentSession, keepCount);
      }
    }

    // Update swipe counter display
    if (counterEl) {
      counterEl.textContent = `${exchange.currentSwipeIndex + 1}/${exchange.swipes.length}`;
    }

    // Update inspect if viewing this exchange
    if (state.inspectIndex === exchangeIdx) {
      renderInspectPanel(exchange);
    }

    updateStatusBar();
  } catch (e) {
    console.error('Regenerate failed:', e);
    bodyEl.innerHTML = formatMessage(exchange.assistantResponse);
  } finally {
    state.isStreaming = false;
    setInputEnabled(true);
  }
}

// ─── ImageGen Panel ─────────────────────────────────────────────────────────

function openImagenPanel() {
  if (!state.imagen.available) return;
  dom.imagenPanel.classList.remove('hidden');
  dom.imagenStatus.textContent = '';
}

function closeImagenPanel() {
  dom.imagenPanel.classList.add('hidden');
}

async function generateImage() {
  if (state.imagen.generating || !state.imagen.available) return;

  state.imagen.generating = true;
  dom.btnImagenGenerate.disabled = true;
  dom.imagenStatus.textContent = 'Generating...';

  try {
    const mode = dom.imagenModeSelect.value;
    const enhance = dom.imagenEnhanceToggle.checked;

    // Get size from settings
    const sizeStr = dom.settingImagenSize?.value || '1024x1024';
    const [width, height] = sizeStr.split('x').map(Number);

    // Get seed from settings
    const seedStr = dom.settingImagenSeed?.value;
    const seed = seedStr ? parseInt(seedStr, 10) : -1;

    // Get workflow from settings
    const workflow = dom.settingImagenWorkflow?.value || '';

    // Build prompt based on mode
    let prompt = '';
    if (mode === 'custom') {
      prompt = dom.imagenCustomPrompt.value.trim();
      if (!prompt) {
        dom.imagenStatus.textContent = 'Please enter a prompt';
        return;
      }
    } else {
      // Build from conversation context (last 4 messages)
      prompt = state.messages.slice(-4).map(m => m.content).join('\n');
    }

    const result = await api.generateImage(prompt, mode, {
      enhance,
      width,
      height,
      seed,
      workflow,
      character_name: state.currentCharacter?.name,
      character_appearance: state.currentCharacter?.data?.description ||
                           state.currentCharacter?.data?.data?.description,
      user_name: state.userName,
    });

    // Insert image into chat
    insertGeneratedImage(result);
    closeImagenPanel();

  } catch (e) {
    console.error('Image generation failed:', e);
    dom.imagenStatus.textContent = `Error: ${e.message}`;
  } finally {
    state.imagen.generating = false;
    dom.btnImagenGenerate.disabled = false;
  }
}

function insertGeneratedImage(result) {
  const div = document.createElement('div');
  div.className = 'message message-image';

  const img = document.createElement('img');
  img.src = `data:image/png;base64,${result.image_base64}`;
  img.alt = 'Generated image';
  img.title = result.prompt_used || 'Generated image';
  img.addEventListener('click', () => openLightbox(img.src));
  div.appendChild(img);

  const meta = document.createElement('div');
  meta.className = 'image-meta';

  const seedSpan = document.createElement('span');
  seedSpan.textContent = `Seed: ${result.seed || '?'}`;
  meta.appendChild(seedSpan);

  const sizeSpan = document.createElement('span');
  sizeSpan.textContent = `${result.width || '?'}x${result.height || '?'}`;
  meta.appendChild(sizeSpan);

  const regenBtn = document.createElement('button');
  regenBtn.className = 'btn-regenerate';
  regenBtn.title = 'Regenerate';
  regenBtn.textContent = '\u{1F504}'; // 🔄
  regenBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    openImagenPanel();
  });
  meta.appendChild(regenBtn);

  div.appendChild(meta);
  dom.chatMessages.appendChild(div);
  scrollToBottom(true);
}

function openLightbox(src) {
  const lightbox = document.createElement('div');
  lightbox.className = 'image-lightbox';
  lightbox.addEventListener('click', () => lightbox.remove());

  const img = document.createElement('img');
  img.src = src;
  lightbox.appendChild(img);

  document.body.appendChild(lightbox);
}

async function loadCharacters() {
  try {
    state.characters = await api.getCharacters();
    renderCharacterList();
  } catch (e) {
    console.error('Failed to load characters:', e);
  }
}

async function loadLorebooks() {
  try {
    const lorebooks = await api.getLorebooks();
    dom.loreChecks.innerHTML = '';
    for (const lb of lorebooks) {
      const label = document.createElement('label');
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.value = lb.id;
      cb.checked = state.settings.loreIds.includes(lb.id);
      cb.addEventListener('change', () => {
        if (cb.checked) {
          state.settings.loreIds.push(lb.id);
        } else {
          state.settings.loreIds = state.settings.loreIds.filter(x => x !== lb.id);
        }
      });
      label.appendChild(cb);
      label.appendChild(document.createTextNode(` ${lb.name || lb.id} (${lb.entry_count})`));
      dom.loreChecks.appendChild(label);
    }
  } catch (e) {
    console.error('Failed to load lorebooks:', e);
  }
}

function setupDropZone(dropEl, fileEl, uploadFn, refreshFn) {
  // Click to browse
  dropEl.addEventListener('click', () => fileEl.click());
  dropEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileEl.click(); }
  });

  // Drag visual feedback
  dropEl.addEventListener('dragenter', (e) => { e.preventDefault(); dropEl.classList.add('drag-over'); });
  dropEl.addEventListener('dragover', (e) => { e.preventDefault(); dropEl.classList.add('drag-over'); });
  dropEl.addEventListener('dragleave', () => dropEl.classList.remove('drag-over'));

  // Drop handler
  dropEl.addEventListener('drop', async (e) => {
    e.preventDefault();
    dropEl.classList.remove('drag-over');
    const files = [...e.dataTransfer.files];
    if (!files.length) return;
    dropEl.classList.add('uploading');
    try {
      for (const file of files) await uploadFn(file);
      await refreshFn();
    } catch (err) {
      console.error('Upload failed:', err);
    } finally {
      dropEl.classList.remove('uploading');
    }
  });

  // File input change (browse fallback)
  fileEl.addEventListener('change', async () => {
    const files = [...fileEl.files];
    if (!files.length) return;
    dropEl.classList.add('uploading');
    try {
      for (const file of files) await uploadFn(file);
      await refreshFn();
    } catch (err) {
      console.error('Upload failed:', err);
    } finally {
      dropEl.classList.remove('uploading');
      fileEl.value = '';
    }
  });
}

// ─── Input Handling ─────────────────────────────────────────────────────────

function autoResizeInput() {
  dom.chatInput.style.height = 'auto';
  dom.chatInput.style.height = Math.min(dom.chatInput.scrollHeight, 150) + 'px';
}

// ─── Initialization ─────────────────────────────────────────────────────────

async function init() {
  // Auto-collapse sidebar on narrow screens
  if (window.innerWidth <= 767) dom.sidebar.classList.add('collapsed');

  // Check health
  try {
    const ok = await api.getHealth();
    setConnectionStatus(ok);
  } catch {
    setConnectionStatus(false);
  }

  // Load models
  try {
    const models = await api.getModels();
    dom.modelSelect.innerHTML = '';
    if (!models.length) {
      dom.modelSelect.innerHTML = '<option value="">No models</option>';
    } else {
      for (const m of models) {
        const opt = document.createElement('option');
        opt.value = m.id;
        opt.textContent = m.display_name || m.id;
        dom.modelSelect.appendChild(opt);
      }
      state.currentModel = models[0].id;
      updateStatusBar();
    }
  } catch (e) {
    console.error('Failed to load models:', e);
    dom.modelSelect.innerHTML = '<option value="">Error loading</option>';
  }

  // Load server defaults (system prompt, max tokens)
  try {
    const defaults = await api.getDefaults();
    if (defaults) {
      if (defaults.default_system_prompt && !state.settings.systemPromptContent) {
        state.settings.systemPromptContent = defaults.default_system_prompt;
        dom.syspromptContent.value = defaults.default_system_prompt;
      }
    }
  } catch (e) {
    console.error('Failed to load defaults:', e);
  }

  // Load characters
  await loadCharacters();

  // Load lorebooks for settings
  await loadLorebooks();

  // Load system prompts
  await loadSystemPrompts();

  // Init browser TTS (sync — no server needed)
  initBrowserTTS();

  // Check TTS/ImageGen service status
  await checkServiceStatus();

  // Initial empty state
  renderChatMessages();
  setInputEnabled(false);
}

// ─── Event Listeners ────────────────────────────────────────────────────────

// ─── Image Attachment ─────────────────────────────────────────────────────────

function showImagePreview(dataUrl) {
  const thumb = document.createElement('div');
  thumb.className = 'image-preview-thumb';

  const img = document.createElement('img');
  img.src = dataUrl;
  thumb.appendChild(img);

  const removeBtn = document.createElement('button');
  removeBtn.className = 'image-preview-remove';
  removeBtn.textContent = '\u00d7';
  removeBtn.addEventListener('click', () => {
    const idx = state.pendingImages.findIndex(i => i.dataUrl === dataUrl);
    if (idx >= 0) state.pendingImages.splice(idx, 1);
    thumb.remove();
    if (!state.pendingImages.length) dom.imagePreviewArea.classList.add('hidden');
  });
  thumb.appendChild(removeBtn);

  dom.imagePreviewArea.appendChild(thumb);
  dom.imagePreviewArea.classList.remove('hidden');
}

function clearImagePreviews() {
  state.pendingImages = [];
  dom.imagePreviewArea.innerHTML = '';
  dom.imagePreviewArea.classList.add('hidden');
}

function attachImageFiles(files) {
  for (const file of files) {
    if (!file.type.startsWith('image/')) continue;
    const reader = new FileReader();
    reader.onload = (e) => {
      const dataUrl = e.target.result;
      state.pendingImages.push({ dataUrl, mimeType: file.type });
      showImagePreview(dataUrl);
    };
    reader.readAsDataURL(file);
  }
}

dom.btnAttachImage.addEventListener('click', () => {
  dom.fileImageAttach.click();
});

dom.fileImageAttach.addEventListener('change', () => {
  attachImageFiles(dom.fileImageAttach.files);
  dom.fileImageAttach.value = '';
});

// Paste image from clipboard
dom.chatInput.addEventListener('paste', (e) => {
  const items = e.clipboardData?.items;
  if (!items) return;
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      e.preventDefault();
      const file = item.getAsFile();
      if (file) attachImageFiles([file]);
      return;
    }
  }
});

// Drag-and-drop images onto input area
const chatInputArea = document.getElementById('chat-input-area');
chatInputArea.addEventListener('dragover', (e) => {
  e.preventDefault();
  chatInputArea.classList.add('drag-over');
});
chatInputArea.addEventListener('dragleave', () => {
  chatInputArea.classList.remove('drag-over');
});
chatInputArea.addEventListener('drop', (e) => {
  e.preventDefault();
  chatInputArea.classList.remove('drag-over');
  if (e.dataTransfer?.files?.length) {
    attachImageFiles(e.dataTransfer.files);
  }
});

dom.btnSend.addEventListener('click', sendMessage);

dom.chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

dom.chatInput.addEventListener('input', autoResizeInput);

dom.chatMessages.addEventListener('scroll', () => {
  const el = dom.chatMessages;
  const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  state.userScrolledUp = !atBottom;
});

dom.modelSelect.addEventListener('change', () => {
  state.currentModel = dom.modelSelect.value;
  updateStatusBar();
});

dom.userName.addEventListener('change', async () => {
  state.userName = dom.userName.value.trim() || 'Gaëtan';
  if (state.currentSession) {
    await api.updateSession(state.currentSession, { user_name: state.userName });
  }
});

dom.sidebarToggle.addEventListener('click', () => {
  if (dom.sidebar.classList.contains('collapsed')) {
    openSidebar();
  } else {
    closeSidebar();
  }
});

// Backdrop tap closes sidebar on mobile
dom.sidebarBackdrop?.addEventListener('click', closeSidebar);

// Character editor close button + backdrop
dom.charEditorClose?.addEventListener('click', hideCharEditor);
dom.rightPanelBackdrop?.addEventListener('click', hideCharEditor);

// Character editor toggle button (mobile)
dom.btnCharEditor?.addEventListener('click', () => {
  if (dom.rightPanel.classList.contains('hidden')) {
    showCharEditor();
  } else {
    hideCharEditor();
  }
});

// matchMedia listener for orientation/fold changes
const mobileQuery = window.matchMedia('(max-width: 767px)');
mobileQuery.addEventListener('change', (e) => {
  if (e.matches) dom.sidebar.classList.add('collapsed');
  if (!e.matches) dom.sidebarBackdrop?.classList.add('hidden');
});

// Clean up right panel backdrop when exiting tablet layout
const tabletQuery = window.matchMedia('(max-width: 1023px)');
tabletQuery.addEventListener('change', (e) => {
  if (!e.matches) dom.rightPanelBackdrop?.classList.add('hidden');
});

dom.settingsToggle.addEventListener('click', () => {
  dom.settingsPanel.classList.toggle('hidden');
});

dom.settingTemp.addEventListener('input', () => {
  state.settings.temperature = parseFloat(dom.settingTemp.value);
  dom.tempVal.textContent = state.settings.temperature.toFixed(2);
});

dom.settingMaxtok.addEventListener('input', () => {
  state.settings.maxTokens = parseInt(dom.settingMaxtok.value, 10);
  dom.maxtokVal.textContent = state.settings.maxTokens || 'default';
});

dom.settingTopp.addEventListener('input', () => {
  const v = parseFloat(dom.settingTopp.value);
  state.settings.topP = v === 1 ? null : v;
  dom.toppVal.textContent = state.settings.topP !== null ? v.toFixed(2) : '—';
});

dom.settingTopk.addEventListener('input', () => {
  const v = parseInt(dom.settingTopk.value, 10);
  state.settings.topK = v === 0 ? null : v;
  dom.topkVal.textContent = state.settings.topK !== null ? v : '—';
});

dom.settingMinp.addEventListener('input', () => {
  const v = parseFloat(dom.settingMinp.value);
  state.settings.minP = v === 0 ? null : v;
  dom.minpVal.textContent = state.settings.minP !== null ? v.toFixed(2) : '—';
});

dom.settingReppen.addEventListener('input', () => {
  const v = parseFloat(dom.settingReppen.value);
  state.settings.repeatPenalty = v === 1 ? null : v;
  dom.reppenVal.textContent = state.settings.repeatPenalty !== null ? v.toFixed(2) : '—';
});

dom.settingFreqpen.addEventListener('input', () => {
  const v = parseFloat(dom.settingFreqpen.value);
  state.settings.frequencyPenalty = v === 0 ? null : v;
  dom.freqpenVal.textContent = state.settings.frequencyPenalty !== null ? v.toFixed(2) : '—';
});

dom.settingPrespen.addEventListener('input', () => {
  const v = parseFloat(dom.settingPrespen.value);
  state.settings.presencePenalty = v === 0 ? null : v;
  dom.prespenVal.textContent = state.settings.presencePenalty !== null ? v.toFixed(2) : '—';
});

dom.settingSeed.addEventListener('input', () => {
  const v = dom.settingSeed.value.trim();
  state.settings.seed = v ? parseInt(v, 10) : null;
  dom.seedVal.textContent = state.settings.seed !== null ? state.settings.seed : '—';
});

dom.forceLore.addEventListener('change', () => {
  state.settings.forceLore = dom.forceLore.checked;
});

dom.syspromptSelect.addEventListener('change', async () => {
  const id = dom.syspromptSelect.value;
  if (!id) {
    state.settings.systemPromptId = null;
    state.settings.systemPromptContent = '';
    dom.syspromptContent.value = '';
    dom.syspromptSave.disabled = true;
    dom.syspromptDelete.disabled = true;
    return;
  }
  state.settings.systemPromptId = id;
  const prompt = await api.getSystemPrompt(id);
  if (prompt) {
    state.settings.systemPromptContent = prompt.content;
    dom.syspromptContent.value = prompt.content;
  }
  dom.syspromptSave.disabled = false;
  dom.syspromptDelete.disabled = false;
});

dom.syspromptContent.addEventListener('input', () => {
  state.settings.systemPromptContent = dom.syspromptContent.value;
  dom.syspromptSave.disabled = false;
});

dom.syspromptSave.addEventListener('click', async () => {
  const content = dom.syspromptContent.value.trim();
  if (!content) return;
  try {
    if (state.settings.systemPromptId) {
      // Get the name from the selected option's text (strip the char count suffix)
      const selectedOption = dom.syspromptSelect.options[dom.syspromptSelect.selectedIndex];
      const nameWithSuffix = selectedOption ? selectedOption.textContent : state.settings.systemPromptId;
      const name = nameWithSuffix.replace(/\s*\(\d+ chars\)$/, '');
      await api.updateSystemPrompt(state.settings.systemPromptId, name, content);
    } else {
      const name = prompt('System prompt name:');
      if (!name) return;
      const saved = await api.createSystemPrompt(name, content);
      state.settings.systemPromptId = saved.id;
    }
    await loadSystemPrompts();
    if (state.settings.systemPromptId) {
      dom.syspromptSelect.value = state.settings.systemPromptId;
    }
  } catch (e) {
    console.error('Failed to save system prompt:', e);
  }
});

dom.syspromptDelete.addEventListener('click', async () => {
  if (!state.settings.systemPromptId) return;
  await api.deleteSystemPrompt(state.settings.systemPromptId);
  state.settings.systemPromptId = null;
  state.settings.systemPromptContent = '';
  dom.syspromptContent.value = '';
  dom.syspromptSave.disabled = true;
  dom.syspromptDelete.disabled = true;
  await loadSystemPrompts();
});

// ─── Chat Menu Popover ──────────────────────────────────────────────────────

function openChatMenu() {
  dom.chatMenuPopover.classList.remove('hidden');
  dom.btnChatMenu.classList.add('active');
}

function closeChatMenu() {
  dom.chatMenuPopover.classList.add('hidden');
  dom.btnChatMenu.classList.remove('active');
}

dom.btnChatMenu.addEventListener('click', (e) => {
  e.stopPropagation();
  dom.chatMenuPopover.classList.contains('hidden') ? openChatMenu() : closeChatMenu();
});

dom.chatMenuPopover.addEventListener('click', (e) => {
  if (e.target.closest('.menu-item:not(:disabled)')) closeChatMenu();
});

document.addEventListener('click', (e) => {
  if (!dom.chatMenuPopover.classList.contains('hidden') && !e.target.closest('#chat-menu-wrapper')) {
    closeChatMenu();
  }
});

dom.btnExportJson.addEventListener('click', exportConversationJson);
dom.btnExportMd.addEventListener('click', exportConversationMd);
dom.btnImportJson.addEventListener('click', () => dom.fileImportJson.click());
dom.fileImportJson.addEventListener('change', async () => {
  const file = dom.fileImportJson.files[0];
  if (file) await importConversationJson(file);
  dom.fileImportJson.value = '';
});

setupDropZone(dom.dropCharacter, dom.fileCharacter, api.uploadCharacter.bind(api), loadCharacters);
setupDropZone(dom.dropLore, dom.fileLore, api.uploadLorebook.bind(api), loadLorebooks);

dom.btnNewChat.addEventListener('click', newChat);
dom.btnResetSession.addEventListener('click', resetSession);
dom.inspectBack.addEventListener('click', closeInspect);
dom.charEditorReset.addEventListener('click', resetCharacterOverrides);

// ImageGen panel events
dom.btnGenerateImage.addEventListener('click', openImagenPanel);
dom.imagenClose.addEventListener('click', closeImagenPanel);
dom.imagenModeSelect.addEventListener('change', () => {
  dom.imagenCustomLabel.classList.toggle('hidden', dom.imagenModeSelect.value !== 'custom');
});
dom.btnImagenGenerate.addEventListener('click', generateImage);

// TTS autoplay setting
dom.settingTtsAutoplay.addEventListener('change', () => {
  state.tts.autoplay = dom.settingTtsAutoplay.checked;
  // Show iOS autoplay warning for browser mode
  if (dom.ttsAutoplayWarning) {
    dom.ttsAutoplayWarning.classList.toggle('hidden', !(state.tts.autoplay && state.tts.mode === 'browser'));
  }
});

// TTS mode toggle
dom.settingTtsMode.addEventListener('change', () => {
  state.tts.mode = dom.settingTtsMode.value;
  dom.ttsBrowserSettings.classList.toggle('hidden', state.tts.mode !== 'browser');
  dom.ttsServerSettings.classList.toggle('hidden', state.tts.mode !== 'server');
  stopTTS();
  updateTTSStatus();
  // Update autoplay warning visibility
  if (dom.ttsAutoplayWarning) {
    dom.ttsAutoplayWarning.classList.toggle('hidden', !(state.tts.autoplay && state.tts.mode === 'browser'));
  }
  // Re-render to show/hide TTS buttons
  renderChatMessages();
});

// Browser TTS preset change
dom.settingTtsBrowserPreset.addEventListener('change', () => {
  state.tts.browserPreset = dom.settingTtsBrowserPreset.value;
  state.tts.browserRawVoice = '';
  dom.settingTtsBrowserRaw.value = '';
});

// Raw voice override
dom.settingTtsBrowserRaw.addEventListener('change', () => {
  state.tts.browserRawVoice = dom.settingTtsBrowserRaw.value;
});

// ─── Boot ───────────────────────────────────────────────────────────────────

init();
