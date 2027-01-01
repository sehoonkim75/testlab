# -*- coding: utf-8 -*-
"""모의 응답 자료와 예시 결과를 만든다. 실제 응시자 자료는 사용하지 않는다."""
import io, os, sys
import numpy as np, openpyxl
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import engine, export

rng = np.random.default_rng(20261223)
N, K = 240, 45
dom = ["의사소통능력"] * 15 + ["수리능력"] * 15 + ["문제해결능력"] * 15
theta = rng.normal(size=N)
a = rng.uniform(.6, 1.6, K); b = rng.normal(-1.0, .8, K); key = rng.integers(1, 5, K)
a[6], a[21] = 0.02, -0.35                       # 변별이 되지 않는 문항과 역변별 문항
P = 1 / (1 + np.exp(-a * (theta[:, None] - b)))
wb = openpyxl.load_workbook(io.BytesIO(export.template_xlsx()))
ws, wk = wb["응답"], wb["정답"]
for j in range(K):
    wk.cell(j + 2, 2).value = int(key[j]) if j != 32 else int(key[j] % 4 + 1)      # 33번: 정답표 오류 상황
    wk.cell(j + 2, 3).value = dom[j]
for i in range(N):
    ws.cell(i + 2, 1).value = "모의%03d" % (i + 1)
    for j in range(K):
        if rng.random() < .004:
            continue                               # 무응답
        ok = rng.random() < P[i, j]
        ws.cell(i + 2, j + 2).value = int(key[j]) if ok else int(rng.choice([o for o in range(1, 5) if o != key[j]]))
p = os.path.join(HERE, "모의자료_240명_45문항.xlsx")
wb.save(p)
with open(p, "rb") as f:
    cfg, data = engine.detect(engine.read_book(p, f.read()))
res, det = engine.analyze(data, cfg["items"], cfg["options"], title="모의 자료 문항분석 보고서", source=os.path.basename(p), target=70.0, irt_mode="auto")
with open(os.path.join(HERE, "모의자료_문항분석보고서.html"), "wb") as f:
    f.write(export.report_html(res))
print(cfg["persons"], cfg["n"], cfg["notes"], res["summary"]["m100"], res["summary"]["alpha"], res["summary"]["grades"])
print([(i["no"], [x[1] for x in i["flags"]]) for i in res["items"] if i["grade"] == 2])
