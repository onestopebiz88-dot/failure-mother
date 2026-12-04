#!/usr/bin/env python3
"""여러 프로젝트(성공·실패) 분석 화면 데이터 생성 → insight/index.html
- 블라인드 시험 프로젝트: 도구를 모르는 사람이 쓴 회의록 원문 → 포맷 정제 → 변환 (samples/회의록_블라인드)
- 나머지 프로젝트: 과제용 가상 데이터. 같은 데이터 구조(회의·태그·결정 문장·12칸·지표)로 생성
- 위험/해결 신호는 AI 판단이 아니라 규칙: 결정이 위험 조건(C1~C8)에 해당하는 값을 정하면 '위험', 조건을 벗어나게 바꾸면 '해결'
"""
import json, os, random, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 실제 프로젝트 = 정제되지 않은 회의록(원문) → AI가 포맷으로 정제 → 변환 프로그램이 읽은 데이터
import glob as _glob
RULES = os.path.join(ROOT, "samples", "00_포맷규칙.md")
REAL = [
        # ── 블라인드 시험: 도구·규칙·결과를 모르는 AI가 쓴 평범한 회의록, 원인은 다른 AI가 마지막 두 회의만 보고 고름 (samples/회의록_블라인드/결과라벨_마지막회의만보고.json)
        dict(id="B1", blind=True, name="Project Cable Mess", genre="퍼즐", core="멀티탭 케이블 풀기", start="2026-02", raw="회의록_블라인드/B1_원문", refined="회의록_블라인드/B1_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["확장 시 효율 하락", "마케팅 소재 확장 한계"], weeks=21, ua=0),
        dict(id="B2", blind=True, name="Project Wall Kick Ninja", genre="액션", core="벽차기 무한 등반", start="2026-04", raw="회의록_블라인드/B2_원문", refined="회의록_블라인드/B2_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["확장 시 효율 하락", "마케팅 소재 확장 한계"], weeks=22, ua=0),
        dict(id="B3", blind=True, name="Project Bubble Laundry", genre="타이쿤", core="빨래방 세탁 동선", start="2026-06", raw="회의록_블라인드/B3_원문", refined="회의록_블라인드/B3_AI정제",
             stop=3, stopName="수익성", ongoing=False, causes=["수익화 동선 약함", "마케팅 소재 확장 한계"], weeks=14, ua=0),
        dict(id="B4", blind=True, name="Project Merge Mercenary", genre="하이브리드 RPG", core="무기 머지 + 자동 전투", start="2025-10", raw="회의록_블라인드/B4_원문", refined="회의록_블라인드/B4_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["확장 시 효율 하락"], weeks=55, ua=0),
        dict(id="B5", blind=True, name="Project Stretchy Dash", genre="러너·레이싱", core="몸이 늘어나는 젤리 러너", start="2026-01", raw="회의록_블라인드/B5_원문", refined="회의록_블라인드/B5_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["마케팅 소재 확장 한계", "확장 시 효율 하락"], weeks=31, ua=0),
        dict(id="B6", blind=True, name="Project Honeyfarm Idle", genre="방치형", core="양봉 + 여왕벌 교체", start="2026-03", raw="회의록_블라인드/B6_원문", refined="회의록_블라인드/B6_AI정제",
             stop=4, stopName="진행 중 · 소프트런칭 (보류)", ongoing=True, causes=[], weeks=38, ua=0),
        dict(id="B7", blind=True, name="Project Foam Car Wash", genre="타이쿤", core="거품 손세차 + 지점 확장", start="2026-09", raw="회의록_블라인드/B7_원문", refined="회의록_블라인드/B7_AI정제",
             stop=4, stopName="진행 중 · 소프트런칭", ongoing=True, causes=[], weeks=13, ua=4310),
        dict(id="B8", blind=True, name="Project Hanger Sort", genre="퍼즐", core="옷걸이 색 정렬", start="2026-10", raw="회의록_블라인드/B8_원문", refined="회의록_블라인드/B8_AI정제",
             stop=2, stopName="진행 중 · 테스트", ongoing=True, causes=[], weeks=8, ua=0),
        # ── 검증 세트: 아래 규칙을 얼린 뒤에 쓴 회의록 (채점 결과는 블라인드시험_결과.md 3차)
        dict(id="B9", blind=True, name="Project Fish Gazing", genre="하이브리드 캐주얼", core="탭 낚시 + 도감·어항 꾸미기", start="2025-12", raw="회의록_블라인드/B9_원문", refined="회의록_블라인드/B9_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["마케팅 소재-게임 불일치", "마케팅 소재 확장 한계", "인앱 수익 약함"], weeks=50, ua=0),
        dict(id="B10", blind=True, name="Project Crumble Tower", genre="물리 퍼즐·파괴", core="쇠공으로 탑 부수기", start="2026-02", raw="회의록_블라인드/B10_원문", refined="회의록_블라인드/B10_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["마케팅 소재 피로(CPI 상승)", "마케팅 소재 확장 한계", "인앱 수익 약함"], weeks=41, ua=0),
        dict(id="B11", blind=True, name="Project Grow Hero", genre="액션", core="적을 잡을수록 커지는 용사", start="2025-11", raw="회의록_블라인드/B11_원문", refined="회의록_블라인드/B11_AI정제",
             stop=4, stopName="확장성", ongoing=False, causes=["인앱 수익 약함", "마케팅 소재 피로(CPI 상승)", "장기 목표 부족"], weeks=55, ua=0),

        # ── 홀드아웃 세트: 앱 화면(패턴)을 만든 뒤 별도 작성자 18명이 쓴 기록. 결과는 또 다른 라벨러가 마지막 두 기록만 보고 고름 (회의록_블라인드/라벨.json)
        dict(id="B12", blind=True, name="Project Tide Ferry", genre="퍼즐", core="차를 페리에 태우는 jam 퍼즐 + 물때", start="2026-03", raw="회의록_블라인드/B12_원문", refined="회의록_블라인드/B12_AI정제",
             stop=2, stopName="지속성 (보류)", ongoing=False, causes=["장기 목표 부족", "마케팅 소재 확장 한계"], weeks=13, ua=0, holdout=True),
        dict(id="B13", blind=True, name="Project Purr Tray", genre="퍼즐", core="고양이 손님 디저트 트레이 정렬", start="2026-05", raw="회의록_블라인드/B13_원문", refined="회의록_블라인드/B13_AI정제",
             stop=4, stopName="확장성 (보류)", ongoing=False, causes=["확장 시 효율 하락", "마케팅 소재 확장 한계"], weeks=29, ua=0, holdout=True),
        dict(id="B14", blind=True, name="Project Hot Spring Inn Idle", genre="타이쿤", core="전작 메커닉 + 온천 여관 테마", start="2026-02", raw="회의록_블라인드/B14_원문", refined="회의록_블라인드/B14_AI정제",
             stop=4, stopName="확장성 (보류)", ongoing=False, causes=["장기 목표 부족", "마케팅 소재 확장 한계"], weeks=41, ua=0, holdout=True),
        dict(id="B15", blind=True, name="Project Merge Knight", genre="하이브리드 RPG", core="자동전투 + 가방 장비 머지", start="2025-11", raw="회의록_블라인드/B15_원문", refined="회의록_블라인드/B15_AI정제",
             stop=4, stopName="진행 중 · 확장성", ongoing=True, causes=["확장 시 효율 하락", "인앱 수익 약함"], weeks=24, ua=0, holdout=True),
        dict(id="B16", blind=True, name="Project Fold & Stack", genre="퍼즐", core="빨래 개서 색 서랍에 트리플 매치", start="2026-06", raw="회의록_블라인드/B16_원문", refined="회의록_블라인드/B16_AI정제",
             stop=3, stopName="진행 중 · 수익성", ongoing=True, causes=["수익화 동선 약함", "마케팅 소재 피로(CPI 상승)"], weeks=24, ua=0, holdout=True),
        dict(id="B17", blind=True, name="Project Leash Tangle", genre="퍼즐", core="꼬인 강아지 목줄 풀기", start="2026-01", raw="회의록_블라인드/B17_원문", refined="회의록_블라인드/B17_AI정제",
             stop=2, stopName="지속성 (보류)", ongoing=False, causes=["마케팅 소재 확장 한계", "장기 목표 부족"], weeks=19, ua=0, holdout=True),
        dict(id="B18", blind=True, name="Project Mosaic Mend", genre="퍼즐", core="트리플 타일 매치로 스테인드글라스 복원", start="2026-04", raw="회의록_블라인드/B18_원문", refined="회의록_블라인드/B18_AI정제",
             stop=4, stopName="진행 중 · 확장성", ongoing=True, causes=["마케팅 소재 피로(CPI 상승)", "확장 시 효율 하락", "인앱 수익 약함"], weeks=34, ua=0, holdout=True),
        dict(id="B19", blind=True, name="Project Trunk Pack", genre="퍼즐", core="트렁크 짐 넣기 블록 배치", start="2026-07", raw="회의록_블라인드/B19_원문", refined="회의록_블라인드/B19_AI정제",
             stop=2, stopName="진행 중 · 지속성", ongoing=True, causes=["장기 목표 부족", "마케팅 소재-게임 불일치"], weeks=21, ua=0, holdout=True),
        dict(id="B20", blind=True, name="Project Parcel Stack", genre="퍼즐", core="컨베이어 택배 색 정렬", start="2026-08", raw="회의록_블라인드/B20_원문", refined="회의록_블라인드/B20_AI정제",
             stop=1, stopName="첫인상", ongoing=False, causes=["조작·난이도", "장기 목표 부족"], weeks=9, ua=0, holdout=True),
        dict(id="B21", blind=True, name="Project Knit Unravel", genre="퍼즐", core="엉킨 털실을 풀어 색별 슬롯에 모으기", start="2025-12", raw="회의록_블라인드/B21_원문", refined="회의록_블라인드/B21_AI정제",
             stop=2, stopName="지속성 (보류)", ongoing=False, causes=["장기 목표 부족", "조작·난이도"], weeks=13, ua=0, holdout=True),
        dict(id="B22", blind=True, name="Project Shelf Tidy", genre="퍼즐", core="자사 정렬 퍼즐 리스킨 책장 정리 + 꾸미기", start="2026-05", raw="회의록_블라인드/B22_원문", refined="회의록_블라인드/B22_AI정제",
             stop=4, stopName="진행 중 · 확장성", ongoing=True, causes=["수익화 동선 약함", "인앱 수익 약함"], weeks=30, ua=0, holdout=True),
        dict(id="B23", blind=True, name="Project Mochi Match", genre="퍼즐", core="IP 캐릭터 트리플 타일 매치 + 스티커 앨범", start="2026-03", raw="회의록_블라인드/B23_원문", refined="회의록_블라인드/B23_AI정제",
             stop=4, stopName="확장성 (보류)", ongoing=False, causes=["출시 후 콘텐츠 소진", "기타"], weeks=39, ua=0, holdout=True),
        dict(id="B24", blind=True, name="Project Merge Raid(가칭)", genre="머지+로그라이트", core="오토 전투 중 3x3 보드에서 장비 머지", start="2025-09", raw="회의록_블라인드/B24_원문", refined="회의록_블라인드/B24_AI정제",
             stop=2, stopName="지속성 (보류)", ongoing=False, causes=["마케팅 소재 확장 한계", "장기 목표 부족"], weeks=21, ua=0, holdout=True),
        dict(id="B25", blind=True, name="Project Spin Cycle Sort", genre="퍼즐", core="옷 색 분류 + 세탁기 슬롯 잠김", start="2026-02", raw="회의록_블라인드/B25_원문", refined="회의록_블라인드/B25_AI정제",
             stop=2, stopName="지속성 (보류)", ongoing=False, causes=["마케팅 소재 피로(CPI 상승)", "게임 속 광고 피로", "장기 목표 부족"], weeks=16, ua=0, holdout=True),
        dict(id="B26", blind=True, name="Project Kiln Tiles", genre="퍼즐", core="도자기 트리플 타일 매치 + 가마 연출", start="2026-06", raw="회의록_블라인드/B26_원문", refined="회의록_블라인드/B26_AI정제",
             stop=3, stopName="진행 중 · 수익성", ongoing=True, causes=["마케팅 소재 피로(CPI 상승)", "장기 목표 부족"], weeks=25, ua=0, holdout=True),
        dict(id="B27", blind=True, name="Project Dock Jam", genre="퍼즐", core="물높이가 바뀌는 항구 보트 탈출", start="2026-04", raw="회의록_블라인드/B27_원문", refined="회의록_블라인드/B27_AI정제",
             stop=4, stopName="확장성 (보류)", ongoing=False, causes=["확장 시 효율 하락", "마케팅 소재 피로(CPI 상승)"], weeks=33, ua=0, holdout=True),
        dict(id="B28", blind=True, name="Project Swirl Master", genre="하이퍼캐주얼", core="숏폼 밈 소스 소용돌이 그리기", start="2026-09", raw="회의록_블라인드/B28_원문", refined="회의록_블라인드/B28_AI정제",
             stop=1, stopName="첫인상", ongoing=False, causes=["마케팅 소재 피로(CPI 상승)", "기타"], weeks=4, ua=0, holdout=True),
        dict(id="B29", blind=True, name="Project Leash Tangle Reboot", genre="퍼즐", core="꼬인 강아지 산책줄 풀기 + 꾸미기·데일리 메타 (리부트)", start="2026-07", raw="회의록_블라인드/B29_원문", refined="회의록_블라인드/B29_AI정제",
             stop=2, stopName="진행 중 · 지속성", ongoing=True, causes=["인앱 수익 약함", "마케팅 소재 피로(CPI 상승)"], weeks=22, ua=0, holdout=True),
]
def load_real(cfg):
    src = os.path.join(ROOT, "samples", cfg["refined"])
    env = dict(os.environ, FMT_SRC=src, FMT_OUT=os.path.join(src, "_데이터"), FMT_RULES=RULES)
    run = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "parse_format.py")], check=True, capture_output=True, text=True, env=env)
    pd = [l.replace("[PD 확인 필요] ", "") for l in run.stdout.splitlines() if l.startswith("[PD 확인 필요]")]
    data = json.load(open(os.path.join(src, "_데이터", "meetings.json"), encoding="utf-8"))
    raws = sorted(_glob.glob(os.path.join(ROOT, "samples", cfg["raw"], "*.txt")))
    raw = {int(os.path.basename(f)[:2]): open(f, encoding="utf-8").read() for f in raws}
    refined = {int(os.path.basename(f)[:2]): open(f, encoding="utf-8").read() for f in sorted(_glob.glob(os.path.join(src, "[0-9][0-9].md")))}
    files = {int(os.path.basename(f)[:2]): f"samples/{cfg['raw']}/{os.path.basename(f)}" for f in raws}
    return data, pd, raw, refined, files

STAGES = ["시장성", "첫인상", "지속성", "수익성", "확장성"]
PHASE_OF = {"아이디어": "출시 전", "기획": "출시 전", "개발": "출시 전", "테스트": "출시 전", "소프트런칭": "출시", "출시": "출시", "라이브": "출시 후"}
def phases(stages):
    """단계 → 시기. 종료는 직전 시기를 따름"""
    out, last = [], "출시 전"
    for st in stages: last = PHASE_OF.get(st, last); out.append(last)
    return out
import re as _re0
def fnum(v):
    m = _re0.search(r"-?\d+(?:\.\d+)?", str(v).replace(",", "")) if v not in (None, "?") else None
    return float(m.group()) if m else None
COND = {  # 위험 조건 (화면의 '위험 신호' 판정 규칙)
    "C1": ("마케팅 소재 핵심 장면이 첫 판에 없음", "F4", lambda v: v not in (None, "첫 판", "?")),
    "C2": ("콘텐츠가 7일 안에 바닥남", "F6", lambda v: fnum(v) is not None and fnum(v) < 7),
    "C3": ("장기 목표가 없거나 보류", "F7", lambda v: v in ("없음", "보류")),
    "C4": ("장기 목표에 보상이 없음", "F7", lambda v: v == "있음(보상 없음)"),
    "C5": ("게임 속 전면광고가 많음", "F8", lambda v: fnum(v) is not None and fnum(v) >= 4),
    "C6": ("실패하면 게임 속 광고를 봐야 함", "F9", lambda v: v == "예"),
    "C7": ("첫 재미가 늦음", "F5", lambda v: fnum(v) is not None and fnum(v) > 90),
    "C8": ("초반 조작이 정밀함", "F12", lambda v: v == "정밀"),
    "C10": ("인앱 상점 없이 게임 속 광고로만 수익", "F11", lambda v: v == "없음"),
    "C9": ("위너 마케팅 소재가 1개 이하", None, lambda v: False),          # 숫자 '위너 소재 수'로 판정
    "C11": ("CPI가 처음보다 30% 넘게 오름", None, lambda v: False),        # 프로젝트 대표 CPI 흐름으로 판정
}
def metric_signals(meetings):
    """숫자로 판정하는 마케팅 위험: 위너 소재 수 ≤ 1 (C9), CPI가 처음 값의 1.3배 이상 (C11)"""
    out, cpi_s, win_risk = [], {}, False
    for m in meetings:
        base = dict(meeting=m["no"], date=m["date"], kind="관찰", tags=m["tags"])
        wins = [n["value"] for n in m["numbers"] if n["metric"] == "위너 소재 수" and n["value"] is not None]
        if wins:
            w = max(wins)
            if w <= 1: out.append(dict(base, text=f"위너 소재 수 = {w:g}개 (1개 이하)", stags=["#마케팅소재"], signal="위험", conds=["C9"])); win_risk = True
            elif win_risk: out.append(dict(base, text=f"위너 소재 수 = {w:g}개 (2개 이상으로 회복)", stags=["#마케팅소재"], signal="해결", conds=["C9"])); win_risk = False
        # CPI 흐름: 프로젝트 대표 값 + 국가·시장별 값(컨셉·소재 대상은 제외)을 따로 추적
        for n in m["numbers"]:
            if n["metric"] != "CPI" or n["value"] is None: continue
            key = n["target"] or ""
            if key.startswith(("컨셉", "소재")): continue
            st = cpi_s.setdefault(key, {"c0": None, "risk": False}); cpi = n["value"]; lab = f" [{key}]" if key else ""
            if st["c0"] is None: st["c0"] = cpi
            elif cpi >= st["c0"] * 1.3 and not st["risk"]:
                out.append(dict(base, text=f"CPI{lab} = ${cpi:g} (처음 ${st['c0']:g}보다 {round((cpi / st['c0'] - 1) * 100)}% 오름)", stags=["#마케팅소재", "#수익성"], signal="위험", conds=["C11"])); st["risk"] = True
            elif st["risk"] and cpi < st["c0"] * 1.2:
                out.append(dict(base, text=f"CPI{lab} = ${cpi:g} (처음 ${st['c0']:g} 수준으로 회복)", stags=["#마케팅소재", "#수익성"], signal="해결", conds=["C11"])); st["risk"] = False
    return out
SLOTN = {"F1": "장르", "F2": "핵심 메커닉", "F3": "마케팅 소재 핵심 장면", "F4": "그 장면 첫 등장", "F5": "첫 재미(초)", "F6": "콘텐츠 소진(일)", "F7": "장기 목표", "F8": "세션당 전면광고", "F9": "실패 시 광고", "F10": "보상형 광고 수", "F11": "인앱 상점", "F12": "초반 조작"}
SLOT_TAG = {"F4": "#마케팅장면", "F6": "#콘텐츠분량", "F7": "#장기목표", "F8": "#게임속광고", "F9": "#게임속광고", "F5": "#핵심기능", "F12": "#핵심기능", "F10": "#보상형광고", "F11": "#매출"}
CAUSE_NAME = {"ad_mismatch": "마케팅 소재-게임 불일치", "slow_hook": "첫 재미 지연", "control": "조작·난이도", "content_out": "콘텐츠 소진",
              "no_meta": "장기 목표 부족", "ad_fatigue": "게임 속 광고 피로", "theme": "테마 매력 약함", "saturated": "유사작 과다",
              "creative_limit": "마케팅 소재 확장 한계", "weak_monet": "수익화 동선 약함", "scale_other": "확장 시 효율 하락", "other": "기타",
              "iap_weak": "인앱 수익 약함", "creative_fatigue": "마케팅 소재 피로(CPI 상승)", "live_content": "출시 후 콘텐츠 소진"}

TOPIC = [  # 문장 단위 주제 규칙 (Fireflies Topic Tracker처럼 키워드로 셈)
    ("#장기목표", r"도감|장기 목표|장기목표|컬렉션|스킨 수집|수집 요소|시즌|할 게 없|할 게 뭐"), ("#마케팅장면", r"(광고|마케팅 소재|홍보) ?(메인 |핵심 )?(장면|컷)|광고에서 본|마케팅 소재에서 본|글레이즈 클로즈업|광고는 글레이즈|마케팅 소재는 글레이즈|마케팅 소재에 (쓸|나온)"),
    ("#게임속광고", r"전면|광고 직후|광고 보고 이어"), ("#마케팅소재", r"소재|위너"), ("#리텐션", r"D1(?!\d)|D7|D30|리텐"), ("#수익성", r"LTV|ROAS|수익성|회수"),
    ("#핵심기능", r"꾸미기|핵심 기능|해금|조작|첫 서빙"), ("#콘텐츠분량", r"콘텐츠|컨텐츠|매장|성장 속도|성장 곡선"), ("#성능", r"프레임|크래시율|크래시 ?(발생|비율|줄)|튕김|저사양|파티클|fps"),
    ("#일정", r"일정|지연|주 밀"), ("#멈춤기준", r"멈춤|접는|접기|접자|접을|접음|접긴|중단"), ("#재사용자산", r"공용 모듈|라이브러리"), ("#컨셉테스트", r"컨셉|가짜 (마케팅 소재|광고)"),
    ("#아이디어", r"후보|아이디어|선정|개발 아이디어"), ("#PSL게이트", r"통과|게이트|기준 미달|단계 목표"), ("#보상형광고", r"보상형|리워드"),
    ("#매출", r"ARPDAU|eCPM|결제율|인앱|상점|매출|스타터팩"), ("#출시", r"소프트런칭|소프트 런칭|글로벌 출시|출시 일정|UA 확장"), ("#라이브운영", r"업데이트|라이브(?!러리)|유지 모드|시즌 ?\d ?(출시|업데이트|도감|콘텐츠)|라이브 이벤트")]
import re as _re
def topics(text, fallback):
    t = [tag for tag, pat in TOPIC if _re.search(pat, text)]
    return t or fallback[:1]

ENUMS = {"F4": ["첫 판", "2단계 이후", "3단계 이후", "5단계 이후", "10단계 이후", "하루 뒤 이후"], "F7": ["없음", "보류", "있음(보상 없음)", "있음(보상 있음)"],
         "F9": ["예", "아니오"], "F11": ["없음", "있음"], "F12": ["쉬움", "보통", "정밀"]}
def canon(slot, v):
    """띄어쓰기만 다른 값은 사전 값으로 맞춤. 사전 밖 값은 None(=확인 필요)"""
    if v in (None, "?") or slot not in ENUMS: return v
    for e in ENUMS[slot]:
        if e.replace(" ", "") == str(v).replace(" ", ""): return e
    return alias(slot, v)
ALIASED = []
def alias(slot, v):
    """사전 밖 값 → 가장 가까운 사전 값 추정 (PD 확인 목록에 남김). 못 찾으면 None"""
    t = str(v).replace(" ", "")
    if slot == "F7":
        if "보상없음" in t: hit = "있음(보상 없음)"
        elif "보상있음" in t: hit = "있음(보상 있음)"
        elif t.startswith("없음"): hit = "없음"
        elif t.startswith("보류"): hit = "보류"
        else: hit = None
    else:
        hit = next((e for e in sorted(ENUMS[slot], key=len, reverse=True) if t.startswith(e.replace(" ", ""))), None)
    if hit and (slot, v) not in [(a, b) for a, b, _ in ALIASED]: ALIASED.append((slot, v, hit))
    return hit

def signal(slot, value, prev):
    """결정이 설정한 값 → 위험/해결/중립. 사전 밖 값은 판정하지 않음(확인 필요)"""
    if value == "?": return "확인 필요", []
    if value not in (None, "?") and slot in ENUMS and canon(slot, value) is None: return "확인 필요", []
    value, prev = canon(slot, value), canon(slot, prev)
    hits = [cid for cid, (_, s, t) in COND.items() if s == slot and t(value)]
    if hits: return "위험", hits
    was = [cid for cid, (_, s, t) in COND.items() if s == slot and prev is not None and t(prev)]
    if was: return "해결", was
    return "중립", []

# ── 1. 실제 프로젝트 (정제되지 않은 회의록에서 변환) ──
def kind_of(raw):
    return "슬랙 복사" if ("슬랙" in raw[:60] or raw.lstrip().startswith("#")) else "녹음 받아쓰기" if "받아쓰기" in raw[:40] else "메모"
def real(cfg):
    D, pd, RAW, REFINED, FILES = load_real(cfg)
    ms, sents, state, known = [], [], {}, {}
    for m in D["meetings"]:
        ms.append(dict(no=m["no"], date=m["date"], stage=m["stage"], title=m["title"], tags=m["tags"], raw=RAW.get(m["no"], ""), refined=REFINED.get(m["no"], ""),
                       file=FILES.get(m["no"], ""), kind=kind_of(RAW.get(m["no"], "")), rawLen=len(RAW.get(m["no"], "")),
                       data=dict(decisions=m["decisions"], slots=m["slots"], numbers=m["numbers"], rules=m["rules"], questions=m["questions"]),
                       counts=dict(결정=len(m["decisions"]), 숫자=len(m["numbers"]), 약속=len(m["rules"]), 질문=len(m["questions"]), 칸=len(m["slots"])),
                       pd=[x for x in pd if x.startswith(f"#{m['no']:02d}")]))
        for d in m["decisions"]:
            sl = [x for x in m["slots"] if x["source"] == d["id"]]
            sig, conds = "중립", []
            for x in sl:
                prev = known.get(x["slot"]); v = x["value"] if not x["pending"] else "?"
                g, c = signal(x["slot"], v, prev)
                if g != "중립" and not (sig == "위험" and g != "위험"): sig, conds = g, c
                state[x["slot"]] = canon(x["slot"], v) or v
                if v != "?" and canon(x["slot"], v) is not None: known[x["slot"]] = canon(x["slot"], v)
            txt = f"{d['id']} [{d['status']}] {d['text']}" + (f" · 이유: {d['why']}" if d["why"] else "")
            for x in sl:
                v0 = x["value"]
                if v0 and x["slot"] in ENUMS and v0 not in ENUMS[x["slot"]] and canon(x["slot"], v0): txt += f" · [PD 확인: {x['slot']} '{v0}' → '{canon(x['slot'], v0)}'로 추정]"
            st = sorted(set(topics(d["text"] + " " + d["why"], m["tags"]) + [SLOT_TAG[x["slot"]] for x in sl if x["slot"] in SLOT_TAG]))
            sents.append(dict(meeting=m["no"], date=m["date"], kind="결정", text=txt, tags=m["tags"], stags=st, signal=sig, conds=conds))
        for x in [y for y in m["slots"] if y["source"] == "메모" or y["source"].startswith("숫자")]:
            v = x["value"] if not x["pending"] else "?"; g, c = signal(x["slot"], v, known.get(x["slot"]))
            state[x["slot"]] = canon(x["slot"], v) or v
            if v != "?" and canon(x["slot"], v) is not None: known[x["slot"]] = canon(x["slot"], v)
            if g != "중립": sents.append(dict(meeting=m["no"], date=m["date"], kind="관찰", text=f"{x['slot']} {SLOTN.get(x['slot'], '')} = {v}", tags=m["tags"], stags=[SLOT_TAG.get(x["slot"], m["tags"][0])], signal=g, conds=c))
        for q in m["questions"]:
            st = sorted(set(topics(q["text"], m["tags"]) + ([SLOT_TAG[q["slot"]]] if q.get("slot") in SLOT_TAG else [])))
            sents.append(dict(meeting=m["no"], date=m["date"], kind="질문", text=q["text"], tags=m["tags"], stags=st, signal="확인 중", conds=[]))
    sents += metric_signals(D["meetings"])
    sents.sort(key=lambda x: x["meeting"])
    ph = dict(zip([m["no"] for m in D["meetings"]], phases([m["stage"] for m in D["meetings"]])))
    for x in ms: x["phase"] = ph[x["no"]]
    for x in sents: x["phase"] = ph[x["meeting"]]
    nums = {}
    for m in D["meetings"]:
        for n in m["numbers"]:
            if not n["target"] and n["value"] is not None: nums[n["metric"]] = n["value"]
    flags = sorted({c for x in sents for c in x["conds"] if x["signal"] == "위험"})
    allnums = [dict(meeting=m["no"], date=m["date"], metric=n["metric"], target=n["target"], value=n["value"]) for m in D["meetings"] for n in m["numbers"] if n["value"] is not None]
    return dict(id=cfg["id"], name=cfg["name"], genre=cfg["genre"], core=cfg["core"], real=True, start=cfg["start"], stop=cfg["stop"], stopName=cfg["stopName"],
                ongoing=cfg["ongoing"], causes=cfg["causes"], flags=flags, ruleChecks=D["rule_checks"],
                metrics=dict(CPI=nums.get("CPI"), IPM=nums.get("IPM"), D1=nums.get("D1"), D7=nums.get("D7"), 플레이타임=nums.get("플레이타임"), LTV=nums.get("예상 LTV"), ARPDAU=nums.get("ARPDAU"), ROAS7=nums.get("ROAS D7"), ROAS30=nums.get("ROAS D30")),
                live=cfg.get("live"), pick=cfg.get("pick"), blind=cfg.get("blind", False), holdout=cfg.get("holdout", False), slots=state, meetings=ms, sentences=sents, weeks=cfg["weeks"], ua=cfg["ua"], pdCheck=pd, numbers=allnums)

# ── 2. 가상 프로젝트 ──
NAMES = ["Ice Cream Truck", "Laundry Chain", "Space Garden", "Slime Merge", "Cat Cafe", "Glass Break", "Arrow Hero", "Toy Factory", "Tiny Farm",
         "Sushi Bar", "Mini Mart", "Drift King", "Rope Rescue", "Knight Merge", "Bakery", "Idle Mine", "Zombie Escape", "Word Spark", "Tower Guard",
         "Burger Tower", "Toy Shop", "Car Crusher", "Island Life", "Color Fill", "Gas Station", "Dino Park", "Hotel Rush", "Ninja Slice", "Deep Sea",
         "Coffee Cart", "Snow Rider", "Jelly Sort", "Robot Arena", "Flower Shop", "Domino Fall", "Pizza Truck"]
CORE = {"타이쿤": ["토핑 꾸미기", "매장 인테리어", "손님 리액션", "메뉴 조합", "캐릭터 수집"], "물리 퍼즐·파괴": ["파편 물리", "연쇄 붕괴", "조준 궤적"],
        "액션": ["흡수 성장", "합체 진화", "무기 조합"], "방치형": ["자동 생산 라인", "탐험 원정"], "하이브리드 RPG": ["스킬 빌드", "펫 조합", "장비 합성"]}
TPL = {
    "#마케팅장면": {"위험": ["마케팅 소재 메인 장면은 {when}에 처음 나옴 · 이유: 일정", "마케팅 소재 컷 1~3이 게임에선 {when}"],
                 "해결": ["마케팅 소재 장면을 첫 판에서 바로 보이게 변경", "튜토리얼에 마케팅 소재 핵심 장면 배치"], "중립": ["마케팅 소재 메인 장면을 {scene}로 확정"]},
    "#장기목표": {"위험": ["장기 목표는 다음 빌드로 보류 · 이유: 일정", "가게 다 키운 뒤 할 게 없다는 피드백", "도감은 넣지만 보상은 제외"],
                 "해결": ["{meta} 추가, 완성 보상 연결", "시즌 메뉴 수집 + 보상 확정"], "중립": ["장기 목표 후보 3안 검토"]},
    "#콘텐츠분량": {"위험": ["AI 플레이어 기준 콘텐츠 {days}일 분량", "마지막 콘텐츠 도달이 예상보다 빠름"],
                  "해결": ["매장·지역 추가로 콘텐츠 {days}일로 연장"], "중립": ["성장 곡선 수치 1차 정리"]},
    "#게임속광고": {"위험": ["전면광고 세션당 약 {ads}회로 시작", "실패하면 광고 보고 이어하기"],
                "해결": ["광고 직후 이탈 확인 후 전면광고 완화"], "중립": ["보상형 광고 배치 확정"]},
    "#핵심기능": {"위험": ["{core}은(는) 3단계 이후 해금", "초반 조작이 정밀해서 첫 판 실패율 높음"],
                "해결": ["{core}을(를) 첫 판에서 경험하게 변경"], "중립": ["{core} 시안 사내 반응 1위"]},
    "#마케팅소재": {"위험": ["위너 소재 1개, 후속 소재 반응 약함"], "해결": ["위너 소재 3종 확보"], "중립": ["소재 3종 테스트 집행"]},
    "#리텐션": {"위험": ["D7 {d7}%로 기준 미달"], "해결": ["D7 {d7}%로 기준 통과"], "중립": ["D1 {d1}% 확인"]},
    "#수익성": {"위험": ["예상 LTV ${ltv} < CPI ${cpi}"], "해결": ["예상 LTV ${ltv} ≥ CPI ${cpi}"], "중립": ["ROAS 예측 모델 입력 설정"]},
    "#성능": {"위험": ["저사양 기기 프레임 저하"], "해결": ["저사양 최적화 완료"], "중립": ["QA 크래시율 확인"]},
    "#일정": {"위험": ["일정 우선으로 범위 축소"], "해결": [], "중립": ["게이트 일정 확정"]},
    "#컨셉테스트": {"위험": [], "해결": [], "중립": ["가짜 마케팅 소재로 컨셉 반응 확인", "판단 기준을 결과 전에 합의"]},
    "#아이디어": {"위험": [], "해결": [], "중립": ["후보 아이디어 선정"]},
    "#PSL게이트": {"위험": ["{stage} 단계 기준 미달"], "해결": ["{stage} 단계 통과"], "중립": ["PSL 단계별 목표 지표 확정"]},
    "#멈춤기준": {"위험": ["멈춤 기준 해당 → 멈춤"], "해결": ["멈춤 기준 통과 → 다음 단계"], "중립": ["멈춤 기준 사전 합의"]},
    "#재사용자산": {"위험": [], "해결": ["{core} 시스템을 사내 공용 모듈로"], "중립": []},
    "#출시": {"위험": ["소프트런칭 ROAS D7 {roas7}%로 기준 미달, 글로벌 출시 연기"], "해결": ["소프트런칭 ROAS D7 {roas7}% → 글로벌 출시 확정"], "중립": ["소프트런칭 국가·기간 확정"]},
    "#매출": {"위험": ["인앱 상점 없이 게임 속 광고로만 출시", "ARPDAU {arpdau}달러로 하락, eCPM도 내려감"], "해결": ["인앱 상점(광고 제거·스타터팩) 추가", "ARPDAU {arpdau}달러 유지"], "중립": ["게임 속 광고·인앱 비중 점검"]},
    "#라이브운영": {"위험": ["출시 {days}일쯤 마지막 콘텐츠 도달, 업데이트 늦음", "업데이트 중단, 유지 모드로 전환"], "해결": ["시즌 업데이트 후 D30 개선", "라이브 이벤트 정례화"], "중립": ["첫 업데이트 일정 확정"]},
}

def messy(t, r):
    """가상 프로젝트용 '정제 전 원문' 예시: 줄임말·구어체로 흐트러뜨림 (규칙 기반, 실제 회의록 아님)"""
    for a_, b_ in [("마케팅 소재 메인 장면", "광고 메인"), ("마케팅 소재 핵심 장면", "광고 핵심 장면"), ("마케팅 소재 장면", "광고 장면"), ("마케팅 소재 컷", "광고컷"), ("가짜 마케팅 소재", "가짜 광고"), ("마케팅 소재", "광고 소재"), ("단계 이후", "스테 뒤"), ("콘텐츠", "컨텐츠"), ("전면광고", "전면"), ("세션당 약 ", "판당 "),
                   ("다음 빌드로 보류", "다음 빌드로 미룸"), (" · 이유: ", " (") , ("확정", "ㄱㄱ"), ("기준 미달", "기준 못넘음"), ("플레이타임", "플탐")]:
        t = t.replace(a_, b_)
    if "(" in t and ")" not in t: t += ")"
    return t + r.choice(["", " ㅇㅇ", "..", " (일단)", " 함", ""])

def virtual(seed=11, n=35):
    r = random.Random(seed); out = []
    months = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:17]  # 시작 2025-01 ~ 2026-05 → 회의는 2026-11 이전에 끝남
    for i in range(n):
        g = r.choices(list(CORE), weights=[.36, .17, .18, .11, .18])[0]
        core = r.choice(CORE[g]); start = months[min(16, int(i * 17 / n) + r.randint(0, 1))]
        F4 = "첫 판" if r.random() < (0.35 if g == "물리 퍼즐·파괴" else 0.55) else r.choice(["3단계 이후", "5단계 이후"])
        F5 = int(r.triangular(20, 150, 45)); F6 = round(r.triangular(2, 14, 5), 1)
        F7 = r.choices(["없음", "보류", "있음(보상 없음)", "있음(보상 있음)"], weights=[.25, .15, .2, .4])[0]
        F8 = round(r.triangular(2.2, 5.2, 3.4), 1); F9 = "예" if r.random() < .15 else "아니오"
        F12 = r.choices(["쉬움", "보통", "정밀"], weights=[.35, .25, .4] if g == "물리 퍼즐·파괴" else [.6, .3, .1])[0]
        winners = r.choices([1, 2, 3], weights=[.4, .35, .25])[0]
        r2 = random.Random(seed * 1000 + i)
        F11 = "없음" if r2.random() < .5 else "있음"
        slots = dict(F4=F4, F5=F5, F6=F6, F7=F7, F8=F8, F9=F9, F11=F11, F12=F12)
        def fail(p, cands): return [c for c, k in cands if r.random() < k] or ["other"] if r.random() < min(p, .92) else None
        stop, causes = 5, []
        res = fail(.12, [("theme", .6), ("saturated", .4)])
        if res: stop, causes = 0, res
        if stop == 5:
            p, c = .09, []
            if F4 != "첫 판": p += .30; c.append(("ad_mismatch", .8))
            if F5 > 90: p += .2; c.append(("slow_hook", .8))
            if F12 == "정밀": p += .22; c.append(("control", .8))
            res = fail(p, c)
            if res: stop, causes = 1, res
        if stop == 5:
            p, c = .14, []
            if F6 < 7: p += .36; c.append(("content_out", .85))
            if F7 in ("없음", "보류"): p += .3; c.append(("no_meta", .8))
            if F7 == "있음(보상 없음)": p += .18; c.append(("no_meta", .7))
            if F9 == "예": p += .3; c.append(("ad_fatigue", .85))
            elif F8 >= 4: p += .06; c.append(("ad_fatigue", .3))
            res = fail(p, c)
            if res: stop, causes = 2, res
        if stop == 5:
            p, c = .2, []
            if winners == 1: p += .35; c.append(("creative_limit", .85))
            res = fail(p, c + [("weak_monet", .3)])
            if res: stop, causes = 3, res
        if stop == 5:
            res = fail(.25, [("scale_other", 1)])
            if res: stop, causes = 4, res
        u = r.uniform
        cpi = round(u(.82, 1.1) if stop == 0 else u(.3, .7), 2); ipm = round(u(22, 34) if stop == 0 else u(38, 66))
        d1 = None if stop == 0 else round(u(24, 34.5) if stop == 1 else u(36, 50), 1)
        d7 = None if stop <= 1 else round(u(3.5, 9.6) if stop == 2 else u(10.2, 16.5), 1)
        pt = None if stop <= 1 else round(u(9, 25))
        ltv = None if stop <= 2 else round(cpi * (u(.7, .97) if stop == 3 else u(1.05, 1.6)), 2)
        live, live_causes = None, []
        if stop == 5:  # 출시 후: 매출 공식 중 어느 칸이 무너지나 (가정)
            p_, c_ = .15, []
            if F11 == "없음": p_ += .35; c_.append(("iap_weak", .85))
            if F6 < 9: p_ += .15; c_.append(("live_content", .7))
            if winners <= 2: p_ += .12; c_.append(("creative_fatigue", .6))
            if r2.random() < p_: live = "매출 하락"; live_causes = [c for c, k in c_ if r2.random() < k] or ["scale_other"]
            else: live = "흑자 유지"
        arpdau = round(r2.uniform(.06, .11) if F11 == "없음" else r2.uniform(.12, .3), 2) if stop == 5 else None
        roas7 = round(r2.uniform(14, 22) if live == "매출 하락" else r2.uniform(24, 38)) if stop == 5 else None
        metrics = dict(CPI=cpi, IPM=ipm, D1=d1, D7=d7, 플레이타임=pt, LTV=ltv, ARPDAU=arpdau, ROAS7=roas7, ROAS30=None)
        # 회의와 문장
        y, mo = map(int, start.split("-")); meetings, sents, state = [], [], {}
        def mdate(k):
            mm = mo + k // 3; yy = y + (mm - 1) // 12; mm = (mm - 1) % 12 + 1; return f"{yy}-{mm:02d}-{(k % 3) * 9 + 3:02d}"
        plan = [("아이디어", ["#아이디어", "#컨셉테스트"]), ("기획", ["#PSL게이트", "#핵심기능"]), ("기획", ["#마케팅장면", "#장기목표", "#일정"]),
                ("개발", ["#콘텐츠분량", "#핵심기능", "#성능"]), ("개발", ["#마케팅소재", "#게임속광고"])]
        reach_tests = [("테스트", ["#PSL게이트", "#리텐션"])] if stop >= 1 else []
        if stop >= 2: reach_tests.append(("테스트", ["#리텐션", "#장기목표", "#콘텐츠분량"]))
        if stop >= 3: reach_tests.append(("테스트", ["#수익성", "#마케팅소재"]))
        if stop < 5: end = [("종료", ["#멈춤기준", "#재사용자산"])]
        else:
            end = [("소프트런칭", ["#출시", "#수익성"]), ("출시", ["#출시", "#마케팅소재"]), ("라이브", ["#매출", "#라이브운영"])]
            end += [("라이브", ["#매출", "#마케팅소재"]), ("종료", ["#멈춤기준", "#재사용자산"])] if live == "매출 하락" else [("라이브", ["#라이브운영", "#재사용자산"])]
        seq = plan + reach_tests + end
        ctx = dict(when=F4, scene=f"{core} 클로즈업", meta=r.choice(["레시피 도감", "컬렉션 앨범", "시즌 패스"]), days=F6, ads=F8, core=core,
                   d7=d7 or "-", d1=d1 or "-", ltv=ltv or "-", cpi=cpi, stage=STAGES[min(stop, 4)], roas7=roas7 or "-", arpdau=arpdau or "-")
        PH = phases([x[0] for x in seq])
        npre = len(plan + reach_tests)
        if stop == 5:  # 예전 '종료' 회의가 쓰던 난수만큼 소비 → 출시 전 결과는 그대로 유지
            for tg_ in ("#PSL게이트", "#재사용자산"): r.choice(TPL[tg_]["해결"]); r.choice(["", " ㅇㅇ", "..", " (일단)", " 함", ""])
        for k, (stg, tags) in enumerate(seq):
            rr = r2 if (stop == 5 and k >= npre) else r
            date = mdate(k); no = k + 1; mtags = tags[:]
            for tg in tags:
                kind = "중립"
                if tg == "#마케팅장면": kind = "위험" if F4 != "첫 판" else "중립"
                elif tg == "#장기목표": kind = "위험" if F7 != "있음(보상 있음)" else ("해결" if stg == "테스트" else "중립")
                elif tg == "#콘텐츠분량": kind = "위험" if F6 < 7 else "중립"
                elif tg == "#게임속광고": kind = "위험" if (F8 >= 4 or F9 == "예") else "중립"
                elif tg == "#핵심기능": kind = "위험" if (F4 != "첫 판" and stg == "기획") or (F12 == "정밀" and stg == "개발") else "중립"
                elif tg == "#마케팅소재": kind = "위험" if winners == 1 and stg == "테스트" else ("해결" if winners >= 3 and stg == "테스트" else "중립")
                elif tg == "#리텐션": kind = "중립" if d7 is None and stg == "테스트" and stop >= 2 else ("위험" if stop == 2 or stop == 1 else "해결")
                elif tg == "#수익성": kind = "위험" if stop == 3 else "해결"
                elif tg == "#PSL게이트" and stg == "테스트": kind = "위험" if stop <= 2 else "해결"
                elif tg == "#PSL게이트" and stg == "종료": kind = "해결"
                elif tg == "#멈춤기준": kind = "위험"
                elif tg == "#재사용자산": kind = "해결"
                elif tg == "#성능": kind = rr.choice(["중립", "해결"])
                elif tg == "#출시": kind = "해결" if stg == "소프트런칭" else "중립"
                elif tg == "#매출": kind = "위험" if (F11 == "없음" or live == "매출 하락") else "해결"
                elif tg == "#라이브운영": kind = "위험" if live == "매출 하락" else "해결"
                elif tg == "#마케팅소재" and stg in ("출시", "라이브"): kind = "위험" if "creative_fatigue" in live_causes else "중립"
                elif tg == "#수익성" and stg == "소프트런칭": kind = "해결"
                elif tg == "#일정": kind = "위험" if (F4 != "첫 판" or F7 in ("없음", "보류")) else "중립"
                opts = TPL[tg][kind] or TPL[tg]["중립"] or TPL[tg]["해결"]
                if not opts: continue
                text = rr.choice(opts).format(**ctx)
                conds = []
                if kind == "위험":
                    for cid, (_, s, t) in COND.items():
                        if SLOT_TAG.get(s) == tg and t(slots.get(s)): conds.append(cid)
                raw = messy(text, rr)
                sents.append(dict(meeting=no, date=date, kind="결정" if kind != "위험" or rr.random() < .7 else "질문", text=text, raw=raw, tags=mtags, stags=[tg], signal=kind, conds=conds, phase=PH[k]))
            meetings.append(dict(no=no, date=date, stage=stg, title=f"{stg} 회의", tags=mtags, phase=PH[k]))
        flags = sorted(cid for cid, (_, sl_, t) in COND.items() if sl_ and t(slots.get(sl_)))
        if winners == 1 and stop >= 3:
            flags = sorted(flags + ["C9"])
            for x in sents:
                if x["stags"] == ["#마케팅소재"] and x["signal"] == "위험": x["conds"] = ["C9"]
        out.append(dict(id=f"V{i+1:02d}", name=f"Project {NAMES[i]}", genre=g, core=core, real=False, start=start, stop=stop, ongoing=False, flags=flags,
                        stopName="끝까지 통과" if stop == 5 else STAGES[stop], causes=sorted({CAUSE_NAME[c] for c in causes + live_causes}), live=live,
                        metrics=metrics, slots=slots, meetings=meetings, sentences=sents, weeks=4 + 2 * len(seq), ua=int(1800 + 4500 + 4600 * (stop >= 1) + 4800 * (stop >= 2) * r.random())))
    return out

def demo_list():
    """회의 입력 탭의 예시: 정제 안 된 원문 + 별도 AI가 미리 정제한 결과"""
    out = []
    def add(label, project, rawp, refp):
        if not (os.path.exists(rawp) and os.path.exists(refp)): return
        raw, ref = open(rawp, encoding="utf-8").read(), open(refp, encoding="utf-8").read()
        m = _re.search(r"날짜: (\S+) · 단계: (\S+)", ref); no = int(_re.match(r"# #(\d+)", ref).group(1))
        out.append(dict(label=label, project=project, raw=raw, refined=ref, date=m.group(1), stage=m.group(2), no=no, kind=kind_of(raw)))
    S = os.path.join(ROOT, "samples", "회의록_블라인드")
    for bid, proj, label in [("B1", "Project Cable Mess", "퍼즐"), ("B2", "Project Wall Kick Ninja", "아케이드"), ("B3", "Project Bubble Laundry", "빨래방")]:
        for i in (1, 2):
            raws = sorted(_glob.glob(os.path.join(S, f"{bid}_원문", "*.txt")))
            if len(raws) >= i: add(f"{label} #{i:02d} ({kind_of(open(raws[i-1], encoding='utf-8').read())})", proj + " (다시 넣기)", raws[i-1], os.path.join(S, f"{bid}_AI정제", f"{i:02d}.md"))
    return out

# ── 교훈 카드 (새 프로젝트 시작 전 화면) ──
# 묶음·원인은 데이터(프로젝트 종료 때 고른 원인)에서, 개수·시기는 화면에서 계산.
# 근거 문장은 아이디어·기획 회의 정제본에서 실제 문장을 찾아 넣음 (못 찾으면 빌드 실패).
# 질문·확인할 숫자는 AI 초안 → PD가 고치는 칸 (draft=True 로 화면에 표시).
LESSONS = [
    dict(id="L1", title="마케팅 소재 하나에 기대는 구조", causes=["마케팅 소재 확장 한계", "마케팅 소재 피로(CPI 상승)", "확장 시 효율 하락"],
         quotes=[("B1", 1, "컨셉당 마케팅 소재 1개"), ("B2", 2, "이 대부분 끌고 감"), ("B3", 2, "거품 넘치는 버전이 반응을 거의 다 끌었음"),
                 ("B9", 3, "3일차부터 피로가 빨리 옴"), ("B5", 2, "러너는 마케팅 소재 반응은 원래 잘 나오고")],
         question="위너 소재가 나온 뒤 두 번째·세 번째 소재는 누가, 언제, 어떤 장면으로 만들 건가?",
         sub=["반응을 끈 장면 하나가 빠지면 무엇이 남나?", "예산을 늘리면 CPI가 얼마나 오를지 누가 언제 확인하나?"],
         cases=[dict(who="Pizza Ready (슈퍼센트)", text="2025년 한 해 광고 소재 약 1,000개, 6월 한 달에만 500개 이상. 위너 하나가 아니라 계속 새 소재를 만드는 구조", src="Segwise 2025", url="https://segwise.ai/blog/pizza-ready-creative-strategy-analysis-2025"),
                dict(who="Voodoo", text="1년에 프로토 1,000~4,000개를 소재·CPI로 테스트. 핵심 가정을 확인하는 데 1주가 넘게 걸리면 버림", src="PocketGamer.biz", url="https://www.pocketgamer.biz/feature/73406/the-voodoo-approach/")],
         numbers=["새 소재 몇 개 중 쓸 만한 게 몇 개인지 (위너 소재 수)", "같은 소재의 CPI가 첫 주보다 얼마나 올랐는지", "예산을 올린 뒤 ROAS"],
         terms=["위너", "후속 소재", "두 번째 소재", "다음 소재", "새 소재", "변형 소재", "소재 변형", "변형", "소재 교체", "소재 피로", "피로", "소재 여러", "소재 3", "소재 2", "예산을 올", "스케일", "물량"]),
    dict(id="L2", title="돈 버는 구조를 늦게 정함", causes=["인앱 수익 약함", "수익화 동선 약함", "게임 속 광고 피로"],
         quotes=[("B3", 1, "세 후보 모두 게임 속 광고·보상형 광고를 어디에 넣을지 미정"), ("B11", 1, "패키지가 안 팔리지 않을지"), ("B11", 1, "수익 구상: 하이브리드"),
                 ("B9", 3, "인앱 결제용으로 둠")],
         question="광고 말고 돈이 나올 곳(인앱 상점·패키지)은 무엇이고, 몇 번째 빌드에 넣나?",
         sub=["보상형 광고와 인앱 상품이 서로 손님을 뺏지 않나?"],
         cases=[dict(who="XP Hero (슈퍼센트)", text="매출의 50% 이상이 인앱. 회사 발표 기준 D7 첫 구매율 28% (업계 9.6%)", src="회사 발표·보도", url="https://play.google.com/store/apps/details?id=io.supercent.weaponrpg&hl=en"),
                dict(who="Outlets Rush (슈퍼센트)", text="Burger Please와 같은 메커닉. 설치는 2023년 12월 정점 뒤 줄었지만 인앱 매출은 Burger Please의 약 2배", src="PocketGamer.biz 사례 연구", url="https://www.pocketgamer.biz/case-study-how-supercents-games-made-it-to-the-top-in-a-stagnating-hypercasual-market")],
         numbers=["ARPDAU (1인당 하루 매출)", "결제율", "예상 LTV ÷ CPI"],
         terms=["인앱", "상점", "패키지", "결제", "ARPDAU", "LTV", "수익 구조", "수익 구상", "스타터팩", "광고 제거"]),
    dict(id="L3", title="마케팅 소재와 실제 게임이 다름", causes=["마케팅 소재-게임 불일치", "첫 재미 지연", "조작·난이도"],
         quotes=[("B3", 2, "거품 장면이 게임에는 없음"), ("B10", 2, "실제 게임이랑 다르지"), ("B11", 1, "실제 게임과 다르면 리텐션에서 털림"), ("B1", 2, "이거 진짜 게임 맞냐")],
         question="마케팅 소재의 핵심 장면이 실제 게임에서 몇 초(몇 판) 안에 나오나?",
         sub=["프로토가 나오면 실제 플레이 영상으로 소재를 다시 돌려 볼 건가?"],
         cases=[dict(who="Pizza Ready (슈퍼센트)", text="광고 소재의 68%가 실제 게임의 핵심 장면(피자 쌓기)이고, 빨간 모자 셰프가 95%에 나옴 — 광고에서 본 것이 게임에 그대로 있음", src="Segwise 2025", url="https://segwise.ai/blog/pizza-ready-creative-strategy-analysis-2025")],
         numbers=["그 장면이 처음 나오는 시점", "D1", "실제 플레이 영상 소재의 IPM"],
         terms=["첫 판", "핵심 장면", "실제 게임", "실제 플레이", "플레이 영상", "캡처", "튜토리얼", "첫 3초", "진짜 게임"]),
    dict(id="L4", title="오래 붙잡을 것이 부족함", causes=["장기 목표 부족", "콘텐츠 소진", "출시 후 콘텐츠 소진"],
         quotes=[("B9", 3, "메타 = 어항 꾸미기 + 도감"), ("B11", 1, "무거운 건 안 함")],
         question="다 키운 뒤 7일째에 플레이어가 할 일은 무엇인가?",
         sub=["장기 목표(도감·수집)에 보상이 붙나?"],
         cases=[dict(who="Voodoo", text="시장 테스트의 핵심 지표는 CPI·D1·D7 (2019 발표 기준 D1 45%, D7 17%). 장기 목표가 없으면 D7에서 드러남", src="Voodoo 발표 자료", url="https://www.slideshare.net/slideshow/hypercasual-in-a-hypercompetitive-market-voodoo-158067644/158067644")],
         numbers=["콘텐츠가 바닥나는 날 (AI 플레이어 기준)", "D7"],
         terms=["장기 목표", "장기목표", "도감", "수집", "시즌", "메타", "콘텐츠", "D7", "다 키운", "할 게"]),
]

def lesson_quotes():
    S = os.path.join(ROOT, "samples", "회의록_블라인드")
    out = []
    for L in LESSONS:
        qs = []
        for pid, no, snip in L["quotes"]:
            f = os.path.join(S, f"{pid}_AI정제", f"{no:02d}.md"); txt = open(f, encoding="utf-8").read()
            line = next((l for l in txt.splitlines() if snip in l), None)
            if not line: raise SystemExit(f"교훈 {L['id']}: {pid} #{no:02d}에서 '{snip}'를 못 찾음")
            stage = _re.search(r"단계: (\S+)", txt).group(1); date = _re.search(r"날짜: (\S+)", txt).group(1)
            sec = _re.findall(r"^## (\S+)", txt[:txt.index(line)], _re.M)[-1]
            kind = {"결정": "결정", "열린": "열린 질문", "메모": "메모", "숫자": "숫자", "약속": "약속"}.get(sec, sec)
            text = _re.sub(r"^- (D\d+-\d+ \[[^\]]+\] )?", "", line); text = _re.sub(r" ?· ?\{[^}]*\}", "", text).strip()
            qs.append(dict(pid=pid, meeting=no, date=date, stage=stage, kind=kind, text=text, hit=snip))
        out.append(dict({k: v for k, v in L.items() if k != "quotes"}, quotes=qs, draft=True))
    return out

def main():
    def _try(c):
        try: return real(c)
        except subprocess.CalledProcessError as e: print("[건너뜀] 형식 오류:", c["id"], (e.stdout or "").strip().splitlines()[-1:]); return None
    projects = [x for x in (_try(c) for c in REAL if os.path.isdir(os.path.join(ROOT, "samples", c["refined"])) and len(_glob.glob(os.path.join(ROOT, "samples", c["refined"], "[0-9][0-9].md"))) >= len(_glob.glob(os.path.join(ROOT, "samples", c["raw"], "*.txt"))) > 0) if x]  # 가상 프로젝트는 넣지 않음 (virtual() 미사용)
    COND_STAGE = {"C1": 1, "C7": 1, "C8": 1, "C2": 2, "C3": 2, "C4": 2, "C5": 2, "C6": 2, "C10": 5, "C9": 3, "C11": 5}
    COND_CAUSE = {"C1": "마케팅 소재-게임 불일치", "C7": "첫 재미 지연", "C8": "조작·난이도", "C2": "콘텐츠 소진", "C3": "장기 목표 부족", "C4": "장기 목표 부족", "C5": "게임 속 광고 피로", "C6": "게임 속 광고 피로", "C10": "인앱 수익 약함", "C9": "마케팅 소재 확장 한계", "C11": "마케팅 소재 피로(CPI 상승)"}
    data = dict(projects=projects, conds={k: v[0] for k, v in COND.items()}, condStage=COND_STAGE, condCause=COND_CAUSE, stages=STAGES,
                rulesDoc=open(RULES, encoding="utf-8").read(),
                topics=[[t, p_] for t, p_ in TOPIC], slotTag=SLOT_TAG, liveStage="출시 후 매출 하락",
                levers=[dict(id="cpi", name="① 사람 데려오는 비용", metric="CPI · IPM", causes=["테마 매력 약함", "유사작 과다", "마케팅 소재 확장 한계", "마케팅 소재 피로(CPI 상승)"]),
                        dict(id="ret", name="② 남는 사람", metric="D1 · D7 · D30", causes=["마케팅 소재-게임 불일치", "첫 재미 지연", "조작·난이도", "콘텐츠 소진", "장기 목표 부족", "게임 속 광고 피로", "출시 후 콘텐츠 소진"]),
                        dict(id="arp", name="③ 1인당 매출", metric="ARPDAU · eCPM · 결제율", causes=["수익화 동선 약함", "인앱 수익 약함"]),
                        dict(id="scl", name="④ 규모 키우기", metric="ROAS · 회수 기간", causes=["확장 시 효율 하락"])],
                demo=demo_list(), lessons=lesson_quotes(),
                samples={"raw": open(sorted(_glob.glob(os.path.join(ROOT, "samples", "회의록_블라인드", "B1_원문", "*.txt")))[0], encoding="utf-8").read(), "refined": open(os.path.join(ROOT, "samples", "회의록_블라인드", "B1_AI정제", "01.md"), encoding="utf-8").read()})
    tpl = open(os.path.join(ROOT, "tools", "insight_template.html"), encoding="utf-8").read()
    os.makedirs(os.path.join(ROOT, "insight"), exist_ok=True)
    path = os.environ.get("INSIGHT_OUT") or os.path.join(ROOT, "insight", "index.html")
    open(path, "w", encoding="utf-8").write(tpl.replace('__NPROJ__', str(len(projects))).replace('__REALSUM__', '(' + ', '.join(f"{p['name'].replace('Project ', '')} {len(p['meetings'])}회의" for p in projects if p['real']) + ')').replace('"__DATA__"', json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")))
    passed = sum(p["stop"] == 5 and not p["ongoing"] for p in projects); going = sum(p["ongoing"] for p in projects)
    print(f"프로젝트 {len(projects)}개 (끝까지 통과 {passed}, 진행 중 {going}, 멈춤 {len(projects) - passed - going}) · 문장 {sum(len(p['sentences']) for p in projects)}개 → {path}")

if __name__ == "__main__":
    main()
