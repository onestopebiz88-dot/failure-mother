#!/usr/bin/env python3
"""insight/index.html → 공유 링크(claude.ai 아티팩트)용 페이지 artifact/index.html
아티팩트 화면 안에서는 막히는 것들을 바꿔 둠:
- <!doctype>/<html>/<head>/<body> 태그 제거 (게시할 때 자동으로 감쌈)
- 브라우저 저장(localStorage)은 막혀도 화면이 깨지지 않게 감쌈
- confirm()/alert() 창은 안 뜨므로: 확인 없이 진행 / 화면 위 알림으로
- 외부 라이브러리(esm.sh) 로딩이 막혀 'AI로 정제'는 안내 문구로 대신
먼저 python3 tools/build_insight.py 를 돌린 뒤 실행."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "insight", "index.html"), encoding="utf-8").read()

def rep(s, old, new, cnt=None):
    n = s.count(old)
    if n == 0 or (cnt is not None and n != cnt): raise SystemExit(f"못 찾음({n}): {old[:60]}")
    return s.replace(old, new)

s = re.sub(r"^\s*<!doctype html>\s*<html[^>]*>\s*<head>\s*", "", src, flags=re.I)
s = re.sub(r'<meta charset="utf-8" />\s*<meta name="viewport"[^>]*>\s*', "", s)
s = rep(s, "<title>실패는 성공의 어머니 — 프로젝트 인사이트</title>", "<title>실패는 성공의 어머니</title>", 1)
s = rep(s, "</style>\n</head>\n<body", "</style>\n<div", 1)
s = rep(s, "</script>\n</body>\n</html>", "</script>\n</div>", 1)
# body 대신 감싼 div에 클래스가 붙도록: 원래 <body class="viz-root"> → <div class="viz-root">, 배경은 body에도
s = rep(s, ".viz-root{color-scheme:light;", "body{background:#f6f6f4;color:#191919}\n.viz-root{min-height:100vh;color-scheme:light;", 1)
s = rep(s, "body{margin:0;background:var(--page);", ".viz-root{margin:0;background:var(--page);", 1)
s = rep(s, "position:sticky;top:0;z-index:10}", "position:sticky;top:env(safe-area-inset-top,0px);z-index:10}", 1)
# 브라우저 저장 감싸기
guard = ("const SAFE_LS={getItem(k){try{return localStorage.getItem(k)}catch(e){return null}},"
         "setItem(k,v){try{localStorage.setItem(k,v)}catch(e){}},removeItem(k){try{localStorage.removeItem(k)}catch(e){}}};\n"
         "const fmConfirm=()=>true;\n"
         "const fmAlert=m=>{const d=document.createElement('div');d.textContent=m;d.style.cssText='position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#191919;color:#fff;padding:10px 16px;border-radius:10px;z-index:99;max-width:90vw;font-size:13px';document.body.appendChild(d);setTimeout(()=>d.remove(),4000);};\n")
s = re.sub(r"(?<![\w.])localStorage\.(getItem|setItem|removeItem)", r"SAFE_LS.\1", s)
s = s.replace("try{ return SAFE_LS.", "try{ return SAFE_LS.")
s = re.sub(r"(?<![\w.])confirm\(", "fmConfirm(", s)
s = re.sub(r"(?<![\w.])alert\(", "fmAlert(", s)
s = rep(s, "const { default: Anthropic } = await import('https://esm.sh/@anthropic-ai/sdk');",
        "throw new Error('공유 링크에서는 AI 정제를 쓸 수 없어요. \"예시 정제 결과 넣기\"나 템플릿으로 해 보세요.'); const Anthropic=null;", 1)
s = rep(s, '<script>\nconst D=', "<script>\n" + guard + "const D=", 1)
out = os.path.join(ROOT, "artifact"); os.makedirs(out, exist_ok=True)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(s)
print(f"→ artifact/index.html ({len(s)//1024}KB)")
