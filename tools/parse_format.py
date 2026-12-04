#!/usr/bin/env python3
"""포맷 회의록(NN.md) → 데이터(JSON + CSV). 규칙: samples/00_포맷규칙.md
AI 없이 규칙만으로 읽는다. 포맷을 어기면 어디가 틀렸는지 알려준다."""
import csv, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("FMT_SRC") or os.path.join(ROOT, "samples", "회의록_블라인드", "B1_AI정제")
OUT = os.environ.get("FMT_OUT") or os.path.join(SRC, "_데이터")
RULES = os.environ.get("FMT_RULES") or os.path.join(ROOT, "samples", "00_포맷규칙.md")
SLOTS = {f"F{i}" for i in range(1, 13)}
SECTIONS = ["결정", "숫자", "약속", "열린 질문", "메모"]
ENUM = {"F1": {"타이쿤", "물리 퍼즐·파괴", "액션", "방치형", "하이브리드 RPG", "퍼즐", "러너·레이싱"},
        "F4": {"첫 판", "2단계 이후", "3단계 이후", "5단계 이후", "10단계 이후", "하루 뒤 이후"},
        "F7": {"없음", "보류", "있음(보상 없음)", "있음(보상 있음)"},
        "F9": {"예", "아니오"}, "F11": {"없음", "있음"}, "F12": {"쉬움", "보통", "정밀"}}
NUMERIC = {"F5", "F6", "F8", "F10"}
STAGES_OK = ["아이디어", "기획", "개발", "테스트", "소프트런칭", "출시", "라이브", "종료"]
WARN = []
OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b, ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}

def dictionaries():
    txt = open(RULES, encoding="utf-8").read()
    tags = set(re.findall(r"^\| (#\S+) \|", txt, re.M))
    metr = txt.split("## 지표 사전")[1].split("\n## ")[0]
    metrics = {m.strip() for m in re.findall(r"^\| ([^|#][^|]*?) \|", metr, re.M)} - {"지표", "---"}
    return tags, metrics

def split_metric(s):
    """'IPM [소재 A]' → ('IPM', '소재 A')"""
    m = re.match(r"(.+?)\s*(?:\[(.+)\])?$", s.strip())
    return m.group(1).strip(), (m.group(2) or "").strip()

def num(s):
    m = re.search(r"-?\d+(?:[.,]\d+)*(?:\.\d+)?", s)
    return float(m.group().replace(",", "")) if m else None

def parse(path, tags_ok, metrics_ok):
    errs, L = [], open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n")
    m = re.match(r"# #(\d+) (.+)", L[0])
    if not m: return dict(no=0, title="", date="", stage="", tags=[], project={}, decisions=[], slots=[], numbers=[], rules=[], questions=[], memo=[]), ["첫 줄이 '# #번호 회의 이름' 형식이 아님"]
    no = int(m.group(1)); title = m.group(2)
    dl = re.search(r"날짜: (\S+) · 단계: (\S+)", next((l for l in L if l.startswith("- 날짜:")), ""))
    date, stage = dl.groups() if dl else ("", "")
    if not dl: errs.append("'- 날짜: YYYY-MM-DD · 단계: …' 줄이 없음")
    else:
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$", date): errs.append(f"날짜 형식 오류 '{date}'")
        if stage not in STAGES_OK: errs.append(f"단계 '{stage}'는 단계 목록에 없음")
    tags = re.findall(r"#\S+", next((l for l in L if l.startswith("- 태그:")), ""))
    errs += [f"태그 사전에 없는 태그 {t}" for t in tags if t not in tags_ok]
    if not 2 <= len(tags) <= 5: errs.append(f"태그 수 {len(tags)}개 (2~5개)")
    sec, body, seen = None, {s: [] for s in SECTIONS}, set()
    for l in L:
        h = re.match(r"## (.+)", l)
        if h: sec = h.group(1).strip(); seen.add(sec); continue
        if sec in body and l.startswith("- ") and l.strip() != "- 없음": body[sec].append(l[2:].strip())
    errs += [f"필수 섹션 '{r}' 없음" for r in ["결정", "열린 질문"] if r not in seen]
    facts = lambda s: re.findall(r"\{([^=}]+)=([^}]*)\}", s)
    decisions, slots, project = [], [], {}
    for d in body["결정"]:
        mm = re.match(r"(D\d+-\d+) \[(확정|임시|조건부)\] (.+)", d)
        if not mm: errs.append(f"결정 형식 오류: {d[:40]}"); continue
        did, status, rest = mm.groups(); parts = [p.strip() for p in rest.split(" · ")]
        decisions.append(dict(meeting=no, id=did, status=status, text=parts[0],
                              why=next((p[4:] for p in parts if p.startswith("이유: ")), ""),
                              replaces=next((p[4:] for p in parts if p.startswith("대체: ")), "")))
        for k, v in facts(rest):
            if k in SLOTS and v != "?" and ((k in ENUM and v not in ENUM[k]) or (k in NUMERIC and num(v) is None)):
                WARN.append(f"#{no:02d} {did} {k}='{v}' → 값 사전에 없음, PD 확인 필요")
            if k in SLOTS: slots.append(dict(meeting=no, slot=k, value=None if v == "?" else v, pending=v == "?", source=did, status=status))
            else: project[k] = v
    numbers = []
    for n in body["숫자"]:
        mm = re.match(r"(.+?) = ([^·]+?)(?: · (.*))?$", n)
        if not mm: errs.append(f"숫자 형식 오류: {n[:40]}"); continue
        metric, target = split_metric(mm.group(1))
        if metric not in metrics_ok: errs.append(f"지표 사전에 없는 지표 '{metric}'")
        val = mm.group(2).strip()
        numbers.append(dict(meeting=no, metric=metric, target=target, value=num(val), raw=val))
        for k, v in facts(mm.group(3) or ""):
            slots.append(dict(meeting=no, slot=k, value=v, pending=False, source=f"숫자: {mm.group(1).strip()}", status="측정"))
    rules = []
    for r in body["약속"]:
        mm = re.match(r"(.+) → (.+)", r)
        if not mm: errs.append(f"약속 형식 오류: {r[:40]}"); continue
        join = "또는" if " 또는 " in mm.group(1) else "그리고"; conds = []
        for part in re.split(r" 그리고 | 또는 ", mm.group(1)):
            c = re.match(r"(.+?) (>=|<=|>|<) (\S+)$", part.strip())
            if not c: errs.append(f"약속 조건 형식 오류: {part[:40]}"); continue
            metric, target = split_metric(c.group(1))
            if metric not in metrics_ok: errs.append(f"약속에 지표 사전에 없는 지표 '{metric}'")
            conds.append(dict(metric=metric, target=target, op=c.group(2), threshold=c.group(3)))
        rules.append(dict(meeting=no, conditions=conds, join=join, action=mm.group(2).strip(), text=r))
    for memo in body["메모"]:  # 메모 줄의 관찰 사실 (v1.1)
        for k, v in facts(memo):
            if k in SLOTS:
                if v != "?" and ((k in ENUM and v not in ENUM[k]) or (k in NUMERIC and num(v) is None)):
                    WARN.append(f"#{no:02d} 메모 {k}='{v}' → 값 사전에 없음, PD 확인 필요")
                slots.append(dict(meeting=no, slot=k, value=None if v == "?" else v, pending=v == "?", source="메모", status="관찰"))
    ids = [d["id"] for d in decisions]
    errs += [f"결정 번호 중복 {x}" for x in sorted({x for x in ids if ids.count(x) > 1})]
    errs += [f"결정 번호 {d['id']}가 회의 번호 #{no:02d}와 다름" for d in decisions if not d["id"].startswith(f"D{no:02d}-")]
    questions = [dict(meeting=no, text=re.sub(r"\s*·\s*\{[^}]*\}\s*$", "", q), slot=(re.search(r"\{(F\d+)\}", q) or [None, None])[1]) for q in body["열린 질문"]]
    return dict(no=no, title=title, date=date, stage=stage, tags=tags, project=project, decisions=decisions, slots=slots,
                numbers=numbers, rules=rules, questions=questions, memo=body["메모"]), errs

def check_rules(ms):
    """약속을 정한 뒤의 회의 숫자로 자동 판정. [대상]이 있는 약속은 대상별로 판정."""
    out = []
    for m in ms:
        for r in m["rules"]:
            for later in [x for x in ms if x["no"] > m["no"]]:
                def match(c, tgt):
                    for n in later["numbers"]:
                        if n["metric"] != c["metric"]: continue
                        if c["target"] and n["target"].startswith(c["target"]) and (tgt is None or n["target"] == tgt): return n
                        if not c["target"] and not n["target"]: return n
                    return None
                targets = sorted({n["target"] for n in later["numbers"] for c in r["conditions"]
                                  if c["target"] and n["metric"] == c["metric"] and n["target"].startswith(c["target"])}) or [None]
                for tgt in targets:
                    res, detail = [], []
                    for c in r["conditions"]:
                        n = match(c, tgt); a = n["value"] if n else None
                        b = num(c["threshold"])
                        if b is None:  # 기준이 다른 지표 (예: CPI)
                            ref = next((x for x in later["numbers"] if x["metric"] == c["threshold"] and not x["target"]), None); b = ref["value"] if ref else None
                        res.append(None if a is None or b is None else OPS[c["op"]](a, b))
                        detail.append(f"{c['metric']}={'?' if a is None else a}")
                    if r["join"] == "또는":
                        if any(x for x in res if x): result = "충족"
                        elif any(x is None for x in res): continue
                        else: result = "미충족"
                    else:
                        if any(x is None for x in res): continue
                        result = "충족" if all(res) else "미충족"
                    out.append(dict(rule_meeting=m["no"], rule=r["text"], checked_at=later["no"], target=tgt or "", result=result, detail=", ".join(detail)))
    return out

def main():
    tags_ok, metrics_ok = dictionaries()
    ms, bad = [], 0
    for p in sorted(glob.glob(os.path.join(SRC, "[0-9][0-9].md"))):
        m, errs = parse(p, tags_ok, metrics_ok)
        for e in errs: bad += 1; print(f"[형식 오류] #{m['no']:02d} {e}")
        ms.append(m)
    ids = {d["id"] for m in ms for d in m["decisions"]}
    for m in ms:
        for d in m["decisions"]:
            if d["replaces"] and d["replaces"] not in ids: bad += 1; print(f"[형식 오류] {d['id']} 대체 대상 {d['replaces']} 없음")
    if bad: sys.exit(f"형식 오류 {bad}건 — 고친 뒤 다시 실행하세요")
    replaced = {d["replaces"]: d["id"] for m in ms for d in m["decisions"] if d["replaces"]}
    checks = check_rules(ms)
    project = {k: v for m in ms for k, v in m["project"].items()}
    os.makedirs(OUT, exist_ok=True)
    json.dump(dict(project=project, meetings=ms, rule_checks=checks), open(os.path.join(OUT, "meetings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    def w(name, rows, cols):
        with open(os.path.join(OUT, name), "w", encoding="utf-8-sig", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); wr.writeheader(); wr.writerows(rows)
    w("decisions.csv", [dict(d, date=m["date"], replaced_by=replaced.get(d["id"], "")) for m in ms for d in m["decisions"]],
      ["meeting", "date", "id", "status", "text", "why", "replaces", "replaced_by"])
    w("slots.csv", [s for m in ms for s in m["slots"]], ["meeting", "slot", "value", "pending", "source", "status"])
    w("numbers.csv", [n for m in ms for n in m["numbers"]], ["meeting", "metric", "target", "value", "raw"])
    w("rules.csv", [dict(r, conditions=" | ".join(f"{c['metric']}{' ['+c['target']+']' if c['target'] else ''} {c['op']} {c['threshold']}" for c in r["conditions"])) for m in ms for r in m["rules"]],
      ["meeting", "conditions", "join", "action"])
    w("rule_checks.csv", checks, ["rule_meeting", "rule", "checked_at", "target", "result", "detail"])
    w("questions.csv", [q for m in ms for q in m["questions"]], ["meeting", "text", "slot"])
    w("tags.csv", [dict(meeting=m["no"], date=m["date"], stage=m["stage"], tag=t) for m in ms for t in m["tags"]], ["meeting", "date", "stage", "tag"])
    c = lambda k: sum(len(m[k]) for m in ms)
    print(f"회의 {len(ms)}개 → 결정 {c('decisions')} · 칸 기록 {c('slots')} · 숫자 {c('numbers')} · 약속 {c('rules')} · 약속 자동 확인 {len(checks)} · 질문 {c('questions')} · 태그 {c('tags')}")
    for x in WARN: print("[PD 확인 필요]", x)
    print("형식 오류 0건 → 저장:", OUT, f"(PD 확인 필요 {len(WARN)}건)")

if __name__ == "__main__":
    main()
