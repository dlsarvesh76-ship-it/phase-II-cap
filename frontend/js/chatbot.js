/**
 * Policy Info Website for Banking Clients
 * AI Chatbot Assistant Controller (chatbot.js)
 */

let activeChatPolicyId = null;
let activeChatPolicyName = null;

document.addEventListener('DOMContentLoaded', () => {
  initFloatingChatbot();
  initDedicatedChatPage();
});

/**
 * Initialize Floating Chatbot Widget (Present on public & client pages)
 */
function initFloatingChatbot() {
  const launcher = document.getElementById('chatbot-launcher');
  const windowEl = document.getElementById('chatbot-floating-window');
  const closeBtn = document.getElementById('chat-close-btn');
  const minimizeBtn = document.getElementById('chat-minimize-btn');
  const form = document.getElementById('chat-input-form');
  const inputEl = document.getElementById('chat-message-input');
  const chips = document.querySelectorAll('.suggestion-chip');

  if (!launcher || !windowEl) return;

  launcher.addEventListener('click', () => {
    windowEl.classList.toggle('show');
    if (windowEl.classList.contains('show') && inputEl) {
      inputEl.focus();
    }
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', () => windowEl.classList.remove('show'));
  }

  if (minimizeBtn) {
    minimizeBtn.addEventListener('click', () => windowEl.classList.remove('show'));
  }

  // Suggestion chips
  chips.forEach(chip => {
    chip.addEventListener('click', () => {
      const text = chip.textContent.trim();
      if (inputEl) {
        inputEl.value = text;
        submitChatMessage(text, 'chat-messages-container');
        inputEl.value = '';
      }
    });
  });

  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const query = inputEl.value.trim();
      if (!query) return;
      submitChatMessage(query, 'chat-messages-container');
      inputEl.value = '';
    });
  }
}

/**
 * Open Chatbot with Policy Context (from Policy Details page)
 */
function openChatbotWithContext(policyId, policyName) {
  activeChatPolicyId = policyId;
  activeChatPolicyName = policyName;

  const windowEl = document.getElementById('chatbot-floating-window');
  const badgeEl = document.getElementById('chat-context-banner');

  if (badgeEl) {
    badgeEl.innerHTML = `
      <span><i class="bi bi-tag-fill me-1"></i> Context: <strong>${sanitizeHtml(policyName)}</strong></span>
      <button class="btn btn-sm btn-link text-danger p-0 ms-2" id="btn-clear-chat-context" title="Clear context">
        <i class="bi bi-x-circle"></i>
      </button>
    `;
    badgeEl.style.display = 'flex';

    document.getElementById('btn-clear-chat-context').addEventListener('click', () => {
      activeChatPolicyId = null;
      activeChatPolicyName = null;
      badgeEl.style.display = 'none';
    });
  }

  if (windowEl) {
    windowEl.classList.add('show');
  }

  // Add contextual greeting
  const container = document.getElementById('chat-messages-container');
  if (container) {
    appendBotMessage(
      `I am ready to assist you regarding **${policyName}**. Ask me about eligibility, interest rates, tenure, or terms!`,
      container
    );
  }
}
window.openChatbotWithContext = openChatbotWithContext;

/**
 * Initialize Full Dedicated Chat Page (client/chatbot.html)
 */
async function initDedicatedChatPage() {
  const isDedicated = document.getElementById('dedicated-chat-page');
  if (!isDedicated) return;

  if (!requireAuth(['client'])) return;
  setupDashboardLayout('client');

  const urlParams = new URLSearchParams(window.location.search);
  const contextPolicyId = urlParams.get('policy_id');
  const policySelect = document.getElementById('chat-policy-selector');
  const form = document.getElementById('dedicated-chat-form');
  const inputEl = document.getElementById('dedicated-chat-input');
  const containerId = 'dedicated-messages-container';

  // Load Policies for Selector Dropdown
  try {
    const res = await window.api.policies.getAll({ limit: 100 });
    if (res && res.success && res.data) {
      const policies = Array.isArray(res.data) ? res.data : (res.data.policies || []);
      if (policySelect) {
        policies.forEach(p => {
          const opt = document.createElement('option');
          opt.value = p.policy_id;
          opt.textContent = `${p.policy_name} (${p.bank_name || 'Bank'})`;
          if (contextPolicyId && Number(contextPolicyId) === Number(p.policy_id)) {
            opt.selected = true;
            activeChatPolicyId = p.policy_id;
          }
          policySelect.appendChild(opt);
        });

        policySelect.addEventListener('change', () => {
          activeChatPolicyId = policySelect.value ? Number(policySelect.value) : null;
        });
      }
    }
  } catch (e) {
    console.warn('Error loading policies into chatbot dropdown:', e);
  }

  // Load History
  loadChatHistory(containerId);

  // Form submit
  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const query = inputEl.value.trim();
      if (!query) return;
      submitChatMessage(query, containerId);
      inputEl.value = '';
    });
  }

  // Quick suggestion chips on dedicated page
  document.querySelectorAll('.dedicated-suggestion-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const text = chip.textContent.trim();
      submitChatMessage(text, containerId);
    });
  });
}

/**
 * Load Past Chat History
 */
async function loadChatHistory(containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;

  try {
    const res = await window.api.chatbot.getHistory();
    if (res && res.success && res.data) {
      const history = Array.isArray(res.data) ? res.data : [];
      if (history.length > 0) {
        history.forEach(item => {
          appendUserMessage(item.query, container);
          appendBotMessage(item.response, container);
        });
      }
    }
  } catch (e) {
    // Non-fatal
  }
}

/**
 * Submit Message to AI Chatbot API
 */
async function submitChatMessage(query, containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;

  // 1. Render User Message Bubble
  appendUserMessage(query, container);

  // 2. Render Typing Indicator
  const typingId = 'typing-' + Date.now();
  const typingHtml = `
    <div id="${typingId}" class="message assistant">
      <div class="typing-indicator">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    </div>
  `;
  container.insertAdjacentHTML('beforeend', typingHtml);
  container.scrollTop = container.scrollHeight;

  try {
    const res = await window.api.chatbot.sendMessage(query, activeChatPolicyId);

    // Remove typing indicator
    const typingEl = document.getElementById(typingId);
    if (typingEl) typingEl.remove();

    if (res && res.success && res.data) {
      const responseText = res.data.response || 'I have analyzed your query with banking records.';
      appendBotMessage(responseText, container);
    } else {
      appendBotMessage(res ? res.message : 'Unable to connect with AI assistant at this moment.', container);
    }
  } catch (err) {
    const typingEl = document.getElementById(typingId);
    if (typingEl) typingEl.remove();
    appendBotMessage('An unexpected error occurred while communicating with the assistant.', container);
  }
}

/**
 * Append User Bubble
 */
function appendUserMessage(text, container) {
  const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const html = `
    <div class="message user">
      <div class="message-bubble">
        ${sanitizeHtml(text)}
      </div>
      <div class="message-time">${now}</div>
    </div>
  `;
  container.insertAdjacentHTML('beforeend', html);
  container.scrollTop = container.scrollHeight;
}

/**
 * Append Bot Bubble with Rich Formatting & Markdown Support
 */
function appendBotMessage(rawText, container) {
  const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const formattedContent = parseMarkdownLike(rawText);

  const html = `
    <div class="message assistant">
      <div class="message-bubble">
        <div class="small fw-bold text-primary mb-1 d-flex align-items-center gap-1">
          <i class="bi bi-robot text-warning"></i> AI Banking Advisor
        </div>
        ${formattedContent}
      </div>
      <div class="message-time">${now}</div>
    </div>
  `;
  container.insertAdjacentHTML('beforeend', html);
  container.scrollTop = container.scrollHeight;
}

/**
 * Simple Markdown-to-HTML parser for bot answers
 */
function parseMarkdownLike(text) {
  if (!text) return '';

  let sanitized = sanitizeHtml(text);

  // Bold **text**
  sanitized = sanitized.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

  // Bullet points
  const lines = sanitized.split('\n');
  let inList = false;
  let result = [];

  for (let line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith('•') || trimmed.startsWith('-') || trimmed.startsWith('*')) {
      if (!inList) {
        result.push('<ul class="mb-2 ps-3">');
        inList = true;
      }
      result.push(`<li>${trimmed.replace(/^[•\-*]\s*/, '')}</li>`);
    } else {
      if (inList) {
        result.push('</ul>');
        inList = false;
      }
      if (trimmed.startsWith('*Notice:') || trimmed.startsWith('Notice:') || trimmed.includes('educational and informational purposes')) {
        result.push(`<div class="message-disclaimer">${trimmed}</div>`);
      } else if (trimmed.length > 0) {
        result.push(`<p class="mb-2">${trimmed}</p>`);
      }
    }
  }

  if (inList) {
    result.push('</ul>');
  }

  return result.join('');
}
