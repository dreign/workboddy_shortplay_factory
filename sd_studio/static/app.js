/* 短剧产线控制台 · 无限画布前端（无依赖） */
const Q0 = new URLSearchParams(location.search);
const S = {
  pid: null,
  data: null,
  projects: [],
  scale: 1, tx: 60, ty: 60,
  sel: null,          // 选中的镜头 code
  tab: Q0.get('tab') || 'prompt',
  edit: {},           // 抽屉里正在编辑的字段
  lastJson: '',
  busy: {},
  pendingFit: true,
  mode: ((Q0.get('mode') || localStorage.getItem('studio.mode')) === 'web' ? 'web' : 'canvas'),
  webPlay: null,      // Web 视图里正在播放的镜头，刷新后恢复进度
  touched: false,     // 用户是否手动缩放过：手动后不再自动重新适配
  treeOpen: (Q0.get('tree') === '1')
    || localStorage.getItem('studio.tree') === '1',
  sideOpen: Q0.get('side') === '1' ? true
    : (Q0.get('side') === '0' ? false : localStorage.getItem('studio.side') !== '0'),
  rt: { openEps: new Set(), openKinds: new Set(['character', 'scene', 'prop']), filter: '' },
  selAsset: null,     // 选中的素材 id（抽屉「素材」页）
  guideOpen: Q0.get('guide') === 'hide' ? false
    : (Q0.get('guide') ? true : localStorage.getItem('studio.guide') !== '0'),
  guideFold: Q0.get('guide') === 'fold' ? true : localStorage.getItem('studio.guidefold') === '1',
  // 素材 ingest：剧本正文 + 体检结果按集缓存，切集只补一次请求
  scriptEp: Number(Q0.get('ep')) || null,
  scriptDocs: {},
  qc: null,
  qcCat: Q0.get('cat') || '',      // 深链：?cat=style&sev=warn&ep=6&line=1
  qcSev: Q0.get('sev') || '',
  qcEpOnly: Q0.get('eponly') === '1',
  qcJump: Number(Q0.get('line')) || 0,
  run: null,          // 一键直出：当前/最近一条流水线
  runTimer: null,
  cardTab: {},        // 分镜卡片当前 tab（首帧/预览/生产），轮询刷新后保持
  qview: null,        // 左下角队列：本机所有提交给 ComfyUI 的任务
  // 画布视口历史：移植自 Toonflow 的 undo/redo 思路，只快照 {scale,tx,ty}，不存节点数据
  viewHist: [], viewIdx: -1,
};

const $ = (s) => document.querySelector(s);
const el = (tag, cls, html) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (html != null) n.innerHTML = html;
  return n;
};
const esc = (s) => String(s == null ? '' : s)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmtBytes = (n) => !n ? '-' : (n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.round(n / 1024) + ' KB');
const fmtSec = (n) => {
  if (n == null) return '-';
  n = Math.max(0, Math.round(n));
  if (n >= 3600) return Math.floor(n / 3600) + 'h' + Math.round((n % 3600) / 60) + 'm';
  if (n >= 60) return Math.floor(n / 60) + 'm' + (n % 60 ? Math.round(n % 60) + 's' : '');
  return n + 's';
};
const fmtDur = (n) => !n ? '-' : n >= 3600 ? (n / 3600).toFixed(1) + 'h'
  : n >= 60 ? Math.round(n / 60) + 'm' : Math.round(n) + 's';
const short = (s, n) => (s || '').length > n ? s.slice(0, n) + '…' : (s || '');

async function api(path, opts = {}) {
  const o = Object.assign({ headers: {} }, opts);
  if (o.body && typeof o.body !== 'string') {
    o.headers['Content-Type'] = 'application/json';
    o.body = JSON.stringify(o.body);
  }
  const r = await fetch(path, o);
  const t = await r.text();
  let d;
  try { d = JSON.parse(t); } catch (e) { d = { ok: false, error: t.slice(0, 200) }; }
  if (!r.ok || d.ok === false) throw new Error(d.error || ('HTTP ' + r.status));
  return d;
}

let toastTimer = null;
function toast(msg, isErr) {
  const t = $('#toast');
  t.textContent = msg;
  t.className = 'toast' + (isErr ? ' err' : '');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add('hidden'), isErr ? 6000 : 2600);
}

/* ---------------- 画布变换 ---------------- */
function applyTransform() {
  const st = $('#stage');
  st.style.transform = `translate(${S.tx}px, ${S.ty}px) scale(${S.scale})`;
  $('#zoom-label').textContent = Math.round(S.scale * 100) + '%';
  const vp = $('#viewport');
  const g = 26 * S.scale;
  vp.style.backgroundSize = `${g}px ${g}px`;
  vp.style.backgroundPosition = `${S.tx}px ${S.ty}px`;
}

/* 视口历史 + 按项目持久化：Toonflow useCanvasHistory 的轻量版。
   本系统画布是只读投影（节点位置由数据算出），没有可拖节点，所以只快照视口；
   快照结构小、无运行态字段，100 步上限，切项目各自恢复。 */
const VIEW_HIST_MAX = 100;
let viewSaveTimer = null;
let wheelCommitTimer = null;
function viewKey() { return 'studio.view:' + (S.pid || 'global'); }
function currentView() { return { scale: S.scale, tx: S.tx, ty: S.ty }; }
function sameView(a, b) {
  return !!a && !!b && Math.abs(a.scale - b.scale) < 1e-4
    && Math.abs(a.tx - b.tx) < 0.5 && Math.abs(a.ty - b.ty) < 0.5;
}
function persistView() {
  clearTimeout(viewSaveTimer);
  viewSaveTimer = setTimeout(() => {
    try { localStorage.setItem(viewKey(), JSON.stringify(currentView())); } catch (e) { /* 隐私模式忽略 */ }
  }, 250);
}
function commitView() {
  const v = currentView();
  if (sameView(S.viewHist[S.viewIdx], v)) return;
  S.viewHist = S.viewHist.slice(0, S.viewIdx + 1);
  S.viewHist.push(v);
  if (S.viewHist.length > VIEW_HIST_MAX) S.viewHist.shift();
  S.viewIdx = S.viewHist.length - 1;
  persistView();
}
function commitViewSoon() {
  clearTimeout(wheelCommitTimer);
  wheelCommitTimer = setTimeout(commitView, 220);
}
function restoreView() {
  try {
    const raw = localStorage.getItem(viewKey());
    if (!raw) return false;
    const v = JSON.parse(raw);
    if (!v || !isFinite(v.scale) || !isFinite(v.tx) || !isFinite(v.ty)) return false;
    S.scale = Math.min(2.2, Math.max(0.18, v.scale));
    S.tx = v.tx; S.ty = v.ty;
    S.touched = true;        // 恢复的视口是用户手动调过的，别让自动 fit 抢镜头
    S.pendingFit = false;
    S.viewHist = [currentView()]; S.viewIdx = 0;
    applyTransform();
    return true;
  } catch (e) { return false; }
}
function moveView(didx) {
  const i = S.viewIdx + didx;
  if (i < 0 || i >= S.viewHist.length) return;
  S.viewIdx = i;
  const v = S.viewHist[i];
  S.scale = v.scale; S.tx = v.tx; S.ty = v.ty;
  S.touched = true;
  applyTransform();
  persistView();
}

function zoomAt(cx, cy, factor) {
  const ns = Math.min(2.2, Math.max(0.18, S.scale * factor));
  const k = ns / S.scale;
  S.tx = cx - (cx - S.tx) * k;
  S.ty = cy - (cy - S.ty) * k;
  S.scale = ns;
  applyTransform();
}

function fitToView() {
  const st = $('#stage');
  const cards = st.querySelectorAll('.card, .asset, .band');
  if (!cards.length) return;
  let x1 = 1e9, y1 = 1e9, x2 = -1e9, y2 = -1e9;
  cards.forEach((c) => {
    const l = parseFloat(c.style.left) || 0;
    const t = parseFloat(c.style.top) || 0;
    x1 = Math.min(x1, l); y1 = Math.min(y1, t);
    x2 = Math.max(x2, l + c.offsetWidth);
    y2 = Math.max(y2, t + c.offsetHeight);
  });
  const vw = $('#viewport').clientWidth, vh = $('#viewport').clientHeight;
  const pad = 60;
  const padBottom = 126;  // 给底部胶片条留位
  const k = Math.min((vw - pad * 2) / (x2 - x1), (vh - pad - padBottom) / (y2 - y1), 1.4);
  // 多集项目整片高度上万像素，缩到 10% 只剩色块；低于可读阈值就锚定左上，让用户按集滚动
  const MIN_K = 0.34;
  S.scale = Math.max(MIN_K, k);
  if (k < MIN_K) {
    S.tx = pad - x1 * S.scale;
    S.ty = pad - y1 * S.scale;
  } else {
    S.tx = (vw - (x2 - x1) * S.scale) / 2 - x1 * S.scale;
    S.ty = pad - y1 * S.scale + Math.max(0, (vh - pad - padBottom - (y2 - y1) * S.scale) / 2);
  }
  applyTransform();
}

function bindCanvas() {
  const vp = $('#viewport');
  let drag = null;
  vp.addEventListener('mousedown', (e) => {
    if (e.target.closest('.card, .asset, .filmstrip, .zoom, button')) return;
    drag = { x: e.clientX, y: e.clientY, tx: S.tx, ty: S.ty };
    S.touched = true;
    vp.classList.add('dragging');
  });
  window.addEventListener('mousemove', (e) => {
    if (!drag) return;
    S.tx = drag.tx + (e.clientX - drag.x);
    S.ty = drag.ty + (e.clientY - drag.y);
    applyTransform();
  });
  window.addEventListener('mouseup', () => {
    if (drag) commitView();
    drag = null; vp.classList.remove('dragging');
  });
  vp.addEventListener('wheel', (e) => {
    e.preventDefault();
    S.touched = true;
    const r = vp.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, e.deltaY < 0 ? 1.12 : 1 / 1.12);
    commitViewSoon();          // 连续滚轮合并为一条历史，不刷屏
  }, { passive: false });
  document.querySelectorAll('[data-zoom]').forEach((b) => {
    b.addEventListener('click', () => {
      const r = vp.getBoundingClientRect();
      S.touched = true;
      zoomAt(r.width / 2, r.height / 2, b.dataset.zoom === '+' ? 1.2 : 1 / 1.2);
      commitView();
    });
  });
  $('#btn-fit').addEventListener('click', () => { S.touched = false; fitToView(); commitView(); });

  // 全站悬停大图：分镜缩略、参考槽、素材卡、胶片条、抽帧小图、视频封面——
  // 只要是小尺寸的 img/video，停上去就浮出大图。优先级 data-full（有"更清晰的
  // 那张"，比如视频给封面帧）> 元素自身 src。绑定在 document 上，重渲染存活；
  // 浮层 pointer-events:none，不挡点击与拖拽。
  const hv = $('#hover-view');
  let hvEl = null;                       // 当前正在展示的源元素
  const moveHv = (e) => {
    const w = hv.offsetWidth || 340;
    const h = hv.offsetHeight || 600;
    const pad = 14;
    let x = e.clientX + pad, y = e.clientY - 40;
    if (x + w > innerWidth - 8) x = e.clientX - w - pad;   // 右边放不下翻到左侧
    if (x < 8) x = 8;
    y = Math.min(Math.max(8, y), innerHeight - h - 8);
    hv.style.left = x + 'px';
    hv.style.top = y + 'px';
  };
  const hideHv = () => {
    hv.classList.add('hidden');
    hv.dataset.for = '';
    hvEl = null;
  };
  document.addEventListener('mouseover', (e) => {
    const el = e.target.closest('[data-full], img, video');
    let src = null;
    if (el) {
      if (el.dataset && el.dataset.full) {
        src = el.dataset.full;
      } else if (el.tagName === 'IMG') {
        // 本身已经够大的图（抽屉大图区、跑马灯大图）不再放大；图标类小图不放大
        if (el.clientWidth >= 320 || (el.naturalWidth && el.naturalWidth < 48)) {
          if (!hv.classList.contains('hidden')) hideHv();
          return;
        }
        src = el.currentSrc || el.src;
      } else if (el.tagName === 'VIDEO') {
        src = el.poster || (el.dataset || {}).full || '';
      }
    }
    if (!src) { if (!hv.classList.contains('hidden')) hideHv(); return; }
    if (hvEl === el && !hv.classList.contains('hidden')) { moveHv(e); return; }
    if (hv.dataset.for !== src) {          // 同 src 不重设，避免图片闪烁
      hv.dataset.for = src;
      hv.innerHTML = `<img src="${esc(src)}" alt="">`;
    }
    hvEl = el;
    hv.classList.remove('hidden');
    moveHv(e);
  });
  document.addEventListener('mousemove', (e) => {
    if (!hv.classList.contains('hidden')) moveHv(e);
  });
  document.addEventListener('mouseout', (e) => {
    if (!hvEl) return;
    if (e.target === hvEl || hvEl.contains(e.target)) {
      // 离开当前源元素（relatedTarget 不在它里面）才收
      if (!e.relatedTarget || !hvEl.contains(e.relatedTarget)) hideHv();
    }
  });
  document.addEventListener('mousedown', hideHv);
  window.addEventListener('keydown', (e) => {
    if (e.target.matches('input,textarea,select')) return;
    if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) {
      e.preventDefault(); moveView(e.shiftKey ? 1 : -1); return;
    }
    if ((e.ctrlKey || e.metaKey) && (e.key === 'y' || e.key === 'Y')) {
      e.preventDefault(); moveView(1); return;
    }
    if (e.key === '0' && S.mode === 'canvas') { fitToView(); commitView(); }
    if ((e.key === '+' || e.key === '=') && S.mode === 'canvas') { zoomAt(innerWidth / 2, innerHeight / 2, 1.15); commitView(); }
    if (e.key === '-' && S.mode === 'canvas') { zoomAt(innerWidth / 2, innerHeight / 2, 1 / 1.15); commitView(); }
    if (e.key === 'v' || e.key === 'V') setMode(S.mode === 'web' ? 'canvas' : 'web');
    if (e.key === 't' || e.key === 'T') toggleTree();
    if (e.key === 'r' || e.key === 'R') toggleSide();
    if (e.key === 'Escape') closeDrawer();
  });
}

/* ---------------- 呈现模式：无限画布 / Web 视图 ---------------- */
function setMode(m) {
  if (m !== 'canvas' && m !== 'web') return;
  S.mode = m;
  try { localStorage.setItem('studio.mode', m); } catch (e) { /* 隐私模式忽略 */ }
  document.body.dataset.mode = m;
  document.querySelectorAll('#mode-switch button').forEach((b) => {
    b.classList.toggle('on', b.dataset.mode === m);
  });
  const hint = $('#hint');
  if (hint) {
    hint.textContent = m === 'web'
      ? 'Web 视图 · 滚动浏览 · 点镜头行看详情 · 按 V 回到画布'
      : '滚轮缩放 · 拖拽平移 · 点卡片看详情 · 按 V 切到 Web 视图';
  }
  if (!S.data) return;
  renderView();
  renderTree();
  if (m === 'canvas' && S.pendingFit) {
    S.pendingFit = false;
    S.touched = false;
    requestAnimationFrame(() => {
      fitToView();
      setTimeout(() => { if (!S.touched) fitToView(); }, 320);
    });
  }
}

function renderView() {
  if (S.mode === 'web') renderWeb();
  else { renderCanvas(); renderFilmstrip(); }
  renderGuide();
}

/* ---------------- 数据加载 ---------------- */
async function loadProjects() {
  S.projects = await api('/api/projects');
  const sel = $('#project-select');
  sel.innerHTML = '';
  S.projects.forEach((p) => {
    const o = el('option');
    o.value = p.id;
    o.textContent = `${p.name || '未命名'} · ${p.episode || ''}`;
    sel.appendChild(o);
  });
  if (!S.projects.length) { toast('还没有项目', true); return; }
  const want = new URLSearchParams(location.search).get('project');
  if (want && S.projects.some((p) => p.id === want)) S.pid = want;
  S.pid = S.pid || S.projects[0].id;
  sel.value = S.pid;
  restoreView();            // 按项目恢复上次视口；没有存档就走自动 fit
  sel.onchange = () => { S.pid = sel.value; S.pendingFit = true; restoreView(); refresh(true); };
}

async function refresh(force) {
  if (!S.pid) return;
  const d = await api('/api/overview?project_id=' + encodeURIComponent(S.pid));
  const sig = JSON.stringify(d);
  if (!force && sig === S.lastJson) return;
  S.lastJson = sig;
  S.data = d;
  renderStats();
  renderView();
  renderTree();
  if (S.sel) renderDrawer();
  if (S.mode === 'canvas' && S.pendingFit) {
    S.pendingFit = false;
    S.touched = false;
    requestAnimationFrame(() => {
      fitToView();
      // 媒体加载完成后再校两次，避免首屏缩放过小；用户一旦手动缩放就不再抢镜头
      setTimeout(() => { if (!S.touched) fitToView(); }, 450);
      setTimeout(() => { if (!S.touched) fitToView(); }, 1200);
    });
  }
}

async function checkHealth() {
  const h = $('#health');
  try {
    const d = await api('/api/health');
    const busy = (S.data && S.data.tasks || []).some((t) => t.status === 'queued' || t.status === 'running');
    const q = d.queue || {};
    const qTxt = q.ok && q.total
      ? ` · 队列 ${q.total}（跑 ${q.running || 0} · 排 ${q.pending || 0}）`
      : (q.ok ? ' · 队列空' : '');
    h.className = 'health ok';
    h.title = q.ok
      ? `ComfyUI 队列 ${q.total || 0} 个：运行 ${q.running || 0} · 排队 ${q.pending || 0}`
        + (q.ours ? `（本工作室 ${q.ours}）` : '')
      : '';
    h.innerHTML = `<i></i>ComfyUI 在线 · ${d.nodes} 节点${qTxt}${busy ? ' · <span class="spin"></span>' : ''}`;
  } catch (e) {
    h.className = 'health bad';
    h.innerHTML = '<i></i>ComfyUI 未连接';
  }
}

/* ---------------- 顶栏统计 ---------------- */
function renderStats() {
  const st = S.data.stats || {};
  const box = $('#stats');
  box.innerHTML = '';
  const g = S.data.guide || {};
  const gcur = g.current || {};
  const items = [];
  if (gcur.name) items.push(['阶段', `${gcur.index}/${(g.steps || []).length || 7} ${gcur.name}`]);
  const vs = S.data.voices || {};
  items.push(
    ['镜头', st.shots + ' 镜'],
    ['已出片', st.rendered + ' 镜'],
    ['时长', (st.seconds || 0) + 's'],
    ['渲染', fmtSec(st.render_seconds)],
  );
  if (vs.total) items.push(['音色', `${vs.ready || 0}/${vs.total}`]);
  items.forEach(([k, v]) => box.appendChild(el('div', 'chip', `${k} <b>${esc(v)}</b>`)));
  const tag = $('#dub-tag');
  if (tag && vs.total) tag.textContent = `${vs.ready || 0}/${vs.total}`;
}

/* ---------------- 画布渲染 ---------------- */
function statusPill(shot, kind) {
  const t = shot[kind];
  const label = { preview: '预览', render: '生产', firstframe: '首帧' }[kind] || kind;
  if (!t) return `<span class="pill grey">${label} 未跑</span>`;
  if (t.status === 'running' || t.status === 'queued') return `<span class="pill run">${label} 运行中</span>`;
  if (t.status === 'success') return `<span class="pill ok">${label} 完成</span>`;
  return `<span class="pill bad">${label} 失败</span>`;
}

function cardNode(shot, x, y) {
  const c = el('div', 'card' + (S.sel === shot.code ? ' sel' : ''));
  c.style.left = x + 'px';
  c.style.top = y + 'px';
  c.dataset.shot = shot.code;

  const kind = S.cardTab[shot.code] || defaultCardTab(shot);

  const refs = ['ref_a', 'ref_b', 'ref_scene'].map((k) => {
    const url = shot[k + '_url'];
    const cap = { ref_a: 'A', ref_b: 'B', ref_scene: '景' }[k];
    return url
      ? `<figure title="${esc(shot[k] || '')}"><img src="${url}" alt=""><figcaption>${cap}</figcaption></figure>`
      : `<figure class="missing" title="缺失：${esc(shot[k] || '')}">${cap}</figure>`;
  }).join('');

  const best = shot.render || shot.preview;
  const promptTxt = (best && best.spec.prompt) || shot.body || '';

  const head = `<div class="card-hd">
      <span class="code">${esc(shot.code)}</span>
      ${(shot.era_hits || []).length
        ? `<span class="era-badge" title="时代越界：${esc((shot.era_hits || []).join('、'))} · 改稿后再出片，别花 GPU">越界</span>`
        : ''}
      <span class="dur">${esc(shot.seconds)}s</span>
      <div class="sp"></div>
      ${statusPill(shot, 'render')}
    </div>`;

  c.innerHTML = head + cardTabsHtml(shot, kind) + cardMediaWrap(shot, kind) +
    cardMetaHtml(shot, kind) +
    `<div class="pv">${esc(promptTxt)}</div>
     <div class="refs">${refs}</div>
     <div class="card-ft">
       <button data-act="detail" class="primary">详情</button>
       <button data-act="preview" class="cool">预览</button>
       <button data-act="render" class="warm">生产</button>
     </div>`;

  c.addEventListener('click', (e) => {
    const tb = e.target.closest('.ctab');
    if (tb && !tb.classList.contains('off')) {
      e.stopPropagation();
      S.cardTab[shot.code] = tb.dataset.tab;
      swapCardMedia(c, shot, tb.dataset.tab);
      return;
    }
    const b = e.target.closest('button[data-act]');
    if (b) {
      e.stopPropagation();
      const act = b.dataset.act;
      if (act === 'detail') openDrawer(shot.code);
      if (act === 'preview') runTask('preview', shot.code);
      if (act === 'render') runTask('render', shot.code);
      if (act === 'dub-run') dubOneShot(shot.code);
      if (act === 'dub-mux') dubMuxOne(shot.code);
      return;
    }
    if (e.target.closest('video')) return;
    openDrawer(shot.code);
  });
  return c;
}

// ---- 分镜卡片 tab：首帧图 / 预览视频 / 生产视频 ----
// 默认 tab 沿用旧优先级：生产 > 预览 > 首帧；用户点过 tab 后按项目记住选择
function defaultCardTab(shot) {
  if ((shot.render || {}).status === 'success') return 'render';
  if ((shot.preview || {}).status === 'success') return 'preview';
  if (cardTaskOf(shot, 'firstframe')) return 'firstframe';
  if (shot.render || shot.preview) return shot.render ? 'render' : 'preview';
  return 'firstframe';
}

function cardTaskOf(shot, kind) {
  if (kind === 'dub') {
    const d = shot.dub;
    if (!d || !d.url) return null;
    return { t: { status: 'success', spec: {} },
      m: { url: d.url, name: 'dub.wav', duration: d.seconds } };
  }
  if (kind === 'firstframe') {
    const t = shot.firstframe;
    if (t && t.media && t.media[0]) return { t, m: t.media[0] };
    if (shot.first_frame_url) {
      const fs = (t && t.spec) || {};
      return { t: t || { spec: fs, status: 'success' },
        m: { url: shot.first_frame_url, name: 'firstframe.png',
             width: fs.width, height: fs.height } };
    }
    return null;
  }
  const t = shot[kind];
  if (t && t.media && t.media[0]) return { t, m: t.media[0] };
  return null;
}

const CARD_TAB_LABEL = { firstframe: '首帧', preview: '预览', render: '生产', dub: '配音' };

function cardTabsHtml(shot, active) {
  const kinds = ['firstframe', 'preview', 'render'];
  // 有台词的镜头才出现「配音」页，没有台词的镜点进去只会看到空
  if ((shot.dialogue || '').trim() || shot.dub) kinds.push('dub');
  const btns = kinds.map((k) => {
    const has = k === 'dub' ? !!shot.dub : !!cardTaskOf(shot, k);
    const tip = has ? '' : ` title="还没有${CARD_TAB_LABEL[k]}"`;
    return `<button class="ctab${k === active ? ' on' : ''}${has ? '' : ' off'}"
      data-tab="${k}"${tip}>${CARD_TAB_LABEL[k]}</button>`;
  }).join('');
  return `<div class="ctabs">${btns}</div>`;
}

function cardMediaWrap(shot, kind) {
  const r = cardTaskOf(shot, kind);
  const label = CARD_TAB_LABEL[kind] || kind;
  let inner;
  if (!r) {
    inner = `<div class="empty"><div style="font-size:22px;opacity:.5">▷</div>还没有${esc(label)}成片<br>
      <span style="color:#4d5666">点上方${esc(label)}任务或「预览」生成</span></div>`;
  } else if (kind === 'dub') {
    const d = shot.dub;
    const lines = (d.lines || []).map((l) => `<span title="${esc(l.text || '')}">${esc(l.who || '')}：${esc((l.text || '').slice(0, 18))}</span>`).join('');
    inner = `<audio src="${d.url}" preload="metadata" controls></audio>
      <span class="badge">${d.seconds || 0}s</span>
      <div class="dublines">${lines || '<span class="empty-line">（没有分句记录）</span>'}</div>
      <button class="mini" data-act="dub-run">重新配音</button>
      <button class="mini" data-act="dub-mux">合轨</button>`;
  } else {
    const { t, m } = r;
    const isVid = /\.(mp4|webm|mov)$/i.test(m.name || m.url || '');
    const full = isVid ? (m.thumb || '') : (m.url || '');
    inner = isVid
      ? `<video src="${m.url}" poster="${m.thumb || ''}" preload="metadata" controls playsinline
              muted loop></video>`
      : `<img src="${m.url}" alt="">`;
    if (full) inner = inner.replace('<video ', `<video data-full="${esc(full)}" `)
      .replace('<img ', `<img data-full="${esc(full)}" `);
    if (m.width) inner += `<span class="badge">${esc(m.width + '×' + m.height)}</span>`;
    if (m.duration) inner += `<span class="badge r">${m.duration}s</span>`;
    if (t.status === 'running' || t.status === 'queued') inner += `<span class="badge r">生成中…</span>`;
    inner += `<button class="mini" data-act="detail">详情</button>`;
  }
  return `<div class="media">${inner}</div>`;
}

function cardMetaHtml(shot, kind) {
  if (kind === 'dub') {
    const d = shot.dub || {};
    const q = d.qa || {};
    return `<div class="meta">
      <div><b>${d.seconds || '-'}s</b><span>配音轨</span></div>
      <div><b>${(d.lines || []).length || '-'}</b><span>句数</span></div>
      <div><b>${q.lufs != null ? q.lufs + ' LUFS' : '-'}</b><span>响度</span></div>
      <div><b>${shot.dub_muxed_url ? '已合轨' : '未合轨'}</b><span>成片</span></div>
    </div>`;
  }
  const r = cardTaskOf(shot, kind);
  const t = (r && r.t) || shot[kind] || {};
  const sp = t.spec || {};
  return `<div class="meta">
      <div><b>${sp.width ? sp.width + '×' + sp.height : '-'}</b><span>分辨率</span></div>
      <div><b>${sp.sampler ? esc(sp.sampler) + ' · ' + (sp.steps || '-') + '步' : '-'}</b><span>采样</span></div>
      <div><b>${t.elapsed ? Math.round(t.elapsed) + 's' : '-'}</b><span>耗时</span></div>
      <div><b>${sp.seed != null ? esc(sp.seed) : '-'}</b><span>seed</span></div>
    </div>`;
}

// tab 切换：只替换卡内的媒体区 / tab 高亮 / 规格行，不整卡重建（保住视频播放位置）
function swapCardMedia(card, shot, kind) {
  const media = card.querySelector('.media');
  if (media) media.outerHTML = cardMediaWrap(shot, kind);
  card.querySelectorAll('.ctab').forEach((b) => b.classList.toggle('on', b.dataset.tab === kind));
  const meta = card.querySelector('.meta');
  if (meta) meta.outerHTML = cardMetaHtml(shot, kind);
}

function assetNode(a, x, y) {
  const n = el('div', 'asset');
  n.style.left = x + 'px';
  n.style.top = y + 'px';
  const kind = a.kind_name || KIND_NAME[a.kind] || '素材';
  const body = a.url
    ? `<img src="${a.url}" alt="">`
    : `<div class="empty" style="color:#66707f;font-size:11px;padding:10px;text-align:center;line-height:1.7">占位素材<br>待补${esc(kind)}图</div>`;
  n.innerHTML = `<div class="ah"><span class="role">${esc(kind)}</span><div class="sp"></div>
      <span style="color:#66707f">${esc(a.code || '')}</span></div>
    <div class="ab">${body}</div>
    <div class="an" title="${esc(a.summary || a.filename || '')}">${esc(a.name || '')}</div>`;
  n.addEventListener('click', () => openAsset(a.id));
  return n;
}

function renderCanvas() {
  const stage = $('#stage');
  stage.innerHTML = '';
  const shots = S.data.shots || [];
  const assets = S.data.assets || [];

  const CARD_W = 232, CARD_GAP = 64, ASSET_W = 186, ASSET_H = 300, ROW_H = 444;

  // 资产列：按 人物 / 环境 / 道具 分区，与树、Web 视图一致
  const ax = 0;
  let ay = 0;
  ['character', 'scene', 'prop'].forEach((k) => {
    const list = (S.data.library || {})[k] || [];
    if (!list.length) return;
    const lab = el('div', 'band-t', `${KIND_NAME[k]} · ${list.length}`);
    lab.style.cssText = `position:absolute;left:${ax}px;top:${ay - 24}px`;
    stage.appendChild(lab);
    list.forEach((a) => {
      stage.appendChild(assetNode(a, ax, ay));
      ay += ASSET_H + 26;
    });
    ay += 26;
  });

  // 剧集分行：一集一条带，避免 99 镜排成 4 万像素长条
  const sx = assets.length ? ASSET_W + 110 : 0;
  const rows = [];
  shots.forEach((s) => {
    const no = s.episode_no || 0;
    let g = rows[rows.length - 1];
    if (!g || g.no !== no) {
      g = { no, ep: s.episode || {}, list: [] };
      rows.push(g);
    }
    g.list.push(s);
  });

  const pos = {};
  rows.forEach((g, gi) => {
    const y = gi * ROW_H;
    const band = el('div', 'band');
    band.style.left = (sx - 32) + 'px';
    band.style.top = (y - 46) + 'px';
    band.style.width = (g.list.length * (CARD_W + CARD_GAP) - CARD_GAP + 64) + 'px';
    band.style.height = (ROW_H - 34) + 'px';
    band.appendChild(el('div', 'band-t',
      `第 ${g.no} 集 · ${esc(g.ep.title || '')} · ${g.list.length} 镜`));
    stage.appendChild(band);
    g.list.forEach((s, i) => {
      const x = sx + i * (CARD_W + CARD_GAP);
      pos[s.code] = { x, y };
      stage.appendChild(cardNode(s, x, y));
    });
  });

  // 连线只连同一集内相邻镜头，跨集不连（避免长斜线穿场）
  requestAnimationFrame(() => {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('id', 'edges');
    rows.forEach((g) => {
      for (let i = 0; i < g.list.length - 1; i++) {
        const a = pos[g.list[i].code], b = pos[g.list[i + 1].code];
        if (!a || !b) continue;
        const y1 = a.y + 110, x1 = a.x + CARD_W, x2 = b.x, y2 = b.y + 110;
        const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        const mx = (x1 + x2) / 2;
        p.setAttribute('d', `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`);
        p.setAttribute('stroke', 'rgba(120,145,190,.45)');
        p.setAttribute('stroke-width', '2');
        p.setAttribute('fill', 'none');
        p.setAttribute('stroke-dasharray', '6 6');
        svg.appendChild(p);
        const tri = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        tri.setAttribute('d', `M${x2 - 9},${y2 - 5} L${x2},${y2} L${x2 - 9},${y2 + 5} Z`);
        tri.setAttribute('fill', 'rgba(120,145,190,.55)');
        svg.appendChild(tri);
      }
    });
    stage.insertBefore(svg, stage.firstChild);
  });
}

/* ---------------- 胶片条 ---------------- */
function renderFilmstrip() {
  const box = $('#filmstrip');
  box.innerHTML = '';
  const shots = S.data.shots || [];
  box.appendChild(el('span', 'lab', '成片带'));
  shots.forEach((s) => {
    const best = s.render || s.preview;
    const m = best && best.media && best.media[0];
    const fi = el('div', 'fi');
    fi.title = s.code;
    fi.innerHTML = m ? `<img src="${m.thumb}" alt=""><span>${esc(s.code.replace(/^E\d+_/, ''))}</span>`
      : `<span style="top:26px">${esc(s.code.replace(/^E\d+_/, ''))}</span>`;
    fi.addEventListener('click', () => openDrawer(s.code));
    box.appendChild(fi);
  });
}

/* ---------------- Web 视图（纵向审片页） ---------------- */
// web 行的媒体 tab 与画布卡共用 S.cardTab / defaultCardTab / cardTaskOf
function webTabOn(shot, kind, ffRun) {
  if (cardTaskOf(shot, kind)) return true;
  if (kind === 'firstframe') return !!(shot.first_frame_url || ffRun);
  return !!shot[kind]; // 任务存在（哪怕失败/运行中），点开看状态占位
}

function webMediaInner(shot, kind, ff, ffRun) {
  const r = cardTaskOf(shot, kind);
  if (r) {
    const { t, m } = r;
    const isVid = /\.(mp4|webm|mov)$/i.test(m.name || m.url || '');
    // 首帧自己就是封面；视频成片用首帧当 poster，省 5MB mp4 首屏
    const poster = kind === 'firstframe' ? '' : (ff || m.thumb || '');
    let inner = isVid
      ? `<video data-shot="${esc(shot.code)}" src="${m.url}" poster="${esc(poster)}" preload="metadata"
                controls playsinline muted loop></video>`
      : `<img src="${m.url}" alt="">`;
    const dim = m.width ? `${m.width}×${m.height}` : '';
    const tag = dim || (m.duration ? m.duration + 's' : CARD_TAB_LABEL[kind]);
    inner += `<span class="wtag">${esc(tag)}${dim && m.duration ? ' · ' + m.duration + 's' : ''}</span>`;
    if (kind === 'firstframe') inner += `<span class="wtag ffhint">Qwen-Image-2.1</span>`;
    return inner;
  }
  if (kind === 'firstframe' && ffRun) {
    return `<div class="empty"><div class="ffspin"></div>首帧生成中
      <span style="color:#4d5666">Qwen-Image-2.1 · 串行队列</span></div>`;
  }
  const t = shot[kind];
  if (t && /queued|running/.test(t.status || '')) {
    return `<div class="empty"><div class="ffspin"></div>${esc(CARD_TAB_LABEL[kind])}生成中…</div>`;
  }
  const hint = kind === 'firstframe'
    ? '点「首帧」看构图' : `点右侧「${esc(CARD_TAB_LABEL[kind])}」生成`;
  return `<div class="empty"><div style="font-size:22px;opacity:.5">▷</div>还没有${esc(CARD_TAB_LABEL[kind])}成片
    <span style="color:#4d5666">${hint}</span></div>`;
}

function webCellsHtml(shot, kind) {
  const r = cardTaskOf(shot, kind);
  const t = (r && r.t) || shot[kind] || {};
  const m = (r && r.m) || {};
  const sp = t.spec || {};
  const cells = [
    [sp.width ? sp.width + '×' + sp.height : '-', '分辨率'],
    [sp.sampler || '-', '采样器'],
    [sp.steps != null ? sp.steps + ' 步' : '-', '步数'],
    [sp.seed != null ? sp.seed : '-', 'seed'],
    [t.elapsed ? fmtSec(t.elapsed) : '-', '渲染耗时'],
    [m && m.frames ? m.frames + ' 帧 @' + (sp.fps || m.fps || '-') : '-', '帧数'],
  ];
  return cells.map(([v, k]) => `<div class="wcell"><b title="${esc(v)}">${esc(v)}</b><span>${k}</span></div>`).join('');
}

function webModelsHtml(shot, kind) {
  const r = cardTaskOf(shot, kind);
  const sp = ((r && r.t) || shot[kind] || {}).spec || {};
  return (sp.models || []).map((x) => `<span class="mchip" title="${esc(x.name || '')}">
      <b>${esc(x.role)}</b><span>${esc(x.name || '')}</span>
      ${x.strength != null ? `<i>@${x.strength}</i>` : ''}</span>`).join('')
    || '<span style="color:#66707f;font-size:11.5px">无模型信息（还没有跑过这一镜）</span>';
}

// tab 切换：只换行内媒体区/规格格/模型 chips，不整页重渲染（保住滚动与播放恢复）
function swapWebMedia(row, code, kind) {
  const shot = shotOf(code);
  if (!shot) return;
  const ff = shot.first_frame_url || '';
  const ffRun = !!(shot.firstframe && /queued|running/.test(shot.firstframe.status || ''));
  const media = row.querySelector('.wmedia');
  if (media) media.innerHTML = webTabsHtml(shot, kind, ffRun) + webMediaInner(shot, kind, ff, ffRun);
  const grid = row.querySelector('.wgrid');
  if (grid) grid.innerHTML = webCellsHtml(shot, kind);
  const models = row.querySelector('.wmodels');
  if (models) models.innerHTML = webModelsHtml(shot, kind);
  bindWebVideo(row, code);
}

// 行内视频的播放位置记忆：整页轮询或 tab 切换重建 video 后接着播
function bindWebVideo(row, code) {
  const v = row.querySelector('video');
  if (!v) return;
  v.addEventListener('play', () => { S.webPlay = { code, t: v.currentTime, on: true }; });
  v.addEventListener('timeupdate', () => {
    if (S.webPlay && S.webPlay.code === code && !v.paused) S.webPlay.t = v.currentTime;
  });
  v.addEventListener('pause', () => {
    if (S.webPlay && S.webPlay.code === code) S.webPlay.on = false;
  });
}

function webTabsHtml(shot, active, ffRun) {
  const btns = ['firstframe', 'preview', 'render'].map((k) => {
    const on = webTabOn(shot, k, ffRun);
    const tip = on ? '' : ` title="还没有${CARD_TAB_LABEL[k]}成片"`;
    return `<button class="wtab${k === active ? ' on' : ''}${on ? '' : ' off'}" data-tab="${k}"${tip}>${CARD_TAB_LABEL[k]}</button>`;
  }).join('');
  return `<div class="wtabs">${btns}</div>`;
}

function webShotRow(shot) {
  const kind = S.cardTab[shot.code] || defaultCardTab(shot);
  // 首帧：Qwen-Image-2.1 逐镜出的静帧。没成片时它就是这一镜的"样子"，
  // 有成片时用作封面，避免每次都要等 5MB 的 mp4 才看到画面。
  const ff = shot.first_frame_url || '';
  const ffRun = !!(shot.firstframe && /queued|running/.test(shot.firstframe.status || ''));

  const refs = ['ref_a', 'ref_b', 'ref_scene'].map((k) => {
    const url = shot[k + '_url'];
    const cap = { ref_a: 'A', ref_b: 'B', ref_scene: '景' }[k];
    return url
      ? `<figure title="${esc(shot[k] || '')}"><img src="${url}" alt=""><figcaption>${cap}</figcaption></figure>`
      : `<figure class="missing" title="缺失：${esc(shot[k] || '')}">${cap}</figure>`;
  }).join('');

  // 首帧单独一格：缺了就是"点一下生成"，有了点开看大图并可在抽屉里重出
  const ffCell = ff
    ? `<figure class="ff" data-ff="${esc(shot.code)}" title="首帧 ${esc(shot.first_frame || '')} · 点击看大图/重出">
         <img src="${ff}" alt=""><figcaption>首帧</figcaption></figure>`
    : `<figure class="missing ff${ffRun ? ' run' : ''}" data-ff="${esc(shot.code)}"
         title="${ffRun ? '首帧生成中…' : '用 Qwen-Image-2.1 生成这一镜的首帧'}">${ffRun ? '···' : '首帧+'}</figure>`;

  // 提示词优先显示成片/预览实际提交的那份；都没有时退回首帧的提示词，再退回分镜正文
  const best = shot.render || shot.preview;
  const ffs = (shot.firstframe && shot.firstframe.spec) || {};
  const promptTxt = (best && best.spec && best.spec.prompt) || ffs.prompt || shot.body || '';
  const promptTag = (!(best && best.spec && best.spec.prompt) && ffs.prompt) ? '（首帧 Qwen-Image-2.1）' : '';

  const eraBadge = (shot.era_hits || []).length
    ? `<span class="era-badge" title="时代越界：${esc((shot.era_hits || []).join('、'))} · 改稿后再出片，别花 GPU">越界</span>`
    : '';

  return `<article class="wshot${S.sel === shot.code ? ' sel' : ''}" data-shot="${esc(shot.code)}" id="w-${esc(shot.code)}">
    <div class="wmedia">${webTabsHtml(shot, kind, ffRun)}${webMediaInner(shot, kind, ff, ffRun)}</div>
    <div class="wbody">
      <div class="whd">
        <span class="wcode">${esc(shot.code)}</span>
        ${eraBadge}
        <span class="wdur">${esc(shot.seconds)}s${shot.dialogue ? ' · 有台词' : ''}</span>
        ${statusPill(shot, 'render')}${statusPill(shot, 'preview')}${reviewPill(shot)}
        ${(shot.continuity || {}).ready ? `<span class="cont-badge" title="首帧接上一镜尾帧：${esc(shot.continuity.from || '')}">衔接</span>` : ''}
        <div class="sp"></div>
        <button data-act="detail" class="primary">详情</button>
        <button data-act="review" class="rv-mini" title="通过 / 退回并写理由">审片</button>
        <button data-act="firstframe" class="cool" title="Qwen-Image-2.1 出这一镜的首帧">${ff ? '重出首帧' : '首帧'}</button>
        <button data-act="preview" class="cool">预览</button>
        <button data-act="render" class="warm">生产</button>
      </div>
      <div class="wlabel">实际提交的提示词${promptTag}</div>
      <pre class="wprompt">${esc(promptTxt)}</pre>
      <div class="wgrid">${webCellsHtml(shot, kind)}</div>
      <div class="wmodels">${webModelsHtml(shot, kind)}</div>
      <div class="wrefs">${refs}${ffCell}<span class="tips">${esc(short(shot.body || '', 26))}</span></div>
    </div>
  </article>`;
}

/* ---------------- 树状资源管理：项目 → 剧集 → 分镜 / 素材库 ---------------- */
const KIND_NAME = { character: '人物', scene: '环境', prop: '道具', crowd: '群演' };
const KIND_ICON = { character: '人', scene: '景', prop: '物', crowd: '众' };
const KIND_ORDER = ['character', 'scene', 'prop', 'crowd'];
const SLOT_NAME = { ref_a: '角色槽 A', ref_b: '角色槽 B', ref_scene: '场景/道具槽', '': '仅登记' };

function toggleTree(force) {
  S.treeOpen = force == null ? !S.treeOpen : !!force;
  try { localStorage.setItem('studio.tree', S.treeOpen ? '1' : '0'); } catch (e) { /* 隐私模式 */ }
  document.body.classList.toggle('tree-on', S.treeOpen);
  const close = $('#btn-tree-close');
  if (close) {
    close.textContent = S.treeOpen ? '×' : '»';
    close.title = S.treeOpen ? '收起（T）' : '展开（T）';
  }
  if (S.treeOpen) renderTree();
}

/* 右侧栏：运行与队列。收起后留一条窄导轨，点箭头或按 R 展开。 */
function toggleSide(force) {
  S.sideOpen = force == null ? !S.sideOpen : !!force;
  try { localStorage.setItem('studio.side', S.sideOpen ? '1' : '0'); } catch (e) { /* 隐私模式 */ }
  document.body.classList.toggle('side-on', S.sideOpen);
  const close = $('#btn-side-close');
  if (close) {
    close.textContent = S.sideOpen ? '×' : '«';
    close.title = S.sideOpen ? '收起（R）' : '展开（R）';
  }
}

function rtHit(text) {
  const f = (S.rt.filter || '').trim().toLowerCase();
  return !f || String(text == null ? '' : text).toLowerCase().includes(f);
}

function renderTree() {
  const box = $('#rt-body');
  if (!box) return;
  document.body.classList.toggle('tree-on', S.treeOpen);
  if (!S.treeOpen) return;
  const d = S.data || {};
  const proj = d.project || {};
  const eps = d.episodes || [];
  const lib = d.library || {};
  const shots = d.shots || [];
  // 首次渲染默认展开第一集，让"项目→剧集→分镜"一眼可见；之后尊重用户折叠
  if (!S.rt.inited && eps.length) {
    S.rt.openEps.add(eps[0].no);
    S.rt.inited = true;
  }
  const sum = $('#rt-sum');
  const libCount = KIND_ORDER.reduce((n, k) => n + ((lib[k] || []).length), 0);
  if (sum) sum.textContent = `${eps.length} 集 · ${shots.length} 镜`;

  // 按集分桶：没有剧集归属的镜头落到 no=0，树里也要看得见
  const byEp = {};
  shots.forEach((s) => {
    const k = s.episode_no || 0;
    (byEp[k] = byEp[k] || []).push(s);
  });

  const eraEps = d.era_episodes || [];
  const epRows = eps.map((e) => {
    const list = byEp[e.no] || [];
    const open = S.rt.openEps.has(e.no);
    const shown = list.filter((s) => rtHit(s.code) || rtHit(s.body) || rtHit(s.dialogue));
    if ((S.rt.filter.trim()) && !shown.length && !rtHit(e.title) && !rtHit('第' + e.no + '集')) return '';
    const era = eraEps.find((x) => x.no === e.no) || {};
    const eraTip = era.enabled
      ? `本集时代：${era.era || '未填'}${era.space ? ' · ' + era.space : ''}${era.override ? '（本集单独锁定）' : '（继承项目默认）'}`
      : '本集还没锁时代/时空，点击设置';
    const head = `<div class="rtep${S.epFilter === e.no ? ' on' : ''}" data-ep="${e.no}">
      <span class="rtcaret">${open ? '▾' : '▸'}</span>
      <span class="rtepc">第 ${e.no} 集</span>
      <span class="rtept">${esc(short(e.title || '', 12))}</span>
      <span class="rtera${era.override ? ' own' : (era.enabled ? '' : ' off')}"
        data-era="${e.no}" title="${esc(eraTip)}">${era.enabled ? '年代' : '年代？'}</span>
      <span class="rtn">${list.length}</span></div>`;
    if (!open) return head;
    const body = (shown.length ? shown : list).map((s) => {
      const refs = (s.assets || []).length;
      return `<div class="rtshot${S.sel === s.code ? ' on' : ''}" data-shot="${esc(s.code)}"
          title="${esc(short(s.body || '', 80))}">
        <span class="rtscode">${esc((s.code || '').split('_')[1] || s.code)}</span>
        <span class="rtsd">${esc(short(s.dialogue || s.body || '（无台词）', 20))}</span>
        ${refs ? `<span class="rtbadge" title="${refs} 个素材">${refs}</span>` : ''}
      </div>`;
    }).join('') || '<div class="rtempty">本集还没有分镜</div>';
    return head + `<div class="rtshots">${body}</div>`;
  }).join('');

  const kindBlocks = KIND_ORDER.map((k) => {
    const items = (lib[k] || []).filter((a) => rtHit(a.name) || rtHit(a.summary) || rtHit(a.code));
    if ((S.rt.filter.trim()) && !items.length) return '';
    const open = S.rt.openKinds.has(k);
    const head = `<div class="rtkind" data-kind="${k}">
      <span class="rtcaret">${open ? '▾' : '▸'}</span>
      <span class="rtki ${k}">${KIND_ICON[k]}</span>${KIND_NAME[k]}
      <span class="rtn">${(lib[k] || []).length}</span></div>`;
    if (!open) return head;
    const rows = items.map((a) => {
      const im = a.image || {};
      const run = /queued|running/.test(im.status || '');
      return `<div class="rtasset${a.exists ? '' : ' miss'}${a.used_count ? '' : ' unused'}${run ? ' run' : ''}"
        data-asset="${a.id}" title="${esc(a.summary || a.filename || '')}">
      <span class="rtan">${esc(a.name || '未命名')}</span>
      <span class="rtuse">${run ? (im.status === 'running' ? '生成中' : '排队中')
        : (a.used_count ? a.used_count + ' 镜' : (a.exists ? '未用' : '缺图'))}</span>
    </div>`;
    }).join('') || '<div class="rtempty">暂无</div>';
    return head + rows;
  }).join('');

  box.innerHTML = `<div class="rtproj"><span class="rtcaret">▾</span>
      <span class="rtpn">${esc(proj.name || '未命名项目')}</span>
      <span class="rtn">${shots.length}</span></div>
    <div class="rtsub">剧本 · ${eps.length} 集 · 素材 ${libCount} 项</div>
    <div class="rtgroup">剧集 / 分镜</div>${epRows || '<div class="rtempty">还没有剧集</div>'}
    <div class="rtgroup">素材库</div>${kindBlocks}
    <div class="rttip">人物 / 环境 / 道具在项目内统一管理；同一素材可被多集多镜复用。</div>`;

  box.querySelectorAll('.rtep').forEach((n) => {
    n.addEventListener('click', () => {
      const no = Number(n.dataset.ep);
      if (S.rt.openEps.has(no)) S.rt.openEps.delete(no); else S.rt.openEps.add(no);
      S.epFilter = no;
      renderTree();
      if (S.mode === 'web') scrollToEp(no);
    });
  });
  box.querySelectorAll('.rtera').forEach((n) => {
    n.addEventListener('click', (e) => {
      e.stopPropagation();                    // 别把整集折叠掉
      showEraLock(parseInt(n.dataset.era, 10));
    });
  });
  box.querySelectorAll('.rtshot').forEach((n) => {
    n.addEventListener('click', (e) => {
      e.stopPropagation();
      openDrawer(n.dataset.shot);
      if (S.mode === 'web') scrollToShot(n.dataset.shot);
    });
  });
  box.querySelectorAll('.rtkind').forEach((n) => {
    n.addEventListener('click', () => {
      const k = n.dataset.kind;
      if (S.rt.openKinds.has(k)) S.rt.openKinds.delete(k); else S.rt.openKinds.add(k);
      renderTree();
    });
  });
  box.querySelectorAll('.rtasset').forEach((n) => {
    n.addEventListener('click', () => openAsset(n.dataset.asset));
  });
}

function scrollToEp(no) {
  const n = document.querySelector(`.wsep[data-ep="${no}"]`);
  if (n) n.scrollIntoView({ block: 'start', behavior: 'smooth' });
}
function scrollToShot(code) {
  const n = document.querySelector(`.wshot[data-shot="${code}"]`);
  if (n) n.scrollIntoView({ block: 'center', behavior: 'smooth' });
}

function assetOf(id) {
  return (S.data && (S.data.assets || []).find((a) => a.id === id)) || null;
}

function openAsset(id) {
  const a = assetOf(id);
  if (!a) { toast('素材不存在', true); return; }
  S.selAsset = id;
  S.tab = 'asset';
  $('#drawer').classList.add('open');
  renderDrawer();
}

/* ---------------- 素材详情抽屉 ---------------- */
function renderAssetDrawer(a) {
  if (!a) { closeDrawer(); return; }
  const drawer = $('#drawer');
  drawer.classList.add('open', 'asset-mode');
  $('#d-title').textContent = a.name || '素材';
  const pill = $('#d-pill');
  pill.className = 'pill ' + (a.exists ? 'ok' : 'grey');
  pill.textContent = (a.kind_name || KIND_NAME[a.kind] || '素材') + (a.exists ? '' : ' · 缺图');
  document.querySelectorAll('#d-tabs button').forEach((b) => {
    b.classList.toggle('hidden', b.dataset.tab !== 'asset');
    b.classList.toggle('on', b.dataset.tab === 'asset');
  });

  const box = $('#d-body');
  box.innerHTML = '';

  const im = a.image || {};
  const imRun = /queued|running/.test(im.status || '');
  const imStat = { success: '成功', running: '生成中', queued: '排队', failed: '失败',
    cancelled: '已取消' }[im.status] || '未生成';
  const imSpec = im.spec || {};
  const imSize = imSpec.resolution || (a.width ? a.width + '×' + a.height : '-');
  const layName = { sheet: '定型稿（面部特写 + 无头三视图）', portrait: '单人半身',
    single: '单画面' }[imSpec.layout] || '-';
  const isChar = (a.kind || 'character') === 'character';

  const pv = el('div', 'sec');
  pv.innerHTML = `<h4>${esc(a.kind_name || '素材')}锚图</h4>
    ${a.url ? `<div class="apv"><img src="${a.url}" alt=""></div>`
      : '<div class="apv empty">还没有图（可以先让 Qwen-Image-2.1 按描述出一版，再人工替换）</div>'}
    <div class="apv-acts">
      <input type="file" id="a-file" accept="image/*" class="hidden">
      <button id="a-gen" class="cool${imRun ? ' busy' : ''}" ${imRun ? 'disabled' : ''}>${imRun
        ? (im.status === 'running' ? '生成中…' : '排队中…')
        : (a.exists ? '重出' + (isChar ? '定型稿' : '资产图') : '生成' + (isChar ? '定型稿' : '资产图'))}</button>
      ${isChar ? `<button id="a-gen-p" ${imRun ? 'disabled' : ''}
        title="单人半身像：直接把参考图喂给视频模型时更稳，不会被读成四个人">单人半身</button>` : ''}
      <button id="a-upload">${a.exists ? '替换图片' : '上传图片'}</button>
      <span class="tip">生成走 Qwen-Image-2.1（零参考文生图），落 input/sd_studio/ 即成为参考图源。</span>
    </div>
    <dl class="kv">
      <dt>代号</dt><dd class="mono">${esc(a.code || '-')}</dd>
      <dt>文件</dt><dd class="mono" style="font-size:11px;word-break:break-all">${esc(a.filename || '-')}</dd>
      <dt>规格</dt><dd>${imSize}${imSpec.steps ? ' · ' + imSpec.steps + ' 步' : ''}${a.exists ? ' · ' + layName : ''}</dd>
      <dt>出图</dt><dd>${imStat}${im.created_at ? ' · ' + esc(im.created_at.slice(5, 16)) : ''}
        ${im.error ? `<span style="color:#ff9a9a"> · ${esc(short(im.error, 60))}</span>` : ''}</dd>
      <dt>首次出场</dt><dd>${a.first_episode ? '第 ' + a.first_episode + ' 集' : '-'}</dd>
      <dt>摘要</dt><dd>${esc(a.summary || '-')}</dd>
    </dl>`;
  box.appendChild(pv);

  const genBtn = pv.querySelector('#a-gen');
  genBtn.addEventListener('click', async () => {
    genBtn.disabled = true;
    genBtn.textContent = '提交中…';
    try {
      await genAssetImage(a.id, isChar ? 'sheet' : null);
      await refresh(true);
      renderAssetDrawer(assetOf(a.id));
    } catch (e) {
      toast(e.message, true);
      genBtn.disabled = false;
    }
  });
  const genP = pv.querySelector('#a-gen-p');
  if (genP) genP.addEventListener('click', async () => {
    genP.disabled = true;
    genP.textContent = '提交中…';
    try {
      await genAssetImage(a.id, 'portrait');
      await refresh(true);
      renderAssetDrawer(assetOf(a.id));
    } catch (e) {
      toast(e.message, true);
      genP.disabled = false;
    }
  });

  const fileInput = pv.querySelector('#a-file');
  const upBtn = pv.querySelector('#a-upload');
  upBtn.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', async () => {
    const f = (fileInput.files || [])[0];
    if (!f) return;
    upBtn.disabled = true;
    upBtn.textContent = '上传中…';
    try {
      const r = await fetch(`/api/assets/${a.id}/image?name=${encodeURIComponent(f.name)}`, {
        method: 'POST',
        headers: { 'Content-Type': f.type || 'application/octet-stream' },
        body: f,
      });
      const d = await r.json().catch(() => ({ ok: false, error: 'HTTP ' + r.status }));
      if (!r.ok || d.ok === false) throw new Error(d.error || ('HTTP ' + r.status));
      toast(`已上传「${a.name || '素材'}」· ${fmtBytes(d.bytes)}`);
      await refresh(true);
      openAsset(a.id);
    } catch (e) {
      toast(e.message, true);
      upBtn.disabled = false;
      upBtn.textContent = a.exists ? '替换图片' : '上传图片';
    }
  });

  const used = a.used_by || [];
  const REF_MAX = 12;
  const allRefs = S.rt.allRefs === a.id;
  const shownRefs = allRefs ? used : used.slice(0, REF_MAX);
  const ref = el('div', 'sec');
  ref.innerHTML = `<h4>被引用（${used.length} 镜）</h4>
    <div class="achips">${used.length
      ? shownRefs.map((c) => `<button class="achip" data-shot="${esc(c)}">${esc(c)}</button>`).join('')
        + (used.length > REF_MAX && !allRefs
          ? `<button class="achip more" id="a-more">展开全部 ${used.length} ›</button>` : '')
      : '<span style="color:#66707f;font-size:12px">还没有镜头引用这个素材</span>'}</div>`;
  box.appendChild(ref);
  ref.querySelectorAll('.achip[data-shot]').forEach((b) => {
    b.addEventListener('click', () => openDrawer(b.dataset.shot));
  });
  const more = ref.querySelector('#a-more');
  if (more) {
    more.addEventListener('click', () => {
      S.rt.allRefs = a.id;
      renderAssetDrawer(assetOf(a.id));
    });
  }

  const ed = el('div', 'sec');
  ed.innerHTML = `<h4>编辑</h4>
    <input id="a-name" value="${esc(a.name || '')}" placeholder="名称">
    <input id="a-code" value="${esc(a.code || '')}" placeholder="代号，如 C01 / S01 / P01" style="margin-top:6px">
    <textarea id="a-sum" class="prompt" placeholder="用于提示词的外貌 / 环境 / 道具描述">${esc(a.summary || '')}</textarea>
    <div style="display:flex;gap:6px;margin-top:8px">
      <button id="a-save" class="primary">保存</button>
      <button id="a-del" class="danger">删除素材</button>
    </div>`;
  box.appendChild(ed);

  ed.querySelector('#a-save').addEventListener('click', async () => {
    try {
      await api('/api/assets/' + a.id, {
        method: 'PUT',
        body: {
          name: ed.querySelector('#a-name').value.trim(),
          code: ed.querySelector('#a-code').value.trim(),
          summary: ed.querySelector('#a-sum').value.trim(),
        },
      });
      toast('素材已保存');
      await refresh(true);
      renderAssetDrawer(assetOf(a.id));
    } catch (e) { toast(e.message, true); }
  });
  ed.querySelector('#a-del').addEventListener('click', async () => {
    if (!window.confirm(`删除素材「${a.name || a.id}」？已绑定的镜头会同时解除引用，图片文件不删。`)) return;
    try {
      await api('/api/assets/' + a.id, { method: 'DELETE' });
      toast('素材已删除');
      closeDrawer();
      await refresh(true);
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------------- 制作向导：当前阶段 / 现在做什么 / 下一步 ---------------- */
const GSEC = {
  script: 'script', assets: 'assets', bind: 'shots',
  preview: 'shots', render: 'shots', qa: 'qa', export: 'qa',
};
const GSTATUS = {
  done: ['已完成', 'ok'], active: ['进行中', 'run'],
  blocked: ['受阻', 'bad'], todo: ['未开始', 'grey'],
};

/* 七步小轨：Web 视图与左下角浮窗共用一份数据，点一步就跳到对应区块 */
function guideRail(steps, cls, compact) {
  return `<div class="${cls}">${steps.map((s) => `<button class="gr ${s.status}"
      data-gsec="${GSEC[s.key] || 'shots'}" title="${esc(s.hint + (s.blocked ? ' · ' + s.blocked : ''))}">
      <i></i><span>${s.index}. ${esc(s.name)}</span>
      <em>${esc(compact ? String(s.metric || '').split('（')[0] : s.metric)}</em>
    </button>`).join('')}</div>`;
}

function guideCard(g) {
  const acts = [];
  const btn = (a, primary) => {
    if (!a) return '';
    acts.push(a);
    return `<button class="gbtn${primary ? ' primary' : ''}" data-gi="${acts.length - 1}">${esc(a.label)}</button>`;
  };
  const cur = g.current || {};
  const steps = g.steps || [];
  const doneN = steps.filter((s) => s.status === 'done').length;
  const st = GSTATUS[cur.status] || ['-', 'grey'];
  const blks = g.blockers || [];
  const blk = blks.length
    ? `<div class="gc-blk"><span class="gc-blk-k">还差</span>${blks.slice(0, 3).map((b) =>
        `<span class="gblk">${esc(b.label)}</span>`).join('')}${
        blks.length > 3 ? `<span class="gblk more">还有 ${blks.length - 3} 项</span>` : ''}</div>` : '';
  const html = `<div class="gcard">
    <div class="gc-main">
      <div class="gc-k">制作向导 · 第 ${cur.index || 1}/${steps.length} 步 · ${esc(cur.name || '')}
        <span class="pill ${st[1]}">${st[0]}</span></div>
      <div class="gc-h">${esc(g.headline || '')}</div>
      <p class="gc-d">${esc(g.detail || '')}</p>
      <div class="gc-goal"><span>完成条件</span>${esc(cur.goal || '')}</div>
      <div class="gc-acts">${(cur.actions || []).map((a, i) => btn(a, i === 0)).join('')}</div>
      ${blk}
    </div>
    <div class="gc-side">
      <div class="gc-progtop">已完成 <b>${doneN}/${steps.length}</b> 步</div>
      ${guideRail(steps, 'gc-rail')}
      ${g.next
        ? `<div class="gc-next"><span>下一步</span><b>${esc(g.next.name)}</b><em>${esc(g.next.note)}</em></div>`
        : '<div class="gc-next"><span>下一步</span><b>全流程已完成</b><em>可以继续加集，或重做某一镜。</em></div>'}
    </div>
  </div>`;
  return { html, acts };
}

function renderGuide() {
  const dock = $('#guide-dock');
  if (!dock) return;
  const g = S.data && S.data.guide;
  if (!g || !(g.steps || []).length) { dock.innerHTML = ''; return; }
  const cur = g.current || {};
  const steps = g.steps;
  const doneN = steps.filter((s) => s.status === 'done').length;

  if (!S.guideOpen) {
    dock.classList.add('gd-min');
    dock.innerHTML = `<button class="gd-pill" data-gshow="1">
      <i></i><span>制作指引 ${cur.index || 1}/${steps.length} · ${esc(cur.name || '')}</span>
      <b>${esc(short(g.headline || '', 20))}</b></button>`;
    dock.onclick = (e) => {
      if (e.target.closest('[data-gshow]')) {
        S.guideOpen = true;
        localStorage.setItem('studio.guide', '1');
        renderGuide();
      }
    };
    return;
  }

  dock.classList.remove('gd-min');
  const acts = [];
  const btn = (a, primary) => {
    if (!a) return '';
    acts.push(a);
    return `<button class="gbtn${primary ? ' primary' : ''}" data-gi="${acts.length - 1}">${esc(a.label)}</button>`;
  };
  const st = GSTATUS[cur.status] || ['-', 'grey'];
  const blks = g.blockers || [];
  const rail = S.guideFold ? `${guideRail(steps, 'gd-rail', true)}
    ${blks.length ? `<div class="gd-blk">${blks.slice(0, 3).map((b) =>
      `<span class="gblk">${esc(b.label)}</span>`).join('')}${
      blks.length > 3 ? `<span class="gblk more">还有 ${blks.length - 3} 项</span>` : ''}</div>` : ''}` : '';

  dock.innerHTML = `<div class="gd-head">
      <span class="gd-k">制作向导</span>
      <span class="gd-step">第 ${cur.index || 1}/${steps.length} 步 · ${esc(cur.name || '')}</span>
      <span class="pill ${st[1]}">${st[0]}</span>
      <span class="gd-prog">已完成 ${doneN}/${steps.length}</span>
      <div class="sp"></div>
      <button class="gd-mini" data-gfold="1">${S.guideFold ? '收起步骤' : '展开步骤'}</button>
      <button class="gd-mini" data-ghide="1" title="隐藏指引">×</button>
    </div>
    <div class="gd-title">${esc(g.headline || '')}</div>
    <div class="gd-metric">${esc(cur.metric || '')}</div>
    <div class="gd-acts">${(cur.actions || []).map((a, i) => btn(a, i === 0)).join('')}</div>
    ${g.next ? `<div class="gd-next">下一步 · <b>${esc(g.next.name)}</b>：${esc(g.next.note)}</div>` : ''}
    ${rail}`;

  dock.onclick = (e) => {
    const b = e.target.closest('[data-gi]');
    if (b) { e.stopPropagation(); guideAct(acts[+b.dataset.gi]); return; }
    if (e.target.closest('[data-gfold]')) {
      S.guideFold = !S.guideFold;
      localStorage.setItem('studio.guidefold', S.guideFold ? '1' : '0');
      renderGuide();
      return;
    }
    if (e.target.closest('[data-ghide]')) {
      S.guideOpen = false;
      localStorage.setItem('studio.guide', '0');
      renderGuide();
      return;
    }
    const s = e.target.closest('[data-gsec]');
    if (s) guideAct({ kind: 'section', section: s.dataset.gsec });
  };
}

function wireGuideCard(root, acts) {
  if (!root) return;
  root.querySelectorAll('[data-gi]').forEach((b) => {
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      guideAct(acts[+b.dataset.gi]);
    });
  });
  root.querySelectorAll('[data-gsec]').forEach((b) => {
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      guideAct({ kind: 'section', section: b.dataset.gsec });
    });
  });
}

function scrollToSection(name) {
  const n = document.querySelector(`[data-sec="${name}"]`);
  if (n) n.scrollIntoView({ block: 'start', behavior: 'smooth' });
}

async function guideAct(act) {
  if (!act) return;
  try {
    if (act.kind === 'asset') {
      if (!assetOf(act.id)) { await refresh(true); toast('素材列表已更新，请再点一次', true); return; }
      openAsset(act.id);
    } else if (act.kind === 'shot') {
      openDrawer(act.code);
      if (S.mode === 'web') scrollToShot(act.code);
    } else if (act.kind === 'section') {
      setMode('web');
      setTimeout(() => scrollToSection(act.section), 80);
    } else if (act.kind === 'autofill') {
      const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/bind/auto',
        { method: 'POST', body: {} });
      toast(bindSummary(r));
      await refresh(true);
    } else if (act.kind === 'approve_all') {
      const list = (S.data.shots || []).filter((x) =>
        (x.preview || {}).status === 'success' && x.preview_status !== 'approved');
      for (const x of list) await api('/api/shots/' + x.id + '/approve', { method: 'POST', body: {} });
      toast(`已批准 ${list.length} 镜预览`);
      await refresh(true);
    } else if (act.kind === 'task') {
      await runTask(act.task, act.code);
    } else if (act.kind === 'firstframe') {
      await genEpisodeFirstframes(act.episode_no || (S.data.project || {}).episode || 1);
    } else if (act.kind === 'asset_gen') {
      if (act.asset_id) await genAssetImage(act.asset_id);
      else await genMissingAssetImages(act.asset_kind || null);
    } else if (act.kind === 'qa_auto') {
      await qaAutoRun();
    } else if (act.kind === 'export') {
      await exportEpisode(act.episode_no);
    }
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 素材 ingest：剧本正文与体检 ---------------- */
const SEV_TXT = { error: '严重', warn: '警告', info: '提示' };

function qcFiltered() {
  const q = S.qc || {};
  let list = (q.issues || []).slice();
  if (S.qcCat) list = list.filter((i) => i.cat === S.qcCat);
  if (S.qcSev) list = list.filter((i) => i.sev === S.qcSev);
  if (S.qcEpOnly && S.scriptEp) list = list.filter((i) => i.ep === S.scriptEp || i.ep === 0);
  return list;
}

function qcEpStat() {
  const map = {};
  ((S.qc || {}).issues || []).forEach((i) => {
    if (!i.ep) return;
    const m = map[i.ep] || (map[i.ep] = { error: 0, warn: 0, info: 0 });
    m[i.sev] += 1;
  });
  return map;
}

function renderScript() {
  const host = document.querySelector('#script-sec');
  if (!host) return;
  const keepList = (host.querySelector('.scissues') || {}).scrollTop || 0;
  const keepRail = (host.querySelector('.sclist') || {}).scrollTop || 0;
  const keepDoc = (host.querySelector('.sclines') || {}).scrollTop || 0;

  const q = S.qc || {};
  const sum = q.summary || {};
  const eps = q.episodes || [];
  const doc = (S.scriptDocs || {})[S.scriptEp] || {};
  const ep = doc.episode || null;

  if (!eps.length) {
    host.innerHTML = `<div class="wvsec-t">素材 ingest · 剧本与体检</div>
      <div class="scerr">这个项目还没有剧集。先用导入脚本把剧本结构化，或在分镜区新建剧集。</div>`;
    return;
  }

  const score = sum.score || 0;
  const scls = score >= 90 ? 'ok' : score >= 75 ? 'run' : 'bad';
  const verdict = sum.error ? ['有严重问题', 'bad']
    : sum.warn ? ['需要看一眼', 'run'] : ['没有问题', 'ok'];
  const epStat = qcEpStat();

  const railHtml = eps.map((e) => {
    const st = epStat[e.no] || {};
    const cls = !e.chars ? 'empty' : st.error ? 'bad' : st.warn ? 'run' : st.info ? 'grey' : 'ok';
    const n = st.error || st.warn || st.info || 0;
    return `<button class="scep${e.no === S.scriptEp ? ' sel' : ''}${e.chars ? '' : ' vacant'}"
        data-ep="${e.no}" title="第 ${e.no} 集 · ${esc(e.scene || '')}${e.chars ? '' : ' · 正文为空'}">
        <span class="scep-no">${String(e.no).padStart(2, '0')}</span>
        <span class="scep-t">${esc(short(e.title || '未命名', 12))}</span>
        <span class="scep-n ${cls}">${e.chars ? (n || '') : '空'}</span>
      </button>`;
  }).join('');

  const lines = (doc.lines || []).map((r) => {
    let body;
    if (r.kind === 'dialogue') {
      body = `<span class="scr">${esc(r.role)}</span>`
        + (r.cue ? `<span class="scq">（${esc(r.cue)}）</span>` : '')
        + '<span class="scp">：</span>'
        + `<span class="scs">${esc(r.said || '（空台词）')}</span>`;
    } else {
      body = esc(r.text);
    }
    return `<div class="scline ${r.kind}" id="sline-${r.n}" data-line="${r.n}">
      <span class="scln">${r.n}</span><div class="sctx">${body}</div></div>`;
  }).join('');

  const docHead = ep ? `<div class="scdoc-h">
      <div class="scdoc-t">第 ${ep.no} 集 · ${esc(ep.title || '未命名')}</div>
      <div class="scdoc-m">${esc([ep.day, ep.io, ep.scene].filter(Boolean).join('｜'))} ·
        ${ep.seconds || 0}s · ${ep.lines} 行 · ${ep.dialogues} 台词 · ${ep.blocks} 标注</div>
      <div class="scdoc-src">${doc.source && doc.source.exists
        ? '源文件 ' + esc(short(String(doc.source.file).split('/').pop(), 28)) + ' · ' + fmtBytes(doc.source.bytes)
        : '库内正文（无同名 md 文件）'}</div>
    </div>` : '';

  const cats = (q.cats || []).map((c) => {
    const cls = c.error ? 'bad' : c.warn ? 'run' : 'ok';
    const bits = [];
    if (c.error) bits.push(`<i class="bad">${c.error} 严重</i>`);
    if (c.warn) bits.push(`<i class="run">${c.warn} 警告</i>`);
    if (c.info) bits.push(`<i class="grey">${c.info} 提示</i>`);
    return `<button class="sccat ${cls}${S.qcCat === c.key ? ' on' : ''}" data-cat="${c.key}"
        title="${esc(c.auto)}；还要人看：${esc(c.manual)}">
        <span class="sccat-n">${esc(c.name)}</span>
        <span class="sccat-s">${c.rules} 条规则</span>
        <span class="sccat-c">${bits.join('') || '<i class="ok">通过</i>'}</span>
      </button>`;
  }).join('');

  const sevBtns = [['', '全部'], ['error', `严重 ${sum.error || 0}`],
    ['warn', `警告 ${sum.warn || 0}`], ['info', `提示 ${sum.info || 0}`]]
    .map(([k, t]) => `<button class="scsev${S.qcSev === k ? ' on' : ''}" data-sev="${k}">${t}</button>`).join('');

  const cur = (q.cats || []).find((c) => c.key === S.qcCat);
  const autoNote = cur
    ? `<div class="scauto"><b>自动查</b>${esc(cur.auto)}<b>还要人看</b>${esc(cur.manual)}</div>`
    : '<div class="scauto"><b>规则只查能机械判定的部分</b>语感、动机、史实、爽点是否解气仍要人读；点任一类，看这类查了什么、还缺什么。</div>';

  const list = qcFiltered();
  const issHtml = list.length ? list.map((i) => `<button class="sci ${i.sev}"
      data-ep="${i.ep}" data-line="${i.line}" data-cat="${i.cat}"
      title="${i.ep ? '跳到第 ' + i.ep + ' 集对应行' : '全剧问题，点击只看这一类'}">
      <span class="sci-h"><em>${SEV_TXT[i.sev] || i.sev}</em>${esc(i.title)}
        <span class="sci-r">${esc(i.rule)}</span></span>
      <span class="sci-d">${esc(i.detail)}</span>
      ${i.ev ? `<span class="sci-e">${esc(i.ev)}</span>` : ''}
      ${i.fix ? `<span class="sci-f">→ ${esc(i.fix)}</span>` : ''}
      <span class="sci-w">${i.ep ? '第 ' + i.ep + ' 集' : '全剧'}${i.line ? ' · 第 ' + i.line + ' 行' : ''}</span>
    </button>`).join('')
    : `<div class="scempty">${S.qcCat || S.qcSev || S.qcEpOnly ? '当前筛选下没有问题' : '没有发现问题'}</div>`;

  host.innerHTML = `<div class="wvsec-t">素材 ingest · 剧本与体检
      <span class="scsum">${sum.episodes || 0} 集 · ${(sum.chars || 0).toLocaleString()} 字 ·
        体检 <b>${score}</b> 分 · ${sum.clean_episodes || 0}/${sum.episodes || 0} 集零警告</span>
      <button id="sc-refresh" class="sc-ref">重新体检</button></div>
    <div class="scbody">
      <aside class="scrail">
        <div class="scrail-h">剧集<span>${eps.length}</span></div>
        <div class="sclist">${railHtml}</div>
      </aside>
      <section class="scdoc">
        ${docHead}
        <div class="sclines">${lines || '<div class="scempty">这一集没有正文</div>'}</div>
      </section>
      <aside class="scqc">
        <div class="scscore">
          <div class="scnum ${scls}">${score}</div>
          <div class="scmeta">
            <b class="${verdict[1]}">${verdict[0]}</b>
            <span>${sum.error || 0} 严重 · ${sum.warn || 0} 警告 · ${sum.info || 0} 提示</span>
            <span>${sum.rules || 0} 条规则 · ${sum.lines || 0} 行 · ${sum.dialogues || 0} 条台词</span>
          </div>
        </div>
        <div class="sccats">${cats}</div>
        <div class="scfilters">${sevBtns}
          <label class="schk"><input type="checkbox" id="sc-eponly"${S.qcEpOnly ? ' checked' : ''}>仅看本集</label>
        </div>
        ${autoNote}
        <div class="scissues">${issHtml}</div>
      </aside>
    </div>`;

  host.querySelector('#sc-refresh').addEventListener('click', () => mountScript(true));
  host.querySelectorAll('.scep').forEach((b) => b.addEventListener('click', () => {
    const no = Number(b.dataset.ep);
    if (no !== S.scriptEp) loadScript(no);
  }));
  host.querySelectorAll('.sccat').forEach((b) => b.addEventListener('click', () => {
    S.qcCat = S.qcCat === b.dataset.cat ? '' : b.dataset.cat;
    renderScript();
  }));
  host.querySelectorAll('.scsev').forEach((b) => b.addEventListener('click', () => {
    S.qcSev = b.dataset.sev;
    renderScript();
  }));
  const chk = host.querySelector('#sc-eponly');
  if (chk) chk.addEventListener('change', () => { S.qcEpOnly = chk.checked; renderScript(); });
  host.querySelectorAll('.sci').forEach((b) => b.addEventListener('click', () => {
    const ep = Number(b.dataset.ep);
    // 全剧级问题（ep=0）没有具体行可跳，点它就收窄到这一类，比无声无息强
    if (!ep) {
      S.qcCat = b.dataset.cat;
      renderScript();
      return;
    }
    jumpIssue(ep, Number(b.dataset.line));
  }));

  const listBox = host.querySelector('.scissues');
  if (listBox) listBox.scrollTop = keepList;
  const railBox = host.querySelector('.sclist');
  if (railBox) railBox.scrollTop = keepRail;
  const docBox = host.querySelector('.sclines');
  if (docBox) docBox.scrollTop = keepDoc;
}

async function loadScript(no) {
  if (!S.scriptDocs[no]) {
    try {
      S.scriptDocs[no] = await api('/api/script?project_id='
        + encodeURIComponent(S.pid) + '&episode_no=' + no);
    } catch (e) { toast(e.message, true); return; }
  }
  S.scriptEp = no;
  renderScript();
}

async function jumpIssue(ep, line) {
  if (ep && ep !== S.scriptEp) await loadScript(ep);
  const host = document.querySelector('#script-sec');
  if (!host) return;
  const row = line ? host.querySelector(`#sline-${line}`) : null;
  const target = row || host.querySelector('.scdoc');
  if (target) target.scrollIntoView({ block: 'center', behavior: 'smooth' });
  if (row) {
    row.classList.remove('hit');
    void row.offsetWidth;
    row.classList.add('hit');
  }
}

async function mountScript(force) {
  const host = document.querySelector('#script-sec');
  if (!host) return;
  host.innerHTML = `<div class="wvsec-t">素材 ingest · 剧本与体检</div>
    <div class="scbody"><div class="scload">正在读取剧本并跑体检…</div></div>`;
  if (force) { S.qc = null; S.scriptDocs = {}; }
  if (!S.qc) {
    try {
      S.qc = await api('/api/scriptcheck?project_id=' + encodeURIComponent(S.pid));
    } catch (e) {
      host.innerHTML = `<div class="wvsec-t">素材 ingest · 剧本与体检</div>
        <div class="scerr">体检失败：${esc(e.message)}</div>`;
      return;
    }
  }
  const withText = (S.qc.episodes || []).filter((e) => e.chars > 0);
  if (!withText.length) { renderScript(); return; }
  const keep = withText.some((e) => e.no === S.scriptEp) ? S.scriptEp : withText[0].no;
  if (!S.scriptDocs[keep]) {
    try {
      S.scriptDocs[keep] = await api('/api/script?project_id='
        + encodeURIComponent(S.pid) + '&episode_no=' + keep);
    } catch (e) {
      host.innerHTML = `<div class="wvsec-t">素材 ingest · 剧本与体检</div>
        <div class="scerr">读取剧本失败：${esc(e.message)}</div>`;
      return;
    }
  }
  S.scriptEp = keep;
  renderScript();
  if (S.qcJump) {
    const line = S.qcJump;
    S.qcJump = 0;
    setTimeout(() => jumpIssue(S.scriptEp, line), 80);
  }
}

/* ---------------- Web 视图 ---------------- */
/* ---------------- Web 视图滚动锚定 ---------------- */
// 数值恢复 scrollTop 的前提是上方内容高度不变——但指引卡随流程状态变、
// 队列条时有时无、脚本体检区是异步加载的。高度一变，恢复的数值就指错
// 地方，用户看到的就是滚动条自己乱跳。改成锚定"视口顶部附近那一行"：
// 刷新后把同一行放回原来的视口偏移，上方内容多高都不影响。
function scrollAnchor(box) {
  const bc = box.getBoundingClientRect();
  const rows = box.querySelectorAll('[data-ep], .wshot');
  for (const r of rows) {
    const rc = r.getBoundingClientRect();
    if (rc.bottom > bc.top + 40) {
      return {
        key: r.dataset.shot ? 's' + r.dataset.shot : 'e' + r.dataset.ep,
        off: rc.top - bc.top,
      };
    }
  }
  return null;
}

function applyScrollAnchor(box, a) {
  if (!a) return;
  const sel = a.key[0] === 's'
    ? `.wshot[data-shot="${CSS.escape(a.key.slice(1))}"]`
    : `[data-ep="${CSS.escape(a.key.slice(1))}"]`;
  const n = box.querySelector(sel);
  if (!n) return;
  const bc = box.getBoundingClientRect();
  const rc = n.getBoundingClientRect();
  box.scrollTop += rc.top - bc.top - a.off;
}

function renderWeb() {
  const box = $('#webview');
  if (!box) return;
  const shots = S.data.shots || [];
  const assets = S.data.assets || [];
  const proj = S.data.project || {};
  const st = S.data.stats || {};
  const anchor = scrollAnchor(box);

  const head = `<div class="wvhead">
      <div>
        <div class="eyebrow">分镜审片 · Web 视图</div>
        <h1>${esc(proj.episode || 'E01')} · ${esc(proj.name || '未命名项目')}</h1>
        <div class="sub">${(S.data.episodes || []).length} 集 · ${shots.length} 镜 · ${st.seconds || 0}s 成片 · 已出片 ${st.rendered || 0} ·
          首帧 ${st.firstframes || 0} · 累计渲染 ${fmtSec(st.render_seconds)} · seed ${esc(proj.seed)}</div>
      </div>
      <div class="spacer" style="flex:1"></div>
      <button id="wv-to-canvas">在画布中查看</button>
    </div>`;

  const q = S.data.queue || {};
  const qbar = q.ok ? `<div class="qbar2 ${q.ahead ? 'busy' : ''}">
      <span>${q.ahead ? `ComfyUI 前方还有 <b>${q.ahead}</b> 个任务（含人工提交）` : 'ComfyUI 队列空闲'}</span>
      <span class="qmeta">运行中 ${q.running.length} · 等待 ${q.pending.length} · 本程序 ${q.mine} · 共 ${q.total}</span>
    </div>` : '';

  const pipe = S.data.pipeline || [];
  const pipeMeta = {
    done: ['已就绪', 'ok'], partial: ['部分', 'run'], manual: ['人工', 'grey'], todo: ['未接入', 'bad'],
  };
  const pipeDone = pipe.filter((x) => x.status === 'done').length;
  const pipeHtml = pipe.length ? `<div class="wvsec-t">九段式流程 · ${pipeDone}/9 已就绪 · 悬停看缺口说明</div>
    <div class="wpipe">${pipe.map((x, i) => {
      const meta = pipeMeta[x.status] || ['-', 'grey'];
      return `<div class="wpstep ${x.status} link" data-pipe="${x.key}" title="${esc(x.note)}">
        <div class="wph"><span class="wpno">${i + 1}</span><span class="wpn">${esc(x.name)}</span>
          <span class="pill ${meta[1]}" style="margin-left:auto">${meta[0]}</span></div>
        <div class="wpm">${esc(x.metric)}</div>
        <div class="wpx">${esc(x.note)}</div>
      </div>`;
    }).join('')}</div>` : '';

  const qaSum = S.data.qa || {};
  const dialogue = shots.filter((x) => (x.dialogue || '').trim()).length;
  const anchors = `<div class="wvatop">
      <div class="wvcard"><div class="wk">风格锚 · 作用于每一镜</div>
        <p>${esc(short(proj.style_prefix || '未设置', 160))}</p></div>
      <div class="wvcard"><div class="wk">对白轴</div>
        <p>${dialogue}/${shots.length} 镜有台词；台词与音效写在镜头表里，随 H3 原生音轨出片，未接 TTS / 字幕</p></div>
      <div class="wvcard"><div class="wk">质检结论</div>
        <p>通过 <b style="color:#6fe0c6">${qaSum.pass || 0}</b> · 不通过 <b style="color:#ff9a9a">${qaSum.fail || 0}</b> ·
           未完成 <b style="color:#ffc663">${qaSum.pending || 0}</b></p></div>
    </div>`;

  const missN = assets.filter((a) => !a.exists).length;
  const assetsHtml = assets.length ? `<div class="wvsec-t">素材库 · 项目级统一管理（人物 / 环境 / 道具）
      <button id="asset-fill" class="wsep-f" title="用 Qwen-Image-2.1 按素材描述出锚图（已有图的跳过）"
        ${missN ? '' : 'disabled'}>${missN ? `补齐缺图 ${missN}` : '全部有图'}</button>
      <span class="wvsec-note">缺图的素材可先让模型出初稿，再人工替换</span></div>
    ${anchors}
    <div class="wgrps">${KIND_ORDER.map((k) => {
      const items = (S.data.library || {})[k] || [];
      if (!items.length) {
        return `<div class="wgrp"><div class="wgrp-h"><span class="rtki ${k}">${KIND_ICON[k]}</span>
          ${KIND_NAME[k]}<span class="wgrp-n">0 项</span></div>
          <div class="wgrp-b"><div class="rtempty">还没有登记${KIND_NAME[k]}</div></div></div>`;
      }
      return `<div class="wgrp"><div class="wgrp-h"><span class="rtki ${k}">${KIND_ICON[k]}</span>
        ${KIND_NAME[k]}<span class="wgrp-n">${items.length} 项 ·
        ${items.filter((a) => a.used_count).length} 已用</span></div>
      <div class="wgrp-b">${items.map((a) => {
        const im = a.image || {};
        const run = im.status === 'running' ? '生成中' : im.status === 'queued' ? '排队中' : '';
        return `<div class="acard${a.exists ? '' : ' miss'}${run ? ' run' : ''}"
          data-asset="${a.id}" data-url="${esc(a.url || '')}" title="${esc(a.summary || a.filename || '')}">
        <div class="acard-img">${a.url ? `<img src="${a.url}" loading="lazy" alt="">`
          : `<span>${KIND_ICON[k]}</span>`}</div>
        <div class="acard-n">${esc(a.name || '未命名')}</div>
        <div class="acard-m">${run || (a.used_count ? a.used_count + ' 镜引用' : (a.exists ? '未使用' : '缺图 · 可生成'))}</div>
      </div>`;
      }).join('')}</div></div>`;
    }).join('')}</div>` : '<div class="wempty">还没有登记素材</div>';

  const qLabels = { identity: '身份', av_sync: '口型', loudness: '响度', clean_frame: '画面', spec: '规格' };
  const qkeys = (qaSum.labels || []).map((x) => x.key);
  const qaAuto = shots.filter((x) => Object.values(x.qa || {}).some((v) => v.source === 'auto')).length;
  const qaHtml = `<div class="wvsec-t">质检 · 规格/响度自动测量 + 人工勾选</div>
    <div class="qabar">
      <span>通过 <b style="color:#6fe0c6">${qaSum.pass || 0}</b></span>
      <span>不通过 <b style="color:#ff9a9a">${qaSum.fail || 0}</b></span>
      <span>未完成 <b style="color:#ffc663">${qaSum.pending || 0}</b></span>
      <span>自动测量 <b id="qa-auto-count">${qaAuto}</b>/${shots.length} 镜</span>
      <button id="qa-auto-run" class="qaauto">自动测量全部</button>
      <span class="qatip">规格/响度由 ffprobe + ebur128 自动判定（标 ⚙）；身份/口型/画面抽帧后人工勾选</span>
    </div>
    <table class="wtable qa"><thead><tr><th style="width:96px">镜头</th>
      ${qkeys.map((k) => `<th style="text-align:center" title="${esc(((qaSum.labels || []).find((l) => l.key === k) || {}).label || '')}">${qLabels[k] || k}</th>`).join('')}
      <th style="width:92px">结论</th><th style="width:80px"></th></tr></thead>
      <tbody>${shots.map((x) => {
        const q = x.qa || {};
        const cells = qkeys.map((k) => {
          const it = q[k];
          const cls = !it ? 'none' : (it.passed ? 'ok' : 'no');
          const txt = !it ? '·' : (it.passed ? '✓' : '✕');
          const auto = it && it.source === 'auto';
          const tip = (it && it.note) ? it.note + ' · ' + (it.checked_at || '') : '未检';
          return `<td style="text-align:center"><button class="qab ${cls}${auto ? ' auto' : ''}" data-shot="${esc(x.code)}"
            data-q="${k}" title="${esc(tip)}">${txt}${auto ? '<sup>⚙</sup>' : ''}</button></td>`;
        }).join('');
        const stt = x.qa_status;
        const touched = qkeys.some((k) => q[k]);
        const pill = stt === 'pass' ? 'ok' : stt === 'fail' ? 'bad' : touched ? 'run' : 'grey';
        const label = stt === 'pass' ? '通过' : stt === 'fail' ? '不通过' : touched ? '未完成' : '未检';
        const frames = S.data.qa_frames && S.data.qa_frames[x.code] || [];
        const fbtn = frames.length ? `<button class="qaframe" data-shot="${esc(x.code)}" title="抽 3 帧人工核对身份/口型/画面">抽帧 ${frames.length}</button>` : '';
        return `<tr><td class="mono">${esc(x.code)}</td>${cells}
          <td><span class="pill ${pill}">${label}</span></td>
          <td><button class="qaall" data-shot="${esc(x.code)}">全通过</button>${fbtn}</td></tr>`;
      }).join('')}</tbody></table>`;

  // 只读审计 + 群演卡：默认折叠，点「运行」才并发拉 4 个只读接口。
  // 折叠态高度固定，且结果写进 #audit-body 内部滚动区，不会顶动上方分镜列表
  // （用户明确要求过 Web 视图滚动条不要乱跳）。
  const auditHtml = `<div class="wvsec-t">只读审计 · 引用 / 废帧 / 群演 / 裁切契约
      <button id="audit-run" class="wsep-f" title="全部只读，不写库、不排队、不拦截出片">运行审计</button>
      <span class="wvsec-note">告警不拦截 · 群演卡在这里建档</span></div>
    <div class="auditbox">
      <div id="audit-body"><div class="wempty" style="padding:14px">点「运行审计」查看引用校验、首帧废图、群演缺口与裁切契约建议</div></div>
      <div id="gc-host"></div>
    </div>`;

  const tasks = (S.data.tasks || []).slice(0, 12);
  const tasksHtml = `<div class="wvsec-t">最近任务 · ${tasks.length}</div>
    ${tasks.length ? `<table class="wtable"><thead><tr>
        <th style="width:88px">状态</th><th style="width:96px">类型</th><th style="width:118px">镜头</th>
        <th style="width:150px">时间</th><th>prompt_id</th></tr></thead><tbody>
        ${tasks.map((t) => {
          const cls = t.status === 'success' ? 'ok' : t.status === 'failed' ? 'bad'
            : (t.status === 'running' || t.status === 'queued') ? 'run' : 'grey';
          return `<tr><td><span class="pill ${cls}">${esc(t.status)}</span></td>
            <td>${esc(t.kind)}</td><td class="mono">${esc(t.shot_code || '-')}</td>
            <td>${esc(t.created_at || '-')}</td>
            <td class="mono" style="color:#66707f">${esc(t.prompt_id || '-')}</td></tr>`;
        }).join('')}</tbody></table>`
      : '<div class="wempty">还没有任务记录</div>'}`;

  // 分镜按剧集分组：树里点某一集会滚到这里的对应段
  const epSecs = [];
  shots.forEach((s) => {
    const no = s.episode_no || 0;
    let sec = epSecs[epSecs.length - 1];
    if (!sec || sec.no !== no) {
      sec = { no, ep: s.episode || {}, list: [] };
      epSecs.push(sec);
    }
    sec.list.push(s);
  });
  const shotsHtml = epSecs.length ? epSecs.map((sec) => {
    const dur = sec.list.reduce((a, x) => a + (Number(x.seconds) || 0), 0);
    const done = sec.list.filter((x) => (x.render || {}).status === 'success').length;
    const ffN = sec.list.filter((x) => x.first_frame_exists).length;
    return `<div class="wsep" data-ep="${sec.no}">
        <span class="wsep-no">第 ${sec.no} 集</span>
        <span class="wsep-t">${esc(sec.ep.title || '')}</span>
        <span class="wsep-m">${sec.list.length} 镜 · ${Math.round(dur)}s · 出片 ${done} · 首帧 ${ffN}/${sec.list.length}</span>
        <button class="wsep-b" data-bindall="${sec.no}"
          title="按台词自动认人、按场景头认景，写进参考槽；手动锁定的槽不动">自动绑定</button>
        <button class="wsep-f" data-ffall="${sec.no}"
          title="用 Qwen-Image-2.1 为这一集补齐还缺的首帧（已有的跳过）">补齐首帧</button>
        <button class="wsep-x" data-export="${sec.no}" title="只导出这一集的交付包">导出本集</button>
      </div>${sec.list.map(webShotRow).join('')}`;
  }).join('') : '<div class="wempty">这个项目还没有镜头</div>';

  box.innerHTML = `<div class="wvwrap">${head}${qbar}
    <div id="gcard-slot"></div>${pipeHtml}
    <div data-sec="script" id="script-sec"></div>
    <div data-sec="assets">${assetsHtml}</div>
    <div data-sec="shots">
      <div class="wvsec-t">分镜 · ${shots.length} 镜 / ${epSecs.length} 集</div>
      ${shotsHtml}
    </div>
    <div data-sec="qa">${qaHtml}</div>
    <div data-sec="audit">${auditHtml}</div>
    <div data-sec="tasks">${tasksHtml}</div></div>`;

  // 制作向导卡片：插在标题与九段流程之间，是这一页最先看到的「该干什么」
  const slot = box.querySelector('#gcard-slot');
  if (slot) {
    if (S.data.guide) {
      const gc = guideCard(S.data.guide);
      slot.innerHTML = gc.html;
      wireGuideCard(slot.querySelector('.gcard'), gc.acts);
    } else {
      slot.remove();
    }
  }

  // 交互
  box.querySelector('#wv-to-canvas').addEventListener('click', () => setMode('canvas'));
  const PIPE_SEC = {
    ingest: 'script', script: 'script', assets: 'assets', storyboard: 'shots',
    bind: 'shots', generate: 'shots', audio: 'shots', compose: 'shots', qa: 'qa',
  };
  box.querySelectorAll('.wpstep[data-pipe]').forEach((n) => {
    n.addEventListener('click', () => scrollToSection(PIPE_SEC[n.dataset.pipe] || 'shots'));
  });
  box.querySelectorAll('.wsep-x').forEach((b) => {
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      exportEpisode(b.dataset.export, b);
    });
  });
  box.querySelectorAll('.wsep-f').forEach((b) => {
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      genEpisodeFirstframes(b.dataset.ffall, b);
    });
  });
  box.querySelectorAll('.wsep-b').forEach((b) => {
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      autoBindEpisode(b.dataset.bindall, b);
    });
  });

  box.querySelectorAll('.acard').forEach((n) => {
    n.addEventListener('click', (e) => {
      e.stopPropagation();
      const a = assetOf(n.dataset.asset);
      if (a) openAsset(a.id);
    });
  });
  const afill = box.querySelector('#asset-fill');
  if (afill) afill.addEventListener('click', (e) => {
    e.stopPropagation();
    genMissingAssetImages(null, afill);
  });
  box.querySelectorAll('.qab').forEach((b) => {
    b.addEventListener('click', (e) => { e.stopPropagation(); qaCycle(b.dataset.shot, b.dataset.q); });
  });
  box.querySelectorAll('.qaall').forEach((b) => {
    b.addEventListener('click', (e) => { e.stopPropagation(); qaAllPass(b.dataset.shot); });
  });
  const autoBtn = box.querySelector('#qa-auto-run');
  if (autoBtn) autoBtn.addEventListener('click', (e) => { e.stopPropagation(); qaAutoRun(); });
  const auditRun = box.querySelector('#audit-run');
  if (auditRun) auditRun.addEventListener('click', (e) => { e.stopPropagation(); runAudit(); });
  // 群演卡表单是异步挂进来的，用事件委托避免每次重绘都要重新绑定
  const gcHost = box.querySelector('#gc-host');
  if (gcHost) {
    gcHost.addEventListener('click', (e) => {
      const add = e.target.closest('#gc-add');
      if (add) { e.stopPropagation(); gcAdd(); return; }
      const del = e.target.closest('.gc-chip button[data-gc]');
      if (del) { e.stopPropagation(); gcDel(del.dataset.gc); return; }
      const mig = e.target.closest('#gc-migrate');
      if (mig) { e.stopPropagation(); gcMigrate(); }
    });
    gcHost.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && e.target.closest('.gc-form')) { e.preventDefault(); gcAdd(); }
    });
  }
  if (S.auditData) renderAudit(S.auditData);
  box.querySelectorAll('.qaframe').forEach((b) => {
    b.addEventListener('click', (e) => { e.stopPropagation(); qaShowFrames(b.dataset.shot); });
  });
  box.querySelectorAll('.wshot').forEach((row) => {
    row.addEventListener('click', (e) => {
      const tb = e.target.closest('.wtab');
      if (tb && !tb.classList.contains('off')) {
        e.stopPropagation();
        const kind = tb.dataset.tab;
        S.cardTab[row.dataset.shot] = kind;
        swapWebMedia(row, row.dataset.shot, kind);
        return;
      }
      const b = e.target.closest('button[data-act]');
      if (b) {
        e.stopPropagation();
        const act = b.dataset.act;
        if (act === 'detail') openDrawer(row.dataset.shot);
        if (act === 'review') showReview(row.dataset.shot ? (shotOf(row.dataset.shot) || {}).episode_no : null, row.dataset.shot);
        if (act === 'firstframe') genFirstframe(row.dataset.shot);
        if (act === 'preview') runTask('preview', row.dataset.shot);
        if (act === 'render') runTask('render', row.dataset.shot);
        return;
      }
      if (e.target.closest('video, .wrefs figure:not(.ff)')) return;
      openDrawer(row.dataset.shot);
    });
    row.querySelectorAll('.wrefs figure.ff').forEach((f) => {
      f.addEventListener('click', (e) => {
        e.stopPropagation();
        if (f.classList.contains('missing')) genFirstframe(row.dataset.shot);
        else { S.tab = 'media'; openDrawer(row.dataset.shot); }
      });
    });
    bindWebVideo(row, row.dataset.shot);
  });

  // 刷新后恢复正在播放的那一镜
  if (S.webPlay && S.webPlay.on) {
    const v = box.querySelector(`video[data-shot="${S.webPlay.code}"]`);
    if (v) {
      try { v.currentTime = S.webPlay.t || 0; } catch (e) { /* 元数据未就绪 */ }
      v.play().catch(() => {});
    }
  }
  applyScrollAnchor(box, anchor);
  // 脚本体检区：有缓存就同步重画（内容不变、高度不变），别重置成一行加载提示
  // ——它在分镜列表上方，先缩后涨会把整页顶得一跳一跳。首次进入才走异步挂载。
  if (S.qc && S.scriptEp && (S.scriptDocs || {})[S.scriptEp]) renderScript();
  else mountScript(false);
}

async function qaSave(code, items) {
  const s = shotOf(code) || {};
  const tid = (s.render && s.render.task_id) || (s.preview && s.preview.task_id) || '';
  try {
    await api('/api/qa', {
      method: 'POST',
      body: { project_id: S.pid, shot_code: code, task_id: tid, items },
    });
    await refresh(true);
  } catch (e) { toast(e.message, true); }
}

function qaCycle(code, key) {
  const s = shotOf(code) || {};
  const q = s.qa || {};
  const cur = q[key];
  const nextPass = !(cur && cur.passed);
  const items = Object.keys(q).filter((k) => k !== key)
    .map((k) => ({ key: k, passed: !!q[k].passed, note: q[k].note || '' }));
  items.push({ key, passed: nextPass, note: cur ? cur.note || '' : '' });
  qaSave(code, items);
}

function qaAllPass(code) {
  const s = shotOf(code) || {};
  const q = s.qa || {};
  const labels = (S.data.qa && S.data.qa.labels) || [];
  qaSave(code, labels.map((l) => ({ key: l.key, passed: true, note: (q[l.key] || {}).note || '' })));
}

async function qaAutoRun() {
  const btn = document.querySelector('#qa-auto-run');
  if (btn) { btn.disabled = true; btn.textContent = '测量中…'; }
  try {
    const r = await api('/api/qa/auto', {
      method: 'POST', body: { project_id: S.pid },
    });
    await refresh(true);
    toast(`自动测量 ${r.measured || 0} 镜 · 规格/响度写入 ${r.written || 0} 项`
      + (r.spread != null ? ` · 镜头间响度跳变 ${r.spread}dB` : ''));
  } catch (e) {
    toast(e.message, true);
    if (btn) { btn.disabled = false; btn.textContent = '自动测量全部'; }
  }
}

function qaShowFrames(code) {
  const urls = (S.data.qa_frames && S.data.qa_frames[code]) || [];
  if (!urls.length) return;
  let box = document.querySelector('#qa-lightbox');
  if (!box) {
    box = document.createElement('div');
    box.id = 'qa-lightbox';
    box.className = 'qa-lightbox';
    document.body.appendChild(box);
  }
  box.innerHTML = `<div class="qlb-inner">
    <div class="qlb-head"><b>${esc(code)} · 抽帧核对</b>
      <span>身份 / 口型 / 画面需人工勾选，自动测量只覆盖规格与响度</span>
      <button id="qlb-close">关闭</button></div>
    <div class="qlb-grid">${urls.map((u, i) => `<figure><img src="${esc(u)}" alt="frame ${i + 1}">
      <figcaption>${['15%', '50%', '85%'][i] || i + 1}</figcaption></figure>`).join('')}</div>
  </div>`;
  box.classList.add('show');
  box.querySelector('#qlb-close').addEventListener('click', () => box.classList.remove('show'));
  box.addEventListener('click', (e) => { if (e.target === box) box.classList.remove('show'); });
}

/* ---------------- 抽屉 ---------------- */
function markSel(code) {
  document.querySelectorAll('.card, .wshot').forEach((c) => c.classList.toggle('sel', c.dataset.shot === code));
}
function openDrawer(code) {
  S.sel = code;
  S.selAsset = null;
  S.tab = 'prompt';
  S.edit = {};
  $('#drawer').classList.remove('asset-mode');
  document.querySelectorAll('#d-tabs button').forEach((b) => {
    b.classList.toggle('hidden', b.dataset.tab === 'asset');
  });
  markSel(code);
  $('#drawer').classList.add('open');
  renderDrawer();
}
function closeDrawer() {
  $('#drawer').classList.remove('open', 'asset-mode');
  S.sel = null;
  S.selAsset = null;
  markSel(null);
}

function shotOf(code) {
  return (S.data.shots || []).find((s) => s.code === code);
}

function renderDrawer() {
  if (S.tab === 'asset' && S.selAsset) return renderAssetDrawer(assetOf(S.selAsset));
  const s = shotOf(S.sel);
  if (!s) return;
  $('#drawer').classList.remove('asset-mode');
  const best = s.render || s.preview;
  $('#d-title').textContent = s.code;
  const pill = $('#d-pill');
  const st = s.render ? s.render.status : 'none';
  pill.className = 'pill ' + (st === 'success' ? 'ok' : st === 'running' || st === 'queued' ? 'run' : st === 'failed' ? 'bad' : 'grey');
  pill.textContent = st === 'success' ? '已出片' : st === 'running' ? '渲染中' : st === 'queued' ? '排队' : st === 'failed' ? '失败' : '未渲染';

  document.querySelectorAll('#d-tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === S.tab));
  const box = $('#d-body');
  box.innerHTML = '';

  if (S.tab === 'prompt') {
    const spec = (best && best.spec) || {};
    const full = S.edit.prompt != null ? S.edit.prompt : (spec.prompt || '');

    box.appendChild(el('div', 'sec', `<h4>实际提交的提示词（可改）</h4>
      <p class="tip">保存时只回写这三个位置：<b>CUT 1 段</b> → 动作描述、<b>台词行</b> → 台词、<b>overall_soundscape 行</b> → 音效。
      风格前缀与参考图锁定行请在项目页修改，改了这里不会生效。</p>`));
    const ta = el('textarea', 'prompt');
    ta.value = full;
    ta.spellcheck = false;
    ta.addEventListener('input', () => { S.edit.prompt = ta.value; });
    box.lastChild.appendChild(ta);

    const grid = el('div', 'sec');
    grid.innerHTML = `<h4>分镜字段</h4>
      <dl class="kv">
        <dt>时长</dt><dd>${esc(s.seconds)} s</dd>
        <dt>台词</dt><dd>${s.dialogue ? esc(s.dialogue) : '<span style="color:#66707f">无</span>'}</dd>
        <dt>音效</dt><dd>${s.soundscape ? esc(s.soundscape) : '<span style="color:#66707f">无</span>'}</dd>
        <dt>动作描述</dt><dd class="mono" style="font-size:11.5px;color:#9aa4b8">${esc(s.body)}</dd>
      </dl>
      <div style="display:flex;gap:6px;margin-top:9px">
        <button data-copy="prompt">复制提示词</button>
        <button data-act-drawer="review" class="rv-mini">审片${reviewPill(s)}</button>
      </div>`;
    box.appendChild(grid);
    grid.querySelector('[data-copy="prompt"]').addEventListener('click', () => {
      navigator.clipboard.writeText(full).then(() => toast('提示词已复制')).catch(() => toast('复制失败', true));
    });
    grid.querySelector('[data-act-drawer="review"]').addEventListener('click',
      () => showReview(s.episode_no, s.code));

    const bindSec = el('div', 'sec');
    const groups = KIND_ORDER.map((k) => {
      const items = (S.data.library || {})[k] || [];
      if (!items.length) return '';
      return `<optgroup label="${KIND_NAME[k]}">${items.map((a) =>
        `<option value="${a.id}">${esc(a.name || a.code || a.id)}</option>`).join('')}</optgroup>`;
    }).join('');
    const bound = s.assets || [];
    const manual = s.ref_manual || [];

    // 三个参考槽逐个可改：换人 / 清空（锁住）/ 恢复自动。锁住的槽自动绑定不会碰。
    const slotRows = ['ref_a', 'ref_b', 'ref_scene'].map((k) => {
      const own = s[k + '_asset'];
      const isManual = manual.includes(k);
      const url = s[k + '_url'];
      const title = own ? (own.name || own.code) : (s[k] ? '未登记的图' : '空');
      const kindList = k === 'ref_scene' ? ['scene', 'prop'] : ['character'];
      const opts = kindList.map((kind) => {
        const items = (S.data.library || {})[kind] || [];
        if (!items.length) return '';
        return `<optgroup label="${KIND_NAME[kind]}">${items.map((a) =>
          `<option value="${a.id}"${own && own.id === a.id ? ' selected' : ''}>`
          + `${esc(a.name || a.code || a.id)}${a.exists ? '' : '（缺图）'}</option>`).join('')}</optgroup>`;
      }).join('');
      return `<div class="slotrow${isManual ? ' manual' : ''}">
        <div class="slotthumb">${url ? `<img src="${url}" alt="">` : '<span>空</span>'}</div>
        <div class="slotmeta">
          <div class="slotname">${SLOT_NAME[k]} · ${esc(title)}
            ${isManual ? '<span class="slock" title="人工锁定：自动绑定不会覆盖">手动</span>'
              : (own ? '<span class="sauto">自动</span>' : '')}</div>
          <div class="slotfile mono">${esc(s[k] || '未写入参考图')}</div>
        </div>
        <div class="slotacts">
          <select class="slotpick" data-slot="${k}" title="换一张">
            <option value="">换素材…</option>${opts}
          </select>
          <button class="mini" data-clearslot="${k}" title="清空并锁住">清空</button>
          ${isManual ? `<button class="mini" data-unlock="${k}" title="解锁并按剧本重新自动绑定">恢复自动</button>` : ''}
        </div>
      </div>`;
    }).join('');

    bindSec.innerHTML = `<h4>参考槽 · 自动绑定 / 手动改
        <span style="margin-left:auto;display:flex;gap:6px">
          <button class="mini" id="bind-auto">重算本镜</button>
          ${manual.length ? '<button class="mini" id="bind-unlock-all">全部恢复自动</button>' : ''}
        </span></h4>
      <div class="slotgrid">${slotRows}</div>
      <h4 style="margin-top:12px">关联素材（${bound.length}）</h4>
      <div class="achips">${bound.length ? bound.map((a) => `<span class="abind">
        <i class="rtki ${a.kind}">${KIND_ICON[a.kind] || '·'}</i>${esc(a.name)}
        <button data-unbind="${a.id}" title="解除绑定">×</button></span>`).join('')
        : '<span style="color:#66707f;font-size:12px">这一镜还没有绑定人物/环境/道具</span>'}</div>
      <div class="bindrow">
        <select id="bind-asset">${groups || '<option value="">素材库为空</option>'}</select>
        <select id="bind-slot">
          <option value="">仅登记</option>
          <option value="ref_a">角色槽 A</option>
          <option value="ref_b">角色槽 B</option>
          <option value="ref_scene">场景/道具槽</option>
        </select>
        <button id="bind-add" class="cool">绑定</button>
      </div>
      <p class="tip">自动绑定按台词认人（说话人先占 A 槽）、按场景头认景、道具只登记；
        改过的槽会锁住，剧本再变也不会被覆盖。改完直接「预览」/「生产」即按新参考重出。</p>`;
    box.appendChild(bindSec);

    bindSec.querySelector('#bind-auto').addEventListener('click', () => autoBindShot(s.code));
    const unlockAll = bindSec.querySelector('#bind-unlock-all');
    if (unlockAll) unlockAll.addEventListener('click', () => unlockRefSlot(s.code, null));
    bindSec.querySelectorAll('.slotpick').forEach((sel) => {
      sel.addEventListener('change', async () => {
        const aid = sel.value;
        if (!aid) return;
        try {
          await api(`/api/shots/${s.id}/assets`,
            { method: 'POST', body: { asset_id: aid, slot: sel.dataset.slot } });
          toast(`已换到${SLOT_NAME[sel.dataset.slot]}并锁住`);
          await refresh(true);
          renderDrawer();
        } catch (e) { toast(e.message, true); }
      });
    });
    bindSec.querySelectorAll('[data-clearslot]').forEach((btn) => {
      btn.addEventListener('click', () => clearRefSlot(s.code, btn.dataset.clearslot));
    });
    bindSec.querySelectorAll('[data-unlock]').forEach((btn) => {
      btn.addEventListener('click', () => unlockRefSlot(s.code, btn.dataset.unlock));
    });

    bindSec.querySelector('#bind-add').addEventListener('click', async () => {
      const aid = bindSec.querySelector('#bind-asset').value;
      if (!aid) { toast('素材库为空', true); return; }
      try {
        await api(`/api/shots/${s.id}/assets`, {
          method: 'POST',
          body: { asset_id: aid, slot: bindSec.querySelector('#bind-slot').value },
        });
        toast('已绑定');
        await refresh(true);
        renderDrawer();
      } catch (e) { toast(e.message, true); }
    });
    bindSec.querySelectorAll('[data-unbind]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          await api(`/api/shots/${s.id}/assets?asset_id=${encodeURIComponent(btn.dataset.unbind)}`,
            { method: 'DELETE' });
          toast('已解除');
          await refresh(true);
          renderDrawer();
        } catch (e) { toast(e.message, true); }
      });
    });
  }

  if (S.tab === 'spec') {
    const spec = (best && best.spec) || {};
    const media = (best && best.media && best.media[0]) || {};
    const rows = [
      ['分辨率', spec.width ? `${spec.width}×${spec.height}` : (media.width ? media.width + '×' + media.height : '-')],
      ['采样器', spec.sampler || '-'],
      ['步数', spec.steps != null ? spec.steps + ' 步（ManualSigmas）' : '-'],
      ['种子', spec.seed != null ? spec.seed : '-'],
      ['帧率', (spec.fps || media.fps || '-') + ' fps'],
      ['帧数', media.frames || spec.frames || '-'],
      ['时长', (media.duration || '-') + ' s'],
      ['体积', fmtBytes(media.bytes)],
      ['渲染耗时', best && best.elapsed ? fmtSec(best.elapsed) : '-'],
      ['prompt_id', (best && best.prompt_id) || '-'],
      ['节点数', spec.nodes || '-'],
    ];
    const kv = rows.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('');
    const models = (spec.models || []).map((m) => `<div class="trow">
        <span class="st mono" style="color:#f5a524">${esc(m.role)}</span>
        <span class="mono" style="flex:1;word-break:break-all">${esc(m.name)}</span>
        ${m.strength != null ? `<span style="color:#9aa4b8">@${m.strength}</span>` : ''}
      </div>`).join('') || '<div style="color:#66707f;font-size:12px">无模型信息</div>';
    box.appendChild(el('div', 'sec', `<h4>出片规格</h4><dl class="kv">${kv}</dl>`));
    box.appendChild(el('div', 'sec', `<h4>调用的模型栈</h4>${models}`));
    const refs = ['ref_a', 'ref_b', 'ref_scene'].map((k) => `<dt>${k.replace('ref_', '参考 ')}</dt><dd class="mono" style="font-size:11px">${esc(s[k] || '未设置')}</dd>`).join('');
    box.appendChild(el('div', 'sec', `<h4>参考图</h4><dl class="kv">${refs}</dl>`));
  }

  if (S.tab === 'media') {
    const ffT = s.firstframe || {};
    const ffSpec = ffT.spec || {};
    const ffStat = { success: '成功', running: '生成中', queued: '排队', failed: '失败', cancelled: '已取消' }[ffT.status] || '未生成';
    const ffDim = ffSpec.width ? `${ffSpec.width}×${ffSpec.height}` : '-';
    const ffSec = el('div', 'sec');
    ffSec.innerHTML = `<h4>首帧图 · Qwen-Image-2.1</h4>
      ${s.first_frame_url
        ? `<a class="ffbig" href="${s.first_frame_url}" target="_blank" title="在新标签页看原图"><img src="${s.first_frame_url}" alt="首帧"></a>`
        : '<div class="ffempty">这一镜还没有首帧</div>'}
      <dl class="kv">
        <dt>状态</dt><dd>${ffStat}</dd>
        <dt>规格</dt><dd>${ffDim} · ${ffSpec.steps != null ? ffSpec.steps + ' 步' : '-'} · ${ffSpec.refs ? ffSpec.refs + ' 张参考' : '无参考图'}</dd>
        <dt>模型</dt><dd class="mono" style="font-size:11px">${esc((ffSpec.models || []).map((x) => x.name).filter(Boolean)[0] || '-')}</dd>
        <dt>耗时</dt><dd>${ffT.elapsed ? fmtSec(ffT.elapsed) : '-'}</dd>
        <dt>文件</dt><dd class="mono" style="font-size:11px;word-break:break-all">${esc(s.first_frame || '未生成')}</dd>
      </dl>
      <div style="display:flex;gap:6px;margin-top:9px">
        <button id="ff-gen" class="cool">${s.first_frame_url ? '重出首帧' : '生成首帧'}</button>
      </div>
      <p class="tip">参考槽 A/B 的定妆图会作为 &lt;image1&gt;/&lt;image2&gt; 一起送进文本编码器；
        单人镜 A/B 是同一张图时自动去重，避免画面里出现两个人。首帧不参与出片闸门，只作审片与图生视频依据。</p>`;
    box.appendChild(ffSec);
    ffSec.querySelector('#ff-gen').addEventListener('click', () => genFirstframe(s.code));

    const all = [];
    ['render', 'preview'].forEach((kind) => ((s[kind] || {}).media || []).forEach((m) => all.push(Object.assign({ kind }, m))));
    if (all.length) {
      const pl = el('div', 'sec');
      pl.innerHTML = `<h4>播放器</h4>
        <video id="dplayer" controls playsinline preload="metadata"
               style="width:100%;border-radius:12px;background:#000;display:block"
               poster="${all[0].thumb}" src="${all[0].url}"></video>
        <div style="font-size:11.5px;color:#66707f;margin-top:6px" id="dplayer-cap">
          ${esc(all[0].name)} · ${all[0].width || '?'}×${all[0].height || '?'} · ${all[0].duration || '?'}s</div>`;
      box.appendChild(pl);
      const player = pl.querySelector('#dplayer');
      const cap = pl.querySelector('#dplayer-cap');
      ['render', 'preview'].forEach((kind) => {
        const t = s[kind];
        const list = (t && t.media) || [];
        const h = el('div', 'sec');
        h.innerHTML = `<h4>${kind === 'render' ? '生产档成片' : '预览档成片'}${t ? ' · ' + esc(t.status) : ''}</h4>`;
        if (!list.length) {
          h.innerHTML += `<div style="color:#66707f;font-size:12px">还没有产出</div>`;
        } else {
          const wrap = el('div', 'mlist');
          list.forEach((m) => {
            const row = el('div', 'mrow');
            row.innerHTML = `<div class="thumb"><img src="${m.thumb}" alt=""></div>
              <div class="mi"><b>${esc(m.name)}</b>
                ${m.width ? m.width + '×' + m.height + ' · ' : ''}${m.duration || '?'}s · ${fmtBytes(m.bytes)}
              </div>
              <button>播放</button>`;
            const play = () => {
              player.src = m.url; player.poster = m.thumb; player.play().catch(() => {});
              cap.textContent = `${m.name} · ${m.width || '?'}×${m.height || '?'} · ${m.duration || '?'}s`;
            };
            row.querySelector('button').addEventListener('click', play);
            row.querySelector('.thumb').addEventListener('click', play);
            wrap.appendChild(row);
          });
          h.appendChild(wrap);
        }
        box.appendChild(h);
      });
    } else {
      box.appendChild(el('div', 'sec', `<h4>成片</h4><div style="color:#66707f;font-size:12px">还没有任何产出</div>`));
    }
  }

  if (S.tab === 'project') {
    const proj = S.data.project || {};
    const sp = S.edit.style != null ? S.edit.style : (proj.style_prefix || '');
    const sec1 = el('div', 'sec');
    sec1.innerHTML = `<h4>统一风格前缀（作用于每一镜）</h4>`;
    const ta = el('textarea', 'prompt');
    ta.value = sp;
    ta.addEventListener('input', () => { S.edit.style = ta.value; });
    sec1.appendChild(ta);
    const grid = el('div', 'sec');
    grid.innerHTML = `<h4>项目字段</h4>
      <dl class="kv">
        <dt>项目名</dt><dd>${esc(proj.name || '')}</dd>
        <dt>集数</dt><dd>${esc(proj.episode || '')}</dd>
        <dt>种子</dt><dd>${esc(proj.seed)}</dd>
        <dt>镜头数</dt><dd>${(S.data.shots || []).length}</dd>
      </dl>
      <div style="display:flex;gap:6px;margin-top:9px">
        <button id="btn-save-style" class="primary">保存风格前缀</button>
        <button id="btn-add-shot">新增镜头</button>
      </div>`;
    box.appendChild(sec1);
    box.appendChild(grid);

    const cc = continuityCfg(proj);
    const cont = el('div', 'sec');
    cont.innerHTML = `<h4>镜头连贯 · 尾帧接首帧</h4>
      <label class="cont-opt"><input type="checkbox" id="cont-on" ${cc.enabled ? 'checked' : ''}>
        开启：下一镜首帧沿用上一镜尾帧的构图与光线</label>
      <label class="cont-opt"><input type="checkbox" id="cont-cross" ${cc.cross_scene ? 'checked' : ''}>
        允许跨场次接帧（默认关：换 scene 就不接）</label>
      <label class="cont-opt"><input type="checkbox" id="cont-ff" ${cc.fallback_firstframe ? 'checked' : ''}>
        上一镜没成片时退而用它的首帧</label>
      <div style="margin-top:8px"><button id="btn-save-cont" class="cool">保存连贯设置</button></div>`;
    box.appendChild(cont);
    cont.querySelector('#btn-save-cont').addEventListener('click', async () => {
      try {
        const cfg = {
          enabled: cont.querySelector('#cont-on').checked,
          cross_scene: cont.querySelector('#cont-cross').checked,
          fallback_firstframe: cont.querySelector('#cont-ff').checked,
        };
        await api('/api/projects/' + proj.id + '/continuity', {
          method: 'POST', body: { config: cfg },
        });
        toast('连贯设置已保存（下一张首帧生效）');
        await refresh(true);
      } catch (e) { toast(e.message, true); }
    });

    grid.querySelector('#btn-save-style').addEventListener('click', async () => {
      try {
        await api('/api/projects/' + proj.id, { method: 'PUT', body: { style_prefix: ta.value } });
        toast('风格前缀已保存（下一镜生效）');
        S.edit.style = null;
        await refresh(true);
      } catch (e) { toast(e.message, true); }
    });
    grid.querySelector('#btn-add-shot').addEventListener('click', addShot);

    const al = el('div', 'sec');
    al.innerHTML = `<h4>资产锚图</h4>` + (S.data.assets || []).map((a) =>
      `<div class="trow"><span class="st" style="color:#f5a524">${esc(a.role)}</span>
        <span class="mono" style="flex:1;font-size:11px;word-break:break-all">${esc(a.filename || '')}</span>
        <span style="color:${a.exists ? '#35c2a5' : '#ef5f5f'}">${a.exists ? 'OK' : '缺失'}</span></div>`).join('');
    box.appendChild(al);
  }

  if (S.tab === 'log') {
    const tasks = (S.data.tasks || []).filter((t) => t.shot_code === s.code);
    const h = el('div', 'sec', `<h4>任务历史（${tasks.length}）</h4>`);
    if (!tasks.length) h.innerHTML += `<div style="color:#66707f;font-size:12px">无记录</div>`;
    tasks.forEach((t) => {
      const cls = t.status === 'success' ? 'ok' : t.status === 'failed' ? 'bad' : t.status === 'running' || t.status === 'queued' ? 'run' : 'grey';
      const row = el('div', 'trow');
      row.innerHTML = `<span class="pill ${cls} st">${esc(t.status)}</span>
        <span style="width:54px;color:#9aa4b8">${esc(t.kind)}</span>
        <span style="flex:1;color:#66707f">${esc(t.created_at || '')}</span>
        ${t.error ? `<span title="${esc(t.error)}" style="color:#ef5f5f;cursor:help">错误</span>` : ''}`;
      h.appendChild(row);
    });
    box.appendChild(h);
  }
}

/* ---------------- 动作 ---------------- */
async function exportEpisode(no, btn) {
  const n = Number(no);
  if (btn) btn.disabled = true;
  toast(`正在打包第 ${n} 集…`);
  try {
    const r = await api(`/api/export?project_id=${encodeURIComponent(S.pid)}&episode_no=${n}`);
    toast(`第 ${n} 集交付包：${r.filename}（${fmtBytes(r.size)}）`);
    window.open('/api/download?name=' + encodeURIComponent(r.filename), '_blank');
    await refresh(true);
  } catch (e) {
    toast(e.message, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function runTask(kind, code, seed, candidate) {
  try {
    const label = { preview: '预览', render: '生产', firstframe: '首帧', asset: '资产图' }[kind] || kind;
    toast(`${label}任务已提交：${code}${candidate ? '（候选，需采用）' : ''}`);
    const body = { project_id: S.pid, kind, shot_code: code };
    if (seed != null) body.seed = seed;
    if (candidate) body.candidate = true;
    const r = await api('/api/tasks', { method: 'POST', body });
    S.busy[code] = r.task.id;
    await refresh(true);
    pollUntilIdle();
  } catch (e) {
    toast(e.message, true);
  }
}

/* 首帧：Qwen-Image-2.1 逐镜出静帧。单镜与整集都排队走同一条串行流水线。 */
/* 自动绑定：按台词认人（说话人优先占 A 槽）、按场景头认景、道具只登记。
   手动锁定的槽不会被覆盖；改完直接重跑预览/生产即可生效。 */
function bindSummary(r) {
  const s = r.slots || {};
  return `已绑定 ${r.changed_shots || 0} 镜：A ${s.ref_a || 0} · B ${s.ref_b || 0} · 景 ${s.ref_scene || 0}`
    + (r.props ? ` · 道具 ${r.props}` : '')
    + (r.duplicated_b ? ` · 单人镜复用 B ${r.duplicated_b}` : '')
    + (r.locked ? ` · 手动锁定 ${r.locked} 槽跳过` : '')
    + (r.cleared ? ` · 撤掉失效 ${r.cleared}` : '')
    + (r.remaining_no_ref_a ? ` · ${r.remaining_no_ref_a} 镜仍缺 A` : '');
}

async function autoBindEpisode(no, btn) {
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/bind/auto`,
      { method: 'POST', body: { episode_no: no ? Number(no) : null } });
    toast(bindSummary(r));
    await refresh(true);
  } catch (e) {
    toast(e.message, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function autoBindProject(btn) {
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/bind/auto`,
      { method: 'POST', body: {} });
    toast(bindSummary(r));
    await refresh(true);
  } catch (e) {
    toast(e.message, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function autoBindShot(code) {
  const s = shotOf(code);
  if (!s) return;
  try {
    const r = await api(`/api/shots/${s.id}/bind/auto`, { method: 'POST', body: {} });
    toast(bindSummary(r));
    await refresh(true);
    if (S.sel === code) renderDrawer();
  } catch (e) { toast(e.message, true); }
}

async function clearRefSlot(code, slot) {
  const s = shotOf(code);
  if (!s) return;
  try {
    await api(`/api/shots/${s.id}/assets?slot=${encodeURIComponent(slot)}`,
      { method: 'DELETE' });
    toast(`已清空${SLOT_NAME[slot] || slot}并锁住（自动绑定不会再填）`);
    await refresh(true);
    if (S.sel === code) renderDrawer();
  } catch (e) { toast(e.message, true); }
}

async function unlockRefSlot(code, slot) {
  const s = shotOf(code);
  if (!s) return;
  try {
    await api(`/api/shots/${s.id}/refs/unlock`,
      { method: 'POST', body: { slot: slot || null, rebind: true } });
    toast(`已恢复自动绑定${slot ? ' · ' + (SLOT_NAME[slot] || slot) : ''}`);
    await refresh(true);
    if (S.sel === code) renderDrawer();
  } catch (e) { toast(e.message, true); }
}

async function genFirstframe(code) {
  // 单镜重出走候选：先出图给人看，采用才覆盖现有首帧（一键首帧仍走覆盖式批量备齐）
  await runTask('firstframe', code, null, true);
  toast('出图后进「首帧候选」挑一张采用');
}

/* ---------------- 首帧候选：生成→挑图→采用 ---------------- */
async function showFrameCandidates(shotCode) {
  try {
    const q = shotCode ? '?shot_code=' + encodeURIComponent(shotCode) : '';
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/framecands' + q);
    const rows = r.candidates || [];
    const groups = {};
    rows.forEach((c) => (groups[c.shot_code] = groups[c.shot_code] || []).push(c));
    openSheet('首帧候选', rows.length ? `${rows.length} 张 · 采用才覆盖正式首帧` : '还没有候选');
    const body = $('#sheet-body');
    if (!rows.length) {
      body.innerHTML = `<div class="wempty">还没有候选。点某一镜的「首帧」按钮生成，图会先落到这里，
        你看过再决定用哪张——现有的首帧不会被冲掉。</div>`;
      return;
    }
    body.innerHTML = `<div class="era-hint">生成的新图先落候选，<b>采用</b>才会替换该镜的正式首帧（旧图进历史）。
      同镜多张候选里采用一张，其余自动作废。</div>` + Object.entries(groups).map(([code, list]) => `
      <div class="fc-group"><div class="fc-h"><b>${esc(code)}</b>
        <span class="sheet-sub">${list.length} 张候选</span></div>
        <div class="fc-grid">${list.map((c) => `
          <div class="fc-item${c.state !== 'pending' ? ' done' : ''}">
            ${c.exists ? `<img src="${esc(c.url)}" alt="">` : '<div class="fc-miss">文件丢失</div>'}
            <span class="fc-t">${esc(c.created_at || '')}</span>
            ${c.state === 'adopted' ? '<span class="pill ok">已采用</span>'
              : c.state === 'discarded' ? '<span class="pill grey">已作废</span>'
              : `<button class="fc-adopt warm" data-cid="${esc(c.id)}">采用</button>
                 <button class="fc-drop" data-cid="${esc(c.id)}">丢弃</button>`}
          </div>`).join('')}</div></div>`).join('');
    body.querySelectorAll('button[data-cid]').forEach((b) => {
      b.addEventListener('click', async () => {
        const drop = b.classList.contains('fc-drop');
        try {
          await api('/api/projects/' + encodeURIComponent(S.pid)
            + '/framecand/' + (drop ? 'discard' : 'adopt'), {
            method: 'POST', body: { candidate_id: b.dataset.cid },
          });
          toast(drop ? '候选已丢弃' : '已采用为首帧');
          await refresh(true);
          await showFrameCandidates(shotCode);
        } catch (e) { toast(e.message, true); }
      });
    });
  } catch (e) { toast(e.message, true); }
}

async function genEpisodeFirstframes(no, btn) {
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/firstframe`,
      { method: 'POST', body: { episode_no: Number(no), only_missing: true } });
    if (!r.queued.length) {
      toast(`第 ${no} 集首帧都在了（${r.skipped.length} 镜跳过）`);
    } else {
      toast(`已排入 ${r.queued.length} 镜首帧`
        + (r.skipped.length ? ` · ${r.skipped.length} 镜已有` : '')
        + (r.failed.length ? ` · ${r.failed.length} 镜失败` : ''));
    }
    await refresh(true);
    pollUntilIdle();
  } catch (e) {
    toast(e.message, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

/* 资产图：Qwen-Image-2.1 按 name+summary 出锚图。
   人物分两种版式：sheet（定型稿：面部特写 + 无头三视图）/ portrait（单人半身）。
   单张走素材接口，批量走项目接口。 */
async function genAssetImage(id, layout) {
  const a = assetOf(id);
  const r = await api(`/api/assets/${id}/generate`,
    { method: 'POST', body: layout ? { layout } : {} });
  toast(`已排入「${(a && a.name) || '素材'}」`
    + (layout === 'portrait' ? '单人半身' : layout === 'sheet' ? '定型稿' : '资产图'));
  await refresh(true);
  if (S.tab === 'asset' && S.selAsset === id) renderAssetDrawer(assetOf(id));
  pollUntilIdle();
  return r;
}

async function genMissingAssetImages(kind, btn) {
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/assets/images`,
      { method: 'POST', body: { only_missing: true, kind: kind || null } });
    if (!r.queued.length) {
      toast(`素材图都在了（${r.skipped.length} 项跳过）`);
    } else {
      toast(`已排入 ${r.queued.length} 张资产图`
        + (r.skipped.length ? ` · ${r.skipped.length} 项已有` : '')
        + (r.failed.length ? ` · ${r.failed.length} 项失败` : ''));
    }
    await refresh(true);
    pollUntilIdle();
  } catch (e) {
    toast(e.message, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

let pollTimer = null;
let pollFailSince = 0;
// Toonflow nodeAi.ts 的 90 秒断线容忍：查询失败不等于任务取消，
// 生成的任务已经提交给 ComfyUI，弱网时继续轮询，别把在跑的活儿丢掉。
const POLL_TOLERANCE_MS = 90000;
function pollUntilIdle() {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(async () => {
    try {
      await checkHealth();
      await refresh(true);
      pollFailSince = 0;
      const busy = (S.data.tasks || []).some((t) => t.status === 'queued' || t.status === 'running');
      if (busy) pollUntilIdle();
    } catch (e) {
      if (!pollFailSince) pollFailSince = Date.now();
      if (Date.now() - pollFailSince < POLL_TOLERANCE_MS) pollUntilIdle();
    }
  }, 5000);
}

/* ---------------- 弹层（节奏体检 / 整剧进度 / 作业中心） ---------------- */
function openSheet(title, sub) {
  const sh = $('#sheet');
  if (!sh) return;
  $('#sheet-title').textContent = title;
  $('#sheet-sub').textContent = sub || '';
  sh.classList.remove('hidden');
}

function closeSheet() {
  const sh = $('#sheet');
  if (sh) sh.classList.add('hidden');
  if (typeof stopDubPoll === 'function') stopDubPoll();
}

const PACE_NAME = {
  ok: ['节奏正常', 'ok'], warn: ['有提醒', 'warn'], fast: ['偏快', 'warn'],
  slow: ['偏慢', 'warn'], thin: ['样本少', 'thin'], empty: ['没镜头', 'thin'],
};

function paceStat(label, value, cls) {
  return `<div class="pstat ${cls || ''}"><b>${esc(String(value))}</b><span>${esc(label)}</span></div>`;
}

function renderPacing(r) {
  const st = r.stats || {};
  const th = r.thresholds || {};
  const pace = PACE_NAME[r.status] || [r.status, ''];
  const mx = st.max_shot || {};
  const durCls = (st.target && Math.abs(st.delta || 0) > Math.max(6, st.target * 0.15)) ? 'warn' : 'ok';
  const cpsCls = st.cps && th.cps && st.cps < th.cps ? 'warn' : 'ok';
  const avgCls = th.avg && (st.avg_shot > th.avg[1] || st.avg_shot < th.avg[0]) ? 'warn' : 'ok';
  const html = `
    <div class="pace-stats">
      ${paceStat('镜头', st.shots + ' 镜')}
      ${paceStat('本集时长', st.seconds + 's', durCls)}
      ${paceStat('平均镜长', st.avg_shot + 's', avgCls)}
      ${paceStat('最长镜', mx.code ? mx.sec + 's' : '-', mx.sec > (th.max_shot || 1e9) ? 'warn' : '')}
      ${paceStat('台词密度', (st.cps || 0) + ' 字/秒', cpsCls)}
      ${paceStat('无台词镜', st.silent_shots + ' 镜', st.silent_ratio > 0.34 ? 'warn' : '')}
    </div>
    <div class="pace-reasons">
      ${(r.reasons || []).length
        ? r.reasons.map((x) => `<div class="${esc(x.level)}">${esc(x.text)}</div>`).join('')
        : '<div class="info">没有发现问题：镜数、镜长、台词密度都在档位内。</div>'}
    </div>
    <div class="pace-sec">
      <h4>配方 · 换了立刻重算
        <span style="color:var(--tx3);font-weight:400">（${esc(r.preset_desc || '')}）</span></h4>
      <div class="pace-presets">
        ${(r.presets || []).map((x) => `<button data-preset="${esc(x.name)}"
          class="${x.name === r.preset ? 'on' : ''}"
          title="${esc(x.desc)}｜单镜 ${x.avg[0]}–${x.avg[1]}s · 每集 ${x.shots[0]}–${x.shots[1]} 镜 · 台词 ≥ ${x.cps} 字/秒">
          ${esc(x.label)}</button>`).join('')}
      </div>
    </div>
    <div class="pace-sec">
      <h4>各集状态 · 点一下切过去</h4>
      <div class="pace-eps">
        ${(r.episodes || []).map((e) => `<button data-ep="${e.no}"
          class="${e.no === r.episode_no ? 'on ' : ''}${esc(paceOfEp(r, e.no))}"
          title="${esc('第 ' + e.no + ' 集 · ' + e.shots + ' 镜')}">${esc('E' + String(e.no).padStart(2, '0'))}</button>`).join('')}
      </div>
    </div>`;
  const box = $('#sheet-body');
  box.innerHTML = html;
  box.querySelectorAll('[data-preset]').forEach((b) => {
    b.addEventListener('click', () => setPacingPreset(b.dataset.preset, r.episode_no));
  });
  box.querySelectorAll('[data-ep]').forEach((b) => {
    b.addEventListener('click', () => showPacing(Number(b.dataset.ep))); 
  });
  $('#sheet-sub').textContent =
    `第 ${r.episode_no} 集${r.episode_title ? ' · ' + r.episode_title : ''} · ${r.preset_label} · ${pace[0]}`;
}

// 各集按钮的颜色：直接用后端算好的状态
function paceOfEp(r, no) {
  if (no === r.episode_no) return r.status;
  const e = (r.episodes || []).find((x) => x.no === no) || {};
  return e.status || '';
}

async function showPacing(episodeNo) {
  try {
    const q = episodeNo ? '?episode_no=' + episodeNo : '';
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/pacing' + q);
    openSheet('节奏体检', '');
    renderPacing(r);
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 审片闭环：通过 / 退回（理由入库，闸门同口径） ---------------- */
const REVIEW_LABEL = {
  approved: ['已通过', 'ok'], rejected: ['已退回', 'bad'], pending: ['待审', 'grey'],
};
function reviewStateOf(shot) {
  const st = (shot || {}).preview_status || 'draft';
  return st === 'approved' || st === 'rejected' ? st : 'pending';
}
function reviewPill(shot) {
  const st = reviewStateOf(shot);
  const m = REVIEW_LABEL[st] || REVIEW_LABEL.pending;
  const note = (shot || {}).review_note ? ' title="' + esc(shot.review_note) + '"' : '';
  return `<span class="rv-pill ${m[1]}"${note}>${m[0]}</span>`;
}
async function setReviewOne(sid, state, note) {
  if (state === 'rejected' && !(note || '').trim()) {
    toast('退回要写理由，不然不知道怎么改', true);
    return false;
  }
  await api('/api/shots/' + sid + '/review', {
    method: 'POST', body: { state: state, note: note || '' },
  });
  return true;
}
async function showReview(epNo, focusCode) {
  const ep = Number(epNo || S.epFilter || 0) || null;
  const q = ep ? '?episode_no=' + ep : '';
  let sum = {};
  try {
    sum = await api('/api/projects/' + encodeURIComponent(S.pid) + '/review' + q) || {};
  } catch (e) { /* 统计拿不到也不挡审片 */ }
  const shots = (S.data.shots || []).filter((s) => !ep || Number(s.episode_no || 0) === ep);
  const label = ep ? 'E' + String(ep).padStart(2, '0') : '全剧';
  openSheet('审片 · ' + label,
    `${shots.length} 镜 · 通过 ${sum.approved || 0} · 退回 ${sum.rejected || 0} · 需 ${sum.need || 0} 镜通过`);
  const rows = shots.map((s, i) => {
    const st = reviewStateOf(s);
    return `<tr${s.code === focusCode ? ' class="on"' : ''}>
      <td class="mono">${esc(s.code)}</td>
      <td>${reviewPill(s)}</td>
      <td><input class="rv-note" data-i="${i}" value="${esc(s.review_note || '')}"
           placeholder="理由（退回必填）"></td>
      <td><button data-rv="${i}" data-st="approved" class="ok">通过</button>
          <button data-rv="${i}" data-st="rejected" class="bad">退回</button></td>
    </tr>`;
  }).join('');
  $('#sheet-body').innerHTML = `
    <div class="rv-sum ${sum.ok ? 'ok' : 'warn'}">
      ${esc(sum.reason || '尚未审片')} · 通过率 ${Math.round((sum.progress || 0) * 100)}%
      ${sum.enabled ? '' : '（还没开始审片，正式档暂不拦）'}
    </div>
    <div class="rv-bulk">
      <input id="rv-batch-note" placeholder="批量理由（通常留空）">
      <button id="rv-batch-ok" class="ok">批量通过（本范围）</button>
      <button id="rv-batch-bad" class="bad">批量退回（需理由）</button>
    </div>
    <div class="rv-wrap"><table class="rv-table"><thead><tr>
      <th>镜头</th><th>状态</th><th>审片理由</th><th>操作</th>
    </tr></thead><tbody>${rows || '<tr><td colspan="4">这个范围没有镜头</td></tr>'}</tbody></table></div>`;
  const body = $('#sheet-body');
  body.querySelectorAll('button[data-rv]').forEach((b) => {
    b.addEventListener('click', async () => {
      const s = shots[Number(b.dataset.rv)];
      const note = body.querySelector('.rv-note[data-i="' + b.dataset.rv + '"]').value;
      try {
        if (!await setReviewOne(s.id, b.dataset.st, note)) return;
        toast(s.code + (b.dataset.st === 'approved' ? ' 已通过' : ' 已退回'));
        await refresh(true);
        await showReview(ep, s.code);
      } catch (e) { toast(e.message, true); }
    });
  });
  for (const [id, st] of [['#rv-batch-ok', 'approved'], ['#rv-batch-bad', 'rejected']]) {
    const btn = body.querySelector(id);
    if (btn) btn.addEventListener('click', async () => {
      const note = body.querySelector('#rv-batch-note').value.trim();
      if (st === 'rejected' && !note) { toast('批量退回要写理由', true); return; }
      try {
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/review/batch', {
          method: 'POST',
          body: { episode_no: ep, state: st, note: note },
        });
        toast('已批量' + (st === 'approved' ? '通过' : '退回') + ' ' + shots.length + ' 镜');
        await refresh(true);
        await showReview(ep);
      } catch (e) { toast(e.message, true); }
    });
  }
}

/* ---------------- 作业中心：在跑 / 排队 / 可停止 ---------------- */
async function showJobs() {
  openSheet('作业中心', '刷新看最新状态');
  let q = {};
  try { q = await api('/api/queue/tasks') || {}; } catch (e) { /* 队列离线照显 */ }
  const tasks = q.tasks || [];
  const rows = tasks.slice(0, 40).map((t) => {
    const live = t.status === 'queued' || t.status === 'running';
    return `<tr><td class="mono">${esc(t.kind_name || t.kind || '')}</td>
      <td class="mono">${esc(t.shot_code || '—')}</td>
      <td>${esc(t.status_name || t.status || '')}</td>
      <td>${t.elapsed != null ? esc(fmtDur(t.elapsed)) : '-'}</td>
      <td>${t.error ? esc(short(t.error, 40)) : ''}</td>
      <td>${live ? '<button data-job-cancel="' + esc(t.id) + '">停止</button>' : ''}</td></tr>`;
  }).join('');
  const run = S.run || null;
  const head = `<div class="job-top">
    <div>ComfyUI 跑 ${(q.comfy || {}).running || 0} · 排 ${(q.comfy || {}).pending || 0}
      · 本流水线 ${q.active || 0}</div>
    <div>${run ? '流水线：' + esc(run.stage_name || run.status) + ' · '
      + esc(run.current ? run.current.code : '') : '当前没有一键流水线在跑'}</div>
    <button id="job-refresh">刷新</button></div>`;
  $('#sheet-body').innerHTML = head
    + '<div class="rv-wrap"><table class="rv-table"><thead><tr><th>类型</th><th>镜头</th>'
    + '<th>状态</th><th>用时</th><th>错误</th><th></th></tr></thead><tbody>'
    + (rows || '<tr><td colspan="6">队列空闲</td></tr>') + '</tbody></table></div>';
  $('#job-refresh').addEventListener('click', () => showJobs());
  $('#sheet-body').querySelectorAll('[data-job-cancel]').forEach((b) => {
    b.addEventListener('click', async () => {
      try {
        await api('/api/tasks/' + encodeURIComponent(b.dataset.jobCancel) + '/cancel',
          { method: 'POST', body: {} });
        toast('已请求停止');
        await showJobs();
        refresh(true);
      } catch (e) { toast(e.message, true); }
    });
  });
}

/* ---------------- 整剧进度：按集看首帧 / 预览 / 成片 / 审片 ---------------- */
function showProgress() {
  const eps = S.data.episodes || [];
  const shots = S.data.shots || [];
  const line = (no) => {
    const list = shots.filter((s) => Number(s.episode_no || 0) === Number(no));
    const n = list.length;
    const ff = list.filter((s) => s.first_frame_exists).length;
    const pv = list.filter((s) => (s.preview || {}).status === 'success').length;
    const rd = list.filter((s) => (s.render || {}).status === 'success').length;
    const ok = list.filter((s) => reviewStateOf(s) === 'approved').length;
    const bad = list.filter((s) => reviewStateOf(s) === 'rejected').length;
    const pct = n ? Math.round(rd / n * 100) : 0;
    return `<tr><td>${esc('E' + String(no).padStart(2, '0'))}</td><td>${n}</td>
      <td>${ff}</td><td>${pv}</td><td>${rd}</td><td>${ok}${bad ? ' / 退 ' + bad : ''}</td>
      <td><div class="pg-bar"><i style="width:${pct}%"></i></div><span>${pct}%</span></td></tr>`;
  };
  openSheet('整剧进度', shots.length + ' 镜 · 按镜头状态推导，不再靠人工勾选');
  const gaps = {
    pending: shots.filter((s) => reviewStateOf(s) === 'pending'),
    rejected: shots.filter((s) => reviewStateOf(s) === 'rejected'),
    firstframe: shots.filter((s) => !s.first_frame_exists),
    render: shots.filter((s) => (s.render || {}).status !== 'success'),
  };
  $('#sheet-body').innerHTML = `<div class="rv-wrap"><table class="rv-table">
    <thead><tr><th>集</th><th>镜</th><th>首帧</th><th>预览</th><th>成片</th>
    <th>已通过</th><th>成片进度</th></tr></thead><tbody>
    ${eps.map((e) => line(e.no)).join('') || '<tr><td colspan="7">没有剧集</td></tr>'}
    </tbody></table></div>
    <div class="gap-tabs">
      <button data-gap="pending">待审 ${gaps.pending.length}</button>
      <button data-gap="rejected">已退回 ${gaps.rejected.length}</button>
      <button data-gap="firstframe">缺首帧 ${gaps.firstframe.length}</button>
      <button data-gap="render">缺成片 ${gaps.render.length}</button>
    </div><div id="gap-list" class="gap-list"></div>`;
  const paintGap = (key) => {
    const list = gaps[key] || [];
    $('#gap-list').innerHTML = list.slice(0, 60).map((s) =>
      `<button data-gap-shot="${esc(s.code)}" title="${esc(short(s.body || '', 40))}">${esc(s.code)}</button>`
    ).join('') || '<span class="info">这一类没有缺口。</span>';
    $('#gap-list').querySelectorAll('[data-gap-shot]').forEach((b) => {
      b.addEventListener('click', () => openDrawer(b.dataset.gapShot));
    });
  };
  $('#sheet-body').querySelectorAll('[data-gap]').forEach((b) => {
    b.addEventListener('click', () => paintGap(b.dataset.gap));
  });
  paintGap('pending');
}

/* ---------------- 缺首帧批量补齐：列出缺口，可整集 / 单镜补 ---------------- */
function showMissingFirstframes() {
  const missing = (S.data.shots || []).filter((s) => !s.first_frame_exists
    && !((s.firstframe || {}).status === 'queued' || (s.firstframe || {}).status === 'running'));
  const byEp = {};
  missing.forEach((s) => { (byEp[s.episode_no || 0] = byEp[s.episode_no || 0] || []).push(s); });
  openSheet('缺首帧补齐', missing.length + ' 镜缺首帧');
  const html = Object.keys(byEp).sort((a, b) => Number(a) - Number(b)).map((no) => {
    const list = byEp[no];
    return `<div class="ff-ep"><div class="ff-ep-h"><b>${esc('E' + String(no).padStart(2, '0'))}</b>
      <span>${list.length} 镜</span><button data-ff-ep="${esc(no)}">整集补齐</button></div>
      <div class="ff-codes">${list.map((s) => `<button data-ff-code="${esc(s.code)}"
        title="${esc(short(s.body || '', 40))}">${esc(s.code)}</button>`).join('')}</div></div>`;
  }).join('') || '<div class="info">首帧都齐了。</div>';
  $('#sheet-body').innerHTML = html;
  $('#sheet-body').querySelectorAll('[data-ff-ep]').forEach((b) => {
    b.addEventListener('click', () => genEpisodeFirstframes(Number(b.dataset.ffEp), b));
  });
  $('#sheet-body').querySelectorAll('[data-ff-code]').forEach((b) => {
    b.addEventListener('click', async () => {
      try {
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/firstframe', {
          method: 'POST', body: { shot_codes: [b.dataset.ffCode], only_missing: true },
        });
        toast('已排入 ' + b.dataset.ffCode + ' 的首帧');
        await refresh(true);
        pollUntilIdle();
      } catch (e) { toast(e.message, true); }
    });
  });
}

/* ---------------- H3 提示词体检（只读，生成前扫一遍） ---------------- */
async function showPromptLint(epNo) {
  const ep = Number(epNo || S.epFilter || 0) || null;
  const q = ep ? '?episode_no=' + ep : '';
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/promptlint' + q);
    openSheet('提示词体检', `${r.total} 镜 · ${r.counts.ok} 正常 / ${r.counts.warn} 提醒 / ${r.counts.error} 错误 · 语速 ${r.cps} 字/秒`);
    const rows = (r.rows || []).filter((x) => x.status !== 'ok').map((x) => `
      <tr class="${x.status}"><td><button data-lint-shot="${esc(x.code)}" class="mini">${esc(x.code)}</button></td>
      <td>${x.issues.map((i) => `<div class="lint-${esc(i.level)}">[${esc(i.code)}] ${esc(i.text)}</div>`).join('')}</td></tr>`).join('');
    $('#sheet-body').innerHTML = `<div class="rv-sum ${r.status === 'error' ? 'bad' : 'ok'}">
        检查 <d> 配对/纯度、台词逐字覆盖、无字约束、音场行、时长与参考锁定。</div>
      <div class="rv-wrap"><table class="rv-table"><thead><tr><th>镜头</th><th>问题</th></tr></thead>
      <tbody>${rows || '<tr><td colspan="2">全部通过，没发现会烧字幕/念错台词的提示词问题。</td></tr>'}</tbody></table></div>`;
    $('#sheet-body').querySelectorAll('[data-lint-shot]').forEach((b) => {
      b.addEventListener('click', () => openDrawer(b.dataset.lintShot));
    });
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 镜头连贯开关的项目区小工具 ---------------- */
function continuityCfg(proj) {
  const d = { enabled: false, cross_scene: false, fallback_firstframe: true };
  const raw = proj && proj.continuity;
  if (!raw) return d;
  if (typeof raw === 'object') return Object.assign(d, raw);
  try { return Object.assign(d, JSON.parse(raw)); } catch (e) { return d; }
}

/* ---------------- 时代 / 时空锁定：项目默认 + 按集覆盖 ---------------- */
async function showEraLock(ep) {
  const epNo = (ep === undefined) ? (S.elEp || null) : (ep || null);
  S.elEp = epNo;
  try {
    const q = epNo ? ('?episode_no=' + epNo) : '';
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/lock' + q);
    const L = r.lock || {};
    const P = r.project_lock || {};
    const list = (v) => (v || []).join('\n');
    const eps = r.episodes || [];
    const inherited = epNo && r.source === 'project';
    const none = !r.lock;
    const opts = eps.map((e) => `<option value="${e.no}">E${String(e.no).padStart(2, '0')} ${esc(e.title || '')}${e.override ? ' · 已覆盖' : ''}</option>`).join('');
    const presetOpts = (r.presets || []).map((x) => `<option value="${esc(x.id)}">${esc(x.label)}</option>`).join('');
    openSheet('时代 / 时空锁定',
      epNo ? (inherited ? `E${String(epNo).padStart(2, '0')} 继承项目默认` : `E${String(epNo).padStart(2, '0')} 单独覆盖`)
        : (r.summary && r.summary.enabled ? r.summary.era : '未启用 · 保存后生效'));
    $('#sheet-body').innerHTML = `
      <div class="el-bar">
        <label>作用范围
          <select id="el-scope">
            <option value=""${epNo ? '' : ' selected'}>项目默认（全剧）</option>
            ${(r.episodes || []).map((e) => `<option value="${e.no}"${e.no === epNo ? ' selected' : ''}>E${String(e.no).padStart(2, '0')} ${esc(e.title || '')}${e.override ? ' · 已覆盖' : ''}</option>`).join('')}
          </select></label>
        <span class="sheet-sub">${epNo ? (inherited ? '本集当前沿用项目默认，保存后只覆盖本集' : '本集有独立锁定，优先于项目默认') : '所有未单独覆盖的剧集都用这一份'}</span>
      </div>
      <div class="era-hint">一份基准同时压进<b>首帧图</b>（中文）与<b>H3 视频</b>（英文）提示词最前面，
        并参与镜头板「年代越界」检查。回忆集、现代集可以各自锁，不用整剧一刀切。</div>
      ${inherited ? `<div class="el-inherit">当前显示的是<b>项目默认</b>内容。直接保存会写成本集覆盖，
        不影响其他集；想恢复继承请点「清空本集覆盖」。</div>` : ''}
      <div class="el-preset">
        <label>套用预设
          <select id="el-preset"><option value="">— 选择时代/时空模板 —</option>${presetOpts}</select></label>
        <span class="sheet-sub">套用只填表单，还要点保存</span>
      </div>
      <details class="el-prev"><summary>提示词前缀预览（中文首帧 / 英文 H3）</summary>
        <div class="era-prev"><b>首帧前缀（中文）</b><pre id="el-pzh">${esc(r.prefix_zh || '（未启用）')}</pre>
          <b>视频前缀（英文）</b><pre id="el-pen">${esc(r.prefix_en || '（未启用）')}</pre></div>
      </details>
      <div class="era-grid">
        <label>时代（中文）<input id="el-era" value="${esc(L.era || '')}" placeholder="1980 年代中国北方农村"></label>
        <label>时代（英文）<input id="el-era-en" value="${esc(L.era_en || '')}" placeholder="1980s rural northern China"></label>
        <label>时空（地域 / 季节 / 时段）<input id="el-space" value="${esc(L.space || '')}" placeholder="山东枣庄鲁南乡村，秋末，清晨薄雾"></label>
        <label>时空（英文）<input id="el-space-en" value="${esc(L.space_en || '')}" placeholder="rural Zaozhuang, late autumn, misty morning"></label>
        <label>必守元素（中文，每行一条）<textarea id="el-must" rows="4">${esc(list(L.must_zh))}</textarea></label>
        <label>必守元素（英文，每行一条）<textarea id="el-must-en" rows="4">${esc(list(L.must_en))}</textarea></label>
        <label>禁用词（中文，每行一条）<textarea id="el-ban" rows="7">${esc(list(L.ban_zh))}</textarea></label>
        <label>豁免词（每行一条，先从正文剔除再判越界）<textarea id="el-skip" rows="3">${esc(list(L.ban_skip))}</textarea></label>
        <label>禁用词（英文）<textarea id="el-ban-en" rows="4">${esc(list(L.ban_en))}</textarea></label>
        <label>色调<input id="el-tone" value="${esc(L.tone || '')}" placeholder="低饱和土黄与灰绿，自然光"></label>
      </div>
      ${(r.hits && Object.keys(r.hits).length) ? `<div class="era-hits"><b>本范围越界镜 ${Object.keys(r.hits).length} 个</b><div>${Object.entries(r.hits).map(
        ([code, ws]) => `<span>${esc(code)}：${esc(ws.join('、'))}</span>`).join('')}</div></div>` : ''}
      <div class="era-ft">
        <button id="el-save" class="warm">保存到${epNo ? '第 ' + epNo + ' 集' : '项目默认'}</button>
        <button id="el-clear" ${none ? 'disabled' : ''}>${epNo ? '清空本集覆盖' : '清空全部锁定'}</button>
        <span class="sheet-sub">改完只影响之后新生成的提示词，已有成片不自动重跑</span>
      </div>`;

    $('#el-scope').addEventListener('change', (e) => {
      const v = e.target.value;
      showEraLock(v ? parseInt(v, 10) : null);
    });
    $('#el-preset').addEventListener('change', (e) => {
      const p = (r.presets || []).find((x) => x.id === e.target.value);
      if (!p) return;
      const put = (id, v) => { const el = $(id); if (el) el.value = v || ''; };
      put('#el-era', p.era); put('#el-era-en', p.era_en);
      put('#el-space', p.space); put('#el-space-en', p.space_en);
      put('#el-must', list(p.must_zh)); put('#el-must-en', list(p.must_en));
      put('#el-ban', list(p.ban_zh)); put('#el-ban-en', list(p.ban_en));
      put('#el-tone', p.tone);
      toast(`已套用「${p.label}」，记得保存`);
    });

    const lines = (id) => ($(id).value || '').split('\n').map((x) => x.trim()).filter(Boolean);
    const collect = () => ({
      era: $('#el-era').value.trim(), era_en: $('#el-era-en').value.trim(),
      space: $('#el-space').value.trim(), space_en: $('#el-space-en').value.trim(),
      must_zh: lines('#el-must'), must_en: lines('#el-must-en'),
      ban_zh: lines('#el-ban'), ban_en: lines('#el-ban-en'),
      ban_skip: lines('#el-skip'), tone: $('#el-tone').value.trim(),
    });
    $('#el-save').addEventListener('click', async () => {
      try {
        const body = { lock: collect(), episode_no: epNo || undefined };
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/lock', { method: 'POST', body });
        toast(epNo ? `第 ${epNo} 集已单独锁定` : '项目默认锁定已保存');
        await refresh(true);
        await showEraLock(epNo);
      } catch (e) { toast(e.message, true); }
    });
    $('#el-clear').addEventListener('click', async () => {
      const msg = epNo
        ? `清空第 ${epNo} 集的独立锁定，恢复继承项目默认？`
        : '清空项目默认锁定，并删除所有剧集的覆盖设置？';
      if (!confirm(msg)) return;
      try {
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/lock', {
          method: 'POST', body: { clear: true, episode_no: epNo || undefined },
        });
        toast(epNo ? '已恢复继承' : '时代锁定已清空');
        await refresh(true);
        await showEraLock(epNo);
      } catch (e) { toast(e.message, true); }
    });
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 按 H3 重算镜长（5–10 秒） ---------------- */
async function showRetime() {
  try {
    const url = '/api/projects/' + encodeURIComponent(S.pid) + '/shots/retime';
    const r = await api(url);
    const c = r.current || {};
    openSheet('按 H3 重算镜长', `${c.shots || 0} 镜 · 超过 10s ${c.over10 || 0} 镜 · 目标 5–10s`);
    const rows = (r.changes || []).slice(0, 40).map((x) => `
      <tr><td>${esc(x.code)}</td><td class="rt-old">${esc(x.old)}s</td>
        <td class="rt-new">${esc(x.new)}s</td>
        <td>${esc(x.by === 'dialogue' ? '台词' : '画面')} ${esc(x.by === 'dialogue' ? x.speech_sec : x.visual_sec)}s</td></tr>`).join('');
    $('#sheet-body').innerHTML = `
      <div class="era-hint">导入时按「本集时长 ÷ 镜数」均分，很多镜被写成 30s；但一条镜实际只有几十字，
        H3 本机甜点是 <b>5–10s</b>（官方 4–15s，实测 5.17s/124 帧）。重算后<b>时长变了要重新出片</b>——
        一键预览/正式会按新镜长重跑，已有成片不会自动覆盖。</div>
      <div class="pace-stats">
        ${paceStat('镜头', (c.shots || 0) + ' 镜')}
        ${paceStat('超 10 秒', (c.over10 || 0) + ' 镜', c.over10 ? 'warn' : 'ok')}
        ${paceStat('已在 5–10s', (c.in_range || 0) + ' 镜')}
        ${paceStat('最长镜', (c.max || 0) + 's', c.max > 15 ? 'warn' : 'ok')}
      </div>
      <div class="rt-table-wrap">
        <table class="rt-table"><thead><tr><th>镜号</th><th>现在</th><th>重算后</th><th>依据</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="4">已经全部在 5–10s 区间，无需重算</td></tr>'}</tbody></table>
        ${(r.changes || []).length > 40 ? `<div class="ld-note">仅列前 40 镜，共 ${r.changes.length} 镜待改</div>` : ''}
      </div>
      <div class="era-ft">
        <button id="rt-apply" class="warm" ${r.changed ? '' : 'disabled'}>应用重算 ${r.changed || 0} 镜</button>
        <span class="sheet-sub">台词与画面同时发生，取所需更长的那一项；0.5s 粒度，夹在 5–10s</span>
      </div>`;
    const btn = $('#rt-apply');
    if (btn) btn.addEventListener('click', async () => {
      if (!confirm(`把 ${r.changed} 个镜头的时长改成 H3 口径（5–10s）？\n改完这些镜需要重新出片。`)) return;
      try {
        const d = await api(url, { method: 'POST', body: { dry_run: false } });
        toast(`已重算 ${d.changed} 镜时长；一键预览/正式会按新时长重跑`);
        await refresh(true);
        await showRetime();
      } catch (e) { toast(e.message, true); }
    });
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 重新分镜（分镜 skill V3 规则，5–10s/镜） ---------------- */
/* ---------------- 配音：音色库 + 逐镜配音 ---------------- */
let dubTimer = null;

function stopDubPoll() {
  if (dubTimer) { clearInterval(dubTimer); dubTimer = null; }
}

async function dubOneShot(code) {
  toast(`${code} 正在配音…`);
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/shot', {
      method: 'POST', body: { code, mux: true },
    });
    S.cardTab[code] = 'dub';
    const m = r.mux || {};
    toast(m.ok ? `${code} 配音完成并已合轨（${r.seconds}s）`
      : `${code} 配音完成（${r.seconds}s），合轨跳过：${m.error || '无成片'}`);
    await refresh(true);
  } catch (e) { toast(e.message, true); }
}

async function dubMuxOne(code) {
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/mux', {
      method: 'POST', body: { code },
    });
    toast(`已合轨：${r.path}（${r.seconds}s）`);
    await refresh(true);
  } catch (e) { toast(e.message, true); }
}

function dubJobHtml(job) {
  if (!job) return '<div class="dub-idle">还没有跑过配音作业。</div>';
  const label = { queued: '排队中', running: '进行中', done: '已完成', cancelled: '已取消' }[job.status] || job.status;
  const cls = job.status === 'done' ? 'ok' : (job.status === 'running' ? 'run' : '');
  return `<div class="dub-jobline">
      <span class="pill ${cls}">${esc(label)}</span>
      <b>${job.done || 0}/${job.total || 0}</b>
      <span>失败 ${job.failed || 0}</span>
      <span>${esc(job.current || '')}</span>
      <span class="dub-msg">${esc(job.message || '')}</span>
    </div>
    <div class="dub-bar"><i style="width:${job.percent || 0}%"></i></div>`;
}

function voiceRowHtml(v) {
  const st = v.ready
    ? '<span class="vbadge ok">已就绪</span>'
    : '<span class="vbadge off">缺参考音</span>';
  const ref = v.ready ? `${v.duration || 0}s · <a href="${v.url}" target="_blank">试听</a>` : '—';
  const params = `T${v.temperature} · seed ${v.seed >= 0 ? v.seed : '派生'}`;
  return `<tr data-vname="${esc(v.name)}" class="${v.ready ? '' : 'need'}">
    <td><b>${esc(v.name)}</b><div class="vsub">${params}</div></td>
    <td>${st}</td>
    <td class="mono">${ref}</td>
    <td><input class="vin" value="${esc(v.instruction || '')}" placeholder="声音指令：年龄/性别/音色/语速"
        title="${esc(v.design || '')}"></td>
    <td class="vact">
      <button class="mini" data-v="design">${v.ready ? '重造' : '造音色'}</button>
      <button class="mini" data-v="preview" ${v.ready ? '' : 'disabled'}>试听</button>
      <button class="mini" data-v="del" ${v.ready ? '' : 'disabled'}>删</button>
    </td>
  </tr>`;
}

async function showDub(epNo, voicesOnly) {
  stopDubPoll();
  try {
    const [r, p] = await Promise.all([
      api('/api/projects/' + encodeURIComponent(S.pid) + '/voices'),
      api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/plan'
        + (epNo ? '?episode_no=' + epNo : '')),
    ]);
    const vs = r.voices || [];
    const sum = r.summary || {};
    const miss = (sum.missing || []);
    const ready = sum.ready || 0;
    const dubbed = (p.items || []).filter((i) => i.dub).length;
    const epList = (S.data.episodes || []);
    const epOpts = epList.map((e) => `<option value="${e.no}"${e.no === epNo ? ' selected' : ''}>第 ${e.no} 集 ${esc(e.title || '')}</option>`).join('');
    openSheet('配音（Breeze-TTS-2）',
      `语速 ${p.cps} 字/秒 · 有台词 ${p.total} 镜 / ${p.lines} 句 · 音色 ${ready}/${vs.length} 就绪`);
    $('#sheet-body').innerHTML = `
      <div class="dub-top">
        <div class="dst"><b>${p.total}</b><span>有台词镜</span></div>
        <div class="dst"><b>${dubbed}</b><span>已配音</span></div>
        <div class="dst ${miss.length ? 'warn' : ''}"><b>${miss.length}</b><span>缺音色角色</span></div>
        <div class="dst"><b>${p.seconds}</b><span>台词总时长(s)</span></div>
      </div>

      <div class="dub-sec">
        <div class="dub-h"><b>① 角色音色</b>
          <span>参考音决定音色，一条定全剧；先造音色，再配音</span>
          <button id="dv-fill" class="mini warm" ${miss.length ? '' : 'disabled'}>一键补齐缺音色（${miss.length}）</button>
        </div>
        <table class="dv-table">
          <thead><tr><th>角色</th><th>状态</th><th>参考音</th><th>声音指令（可改）</th><th></th></tr></thead>
          <tbody>${vs.map(voiceRowHtml).join('')}</tbody>
        </table>
        <div class="dub-note">音色由参考音决定：造完还会先做人声分离（InworldVoiceIsolate），
          保证克隆学到的是干净人声。同一角色同一 seed，跨镜音色就不会漂。</div>
      </div>

      ${voicesOnly ? '' : `
      <div class="dub-sec">
        <div class="dub-h"><b>② 逐镜配音</b><span>按镜合成对白轨，句间 0.18s；可同时合到成片（只换音轨，画面不动）</span></div>
        <div class="dub-run">
          <label>范围
            <select id="dv-ep"><option value="">全部剧集</option>${epOpts}</select></label>
          <label><input type="checkbox" id="dv-mux" checked> 合轨到成片</label>
          <label><input type="checkbox" id="dv-qa"> 语音回读质检</label>
          <button id="dv-start" class="warm">开始配音</button>
          <button id="dv-cancel">取消作业</button>
        </div>
        <div class="dub-note">回读质检要 whisper 权重（本机默认没装），没装时会自动跳过，只留时长与响度检查。</div>
        <div id="dv-job">${dubJobHtml(p.job)}</div>
      </div>`}

      <div class="era-ft">
        <button id="dv-close">关闭</button>
        <span class="sheet-sub">配音作业在后台跑，可以关掉面板；进度看右侧运行栏或再点「配音」</span>
      </div>`;

    const body = $('#sheet-body');
    const nameOf = (el) => el.closest('tr').dataset.vname;

    body.querySelectorAll('.vin').forEach((inp) => {
      inp.addEventListener('change', async () => {
        try {
          await api('/api/projects/' + encodeURIComponent(S.pid) + '/voices', {
            method: 'POST', body: { name: nameOf(inp), instruction: inp.value.trim() },
          });
          toast('指令已保存');
        } catch (e) { toast(e.message, true); }
      });
    });

    body.querySelectorAll('button[data-v]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const name = nameOf(btn);
        const act = btn.dataset.v;
        const tr = btn.closest('tr');
        try {
          if (act === 'design') {
            const instr = (tr.querySelector('.vin') || {}).value || '';
            btn.disabled = true;
            btn.textContent = '生成中…';
            const res = await api('/api/projects/' + encodeURIComponent(S.pid)
              + '/voices/' + encodeURIComponent(name) + '/design', {
              method: 'POST', body: { instruction: instr.trim(), isolate: true },
            });
            toast(`${name} 音色已生成（${res.voice.duration}s）`);
            await refresh(true);
            await showDub($('#dv-ep') ? Number($('#dv-ep').value) || null : epNo, voicesOnly);
            return;
          }
          if (act === 'preview') {
            btn.disabled = true;
            btn.textContent = '合成…';
            const res = await api('/api/projects/' + encodeURIComponent(S.pid)
              + '/voices/' + encodeURIComponent(name) + '/preview', {
              method: 'POST', body: {},
            });
            let au = tr.querySelector('audio');
            if (!au) { au = document.createElement('audio'); au.controls = true; tr.querySelector('.vact').appendChild(au); }
            au.src = res.url + '&t=' + Date.now();
            au.play().catch(() => {});
            btn.disabled = false;
            btn.textContent = '试听';
            return;
          }
          if (act === 'del') {
            if (!confirm(`删除「${name}」的参考音？下次配音这一角色会退回旁白。`)) return;
            await api('/api/projects/' + encodeURIComponent(S.pid) + '/voices/'
              + encodeURIComponent(name), { method: 'DELETE' });
            toast('已删除');
            await showDub(epNo, voicesOnly);
          }
        } catch (e) {
          btn.disabled = false;
          if (act === 'design') btn.textContent = '造音色';
          if (act === 'preview') btn.textContent = '试听';
          toast(e.message, true);
        }
      });
    });

    const fill = $('#dv-fill');
    if (fill) fill.addEventListener('click', async () => {
      const todo = (sum.missing || []).slice();
      if (!todo.length) return;
      if (!confirm(`将依次为 ${todo.length} 个角色造音色（每个约 10–40 秒，全部跑完可能要几分钟）。现在开始？`)) return;
      fill.disabled = true;
      let i = 0;
      for (const name of todo) {
        i += 1;
        fill.textContent = `生成中 ${i}/${todo.length}：${name}`;
        try {
          await api('/api/projects/' + encodeURIComponent(S.pid)
            + '/voices/' + encodeURIComponent(name) + '/design', {
            method: 'POST', body: { isolate: true },
          });
        } catch (e) { toast(`${name} 失败：${e.message}`, true); }
      }
      toast(`音色补齐完成（${todo.length} 个）`);
      await refresh(true);
      await showDub(epNo, voicesOnly);
    });

    const start = $('#dv-start');
    if (start) start.addEventListener('click', async () => {
      const ep = $('#dv-ep').value ? Number($('#dv-ep').value) : null;
      const mux = $('#dv-mux').checked;
      const qa = $('#dv-qa').checked;
      if (!confirm(`开始配音：${ep ? '第 ' + ep + ' 集' : '全部剧集'}，${p.total} 镜 / ${p.lines} 句。`
        + `\n\n缺音色的角色会自动退回「旁白」音色；建议先补齐音色。`
        + `\n${mux ? '完成后会把配音轨合到成片（原片保留）。' : '只生成配音轨，不合轨。'}`)) return;
      try {
        const res = await api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/start', {
          method: 'POST', body: { episode_no: ep || undefined, mux, qa },
        });
        toast(`配音作业已启动：${res.total} 镜`);
        const tick = async () => {
          try {
            const st = await api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/status');
            const box = $('#dv-job');
            if (!box) { stopDubPoll(); return; }
            box.innerHTML = dubJobHtml(st.job);
            if (!st.job || ['done', 'cancelled'].includes(st.job.status)) {
              stopDubPoll();
              await refresh(true);
            }
          } catch (e) { stopDubPoll(); }
        };
        stopDubPoll();
        dubTimer = setInterval(tick, 3000);
        tick();
      } catch (e) { toast(e.message, true); }
    });

    const cancel = $('#dv-cancel');
    if (cancel) cancel.addEventListener('click', async () => {
      if (!confirm('取消当前配音作业？已完成的镜头会保留。')) return;
      try {
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/dub/cancel', {
          method: 'POST', body: {},
        });
        toast('已请求取消，当前镜跑完就停');
      } catch (e) { toast(e.message, true); }
    });

    $('#dv-close').addEventListener('click', () => { stopDubPoll(); closeSheet(); });
  } catch (e) { toast(e.message, true); }
}

function showVoices() { return showDub(null, true); }

async function showStoryboard() {
  let r;
  try {
    r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/storyboard',
      { method: 'POST', body: {} });
  } catch (e) { toast(e.message, true); return; }
  const rows = (r.episodes || []).map((e) => `
    <tr><td class="sb-ep">E${String(e.no).padStart(2, '0')} ${esc(e.title || '')}</td>
      <td>${e.has_script ? `${e.old_shots} → <b>${e.new_shots}</b>` : '<span class="sb-skip">无剧本</span>'}</td>
      <td>${e.new_shots ? '平均 ' + e.avg + 's' : '—'}</td></tr>`).join('');
  // 抽检：跨集各取首镜，确认不是空镜、台词没被吞、说话人没串
  const samples = (r.episodes || []).filter((e) => e.has_script)
    .flatMap((e) => (e.samples || []).slice(0, 1).map((s) => ({ ...s, ep: e.no }))).slice(0, 5);
  const sRows = samples.map((s) => `<tr>
      <td class="mono">${esc(s.code)}</td><td>${s.seconds}s</td>
      <td class="mono">${esc(s.shot_size || '')}</td>
      <td class="sb-body" title="${esc(s.body || '')}">${esc(s.body || '（空）')}</td>
      <td class="sb-dlg" title="${esc(s.dialogue || '')}">${esc(s.dialogue || '—')}</td>
      <td class="mono sb-fit ${s.dialogue_sec > s.seconds + 0.01 ? 'warn' : ''}">${s.dialogue_sec ? s.dialogue_sec + 's' : '—'}</td></tr>`).join('');
  openSheet('重新分镜（skill）',
    r.skill && r.skill.found ? '规则源：分镜 skill V3 · shot_plan' : 'skill 未找到 · 内置降级规则');
  const avg = (() => {
    const list = (r.episodes || []).filter((e) => e.new_shots);
    const n = list.reduce((a, e) => a + e.new_shots, 0);
    return n ? (list.reduce((a, e) => a + e.avg * e.new_shots, 0) / n).toFixed(1) : '—';
  })();
  $('#sheet-body').innerHTML = `
    <div class="era-hint">按分镜 skill 的拆场 / 景别 / 运镜 / 钩子规则，把每集剧本重新拆成
      <b>${r.range ? r.range[0] + '–' + r.range[1] : '5–10'} 秒</b>的分镜。估时口径与「重算镜长」一致：
      台词与画面同时发生取较大值；同镜多轮对白按先后累加，<b>镜头必须装得下台词</b>，
      超长台词按句/逗号切到相邻两镜，镜不跨场。</div>
    <div class="sb-pace">
      <span>语速 <b>${r.pace ? r.pace.cps : 5}</b> 字/秒${r.pace && r.pace.locked ? ' · 已锁定' : ''}</span>
      <span>每句 ≤ ${r.pace ? r.pace.cue_chars : 21} 字</span>
      <span class="${r.total_over ? 'warn' : 'ok'}">台词装不下 ${r.total_over || 0} 镜</span>
    </div>
    <div class="sb-sum">
      <div><b>${r.total_new || 0}</b><span>新镜数</span></div>
      <div><b>${r.total_old || 0}</b><span>待删旧镜</span></div>
      <div><b>${avg}s</b><span>平均镜长</span></div>
      <div><b>${(r.episodes || []).filter((e) => e.has_script).length}</b><span>有剧本集数</span></div>
    </div>
    ${sRows ? `<div class="sb-sub">抽检 · 前 ${samples.length} 镜（画面 / 台词）</div>
      <table class="sb-table sb-sample"><thead><tr><th>镜号</th><th>时长</th><th>景别</th><th>画面</th><th>台词</th><th>台词时长</th></tr></thead>
        <tbody>${sRows}</tbody></table>` : ''}
    <div class="sb-sub">分集镜数（旧 → 新）</div>
    <div class="sb-scroll">
      <table class="sb-table"><thead><tr><th>剧集</th><th>旧 → 新</th><th>平均</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="3">没有剧集</td></tr>'}</tbody>
        <tfoot><tr><td>合计</td><td>${r.total_old || 0} → <b>${r.total_new || 0}</b></td><td></td></tr></tfoot></table>
    </div>
    <div class="sb-warn"><b>⚠️ 确认后将删除全部旧分镜（${r.total_old || 0} 镜），不可恢复：</b>
      首帧图、预览 / 生产成片记录、首帧候选一并清除；参考槽清空后由自动绑定重建；
      新分镜按剧集剧本重新生成。建议先导出备份再动手。</div>
    ${r.busy ? `<div class="sb-busy">队列还有 ${r.busy} 个任务在跑或排队，需先等完成或停止。</div>` : ''}
    <div class="era-ft">
      <button id="sb-apply" class="warm" ${r.busy || !r.total_new ? 'disabled' : ''}>确认重分镜（删除旧分镜）</button>
      <button id="sb-cancel">取消</button>
      <span class="sheet-sub">上面是预演结果；点确认前不会改动任何数据</span>
    </div>`;
  $('#sb-cancel').addEventListener('click', closeSheet);
  const btn = $('#sb-apply');
  if (btn) btn.addEventListener('click', async () => {
    if (!confirm(`⚠️ 危险操作确认\n\n将删除 ${r.total_old} 个旧分镜及其首帧/成片记录，\n并用分镜 skill 重新生成 ${r.total_new} 镜（每镜 ${r.range[0]}–${r.range[1]}s）。\n\n此操作不可恢复，确定继续？`)) return;
    btn.disabled = true;
    btn.textContent = '重分镜中…';
    try {
      const d = await api('/api/projects/' + encodeURIComponent(S.pid) + '/storyboard',
        { method: 'POST', body: { apply: true } });
      toast(`已重分镜：${d.episodes} 集 / ${d.shots} 镜（旧 ${d.old} 镜已删除）`);
      closeSheet();
      S.cardTab = {};
      await refresh(true);
    } catch (e) {
      toast(e.message, true);
      btn.disabled = false;
      btn.textContent = '确认重分镜（删除旧分镜）';
    }
  });
}

/* ---------------- 造型 / 打光（Toonflow 多角度 + 重打光模板） ---------------- */
async function showLookdev() {
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/lookdev');
    const C = r.config || {};
    const P = r.presets || {};
    const sm = r.summary || {};
    openSheet('造型 / 打光', sm.enabled ? `${sm.angle_label || '默认机位'} · ${sm.light_label || '默认打光'}` : '未启用 · 保存后生效');
    const angleBtns = (P.angles || []).map((x) => `<button data-angle="${esc(x.id)}"
      class="${C.angle === x.id ? 'on' : ''}" title="方位 ${x.azimuth}° · 仰角 ${x.elevation}°">${esc(x.label)}</button>`).join('');
    const lightBtns = (P.lights || []).map((x) => `<button data-light="${esc(x.id)}"
      class="${C.light === x.id ? 'on' : ''}" title="${esc(x.prompt)}">${esc(x.label)}</button>`).join('');
    $('#sheet-body').innerHTML = `
      <div class="era-hint">一份预设同时压进<b>首帧图 / 素材图</b>（中文）与<b>H3 视频</b>（英文）提示词。
        机位只移动相机、不转主体，背面视角不要求脸可见；打光只改光照，不画灯具。改完只影响之后新生成的镜。</div>
      <div class="ld-sec"><h4>机位预设</h4><div class="ld-grid">${angleBtns}</div>
        <div class="ld-note">参考图为坐标原点：+X 右、+Y 上、+Z 指向原相机。选「正面」即沿用参考机位。</div></div>
      <div class="ld-sec"><h4>打光预设</h4><div class="ld-grid">${lightBtns}</div>
        <div class="ld-note">保持人物身份、服装、构图与背景几何；红色标注类重绘不在此处配置。</div></div>
      <div class="era-prev"><b>首帧前缀（中文）</b><pre id="ld-pzh">${esc(r.prefix_zh || '（未启用）')}</pre>
        <b>视频前缀（英文）</b><pre id="ld-pen">${esc(r.prefix_en || '（未启用）')}</pre></div>
      <div class="era-ft">
        <button id="ld-save" class="warm">保存预设</button>
        <button id="ld-clear">清空预设</button>
        <span class="sheet-sub">已有成片不自动重跑；清空后提示词回到原口径</span>
      </div>`;
    const box = $('#sheet-body');
    box.querySelectorAll('[data-angle]').forEach((b) => {
      b.addEventListener('click', () => {
        box.querySelectorAll('[data-angle]').forEach((x) => x.classList.remove('on'));
        b.classList.add('on');
      });
    });
    box.querySelectorAll('[data-light]').forEach((b) => {
      b.addEventListener('click', () => {
        box.querySelectorAll('[data-light]').forEach((x) => x.classList.remove('on'));
        b.classList.add('on');
      });
    });
    const saveIt = async (body) => {
      await api('/api/projects/' + encodeURIComponent(S.pid) + '/lookdev', { method: 'POST', body });
      toast(body.clear ? '造型/打光已清空' : '造型/打光已保存');
      await refresh(true);
      await showLookdev();
    };
    box.querySelector('#ld-save').addEventListener('click', async () => {
      const a = box.querySelector('[data-angle].on');
      const l = box.querySelector('[data-light].on');
      try { await saveIt({ config: { angle: a ? a.dataset.angle : '', light: l ? l.dataset.light : '' } }); }
      catch (e) { toast(e.message, true); }
    });
    box.querySelector('#ld-clear').addEventListener('click', async () => {
      if (!confirm('清空这个项目的造型/打光预设？后续提示词不再带机位与打光约束。')) return;
      try { await saveIt({ clear: true }); } catch (e) { toast(e.message, true); }
    });
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 口播配置（speech_pace / speakers） ---------------- */
async function showNativeAudio() {
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/native-audio');
    const pace = r.pace || {};
    const presets = r.presets || [];
    const locked = pace.locked !== false;
    let cps = Number(pace.cps || 5);
    let changed = false;
    const spk = Object.entries(r.speakers || {}).reduce((o, [k, v]) => {
      o[k] = { id: v.id, delivery: v.delivery };
      return o;
    }, {});
    openSheet('口播与语速', `语速 ${cps} 字/秒 · ${locked ? '已锁定' : '未锁定'} · ${r.speech ? '每句 ≤' + r.speech.cue_chars + ' 字' : ''}`);
    $('#sheet-body').innerHTML = `
      <div class="era-hint">语速是<b>整条产线的唯一口径</b>：分镜估时（这一镜装不装得下台词）、
        台词拆句（每条 &lt;d&gt; 多长）、重算镜长都用它。选定后锁定，避免同一集里两种换算。
        默认<b>日常偏快 5 字/秒</b>——20 字台词 ≈ 4 秒，正好落进 5–10 秒的镜。</div>
      <div class="na-pace">
        ${presets.map((x) => `<button data-cps="${x.cps}" class="${Math.abs(x.cps - cps) < 0.01 ? 'on' : ''}">
          <b>${esc(x.label)}</b><span>${x.cps} 字/秒</span><em>${esc(x.desc)}</em></button>`).join('')}
      </div>
      <div class="na-lockline">
        <span class="na-badge ${locked ? 'on' : ''}">${locked ? '已锁定' : '未锁定'}</span>
        <span class="sheet-sub">锁定后改语速需要先确认解锁；分镜、重算镜长都会按这个值算</span>
      </div>
      <div class="na-calc" id="na-calc"></div>
      <details class="na-adv"><summary>角色声音（TTS 预留，不写进 H3 提示词）</summary>
        <textarea id="na-spk" rows="8" spellcheck="false">${esc(JSON.stringify(spk, null, 2))}</textarea>
      </details>
      <div class="era-ft">
        <button id="na-save" class="warm">保存语速并锁定</button>
        <button id="na-clear">恢复默认（5.0 字/秒）</button>
        <span class="sheet-sub">已有成片不自动重跑；改完重新分镜或重算镜长才会按新语速</span>
      </div>`;
    const box = $('#sheet-body');
    const calc = () => {
      const c = $('#na-calc');
      if (!c) return;
      const chars = [12, 20, 30, 45];
      c.innerHTML = `<b>按 ${cps.toFixed(1)} 字/秒</b>` + chars.map((n) => {
        const sec = n / cps;
        const ok = sec <= 10;
        return `<span class="${ok ? 'ok' : 'warn'}">${n} 字 ≈ ${sec.toFixed(1)}s</span>`;
      }).join('') + `<em>超过 10s 的台词会被拆到相邻两镜</em>`;
    };
    box.querySelectorAll('.na-pace button').forEach((b) => {
      b.addEventListener('click', () => {
        box.querySelectorAll('.na-pace button').forEach((x) => x.classList.remove('on'));
        b.classList.add('on');
        cps = Number(b.dataset.cps);
        changed = Math.abs(cps - Number(pace.cps || 5)) > 0.001;
        calc();
      });
    });
    calc();
    $('#na-save').addEventListener('click', async () => {
      try {
        let speakers;
        try { speakers = JSON.parse($('#na-spk').value || '{}'); } catch (e) { return toast('角色声音 JSON 解析失败', true); }
        let unlock = false;
        if (locked && changed) {
          unlock = confirm(`语速已锁定为 ${Number(pace.cps).toFixed(1)} 字/秒。\n\n解锁并改为 ${cps.toFixed(1)} 字/秒？\n已有分镜的时长不会自动变，需要重新分镜或重算镜长。`);
          if (!unlock) return;
        }
        const cfg = { pace: { ...pace, cps, locked: true }, speakers };
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/native-audio', {
          method: 'POST', body: { config: cfg, unlock },
        });
        toast(`语速已锁定为 ${cps.toFixed(1)} 字/秒`);
        await refresh(true);
        await showNativeAudio();
      } catch (e) { toast(e.message, true); }
    });
    $('#na-clear').addEventListener('click', async () => {
      if (!confirm('恢复默认语速 5.0 字/秒（日常偏快）？')) return;
      try {
        await api('/api/projects/' + encodeURIComponent(S.pid) + '/native-audio', {
          method: 'POST', body: { clear: true },
        });
        toast('已恢复默认');
        await refresh(true);
        await showNativeAudio();
      } catch (e) { toast(e.message, true); }
    });
  } catch (e) { toast(e.message, true); }
}

async function setPacingPreset(name, episodeNo) {
  try {
    const r = await api('/api/projects/' + encodeURIComponent(S.pid) + '/pacing', {
      method: 'POST', body: { preset: name, episode_no: episodeNo },
    });
    renderPacing(r);
    toast(`配方已切到「${name}」`);
  } catch (e) { toast(e.message, true); }
}

/* 左下角队列轮询：和流水线轮询独立，手动单镜/首帧/资产生成也能立刻看到。 */
let queueTimer = null;
async function pollQueue() {
  clearTimeout(queueTimer);
  try {
    S.qview = await api('/api/queue/tasks?limit=10');
    renderRunBar();
  } catch (e) { /* 保留上一帧数据，不让面板闪空 */ }
  queueTimer = setTimeout(pollQueue, 4000);
}

/* ---------------- 一键直出：启动、监督、停止 ----------------
   流水线本身跑在服务端（core/supervisor.py），这里只负责发起与看进度。
   关掉页面不影响它；重新打开时 boot 里拉一次 /api/runs/active 就能接上。 */
const RUN_STATUS = {
  running: ['运行中', 'run'], paused: ['已暂停', 'run'],
  done: ['已完成', 'ok'], partial: ['部分完成', 'run'],
  failed: ['失败', 'bad'], cancelled: ['已停止', 'grey'],
};
let runPollTick = 0;
let runFailSince = 0;
const RUN_MODE_NAME = { preview: '预览', prod: '正式', ff: '首帧' };

async function startRun(mode) {
  if (S.run && /^(running|paused)$/.test(S.run.status)) {
    toast('已有一条流水线在跑，先在左下角停掉它', true);
    return;
  }
  const btn = $('#btn-run-' + mode) ||
    (mode === 'preview' ? $('#btn-run-preview') : $('#btn-run-prod'));
  if (btn) btn.disabled = true;
  toast('正在启动一键' + (RUN_MODE_NAME[mode] || mode) + '…');
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/runs`,
      { method: 'POST', body: { mode } });
    S.run = r.run;
    renderRunBar();
    const p = r.run.plan || {};
    toast(`${r.run.mode_name}流水线已启动：素材 ${p.assets} 张 · 镜头 ${p.shots} 镜`
      + (p.ready ? ` · 已是最新 ${p.ready} 镜` : '')
      + (r.run.estimate_seconds ? ` · 预计 ${fmtDur(r.run.estimate_seconds)}` : '')
      + (r.run.total ? '' : '（没有要重跑的内容）'));
    scheduleRunPoll(1200);
    refresh(true).catch(() => {});
  } catch (e) {
    toast(e.message, true);
    // 可能是"已有流水线在跑"：把面板拉回来，别让用户找不到它
    scheduleRunPoll(300);
  } finally {
    if (btn) btn.disabled = false;
  }
}
function scheduleRunPoll(ms) {
  clearTimeout(S.runTimer);
  S.runTimer = setTimeout(pollRun, ms == null ? 2500 : ms);
}

async function pollRun() {
  if (!S.pid) return;
  let run = null;
  try {
    const d = await api('/api/runs/active?project_id=' + encodeURIComponent(S.pid));
    run = d.run;
  } catch (e) {
    // 与 pollUntilIdle 同一口径：90 秒内查询失败只重试，不判定流水线中断
    if (!runFailSince) runFailSince = Date.now();
    scheduleRunPoll(Date.now() - runFailSince < POLL_TOLERANCE_MS ? 6000 : 30000);
    return;
  }
  runFailSince = 0;
  const prev = S.run;
  S.run = run;
  renderRunBar();
  const live = !!(run && /^(running|paused)$/.test(run.status));
  if (live) {
    scheduleRunPoll(2500);
    if (++runPollTick % 4 === 0) refresh(true).catch(() => {});
    return;
  }
  if (run && prev && prev.id === run.id && prev.status !== run.status) {
    // 刚刚结束：给出结论（完成 / 部分完成 / 失败 / 停止）
    const meta = RUN_STATUS[run.status] || [run.status, 'grey'];
    toast(`流水线${meta[0]}：${run.message || ''}`, run.status === 'failed');
    refresh(true).catch(() => {});
  } else if (run && !prev) {
    refresh(true).catch(() => {});
  }
}

async function runBarAct(act) {
  const r = S.run;
  if (!r) return;
  if (act === 'hide') {
    S.run = null;
    clearTimeout(S.runTimer);
    renderRunBar();
    return;
  }
  try {
    const d = await api(`/api/runs/${r.id}/${act}`, { method: 'POST', body: {} });
    S.run = d.run;
    renderRunBar();
    toast({ pause: '已暂停：当前这一镜跑完后不再排新任务', resume: '继续跑',
      cancel: '已停止（当前这一镜正在撤）' }[act] || '已提交');
    if (act === 'resume' || act === 'cancel') scheduleRunPoll(1500);
    if (act === 'cancel') refresh(true).catch(() => {});
  } catch (e) {
    toast(e.message, true);
  }
}

/* 左下角常驻队列：所有提交给本机 ComfyUI 的任务（手动单镜 / 首帧 / 资产 /
   一键直出都算），不只是当前流水线。数据源 /api/queue/tasks。 */
function renderQueueRows(tasks, q) {
  if (!tasks || !tasks.length) return '';
  const rows = tasks.slice(0, 9).map((t) => {
    const cls = t.status === 'running' ? 'run' : t.status === 'queued' ? 'wait' : 'done';
    const who = t.project_name ? `<span class="rb-qi-code" title="${esc(t.project_name)}">${esc(t.kind_name)} · ${esc(t.shot_code || '—')}</span>`
      : `<span class="rb-qi-code">${esc(t.kind_name)} · ${esc(t.shot_code || '—')}</span>`;
    return `<div class="rb-qi"><span class="rb-qi-t">${esc(t.elapsed != null ? fmtDur(t.elapsed) : '-')}</span>
      ${who}<span class="rb-qi-st ${cls}">${esc(t.status_name)}</span></div>`;
  }).join('');
  const head = q && q.ok === false
    ? `ComfyUI 未连接 · 仅列本机任务`
    : `跑 ${(q || {}).running || 0} · 排 ${(q || {}).pending || 0}` +
      ((q || {}).ours ? ` · 本流水线 ${q.ours}` : '');
  return `<div class="rb-qlist"><div class="rb-qlh"><b>提交给 ComfyUI 的任务</b><span>${esc(head)}</span></div>${rows}</div>`;
}

function renderRunBar() {
  const box = $('#runbar');
  if (!box) return;
  const sum = $('#sp-sum');
  const setSum = (t) => { if (sum) sum.textContent = t; };
  const r = S.run;
  const qv = S.qview || {};
  const queueHtml = renderQueueRows(qv.tasks, qv.comfy);
  if (!r && !queueHtml) {
    box.className = 'runbar idle';
    box.innerHTML = '<div class="rb-qidle"><i class="rb-dot"></i>ComfyUI 队列空闲 · 所有提交给本机的任务都会显示在这里</div>';
    setSum('空闲');
    return;
  }
  if (!r) {
    box.className = 'runbar';
    box.innerHTML = `<div class="rb-h"><b>ComfyUI 队列</b>
      <span class="pill run">${qv.active || 0} 个任务</span></div>${queueHtml}`;
    setSum(`${qv.active || 0} 个任务`);
    return;
  }
  const meta = RUN_STATUS[r.status] || [r.status, 'grey'];
  const live = /^(running|paused)$/.test(r.status);
  const plan = r.plan || {};
  const wd = r.watchdog || {};
  const q = r.queue || {};
  const logs = (r.log_tail || []).slice(-3).reverse();
  const left = r.remaining != null ? r.remaining : Math.max(0, (r.total || 0) - (r.done || 0) - (r.failed || 0));
  const etaTxt = r.eta_seconds == null ? '' : ` · 约剩 ${fmtSec(r.eta_seconds)}`;
  const now = live
    ? `阶段 ${r.stage_name || '-'}${r.current ? ' · 当前 ' + r.current.code : ''}`
      + (r.status === 'paused' ? ' · 已暂停' : etaTxt)
    : (r.message || meta[0]);
  // 正在处理的镜的小图：可能是它的上一版首帧，也可能是最近出完的一张
  const curImg = live && r.cur_image
    ? `<img class="rb-cur" src="${esc(r.cur_image)}" alt="" loading="lazy"
        title="正在处理 ${esc((r.current || {}).code || '')}（图为该镜现有首帧/最近出完的一张）">`
    : '';
  const bits = [
    `已完成 ${r.done}/${r.total}`,
    `剩余 ${left}`,
  ];
  if (r.failed) bits.push(`失败 ${r.failed}`);
  // 总量里已经含镜头数，只有"素材+镜头"混合计划时才分开列，避免和 已完成 2/99 重复
  if (plan.assets) {
    bits.push(`素材 ${plan.assets}`);
    bits.push(`镜头 ${plan.shots || 0}`);
  }
  if (plan.ready) bits.push(`已最新 ${plan.ready}`);
  const blockedN = r.blocked_count != null ? r.blocked_count : (r.blocked_items || []).length;
  if (blockedN) bits.push(`缺参考 ${blockedN}`);
  if (r.elapsed_seconds) bits.push(`已用 ${fmtSec(r.elapsed_seconds)}`);
  if (wd.restarts) bits.push(`ComfyUI 重启 ${wd.restarts} 次`);

  // ComfyUI 侧队列：全局在跑几个、排了几个，其中多少是本流水线的
  const qDown = !q.ok;
  const qTxt = qDown
    ? `ComfyUI 未连接${q.error ? '：' + q.error : ''}`
    : `ComfyUI 队列 ${q.total || 0} 个 · 跑 ${q.running || 0} · 排 ${q.pending || 0}`;
  // 只说"本流水线 1"分不清是在 GPU 上还是在排队，按状态写清楚
  const oursTxt = !qDown && q.ours
    ? (q.ours_running && q.ours_pending ? `本流水线 ${q.ours}`
      : q.ours_pending ? `本流水线 排队 ${q.ours_pending}`
        : `本流水线 运行 ${q.ours_running}`)
    : '';
  const qRow = `<div class="rb-q${qDown ? ' down' : ''}" title="${esc(qTxt)}${oursTxt ? ' · ' + esc(oursTxt) : ''}">
      <i class="rb-dot"></i><span class="rb-q-t">${esc(qTxt)}</span>${oursTxt ? `<span class="rb-q-ours">${esc(oursTxt)}</span>` : ''}
    </div>`;

  const scopeTxt = r.scope === 'episode' ? `第 ${r.episode_no} 集`
    : r.scope === 'shots' ? `选定 ${(plan.shots || 0) + (plan.ready || 0)} 镜` : '全项目';
  box.className = 'runbar' + (live ? '' : ' ended');
  setSum(`${meta[0]} ${r.done || 0}/${r.total || 0}`);
  box.innerHTML = `
    <div class="rb-h">
      <b>一键${esc(r.mode_name)}</b>
      <span class="pill ${meta[1]}">${meta[0]}</span>
      <span class="rb-ep">${esc(scopeTxt)}</span>
      <span class="spacer"></span>
      ${live ? `<button data-rb="pause" ${r.status === 'paused' ? 'disabled' : ''}>暂停</button>
        <button data-rb="resume" ${r.status === 'paused' ? '' : 'disabled'}>继续</button>
        <button data-rb="cancel" class="rb-stop">停止</button>` : ''}
      <button data-rb="hide" class="rb-x" title="收起">×</button>
    </div>
    <div class="rb-prog"><i style="width:${Math.min(100, Math.max(0, r.percent || 0))}%"></i></div>
    <div class="rb-meta">${bits.map(esc).join(' · ')}</div>
    ${live ? qRow : ''}
    <div class="rb-now">${curImg}<span>${esc(now)}</span></div>
    ${logs.length ? `<div class="rb-log">${logs.map((l) =>
      `<div class="${esc(l.l || 'info')}"><span>${esc(l.t || '')}</span>${esc(l.m || '')}</div>`).join('')}</div>` : ''}
    ${r.export && r.export.name ? `<div class="rb-out">交付包：<b>${esc(r.export.name)}</b></div>` : ''}
    ${queueHtml}
  `;
  box.querySelectorAll('button[data-rb]').forEach((b) => {
    b.addEventListener('click', (e) => { e.stopPropagation(); runBarAct(b.dataset.rb); });
  });
}

async function addShot() {
  const shots = S.data.shots || [];
  const nums = shots.map((x) => parseInt((x.code.match(/_S(\d+)$/) || [0, 0])[1], 10) || 0);
  const next = String(Math.max(0, ...nums) + 1).padStart(2, '0');
  const ep = (S.data.project || {}).episode || 'E01';
  const last = shots[shots.length - 1] || {};
  try {
    await api('/api/shots', {
      method: 'POST',
      body: {
        project_id: S.pid, code: `${ep}_S${next}`, seconds: last.seconds || 5,
        body: '夜雨街口，两人站在湿斑马线上。', dialogue: '', soundscape: last.soundscape || '雨打伞面、远处车流低频',
        ref_a: last.ref_a, ref_b: last.ref_b, ref_scene: last.ref_scene,
      },
    });
    toast('已新增镜头 ' + `${ep}_S${next}`);
    await refresh(true);
  } catch (e) { toast(e.message, true); }
}

async function approveShot(sid) {
  try {
    // 统一走 /review：与退回共用一条写入路径，review_note / reviewed_at 不会丢
    await api('/api/shots/' + sid + '/review', {
      method: 'POST', body: { state: 'approved', note: '' },
    });
    toast('已批准预览');
    await refresh(true);
  } catch (e) { toast(e.message, true); }
}

/* 提示词文本框回写：把整段文本拆回 body / dialogue / soundscape 三个字段。
   旧实现只取 CUT 1 那一行的剩余部分当 body，用户在框里改的台词、音效会被
   静默丢弃——保存提示"已保存"，但库里没变，重跑出片自然也没变。 */
const FIELD_LABEL = { body: '动作描述', dialogue: '台词', soundscape: '音效' };

function parsePromptEdits(text, shot) {
  const out = {};
  if (text == null) return out;
  const lines = text.split('\n');
  const isMark = (l) => /^(台词[：:]|overall_soundscape[：:]|non_diegetic_music[：:])/i.test(l.trim());

  const cutIdx = lines.findIndex((l) => /^CUT\s*1/.test(l.trim()));
  if (cutIdx >= 0) {
    let stop = lines.length;
    for (let i = cutIdx + 1; i < lines.length; i++) {
      if (isMark(lines[i])) { stop = i; break; }
    }
    const seg = lines.slice(cutIdx, stop);
    seg[0] = seg[0].replace(/^CUT\s*1\s*[（(][^）)]*[）)]\s*[：:]?\s*/, '');
    const body = seg.join('\n').trim();
    if (body && body !== (shot.body || '').trim()) out.body = body;
  }

  const dlgLine = lines.find((l) => /^台词[：:]/.test(l.trim()));
  if (dlgLine) {
    const v = dlgLine.trim().replace(/^台词[：:]\s*/, '').replace(/^<d>/, '').replace(/<\/d>$/, '').trim();
    if (v !== (shot.dialogue || '').trim()) out.dialogue = v;
  }

  const sndLine = lines.find((l) => /^overall_soundscape[：:]/i.test(l.trim()));
  if (sndLine) {
    const v = sndLine.trim().replace(/^overall_soundscape[：:]\s*/i, '').trim();
    if (v !== (shot.soundscape || '').trim()) out.soundscape = v;
  }
  return out;
}

async function saveShot(andRender) {
  const s = shotOf(S.sel);
  if (!s) return;
  try {
    const payload = parsePromptEdits(S.edit.prompt, s);
    if (!Object.keys(payload).length) { toast('没有改动'); return; }
    await api('/api/shots/' + s.id, { method: 'PUT', body: payload });
    toast('已保存：' + Object.keys(payload).map((k) => FIELD_LABEL[k] || k).join('、'));
    // 保留刚保存的文本：刷新后 textarea 默认取"上次提交的工作流"，会显得像没存上
    S.edit = { prompt: S.edit.prompt };
    await refresh(true);
    if (andRender) await runTask('render', s.code);
  } catch (e) { toast(e.message, true); }
}

/* ---------------- 事件绑定 ---------------- */
function bindUI() {
  document.querySelectorAll('#mode-switch button').forEach((b) => {
    b.addEventListener('click', () => setMode(b.dataset.mode));
  });
  $('#btn-refresh').addEventListener('click', () => { S.pendingFit = false; refresh(true); toast('已刷新'); });
  const bPreview = $('#btn-run-preview');
  if (bPreview) bPreview.addEventListener('click', () => startRun('preview'));
  const bFF = $('#btn-run-ff');
  if (bFF) bFF.addEventListener('click', () => startRun('ff'));
  const bProd = $('#btn-run-prod');
  if (bProd) bProd.addEventListener('click', () => startRun('prod'));
  const bSb = $('#btn-storyboard');
  if (bSb) bSb.addEventListener('click', () => showStoryboard());
  const bDub = $('#btn-dub');
  if (bDub) bDub.addEventListener('click', () => showDub(S.epFilter || null));
  $('#btn-tree').addEventListener('click', () => toggleTree());
  $('#btn-tree-close').addEventListener('click', () => toggleTree());
  $('#btn-side-close').addEventListener('click', () => toggleSide());
  // 收起态：整条导轨点一下即展开（展开后走各自按钮，不冲突）
  $('#restree').addEventListener('click', () => { if (!S.treeOpen) toggleTree(true); });
  $('#sidepane').addEventListener('click', () => { if (!S.sideOpen) toggleSide(true); });
  const rtFilter = $('#rt-filter');
  if (rtFilter) {
    rtFilter.addEventListener('input', () => { S.rt.filter = rtFilter.value; renderTree(); });
    rtFilter.addEventListener('keydown', (e) => e.stopPropagation());
  }
  $('#btn-close-drawer').addEventListener('click', closeDrawer);
  document.querySelectorAll('#d-tabs button').forEach((b) => {
    b.addEventListener('click', () => { S.tab = b.dataset.tab; renderDrawer(); });
  });
  $('#btn-save-shot').addEventListener('click', () => saveShot(false));
  $('#btn-preview-shot').addEventListener('click', () => saveShotThen('preview'));
  $('#btn-render-shot').addEventListener('click', () => saveShotThen('render'));
  const more = $('#btn-more');
  const menu = $('#more-menu');
  if (more) {
    more.addEventListener('click', (e) => { e.stopPropagation(); menu.classList.toggle('hidden'); });
    document.addEventListener('click', () => menu.classList.add('hidden'));
    menu.querySelectorAll('button[data-more]').forEach((b) => {
      b.addEventListener('click', async () => {
        menu.classList.add('hidden');
        const act = b.dataset.more;
        try {
          if (act === 'approve-all') {
            const shots = (S.data.shots || []).filter((s) => (s.preview || {}).status === 'success');
            if (!shots.length) { toast('还没有出过预览的镜头', true); return; }
            await api('/api/projects/' + encodeURIComponent(S.pid) + '/review/batch', {
              method: 'POST', body: { state: 'approved', note: '', shot_codes: shots.map((s) => s.code) },
            });
            toast(`已批准 ${shots.length} 镜预览`);
            await refresh(true);
          } else if (act === 'preencode' || act === 'batch') {
            const r = await api('/api/tasks', { method: 'POST', body: { project_id: S.pid, kind: act } });
            toast(`${act === 'preencode' ? '预编码' : '批量出片'}已入队：${r.task.id}`);
            await refresh(true);
            pollUntilIdle();
          } else if (act === 'pacing') {
            await showPacing();
          } else if (act === 'promptlint') {
            await showPromptLint();
          } else if (act === 'review') {
            await showReview(S.epFilter || null);
          } else if (act === 'review-batch') {
            await showReview(S.epFilter || null);
          } else if (act === 'firstframes') {
            showMissingFirstframes();
          } else if (act === 'progress') {
            showProgress();
          } else if (act === 'jobs') {
            await showJobs();
          } else if (act === 'retime') {
            await showRetime();
          } else if (act === 'storyboard') {
            await showStoryboard();
          } else if (act === 'era-lock') {
            await showEraLock();
          } else if (act === 'lookdev') {
            await showLookdev();
          } else if (act === 'framecands') {
            await showFrameCandidates();
          } else if (act === 'native-audio') {
            await showNativeAudio();
          } else if (act === 'dub') {
            await showDub(S.epFilter || null);
          } else if (act === 'voices') {
            await showVoices();
          } else if (act === 'qa') {
            S.tab = 'log'; renderDrawer();
          }
        } catch (e) { toast(e.message, true); }
      });
    });
  }

  $('#btn-export').addEventListener('click', async () => {
    try {
      toast('正在打包…');
      const r = await api('/api/export?project_id=' + encodeURIComponent(S.pid));
      toast(`交付包已生成：${r.filename}（${fmtBytes(r.size)}）`);
      window.open('/api/download?name=' + encodeURIComponent(r.filename), '_blank');
    } catch (e) { toast(e.message, true); }
  });

  const sheet = $('#sheet');
  if (sheet) {
    $('#sheet-close').addEventListener('click', closeSheet);
    sheet.addEventListener('click', (e) => { if (e.target === sheet) closeSheet(); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !sheet.classList.contains('hidden')) closeSheet();
    });
  }
}

async function saveShotThen(kind) {
  const s = shotOf(S.sel);
  if (!s) return;
  if (S.edit.prompt != null) { await saveShot(false); }
  await runTask(kind, s.code);
}

/* ---------------- 启动 ---------------- */
/* ---------------- 只读审计 + 群演卡（移植豆包第二轮）----------------
   设计：默认折叠、点击才并发拉 5 个只读接口；结果缓存在 S.auditData，
   renderWeb 重绘时同步回填，避免首屏高度变化把滚动条顶乱。
   所有接口只读（除群演卡 CRUD），不排队、不改镜头、不进出包闸门。 */

const AUDIT_MAX = 8;   // 每类最多列 8 条，全量在接口里

function _audRows(items, fmt) {
  if (!items || !items.length) return '<div class="row" style="color:var(--tx3)">未发现问题</div>';
  return items.slice(0, AUDIT_MAX).map(fmt).join('')
    + (items.length > AUDIT_MAX
      ? `<div class="row" style="color:var(--tx3)">… 其余 ${items.length - AUDIT_MAX} 条见接口</div>` : '');
}

async function runAudit() {
  const host = document.querySelector('#audit-body');
  const btn = document.querySelector('#audit-run');
  if (!host) return;
  if (btn) { btn.disabled = true; btn.textContent = '运行中…'; }
  host.innerHTML = '<div class="scload" style="padding:12px">正在跑只读审计…</div>';
  const pid = encodeURIComponent(S.pid);
  const call = (p) => api(`/api/projects/${pid}/${p}`).catch((e) => ({ error: e.message }));
  try {
    const [refs, frames, gc, crop, spec] = await Promise.all([
      call('refcheck'), call('badframe'), call('groupcast'), call('cropcontract'),
      call('specaudit'),
    ]);
    S.auditData = { refs, frames, gc, crop, spec };
    renderAudit(S.auditData);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '重新审计'; }
  }
}

function renderAudit(d) {
  if (!d) return;
  const host = document.querySelector('#audit-body');
  if (!host) return;
  const { refs, frames, gc, crop, spec } = d;
  const card = (title, stats, rows) => `<div class="auditcard"><h5>${title}</h5>
    <div class="audstat">${stats}</div><div class="audlist">${rows}</div></div>`;

  const rc = (refs && refs.counts) || {};
  const refRows = _audRows(
    [].concat(
      (refs.orphan_links || []).map((x) => ({ c: x.code, w: x.why })),
      (refs.slot_drift || []).map((x) => ({ c: x.code + '/' + x.slot, w: x.suggest })),
      (refs.missing_slots || []).map((x) => ({ c: x.code, w: x.suggest })),
      (refs.crowd_gaps || []).map((x) => ({ c: x.word, w: x.suggest })),
      (refs.bare_shots || []).map((x) => ({ c: x.code, w: x.why })),
    ),
    (x) => `<div class="row"><code>${esc(x.c)}</code> <span class="why">${esc(x.w || '')}</span></div>`);
  const refCard = card('引用校验',
    `<span>裸奔 <b style="color:#ff9a9a">${rc.bare_shots || 0}</b></span>
     <span>槽漂移 <b>${rc.slot_drift || 0}</b></span>
     <span>孤儿绑定 <b>${rc.orphan_links || 0}</b></span>
     <span>群演缺口 <b>${rc.crowd_gaps || 0}</b></span>`,
    refs && refs.error ? `<div class="row" style="color:#ff9a9a">${esc(refs.error)}</div>` : refRows);

  const fc = (frames && frames.counts) || {};
  const frameRows = _audRows(
    (frames.rows || []).filter((x) => x.level !== 'ok'),
    (x) => `<div class="row"><code>${esc(x.code)}</code> <span class="why">${esc((x.flags || []).join('/'))} · ${esc((x.why || []).join('；'))}</span></div>`);
  const frameCard = card('首帧废图',
    `<span>fail <b style="color:#ff9a9a">${fc.fail || 0}</b></span>
     <span>suspect <b style="color:#ffc663">${fc.suspect || 0}</b></span>
     <span>缺图 <b>${frames && frames.frames_missing || 0}</b></span>
     <span>已出图 <b>${frames && frames.frames_found || 0}</b></span>
     <span>几何 <b>${frames && frames.geometry_available ? '开' : '关'}</b></span>`,
    frames && frames.error ? `<div class="row" style="color:#ff9a9a">${esc(frames.error)}</div>` : frameRows);

  const cropRows = _audRows(
    (crop.rows || []).filter((x) => x.contract),
    (x) => `<div class="row"><code>${esc(x.code)}</code> <span class="why">${esc(x.contract)}</span></div>`);
  const cropCard = card('裁切契约建议',
    `<span>需补契约 <b style="color:#ffc663">${crop && crop.need_contract || 0}</b></span>
     <span>共 <b>${crop && crop.shots || 0}</b> 镜</span>`,
    crop && crop.error ? `<div class="row" style="color:#ff9a9a">${esc(crop.error)}</div>` : cropRows);

  const sc = (spec && spec.counts) || {};
  const specRows = _audRows(
    (spec.rules || []).map((x) => ({ c: x.id, w: `${x.name} ×${x.count}` })),
    (x) => `<div class="row"><code>${esc(x.c)}</code> <span class="why">${esc(x.w)}</span></div>`);
  const specCard = card('规范校对 V1.3.1',
    `<span>block <b style="color:#ff9a9a">${sc.block || 0}</b></span>
     <span>warn <b style="color:#ffc663">${sc.warn || 0}</b></span>
     <span>info <b>${sc.info || 0}</b></span>`,
    spec && spec.error ? `<div class="row" style="color:#ff9a9a">${esc(spec.error)}</div>` : specRows);

  host.innerHTML = `<div class="auditgrid">${refCard}${frameCard}${cropCard}${specCard}</div>`;
  renderGc(gc);
}

function renderGc(gc) {
  const host = document.querySelector('#gc-host');
  if (!host) return;
  S.gcData = gc || { cards: [], gaps: [] };
  const cs = S.gcData.cards || [];
  const gaps = S.gcData.gaps || [];
  const chips = cs.length ? cs.map((c) => `<span class="gc-chip" title="${esc(
      [c.look, c.face, c.count ? c.count + ' 人' : '', c.note].filter(Boolean).join(' · '))}">
      <b>${esc(c.name)}</b>${c.aliases && c.aliases.length ? ' (' + esc(c.aliases.join('/')) + ')' : ''}
      <button data-gc="${esc(c.name)}" title="删除这张群演卡">×</button></span>`).join('')
    : '<span style="font-size:11px;color:var(--tx3)">还没有群演卡</span>';
  const gapTip = gaps.length
    ? `<div style="font-size:11px;color:var(--tx3);margin-top:6px">未建档的群演词：${esc(
        gaps.slice(0, 6).map((g) => g.word + '(' + g.shots + '镜)').join('、'))}</div>` : '';
  host.innerHTML = `<div class="wvsec-t" style="margin:14px 0 6px;font-size:10.5px">群演卡 · ${cs.length} 张
      <button id="gc-migrate" class="wsep-f" title="把旧版 群演.json 导入资产库">导入旧卡</button></div>
    <div class="gc-list">${chips}</div>${gapTip}
    <div class="gc-form">
      <input id="gc-name" placeholder="名字（如 守卒）" autocomplete="off">
      <input id="gc-look" placeholder="服饰 / 身份" autocomplete="off">
      <input id="gc-face" placeholder="面部处理" autocomplete="off">
      <input id="gc-count" placeholder="人数" type="number" min="0" autocomplete="off">
      <input id="gc-alias" placeholder="别名，逗号分隔" autocomplete="off">
      <button id="gc-add" class="primary">建档 / 更新</button>
    </div>
    <div style="font-size:10.5px;color:var(--tx3);margin-top:6px">
      群演卡是文字约束资产：不占参考图槽、不生成锚图，命中镜头时编进首帧提示词。</div>`;
}

function _gcForm() {
  const v = (id) => (document.querySelector('#' + id) || {}).value || '';
  return { name: v('gc-name').trim(), look: v('gc-look').trim(), face: v('gc-face').trim(),
           count: v('gc-count').trim(), aliases: v('gc-alias').trim() };
}

async function _gcReload() {
  const pid = encodeURIComponent(S.pid);
  const gc = await api(`/api/projects/${pid}/groupcast`);
  S.gcData = gc;
  if (S.auditData) S.auditData.gc = gc;
  renderGc(gc);
}

async function gcAdd() {
  const f = _gcForm();
  if (!f.name) { toast('先填群演名字', true); return; }
  try {
    await api(`/api/projects/${encodeURIComponent(S.pid)}/groupcast`, { method: 'POST', body: f });
    toast('群演卡已保存：' + f.name);
    const n = document.querySelector('#gc-name'); if (n) n.value = '';
    await _gcReload();
  } catch (e) { toast(e.message, true); }
}

async function gcDel(name) {
  try {
    await api(`/api/projects/${encodeURIComponent(S.pid)}/groupcast/delete`,
      { method: 'POST', body: { name } });
    toast('已删除群演卡：' + name);
    await _gcReload();
  } catch (e) { toast(e.message, true); }
}

async function gcMigrate() {
  try {
    const r = await api(`/api/projects/${encodeURIComponent(S.pid)}/groupcast/migrate`,
      { method: 'POST', body: {} });
    toast(r.imported ? `已导入 ${r.imported} 张旧群演卡` : '没有需要导入的旧卡');
    await _gcReload();
  } catch (e) { toast(e.message, true); }
}

(async function boot() {
  bindCanvas();
  bindUI();
  document.body.classList.toggle('tree-on', S.treeOpen);
  document.body.classList.toggle('side-on', S.sideOpen);
  toggleTree(S.treeOpen);
  toggleSide(S.sideOpen);
  setMode(S.mode);
  try {
    await checkHealth();
    await loadProjects();
    await refresh(true);
    S.pendingFit = true;
    // 深链：?asset=<id> 直接打开素材详情，?shot=<code> 打开镜头，便于分享定位
    const qs = new URLSearchParams(location.search);
    const deepAsset = qs.get('asset');
    const deepShot = qs.get('shot');
    const deepTab = qs.get('tab');
    if (deepShot) {
      openDrawer(deepShot);
      // openDrawer 默认回到「提示词」，深链要的页签得在它之后再设一次
      if (deepTab && deepTab !== 'prompt' && deepTab !== 'asset') {
        S.tab = deepTab;
        renderDrawer();
      }
    } else if (deepAsset) openAsset(deepAsset);
    const deepSec = qs.get('sec');
    if (deepSec) {
      // 图片/缩略图晚到会把上面的内容撑高，一次滚动容易偏；补两次重试
      [150, 700, 1600].forEach((ms) => setTimeout(() => scrollToSection(deepSec), ms));
    }
  } catch (e) {
    toast('初始化失败：' + e.message, true);
  }
  setInterval(checkHealth, 12000);
  // 上一次开着的流水线：接着看进度（它一直在服务端跑）
  pollRun();
  pollQueue();
  setInterval(() => {
    const busy = (S.data && S.data.tasks || []).some((t) => t.status === 'queued' || t.status === 'running');
    if (busy) refresh(true).catch(() => {});
  }, 6000);
})();
