/* RPBot — Vanilla Web UI
 * No frameworks, no build step, no external dependencies.
 */

// ─── State ──────────────────────────────────────────────────────────────────

const state = {
  characters: [],       // CharacterSummary[]
  currentCharacter: null, // { id, uuid, name, data, ... }
  currentSession: null, // session_id string
  currentModel: '',     // model id
  userName: 'Gaëtan',
  messages: [],         // { role, content }[]
  exchanges: [],        // inspectData[] — one per assistant response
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
  dropCharacter:    $('#drop-character'),
  fileCharacter:    $('#file-character'),
  dropLore:         $('#drop-lore'),
  fileLore:         $('#file-lore'),
  sidebarToggle:  $('#sidebar-toggle'),
  sidebar:        $('#sidebar'),
  statusConn:     $('#status-connection'),
  statusModel:    $('#status-model'),
  statusSession:  $('#status-session'),
  inspectPanel:   $('#inspect-panel'),
  inspectClose:   $('#inspect-close'),
  inspectMeta:    $('#inspect-meta'),
  inspectSysprompt: $('#inspect-sysprompt'),
  inspectLore:    $('#inspect-lore'),
  inspectContext: $('#inspect-context'),
  inspectUserMsg: $('#inspect-user-msg'),
  inspectBotResp: $('#inspect-bot-resp'),
};

// ─── API Layer ──────────────────────────────────────────────────────────────

const API_BASE = window.location.origin;

const api = {
  async getHealth() {
    const r = await fetch(`${API_BASE}/health`);
    return r.ok;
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

  async updateSession(id, fields) {
    const r = await fetch(`${API_BASE}/v1/sessions/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fields),
    });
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

function formatMessage(text) {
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

    header.appendChild(btnGroup);
  }

  div.appendChild(header);

  const body = document.createElement('div');
  body.className = 'msg-body';
  body.innerHTML = formatMessage(content);
  div.appendChild(body);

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

  const textarea = document.createElement('textarea');
  textarea.className = 'msg-edit-textarea';
  textarea.value = msg.content;
  textarea.rows = Math.max(3, msg.content.split('\n').length);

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
    lines.push(`### ${label}`);
    lines.push('');
    lines.push(msg.content);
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
        mdLines.push(`**[${cm.role}]**`, '', cm.content, '');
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
    state.exchanges = (data.exchanges || []).map(ex => ({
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
    }));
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
  dom.btnNewChat.disabled = !state.currentCharacter;
  dom.btnResetSession.disabled = !state.currentSession;
  const hasMessages = state.messages.length > 0;
  dom.btnExportJson.disabled = !hasMessages;
  dom.btnExportMd.disabled = !hasMessages;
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

  renderCharacterList();
  state.messages = [];
  state.exchanges = [];
  state.currentSession = null;
  closeInspect();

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
  state.exchanges = (session.exchanges || []).map((ex, i) => ({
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
  }));

  closeInspect();
  renderChatMessages();
  updateStatusBar();
  await refreshSessions();
}

async function refreshSessions() {
  if (!state.currentCharacter) return;
  const sessions = await api.getSessions(state.currentCharacter.uuid);
  renderSessionList(sessions);
}

async function sendMessage() {
  const text = dom.chatInput.value.trim();
  if (!text || state.isStreaming || !state.currentCharacter) return;

  // Add user message
  state.messages.push({ role: 'user', content: text });
  appendMessageBubble('user', text);
  dom.chatInput.value = '';
  autoResizeInput();
  scrollToBottom(true);

  state.isStreaming = true;
  setInputEnabled(false);
  showTypingIndicator();

  try {
    // Only send the latest user message — server handles history via session
    const outMessages = [{ role: 'user', content: text }];

    const response = await api.chatStream(
      state.currentCharacter.uuid,
      outMessages,
      { sessionId: state.currentSession }
    );

    removeTypingIndicator();

    // Create assistant bubble for streaming — assign next exchange index
    const exchangeIdx = state.exchanges.length;
    const assistantContent = { text: '' };
    const bubble = appendMessageBubble('assistant', '', exchangeIdx);
    const bodyEl = bubble.querySelector('.msg-body');

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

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

    // Fetch the full exchange record from the server (includes assembled prompt + LLM params)
    let serverExchange = null;
    if (state.currentSession) {
      try {
        const sess = await api.getSession(state.currentSession);
        if (sess && sess.exchanges && sess.exchanges.length) {
          serverExchange = sess.exchanges[sess.exchanges.length - 1];
        }
      } catch (_) { /* non-critical */ }
    }

    state.exchanges.push({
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
    });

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
        return `<div class="inspect-msg"><span class="inspect-role ${roleClass}">${m.role}</span>${tokBadge}\n${escapeHtml(m.content)}</div>`;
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

  // Load characters
  await loadCharacters();

  // Load lorebooks for settings
  await loadLorebooks();

  // Load system prompts
  await loadSystemPrompts();

  // Initial empty state
  renderChatMessages();
  setInputEnabled(false);
}

// ─── Event Listeners ────────────────────────────────────────────────────────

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
  dom.sidebar.classList.toggle('collapsed');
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
      await api.updateSystemPrompt(state.settings.systemPromptId, state.settings.systemPromptId, content);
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
dom.inspectClose.addEventListener('click', closeInspect);

// ─── Boot ───────────────────────────────────────────────────────────────────

init();
