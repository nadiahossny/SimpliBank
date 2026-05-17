/* =========================================================
   SimpliBank — app.js
   
   This file contains ONLY:
     • UI helpers  (show/hide, format, toast)
     • API calls   (fetch requests to Flask/Python backend)
     • Screen rendering (fill DOM with data from the server)

   ALL banking logic lives in simplibank.py (Python).
   This file never does any calculations itself.
   ========================================================= */


/* ── State ── */
let currentUser = null;

const FEE_RATE    = 0.001;   // mirrors app.py — for preview only
const FEE_MINIMUM = 0.01;


/* =========================================================
   API LAYER
   Every function here is one HTTP call to Flask (Python).
   ========================================================= */

async function api(path, method = 'GET', body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body) opts.body = JSON.stringify(body);
  const res  = await fetch(path, opts);
  const data = await res.json();
  return data;   // always { ok, ...payload } or { ok, error }
}

/* Auth */
const apiRegister = (username, password, initial_balance) =>
  api('/api/register', 'POST', { username, password, initial_balance });

const apiLogin = (username, password) =>
  api('/api/login', 'POST', { username, password });

const apiLogout = () =>
  api('/api/logout', 'POST');

const apiMe = () =>
  api('/api/me');

/* Account */
const apiBalance = () =>
  api('/api/balance');

const apiDeposit = (amount) =>
  api('/api/deposit', 'POST', { amount });

const apiWithdraw = (amount) =>
  api('/api/withdraw', 'POST', { amount });

const apiTransfer = (recipient, amount) =>
  api('/api/transfer', 'POST', { recipient, amount });

const apiHistory = () =>
  api('/api/history');

const apiUsers = () =>
  api('/api/users');


/* =========================================================
   UI HELPERS
   ========================================================= */

function fmt(n) {
  return '$' + Number(n).toFixed(2);
}

function toast(msg, type = 'ok') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className   = 'toast ' + type;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 3000);
}

function showMsg(id, msg, type) {
  const el = document.getElementById(id);
  el.textContent   = msg;
  el.className     = 'msg ' + type;
  el.style.display = 'block';
  setTimeout(() => el.style.display = 'none', 4000);
}

function showTab(name) {
  const tabNames = ['dashboard', 'transfer', 'history', 'users'];
  document.querySelectorAll('.nav-tab').forEach((tab, i) =>
    tab.classList.toggle('active', tabNames[i] === name)
  );
  document.querySelectorAll('.screen').forEach(s =>
    s.classList.remove('active')
  );
  document.getElementById('screen-' + name).classList.add('active');

  if (name === 'dashboard') renderDashboard();
  if (name === 'history')   renderHistory();
  if (name === 'users')     renderUsers();
  if (name === 'transfer')  renderTransferPage();
}

function setLoggedIn(username) {
  currentUser = username;
  document.getElementById('topbar-pill').style.display   = 'flex';
  document.getElementById('topbar-avatar').textContent   = username.slice(0, 2).toUpperCase();
  document.getElementById('topbar-name').textContent     = username;
  document.getElementById('nav').style.display           = 'flex';
  document.getElementById('transfer-from').value         = username;
  showTab('dashboard');
}

function setLoggedOut() {
  currentUser = null;
  document.getElementById('topbar-pill').style.display = 'none';
  document.getElementById('nav').style.display         = 'none';
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById('screen-auth').classList.add('active');
}


/* =========================================================
   SCREEN RENDERERS
   (fetch from Python, then paint the DOM)
   ========================================================= */

async function renderDashboard() {
  const res = await apiBalance();
  if (!res.ok) { setLoggedOut(); return; }
  document.getElementById('balance-display').textContent = fmt(res.balance);
  document.getElementById('dash-username').textContent   = currentUser;
}

async function renderHistory() {
  const res  = await apiHistory();
  const list = document.getElementById('history-list');
  if (!res.ok || res.history.length === 0) {
    list.innerHTML = '<div class="history-empty">No transactions yet.</div>';
    return;
  }
  list.innerHTML = [...res.history].reverse().map(tx => {
    const isDeposit = tx.type === 'deposit';
    const d         = new Date(tx.timestamp * 1000);  // Python time() is seconds
    const timeStr   = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                      + ' · ' + d.toLocaleDateString();
    return `
      <div class="tx-item">
        <div class="tx-icon ${isDeposit ? 'dep' : 'wit'}">${isDeposit ? '+' : '−'}</div>
        <div class="tx-body">
          <div class="tx-type">${tx.type}</div>
          <div class="tx-time">${timeStr}</div>
        </div>
        <div class="tx-amount ${isDeposit ? 'dep' : 'wit'}">
          ${isDeposit ? '+' : '-'}${fmt(tx.amount)}
        </div>
      </div>`;
  }).join('');
}

async function renderUsers() {
  const res  = await apiUsers();
  const list = document.getElementById('users-list');
  if (!res.ok || res.users.length === 0) {
    list.innerHTML = '<div style="color:var(--muted);font-size:14px">No other users yet.</div>';
    return;
  }
  list.innerHTML = res.users.map(u => `
    <div class="user-item">
      <div class="user-avatar">${u.username.slice(0, 2).toUpperCase()}</div>
      <div>
        <div class="user-name">
          ${u.username}
          <span class="tag ${u.locked ? 'tag-locked' : 'tag-online'}">
            ${u.locked ? 'locked' : 'active'}
          </span>
        </div>
        <!-- Balance intentionally hidden from other users -->
        <div class="user-private">Balance private</div>
      </div>
      <div class="user-actions">
        <button class="mini-btn"
          onclick="quickTransfer('${u.username}')"
          ${u.locked ? 'disabled' : ''}>
          Send money
        </button>
      </div>
    </div>`
  ).join('');
}

async function renderTransferPage() {
  const res   = await apiUsers();
  const users = res.ok ? res.users : [];
  document.getElementById('transfer-users-list').innerHTML =
    users.map(u =>
      `<button class="mini-btn"
         onclick="document.getElementById('transfer-to').value='${u.username}'"
         ${u.locked ? 'disabled style="opacity:0.4"' : ''}>
         ${u.username}
       </button>`
    ).join('');
}

function quickTransfer(username) {
  showTab('transfer');
  document.getElementById('transfer-to').value = username;
  document.getElementById('transfer-amount').focus();
}


/* =========================================================
   FEE PREVIEW
   (client-side preview only — Python calculates the real fee)
   ========================================================= */

function updateFeePreview() {
  const amount  = parseFloat(document.getElementById('transfer-amount').value);
  const preview = document.getElementById('fee-preview');
  if (!amount || amount <= 0) { preview.style.display = 'none'; return; }

  const fee   = Math.max(FEE_MINIMUM, parseFloat((amount * FEE_RATE).toFixed(2)));
  const total = parseFloat((amount + fee).toFixed(2));

  preview.style.display = 'flex';
  document.getElementById('fee-send').textContent  = fmt(amount);
  document.getElementById('fee-fee').textContent   = fmt(fee);
  document.getElementById('fee-total').textContent = fmt(total);
}


/* =========================================================
   AUTH ACTIONS
   ========================================================= */

function switchAuth(mode) {
  document.getElementById('login-form').style.display    = mode === 'login'    ? 'block' : 'none';
  document.getElementById('register-form').style.display = mode === 'register' ? 'block' : 'none';
  document.getElementById('tab-login').classList.toggle('active',    mode === 'login');
  document.getElementById('tab-register').classList.toggle('active', mode === 'register');
}

async function doLogin() {
  const username = document.getElementById('login-user').value.trim();
  const password = document.getElementById('login-pass').value;
  const res      = await apiLogin(username, password);
  if (res.ok) {
    setLoggedIn(res.username);
    toast('Welcome back, ' + res.username + '!', 'ok');
  } else {
    showMsg('login-msg', res.error, 'error');
  }
}

async function doRegister() {
  const username        = document.getElementById('reg-user').value.trim();
  const password        = document.getElementById('reg-pass').value;
  const initial_balance = parseFloat(document.getElementById('reg-bal').value) || 0;
  const res             = await apiRegister(username, password, initial_balance);
  if (res.ok) {
    showMsg('reg-msg', res.message, 'success');
    setTimeout(() => switchAuth('login'), 1200);
    document.getElementById('login-user').value = username;
  } else {
    showMsg('reg-msg', res.error, 'error');
  }
}

async function doLogout() {
  await apiLogout();
  setLoggedOut();
  toast('Logged out successfully.', 'ok');
}


/* =========================================================
   BANKING ACTIONS
   ========================================================= */

async function doDeposit() {
  const amount = parseFloat(document.getElementById('dep-amount').value);
  const res    = await apiDeposit(amount);
  if (res.ok) {
    document.getElementById('balance-display').textContent = fmt(res.balance);
    document.getElementById('dep-amount').value = '';
    toast('Deposited ' + fmt(amount), 'ok');
  } else {
    showMsg('dep-msg', res.error, 'error');
  }
}

async function doWithdraw() {
  const amount = parseFloat(document.getElementById('wit-amount').value);
  const res    = await apiWithdraw(amount);
  if (res.ok) {
    document.getElementById('balance-display').textContent = fmt(res.balance);
    document.getElementById('wit-amount').value = '';
    toast('Withdrew ' + fmt(amount), 'ok');
  } else {
    showMsg('wit-msg', res.error, 'error');
  }
}

async function doTransfer() {
  const recipient = document.getElementById('transfer-to').value.trim();
  const amount    = parseFloat(document.getElementById('transfer-amount').value);
  const res       = await apiTransfer(recipient, amount);
  if (res.ok) {
    document.getElementById('transfer-amount').value     = '';
    document.getElementById('transfer-to').value         = '';
    document.getElementById('fee-preview').style.display = 'none';
    showMsg(
      'transfer-msg',
      `Sent ${fmt(res.amount)} to ${recipient} · Fee: ${fmt(res.fee)} · Total deducted: ${fmt(res.total)}`,
      'success'
    );
    toast('Transfer complete!', 'ok');
    renderTransferPage();
  } else {
    showMsg('transfer-msg', res.error, 'error');
  }
}


/* =========================================================
   KEYBOARD SHORTCUTS
   ========================================================= */

document.addEventListener('keydown', e => {
  if (e.key !== 'Enter') return;
  if (!document.getElementById('screen-auth').classList.contains('active')) return;
  if (document.getElementById('login-form').style.display !== 'none') doLogin();
  else doRegister();
});


/* =========================================================
   ON PAGE LOAD — check if already logged in (session alive)
   ========================================================= */

(async () => {
  const res = await apiMe();
  if (res.ok) setLoggedIn(res.username);
})();
