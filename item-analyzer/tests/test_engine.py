# -*- coding: utf-8 -*-
"""분석 엔진 회귀 시험.  실행: python -m unittest discover -s tests -v   (openpyxl 필요)

기존 엑셀 양식과 대조하려면 환경변수 LEGACY_XLSX에 파일 경로를 지정한다. 지정하지 않으면 그 시험은 건너뛴다.
"""
import io, os, statistics as st, sys, unittest
import numpy as np, openpyxl, xlsxwriter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import engine as e, export


def sim(N, K, o, seed=3):
    rng = np.random.default_rng(seed + N + K)
    key = [int(x) for x in rng.integers(1, o + 1, K)]
    th, b = rng.normal(size=N), rng.normal(size=K) - .3
    R = [[key[j] if rng.random() < 1 / (1 + np.exp(-(1.3 * th[i] - b[j]))) else int(rng.integers(1, o + 1)) for j in range(K)] for i in range(N)]
    return key, R, ["26%05d" % (i + 1) for i in range(N)]


def put(ws, r, c, rows):
    for i, l in enumerate(rows):
        for j, v in enumerate(l):
            ws.cell(r + i, c + j).value = v


def xlsx(sheets):
    bio = io.BytesIO(); wb = xlsxwriter.Workbook(bio, {"in_memory": True})
    for n, rows in sheets.items():
        ws = wb.add_worksheet(n)
        for i, r in enumerate(rows):
            for j, v in enumerate(r):
                if v not in ("", None):
                    ws.write(i, j, v)
    wb.close()
    return bio.getvalue()


def run(data, name="t.xlsx", key=None, **k):
    cfg, d = e.detect(e.read_book(name, data), None, e.read_book(*key) if key else None)
    res, det = e.analyze(d, cfg["items"], cfg["options"], **k)
    return cfg, res, det


V = lambda K: [[v] for v in K]
WITH = lambda I, R: [[i] + r for i, r in zip(I, R)]


class Paste(unittest.TestCase):
    """입력 양식에 여러 방식으로 값만 붙여넣어도 같은 결과가 나와야 한다"""
    def case(self, N, K, o, fill, dom=0):
        key, R, I = sim(N, K, o)
        wb = openpyxl.load_workbook(io.BytesIO(export.template_xlsx())); fill(wb["응답"], wb["정답"], key, R, I)
        b = io.BytesIO(); wb.save(b); cfg, res, det = run(b.getvalue())
        self.assertEqual((cfg["persons"], cfg["n"], len(res["domains"])), (N, K, dom))
        self.assertAlmostEqual(res["summary"]["mean"], sum(a == k for r in R for a, k in zip(r, key)) / N, places=5)

    def test_id_and_vertical_key(self): self.case(300, 90, 4, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, R)), put(k, 2, 2, V(K))))
    def test_no_id_from_b(self): self.case(300, 40, 5, lambda a, k, K, R, I: (put(a, 2, 2, R), put(k, 2, 2, V(K))))
    def test_no_id_from_a(self): self.case(300, 40, 5, lambda a, k, K, R, I: (put(a, 2, 1, R), put(k, 2, 2, V(K))))
    def test_header_at_a1(self): self.case(300, 40, 5, lambda a, k, K, R, I: (put(a, 1, 1, [["응시번호"] + ["문항%d" % (j + 1) for j in range(40)]] + WITH(I, R)), put(k, 2, 2, V(K))))
    def test_header_at_a2(self): self.case(300, 40, 5, lambda a, k, K, R, I: (put(a, 2, 1, [["응시번호"] + list(range(1, 41))] + WITH(I, R)), put(k, 2, 2, V(K))))
    def test_key_horizontal(self):
        for c in (1, 2):
            self.case(300, 40, 4, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, R)), put(k, 2, c, [K])))
    def test_small(self): self.case(30, 5, 4, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, R)), put(k, 2, 2, V(K))))
    def test_more_items_than_template(self): self.case(200, 250, 5, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, R)), put(k, 2, 2, V(K))))
    def test_text_numbers(self): self.case(300, 30, 4, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, [[" %d" % v if v % 2 else chr(0xff10 + v) for v in r] for r in R])), put(k, 2, 2, [["%d번" % v] for v in K])))
    def test_domains(self): self.case(300, 30, 4, lambda a, k, K, R, I: (put(a, 2, 1, WITH(I, R)), put(k, 2, 1, [[j + 1, v, "국어" if j < 15 else "영어"] for j, v in enumerate(K)])), 2)


class Files(unittest.TestCase):
    def test_key_order_is_matched_by_name(self):
        key, R, I = sim(300, 40, 5); h = ["수험번호"] + ["문항%d" % (j + 1) for j in range(40)]; p = np.random.default_rng(1).permutation(40)
        A = [h] + WITH(I, R)
        x = run(xlsx({"응답": A, "정답": [["문항", "정답"]] + [[j + 1, key[j]] for j in range(40)]}))[1]
        y = run(xlsx({"응답": A, "정답": [["문항", "정답"]] + [[int(j) + 1, key[j]] for j in p]}))[1]
        self.assertAlmostEqual(x["summary"]["alpha"], y["summary"]["alpha"], places=9)

    def test_csv_cp949_with_separate_key(self):
        key, R, I = sim(200, 30, 4); t = "\n".join(",".join(map(str, r)) for r in [["수험번호"] + list(range(1, 31))] + WITH(I, R))
        c = run(t.encode("cp949"), "r.csv", ("k.csv", ("문항,정답\n" + "\n".join("%d,%d" % (j + 1, k) for j, k in enumerate(key))).encode("cp949")))[0]
        self.assertEqual((c["persons"], c["n"]), (200, 30))

    def test_multi_key_allpass_and_absent(self):
        key, R, I = sim(60, 12, 4); R[0] = [None] * 12; R[1][3] = "1,2"; key[0], key[1] = "1,2", "전원정답"
        c, r, _ = run(xlsx({"응답": [["번호"] + list(range(1, 13))] + WITH(I, R), "정답": [["문항", "정답"]] + [[j + 1, k] for j, k in enumerate(key)]}))
        self.assertEqual((r["summary"]["excluded"], r["summary"]["N"]), (1, 59)); self.assertEqual(r["items"][1]["p"], 1.0)
        self.assertAlmostEqual(r["items"][0]["p"], sum(q[0] in (1, 2) for q in R[1:]) / 59, places=5); self.assertGreater(r["items"][3]["multi"], 0)

    def test_errors(self):
        self.assertRaises(e.UserError, e.read_book, "a.xlsx", b"abc")
        self.assertRaises(e.UserError, lambda: e.detect(e.read_book("t.xlsx", export.template_xlsx())))


class Stats(unittest.TestCase):
    """엔진과 따로 짠 순수 파이썬 계산으로 지표를 대조한다"""
    def test_against_plain_python(self):
        N, K = 150, 20; key, R, I = sim(N, K, 4)
        _, r, _ = run(xlsx({"응답": [["수험번호"] + list(range(1, K + 1))] + WITH(I, R), "정답": [["문항", "정답"]] + [[j + 1, k] for j, k in enumerate(key)]}))
        S = [[int(a == k) for a, k in zip(q, key)] for q in R]; T = [sum(q) for q in S]; col = list(zip(*S))
        al = lambda C: len(C) / (len(C) - 1) * (1 - sum(map(st.variance, C)) / st.variance([sum(q) for q in zip(*C)]))
        self.assertAlmostEqual(r["summary"]["alpha"], al(col), places=5); self.assertAlmostEqual(r["summary"]["sd"], st.stdev(T), places=5)
        m = round(N * .27); so = sorted(T); lo = [i for i in range(N) if T[i] <= so[m - 1]]; hi = [i for i in range(N) if T[i] >= so[N - m]]
        for j, i in enumerate(r["items"]):
            c = col[j]
            self.assertAlmostEqual(i["p"], st.mean(c), places=5); self.assertAlmostEqual(i["r"], st.correlation(c, T), places=5)
            self.assertAlmostEqual(i["rc"], st.correlation(c, [t - x for t, x in zip(T, c)]), places=5)
            self.assertAlmostEqual(i["aid"], al(col[:j] + col[j + 1:]), places=5)
            self.assertAlmostEqual(i["D"], sum(c[q] for q in hi) / len(hi) - sum(c[q] for q in lo) / len(lo), places=5)

    def test_wrong_key_is_flagged(self):
        N, K = 400, 30; key, R, I = sim(N, K, 4); true = key[4]; key[4] = true % 4 + 1
        _, r, _ = run(xlsx({"응답": [["수험번호"] + list(range(1, K + 1))] + WITH(I, R), "정답": [["문항", "정답"]] + [[j + 1, k] for j, k in enumerate(key)]}))
        self.assertIn("정답 점검", [f[1] for f in r["items"][4]["flags"]]); self.assertEqual(r["items"][4]["grade"], 2)

    def test_judge_boundaries(self):
        T = e.DEFAULT_T
        def g(p, r, N=1000, aid=.8, omit=0.0):
            o = [dict(o="1", key=True, p=p, r=r, hi=.9, lo=.1), dict(o="2", key=False, p=1 - p, r=None if r is None else -abs(r), hi=.1, lo=.9)]
            return e.judge(dict(p=p, r=r, aid=aid, omit=omit, opts=o), .8, 50, T, False, N)[1]
        for a, want in (((.6, .35), 0), ((.6, .20), 0), ((.6, .199), 1), ((.6, .10), 1), ((.6, .099), 2), ((.6, -.01), 2), ((.4, .3), 0), ((.399, .3), 1), ((.2, .3), 1),
                        ((.199, .3), 2), ((.95, .3), 0), ((.951, .3), 1), ((1.0, None), 1), ((0.0, None), 2)):
            self.assertEqual(g(*a), want, a)
        self.assertEqual(g(.9, .02, N=30), 1)          # 오답자 3명: 판단 보류
        self.assertEqual(g(.6, .35, aid=.811), 1); self.assertEqual(g(.6, .35, omit=.051), 1)

    def test_exports(self):
        key, R, I = sim(80, 10, 4)
        _, r, d = run(xlsx({"응답": [["수험번호"] + list(range(1, 11))] + WITH(I, R), "정답": [["문항", "정답"]] + [[j + 1, k] for j, k in enumerate(key)]}), title="</script><b>제목", target=60.0)
        h = export.report_html(r).decode("utf-8"); self.assertNotIn("</script><b>", h); self.assertNotIn(I[0], h)
        self.assertIn("응시자점수", openpyxl.load_workbook(io.BytesIO(export.result_xlsx(r, d))).sheetnames)


@unittest.skipUnless(os.environ.get("LEGACY_XLSX"), "LEGACY_XLSX가 없어 기존 양식 대조를 건너뜀")
class Legacy(unittest.TestCase):
    def test_parity(self):
        p = os.environ["LEGACY_XLSX"]
        with open(p, "rb") as f:
            _, r, _ = run(f.read(), p)
        w = openpyxl.load_workbook(p, data_only=True)["CTT_IA"]
        self.assertAlmostEqual(r["summary"]["alpha"], w.cell(7, 3).value, places=5)
        for j, i in enumerate(r["items"]):
            for k, row in (("p", 4), ("r", 5), ("var", 6), ("aid", 8)):
                self.assertAlmostEqual(i[k], w.cell(row, j + 3).value, places=5, msg="%s번 %s" % (i["no"], k))


if __name__ == "__main__":
    unittest.main()
