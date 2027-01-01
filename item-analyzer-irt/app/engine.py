# -*- coding: utf-8 -*-
"""문항분석 엔진(CTT): 파일 읽기 → 구조 자동 인식 → 지표 계산 → 양호도 판정"""
import csv, io, re, unicodedata
import numpy as np

DEFAULT_T = dict(p_low=0.20, p_warn=0.40, p_high=0.95, r_low=0.10, r_warn=0.20,
                 r_good=0.30, alpha_k=0.5, omit=0.05)
CIRC = {c: str(i + 1) for i, c in enumerate("①②③④⑤⑥⑦⑧⑨")}
OLD_EX = {"2314213421", "2314213423", "2114213421", "2314243421", "1314213121", "2324213421"}
ALLKEY = {"*", "ALL", "전원", "전원정답", "모두정답"}


class UserError(Exception):
    pass


def norm(v):
    """셀 값을 비교 가능한 문자열로 통일 (1, 1.0, '1', '①' → '1')"""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = unicodedata.normalize("NFKC", str(v)).replace("\u200b", "").strip().lstrip("'")
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    s = "".join(CIRC.get(c, c) for c in s)
    return s


def code(v):
    s = norm(v).upper()
    return s[:-1].strip() if re.fullmatch(r"[1-9]\s*번", s) else s


def is_single(s):
    return len(s) == 1 and (s in "123456789" or "A" <= s <= "J")


def split_multi(s):
    p = [x for x in re.split(r"[,/;|\s·]+", s) if x]
    return p if len(p) > 1 and all(is_single(x) for x in p) else None


# ---------------------------------------------------------------- 파일 읽기
def read_book(name, data):
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    if ext in ("csv", "txt", "tsv"):
        for enc in ("utf-8-sig", "cp949", "utf-16"):
            try:
                text = data.decode(enc)
                break
            except UnicodeError:
                continue
        else:
            raise UserError("CSV 파일의 문자 인코딩을 읽을 수 없습니다. 엑셀(.xlsx)로 저장한 뒤 다시 시도해 주세요.")
        first = text.split("\n", 1)[0]
        delim = "\t" if first.count("\t") > first.count(",") else ","
        return {"CSV": list(csv.reader(io.StringIO(text), delimiter=delim))}
    if ext not in ("xlsx", "xlsm", "xls", "xlsb"):
        raise UserError("지원하지 않는 파일입니다. xlsx, xlsm, xls, xlsb, csv 파일을 넣어 주세요.")
    from python_calamine import CalamineWorkbook
    try:
        wb = CalamineWorkbook.from_filelike(io.BytesIO(data))
        names = wb.sheet_names
        low = [n.lower() for n in names]
        out = {}
        for n in names:
            if n.lower() == "process" and "raw" in low:   # 기존 양식의 수식 전용 시트는 읽지 않음
                continue
            out[n] = wb.get_sheet_by_name(n).to_python(skip_empty_area=False)
    except Exception as e:
        raise UserError("엑셀 파일을 열 수 없습니다. 암호가 걸려 있거나 손상된 파일인지 확인해 주세요. (%s)" % e)
    if not any(out.values()):
        raise UserError("파일에 데이터가 없습니다.")
    return out


# ---------------------------------------------------------------- 정답표 인식
RE_KEY = re.compile(r"^(정답|답안?|key|answer|정답\s*번호)\s*(\(.*\))?$", re.I)
RE_ITEM = re.compile(r"^(문항|문항\s*번호|문항명|번호|item|no\.?)\s*(\(.*\))?$", re.I)
RE_DOM = re.compile(r"^(영역|영역명|과목|하위영역|평가영역|domain|area)\s*(\(.*\))?$", re.I)


def cell(rows, r, c):
    return norm(rows[r][c]) if 0 <= r < len(rows) and 0 <= c < len(rows[r]) else ""


def find_key(rows, sheet):
    items, kr = _find_key(rows, sheet)
    if items:
        while items and not items[-1]["key"]:      # 번호만 있고 정답이 없는 끝부분
            items.pop()
    if (not items or len(items) < 3) and re.search(r"정답|key|answer", sheet, re.I):
        # 정답을 가로 한 줄로 붙여넣은 경우
        best, lead = [], False
        for q in range(1, min(len(rows), 12)):
            row = [code(x) for x in rows[q]]
            c = 0
            while c < len(row):
                n = c
                while n < len(row) and key_parts(row[n]):
                    n += 1
                if n - c > max(3, len(best)):
                    best = row[c:n]; lead = c == 0 and row[0] == str(q)
                c = n + 1
        if best and not is_seq(best):
            return [dict(name=str(i + 1), key=k, domain="", lead=lead) for i, k in enumerate(best)], None
    return (items or None), kr


def is_seq(vals):
    """1,2,3… 처럼 번호를 매긴 줄인지"""
    d = [int(v) for v in vals if v.isdigit()]
    return len(d) >= 3 and len(d) >= .8 * len([v for v in vals if v]) and all(b - a == 1 for a, b in zip(d, d[1:]))


def _find_key(rows, sheet):
    R = min(len(rows), 12)
    for r in range(R):
        for c in range(min(len(rows[r]), 12)):
            if not RE_KEY.match(cell(rows, r, c)):
                continue
            right = sum(1 for x in rows[r][c + 1:] if norm(x))
            below = sum(1 for q in range(r + 1, len(rows)) if cell(rows, q, c))
            labels = [cell(rows, r, k) for k in range(min(len(rows[r]), 12))]
            vertical = any(RE_ITEM.match(x) or RE_DOM.match(x) for x in labels) or below > right
            if vertical and below >= 2:
                ic = next((k for k, x in enumerate(labels) if RE_ITEM.match(x)), None)
                dc = next((k for k, x in enumerate(labels) if RE_DOM.match(x)), None)
                items = []
                for q in range(r + 1, len(rows)):
                    k = code(rows[q][c]) if c < len(rows[q]) else ""
                    nm = cell(rows, q, ic) if ic is not None else ""
                    if not k and not nm:
                        break
                    items.append(dict(name=nm or str(len(items) + 1), key=k,
                                      domain=cell(rows, q, dc) if dc is not None else ""))
                return items, None
            if right >= 2:
                s = next(k for k in range(c + 1, len(rows[r])) if cell(rows, r, k))
                ir = next((q for q in range(R) if q != r and any(RE_ITEM.match(cell(rows, q, k)) for k in range(c + 1))), None)
                dr = next((q for q in range(min(len(rows), 12)) if q != r and any(RE_DOM.match(cell(rows, q, k)) for k in range(c + 1))), None)
                items = []
                for k in range(s, len(rows[r])):
                    ky = code(rows[r][k])
                    nm = cell(rows, ir, k) if ir is not None else ""
                    if not ky and not nm:
                        break
                    items.append(dict(name=nm or str(len(items) + 1), key=ky,
                                      domain=cell(rows, dr, k) if dr is not None else ""))
                return items, r
    # 라벨 없는 3행 구조(문항명 / 정답 / 영역)
    body = [r for r in rows if any(norm(x) for x in r)]
    if re.search(r"정답|key|answer", sheet, re.I) and 1 <= len(body) <= 4:
        kr = 0 if len(body) == 1 else 1
        n = max(i for i, x in enumerate(body[kr]) if norm(x)) + 1 if any(norm(x) for x in body[kr]) else 0
        g = lambda q, k: norm(body[q][k]) if q < len(body) and k < len(body[q]) else ""
        return [dict(name=(g(0, k) if kr else "") or str(k + 1), key=g(kr, k).upper(), domain=g(2, k)) for k in range(n)], None
    return None, None


# ---------------------------------------------------------------- 응답 시트 인식
RE_ID = re.compile(r"(id|수험|성명|이름|응시|사번|번호|연번|순번|name|^no\.?$)", re.I)


def col_run(rows):
    """응답 열 구간 (시작, 값이 있는 길이, 머리글만 있는 열까지 포함한 길이)"""
    b = _col_run(rows, 1)
    if len(rows) < 80:                             # 인원이 적으면 제목 줄 영향이 커서 시작 행을 바꿔 본다
        for h in range(2, min(6, len(rows))):
            q = _col_run(rows, h)
            if q[1] > b[1]:
                b = q
    return b


def _col_run(rows, h):
    W = max((len(r) for r in rows), default=0)
    body = rows[h:]
    step = max(1, len(body) // 600)
    sample = body[::step]
    ok, full, idlike = [], [], set()
    for c in range(W):
        vals = [code(r[c]) for r in sample if c < len(r)]
        vals = [v for v in vals if v]
        head = cell(rows, 0, c)
        good = sum(1 for v in vals if is_single(v) or v == "0" or split_multi(v))
        resp = bool(vals) and good / len(vals) >= 0.9
        if resp and RE_ID.search(head):
            idlike.add(c); resp = False
        full.append(resp); ok.append(resp or (not vals and bool(head) and bool(ok) and ok[-1]))
    best = (0, 0, 0)
    c = 0
    while c < W:
        if ok[c]:
            e = c
            while e < W and ok[e]:
                e += 1
            n = max(k for k in range(c, e) if full[k]) - c + 1
            if n > best[1]:
                best = (c, n, e - c)
            c = e
        c += 1
    if best[0] - 1 in idlike and len(body) > 9:
        # 수험번호 칸까지 응답을 붙여넣은 경우: 값이 연번이 아니라 응답이면 문항으로 본다
        v = [code(r[best[0] - 1]) for r in sample if best[0] - 1 < len(r)]
        if not is_seq(v) and len(set(v)) < len(v) * .5:
            best = (best[0] - 1, best[1] + 1, best[2] + 1)
    return best


def head_rows(rows, cols):
    """맨 위의 머리글·제목·빈 줄 수와, 문항명으로 쓸 행"""
    n, name = 0, None
    for r in range(min(8, len(rows) - 1)):
        v = [code(rows[r][c]) if c < len(rows[r]) else "" for c in cols]
        x = [k for k in v if k]
        left = any(norm(k) for k in rows[r][:cols[0]])
        first = next((norm(k) for k in rows[r] if norm(k)), "")
        good = sum(1 for k in x if is_single(k) or k == "0" or split_multi(k))
        hd = (not x and (not left or bool(RE_ID.search(first)))) or (bool(x) and (good < .5 * len(x) or (is_seq(v) and x[0] == "1")))
        if not hd:
            break
        n = r + 1
        if x and (len(x) > 1 or len(cols) == 1):
            name = r
    return n, name


def simple(n):
    return re.sub(r"문항|번|^q|^item|\s|\.", "", n.lower())


def detect(book, over=None, key_book=None):
    over = over or {}
    notes = []
    real = {n: r for n, r in book.items() if not re.match(r"예시|작성\s*방법", n)}
    book = real or book
    keys = {}
    for src, bk in (("key", key_book), ("main", book)):
        for n, rows in (bk or {}).items():
            it, kr = find_key(rows, n) if rows else (None, None)
            if it:
                keys[(src, n)] = (it, kr)
        if keys:
            break
    if key_book and not any(k[0] == "key" for k in keys):
        raise UserError("정답표 파일에서 ‘정답’ 행 또는 열을 찾지 못했습니다. 입력 양식의 ‘정답’ 시트 형식을 참고해 주세요.")

    runs = {n: col_run(rows) for n, rows in book.items() if len(rows) > 1}
    if not runs or max(v[1] for v in runs.values()) < 2:
        if "응답" in book and not any(norm(x) for q in book["응답"][1:] for x in q):
            raise UserError("‘응답’ 시트가 비어 있습니다. 머리글 아래(2행)부터 응답 값을 붙여넣고 저장한 뒤 다시 열어 주세요.")
        raise UserError("응답 데이터를 찾지 못했습니다. 행은 응시자, 열은 문항이고 값은 1~9 또는 A~J인 시트가 필요합니다.")
    sheet = over.get("sheet")
    if sheet not in book:
        sheet = max(runs, key=lambda n: ((bool(re.search(r"raw|응답|response", n, re.I))) and runs[n][1] > 1, runs[n][1] * len(book[n])))
    rows = book[sheet]
    start, length, ext = runs.get(sheet, (0, 0, 0))
    items, key_row, key_sheet = [], None, ""
    if keys:
        pref = sorted(keys, key=lambda k: k[1] == sheet)[0]
        items, key_row = keys[pref]
        key_sheet = pref[1]
        if pref[0] == "main" and pref[1] != sheet or pref[0] == "key":
            key_row = None
    lead = bool(items) and items[0].pop("lead", False)
    for i in items:
        i.pop("lead", None)
    if lead and len(items) == length + 1:          # 양식의 문항번호 ‘1’ 옆에 정답을 가로로 붙여넣은 경우
        items = [dict(i, name=str(k + 1)) for k, i in enumerate(items[1:])]
    if over.get("start") is not None:
        start = int(over["start"])
        length = ext = max((len(r) for r in rows), default=0) - start
    if over.get("n"):
        n = int(over["n"])
    elif items:
        n = min(len(items), max(length, ext))
        if length > len(items):
            notes.append("!응답 시트의 %d열 중 정답표에 있는 %d문항만 사용합니다. 정답이 빠진 문항이 없는지 확인하세요." % (length, len(items)))
        elif n < len(items):
            notes.append("!정답표는 %d문항인데 응답 열은 %d개뿐입니다. 정답표와 응답 파일이 맞는지 확인하세요." % (len(items), length))
    else:
        n = length
    if n < 2:
        raise UserError("문항이 2개 이상이어야 분석할 수 있습니다.")
    cols = list(range(start, start + n))
    nh, hr = head_rows(rows, cols)
    heads = [cell(rows, hr, c) if hr is not None else "" for c in range(start, start + max(length, n))]
    if heads and RE_ID.search(heads[0]):           # 수험번호 칸부터 응답이 들어온 경우 머리글은 쓰지 않음
        heads = [""] * len(heads)
    head_vals = [h for h in heads[:n] if h]
    has_head = over.get("header")
    if has_head is None:
        has_head = nh > 0
    elif has_head and not nh:
        nh, hr = 1, 0
        heads = [cell(rows, 0, c) for c in range(start, start + max(length, n))]
    elif not has_head:
        nh, hr = 0, None
    if has_head and items and over.get("n") is None and over.get("start") is None:
        hm = [simple(h) for h in heads]
        kn = [simple(i["name"]) for i in items]
        if kn != hm[:len(kn)] and len(set(kn)) == len(kn) and all(hm.count(k) == 1 for k in kn):
            cols = [start + hm.index(k) for k in kn]
            notes.append("정답표와 응답 시트의 문항 순서가 달라, 문항명을 기준으로 맞추었습니다.")
        elif len(set(kn) & set(hm)) and any(h and h != k for k, h in zip(kn[:n], hm[:n])):
            notes.append("!정답표와 응답 시트의 문항명이 일부 다릅니다. 순서대로 연결했으니 확인하세요.")
    names = heads[:n] if has_head and all(heads[:n]) else [str(i + 1) for i in range(n)]
    items = [dict(items[i]) if i < len(items) else dict(name=names[i], key="", domain="") for i in range(n)]
    if not any(i["key"] for i in items):
        notes.append("!정답을 찾지 못했습니다. 정답표 파일을 추가하거나 아래 표에 정답을 붙여넣으세요.")

    # 응시자 행
    f = nh
    skip = {key_row} if key_row is not None and key_sheet == sheet else set()
    ridx = [r for r in range(f, len(rows)) if r not in skip]
    M = [[code(rows[r][c]) if c < len(rows[r]) else "" for c in cols] for r in ridx]
    ex = [k for k, r in enumerate(ridx) if any(re.fullmatch(r"예시\d+", norm(x)) for x in rows[r][:start]) and "".join(M[k]) in OLD_EX]
    if ex and len(ex) < len(ridx):                 # 이전 양식의 예시 행이 남은 경우
        M = [m for k, m in enumerate(M) if k not in ex]; ridx = [r for k, r in enumerate(ridx) if k not in ex]
        notes.append("양식에 남아 있던 예시 %d행은 제외했습니다." % len(ex))
    dm = [i["domain"] for i in items]
    if n != 10 and [d for d in dm if d] and dm[:10] == (["의사소통능력"] * 5 + ["수리능력"] * 5)[:n] and not any(dm[10:]):
        for i in items:
            i["domain"] = ""
        notes.append("양식에 남아 있던 예시 영역은 제외했습니다.")
    while M and not any(M[-1]):
        # 끝의 빈 행 (ID가 있으면 결시자로 남김)
        if any(norm(x) for x in rows[ridx[-1]][:start]):
            break
        M.pop(); ridx.pop()
    if not M:
        raise UserError("응시자 행이 없습니다.")
    idc = next((c for c in range(start) if any(RE_ID.search(cell(rows, q, c)) for q in range(nh)) and any(cell(rows, r, c) for r in ridx[:20])), None)
    if idc is None:
        idc = next((c for c in range(start) if sum(1 for r in ridx if cell(rows, r, c)) > len(ridx) * .5), None)
    ids = [cell(rows, r, idc) if idc is not None else str(i + 1) for i, r in enumerate(ridx)]
    A = np.array(M, dtype=object)
    vals, cnt = np.unique(A.astype(str), return_counts=True)
    fr = dict(zip(vals.tolist(), cnt.tolist()))
    tot = sum(v for k, v in fr.items() if k) or 1
    if set(k for k in fr if k) <= {"0", "1"}:
        notes.append("!이미 0/1로 채점된 자료로 보입니다. 선지 분석을 하려면 채점 전 원응답(1~4 등)이 필요합니다.")
    elif fr.get("0"):
        notes.append("‘0’으로 입력된 %s건은 무응답으로 처리합니다." % format(fr["0"], ","))
    kset = {x for i in items for x in key_parts(i["key"]) or ()}
    opts = sorted({k for k, v in fr.items() if is_single(k) and v / tot >= 0.001} | {k for k in kset if is_single(k)})
    odd = {k: v for k, v in fr.items() if k and k != "0" and k not in opts and not split_multi(k)}
    if odd:
        notes.append("!선지 범위를 벗어난 값 %s건(%s)은 오답으로 처리하고 ‘기타’로 집계합니다." % (
            format(sum(odd.values()), ","), ", ".join(list(odd)[:5])))
    multi = sum(v for k, v in fr.items() if split_multi(k))
    if multi:
        notes.append("중복 마킹 %s건은 오답으로 처리하고 따로 집계합니다." % format(multi, ","))
    blank = int((np.isin(A.astype(str), ["", "0"])).all(axis=1).sum())
    if blank:
        notes.append("모든 문항이 무응답인 응시자 %d명은 분석에서 제외합니다. (설정에서 변경 가능)" % blank)
    dup = len(ids) - len(set(ids))
    if idc is not None and dup:
        notes.append("!응시자 식별번호가 중복된 행이 %d건 있습니다." % dup)
    cfg = dict(sheet=sheet, sheets=list(book), start=start, n=n, header=bool(has_head), keySheet=key_sheet,
               persons=len(M), items=items, options=opts, blank=blank, notes=notes)
    return cfg, dict(A=A.astype(str), ids=ids)


def key_parts(k):
    k = code(k)
    if not k:
        return None
    if k.replace(" ", "") in ALLKEY:
        return ("*",)
    if is_single(k):
        return (k,)
    return tuple(split_multi(k) or ()) or None


# ---------------------------------------------------------------- 분석
def corr(x, y):
    x = x - x.mean(); y = y - y.mean()
    d = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / d) if d > 1e-12 else None


def alpha(S):
    k = S.shape[1]
    if k < 2 or S.shape[0] < 2:
        return None
    vt = S.sum(1).var(ddof=1)
    return float(k / (k - 1) * (1 - S.var(axis=0, ddof=1).sum() / vt)) if vt > 0 else None


def rnd(x, d=6):
    return None if x is None or x != x else round(float(x), d)


def percentile(v):
    """백분위: 자기보다 낮은 응시자의 비율(%). 값이 같은 응시자는 절반만 낮은 것으로 센다"""
    _, k, n = np.unique(np.round(np.asarray(v, float), 6), return_inverse=True, return_counts=True)
    return ((np.cumsum(n) - n / 2) / n.sum() * 100)[np.ravel(k)]


def tcrit(v):
    """양측 95% t 임계값 근사"""
    z = 1.959964
    return z + (z ** 3 + z) / (4 * v) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * v * v)


def analyze(data, items, options, T=None, exclude_blank=True, title="", source="", target=None, show_ids=False, irt_mode=None):
    """irt_mode: None이면 IRT를 붙이지 않는다. auto, off, 1PL, 2PL이면 res["irt"]와 det["irt"]에 결과를 넣는다"""
    t = dict(DEFAULT_T); t.update({k: float(v) for k, v in (T or {}).items() if k in t})
    A, ids = data["A"], np.array(data["ids"], dtype=object)
    if target is not None and not 0 < target <= 100:
        raise UserError("목표 평균은 0보다 크고 100 이하인 점수로 입력해 주세요.")
    options = [code(o) for o in options if code(o)]
    if len(options) < 2 or len(options) > 10 or not all(is_single(o) for o in options):
        raise UserError("선지는 1~9 또는 A~J 중 2~10개로 입력해 주세요.")
    if len(items) != A.shape[1]:
        raise UserError("문항 수와 정답 수가 다릅니다.")
    parts = [key_parts(i["key"]) for i in items]
    bad = [items[i]["name"] for i, p in enumerate(parts) if not p or (p != ("*",) and any(x not in options for x in p))]
    if bad:
        raise UserError("정답이 비어 있거나 선지 범위를 벗어난 문항이 있습니다: " + ", ".join(bad[:15]) + (" 외 %d개" % (len(bad) - 15) if len(bad) > 15 else ""))
    empty = np.isin(A, ["", "0"])
    if exclude_blank:
        keep = ~empty.all(axis=1)
        A, ids, empty = A[keep], ids[keep], empty[keep]
    N, K = A.shape
    if N < 5:
        raise UserError("응시자가 5명 이상이어야 분석할 수 있습니다. (현재 %d명)" % N)
    S = np.zeros((N, K))
    for j, p in enumerate(parts):
        S[:, j] = 1 if p == ("*",) else np.isin(A[:, j], p)
    total = S.sum(1)
    if total.var() == 0:
        raise UserError("모든 응시자의 총점이 같아 변별도를 계산할 수 없습니다. 정답표를 확인해 주세요.")
    al = alpha(S)
    v = S.var(axis=0, ddof=1)
    # 상·하위 27% (경계 동점자 포함 → 자료 순서에 영향받지 않음)
    m = max(1, int(round(N * .27)))
    so = np.sort(total)
    lo, hi = total <= so[m - 1], total >= so[N - m]
    # 점수 4집단
    q = np.quantile(total, [.25, .5, .75])
    grp = np.searchsorted(q, total, side="left")
    G = [grp == g for g in range(4)]
    doms = [i.get("domain", "").strip() for i in items]
    dn = list(dict.fromkeys(d for d in doms if d))
    if len(dn) and "" in doms:
        dn.append("(영역 미지정)"); doms = [d or "(영역 미지정)" for d in doms]
    dtot = {d: S[:, [j for j in range(K) if doms[j] == d]].sum(1) for d in dn}
    out = []
    for j in range(K):
        x = S[:, j]
        allok = parts[j] == ("*",)
        rest = np.delete(S, j, 1)
        aid = alpha(rest) if K > 2 else None
        ol = []
        for o in options:
            ind = (A[:, j] == o).astype(float)
            ol.append(dict(o=o, key=allok or o in parts[j], p=rnd(ind.mean()), r=rnd(corr(ind, total)),
                           hi=rnd(ind[hi].mean()), lo=rnd(ind[lo].mean()),
                           g=[rnd(ind[k].mean()) if k.any() else None for k in G]))
        mult = float(np.mean([bool(split_multi(a)) for a in A[:, j]]))
        om = float(empty[:, j].mean())
        it = dict(no=j + 1, name=items[j]["name"], key="전원정답" if allok else ",".join(parts[j]), domain=doms[j] if dn else "",
                  p=rnd(x.mean()), r=rnd(corr(x, total)), rc=rnd(corr(x, total - x)),
                  rd=rnd(corr(x, dtot[doms[j]])) if dn else None,
                  var=rnd(v[j]), D=rnd(x[hi].mean() - x[lo].mean()), aid=rnd(aid),
                  omit=rnd(om), multi=rnd(mult), other=rnd(max(0, 1 - om - mult - sum(o["p"] for o in ol))), opts=ol)
        it["flags"], it["grade"] = judge(it, al, K, t, allok, N)
        out.append(it)
    dom = []
    for d in dn:
        ix = [j for j in range(K) if doms[j] == d]
        ds = dtot[d]
        dom.append(dict(name=d, k=len(ix), m100=rnd(ds.mean() / len(ix) * 100), sd100=rnd(ds.std(ddof=1) / len(ix) * 100), mean=rnd(ds.mean()), sd=rnd(ds.std(ddof=1)), p=rnd(S[:, ix].mean()),
                        r=rnd(np.mean([out[j]["r"] for j in ix if out[j]["r"] is not None] or [np.nan])), alpha=rnd(alpha(S[:, ix])),
                        rt=rnd(corr(ds, total)), n=[sum(out[j]["grade"] == g for j in ix) for g in (0, 1, 2)]))
    sd = total.std(ddof=1)
    z = (total - total.mean()) / total.std()
    hist = [int(((total == s)).sum()) for s in range(K + 1)]
    summ = dict(N=N, K=K, opts=len(options), mean=rnd(total.mean()), sd=rnd(sd), median=rnd(np.median(total)), min=int(total.min()),
                max=int(total.max()), alpha=rnd(al), sem=rnd(sd * np.sqrt(max(0, 1 - al))) if al is not None else None,
                p=rnd(S.mean()), r=rnd(np.mean([i["r"] for i in out if i["r"] is not None])),
                skew=rnd((z ** 3).mean()), kurt=rnd((z ** 4).mean() - 3), omit=rnd(empty.mean()),
                grades=[sum(i["grade"] == g for i in out) for g in (0, 1, 2)],
                nhi=int(hi.sum()), nlo=int(lo.sum()), ng=[int(k.sum()) for k in G],
                excluded=len(data["ids"]) - N)
    c = 100 / K
    m, half = total.mean() * c, tcrit(N - 1) * sd * c / np.sqrt(N)
    summ.update(target=target, m100=rnd(m), sd100=rnd(sd * c), med100=rnd(np.median(total) * c), min100=rnd(total.min() * c), max100=rnd(total.max() * c),
                ci=[rnd(max(0, m - half)), rnd(min(100, m + half))], nge=int((total * c >= target - 1e-9).sum()) if target is not None else None, rsig=rnd(1.645 / np.sqrt(N)))
    rank = np.argsort(-total, kind="stable")
    scores = total[rank].astype(int).tolist()
    res = dict(title=title or "문항분석 보고서", source=source, summary=summ, scores=scores, ids=ids[rank].tolist() if show_ids else None, hist=hist, items=out, domains=dom,
               options=options, T=t)
    det = dict(S=S.astype(int), total=total.astype(int), ids=ids.tolist(), dtot={d: v.astype(int).tolist() for d, v in dtot.items()}, dk={d["name"]: d["k"] for d in dom}, pct=percentile(total).tolist())
    if irt_mode:
        import irt
        res["irt"], det["irt"] = irt.analyze(S, out, irt_mode)
        if show_ids:                               # 보고서의 응시자별 표: 이름과 같은 순서로 (능력, 백분위)
            res["irt"]["who"] = {str(k): [[rnd(v[0][i], 2), rnd(v[2][i], 1)] for i in rank] for k, v in det["irt"].items()}
    return res, det


MINN = 5      # 오답자(또는 정답자)가 이보다 적으면 변별도로 판정하지 않는다


def judge(it, al, K, t, allok, N):
    """판정: 0 양호 / 1 주의 / 2 검토. flags = [수준, 짧은 사유, 설명]"""
    if allok:
        return [[1, "전원정답", "전원 정답 처리된 문항으로 변별 정보가 없습니다."]], 1
    f = []
    p, r = it["p"], it["r"]
    keyr = max([o["r"] for o in it["opts"] if o["key"] and o["r"] is not None], default=None)
    khi = sum(o["hi"] for o in it["opts"] if o["key"])
    for o in it["opts"]:
        o["rev"] = 0 if o["key"] else int(o["hi"] > khi) + 2 * int(keyr is not None and o["r"] is not None and o["r"] > keyr and o["r"] > 1.645 / N ** .5)
    rev = [o for o in it["opts"] if o["rev"]]
    if rev:
        o = max(rev, key=lambda o: (o["hi"], o["r"] or 0))
        why = []
        if o["rev"] & 1:
            why.append("상위집단이 정답(%.0f%%)보다 %s번(%.0f%%)을 더 많이 골랐습니다." % (khi * 100, o["o"], o["hi"] * 100))
        if o["rev"] & 2:
            why.append("%s번의 총점 상관(%.3f)이 정답(%.3f)보다 높습니다." % (o["o"], o["r"], keyr))
        f.append([2, "정답 점검", " ".join(why) + " 정답표 오류나 복수정답 여부를 확인하세요."])
    nc = int(round(p * N)); few = min(nc, N - nc)
    if r is None:
        f.append([1, "전원 정답", "모든 응시자가 맞혀 변별도를 계산할 수 없습니다."] if nc else [2, "전원 오답", "맞힌 응시자가 없습니다. 정답표를 확인하세요."])
    elif few < MINN and r < t["r_warn"]:
        f.append([1, "변별도 판단 보류", "%s가 %d명뿐이라 변별도(%.3f)로 문항을 판단하기 어렵습니다." % ("오답자" if nc > N - nc else "정답자", few, r)])
    elif r < 0:
        f.append([2, "역변별", "점수가 낮은 응시자가 오히려 더 많이 맞혔습니다(변별도 %.3f)." % r])
    elif r < t["r_low"]:
        f.append([2, "변별도 매우 낮음", "변별도가 %.3f이며 기준은 %.2f 이상입니다." % (r, t["r_low"])])
    elif r < t["r_warn"]:
        f.append([1, "변별도 낮음", "변별도가 %.3f이며 기준은 %.2f 이상입니다." % (r, t["r_warn"])])
    if r is not None:
        if p < t["p_low"]:
            f.append([2, "매우 어려움", "정답률이 %.1f%%입니다." % (p * 100)])
        elif p < t["p_warn"]:
            f.append([1, "어려움", "정답률이 %.1f%%입니다." % (p * 100)])
        elif p > t["p_high"]:
            f.append([1, "매우 쉬움", "정답률이 %.1f%%입니다." % (p * 100)])
    if it["aid"] is not None and al is not None and it["aid"] > al + t["alpha_k"] / K:
        f.append([1, "신뢰도 저해", "이 문항을 빼면 신뢰도가 높아집니다(%.3f → %.3f)." % (al, it["aid"])])
    if it["omit"] > t["omit"]:
        f.append([1, "무응답 많음", "무응답이 %.1f%%입니다." % (it["omit"] * 100)])
    f.sort(key=lambda x: -x[0])
    return f, max([x[0] for x in f], default=0)
