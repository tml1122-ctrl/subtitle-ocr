"""views.py — 產生介面中的 HTML 片段（狀態列、檔案卡片、Demo 結果）。只負責顯示，不含互動邏輯。"""
from __future__ import annotations

import html

e = html.escape
STATE_LABEL = {"idle": "待命", "working": "處理中", "done": "完成", "error": "錯誤"}

TOPBAR = """
<nav class="topbar" aria-label="網站導覽">
  <a class="brand" href="./" aria-label="字幕工作檯首頁"><span class="logo" aria-hidden="true">字</span><b>字幕工作檯</b></a>
</nav>"""

FOOTER = """
<div class="site-footer" role="contentinfo">
  <span>影片字幕偵測與 OCR 在本機執行；使用 Gemini 翻譯時，字幕文字會傳送至 Google Gemini API。</span>
</div>"""

HEADER = """
<header class="scene" role="banner">
  <div class="scene-art">
    <svg viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="nsky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#f3f4f1"/><stop offset="1" stop-color="#dde6e8"/>
        </linearGradient>
        <g id="npine"><polygon points="0,0 15,34 -15,34"/><polygon points="0,16 20,54 -20,54"/>
          <polygon points="0,36 25,78 -25,78"/><rect x="-3" y="78" width="6" height="10"/></g>
      </defs>
      <rect width="1200" height="300" fill="url(#nsky)"/>
      <circle cx="840" cy="158" r="44" fill="#efd998"/>
      <path d="M0 196 L130 128 L235 176 L380 98 L520 184 L650 134 L790 190 L905 112 L1045 178 L1200 126 L1200 300 L0 300Z" fill="#c8d5da"/>
      <path d="M0 226 L170 164 L300 218 L470 156 L620 228 L800 170 L960 230 L1100 176 L1200 208 L1200 300 L0 300Z" fill="#a8bcc6"/>
      <rect y="232" width="1200" height="68" fill="#bccdd3"/>
      <g stroke="#f3f4f1" stroke-width="2" opacity=".7" stroke-linecap="round">
        <line x1="380" y1="248" x2="620" y2="248"/><line x1="470" y1="262" x2="760" y2="262"/>
        <line x1="300" y1="276" x2="540" y2="276"/><line x1="640" y1="282" x2="900" y2="282"/>
      </g>
      <path d="M0 250 Q140 226 300 262 L300 300 L0 300Z" fill="#2f4a46"/>
      <path d="M1200 244 Q1060 222 920 266 L920 300 L1200 300Z" fill="#2f4a46"/>
      <g fill="#2f4a46">
        <use href="#npine" transform="translate(52,150) scale(1.5)"/>
        <use href="#npine" transform="translate(138,186) scale(1.1)"/>
        <use href="#npine" transform="translate(222,214) scale(.8)"/>
        <use href="#npine" transform="translate(1146,142) scale(1.55)"/>
        <use href="#npine" transform="translate(1058,184) scale(1.1)"/>
        <use href="#npine" transform="translate(982,216) scale(.78)"/>
      </g>
    </svg>
    <div class="scene-tc">TC 00:00:00:00</div>
    <div class="scene-subs">
      <p class="line1">把字幕翻成你要的語言</p>
      <p class="line2">上傳 SRT 翻譯、擷取影片硬字幕</p>
    </div>
  </div>
</header>"""


def cue(title: str, hint: str = "") -> str:
    """區塊標題：做成一條字幕的樣子，是這個介面的視覺主題。"""
    tail = f'<span class="cue-hint">{e(hint)}</span>' if hint else ""
    return f'<div class="cue-row"><div class="cue"><span>{e(title)}</span></div>{tail}</div>'


def status(state: str, msg: str, demo: bool = False) -> str:
    tag = '<span class="demo-chip">Demo</span>' if demo else ""
    return (f'<div class="status s-{state}" role="status"><span class="dot"></span>'
            f'<b>{STATE_LABEL[state]}</b><span class="msg">{e(msg)}</span>{tag}</div>')


def empty(msg: str) -> str:
    return f'<div class="empty">{e(msg)}</div>'


def file_card(name: str, rows: list[tuple[str, str]]) -> str:
    cells = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in rows)
    return f'<div class="filecard"><div class="fname">{e(name)}</div><dl>{cells}</dl></div>'


def live_block(title: str, lines: list[str]) -> str:
    body = "".join(f"<li>{line}</li>" for line in lines)
    return f'<div class="result live"><h4>{e(title)}</h4><ul>{body}</ul></div>'


def demo_block(title: str, lines: list[str]) -> str:
    body = "".join(f"<li>{line}</li>" for line in lines)
    return (f'<div class="result demo"><div class="demo-ribbon">Demo 示意：以下不是 AI 處理結果</div>'
            f'<h4>{e(title)}</h4><ul>{body}</ul></div>')
