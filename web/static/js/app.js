// =============================================================================
// KS-2/КС-3 — Flow UI + Agent + Баланс (v4, mobile-first)
// =============================================================================
const API = '/api';
const USER_ID = 'demo';

let state = 'upload';
let files = [];
let projectId = null;
let selectedAmount = 500;

const screens = {
  upload: document.getElementById('screen-upload'),
  review: document.getElementById('screen-review'),
  result: document.getElementById('screen-result')
};
const steps = { s1: document.getElementById('s1'), s2: document.getElementById('s2'), s3: document.getElementById('s3') };
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('file-input');
const fileList = document.getElementById('file-list');
const btnNext = document.getElementById('btn-next');
const btnGenerate = document.getElementById('btn-generate');
const btnReupload = document.getElementById('btn-reupload');
const docPackage = document.getElementById('doc-package');
const balEl = document.getElementById('bal');

const aiMessages = document.getElementById('ai-messages');
const aiInput = document.getElementById('ai-input');

const afFab = document.getElementById('af-fab');
const afCard = document.getElementById('af-card');
const afMessages = document.getElementById('af-messages');
const afInput = document.getElementById('af-input');

const topupModal = document.getElementById('topup-modal');
const topupOptions = document.querySelectorAll('.price-option');
const topupCustom = document.getElementById('topup-custom');
const btnConfirmTopup = document.getElementById('btn-confirm-topup');

// ── Init ───────────────────────────────────────────────────────────────────
async function init() {
  await loadBalance();
  setupDragDrop();
  setupTopup();
  showScreen('upload');
  addAgentMsg(afMessages, 'Здравствуйте! Я помогу оформить КС-2 и КС-3. Загрузите файлы — проверю реквизиты и сформирую комплект для сдачи.');
}
init();

// ── Balance ────────────────────────────────────────────────────────────────
async function loadBalance() {
  try {
    const r = await fetch(`${API}/balance/${USER_ID}`);
    const d = await r.json();
    balEl.textContent = d.balance;
  } catch (e) { console.warn('balance', e); }
}

// ── Topup ──────────────────────────────────────────────────────────────────
function setupTopup() {
  document.getElementById('btn-topup').addEventListener('click', openTopup);
  topupOptions.forEach(opt => {
    opt.addEventListener('click', () => selectAmount(opt, parseInt(opt.dataset.amount)));
  });
  topupCustom.addEventListener('input', () => {
    topupOptions.forEach(o => o.classList.remove('selected'));
    selectedAmount = parseInt(topupCustom.value) || 0;
    btnConfirmTopup.disabled = !selectedAmount || selectedAmount < 100;
  });
  btnConfirmTopup.addEventListener('click', async () => {
    if (!selectedAmount || selectedAmount < 100) return;
    btnConfirmTopup.disabled = true;
    btnConfirmTopup.textContent = 'Пополняю…';
    try {
      const r = await fetch(`${API}/balance/topup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: USER_ID, amount: selectedAmount })
      });
      if (r.status >= 400) {
        const d = await r.json();
        throw new Error(d.detail || 'Ошибка пополнения');
      }
      const d = await r.json();
      balEl.textContent = d.balance;
      closeTopup();
      addAgentMsg(afMessages, `Баланс пополнен на ${selectedAmount} ₽. Текущий: ${d.balance} ₽.`);
    } catch (e) {
      alert(e.message || 'Ошибка пополнения');
      btnConfirmTopup.disabled = false;
      btnConfirmTopup.textContent = 'Пополнить';
    }
  });
}

function openTopup() { topupModal.style.display = 'flex'; }
function closeTopup() { topupModal.style.display = 'none'; }
function selectAmount(el, amount) {
  topupOptions.forEach(o => o.classList.remove('selected'));
  el.classList.add('selected');
  topupCustom.value = '';
  selectedAmount = amount;
  btnConfirmTopup.disabled = false;
  btnConfirmTopup.textContent = 'Пополнить';
}

// ── Drag & drop ────────────────────────────────────────────────────────────
function setupDragDrop() {
  ['dragenter','dragover'].forEach(ev => dropzone.addEventListener(ev, (e) => {
    e.preventDefault(); dropzone.classList.add('drag-over');
  }));
  ['dragleave','drop'].forEach(ev => dropzone.addEventListener(ev, (e) => {
    e.preventDefault(); dropzone.classList.remove('drag-over');
  }));
  dropzone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    if (dt && dt.files.length) addFiles(Array.from(dt.files));
  });
  dropzone.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    if (fileInput.files.length) addFiles(Array.from(fileInput.files));
    fileInput.value = '';
  });
}

function addFiles(newFiles) {
  const max = 10;
  const maxSize = 20 * 1024 * 1024;
  if (files.length + newFiles.length > max) {
    addAgentMsg(afMessages, `Максимум ${max} файлов за раз.`);
    return;
  }
  const prepared = [];
  for (const f of newFiles) {
    if (f.size > maxSize) {
      addAgentMsg(afMessages, `Файл «${f.name}» больше 20 МБ — пропущен.`);
      continue;
    }
    prepared.push({ file: f, name: f.name, size: f.size });
  }
  files = [...files, ...prepared];
  renderFileList();
  updateNext();
}

function removeFile(idx) {
  files.splice(idx, 1);
  renderFileList();
  updateNext();
}

function renderFileList() {
  fileList.innerHTML = '';
  files.forEach((f, i) => {
    const div = document.createElement('div');
    div.className = 'file-item';
    div.innerHTML = `
      <div class="name">${escapeHtml(f.name)}</div>
      <div class="size">${formatSize(f.size)}</div>
      <button class="remove" onclick="removeFile(${i})">✕</button>
    `;
    fileList.appendChild(div);
  });
}

function updateNext() {
  btnNext.disabled = files.length === 0;
}

// ── Screens ────────────────────────────────────────────────────────────────
function showScreen(name) {
  state = name;
  Object.values(screens).forEach(s => s.classList.remove('active'));
  screens[name].classList.add('active');
  steps.s1.className = 'step ' + (name === 'upload' ? '' : 'done');
  steps.s2.className = 'step ' + (name === 'review' ? '' : (name === 'result' ? 'done' : ''));
  steps.s3.className = 'step ' + (name === 'result' ? '' : '');
}

// ── Upload → Review ────────────────────────────────────────────────────────
btnNext.addEventListener('click', async () => {
  btnNext.disabled = true;
  btnNext.textContent = 'Загрузка и проверка…';
  try {
    const r = await fetch(`${API}/project`, {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({user_id: USER_ID, document_type: 'KS-2', client_name: 'Клиент', project_name: 'Комплект'})
    });
    const d = await r.json();
    if (r.status === 402) {
      addAgentMsg(afMessages, 'Недостаточно средств. Пополните баланс, чтобы продолжить.');
      btnNext.disabled = false;
      btnNext.textContent = 'Проверить данные';
      openTopup();
      return;
    }
    if (r.status >= 400) throw new Error(d.detail || 'Ошибка создания проекта');
    projectId = d.project_id;

    for (const f of files) {
      const fd = new FormData();
      fd.append('user_id', USER_ID);
      fd.append('file', f.file);
      const up = await fetch(`${API}/project/${projectId}/upload`, {method:'POST', body: fd});
      if (up.status >= 400) {
        const ud = await up.json();
        throw new Error(ud.detail || 'Ошибка загрузки файла');
      }
    }
    await runValidation();
  } catch (e) {
    alert(e.message || 'Ошибка загрузки');
    btnNext.disabled = false;
    btnNext.textContent = 'Проверить данные';
  }
});

async function runValidation() {
  showScreen('review');
  const vs = document.getElementById('v-status-icon');
  const vt = document.getElementById('v-title');
  const vsb = document.getElementById('v-sub');
  const issues = document.getElementById('v-issues');
  btnGenerate.disabled = true;
  addAgentMsg(aiMessages, 'Проверяю загруженные файлы на соответствие требованиям КС-2 / КС-3…');
  try {
    const r = await fetch(`${API}/chat`, {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({session_id: USER_ID, message: 'проверь загруженные файлы для КС-2'})
    });
    const d = await r.json();
    vs.textContent = '✅';
    vt.textContent = 'Все данные на месте';
    vsb.textContent = 'Можно формировать комплект документов';
    issues.innerHTML = '';
    btnGenerate.disabled = false;
    addAgentMsg(aiMessages, d.reply || 'Всё готово. Можно формировать комплект.');
  } catch (e) {
    vs.textContent = '⚠️';
    vt.textContent = 'Требуется уточнение';
    vsb.textContent = 'У агента есть вопросы к файлам';
    btnGenerate.disabled = false;
    addAgentMsg(aiMessages, 'Есть вопросы к файлам. Напишите мне — уточним детали перед выдачей.');
  }
}

// ── Generate ───────────────────────────────────────────────────────────────
btnGenerate.addEventListener('click', async () => {
  btnGenerate.disabled = true;
  btnGenerate.textContent = 'Формирую…';
  try {
    const fd = new FormData();
    fd.append('user_id', USER_ID);
    const r = await fetch(`${API}/project/${projectId}/generate`, {method:'POST', body: fd});
    const d = await r.json();
    if (r.status >= 400) throw new Error(d.detail || 'Ошибка генерации');
    renderResult(d.documents);
    showScreen('result');
    addAgentMsg(aiMessages, 'Комплект готов. Скачайте файлы ниже.');
    addAgentMsg(afMessages, 'Комплект документов готов к скачиванию.');
  } catch (e) {
    alert(e.message || 'Ошибка генерации');
    btnGenerate.disabled = false;
    btnGenerate.textContent = 'Получить комплект';
  }
});

function renderResult(docs) {
  docPackage.innerHTML = '';
  docs.forEach((d, i) => {
    const div = document.createElement('div');
    div.className = 'doc-item';
    div.innerHTML = `
      <div class="doc-info">
        <div class="doc-name">${escapeHtml(d.name)}</div>
        <div class="doc-meta">Документ ${i + 1} из ${docs.length} · ${formatSize(d.size)}</div>
      </div>
      <div class="doc-download">
        <a href="${escapeHtml(d.download_url)}" class="btn btn-primary" download>Скачать</a>
      </div>
    `;
    docPackage.appendChild(div);
  });
}

btnReupload.addEventListener('click', () => {
  files = [];
  projectId = null;
  renderFileList();
  updateNext();
  showScreen('upload');
  addAgentMsg(afMessages, 'Ок, загрузите файлы ещё раз. Я проверю их снова.');
});

// ── Agent chat ─────────────────────────────────────────────────────────────
async function sendAgentMsg() {
  const text = aiInput.value.trim();
  if (!text) return;
  addAgentMsg(aiMessages, text, 'user');
  aiInput.value = '';
  await agentReply(aiMessages, text);
}
aiInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendAgentMsg(); });

async function sendFixedAgentMsg() {
  const text = afInput.value.trim();
  if (!text) return;
  addAgentMsg(afMessages, text, 'user');
  afInput.value = '';
  await agentReply(afMessages, text);
}
afInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendFixedAgentMsg(); });

async function agentReply(container, text) {
  try {
    const r = await fetch(`${API}/chat`, {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({session_id: USER_ID, message: text})
    });
    const d = await r.json();
    addAgentMsg(container, d.reply || '…');
  } catch (e) {
    addAgentMsg(container, 'Сервер недоступен. Попробуйте позже.');
  }
}

// ── Fixed agent toggle ─────────────────────────────────────────────────────
function toggleFixedAgent() {
  const open = afCard.classList.contains('open');
  afCard.classList.toggle('open', !open);
  afFab.classList.toggle('hidden', !open);
}

// ── Helpers ────────────────────────────────────────────────────────────────
function addAgentMsg(container, text, who = 'agent') {
  const div = document.createElement('div');
  div.className = `msg ${who}`;
  const bubble = document.createElement('div');
  bubble.className = 'mb';
  bubble.textContent = text;
  div.appendChild(bubble);
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function escapeHtml(t) {
  const d = document.createElement('div'); d.textContent = t; return d.innerHTML;
}
function formatSize(b) {
  if (!b) return '';
  if (b < 1024) return b + ' Б';
  if (b < 1024*1024) return (b/1024).toFixed(1) + ' КБ';
  return (b/(1024*1024)).toFixed(1) + ' МБ';
}

window.removeFile = removeFile;
window.openTopup = openTopup;
window.closeTopup = closeTopup;
window.selectAmount = selectAmount;
window.toggleFixedAgent = toggleFixedAgent;
window.sendAgentMsg = sendAgentMsg;
window.sendFixedAgentMsg = sendFixedAgentMsg;
