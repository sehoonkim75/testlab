# -*- coding: utf-8 -*-
"""엑셀 결과표·입력 양식·HTML 보고서 생성"""
import io, json, os
import xlsxwriter

HERE = os.path.dirname(os.path.abspath(__file__))
GR = ["양호", "주의", "검토"]


def _web(n):
    with open(os.path.join(HERE, "web", n), encoding="utf-8") as f:
        return f.read()


def report_html(res):
    js = json.dumps(res, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    esc = res["title"].replace("&", "&amp;").replace("<", "&lt;")
    return ("<!DOCTYPE html><html lang=\"ko\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>" + esc + "</title><style>" + _web("report.css") + "</style></head><body class=\"standalone\">"
            "<main id=\"report\"></main><script>" + _web("report.js") + "</script><script>renderReport(document.getElementById('report'),"
            + js + ",{standalone:true});</script></body></html>").encode("utf-8")


def _book():
    bio = io.BytesIO()
    wb = xlsxwriter.Workbook(bio, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    wb.formats[0].set_font_name("맑은 고딕"); wb.formats[0].set_font_size(10)
    F = lambda **k: wb.add_format(dict(dict(font_name="맑은 고딕", font_size=10, valign="vcenter"), **k))
    return bio, wb, F


def result_xlsx(res, det):
    bio, wb, F = _book()
    H = F(bold=True, bg_color="#1F3A5F", font_color="#FFFFFF", align="center", text_wrap=True, border=1, border_color="#D5DAE1")
    b = dict(border=1, border_color="#E1E5EA")
    C, L = F(align="center", **b), F(text_wrap=True, **b)
    n3, pc, i0, n1 = F(num_format="0.000", **b), F(num_format="0.0%", **b), F(num_format="#,##0", **b), F(num_format="0.0", **b)
    title, note = F(bold=True, font_size=15), F(font_color="#5B6675")
    gf = [F(align="center", bg_color="#DFF3E1", font_color="#0B5F18", **b), F(align="center", bg_color="#FFF0CC", font_color="#7A4F00", **b),
          F(align="center", bg_color="#FBDCDC", font_color="#9C1C1D", bold=True, **b)]
    red, yel, grn = (wb.add_format(x) for x in ({"bg_color": "#FBDCDC", "font_color": "#9C1C1D"}, {"bg_color": "#FFF0CC", "font_color": "#7A4F00"}, {"bg_color": "#DFF3E1", "font_color": "#0B5F18"}))
    s, T, its = res["summary"], res["T"], res["items"]

    ws = wb.add_worksheet("요약"); ws.hide_gridlines(2)
    ws.set_column(0, 0, 26); ws.set_column(1, 1, 14); ws.set_column(2, 2, 62)
    ws.write(0, 0, res["title"], title)
    tg = s["target"]
    rows = ([("목표 평균 (100점 만점)", tg, n1, "")] if tg is not None else []) + [("실제 평균 (100점 만점)", s["m100"], n1, "문항당 배점을 같게 보고 환산한 점수입니다.")] + \
           ([("목표와의 차이", s["m100"] - tg, F(num_format="+0.0;-0.0;0.0", **b), "실제 평균 - 목표 평균"), ("목표 이상 응시자", s["nge"], i0, "%.1f%%" % (s["nge"] / s["N"] * 100))] if tg is not None else []) + \
           [("표준편차 (100점 만점)", s["sd100"], n1, ""), ("응시자 수", s["N"], i0, "분석 제외 %d명" % s["excluded"] if s["excluded"] else ""), ("문항 수", s["K"], i0, ""),
            ("평균 (원점수)", s["mean"], n3, ""), ("표준편차 (원점수)", s["sd"], n3, ""), ("최저점", s["min"], i0, ""), ("최고점", s["max"], i0, ""),
            ("신뢰도(Cronbach's α)", s["alpha"], n3, "0/1 채점 자료이므로 KR-20과 같습니다."), ("측정의 표준오차", s["sem"], n3, ""),
            ("평균 정답률", s["p"], pc, ""), ("평균 변별도", s["r"], n3, "문항-총점 상관(점이연상관)의 평균"), ("무응답률", s["omit"], pc, ""),
            ("양호 문항", s["grades"][0], i0, ""), ("주의 문항", s["grades"][1], i0, ""), ("검토 문항", s["grades"][2], i0, "")]
    for c, h in enumerate(("구분", "값", "비고")):
        ws.write(2, c, h, H)
    for r, (a, v, f, m) in enumerate(rows, 3):
        ws.write(r, 0, a, L); ws.write(r, 1, "-" if v is None else v, f); ws.write(r, 2, m, L)

    if res["domains"]:
        ws = wb.add_worksheet("영역요약"); ws.set_column(0, 0, 22); ws.set_column(1, 12, 12); ws.set_row(0, 34)
        hd = ["영역", "문항 수", "평균\n(100점)", "표준편차\n(100점)"] + (["목표와의\n차이"] if tg is not None else []) + ["평균\n(원점수)", "표준편차\n(원점수)", "평균 변별도", "신뢰도", "총점 상관", "양호", "주의", "검토"]
        for c, h in enumerate(hd):
            ws.write(0, c, h, H)
        sg = F(num_format="+0.0;-0.0;0.0", **b)
        tot = dict(name="전체", k=s["K"], m100=s["m100"], sd100=s["sd100"], mean=s["mean"], sd=s["sd"], r=s["r"], alpha=s["alpha"], rt=None, n=s["grades"])
        for r, d in enumerate(res["domains"] + [tot], 1):
            for c, (v, f) in enumerate([(d["name"], L), (d["k"], i0), (d["m100"], n1), (d["sd100"], n1)] + ([(d["m100"] - tg, sg)] if tg is not None else []) + [(d["mean"], n3), (d["sd"], n3), (d["r"], n3), (d["alpha"], n3), (d["rt"], n3)] + [(x, i0) for x in d["n"]]):
                ws.write(r, c, "-" if v is None else v, f)

    ws = wb.add_worksheet("문항분석"); ws.freeze_panes(1, 2)
    hd = ["번호", "문항", "영역", "정답", "판정", "정답률", "변별도\n(총점 상관)", "교정 변별도\n(문항 제외)", "영역 상관", "상하위 차이\n(27%)", "분산", "제거 시\n신뢰도", "무응답률", "점검 사유"]
    for c, h in enumerate(hd):
        ws.write(0, c, h, H)
    ws.set_row(0, 34); ws.set_column(0, 13, 11); ws.set_column(13, 13, 80)
    for r, i in enumerate(its, 1):
        for c, (v, f) in enumerate([(i["no"], C), (i["name"], C), (i["domain"] or "-", C), (i["key"], C), (GR[i["grade"]], gf[i["grade"]]), (i["p"], pc), (i["r"], n3),
                                    (i["rc"], n3), (i["rd"], n3), (i["D"], n3), (i["var"], n3), (i["aid"], n3), (i["omit"], pc),
                                    (" / ".join(x[1] + ": " + x[2] for x in i["flags"]), L)]):
            ws.write(r, c, "-" if v is None else v, f)
    n = len(its); ws.autofilter(0, 0, n, 13)
    cf = lambda c, cr, v, f: ws.conditional_format(1, c, n, c, {"type": "cell", "criteria": cr, "value": v, "format": f, "stop_if_true": True})
    cf(5, "<", T["p_low"], red); cf(5, "<", T["p_warn"], yel); cf(5, ">", T["p_high"], yel)
    ws.conditional_format(1, 6, n, 6, {"type": "formula", "criteria": "=AND(ISNUMBER($G2),$G2<%g,MIN($F2,1-$F2)*%d>=4.5)" % (T["r_low"], s["N"]), "format": red, "stop_if_true": True})
    cf(6, "<", T["r_warn"], yel); cf(6, ">=", T["r_good"], grn); cf(12, ">", T["omit"], yel)
    if s["alpha"] is not None:
        cf(11, ">", s["alpha"] + T["alpha_k"] / s["K"], yel)
    if not res["domains"]:
        ws.set_column(2, 2, None, None, {"hidden": True}); ws.set_column(8, 8, None, None, {"hidden": True})

    ws = wb.add_worksheet("선지분석"); ws.freeze_panes(1, 3)
    hd = ["번호", "문항", "정답"]
    for g in ("선택률", "총점 상관", "상위 27%", "하위 27%"):
        hd += ["%s번\n%s" % (o, g) for o in res["options"]]
    hd += ["중복 마킹", "무응답", "기타"]
    for c, h in enumerate(hd):
        ws.write(0, c, h, H)
    ws.set_row(0, 34); ws.set_column(0, len(hd), 9.5)
    kp, kn = F(num_format="0.0%", bold=True, bg_color="#DCE9F8", **b), F(num_format="0.000", bold=True, bg_color="#DCE9F8", **b)
    for r, i in enumerate(its, 1):
        ws.write(r, 0, i["no"], C); ws.write(r, 1, i["name"], C); ws.write(r, 2, i["key"], C); c = 3
        for k in ("p", "r", "hi", "lo"):
            for o in i["opts"]:
                v = o[k]; ws.write(r, c, "-" if v is None else v, (kn if o["key"] else n3) if k == "r" else (kp if o["key"] else pc)); c += 1
        for k in ("multi", "omit", "other"):
            ws.write(r, c, i[k], pc); c += 1

    dn = list(det["dtot"]); ws = wb.add_worksheet("응시자점수"); ws.freeze_panes(1, 1); ws.set_column(0, 0, 16); ws.set_column(1, 3 + len(dn), 13); ws.set_row(0, 34)
    for c, h in enumerate(["응시자", "총점\n(원점수)", "총점\n(100점)", "총점\n백분위"] + [d + "\n(100점)" for d in dn]):
        ws.write(0, c, h, H)
    for r, (a, t) in enumerate(zip(det["ids"], det["total"].tolist()), 1):
        ws.write(r, 0, a, C); ws.write(r, 1, t, i0); ws.write(r, 2, t / s["K"] * 100, n1); ws.write(r, 3, det["pct"][r - 1], n1)
        for c, d in enumerate(dn, 4):
            ws.write(r, c, det["dtot"][d][r - 1] / det["dk"][d] * 100, n1)

    ws = wb.add_worksheet("채점결과"); ws.freeze_panes(1, 2); ws.set_column(0, 0, 16)
    for c, h in enumerate(["응시자", "총점"] + [i["name"] for i in its]):
        ws.write(0, c, h, H)
    for r, (a, t, row) in enumerate(zip(det["ids"], det["total"].tolist(), det["S"].tolist()), 1):
        ws.write(r, 0, a); ws.write_row(r, 1, [t] + row)

    if (res.get("irt") or {}).get("on"):
        _irt_sheets(wb, res, det, dict(H=H, C=C, L=L, n3=n3, n2=F(num_format="0.00", **b), pc=pc, i0=i0, note=note, gf=gf, n1=n1))

    ws = wb.add_worksheet("판정기준"); ws.hide_gridlines(2); ws.set_column(0, 0, 22); ws.set_column(1, 1, 12); ws.set_column(2, 2, 90)
    for c, h in enumerate(("항목", "수준", "기준")):
        ws.write(0, c, h, H)
    r = 1
    for a, g, m in criteria(res):
        ws.write(r, 0, a, L); ws.write(r, 1, GR[g], gf[g]); ws.write(r, 2, m, L); r += 1
    ws.write(r + 1, 0, "판정은 통계 신호에 따른 분류이며, 최종 판단은 문항 내용 검토와 함께 해야 합니다.", note)
    wb.close()
    return bio.getvalue()


def _irt_sheets(wb, res, det, f):
    D, its = res["irt"], res["items"]; S = D["scales"]; w = lambda ws, r, c, v, k: ws.write(r, c, "-" if v is None else v, f[k])

    ws = wb.add_worksheet("IRT요약"); ws.set_row(0, 34); ws.set_column(0, 0, 22); ws.set_column(1, 9, 12); ws.set_column(10, 11, 70)
    for c, h in enumerate(["척도", "모형", "분석 문항", "가정 점검", "RMSEA", "CFI", "능력 추정\n신뢰도", "가장 정확한\n능력(θ)", "의존 의심\n문항 쌍", "모형과\n어긋난 문항", "설명", "제외 문항"]):
        ws.write(0, c, h, f["H"])
    for r, s in enumerate(S, 1):
        ex = ", ".join("%s(%s)" % (its[n - 1]["name"], t) for n, t in s["excluded"]) or "-"
        w(ws, r, 0, s["name"], "L"); w(ws, r, 1, D["label"], "C"); w(ws, r, 2, s["k"], "i0"); g = s.get("level")
        ws.write(r, 3, "-" if g is None else ("가정에 맞음", "참고용", "사용 주의")[g], f["C"] if g is None else f["gf"][g])
        for c, k, q in ((4, "rmsea", "n3"), (5, "cfi", "n3"), (6, "rel", "n3"), (7, "peak", "n2"), (8, "ndep", "i0"), (9, "nmis", "i0")):
            w(ws, r, c, s.get(k), q)
        w(ws, r, 10, " ".join(s["msg"] if s["ok"] else [s["why"]]), "L"); w(ws, r, 11, ex, "L")
    r = len(S) + 2; cr = D["crit"]
    for t in D["notes"] + ["가정에 맞음: RMSEA %.2f 이하이고 CFI %.2f 이상. 사용 주의: RMSEA %.2f 초과이거나 CFI %.2f 미만. 그 사이는 참고용입니다." % (*cr["ok"], *cr["bad"]),
                           "능력은 응시자 평균을 0, 표준편차를 1로 둔 값입니다. 척도가 다르면 숫자를 서로 비교할 수 없습니다.", "백분위는 이 시험 응시자 중 자기보다 능력이 낮은 사람의 비율(%)입니다. 능력이 같은 사람은 절반만 셉니다.", "모형과 어긋남: S-X² p값 %g 미만이고 어긋난 크기 %g 이상. Rasch에서 모형보다 변별이 높아 어긋난 문항은 따로 표시하고 세지 않습니다." % (cr["px"], cr["gap"]), "척도 상수 1.7은 곱하지 않았습니다. 무응답과 중복 마킹은 오답으로 계산했습니다."]:
        ws.write(r, 0, t, f["note"]); r += 1

    ws = wb.add_worksheet("IRT문항"); ws.freeze_panes(1, 3); ws.set_row(0, 34); ws.set_column(0, 0, 22); ws.set_column(1, 11, 11); ws.set_column(12, 12, 50)
    for c, h in enumerate(["척도", "번호", "문항", "정답률", "변별도(a)", "a 표준오차", "난이도(b)", "b 표준오차", "S-X²", "자유도", "p", "어긋난 크기", "비고"]):
        ws.write(0, c, h, f["H"])
    r = 1
    for s in S:
        ex = {n: t for n, t in s["excluded"]}; it = {i["no"]: i for i in s.get("items", [])}
        for n in sorted(list(ex) + list(it)):
            i = it.get(n, {}); w(ws, r, 0, s["name"], "L"); w(ws, r, 1, n, "C"); w(ws, r, 2, its[n - 1]["name"], "C"); w(ws, r, 3, its[n - 1]["p"], "pc")
            for c, k in enumerate(("a", "sa", "b", "sb"), 4):
                w(ws, r, c, i.get(k), "n3")
            for c, (k, q) in enumerate((("sx", "n2"), ("df", "i0"), ("px", "n3"), ("gap", "n3")), 8):
                w(ws, r, c, i.get(k), q)
            w(ws, r, 12, "제외: " + ex[n] if n in ex else ", ".join(i["notes"]), "L"); r += 1
    ws.autofilter(0, 0, max(1, r - 1), 12)
    _item_chart(wb, res, f)

    ws = wb.add_worksheet("IRT능력"); ws.freeze_panes(1, 2); ws.set_row(0, 34); ws.set_column(0, 0, 16); ws.set_column(1, 1 + 3 * len(S), 13)
    for c, h in enumerate(["응시자", "총점\n(원점수)"] + [S[k]["name"] + t for k in det["irt"] for t in ("\n능력(θ)", "\n표준오차", "\n백분위")]):
        ws.write(0, c, h, f["H"])
    cols = [v.tolist() for k in det["irt"] for v in det["irt"][k]]
    for r, (a, t) in enumerate(zip(det["ids"], det["total"].tolist()), 1):
        ws.write(r, 0, a, f["C"]); ws.write(r, 1, t, f["i0"])
        for c, v in enumerate(cols, 2):
            ws.write(r, c, v[r - 1], f["n3" if (c - 2) % 3 < 2 else "n1"])


def _item_chart(wb, res, f):
    """문항을 고르면 선지 선택률(CTT)과 문항반응곡선(IRT)이 함께 바뀌는 시트. 수식의 계산값도 넣어 미리보기에서도 그래프가 보인다"""
    import irt
    from xlsxwriter.utility import xl_col_to_name as nm
    D, its, op = res["irt"], res["items"], res["options"]; q = "문항그래프"; ws = wb.add_worksheet(q); ws.hide_gridlines(2)
    ws.set_column(0, 0, 14); ws.set_column(1, 1, 26); ws.set_column(2, 60, 9)
    S = D["scales"]; A = [(s, i) for s in S if s["ok"] for i in s["items"]]; G = len(A[0][0]["group"]); n = len(A); T, Q, X = 60, 10, 21      # T: 자료 표, Q: 곡선 값, X: 그래프 값이 시작하는 자리
    key = lambda s, i: "%s / %s" % (s["name"], its[i["no"] - 1]["name"])
    cand = [k for k, (s, i) in enumerate(A) if s is S[D["first"]]]; k0 = next((k for k in cand if A[k][1]["mis"]), cand[0]); s0, i0 = A[k0]; c0 = its[i0["no"] - 1]

    def choice(it):                                 # 집단별 (정답 선택률, 오답 선지별 선택률). 정답 선지의 오답 칸은 비워 선을 그리지 않는다
        z = lambda v: "#N/A" if v is None else v
        ok = [z(None if any(o["g"][g] is None for o in it["opts"]) else min(1, 1 if it["key"] == "전원정답" else sum(o["g"][g] for o in it["opts"] if o["key"]))) for g in range(4)]
        return ok + ["#N/A" if o["key"] or not o["p"] else z(v) for o in it["opts"] for v in o["g"]]
    info = lambda i: (lambda c: [c["p"], c["r"], GR[c["grade"]], i["a"], i["b"], ", ".join(i["notes"])])(its[i["no"] - 1])
    pick = wb.add_format(dict(font_name="맑은 고딕", font_size=12, bold=True, bg_color="#FFF6D6", border=1, border_color="#D9B84A"))
    ws.write(0, 0, "문항 선택", f["H"]); ws.write(0, 1, key(s0, i0), pick); ws.data_validation(0, 1, 0, 1, dict(validate="list", source="=$A$%d:$A$%d" % (T + 1, T + n)))
    ws.write(0, 3, "노란 칸을 눌러 문항을 고르면 두 그래프가 바뀝니다. 왼쪽은 점수 집단별 선지 선택률(CTT), 오른쪽은 문항반응곡선(IRT)입니다.", f["note"])
    lb = ["정답률", "변별도(총점 상관)", "CTT 판정", "IRT 변별도(a)", "IRT 난이도(b)", "IRT 비고"]; fm = ["pc", "n3", "C", "n3", "n3", "L"]; g4 = ("하", "중하", "중상", "상")
    hd = ["척도 / 문항"] + lb + ["능력%d" % (k + 1) for k in range(G)] + ["정답률%d" % (k + 1) for k in range(G)] + ["%s %s" % (o, g) for o in ["정답"] + ["%s번" % o for o in op] for g in g4]
    ws.write(T - 2, 0, "그래프에 쓰는 자료입니다. 지우지 마세요.", f["note"])
    for c, h in enumerate(hd):
        ws.write(T - 1, c, h, f["H"])

    def put(r, c, v, k):
        ws.write_formula(r, c, "=NA()", f[k], v) if v == "#N/A" else ws.write(r, c, "-" if v is None else v, f[k])
    for r, (s, i) in enumerate(A, T):
        ws.write_string(r, 0, key(s, i), f["C"])
        for c, (v, k) in enumerate(list(zip(info(i), fm)) + [(v, "n3") for v in s["group"] + i["obs"]] + [(v, "pc") for v in choice(its[i["no"] - 1])], 1):
            put(r, c, v, k)
    ix = lambda c: "INDEX($%s$%d:$%s$%d,$B$2)" % (nm(c), T + 1, nm(c), T + n)
    ws.write(1, 0, "자료 순서", f["H"]); ws.write_formula(1, 1, "=MATCH($B$1,$A$%d:$A$%d,0)" % (T + 1, T + n), f["i0"], k0 + 1)
    for k, (h, v) in enumerate(zip(lb, info(i0))):
        ws.write(2 + k, 0, h, f["H"]); ws.write_formula(2 + k, 1, "=" + ix(1 + k) + ('&""' if fm[k] in "CL" else ""), f[fm[k]], "-" if v is None else v)
    for c, h in ((0, "능력(θ)"), (1, "모형"), (X, "집단 능력"), (X + 1, "실제 정답률")):
        ws.write(Q - 1, c, h, f["H"])
    for r, g in enumerate(D["grid"], Q):
        ws.write(r, 0, g, f["n2"]); ws.write_formula(r, 1, "=1/(1+EXP(-$B$6*(A%d-$B$7)))" % (r + 1), f["pc"], float(irt.prob([i0["a"]], [i0["b"]], g)[0, 0]))
    for k in range(G):
        ws.write_formula(Q + k, X, "=" + ix(7 + k), f["n2"], s0["group"][k]); ws.write_formula(Q + k, X + 1, "=" + ix(7 + G + k), f["pc"], i0["obs"][k])
    e = Q + len(D["grid"]) - 1; Y = Q + G + 2; v0 = choice(c0); ws.write(Y - 1, X, "점수 집단", f["H"])
    for g in range(4):
        ws.write(Y + g, X, g4[g], f["C"])
    for k, o in enumerate(["정답"] + ["%s번" % o for o in op]):
        ws.write(Y - 1, X + 1 + k, o, f["H"])
        for g in range(4):
            ws.write_formula(Y + g, X + 1 + k, "=" + ix(7 + 2 * G + 4 * k + g), f["pc"], v0[4 * k + g])
    font = dict(size=13); ax = lambda t: dict(name=t, min=0, max=1, major_unit=.25, num_format="0%", major_gridlines=dict(visible=True, line=dict(color="#E1E5EA")))
    ct = wb.add_chart({"type": "line"})
    for k in list(range(1, len(op) + 1)) + [0]:       # 정답 선을 맨 위에 그린다
        col = "#3B6CF6" if not k else ("#F2683C", "#12A594", "#B14FC9", "#D99A00", "#E0457B", "#64748B", "#7C9A1E", "#A0552D", "#3AA0C4", "#374151")[(k - 1) % 10]
        ct.add_series(dict(name=[q, Y - 1, X + 1 + k], categories=[q, Y, X, Y + 3, X], values=[q, Y, X + 1 + k, Y + 3, X + 1 + k], values_data=[None if v == "#N/A" else v for v in v0[4 * k:4 * k + 4]], line=dict(color=col, width=3.5 if not k else 1.75), marker=dict(type="circle", size=8 if not k else 5, fill=dict(color=col), border=dict(color=col))))
    ct.set_title(dict(name="점수 집단별 선택률 (CTT)", name_font=font)); ct.set_legend(dict(position="bottom")); ct.set_size(dict(width=560, height=400)); ct.set_x_axis(dict(name="점수 집단")); ct.set_y_axis(ax("선택률")); ct.show_na_as_empty_cell()
    ch = wb.add_chart({"type": "scatter", "subtype": "smooth_with_markers"})
    ch.add_series(dict(name="모형", categories=[q, Q, 0, e, 0], values=[q, Q, 1, e, 1], line=dict(color="#3B6CF6", width=2.75), marker=dict(type="none")))
    ch.add_series(dict(name="실제 정답률", categories=[q, Q, X, Q + G - 1, X], values=[q, Q, X + 1, Q + G - 1, X + 1], line=dict(none=True), marker=dict(type="circle", size=8, fill=dict(color="#1B2340"), border=dict(color="#1B2340"))))
    ch.set_title(dict(name="문항반응곡선 (IRT)", name_font=font)); ch.set_legend(dict(position="bottom")); ch.set_size(dict(width=560, height=400))
    ch.set_x_axis(dict(name="능력(θ)", min=-4, max=4, major_unit=1, crossing=-4, num_format="0", major_gridlines=dict(visible=False))); ch.set_y_axis(dict(ax("정답률"), crossing=-4))
    ws.insert_chart(2, 3, ct); ws.insert_chart(2, 12, ch); ws.freeze_panes(1, 0); ws.set_landscape(); ws.print_area(0, 0, 24, 20); ws.fit_to_pages(1, 1)


def criteria(res):
    T, s = res["T"], res["summary"]
    return [("정답 점검", 2, "오답 선지를 상위 27%% 집단이 정답보다 많이 고르거나, 오답 선지의 총점 상관이 정답보다 높으면서 우연 수준(%.3f)을 넘음" % s["rsig"]),
            ("변별도 판단 보류", 1, "오답자(또는 정답자)가 5명 미만이면서 변별도가 %.2f 미만이거나 계산할 수 없음" % T["r_warn"]),
            ("변별도", 2, "문항-총점 상관이 %.2f 미만" % T["r_low"]), ("변별도", 1, "문항-총점 상관이 %.2f 이상 %.2f 미만" % (T["r_low"], T["r_warn"])),
            ("정답률", 2, "%.0f%% 미만" % (T["p_low"] * 100)), ("정답률", 1, "%.0f%% 이상 %.0f%% 미만, 또는 %.0f%% 초과" % (T["p_low"] * 100, T["p_warn"] * 100, T["p_high"] * 100)),
            ("신뢰도 저해", 1, "문항 제거 시 신뢰도가 전체 신뢰도 + %g/문항 수(= %.4f)를 넘음" % (T["alpha_k"], (s["alpha"] or 0) + T["alpha_k"] / s["K"])),
            ("무응답", 1, "무응답률 %.0f%% 초과" % (T["omit"] * 100)), ("양호", 0, "위 조건에 하나도 해당하지 않음")]


def template_xlsx():
    """입력 양식: 입력 시트에는 예시를 두지 않고, 열 전체를 텍스트로 지정해 값만 붙여넣어도 그대로 유지된다"""
    bio, wb, F = _book()
    H = F(bold=True, bg_color="#E8EDF3", align="center", num_format="@"); T = F(align="center", num_format="@"); W = F(text_wrap=True, valign="top")
    N = 200
    note = dict(number_stored_as_text="A1:XFD1048576")
    ws = wb.add_worksheet("응답"); ws.freeze_panes(1, 1); ws.set_column(0, 0, 14, T); ws.set_column(1, 400, 5.5, T); ws.ignore_errors(note)
    ws.write_string(0, 0, "수험번호", H)
    for j in range(N):
        ws.write_number(0, j + 1, j + 1, H)
    ws = wb.add_worksheet("정답"); ws.freeze_panes(1, 0); ws.set_column(0, 1, 12, T); ws.set_column(2, 2, 22, T); ws.set_column(3, 400, 5.5, T); ws.ignore_errors(note)
    for c, h in enumerate(("문항", "정답", "영역")):
        ws.write_string(0, c, h, H)
    for j in range(N):
        ws.write_number(j + 1, 0, j + 1, T)
    ws = wb.add_worksheet("작성방법"); ws.hide_gridlines(2); ws.set_column(0, 0, 96)
    for r, t in enumerate(["1. ‘응답’ 시트의 A2 칸을 누르고 수험번호와 응답을 붙여넣으세요. 수험번호가 없으면 B2부터 응답만 붙여넣습니다.",
                           "2. ‘정답’ 시트의 B2 칸부터 정답을 세로로 붙여넣으세요. 가로 한 줄로 붙여넣어도 인식합니다.",
                           "3. 붙여넣을 때는 ‘값만 붙여넣기’를 권합니다. 셀 서식은 분석에 영향을 주지 않습니다.",
                           "4. 문항번호는 200번까지 적혀 있습니다. 남는 번호는 지우지 않아도 되고, 200문항이 넘으면 이어서 붙여넣으면 됩니다.",
                           "5. 응답은 1~9 숫자 또는 A~J 문자입니다. 무응답은 빈칸, 중복 마킹은 2,3처럼 쉼표로 적습니다.",
                           "6. 복수정답은 2,3처럼 적고, 전원 정답 처리한 문항은 ‘전원정답’이라고 적습니다.",
                           "7. 영역(예: 의사소통능력)은 선택 항목입니다. 비워 두면 전체 기준으로만 분석합니다."]):
        ws.write(r, 0, t, W)
    ws = wb.add_worksheet("예시"); ws.set_column(0, 0, 14, T); ws.set_column(1, 20, 5.5, T); ws.set_column(14, 14, 16, T); ws.ignore_errors(note)
    ws.write(0, 0, "‘응답’ 시트 예시"); ws.write(0, 12, "‘정답’ 시트 예시")
    ws.write_row(1, 0, ["수험번호", 1, 2, 3, 4, 5], H); ws.write_row(1, 12, ["문항", "정답", "영역"], H)
    for r, (i, v) in enumerate((("26001", "23142"), ("26002", "23 42"), ("26003", "21142")), 2):
        ws.write_string(r, 0, i, T)
        for j, x in enumerate(v):
            if x != " ":
                ws.write_number(r, j + 1, int(x), T)
    for j, k in enumerate("23142"):
        ws.write_row(j + 2, 12, [j + 1, int(k), "의사소통능력" if j < 3 else "수리능력"], T)
    wb.close()
    return bio.getvalue()
