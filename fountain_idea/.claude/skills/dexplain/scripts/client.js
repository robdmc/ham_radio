// The part of dexplain that runs inside a page. dexplain.py adds it to every HTML page it serves; see references/contract.md.
// Everything it shows lives in one shadow root with fixed positioning, so the page's layout and styles are untouched.
(() => {
'use strict';
const tag = document.currentScript, VERSION = tag.dataset.version, REPLAY = tag.dataset.mode === 'replay';
let token = tag.dataset.token; tag.remove();
const PAGE = location.pathname, API = '/__dexplain__/', KEEP = 'dexplain:' + PAGE, KINDS = ['question', 'change', 'note'];
const MAC = /Mac/.test(navigator.platform), SAVE_KEYS = MAC ? '⌘ Enter' : 'Ctrl+Enter';
const plain = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
const squeeze = (s, n) => { s = (s || '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1) + '…' : s; };

/* ---------- what the person is looking at ---------- */
function selectorOf(el) {
  const path = [];
  for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
    if (n.id && document.querySelectorAll('#' + CSS.escape(n.id)).length === 1) { path.unshift('#' + CSS.escape(n.id)); break; }
    const like = n.parentElement ? [...n.parentElement.children].filter(c => c.localName === n.localName) : [n];
    path.unshift(CSS.escape(n.localName) + (like.length > 1 ? `:nth-of-type(${like.indexOf(n) + 1})` : ''));
  }
  return path.join(' > ');
}
function scrollState(el) {           // the window, and any scrolled box around the element
  const boxes = [];
  for (let n = el?.parentElement && el; n && n !== document.body && n !== document.documentElement; n = n.parentElement) if (n.scrollTop || n.scrollLeft) boxes.push({ selector:selectorOf(n), x:n.scrollLeft, y:n.scrollTop });
  return { x:scrollX, y:scrollY, ...(boxes.length && { boxes }) };
}
function capture(el, x, y, selected) {
  const r = el.getBoundingClientRect(), part = (v, size) => size ? +(v / size).toFixed(5) : 0, page = window.pageContext, regions = [], errors = [];
  for (let n = el; n; n = n.parentElement) if (n.getAttribute('data-region')) regions.push(n.getAttribute('data-region'));
  const ask = (name, ...args) => { if (typeof page?.[name] === 'function') try { return plain(page[name](...args)); } catch (e) { errors.push(`${name}: ${e}`); } };
  const state = ask('getState'), described = ask('describe', x, y);
  return { url:location.href, title:document.title, ...(page?.id && { pageId:String(page.id) }), selector:selectorOf(el), element:{ tag:el.localName, text:squeeze(el.innerText ?? el.textContent, 200) }, selected:(selected || '').slice(0, 4000),
    click:{ x:+x.toFixed(1), y:+y.toFixed(1), fx:part(x - r.left, r.width), fy:part(y - r.top, r.height) }, viewport:{ width:innerWidth, height:innerHeight, dpr:devicePixelRatio }, scroll:scrollState(el),
    ...(regions.length && { regions }), ...(described && { describe:described }), ...(state !== undefined && { state }), ...(errors.length && { errors }) };
}
// Steps are known by name: a page's steps move, so a number is worked out when it is shown, never taken from the log.
const steps = () => Array.isArray(window.pageContext?.steps) ? window.pageContext.steps : null, stepOf = c => typeof c.state?.step === 'string' ? c.state.step : '';
const place = c => { const x = c.context, s = stepOf(x), n = s && steps() ? steps().indexOf(s) : null; return n !== null ? (n < 0 ? Infinity : n + 1) : Number.isFinite(x.describe?.order) ? x.describe.order : x.state === undefined ? x.scroll.y + x.click.y : 0; };      // where a comment comes in the page: what the page says, or how far down a plain page; a step that is gone comes last
const renumber = (label, s) => { const old = label?.match(/^step \d+, /)?.[0]; if (!old || !s || !label.startsWith(s, old.length) || !steps()) return label; const n = steps().indexOf(s); return (n < 0 ? '' : `step ${n + 1}, `) + label.slice(old.length); };
const where = c => renumber(c.describe?.label, stepOf(c)) || [c.regions?.[0], c.element.text && `“${squeeze(c.element.text, 60)}”`].filter(Boolean).join(': ') || `<${c.element.tag}>`;
const gone = c => { const s = stepOf(c); return s && steps() && !steps().includes(s) ? s : ''; };      // the step a comment was made on, if the page no longer has it
const find = selector => { try { return document.querySelector(selector); } catch { return null; } };
function restore(c, hold) {          // returns what went wrong, if anything
  let wrong = '';
  if (c.state !== undefined) try { if (window.pageContext?.setState) window.pageContext.setState(plain(c.state), { hold }); else wrong = 'this page no longer offers setState'; } catch (e) { wrong = 'setState failed: ' + e; }
  scrollTo({ left:c.scroll.x, top:c.scroll.y, behavior:'instant' });
  for (const b of c.scroll.boxes || []) find(b.selector)?.scrollTo({ left:b.x, top:b.y, behavior:'instant' });
  return wrong;
}
function spot(c) {                   // where the click was, now: the same place in the same element, whatever the window size
  const r = find(c.selector)?.getBoundingClientRect(); return r && r.width && r.height ? [r.left + c.click.fx * r.width, r.top + c.click.fy * r.height] : [c.click.x, c.click.y];
}

/* ---------- the overlay ---------- */
const host = document.createElement('div'); host.setAttribute('data-dexplain', ''); host.style.cssText = 'all:initial !important; position:fixed !important; left:0 !important; top:0 !important; width:0 !important; height:0 !important; z-index:2147483647 !important;';
const root = host.attachShadow({ mode:'open' }), style = document.createElement('style');
style.textContent = `
  .tab, .ask, .drawer, .mark { font:14px/1.4 system-ui, "Segoe UI", sans-serif; color:#222; }
  * { box-sizing:border-box; } [hidden] { display:none !important; } @media print { * { display:none !important; } }
  button, textarea { font:inherit; color:inherit; } button { cursor:pointer; border:1px solid #bbb; border-radius:5px; background:#f7f7f7; padding:3px 10px; } button:hover { background:#ececec; }
  button:focus-visible, textarea:focus-visible, .item:focus-visible { outline:2px solid #6aa9d8; outline-offset:1px; }
  textarea { display:block; width:100%; resize:vertical; border:1px solid #bbb; border-radius:5px; padding:6px 8px; background:#fff; }
  .main, .main:hover { background:#333; border-color:#333; color:#fff; } .row { display:flex; gap:6px; align-items:center; } .gap { flex:1; } .soft { color:#666; font-size:12px; } .bad { color:#b3261e; }
  .tab { position:fixed; right:10px; bottom:10px; background:#fff; box-shadow:0 1px 5px rgba(0,0,0,0.25); font-size:13px; opacity:0.85; } .tab:hover { opacity:1; } .tab.off { color:#b3261e; } .away { display:none; }
  .full { position:fixed; top:10px; right:12px; padding:5px; line-height:0; border-color:transparent; background:rgba(255,255,255,0.7); color:#5a5a5a; opacity:0.5; } .full:hover, .full:focus-visible { opacity:1; }
  .ask { position:fixed; width:340px; padding:10px; background:#fff; border:1px solid #999; border-radius:8px; box-shadow:0 6px 24px rgba(0,0,0,0.3); display:grid; gap:8px; }
  .kinds button[aria-pressed=true] { background:#0072B2; border-color:#0072B2; color:#fff; }
  .drawer { position:fixed; top:0; bottom:0; right:0; width:min(360px, 90vw); background:#fff; border-left:1px solid #999; box-shadow:0 0 20px rgba(0,0,0,0.25); display:flex; flex-direction:column; }
  .drawer.left { right:auto; left:0; border-left:0; border-right:1px solid #999; } .top { padding:8px 10px; border-bottom:1px solid #ddd; } .list { flex:1; overflow:auto; overscroll-behavior:contain; padding:8px 10px; }
  .item { border:1px solid #ddd; border-radius:7px; padding:8px 10px; margin-bottom:8px; cursor:pointer; } .item:hover { background:#f8fafc; } .item.on { border-color:#0072B2; box-shadow:0 0 0 1px #0072B2; } .item.done { opacity:0.65; }
  .words { white-space:pre-wrap; overflow-wrap:anywhere; margin:4px 0; } .said { border-left:3px solid #ccc; padding-left:8px; margin:8px 0; } .said.agent { border-color:#0072B2; } .item textarea { margin:8px 0 6px; }
  .chip { font-size:12px; border-radius:9px; padding:0 8px; background:#eee; } .open { background:#fde8c8; } .answered, .changed { background:#d8ecf8; } .declined { background:#f3dcda; } .resolved { background:#d9efe4; }
  .mark { position:fixed; width:40px; height:40px; margin:-20px 0 0 -20px; pointer-events:none; border:3px solid #d4006a; border-radius:50%; box-shadow:0 0 0 1.5px #fff; }
  .mark span { position:absolute; left:42px; top:-14px; white-space:nowrap; background:#d4006a; color:#fff; font-size:12px; padding:0 6px; border-radius:4px; } .mark.flip span { left:auto; right:42px; }`;
root.append(style);
function make(name, props = {}, ...inside) { const e = document.createElement(name), { data, ...rest } = props; for (const [k, v] of Object.entries(rest)) k in e ? e[k] = v : e.setAttribute(k, v); e.append(...inside.filter(x => x !== null && x !== false && x !== undefined)); return e; }

const mark = make('div', { className:'mark', hidden:true }); root.append(mark); let marked = null, markedFor = null;      // what the mark points at, and the id of the comment it belongs to, if it is a saved one
function placeMark() { if (!marked) return; const [x, y] = spot(marked); mark.style.left = x + 'px'; mark.style.top = y + 'px'; mark.classList.toggle('flip', x > innerWidth - 160); return [x, y]; }
function showMark(c, label = '', id = null) { marked = c; markedFor = id; mark.replaceChildren(...label ? [make('span', {}, label)] : []); mark.hidden = false; return placeMark(); }
function hideMark() { marked = markedFor = null; mark.hidden = true; }
document.documentElement.append(host);

if (REPLAY) { window.dexplainReplay = { restore:c => restore(c, false), mark:(c, label) => showMark(c, label) }; return; }

/* ---------- talking to the server ---------- */
async function api(path, body, again = true) {
  const r = await fetch(API + path, { method:body ? 'POST' : 'GET', cache:'no-store', headers:{ 'X-Dexplain-Token':token, ...(body && { 'Content-Type':'application/json' }) }, body:body && JSON.stringify(body) });
  if (r.status === 403 && again && await renew()) return api(path, body, false);   // the server was restarted, so its token is new
  const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.error || 'the server answered ' + r.status); return d;
}
async function renew() { const t = await (await fetch(PAGE, { cache:'no-store' })).text(), m = [...t.matchAll(/client\.js" data-token="([\w-]+)"/g)].pop(); if (!m || m[1] === token) return false; token = m[1]; return true; }
const send = async event => { await api('event', { page:PAGE, ...event }); await refresh(); };

/* ---------- the comment box ---------- */
let box = null;                      // { el, words, context, kind }
function openBox(context) {
  const old = box; closeBox();
  const words = make('textarea', { rows:4, value:old?.words.value || '', placeholder:'What is unclear, or what should change?', 'aria-label':'Comment' }), problem = make('div', { className:'bad', hidden:true });
  const kinds = KINDS.map(k => make('button', { type:'button', textContent:k[0].toUpperCase() + k.slice(1), onclick:() => { pick(k); words.focus(); } }));
  const pick = k => { box.kind = k; kinds.forEach((b, i) => b.setAttribute('aria-pressed', KINDS[i] === k)); };
  const el = make('div', { className:'ask', role:'dialog', 'aria-label':'Leave a comment' }, make('div', { className:'soft', textContent:where(context) }), make('div', { className:'row kinds' }, ...kinds), words, problem,
    make('div', { className:'row' }, make('span', { className:'soft', textContent:`${SAVE_KEYS} saves, Esc cancels` }), make('span', { className:'gap' }), make('button', { type:'button', textContent:'Cancel', onclick:cancel }), make('button', { type:'button', className:'main', textContent:'Save', onclick:save })));
  box = { el, words, context, problem, kind:'question', saving:false }; pick(old?.kind || 'question'); root.append(el); showMark(context);
  const { x, y } = context.click, w = el.offsetWidth, h = el.offsetHeight, gap = 26;
  el.style.left = Math.max(8, x + gap + w < innerWidth - 8 ? x + gap : x - gap - w) + 'px'; el.style.top = Math.max(8, Math.min(y - 20, innerHeight - h - 8)) + 'px'; words.focus({ preventScroll:true });
}
function closeBox() { box?.el.remove(); box = null; }
function cancel() { closeBox(); hideMark(); }
async function save() {
  const b = box; if (!b || b.saving) return; const text = b.words.value.trim(); if (!text) { b.words.focus(); return; }
  b.saving = true;
  try { await send({ type:'comment', kind:b.kind, text, version:VERSION, context:b.context }); if (box === b) cancel(); }
  catch (e) { b.saving = false; b.problem.hidden = false; b.problem.textContent = `Not saved: ${e.message}. Your text is still here; is the dexplain server running?`; }
}

/* ---------- the drawer ---------- */
const tab = make('button', { type:'button', className:'tab', onclick:() => toggle() }), list = make('div', { className:'list' }), resolvedToo = make('button', { type:'button', onclick:() => { showResolved = !showResolved; draw(); } });
const drawer = make('div', { className:'drawer', hidden:true, role:'complementary', 'aria-label':'Comments on this page' }, make('div', { className:'row top' }, make('b', { textContent:'Comments' }), make('span', { className:'gap' }), resolvedToo, make('button', { type:'button', textContent:'Close', onclick:() => toggle(false) })), list);
const full = make('button', { type:'button', className:'full', title:'Present full screen (Esc leaves)', 'aria-label':'Present full screen', hidden:!document.fullscreenEnabled || !!document.getElementById('present'), onclick:() => { full.blur(); document.documentElement.requestFullscreen().catch(() => {}); } });      // for a page without the starter's own button
full.innerHTML = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 6V2h4M12 2h4v4M16 12v4h-4M6 16H2v-4"/></svg>';
root.append(full, tab, drawer);
const presenting = () => { for (const b of [tab, full]) b.classList.toggle('away', !!document.fullscreenElement); }; document.addEventListener('fullscreenchange', presenting); presenting();      // an audience need not see the buttons; right-click still comments
let comments = [], stamp = '', showResolved = false, chosen = null, offline = false; const drafts = {}, trouble = {};
function toggle(on = drawer.hidden) { drawer.hidden = !on; tab.hidden = on; if (!on) { hideMark(); drawer.classList.remove('left'); } draw(); }
function visit(c) {
  if (gone(c.context)) { chosen = c.id; trouble[c.id] = ''; hideMark(); draw(); return; }      // nowhere to go back to: a mark on some other step would be a lie
  chosen = c.id; const wrong = restore(c.context, true); trouble[c.id] = wrong; draw();
  requestAnimationFrame(() => requestAnimationFrame(() => {   // after the page has drawn itself again
    let [x, y] = spot(c.context); if (y < 0 || y > innerHeight) { find(c.context.selector)?.scrollIntoView({ block:'center', behavior:'instant' }); [x, y] = spot(c.context); }
    drawer.classList.toggle('left', x > innerWidth - drawer.offsetWidth - 24); showMark(c.context, c.kind, c.id);
  }));
}
const act = (id, event) => send(event).then(() => { trouble[id] = ''; }, e => { trouble[id] = `Not saved: ${e.message}`; }).then(draw);
const named = text => text.replace(/\{([^{}]+)\}/g, (all, s) => steps()?.includes(s) ? `step ${steps().indexOf(s) + 1}` : steps() && comments.some(c => stepOf(c.context) === s) ? `“${s}” (no longer in the page)` : all);      // {A step's name} in an agent's reply, as in a caption; other braces stay as typed
function item(c) {
  const shut = c.status === 'resolved', words = make('textarea', { rows:2, placeholder:'Reply', 'aria-label':'Reply', value:drafts[c.id] || '', id:'reply-' + c.id, oninput:() => drafts[c.id] = words.value });
  const reply = () => { const text = words.value.trim(); if (text) act(c.id, { type:'reply', comment:c.id, text }).then(() => { if (!trouble[c.id]) { delete drafts[c.id]; draw(); } }); };
  words.dexplainSave = reply;
  return make('div', { className:`item${c.id === chosen ? ' on' : ''}${shut ? ' done' : ''}`, tabIndex:0, 'data-id':c.id, onclick:e => { if (!e.target.closest('button, textarea') && !String(root.getSelection?.() || '')) visit(c); } },
    make('div', { className:'row' }, make('span', { className:'chip ' + c.status, textContent:c.status }), make('span', { className:'soft', textContent:c.kind }), make('span', { className:'gap' }), make('span', { className:'soft', textContent:new Date(c.time).toLocaleString([], { month:'short', day:'numeric', hour:'numeric', minute:'2-digit' }) })),
    make('div', { className:'words', textContent:c.text }), make('div', { className:'soft', textContent:where(c.context) }), c.version !== VERSION && make('div', { className:'soft', textContent:gone(c.context) ? `The step “${gone(c.context)}” is no longer in the page.` : 'The page has changed since this comment.' }),
    ...c.replies.map(r => make('div', { className:'said ' + r.author }, make('div', { className:'soft', textContent:r.author === 'agent' ? 'Agent' : 'You' }), make('div', { className:'words', textContent:r.author === 'agent' ? named(r.text) : r.text }))),
    trouble[c.id] && make('div', { className:'bad', textContent:trouble[c.id] }), c.id === chosen && words,
    make('div', { className:'row' }, c.id === chosen && make('button', { type:'button', className:'main', textContent:'Reply', onclick:reply }), make('span', { className:'gap' }), make('button', { type:'button', textContent:shut ? 'Reopen' : 'Resolve', onclick:() => act(c.id, { type:'status', comment:c.id, status:shut ? 'open' : 'resolved' }) })));
}
function draw() {
  const live = comments.filter(c => c.status !== 'resolved'), done = comments.length - live.length;
  tab.textContent = offline ? 'Comments are off: server stopped' : live.length ? `Comments ${live.length}` : 'Comments'; tab.classList.toggle('off', offline);
  resolvedToo.hidden = !done; resolvedToo.textContent = showResolved ? 'Hide resolved' : `Show resolved (${done})`;
  if (drawer.hidden) return;
  const at = root.activeElement, typing = at?.localName === 'textarea' && list.contains(at) && [at.id, at.selectionStart, at.selectionEnd], top = list.scrollTop, shown = (showResolved ? comments : live).slice().sort((a, b) => place(a) - place(b) || Date.parse(a.time) - Date.parse(b.time));      // the page's own order, then oldest first
  list.replaceChildren(...shown.map(item), ...shown.length ? [] : [make('p', { className:'soft', textContent:'Right-click anywhere on the page to leave a comment. Shift and right-click opens the browser’s own menu.' })]);
  list.scrollTop = top; if (typing) { const t = root.getElementById(typing[0]); t?.focus({ preventScroll:true }); t?.setSelectionRange(typing[1], typing[2]); }
}

/* ---------- mouse and keys ---------- */
const ours = e => e.composedPath().includes(host), rightish = e => !e.shiftKey && (e.button === 2 || MAC && e.ctrlKey && e.button === 0); let selectedBefore = null;
for (const name of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'auxclick']) window.addEventListener(name, e => {
  if (ours(e)) return;
  if (name === 'pointerdown') { if (!box && drawer.hidden === false) hideMark(); selectedBefore = rightish(e) ? { text:String(getSelection()), at:e.timeStamp } : null; }   // the browser may select a word by itself a moment later
  if (rightish(e)) e.stopImmediatePropagation();   // a page that drags on any button must not move under a right-click
}, true);
window.addEventListener('contextmenu', e => {
  if (ours(e)) { e.stopImmediatePropagation(); return; }
  if (e.shiftKey) return;
  e.preventDefault(); e.stopImmediatePropagation(); if (box?.saving) return;
  const el = e.target.nodeType === 1 ? e.target : document.documentElement, fresh = selectedBefore && e.timeStamp - selectedBefore.at < 5000;
  openBox(capture(el, e.clientX, e.clientY, fresh ? selectedBefore.text : String(getSelection())));
}, true);
for (const name of ['keydown', 'keyup', 'keypress']) window.addEventListener(name, e => {
  if (!ours(e)) { if (name === 'keydown' && !box && !e.metaKey && !e.ctrlKey) hideMark(); return; }
  const at = e.composedPath()[0], typing = at.localName === 'textarea' || box?.el.contains(at);
  if (!typing && !['Enter', ' ', 'Escape'].includes(e.key)) { if (name === 'keydown') hideMark(); return; }   // the drawer only keeps the keys that work its buttons, so arrows still turn the page
  if (name === 'keydown') {
    if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); if (box?.el.contains(at)) cancel(); else toggle(false); }
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); if (box?.el.contains(at)) save(); else at.dexplainSave?.(); }
    if (e.key === 'Enter' && at.classList.contains('item')) at.click();
  }
  e.stopImmediatePropagation();      // never reaches the page, whatever it listens for
}, true);
for (const name of ['click', 'dblclick', 'pointerdown', 'pointerup', 'pointermove', 'mousedown', 'mouseup', 'mousemove', 'wheel', 'input', 'change', 'focusin', 'focusout', 'copy', 'cut', 'paste']) root.addEventListener(name, e => e.stopPropagation());
window.addEventListener('scroll', placeMark, { capture:true, passive:true }); window.addEventListener('resize', placeMark);

/* ---------- keeping up with the files ---------- */
let waiting = null;                  // a view from before a reload that the page could not take back yet
async function refresh() {
  const d = await api(`poll?page=${encodeURIComponent(PAGE)}&stamp=${encodeURIComponent(stamp)}`);
  if (d.comments) {
    const shut = (all, id) => all.find(c => c.id === id)?.status === 'resolved';
    if (markedFor && !shut(comments, markedFor) && shut(d.comments, markedFor)) hideMark();      // just resolved, here or from the command line; one already resolved keeps its mark when visited
    comments = d.comments; stamp = d.stamp; draw();
  }
  return d;
}
function reload() {
  let state; try { state = plain(window.pageContext?.getState?.()); } catch { /* the old page may be broken; its view is lost, the reload is not */ }
  const view = state === undefined && waiting ? waiting : { state, scroll:scrollState(null) };
  sessionStorage.setItem(KEEP, JSON.stringify({ ...view, drawer:!drawer.hidden, left:drawer.classList.contains('left'), chosen, showResolved })); location.reload();
}
async function comeBack() {
  const kept = sessionStorage.getItem(KEEP); if (!kept) return; const v = JSON.parse(kept); sessionStorage.removeItem(KEEP);
  if (v.drawer) { chosen = v.chosen; showResolved = v.showResolved; toggle(true); drawer.classList.toggle('left', v.left); }
  for (let i = 0; v.state !== undefined && !window.pageContext?.setState && i < 30; i++) await new Promise(r => setTimeout(r, 100));   // a page may build itself late
  if (restore(v, false)) waiting = v;
}
async function watch() {
  if (!document.hidden) {
    const was = offline;
    try { const d = await refresh(); offline = false; if (d.version && d.version !== VERSION && !box && !Object.values(drafts).some(t => t.trim())) return reload(); } catch { offline = true; }   // never reload over half-written words
    if (was !== offline) draw();
  }
  setTimeout(watch, 1000);
}
const start = async () => { draw(); await comeBack(); watch(); };
if (document.readyState === 'complete') start(); else window.addEventListener('load', start);
})();
