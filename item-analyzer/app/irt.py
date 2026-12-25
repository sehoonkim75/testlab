# -*- coding: utf-8 -*-
"""문항반응이론(IRT) 분석: 1PL·2PL 모수 추정, 가정 점검, 능력 추정. numpy만 사용한다.

추정은 주변최대우도(MML-EM)이며 능력 분포는 평균 0, 표준편차 1인 정규분포로 둔다.
모형은 P(θ) = 1 / (1 + exp(-a(θ - b)))이고 척도 상수 1.7은 곱하지 않는다.
"""
import math
import numpy as np
from engine import percentile

N_MIN, N_2PL = 100, 500          # 자동 실행 최소 인원, 2PL 최소 인원
K_MIN, K_FIT = 5, 100            # 한 척도의 최소 문항 수, 적합도(M2)를 계산하는 최대 문항 수
PRIOR_SD = .5                    # 2PL 변별도의 사전분포: log a ~ N(0, 0.5²)
MODES = ("auto", "off", "1PL", "2PL")
LABEL = {"1PL": "Rasch(1PL)", "2PL": "2PL"}
TH = np.linspace(-6, 6, 61)
WT = np.exp(-TH * TH / 2); WT /= WT.sum()
GRID = np.linspace(-4, 4, 41)
FIT_OK, FIT_BAD = (.05, .90), (.08, .80)      # (RMSEA, CFI) 적합 / 부적합 경계
A_LOW, B_FAR, SE_HIGH, Q3_CUT = .35, 3.0, .5, .20
P_MIS, D_MIS = .01, .03           # 문항이 모형과 어긋난다고 볼 S-X²의 p값과 어긋난 크기
MIS, OVER = "모형과 어긋남", "모형보다 변별 높음"
PCT = (5, 10, 25, 50, 75, 90, 95)


def prob(a, b, th):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return 1 / (1 + np.exp(-np.outer(np.atleast_1d(th), a) + a * b))


def _posterior(U, a, d):
    """응답 유형별 능력 사후분포와 주변우도의 로그"""
    P = (1 / (1 + np.exp(-(np.outer(TH, a) + d)))).clip(1e-10, 1 - 1e-10)
    lp = U @ np.log(P / (1 - P)).T + np.log(1 - P).sum(1) + np.log(WT)
    m = lp.max(1, keepdims=True); H = np.exp(lp - m); s = H.sum(1, keepdims=True)
    return P, H / s, (np.log(s) + m)[:, 0]


def fit(X, model, maxit=500, tol=1e-4):
    """X: 응시자 × 문항 0/1 행렬. 정답률이 0이나 1인 문항은 미리 빼야 한다."""
    X = np.asarray(X, float); N, K = X.shape
    U, inv = np.unique(X, axis=0, return_inverse=True); inv = np.ravel(inv); w = np.bincount(inv).astype(float)
    p = X.mean(0); a = np.ones(K); d = np.log(p / (1 - p)) * 1.1; ok = False
    for it in range(1, maxit + 1):
        P, H, _ = _posterior(U, a, d); H = H * w[:, None]; n = H.sum(0)[:, None]; r = H.T @ U; a0, d0 = a, d
        for _ in range(8):
            P = 1 / (1 + np.exp(-(np.outer(TH, a) + d))); E = r - n * P; V = n * P * (1 - P); t = TH[:, None]
            ga, gd, haa, had, hdd = (E * t).sum(0), E.sum(0), (V * t * t).sum(0), (V * t).sum(0), V.sum(0) + 1e-9
            if model == "1PL":
                da = (ga.sum() - (had * gd / hdd).sum()) / (haa.sum() - (had ** 2 / hdd).sum()); da = np.full(K, np.clip(da, -.5, .5)); dd = (gd - had * da) / hdd
            else:
                ga = ga - (np.log(a) / PRIOR_SD ** 2 + 1) / a; haa = haa + np.maximum((1 - np.log(a)) / PRIOR_SD ** 2 - 1, 1 / PRIOR_SD ** 2) / a ** 2; q = haa * hdd - had ** 2
                da, dd = np.clip((hdd * ga - had * gd) / q, -.5, .5), np.clip((haa * gd - had * ga) / q, -1, 1)
            a, d = np.maximum(a + da, .02), d + dd
            if max(np.abs(da).max(), np.abs(dd).max()) < 1e-6:
                break
        if max(np.abs(a - a0).max(), np.abs(d - d0).max()) < tol:
            ok = True; break
    P, H, ll = _posterior(U, a, d); th = H @ TH; sd = np.sqrt(np.maximum(H @ TH ** 2 - th ** 2, 0))
    sa, sb = _errors(U, w, H, P, a, d, model)
    return dict(model=model, a=a, b=-d / a, d=d, sa=sa, sb=sb, theta=th[inv], se=sd[inv], ll=float(w @ ll), iter=it, converged=ok,
                rel=float(th[inv].var() / (th[inv].var() + (sd[inv] ** 2).mean())))


def _errors(U, w, H, P, a, d, model):
    """관측정보행렬(Louis 공식)로 구한 a, b의 표준오차. 계산할 수 없으면 nan"""
    K = len(a); Hw = H * w[:, None]; n = Hw.sum(0); R = Hw.T @ U; J = np.zeros((2 * K, 2 * K)); s = np.zeros((len(U), 2 * K))
    mom = np.zeros((3, K, K))
    for q, t in enumerate(TH):
        if n[q] < 1e-9:
            continue
        c = np.outer(P[q], R[q]); M = (U * Hw[:, q:q + 1]).T @ U - c - c.T + n[q] * np.outer(P[q], P[q])
        for k in range(3):
            mom[k] += t ** k * M
    for k in (0, 1):                                # 0: d, 1: a
        s[:, k * K:(k + 1) * K] = U * (H @ TH ** k)[:, None] - (H * TH ** k) @ P
        for l in (0, 1):
            J[k * K:(k + 1) * K, l * K:(l + 1) * K] = np.diag((n[:, None] * TH[:, None] ** (k + l) * P * (1 - P)).sum(0)) - mom[k + l]
    J += (s * w[:, None]).T @ s
    if model == "1PL":
        T = np.zeros((2 * K, K + 1)); T[:K, :K] = np.eye(K); T[K:, K] = 1
    else:
        T = np.eye(2 * K); i = np.arange(K, 2 * K); J[i, i] += ((1 - np.log(a)) / PRIOR_SD ** 2 - 1) / a ** 2
    try:
        C = T @ np.linalg.inv(T.T @ J @ T) @ T.T
    except np.linalg.LinAlgError:
        return np.full(K, np.nan), np.full(K, np.nan)
    vd, va, c, b = np.diag(C)[:K], np.diag(C)[K:], np.diag(C[:K, K:]), -d / a
    with np.errstate(invalid="ignore"):
        return np.sqrt(va), np.sqrt((vd + 2 * b * c + b * b * va) / a ** 2)


def _m2(X, a, d, model):
    """제한정보 적합도 M2 (Maydeu-Olivares & Joe): 문항 정답률과 문항 쌍의 동시 정답률을 모형 값과 비교"""
    N, K = X.shape; i, j = np.triu_indices(K, 1); M = K + len(i)
    P = 1 / (1 + np.exp(-(np.outer(TH, a) + d))).T; V = P * (1 - P)
    B = np.vstack([P, P[i] * P[j]]); E = B @ WT; X2 = X.T @ X / N; e = np.concatenate([X.mean(0), X2[i, j]]) - E
    G = (B * WT) @ B.T; at = np.zeros((K, K), int); at[i, j] = at[j, i] = K + np.arange(len(i)); at[np.arange(K), np.arange(K)] = np.arange(K)
    for k in range(K):                              # 두 적률이 문항 k를 함께 가지면 k는 한 번만 센다
        O = P.copy(); O[k] = 1; G[np.ix_(at[k], at[k])] = (O * (WT * P[k])) @ O.T
    G[np.arange(M), np.arange(M)] = E; G -= np.outer(E, E)

    def delta(t):
        D = np.zeros((M, K)); D[np.arange(K), np.arange(K)] = V @ (WT * t); r = np.arange(len(i)) + K
        D[r, i] = (V[i] * P[j]) @ (WT * t); D[r, j] = (P[i] * V[j]) @ (WT * t)
        return D
    D = [delta(np.ones_like(TH))]
    if model == "1PL":
        D.append(delta(TH).sum(1, keepdims=True))
    elif model == "2PL":
        D.append(delta(TH))
    D = np.hstack(D); S = np.linalg.solve(G, np.column_stack([e, D])); g = D.T @ S[:, 0]
    return float(N * (e @ S[:, 0] - g @ np.linalg.solve(D.T @ S[:, 1:], g))), M - D.shape[1]


def fit_index(X, f):
    X = np.asarray(X, float); N, K = X.shape
    if K > K_FIT:
        return None, None
    try:
        m, df = _m2(X, f["a"], f["d"], f["model"]); p = X.mean(0); m0, df0 = _m2(X, np.zeros(K), np.log(p / (1 - p)), "")
    except np.linalg.LinAlgError:
        return None, None
    if df < 1 or not np.isfinite(m + m0):
        return None, None
    x, x0 = max(m - df, 0), max(m0 - df0, m - df, 1e-9)
    return float(np.sqrt(x / (df * (N - 1)))), float(1 - x / x0)


def q3(X, f):
    """Q3: 능력을 뺀 잔차끼리의 상관. 평균보다 유독 높은 문항 쌍은 서로 의존할 가능성이 있다"""
    N, K = X.shape; C = np.corrcoef((X - prob(f["a"], f["b"], f["theta"])).T); i, j = np.triu_indices(K, 1); v = C[i, j]
    cut = v.mean() + max(Q3_CUT, 4 / np.sqrt(N)); k = np.flatnonzero(v > cut); k = k[np.argsort(-v[k])]
    return [(int(i[q]), int(j[q]), float(v[q])) for q in k]


def chi2_sf(x, df):
    """카이제곱 분포의 오른쪽 꼬리 확률 (자유도는 양의 정수)"""
    if x <= 0:
        return 1.0
    h = x / 2; o = df % 2      # 짝수: k = 0, 1, … / 홀수: k = 0.5, 1.5, … (모두 df/2 - 1까지)
    t = sum(math.exp(-h + v * math.log(h) - math.lgamma(v + 1)) for v in np.arange(o / 2, df / 2 - .5))
    return min(1.0, t + (math.erfc(math.sqrt(h)) if o else 0))


def item_fit(X, f):
    """문항별 적합도 S-X² (Orlando & Thissen): 총점이 같은 응시자끼리 실제 정답률과 모형의 기대 정답률을 비교한다.

    문항마다 (S-X², 자유도, p, 어긋난 크기, 기울기 차이)를 돌려준다. 어긋난 크기는 두 정답률 차이의 제곱평균제곱근에서 표집오차만큼을 뺀 값이다.
    기울기 차이(z)는 총점이 오를 때 실제 정답률이 모형보다 가파르게 오르면 양수, 완만하면 음수다."""
    X = np.asarray(X); N, K = X.shape; P = prob(f["a"], f["b"], TH); tot = X.sum(1).astype(int); n = np.bincount(tot, minlength=K + 1)

    def score(P):                                   # 능력별 총점 분포 (Lord-Wingersky)
        L = np.ones((len(TH), 1))
        for j in range(P.shape[1]):
            p = P[:, j:j + 1]; L = np.hstack([L * (1 - p), np.zeros((len(TH), 1))]) + np.hstack([np.zeros((len(TH), 1)), L * p])
        return L
    den = WT @ score(P); out = []
    for i in range(K):
        E = (WT * P[:, i]) @ score(np.delete(P, i, 1))[:, :K - 1] / den[1:K]; m = n[1:K].astype(float); O = np.bincount(tot, X[:, i], K + 1)[1:K]
        c = [[a, b, e * a] for a, b, e in zip(m, O, E)]; u = np.arange(1, K); w = m * E * (1 - E); q = u - (w * u).sum() / w.sum(); z = float(((O - m * E) * q).sum() / np.sqrt((w * q * q).sum()))
        for end in (0, -1):                         # 기대 정답자나 오답자가 1명 미만인 끝쪽 점수대는 옆과 합친다
            while len(c) > 1 and min(c[end][2], c[end][0] - c[end][2]) < 1:
                q = c.pop(end); c[end] = [u + v for u, v in zip(c[end], q)]
        k = 1
        while k < len(c):                           # 가운데에 남은 작은 칸도 합친다
            if min(c[k][2], c[k][0] - c[k][2]) < 1:
                q = c.pop(k); c[k - 1] = [u + v for u, v in zip(c[k - 1], q)]
            else:
                k += 1
        m, O, E = np.array(c).T; e = E / m; d = O / m - e; v = e * (1 - e) / m; df = len(c) - 2
        if df < 1:
            out.append((None, None, None, None, None)); continue
        x = float((d * d / v).sum()); out.append((x, df, chi2_sf(x, df), float(np.sqrt(max(0, (m * (d * d - v)).sum() / m.sum()))), z))
    return out


def _r(x, d=4):
    return None if x is None or not np.isfinite(x) else round(float(x), d)


def _level(rmsea, cfi):
    return None if rmsea is None else 0 if rmsea <= FIT_OK[0] and cfi >= FIT_OK[1] else 2 if rmsea > FIT_BAD[0] or cfi < FIT_BAD[1] else 1


def _scale(name, S, idx, items, model):
    N = len(S); keep, out = [], []
    tot = S[:, idx].sum(1)
    for j in idx:
        x = S[:, j]; rest = tot - x
        if x.min() == x.max():
            out.append([j + 1, "전원 정답" if x.max() else "전원 오답"])
        elif rest.std() > 0 and np.corrcoef(x, rest)[0, 1] < 0:
            out.append([j + 1, "역변별"])
        else:
            keep.append(j)
    if len(keep) < K_MIN:
        return dict(name=name, k=len(keep), ok=False, excluded=out, why="분석할 수 있는 문항이 %d개뿐입니다. 한 척도에 %d문항 이상이 필요합니다." % (len(keep), K_MIN)), None
    X = S[:, keep]; f = fit(X, model); a, b, th = f["a"], f["b"], f["theta"]; rmsea, cfi = fit_index(X, f); dep = q3(X, f); fx = item_fit(X, f)
    P = prob(a, b, GRID); info = (a * a * P * (1 - P)).sum(1)
    lv = _level(rmsea, cfi); msg = []; alt = None
    if not f["converged"]:
        msg.append("추정이 끝까지 수렴하지 않았습니다. 모수를 그대로 쓰지 마세요."); lv = 2
    if lv is None:
        msg.append("문항이 %d개를 넘어 모형 적합도를 계산하지 않았습니다. 영역을 나누어 확인하세요." % K_FIT if len(keep) > K_FIT else "모형 적합도를 계산하지 못했습니다.")
    elif rmsea is not None:
        one = "문항들이 하나의 능력을 " + ("같은 변별도로 " if model == "1PL" else "") + "잰다는 가정에 "
        msg.append((one + "잘 맞습니다.", one + "조금 어긋납니다. 모수를 참고용으로 보세요.", one + "맞지 않습니다. 이 척도의 모수와 능력값은 쓰지 않는 편이 안전합니다.")[lv] if f["converged"] else "")
        if model == "1PL" and lv and f["converged"] and N >= N_2PL:      # 어긋난 까닭이 변별도 차이인지, 여러 능력 때문인지 가린다
            g = fit(X, "2PL"); r2, c2 = fit_index(X, g); l2 = _level(r2, c2) if g["converged"] else 2
            if l2 is not None:
                alt = dict(level=l2, rmsea=_r(r2), cfi=_r(c2))
                msg.append("변별도를 문항마다 다르게 두는 2PL로 계산하면 ‘%s’ 수준으로 나아집니다. 설정에서 2PL을 고를 수 있습니다." % ("가정에 맞음", "참고용")[l2] if l2 < lv else "2PL로 계산해도 같은 수준이므로, 한 가지 능력만 재는 척도인지 먼저 확인하세요.")
    if dep:
        msg.append("서로 의존할 수 있는 문항 쌍이 %d개 있습니다. 지문을 공유하거나 풀이 시간이 부족했는지 확인하세요." % len(dep))
    # 능력 순으로 같은 인원씩 나눈 집단. 능력이 같은 응시자가 두 집단에 걸치면 비율대로 나누어, 자료 순서에 영향받지 않게 한다
    u, at, n = np.unique(np.round(th, 6), return_inverse=True, return_counts=True); at = np.ravel(at); G = 10 if N >= 200 else 5; hi = np.cumsum(n); cut = np.arange(G + 1) * N / G
    W = np.maximum(0, np.minimum(cut[1:, None], hi) - np.maximum(cut[:-1, None], hi - n)) * G / N; gt = W @ u
    obs = W @ (np.array([np.bincount(at, X[:, k], len(u)) for k in range(len(keep))]).T / n[:, None])
    rows = []
    for k, j in enumerate(keep):
        q = fx[k]; off = q[2] is not None and q[2] < P_MIS and q[3] >= D_MIS; over = off and model == "1PL" and q[4] > 2.58; mis = off and not over
        nt = ([MIS + ("(변별 낮음)" if model == "1PL" and q[4] < -2.58 else "")] if mis else [OVER] if over else []) + (["변별도 낮음"] if model == "2PL" and a[k] < A_LOW else []) + (["난이도가 능력 범위 밖"] if abs(b[k]) > B_FAR else []) + (["난이도 추정 불안정"] if not f["sb"][k] <= SE_HIGH else [])
        rows.append(dict(no=j + 1, name=items[j]["name"], a=_r(a[k]), sa=_r(f["sa"][k]), b=_r(b[k]), sb=_r(f["sb"][k]), p=_r(X[:, k].mean()), notes=nt, sx=_r(q[0], 2), df=q[1], px=_r(q[2]), gap=_r(q[3]), mis=mis, over=over, obs=[_r(v, 3) for v in obs[:, k]]))
    h = np.histogram(th.clip(-3.999, 3.999), bins=np.linspace(-4, 4, 17))[0]
    return dict(name=name, ok=True, k=len(keep), model=model, level=lv, rmsea=_r(rmsea), cfi=_r(cfi), msg=[m for m in msg if m], excluded=out, items=rows,
                rel=_r(f["rel"]), ll=_r(f["ll"], 2), iter=f["iter"], converged=f["converged"], group=[_r(v, 3) for v in gt], info=[_r(v) for v in info],
                hist=h.tolist(), nmis=sum(r["mis"] for r in rows), nover=sum(r["over"] for r in rows), alt=alt, pct=[[q, _r(np.quantile(np.round(th, 6), q / 100), 2)] for q in PCT], cdf=[_r((np.round(th, 6) <= g).mean() * 100, 1) for g in GRID], peak=_r(GRID[int(np.argmax(info))], 1), dep=[[keep[i] + 1, keep[j] + 1, _r(v, 3)] for i, j, v in dep[:10]], ndep=len(dep)), (th, f["se"], percentile(th))


def analyze(S, items, mode="auto"):
    """S: 채점 행렬(0/1). 결과 요약(dict)과 척도별 (능력, 표준오차, 백분위)를 돌려준다"""
    S = np.asarray(S); N, K = S.shape; res = dict(on=False, mode=mode, why="", notes=[], grid=[_r(v, 1) for v in GRID], scales=[],
                                                crit=dict(ok=FIT_OK, bad=FIT_BAD, a=A_LOW, b=B_FAR, se=SE_HIGH, px=P_MIS, gap=D_MIS))
    if mode == "off":
        res["why"] = "설정에서 IRT 분석을 사용하지 않도록 했습니다."; return res, {}
    if mode == "auto" and N < N_MIN:
        res["why"] = "응시자가 %d명입니다. %d명 미만이면 문항 모수의 오차가 커서 자동으로 계산하지 않습니다. 참고용으로 보려면 설정에서 Rasch를 고르세요." % (N, N_MIN); return res, {}
    model = "2PL" if mode == "2PL" and N >= N_2PL else "1PL"          # 자동은 총점 순위와 일치하고 적은 인원에서도 안정적인 Rasch(1PL)를 쓴다
    if mode == "2PL" and N < N_2PL:
        res["notes"].append("2PL은 응시자 %d명 이상에서 제공합니다. %d명이어서 Rasch(1PL)로 계산했습니다." % (N_2PL, N))
    if N < N_MIN:
        res["notes"].append("응시자가 %d명 미만이라 모수의 오차가 큽니다. 참고용으로만 보세요." % N_MIN)
    doms = [i.get("domain", "").strip() for i in items]; dn = list(dict.fromkeys(d for d in doms if d))
    sets = [("전체", list(range(K)))] + ([(d, [j for j in range(K) if doms[j] == d]) for d in dn] if len(dn) > 1 else [])
    th = {}
    for name, idx in sets:
        s, t = _scale(name, S, idx, items, model); res["scales"].append(s)
        if t:
            th[len(res["scales"]) - 1] = t
    if len(sets) == 1 and th and res["scales"][0]["level"] == 2:
        res["scales"][0]["msg"].append("정답표에 영역을 입력하면 영역별로 나누어 분석합니다.")
    if not th:
        res["why"] = "IRT로 분석할 수 있는 척도가 없습니다. " + res["scales"][0]["why"]; return res, {}
    res.update(on=True, model=model, label=LABEL[model])
    # 먼저 보여줄 척도: 전체가 가정에 맞지 않으면 분석된 첫 영역
    res["first"] = 0 if 0 in th and (res["scales"][0]["level"] != 2 or len(th) == 1) else next(k for k in th if k)
    return res, th
