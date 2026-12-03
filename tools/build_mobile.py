#!/usr/bin/env python3
"""휴대폰으로 보는 한 장 요약 → 모바일_요약.html
프로젝트 목록·결과·원인·공통 문제는 build_insight.py 와 같은 데이터에서 매번 다시 계산한다."""
import os, sys, json, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_insight as B

ROOT = B.ROOT
OUT = os.path.join(ROOT, "모바일_요약.html")
e = html.escape

GROUP = [("오래 붙잡을 것이 부족함", ["콘텐츠 소진", "장기 목표 부족", "출시 후 콘텐츠 소진"]),
         ("마케팅 소재에 기대는 구조", ["마케팅 소재 확장 한계", "마케팅 소재 피로(CPI 상승)", "확장 시 효율 하락"]),
         ("돈 버는 구조가 약함", ["인앱 수익 약함", "수익화 동선 약함", "게임 속 광고 피로"]),
         ("첫인상에서 놓침", ["마케팅 소재-게임 불일치", "첫 재미 지연", "조작·난이도"]),
         ("아이디어 자체의 반응이 약함", ["테마 매력 약함", "유사작 과다"])]
group_of = lambda c: next((g for g, cs in GROUP if c in cs), "그 밖")

def load():
    ps = []
    for c in B.REAL:
        src = os.path.join(ROOT, "samples", c["refined"])
        if os.path.isdir(src):
            p = B.real(c); p["_raw_n"] = len([f for f in os.listdir(os.path.join(ROOT, "samples", c["raw"])) if f.endswith(".txt")]); ps.append(p)
    return ps

def main():
    ps = load()
    stopped = [p for p in ps if not p["ongoing"]]; going = [p for p in ps if p["ongoing"]]
    groups = {}
    for p in stopped:
        for c in p["causes"]:
            g = group_of(c); groups.setdefault(g, [])
            nm = p["name"].replace("Project ", "")
            if nm not in groups[g]: groups[g].append(nm)
    rank = sorted(groups.items(), key=lambda x: -len(x[1]))
    meetings = sum(len(p["meetings"]) for p in ps)
    top = rank[0] if rank else ("-", [])

    def card(p):
        res = p["stopName"] if p["ongoing"] else f'{p["stopName"]}에서 멈춤'
        bad = not p["ongoing"]
        causes = "".join(f'<span class="tag">{e(c)}</span>' for c in p["causes"]) or '<span class="muted">결과 대기</span>'
        kinds = {}
        for m in p["meetings"]: kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
        return f'''<div class="pc"><div class="ph"><b>{e(p["name"].replace("Project ", ""))}</b><span class="badge {"r" if bad else "g"}">{e(res)}</span></div>
<div class="muted">{e(p["genre"])} · 회의 {len(p["meetings"])}번 · {e(p["meetings"][0]["date"] if p["meetings"] else "")} ~ {e(p["meetings"][-1]["date"][5:] if p["meetings"] else "")} · {" · ".join(f"{k} {v}" for k, v in kinds.items())}</div>
<div class="tags">{causes}</div></div>'''

    body = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>실패는 성공의 어머니 — 모바일 요약</title>
<style>
:root{{--ink:#1c2733;--sub:#5b6777;--line:#e3e8ee;--acc:#e8742a;--blue:#2f6fde;--bg:#f4f6f9}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Pretendard","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif;font-size:15px;line-height:1.6;word-break:keep-all}}
.hero{{background:linear-gradient(135deg,#0f2233,#1d3a55);color:#fff;padding:22px 18px 26px}}.hero .k{{font-size:11.5px;letter-spacing:.5px;color:#9db3c9;font-family:ui-monospace,Menlo,monospace}}
.hero h1{{font-size:23px;line-height:1.35;margin:8px 0 10px}}.hero h1 em{{font-style:normal;color:#ff9a4d}}.hero p{{color:#d5dfea;font-size:14px;margin:0}}
main{{max-width:720px;margin:0 auto;padding:0 12px 40px}}
.kp{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:-14px 0 6px}}.kp div{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px}}.kp b{{display:block;font-size:24px;font-family:ui-monospace,Menlo,monospace}}.kp span{{font-size:12px;color:var(--sub)}}
h2{{font-size:18px;margin:26px 0 8px}}h2 small{{display:block;font-size:12px;color:#5b4fcf;font-family:ui-monospace,Menlo,monospace}}
.box{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:10px}}
.call{{background:#e8f1fb;border-left:4px solid var(--blue);border-radius:6px;padding:12px 14px;margin:8px 0}}
.warn{{background:#fff4ea;border-left:4px solid var(--acc);border-radius:6px;padding:12px 14px;margin:8px 0}}
.pc{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:8px}}.ph{{display:flex;justify-content:space-between;gap:8px;align-items:center}}.ph b{{font-size:16px}}
.badge{{font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px;white-space:nowrap}}.badge.r{{background:#fde7e7;color:#a32525}}.badge.g{{background:#fff3cd;color:#7a5b00}}
.tags{{margin-top:6px}}.tag{{display:inline-block;font-size:12px;background:#fde9dc;color:#b4531a;border-radius:4px;padding:1px 7px;margin:0 4px 4px 0}}
.muted{{color:var(--sub);font-size:12.5px}}.bar{{height:10px;background:var(--line);border-radius:5px;margin:4px 0 2px}}.bar i{{display:block;height:10px;background:var(--acc);border-radius:5px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}td,th{{border-bottom:1px solid var(--line);padding:7px 4px;text-align:left;vertical-align:top}}th{{color:var(--sub);font-weight:600}}
ol,ul{{padding-left:20px;margin:6px 0}}td,li,.muted,.call,.warn{{overflow-wrap:anywhere}}table{{table-layout:fixed}}td:first-child,th:first-child{{width:42%}}li{{margin:3px 0}}a{{color:var(--blue)}}
.flow{{display:grid;grid-template-columns:1fr;gap:6px}}.flow div{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 12px}}.flow b{{color:var(--acc);margin-right:6px}}
</style></head><body>
<div class="hero"><div class="k">실패는 성공의 어머니 · 모바일 요약 · 2026-12-01</div>
<h1>회의록을 넣으면 <em>프로젝트마다 무엇이 잘못됐는지</em>, 여러 프로젝트의 <em>공통 문제</em>를 보여 주는 도구</h1>
<p>슈퍼센트 AI Product Builder 과제 · 마감 2026-12-08 23:59 · 화면의 회의록은 모두 과제용 가상 기록 (슈퍼센트 내부 자료 아님)</p></div>
<main>
<div class="kp"><div><b>{len(ps)}</b><span>프로젝트 (멈춤 {len(stopped)} · 진행 중 {len(going)})</span></div><div><b>{meetings}</b><span>회의록 (정리 안 된 원문)</span></div></div>

<h2><small>01</small>무엇을 하는 도구인가</h2>
<div class="flow"><div><b>①</b>정리 안 된 회의 기록(슬랙 복사·녹음 받아쓰기·메모)을 넣는다</div><div><b>②</b>AI가 정해진 포맷으로 정제 → PD가 확인</div><div><b>③</b>규칙으로 결정·숫자·약속·열린 질문을 뽑는다 (AI 판단 아님)</div><div><b>④</b>프로젝트별 리포트: 무엇이 잘못됐나 + 근거 회의 문장</div><div><b>⑤</b>공통 문제: 여러 프로젝트가 같은 이유로 멈췄나</div></div>
<div class="call">목표는 같은 실수를 반복하지 않게 하는 것. 새 시도를 막으려는 게 아님.</div>

<h2><small>02</small>공통 문제 — {e(top[0])} {len(top[1])}개</h2>
<div class="box">{"".join(f'<div style="margin-bottom:8px"><b>{e(g)}</b> <span class="muted">{len(ns)}개 프로젝트</span><div class="bar"><i style="width:{len(ns)/max(1,len(stopped))*100:.0f}%"></i></div><div class="muted">{e(", ".join(ns))}</div></div>' for g, ns in rank)}</div>
<div class="call">멈춘 {len(stopped)}개 중 {len(top[1])}개가 <b>{e(top[0])}</b>으로 끝났어요. 결과를 정해 두지 않은 회의록인데도 겹친 결과예요. 대부분 소프트런칭에서 물량을 늘리자 CPI가 오르고 새 소재가 버티지 못한 경우예요.</div>

<h2><small>03</small>프로젝트 {len(ps)}개</h2>
{"".join(card(p) for p in stopped + going)}
<div class="muted">결과·원인은 다른 AI가 각 프로젝트의 마지막 두 회의만 보고 고름 · 회의록은 도구를 모르는 PD 역할이 결과를 모른 채 씀</div>

<h2><small>04</small>시험해 보니 (정직하게)</h2>
<table><tr><th>시험</th><th>결과</th></tr>
<tr><td>회의록 정제</td><td>79+34개 모두 형식 오류 0건</td></tr>
<tr><td>공통 원인 찾기</td><td><b>버팀</b> — 멈춘 프로젝트 대부분이 같은 계열 원인</td></tr>
<tr><td>원인 근거 문장 자동으로 고르기 (고칠 때 본 데이터)</td><td>9건 중 8건</td></tr>
<tr><td>같은 규칙을 <b>새 회의록</b>에 (규칙 고정)</td><td><b>9건 중 1~4건</b> — 과적합</td></tr>
<tr><td>아이디어 단계에서 실패를 미리 맞히기</td><td>거의 안 됨 (대부분 그 단계에 가서야 이야기됨)</td></tr></table>
<div class="warn">그래서 도구는 "자동으로 원인을 판정"하지 않고, <b>근거 후보를 보여 주고 PD가 고르는 방식</b>이어야 해요. 단어 규칙은 데이터에 맞추면 좋아 보이지만 새 회의록에서 무너진다는 걸 직접 확인했어요.</div>

<h2><small>05</small>판정 기준 (어디서 가져왔나)</h2>
<div class="box"><ul>
<li><b>위험 조건 11개</b>: 회의에서 정한 값이 정해 둔 선을 넘으면 (예: 장기 목표 보류, 콘텐츠 7일 미만, 인앱 상점 없음, CPI 30% 상승) — Gong 딜 경고 방식. 기준 숫자는 가정</li>
<li><b>키워드</b>: 게임 회의 용어 목록에 있는 말만 셈 — Gong 트래커, 도메인 용어 사전</li>
<li><b>공통 문제 순서</b>: 걸린 수 · 원인이 된 수 · 늦게 발견된 수 — FMEA 위험 우선순위를 개수로</li>
<li><b>원인 분류</b>: 게임 포스트모템 연구(Washburn 2016, Politowski 2020)</li></ul></div>

<h2><small>06</small>마감까지 남은 일</h2>
<div class="box"><ol><li>과제 문서 PDF (문제 정의 · 해결 방법/User Flow · 사용 AI 도구 · 프로토타이핑 계획·방법 · AI 코딩 지시)</li><li>AI 코딩 지시(프롬프트) 정리</li><li>데모 영상/GIF 1~2분</li><li>프로토타입 링크 (개인 GitHub Pages)</li><li>(선택) 근거 후보 3개 + PD 확인 방식으로 바꾸기</li></ol></div>

<h2><small>07</small>파일</h2>
<div class="box"><ul><li><a href="insight/index.html">프로그램 열기</a> (휴대폰에서도 볼 수 있게 맞춤)</li><li>시험 결과: samples/회의록_블라인드/블라인드시험_결과.md</li><li>집에서 이어하기: 집에서_이어하기.md</li></ul></div>
</main></body></html>'''
    open(OUT, "w", encoding="utf-8").write(body)
    print("→", OUT, f"(프로젝트 {len(ps)}개, 회의 {meetings}개)")

if __name__ == "__main__":
    main()
