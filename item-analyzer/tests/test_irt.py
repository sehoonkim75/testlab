# -*- coding: utf-8 -*-
"""IRT 회귀 시험. 기준값은 R의 mirt 1.49로 같은 자료와 같은 사전분포(log a ~ N(0, 0.5²))를 써서 구했다."""
import io, os, sys, unittest
import numpy as np, openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import engine as e, export, irt

# 문항별 (a, b, a 표준오차, b 표준오차)
MIRT = {"1PL": [(1.057, 1.178, .052, .114), (1.057, -.542, .052, .099), (1.057, .483, .052, .098), (1.057, -.493, .052, .099), (1.057, -.767, .052, .104),
                (1.057, .143, .052, .095), (1.057, .531, .052, .099), (1.057, -.373, .052, .097), (1.057, -.574, .052, .1), (1.057, .26, .052, .096)],
        "2PL": [(.889, 1.337, .141, .199), (1.222, -.494, .162, .098), (1.691, .372, .224, .077), (.711, -.667, .115, .158), (1.13, -.735, .154, .116),
                (.949, .154, .134, .104), (1.284, .472, .171, .093), (1.034, -.379, .142, .104), (1.316, -.5, .172, .094), (.552, .43, .102, .174)]}
MIRT_FIT = {"1PL": (-3731.639, .037699, .958612), "2PL": (-3707.637, 0, 1)}

# 문항별 S-X² (값, 자유도, p)
MIRT_ITEM = {"1PL": [(4.582, 6, 0.5984), (11.246, 7, 0.1282), (14.935, 7, 0.0368), (15.88, 7, 0.0262), (3.119, 7, 0.8738), (4.421, 7, 0.7302), (22.293, 7, 0.0023), (12.608, 7, 0.0823), (8.482, 7, 0.292), (27.511, 7, 0.0003)],
             "2PL": [(4.023, 6, 0.6735), (12.047, 7, 0.099), (3.305, 6, 0.7697), (5.569, 7, 0.5909), (2.474, 7, 0.9291), (3.812, 7, 0.8011), (20.742, 6, 0.002), (12.805, 7, 0.077), (5.865, 7, 0.5556), (4.306, 7, 0.7439)]}


def ref():
    g = np.random.default_rng(11); a = np.exp(g.normal(0, .35, 10)); b = g.normal(-.3, 1, 10)
    return (g.random((600, 10)) < irt.prob(a, b, g.normal(size=600))).astype(int)


def sim(N, K, seed=1, dims=1, slope=.3):
    g = np.random.default_rng(seed); a, b, t = np.exp(g.normal(0, slope, K)), g.normal(-.4, .9, K), g.normal(size=(N, dims))
    P = np.column_stack([irt.prob(a[[j]], b[[j]], t[:, j * dims // K])[:, 0] for j in range(K)])
    return (g.random((N, K)) < P).astype(int), a, b, t


def items(K, dom=None):
    return [dict(name=str(j + 1), domain=dom[j] if dom else "") for j in range(K)]


class Mirt(unittest.TestCase):
    def test_parameters_and_fit(self):
        X = ref()
        for m in ("1PL", "2PL"):
            f = irt.fit(X, m, tol=1e-6); self.assertTrue(f["converged"])
            got = np.column_stack([f["a"], f["b"], f["sa"], f["sb"]]); self.assertLess(np.abs(got - np.array(MIRT[m])).max(), .003, m)
            ll, rmsea, cfi = MIRT_FIT[m]; r = irt.fit_index(X, f); self.assertAlmostEqual(f["ll"], ll, delta=.02)
            self.assertAlmostEqual(r[0], rmsea, places=3); self.assertAlmostEqual(r[1], cfi, places=3)


    def test_item_fit(self):
        X = ref()
        for m in ("1PL", "2PL"):
            for g, w in zip(irt.item_fit(X, irt.fit(X, m, tol=1e-6)), MIRT_ITEM[m]):
                self.assertEqual(g[1], w[1]); self.assertAlmostEqual(g[0], w[0], delta=.03); self.assertAlmostEqual(g[2], w[2], delta=.002)

    def test_chi2_tail(self):
        for x, d in ((3.841459, 1), (5.991465, 2), (7.814728, 3), (18.307038, 10), (37.652484, 25)):
            self.assertAlmostEqual(irt.chi2_sf(x, d), .05, places=5)


class Rules(unittest.TestCase):
    def test_recovers_true_values(self):
        X, a, b, t = sim(3000, 40); f = irt.fit(X, "2PL")
        self.assertGreater(np.corrcoef(f["a"], a)[0, 1], .95); self.assertGreater(np.corrcoef(f["b"], b)[0, 1], .99); self.assertGreater(np.corrcoef(f["theta"], t[:, 0])[0, 1], .9)

    def test_model_follows_sample_size(self):
        run = lambda N, m: irt.analyze(sim(N, 15)[0], items(15), m)[0]
        for N, m, want in ((99, "auto", None), (100, "auto", "1PL"), (499, "auto", "1PL"), (500, "auto", "1PL"), (500, "2PL", "2PL"), (499, "2PL", "1PL"), (60, "1PL", "1PL"), (600, "1PL", "1PL"), (600, "off", None)):
            r = run(N, m); self.assertEqual(r["on"], want is not None, (N, m)); self.assertEqual(r.get("model"), want, (N, m)); self.assertTrue(r["on"] or r["why"])
        self.assertTrue(run(499, "2PL")["notes"]); self.assertTrue(run(60, "1PL")["notes"])

    def test_two_abilities_are_flagged_and_domains_shown_first(self):
        X = sim(1500, 40, dims=2)[0]; r, th = irt.analyze(X, items(40, ["가"] * 20 + ["나"] * 20))
        self.assertEqual([s["level"] for s in r["scales"]], [2, 0, 0]); self.assertEqual(r["first"], 1); self.assertEqual(sorted(th), [0, 1, 2])
        self.assertEqual(irt.analyze(sim(1500, 40)[0], items(40))[0]["scales"][0]["level"], 0)

    def test_dependent_pair_is_found(self):
        X = sim(1500, 20)[0]; X[:, 5] = np.where(np.random.default_rng(3).random(1500) < .7, X[:, 4], X[:, 5])
        s = irt.analyze(X, items(20))[0]["scales"][0]; self.assertEqual(s["dep"][0][:2], [5, 6])

    def test_misfit_item_is_flagged(self):
        self.assertLessEqual(sum(irt.analyze(sim(1500, 30, seed=k)[0], items(30), "2PL")[0]["scales"][0]["nmis"] for k in range(6)), 6)      # 정상 문항 180개 중 오표시
        X, _, _, t = sim(1500, 30)
        X[:, 9] = np.random.default_rng(4).random(1500) < np.where(t[:, 0] > .8, .8, .25)      # 계단처럼 뛰는 문항
        s = irt.analyze(X, items(30), "2PL")[0]["scales"][0]; i = s["items"][9]; self.assertTrue(i["mis"]); self.assertIn(irt.MIS, i["notes"])

    def test_rasch_misfit_direction(self):
        g = np.random.default_rng(8); a = np.ones(30); a[3], a[7] = .2, 3; X = (g.random((2000, 30)) < irt.prob(a, g.normal(0, .8, 30), g.normal(size=2000))).astype(int)
        s = irt.analyze(X, items(30))[0]["scales"][0]; lo, hi = s["items"][3], s["items"][7]
        self.assertTrue(lo["mis"] and not lo["over"]); self.assertIn("변별 낮음", lo["notes"][0]); self.assertTrue(hi["over"] and not hi["mis"]); self.assertEqual(hi["notes"][0], irt.OVER)

    def test_percentile(self):
        self.assertEqual(e.percentile([10, 20, 20, 30]).tolist(), [12.5, 50, 50, 87.5])
        X = sim(800, 25)[0]; r, th = irt.analyze(X, items(25)); np.testing.assert_allclose(th[0][2], e.percentile(X.sum(1)))      # Rasch: 총점 순위와 같다
        s = r["scales"][0]; self.assertEqual([p for p, _ in s["pct"]], list(irt.PCT)); self.assertEqual(sorted(s["cdf"]), s["cdf"])

    def test_result_does_not_depend_on_row_order(self):
        X = sim(700, 20)[0]; q = np.random.default_rng(2).permutation(700); a, b = (irt.analyze(Y, items(20))[0]["scales"][0] for Y in (X, X[q]))
        np.testing.assert_allclose([i["obs"] for i in a["items"]], [i["obs"] for i in b["items"]], atol=.0011); np.testing.assert_allclose(a["group"], b["group"], atol=.0011)

    def test_two_pl_is_suggested_only_when_it_helps(self):
        X = sim(2000, 30, slope=1)[0]; s = irt.analyze(X, items(30))[0]["scales"][0]; self.assertGreater(s["level"], s["alt"]["level"]); self.assertTrue(any("설정에서 2PL" in m for m in s["msg"]))
        s = irt.analyze(sim(1500, 40, dims=2)[0], items(40))[0]["scales"][0]; self.assertEqual(s["alt"]["level"], 2); self.assertFalse(any("설정에서 2PL" in m for m in s["msg"]))

    def test_unusable_items_are_excluded(self):
        X = sim(600, 20)[0]; X[:, 0] = 1; X[:, 1] = 0; X[:, 2] = 1 - X[:, 2]
        r, _ = irt.analyze(X, items(20, ["가"] * 17 + ["나"] * 3)); s = r["scales"][0]
        self.assertEqual(s["excluded"], [[1, "전원 정답"], [2, "전원 오답"], [3, "역변별"]]); self.assertNotIn(3, [i["no"] for i in s["items"]])
        self.assertFalse(r["scales"][2]["ok"]); self.assertTrue(r["scales"][2]["why"])

    def test_no_usable_scale(self):
        r, th = irt.analyze(sim(300, 4)[0], items(4)); self.assertFalse(r["on"]); self.assertTrue(r["why"]); self.assertEqual(th, {})

    def test_many_items_skip_fit(self):
        s = irt.analyze(sim(300, 110)[0], items(110))[0]["scales"][0]; self.assertIsNone(s["level"]); self.assertIsNone(s["rmsea"]); self.assertTrue(s["ok"])


class Engine(unittest.TestCase):
    def test_ctt_unchanged_and_exports(self):
        X = sim(300, 24)[0]; d = dict(A=np.where(X == 1, "1", "2").astype(object), ids=["응시%d" % i for i in range(300)])
        it = [dict(name=str(j + 1), key="1", domain="가" if j < 12 else "나") for j in range(24)]
        a, da = e.analyze(d, it, ["1", "2", "3"]); b, db = e.analyze(d, it, ["1", "2", "3"], irt_mode="auto")
        self.assertNotIn("irt", a); r = b.pop("irt"); self.assertEqual(a, b); b["irt"] = r
        w = openpyxl.load_workbook(io.BytesIO(export.result_xlsx(b, db))); self.assertEqual(w["IRT능력"].max_row, 301); self.assertEqual(w["IRT문항"].max_row, 49)
        c = w["문항그래프"]; self.assertEqual(len(c._charts), 2); self.assertIn(c["B1"].value, [c.cell(61 + k, 1).value for k in range(48)])
        self.assertNotIn("IRT요약", openpyxl.load_workbook(io.BytesIO(export.result_xlsx(a, da))).sheetnames)
        h = export.report_html(b).decode("utf-8"); self.assertIn('"irt"', h); self.assertNotIn("응시299", h); self.assertIn("문항반응곡선", h)
        self.assertEqual([c.value for c in w["IRT능력"][1]][4], "전체\n백분위"); self.assertEqual(w["응시자점수"]["D1"].value, "총점\n백분위")
        n, dn = e.analyze(d, it, ["1", "2", "3"], irt_mode="auto", show_ids=True); k = dn["ids"].index(n["ids"][5]); self.assertAlmostEqual(n["irt"]["who"]["0"][5][1], dn["irt"][0][2][k], delta=.051); self.assertNotIn("who", r)


if __name__ == "__main__":
    unittest.main()
