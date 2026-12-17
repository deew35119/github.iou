"""도서관 쉬운챗 — python -m streamlit run app_streamlit.py"""
import base64
import json
import re
import time
from html import escape
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from backend import find_question, load_faq
from mock_ai import FALLBACK_ANSWERS, ask_library_ai

ROOT = Path(__file__).resolve().parent
TOPICS = ("extend", "membership", "return", "borrow_limit", "reserve", "wish_book", "facility")
MODES = ("default", "easy", "large")
LANGS = {"ko": "한국어", "en": "English", "vi": "Tiếng Việt"}
DELAY = 0.55


# Reuse only the web app's translation data and inline vector artwork.
# Never execute the web app's JavaScript in the Streamlit document.
def svg_image(match):
    # Streamlit sanitizes inline SVG. Keep the original vectors in an image URL.
    svg = match[0].replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    kind = "reader" if 'class="reader"' in svg else "mark"
    svg = svg.replace("currentColor", "#2F5D50" if "20 24" in svg else "#1F2320")
    encoded = base64.b64encode(svg.encode()).decode()
    return f'<img class="{kind}" alt="" src="data:image/svg+xml;base64,{encoded}">'


def web_assets():
    source = (ROOT / "app.js").read_text(encoding="utf-8-sig")
    translations, _ = json.JSONDecoder().raw_decode(source.split("const UI_TEXT =", 1)[1].lstrip())
    page = (ROOT / "index.html").read_text(encoding="utf-8-sig")
    banner = page.split("<header>", 1)[1].split("</header>", 1)[0]
    nav = page.split('<nav id="jump-nav"', 1)[1].split("</nav>", 1)[0]
    bookmark = page.split('<h2 id="answer-label">', 1)[1].split("</svg>", 1)[0] + "</svg>"
    svg = re.compile(r"<svg\b.*?</svg>", re.S)
    return translations, svg.sub(svg_image, banner), '<nav id="jump-nav"' + nav + "</nav>", svg.sub(svg_image, bookmark)


UI_TEXT, BANNER, NAV, BOOKMARK = web_assets()
ITEMS = [row for row in load_faq() if row["id"] in TOPICS]
QUESTIONS = {row["id"]: row["question"] for row in ITEMS}
state = st.session_state
for key, value in {
    "lang": "ko", "mode": "default", "last_question": "", "last_matched_id": None,
    "answer_state": "empty", "pending": None, "focus_target": "", "revision": 0,
}.items():
    state.setdefault(key, value)

ui = UI_TEXT[state.lang]
title = f'{ui["name"]} {ui["brand"]}'
st.set_page_config(page_title=title, layout="centered", initial_sidebar_state="collapsed")


def focus(target):
    state.focus_target = target
    state.revision += 1


def clear():
    state.update(last_question="", last_matched_id=None, answer_state="empty",
                 pending=None, question="")
    focus("question")


def ask(topic=None):
    if state.pending is not None:
        return
    question = QUESTIONS[topic] if topic else state.question.strip()
    if not question:
        state.update(last_question="", last_matched_id=None, answer_state="invalid")
        focus("question")
        return
    state.pending = (question, time.monotonic() + DELAY)
    focus("answer")


def finish():
    # Callbacks can interrupt the delay. A rerun waits only for the remaining time.
    question, deadline = state.pending
    time.sleep(max(0, deadline - time.monotonic()))
    match = find_question(ITEMS, question)
    state.update(last_question=question, last_matched_id=match["id"] if match else None,
                 answer_state="answered" if match else "fallback", pending=None)
    st.rerun()


def select(key, value):
    state[key] = value


def response():
    if state.pending:
        return ui["loading"]
    if state.answer_state == "invalid":
        return ui["empty"][state.mode]
    if state.answer_state == "empty":
        return ui["idle"]
    if state.answer_state == "fallback":
        return FALLBACK_ANSWERS[state.lang][state.mode]
    return ask_library_ai(state.last_question, mode=state.mode, language=state.lang)


CSS = """
@import url('https://cdn.jsdelivr.net/gh/sun-typeface/SUIT@2/fonts/variable/woff2/SUIT-Variable.css');
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap');
:root {
  --paper:#FAF8F3; --ink:#1F2320; --green:#2F5D50; --gray:#5B615C;
  --rule:#E5E1D8; --track:#F1EEE7;
  --app-font: FONT_STACK; --reading: READ_SIZE; --leading: LEADING;
}
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"], footer, #MainMenu {display:none!important}
.stApp, [data-testid="stMain"] {background:var(--paper); color:var(--ink)}
[data-testid="stMainBlockContainer"] {
  position:relative;max-width:712px; padding:0 16px 24px; font-family:var(--app-font);
  font-size:var(--reading); line-height:var(--leading); font-variant-numeric:tabular-nums;
  font-kerning:normal; overflow-wrap:anywhere;
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {gap:0}
[data-testid="stMainBlockContainer"] :is(p,button,input,summary) {
  font-family:var(--app-font); font-size:var(--reading); line-height:var(--leading);
  font-variant-numeric:tabular-nums; letter-spacing:0; color:inherit;
}
[data-testid="stMainBlockContainer"] p {margin:0}
.lib-banner {
  display:grid; grid-template-columns:1fr min(44.41%,302px);
  grid-template-rows:60% 40%; min-height:118px; align-items:end;
  border-bottom:1px solid var(--rule); font-family:var(--app-font);
}
.lib-banner .reader {grid-area:1/2/3/3;width:100%;display:block}
.lib-banner h1 {
  display:flex; align-items:center; gap:.35em; grid-area:1/1;
  font:500 clamp(23px,4.8vw,TITLE_SIZE)/1.4 var(--app-font);
  color:var(--ink); letter-spacing:-.02em; margin:0; padding:0;
}
.lib-banner h1 b {font-weight:700}
.lib-banner h1 .mark {width:1em;height:1em;flex:none}
.lib-banner h1::before,.lib-banner p::before {
  content:"";background:var(--green);width:2px;height:1em;flex:none
}
.lib-banner p::before {width:6px;height:6px;border-radius:50%}
[data-testid="stMainBlockContainer"] .lib-banner p {
  display:flex;align-items:center;gap:9px;grid-area:2/1;align-self:start;
  margin-top:6px;font:400 14px/1.65 var(--app-font);color:var(--gray);letter-spacing:.02em;
}
.lib-heading {font:bold 1.05em/1.6 var(--app-font); margin:24px 0 8px; color:var(--ink)}
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] {
  display:flex;flex-direction:row;flex-wrap:nowrap;gap:8px;align-items:stretch
}
[data-testid="stMainBlockContainer"] [data-testid="stColumn"] {
  flex:1 1 0!important; min-width:0!important; width:auto!important;
}
[data-testid="stMainBlockContainer"] button {
  min-width:0;min-height:46px;padding:8px 12px;box-shadow:none;
  border:1px solid var(--rule);border-radius:10px;color:var(--green);
  background:#fffefa;font-weight:600;white-space:normal;
}
[data-testid="stMainBlockContainer"] button :is(p,[data-testid="stMarkdownContainer"]) {
  font-weight:inherit; overflow-wrap:anywhere; white-space:normal; text-overflow:clip
}
[data-testid="stMainBlockContainer"] button:hover {background:#e9efe6;color:var(--ink)}
[data-testid="stMainBlockContainer"] button:focus-visible {outline:2px solid var(--green)}
.st-key-controls, .st-key-languages {
  background:var(--track);border-radius:16px;padding:4px;
}
:is(.st-key-controls,.st-key-languages) [data-testid="stHorizontalBlock"] {gap:4px!important}
[data-testid="stMainBlockContainer"] :is(.st-key-controls,.st-key-languages) button {
  padding:8px 2px;border:0;border-radius:8px;color:var(--gray);background:transparent;font-weight:500
}
[data-testid="stMainBlockContainer"] :is(.st-key-controls,.st-key-languages) button[kind="primary"] {
  background:white;color:var(--ink);font-weight:600
}
.st-key-language_ko * {font-family:'SUIT Variable',sans-serif!important}
:is(.st-key-language_en,.st-key-language_vi) * {font-family:'Be Vietnam Pro',sans-serif!important}
.st-key-faq button {justify-content:flex-start;text-align:left}
.st-key-faq button::after {
  content:"";margin-left:auto;flex:none;width:.42em;height:.42em;
  border:solid currentColor;border-width:1.5px 1.5px 0 0;transform:rotate(45deg)
}
.st-key-faq [data-testid="stExpander"] details {border:none;background:transparent}
.st-key-faq summary {padding:8px 0;color:var(--green);background:transparent}
.st-key-faq [data-testid="stExpanderDetails"] {padding:0}
.st-key-faq [data-testid="stExpanderDetails"] [data-testid="stHorizontalBlock"] {margin-bottom:8px}
.st-key-ask [data-testid="stForm"] {
  background:#fffefa;border:1px solid var(--rule);border-radius:16px;padding:6px
}
.st-key-ask [data-testid="stHorizontalBlock"] {align-items:center!important}
[data-testid="stMainBlockContainer"] .st-key-ask [data-testid="stColumn"]:last-child {flex:0 0 auto!important}
.st-key-ask [data-testid="stTextInputRootElement"] {
  background:transparent;border:0;box-shadow:none;min-height:46px;height:auto
}
.st-key-ask input, .st-key-ask input::placeholder {
  font:400 var(--reading)/var(--leading) var(--app-font)!important;
  color:var(--ink);letter-spacing:0;min-width:0;
}
.st-key-ask input::placeholder {opacity:.65}
.st-key-ask [data-testid="InputInstructions"] {display:none}
[data-testid="stMainBlockContainer"] .st-key-ask button {
  background:var(--green);color:white;border:0;padding:8px 16px;
}
.st-key-ask [data-testid="stForm"]:focus-within {border-color:var(--green)}
.st-key-answer {
  margin:24px 0 36px; padding:24px; background:#edf2e9; border-radius:16px; color:var(--ink)
}
.st-key-answerbar [data-testid="stHorizontalBlock"] {align-items:center!important}
[data-testid="stMainBlockContainer"] .st-key-answerbar [data-testid="stColumn"]:last-child {flex:0 0 auto!important}
.lib-label {display:flex;align-items:center;gap:8px;color:var(--green);font:700 1.05em/1.6 var(--app-font);min-height:32px}
.lib-label .mark {flex:none;width:20px;height:24px}
.lib-body {margin-top:8px;white-space:pre-line;line-height:var(--leading);font:inherit}
.lib-body strong {display:block;margin-bottom:8px}
[data-testid="stMainBlockContainer"] .lib-body p {line-height:var(--leading)}
[data-testid="stMainBlockContainer"] .st-key-answer button {
  padding:0 4px;min-height:32px;background:transparent;color:var(--green);
  border:none;font-size:var(--reading);font-weight:500;text-decoration:underline;text-underline-offset:3px
}
[data-testid="stMainBlockContainer"] .st-key-answerbar button {
  font-size:CLEAR_SIZE;font-weight:400;white-space:nowrap;color:var(--gray);text-decoration:none
}
[data-testid="stMainBlockContainer"] .st-key-answerbar button:hover {color:var(--ink);text-decoration:underline}
[data-testid="stMainBlockContainer"] .st-key-answerbar button p {font-size:inherit}
.st-key-retry {margin-top:8px}
.lib-footer {border-top:1px solid var(--rule);padding-top:24px}
@media(max-width:540px) {
  .lib-banner {grid-template-columns:1fr 35%;min-height:104px;grid-template-rows:auto auto;padding-top:16px}
  .lib-banner h1 {font-size:clamp(19px,5vw,26px)}
  [data-testid="stMainBlockContainer"] .lib-banner p {padding-bottom:16px}
  .st-key-answer {padding:16px}
  .st-key-faq [data-testid="stHorizontalBlock"] {flex-direction:column!important}
  .st-key-faq [data-testid="stColumn"] {flex:auto!important;width:100%!important}
  [data-testid="stMainBlockContainer"] .st-key-ask button {padding-inline:8px}
}
"""

EASY_CSS = """
.st-key-answer {background:#FFFBF2;border:1px solid #F2D8B3;border-radius:20px;
                color:#2E261F;padding:clamp(20px,5vw,32px)}
[data-testid="stMainBlockContainer"] .lib-body p {font-size:17px;line-height:1.8}
.lib-body p+p {margin-top:11px}
[data-testid="stMainBlockContainer"] .st-key-answerbar button {color:#6E5D4E}
"""

NAV_CSS = """
#jump-nav {
  position:fixed;top:0;left:0;z-index:10000;box-sizing:border-box;
  display:flex;flex-direction:column;gap:6px;padding:12px 10px;
  width:164px;max-height:calc(100dvh - 24px);overflow-y:auto;
  background:#F2EFE7;border:0;border-radius:14px;
  color:#3D433E;font:500 14px/1.5 var(--app-font);
}
#jump-nav a {display:flex;align-items:center;gap:6px;position:relative;
  text-decoration:none;color:inherit;border-radius:7px;padding:5px 4px 5px 9px;
  min-height:42px;box-sizing:border-box;flex:none}
#jump-nav svg {width:14px;height:14px;flex:none;fill:none;stroke:currentColor;
  stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
#jump-nav a[aria-current] {background:#E3ECE8;color:var(--ink);font-weight:700}
#jump-nav a[aria-current]::before {content:"";position:absolute;left:0;top:9px;bottom:9px;
  width:3px;background:var(--green);border-radius:2px}
#jump-nav #grip {display:grid;place-items:center;min-height:32px;cursor:grab;
  background:transparent;touch-action:none;color:var(--gray);padding:0;border:0;user-select:none}
#jump-nav #grip svg {width:18px;stroke-width:3;pointer-events:none}
#jump-nav #grip:hover,#jump-nav #grip:focus-visible {color:var(--green)}
#jump-nav #grip:active {cursor:grabbing}
#jump-nav :focus-visible {outline:2px solid var(--green);outline-offset:-2px}
@media(max-width:899px) {
  #jump-nav {width:48px;padding:10px 4px}
  #jump-nav a {padding:0;justify-content:center}
  #jump-nav span {position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}
  [data-testid="stMainBlockContainer"] {width:calc(100% - 64px)!important;left:32px;padding-inline:8px}
}
@media(min-width:900px) and (max-width:1080px) {
  [data-testid="stMainBlockContainer"] {left:clamp(0px,calc(528px - 50%),88px)}
}
"""

# Mount in the parent once. Replace listeners on each Streamlit rerun so a
# language change never leaves an outdated navigation handler or a second rail.
NAV_SCRIPT = r"""
<script>
(() => {
  const config = CONFIG_VALUE;
  const win = window.parent, doc = win.document;
  const store = 'lib-easy-chat.sidebar.v1';
  const template = doc.createElement('template');
  template.innerHTML = config.nav;
  const rail = template.content.firstElementChild;
  const prior = doc.getElementById('jump-nav');
  const active = prior?.querySelector('[aria-current]')?.hash;
  const lastRevision = prior?.dataset.revision;
  const previous = prior?.dataset.coords;
  prior?.remove();
  rail.dataset.revision = config.revision;
  doc.body.append(rail);
  doc.documentElement.lang = config.lang;
  const grip = rail.querySelector('#grip');
  const links = [...rail.querySelectorAll('a')];
  const targets = ['.st-key-ask', '.st-key-faq', '.st-key-answer', '.st-key-languages'];
  const content = doc.querySelector('[data-testid="stMainBlockContainer"]');
  const scroller = doc.querySelector('[data-testid="stMain"]');
  const reduced = win.matchMedia('(prefers-reduced-motion: reduce)');
  const mark = i => links.forEach((a,k) => {
    if (k === i) a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
  });
  rail.setAttribute('aria-label', config.label);
  grip.title = config.grip;
  grip.setAttribute('aria-label', config.grip);
  function jump(i, focus=true) {
    const section = doc.querySelector(targets[i]);
    if (!section) return;
    mark(i);
    if (focus) section.querySelector('input,button')?.focus({preventScroll:true});
    section.scrollIntoView({behavior:reduced.matches?'instant':'smooth',block:'center'});
  }
  links.forEach((a,i)=>{
    a.title = a.querySelector('span').textContent = config.items[i];
    a.onclick = event => {event.preventDefault(); jump(i)};
  });
  mark(Math.max(0,links.findIndex(a=>a.hash===active)));
  let saved = null, drag = null;
  try {
    const p = JSON.parse(previous || win.localStorage.getItem(store));
    if (Number.isFinite(p?.x) && Number.isFinite(p?.y)) saved=p;
  } catch {}
  function save(p) {
    saved=p;
    rail.dataset.coords=JSON.stringify(p);
    try {
      if(p) win.localStorage.setItem(store,JSON.stringify(p));
      else win.localStorage.removeItem(store);
    } catch {}
  }
  function place(p=saved) {
    const w=rail.offsetWidth,h=rail.offsetHeight;
    const x=Math.max(12,Math.min(p?.x ?? (content.getBoundingClientRect().left-w-8),
                                doc.documentElement.clientWidth-w-12));
    const y=Math.max(12,Math.min(p?.y ?? (win.innerHeight-h)/2,win.innerHeight-h-12));
    rail.style.transform='translate3d('+x+'px,'+y+'px,0)';
    return {x,y};
  }
  grip.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0)return;
    const box=rail.getBoundingClientRect();
    grip.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,left:box.left,top:box.top};
  };
  function move(e){
    if(drag?.id!==e.pointerId)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!drag.point&&Math.hypot(dx,dy)<6)return;
    drag.point=place({x:drag.left+dx,y:drag.top+dy});
  }
  grip.onpointermove=move;
  grip.onpointerup=e=>{
    if(drag?.id!==e.pointerId)return;
    move(e);
    if(drag.point)save(drag.point);
    drag=null;
    grip.releasePointerCapture(e.pointerId);
  };
  grip.onpointercancel=grip.onlostpointercapture=()=>{drag=null;place()};
  grip.ondblclick=()=>{save(null);place()};
  grip.onkeydown=e=>{
    if(e.key==='Enter'){e.preventDefault();grip.ondblclick();return}
    const delta={ArrowUp:[0,-20],ArrowDown:[0,20],ArrowLeft:[-20,0],ArrowRight:[20,0]}[e.key];
    if(!delta)return;
    e.preventDefault();
    const b=rail.getBoundingClientRect();
    save(place({x:b.x+delta[0],y:b.y+delta[1]}));
  };
  const fit=()=>{if(!drag)place()};
  const resize=new ResizeObserver(fit);
  resize.observe(rail);
  resize.observe(content);
  win.addEventListener('resize',fit);
  const track=()=>{
    const sections=targets.map(s=>doc.querySelector(s));
    if(sections.some(s=>!s))return;
    const y=win.innerHeight*.33;
    const distances=sections.map(s=>Math.abs(s.getBoundingClientRect().top-y));
    mark(scroller.scrollTop>0 && scroller.scrollTop+scroller.clientHeight>=scroller.scrollHeight-1
      ? 3 : distances.indexOf(Math.min(...distances)));
  };
  scroller?.addEventListener('scroll',track,{passive:true});
  const field=doc.querySelector('.st-key-ask input');
  function onEdit(){
    const error=doc.querySelector('.lib-body[data-state="invalid"]');
    if(error&&field.value.trim())error.textContent=config.idle;
  }
  field?.addEventListener('input',onEdit);
  window.addEventListener('pagehide',()=>{
    resize.disconnect();
    win.removeEventListener('resize',fit);
    scroller?.removeEventListener('scroll',track);
    field?.removeEventListener('input',onEdit);
  });
  place();
  if(config.focus && lastRevision!==String(config.revision)){
    if(config.focus==='question') jump(0);
    else jump(2,false);
  }
})();
</script>
"""


def floating_navigation():
    config = dict(nav=NAV, label=ui["navLabel"], grip=ui["grip"], items=ui["navItems"],
                  lang=state.lang, focus=state.focus_target, revision=state.revision, idle=ui["idle"],
                  mode=state.mode, waiting=bool(state.pending))
    payload = json.dumps(config, ensure_ascii=False).replace("<", r"\u003c")
    components.html(NAV_SCRIPT.replace("CONFIG_VALUE", payload), height=0, scrolling=False)


def heading(text):
    st.html(f'<div class="lib-heading">{escape(text)}</div>')


def switches(key, setting, labels):
    with st.container(key=key):
        for col, (value, label) in zip(st.columns(len(labels)), labels.items()):
            prefix = "language" if setting == "lang" else "mode"
            col.button(label, key=f"{prefix}_{value}", width="stretch",
                       type="primary" if state[setting] == value else "secondary",
                       on_click=select, args=(setting, value))


def question_buttons(topics, prefix="faq"):
    for col, topic in zip(st.columns(len(topics)), topics):
        col.button(ui["topics"][topic], key=f"{prefix}_{topic}", width="stretch",
                   disabled=bool(state.pending), on_click=ask, args=(topic,))


def answer_card():
    shown = not state.pending and state.answer_state in ("answered", "fallback")
    easy = state.mode == "easy"
    with st.container(key="answer"):
        with st.container(key="answerbar"):
            label, action = st.columns([3, 1])
            text = ui["easyLabel"] if easy else ui["answer"]
            label.html(f'<div class="lib-label">{BOOKMARK if easy else ""}{escape(text)}</div>')
            if shown:
                action.button(ui["clear"], key="clear_chat", on_click=clear)
        message = response()
        paragraphs = re.split(r"(?<=[.!?])\s+", message) if easy else [message]
        body = "".join(f"<p>{escape(p)}</p>" for p in paragraphs)
        if shown and state.last_matched_id:
            body = f'<strong>{escape(ui["topics"][state.last_matched_id])}</strong>' + body
        phase = "loading" if state.pending else state.answer_state
        st.html(f'<div class="lib-body" data-state="{phase}" role="status" aria-live="polite">{body}</div>')
        if shown and state.answer_state == "fallback":
            with st.container(key="retry"):
                question_buttons(TOPICS[:3], "retry")


large = state.mode == "large"
stack = "'SUIT Variable','SUIT','Be Vietnam Pro',sans-serif" if state.lang == "ko" else "'Be Vietnam Pro','SUIT Variable',sans-serif"
style = (CSS.replace("FONT_STACK", stack).replace("READ_SIZE", "21.6px" if large else "16px")
         .replace("LEADING", "1.8" if large else "1.65").replace("TITLE_SIZE", "36px" if large else "33px")
         .replace("CLEAR_SIZE", "18.9px" if large else "14px"))
st.html("<style>" + style + (EASY_CSS if state.mode == "easy" else "") + NAV_CSS + "</style>")
banner = re.sub(r'(data-label="(\w+)">)[^<]+', lambda m: m[1] + escape(ui[m[2]]), BANNER)
st.html(f'<div class="lib-banner">{banner}</div>')
heading(ui["view"])
switches("controls", "mode", {m: ui[m] for m in MODES})
with st.container(key="faq"):
    heading(ui["frequent"])
    question_buttons(TOPICS[:3])
    with st.expander(ui["more"], key="more_topics"):
        question_buttons(TOPICS[3:5])
        question_buttons(TOPICS[5:])
with st.container(key="ask"):
    heading(ui["ask"])
    with st.form("library_question", border=False):
        field, send = st.columns([5, 1])
        field.text_input(ui["ask"], key="question", placeholder=ui["placeholder"], label_visibility="collapsed")
        send.form_submit_button(ui["send"], on_click=ask, disabled=bool(state.pending))
answer_card()
st.html('<div class="lib-footer"></div>')
switches("languages", "lang", LANGS)
floating_navigation()
if state.pending:
    finish()

