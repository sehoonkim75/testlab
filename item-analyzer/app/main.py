# -*- coding: utf-8 -*-
"""문항분석기 3 - Windows 데스크톱 프로그램 (tkinter). 웹 서버·네트워크를 사용하지 않는다."""
import os, queue, sys, threading, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import tkinter.font as tkfont
import engine, export, irt

VERSION = "3.2.0"
LOGDIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ItemAnalyzer")
INK, SUB, LINE, SOFT, NAVY, KEY = "#1b2340", "#5a6482", "#e6e9f3", "#f6f7fc", "#1b2340", "#3b6cf6"
GN = ("양호", "주의", "검토")
GC, GB, GT = ("#16b88a", "#ffb020", "#d92c52"), ("#dff6ee", "#fff0d1", "#d92c52"), ("#0a6b50", "#7d5200", "#ffffff")
TB, TT = ("#dff6ee", "#fff0d1", "#fde4ea"), ("#0a6b50", "#7d5200", "#a81c3f")
OC = ("#f2683c", "#12a594", "#b14fc9", "#d99a00", "#e0457b", "#64748b", "#7c9a1e", "#a0552d", "#3aa0c4", "#374151")
LOW, FEW = "#b9c8f7", 60
ORG = ORT = "#c43d1f"
TH = [("p_low", "정답률 검토 (미만)"), ("p_warn", "정답률 주의 (미만)"), ("p_high", "정답률 주의 (초과)"), ("r_low", "변별도 검토 (미만)"),
      ("r_warn", "변별도 주의 (미만)"), ("r_good", "변별도 우수 표시 (이상)"), ("alpha_k", "신뢰도 저해 계수"), ("omit", "무응답 주의 (초과)")]
IRTM = (("자동", "auto"), ("Rasch", "1PL"), ("2PL", "2PL"), ("사용 안 함", "off"))
IL = ("가정에 맞음", "참고용", "사용 주의")
TYPES = [("엑셀·CSV 파일", "*.xlsx *.xlsm *.xls *.xlsb *.csv *.txt *.tsv"), ("모든 파일", "*.*")]


def log(msg):
    try:
        os.makedirs(LOGDIR, exist_ok=True)
        with open(os.path.join(LOGDIR, "error.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


def nf(v, d=2):
    if v is None:
        return "–"
    s = "%.*f" % (d, v)
    return s[1:] if s.startswith("-") and float(s) == 0 else s


def pc(v, d=1):
    return "–" if v is None else "%.*f%%" % (d, v * 100)


def col_name(n):
    s = ""; n += 1
    while n:
        n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


def col_num(s):
    s = s.strip().upper()
    if s.isdigit():
        return int(s) - 1
    if not s or len(s) > 3 or not all("A" <= c <= "Z" for c in s):
        return None
    n = 0
    for c in s:
        n = n * 26 + ord(c) - 64
    return n - 1


def ocol(i, o):
    if o["key"]:
        return KEY, ()
    k = [q["o"] for q in i["opts"] if not q["key"]].index(o["o"])
    return OC[k % len(OC)], ()


def label(i):
    return i["name"] + "번" if i["name"].isdigit() else i["name"]


class App(tk.Tk):
    def __init__(self, path=None):
        super().__init__()
        self.withdraw()
        self.s = max(1.0, self.winfo_fpixels("1i") / 96)
        fam = set(tkfont.families(self))
        self.fam = next((f for f in ("맑은 고딕", "Malgun Gothic", "Noto Sans CJK KR", "NanumGothic") if f in fam), "TkDefaultFont")
        self.title("문항분석기"); self.configure(bg="white")
        try:
            self.iconbitmap(os.path.join(HERE, "app.ico"))
        except tk.TclError:
            pass
        W, H = min(self.px(1180), self.winfo_screenwidth() - 40), min(self.px(820), self.winfo_screenheight() - 90)
        self.geometry("%dx%d+%d+%d" % (W, H, max(0, (self.winfo_screenwidth() - W) // 2), max(0, (self.winfo_screenheight() - H) // 3)))
        self.minsize(min(W, self.px(980)), min(H, self.px(640)))
        self.book = self.keybook = self.data = self.cfg = self.res = self.det = None
        self.path = ""; self.q = queue.Queue(); self.busy = False; self.sel = 1
        self.style_all(); self.build_top()
        self.body = tk.Frame(self, bg="white"); self.body.pack(fill="both", expand=True)
        self.tip = tk.Label(self, font=self.f(13), bg=INK, fg="white", padx=self.px(9), pady=self.px(6), justify="left")
        self.views = {"start": self.v_start(), "method": self.v_method(), "setup": self.v_setup(), "result": self.v_result()}
        self.show("start"); self.after(60, self.poll); self.deiconify()
        self.bind("<Control-o>", lambda e: self.open_dialog())
        if path:
            self.after(150, lambda: self.load(path))

    def px(self, n):
        return int(round(n * self.s))

    def f(self, size=14, bold=False):
        return (self.fam, -self.px(size), "bold" if bold else "normal")

    def report_callback_exception(self, *a):
        log("".join(traceback.format_exception(*a)))
        messagebox.showerror("문항분석기", "처리 중 오류가 발생했습니다.\n자세한 내용은 다음 파일에 기록했습니다.\n" + os.path.join(LOGDIR, "error.log"), parent=self)

    # ------------------------------------------------------------ 모양
    def style_all(self):
        st = ttk.Style(self); st.theme_use("clam")
        st.configure(".", font=self.f(14), background="white", foreground=INK, bordercolor="#bcc6d2", lightcolor="white", darkcolor="white")
        st.configure("TButton", padding=(self.px(13), self.px(6)), background="white", relief="solid", borderwidth=1)
        st.map("TButton", background=[("active", SOFT), ("disabled", SOFT)], foreground=[("disabled", "#9aa5b3")])
        st.configure("P.TButton", background=KEY, foreground="white", bordercolor=KEY, lightcolor=KEY, darkcolor=KEY, font=self.f(14, True))
        st.map("P.TButton", background=[("active", "#2c56d0")], foreground=[("disabled", "white")])
        st.configure("Big.P.TButton", font=self.f(17, True), padding=(self.px(32), self.px(11)))
        st.configure("TEntry", padding=self.px(5)); st.configure("TCombobox", padding=self.px(5), arrowsize=self.px(14))
        st.map("TCombobox", fieldbackground=[("readonly", "white")], foreground=[("readonly", INK)], selectbackground=[("readonly", "white")], selectforeground=[("readonly", INK)])
        st.configure("Treeview", rowheight=self.px(27), fieldbackground="white", background="white", font=self.f(13), borderwidth=0)
        st.configure("Treeview.Heading", font=self.f(13, True), background=SOFT, foreground=INK, padding=self.px(5), relief="flat")
        st.map("Treeview", background=[("selected", "#dbe4fe")], foreground=[("selected", INK)])
        st.configure("TNotebook", background="white", borderwidth=0, tabmargins=(self.px(20), self.px(8), 0, 0))
        st.configure("TNotebook.Tab", padding=(self.px(18), self.px(8)), font=self.f(14), background=SOFT, foreground=SUB)
        st.map("TNotebook.Tab", background=[("selected", "white")], foreground=[("selected", INK)], font=[("selected", self.f(14, True))],
               padding=[("selected", (self.px(18), self.px(8)))], expand=[("selected", (0, 0, 0, 0))])
        st.configure("TCheckbutton", background="white"); st.map("TCheckbutton", background=[("active", "white")])
        st.configure("TScrollbar", background="#c5cdd7", troughcolor=SOFT, bordercolor=SOFT, arrowsize=self.px(13), gripcount=0)
        self.option_add("*TCombobox*Listbox.font", self.f(14))

    def lab(self, p, text="", size=14, bold=False, fg=INK, bg="white", wrap=None, **k):
        return tk.Label(p, text=text, font=self.f(size, bold), fg=fg, bg=bg, justify="left", anchor="w", **(dict(wraplength=self.px(wrap)) if wrap else {}), **k)

    def build_top(self):
        t = tk.Frame(self, bg=NAVY); t.pack(fill="x")
        tk.Label(t, text="문항분석기", font=self.f(17, True), bg=NAVY, fg="white").pack(side="left", padx=(self.px(22), self.px(14)), pady=self.px(13))
        self.b_x = ttk.Button(t, text="보고서 저장", style="P.TButton", command=self.save_html)
        self.b_e = ttk.Button(t, text="엑셀 저장", command=self.save_xlsx)
        self.b_c = ttk.Button(t, text="설정 수정", command=lambda: self.show("setup"))
        self.b_o = ttk.Button(t, text="다른 파일 열기", command=self.open_dialog)
        self.b_m = ttk.Button(t, text="분석 방법", command=lambda: self.show("method"))
        self.b_b = ttk.Button(t, text="돌아가기", style="P.TButton", command=lambda: self.show(self.prev))
        self.fname = tk.Label(t, font=self.f(14), bg=NAVY, fg="#c3cbe6", anchor="w")
        self.fname.pack(side="left", fill="x", expand=True)

    def show(self, n):
        if n == "method":
            self.prev = getattr(self, "view", "start")
        self.tip.place_forget()
        for v in self.views.values():
            v.pack_forget()
        self.views[n].pack(fill="both", expand=True)
        self.fname.pack_forget()
        for b in (self.b_x, self.b_e, self.b_c, self.b_o, self.b_m, self.b_b):
            b.pack_forget()
        self.top_n = 0
        for b in {"start": [self.b_m], "method": [self.b_b], "setup": [self.b_o, self.b_m], "result": [self.b_x, self.b_e, self.b_c, self.b_o, self.b_m]}[n]:
            b.pack(side="right", padx=(0, self.px(9 if self.top_n else 22))); self.top_n = 1
        self.fname.pack(side="left", fill="x", expand=True)
        self.view = n

    # ------------------------------------------------------------ 백그라운드 작업
    def work(self, text, fn, done):
        if self.busy:
            return
        self.busy = True; self.config(cursor="watch")
        self.cover = tk.Label(self, text=text, font=self.f(18, True), bg="white", fg=INK, padx=self.px(40), pady=self.px(24), relief="solid", bd=1)
        self.cover.place(relx=.5, rely=.45, anchor="center"); self.cover.grab_set()

        def go():
            try:
                self.q.put((done, fn(), None))
            except (engine.UserError, OSError) as e:
                self.q.put((None, None, e))
            except Exception as e:
                log(traceback.format_exc()); self.q.put((None, None, e))
        threading.Thread(target=go, daemon=True).start()

    def poll(self):
        try:
            while True:
                done, val, err = self.q.get_nowait()
                self.busy = False; self.config(cursor=""); self.cover.grab_release(); self.cover.destroy()
                if err is None:
                    done(val)
                elif isinstance(err, engine.UserError):
                    messagebox.showwarning("문항분석기", str(err), parent=self)
                elif isinstance(err, PermissionError):
                    messagebox.showwarning("문항분석기", "파일을 읽거나 저장할 권한이 없습니다.\n같은 이름의 파일이 엑셀에 열려 있으면 닫고 다시 시도해 주세요.\n\n" + str(err.filename or ""), parent=self)
                else:
                    messagebox.showerror("문항분석기", "작업을 마치지 못했습니다.\n%s" % err, parent=self)
        except queue.Empty:
            pass
        self.after(60, self.poll)

    # ------------------------------------------------------------ 시작 화면
    def rr(self, c, x0, y0, x1, y1, r, fill, tags=()):
        """둥근 사각형"""
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        p = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        return c.create_polygon([z for k in range(0, len(p), 2) for z in (p[k], p[k + 1]) * (1 if k // 2 % 3 == 2 else 2)], smooth=True, fill=fill, outline="", tags=tags)

    def page(self, name, draw):
        v = tk.Frame(self.body, bg="white"); c = tk.Canvas(v, bg="white", highlightthickness=0, yscrollincrement=self.px(24)); sb = ttk.Scrollbar(v, command=c.yview)
        c.config(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); c.pack(fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.later(name, draw)); self.wheel(c); setattr(self, name, c)
        return v

    def cards(self, c, x, y, w, n, items, num=True):
        """제목과 설명을 담은 카드를 n열로 그리고 끝나는 y를 돌려준다"""
        P = self.px; g = P(12); cw = (w - g * (n - 1)) / n
        for s in range(0, len(items), n):
            ys, ids = [], []
            for k, (t, d) in enumerate(items[s:s + n]):
                x0 = x + k * (cw + g); tx = x0 + P(16)
                if num:
                    b = self.rr(c, tx, y + P(15), tx + P(26), y + P(41), P(8), KEY); self.tx(c, tx + P(13), y + P(28), str(s + k + 1), 13, True, "white", "center")
                q = self.tx(c, tx + (P(36) if num else 0), y + P(18), t, 16, True, width=cw - P(68 if num else 32)); h = max(c.bbox(q)[3], y + P(44) if num else 0)
                q = self.tx(c, tx, h + P(6), d, 13, fill=SUB, width=cw - P(32)); ys.append(c.bbox(q)[3])
            for k in range(len(ys)):
                c.tag_lower(self.rr(c, x + k * (cw + g), y, x + k * (cw + g) + cw, max(ys) + P(16), P(16), SOFT))
            y = max(ys) + P(16) + g
        return y - g

    def v_start(self):
        v = self.page("cs", self.draw_start); f = self.start_btn = tk.Frame(self.cs, bg="white")
        ttk.Button(f, text="응답 파일 열기", style="Big.P.TButton", command=self.open_dialog).pack(side="left")
        ttk.Button(f, text="입력 양식 저장", command=self.save_tpl).pack(side="left", padx=(self.px(12), self.px(8)))
        ttk.Button(f, text="분석 방법 보기", command=lambda: self.show("method")).pack(side="left")
        return v

    def draw_start(self):
        c, P = self.cs, self.px; c.delete("all"); w = min(c.winfo_width() - P(60), P(1060))
        if w < P(300):
            return
        x = (c.winfo_width() - w) / 2; y = P(34)
        self.tx(c, x, y, "시험 문항이 잘 만들어졌는지 확인하는 프로그램입니다", 25, True); y += P(42)
        b = self.tx(c, x, y, "응시자의 응답과 정답표를 넣으면 문항마다 난이도, 변별도, 선지 반응을 계산합니다. 점검할 문항을 찾아 주고 보고서까지 만듭니다.", 15, fill=SUB, width=w); y = c.bbox(b)[3] + P(20)
        c.create_window(x, y, window=self.start_btn, anchor="nw"); y += P(70)
        self.tx(c, x, y, "사용 방법", 18, True); y += P(34)
        y = self.cards(c, x, y, w, 4, [("자료 준비", "입력 양식에 응답과 정답을 값만 붙여넣습니다. 기존 CTT_IA 엑셀 양식은 그대로 쓸 수 있습니다."),
                                       ("파일 열고 확인", "인원, 문항 수, 선지, 정답을 자동으로 읽습니다. 화면에 나온 내용이 맞는지 확인하세요."),
                                       ("목표 평균 입력", "시험이 목표한 평균을 100점 만점으로 적고 분석을 실행합니다. 판정 기준도 바꿀 수 있습니다."),
                                       ("결과 확인, 저장", "검토 문항부터 살펴보고 보고서(HTML)와 엑셀 결과표로 저장합니다.")]) + P(30)
        self.tx(c, x, y, "분석 방식", 18, True); y += P(34)
        y = self.cards(c, x, y, w, 3, [("CTT와 IRT", "정답률, 변별도, 신뢰도로 문항을 판정합니다. 응시자가 %d명 이상이면 문항반응이론(IRT) 결과도 함께 보여줍니다." % irt.N_MIN),
                                       ("내장 파이썬으로 계산", "프로그램에 들어 있는 파이썬이 원자료에서 바로 계산합니다. 엑셀 수식이나 R 설치가 필요 없습니다."),
                                       ("PC 안에서만 처리", "인터넷을 쓰지 않습니다. 응시자 자료는 이 컴퓨터 밖으로 나가지 않습니다.")], False) + P(24)
        c.config(scrollregion=(0, 0, c.winfo_width(), max(y, c.winfo_height())))

    def v_method(self):
        return self.page("cm", self.draw_method)

    def draw_method(self):
        c, P = self.cm, self.px; c.delete("all"); w = min(c.winfo_width() - P(60), P(1060)); D = engine.DEFAULT_T
        if w < P(300):
            return
        x = (c.winfo_width() - w) / 2; y = P(28)
        self.tx(c, x, y, "어떤 절차로 분석하나요", 24, True); y += P(40)
        b = self.tx(c, x, y, "고전검사이론(CTT)을 기본으로 하고, 인원이 충분하면 문항반응이론(IRT)도 함께 계산합니다. 계산은 프로그램에 내장된 파이썬이 하며, 같은 자료를 넣으면 항상 같은 결과가 나옵니다.", 14, fill=SUB, width=w); y = c.bbox(b)[3] + P(18)
        y = self.cards(c, x, y, w, 2, [
            ("자료 정리", "빈칸과 0은 무응답으로, 2,3처럼 두 개 이상 표시한 답은 중복 마킹으로 처리합니다. 모든 문항이 무응답인 응시자는 제외합니다(설정에서 변경 가능)."),
            ("채점", "정답표와 비교해 맞으면 1점, 틀리거나 무응답이면 0점입니다. 복수정답은 그중 하나를 고르면 정답입니다. 문항 점수를 더해 총점을 구합니다."),
            ("점수 요약", "총점을 100점 만점으로 환산해 평균과 표준편차를 구합니다. 목표 평균과의 차이는 평균의 95% 신뢰구간(t분포)으로 판단합니다."),
            ("난이도", "정답률 = 정답자 수 ÷ 응시자 수\n값이 클수록 쉬운 문항입니다."),
            ("변별도", "문항 점수(0/1)와 총점의 상관(점이연상관)입니다. 총점에서 해당 문항을 뺀 교정 변별도와, 상위 27%와 하위 27% 집단의 정답률 차이도 함께 구합니다."),
            ("신뢰도", "크론바흐 알파 = k/(k-1) × (1 - 문항분산의 합 ÷ 총점분산)\n0/1 채점에서는 KR-20과 같습니다. 문항을 하나씩 뺐을 때의 알파와 측정의 표준오차도 구합니다."),
            ("선지 분석", "선지마다 선택률, 총점과의 상관, 점수 4개 집단별 선택률을 구합니다. 오답이 제 역할을 하는지, 정답표에 오류가 없는지 살펴봅니다."),
            ("문항 판정", "지표를 기준값과 비교해 양호, 주의, 검토로 나눕니다. 하나라도 검토 기준에 걸리면 검토입니다."),
            ("문항반응이론(IRT)", "응시자 능력과 문항 난이도를 같은 척도에 놓고 추정합니다. 응시자가 %d명 이상이면 Rasch(1PL) 모형을 쓰고, %d명 이상이면 설정에서 2PL도 고를 수 있습니다. 능력수준은 백분위로도 보여줍니다. 문항 판정은 바꾸지 않습니다." % (irt.N_MIN, irt.N_2PL)),
            ("IRT 가정 점검", "문항들이 하나의 능력을 재는지 적합도(RMSEA %.2f 이하, CFI %.2f 이상)로 확인합니다. 맞지 않으면 결과보다 경고를 먼저 보여주고, 영역이 있으면 영역별로도 계산합니다. 문항마다 실제 정답률을 문항반응곡선에 겹쳐 어긋난 문항을 표시합니다." % irt.FIT_OK)]) + P(30)
        self.tx(c, x, y, "판정 기준 (기본값)", 18, True); self.tx(c, x + P(170), y + P(4), "파일을 연 뒤 설정 화면에서 바꿀 수 있습니다.", 13, fill=SUB); y += P(36)
        for g, t, d in ((2, "변별도", "%.2f 미만, 또는 음수" % D["r_low"]), (2, "정답률", "%s 미만" % pc(D["p_low"], 0)), (2, "정답 점검", "상위집단이 정답보다 오답을 더 많이 고르거나, 오답의 총점 상관이 정답보다 높고 우연 수준(1.645/√응시자 수)을 넘음"),
                        (1, "변별도", "%.2f 이상 %.2f 미만" % (D["r_low"], D["r_warn"])), (1, "정답률", "%s 이상 %s 미만, 또는 %s 초과" % (pc(D["p_low"], 0), pc(D["p_warn"], 0), pc(D["p_high"], 0))),
                        (1, "판단 보류", "오답자나 정답자가 %d명 미만이라 변별도로 판단하기 어려움" % engine.MINN), (1, "신뢰도 저해", "문항을 뺐을 때 알파가 전체 알파 + %g/문항 수보다 높아짐" % D["alpha_k"]), (1, "무응답", "%s 초과" % pc(D["omit"], 0))):
            c.create_line(x, y, x + w, y, fill=LINE); self.rr(c, x, y + P(8), x + P(52), y + P(30), P(11), TB[g]); self.tx(c, x + P(26), y + P(19), GN[g], 12, True, TT[g], "center")
            self.tx(c, x + P(70), y + P(9), t, 14, True); b = self.tx(c, x + P(180), y + P(9), d, 14, fill=SUB, width=w - P(180)); y = c.bbox(b)[3] + P(9)
        y += P(26); self.tx(c, x, y, "알아두실 점", 18, True); y += P(34)
        y = self.cards(c, x, y, w, 2, [
            ("결과를 볼 때", "문항 지표는 응시자 집단에 따라 달라집니다. 응시자가 100명 미만이면 참고용으로 보고, 최종 판단은 문항 내용 검토와 함께 하세요. IRT의 모수도 가정에 맞을 때만 쓸 수 있습니다."),
            ("계산 도구와 확인", "파이썬 %s, NumPy로 계산합니다. 정답률, 변별도, 문항 분산, 신뢰도는 기존 엑셀 양식(CTT_IA)의 90문항 결과와 대조해 일치함을 확인했습니다." % sys.version.split()[0])], False) + P(30)
        c.config(scrollregion=(0, 0, c.winfo_width(), max(y, c.winfo_height())))

    def open_dialog(self):
        if self.busy:
            return
        p = filedialog.askopenfilename(parent=self, title="응답 파일 열기", filetypes=TYPES, initialdir=os.path.dirname(self.path) or None)
        if p:
            self.load(p)

    def load(self, p):
        def fn():
            with open(p, "rb") as fp:
                book = engine.read_book(os.path.basename(p), fp.read())
            return (book,) + engine.detect(book)

        def done(r):
            self.book, cfg, self.data = r
            self.keybook = None; self.path = os.path.abspath(p); self.fname.config(text=os.path.basename(p))
            self.stem = os.path.splitext(os.path.basename(p))[0]
            self.t_title.set(self.stem + " 문항분석 보고서"); self.t_blank.set(True); self.fill(cfg)
        self.work("파일을 읽는 중입니다", fn, done)

    # ------------------------------------------------------------ 설정 화면
    def v_setup(self):
        P = self.px; v = tk.Frame(self.body, bg="white")
        bar = tk.Frame(v, bg="white"); bar.pack(side="bottom", fill="x", padx=P(30), pady=(P(8), P(18)))
        ttk.Button(bar, text="분석 실행", style="Big.P.TButton", command=self.analyze).pack(side="left")
        g = tk.Frame(v, bg="white"); g.pack(fill="both", expand=True, padx=P(30), pady=(P(20), 0))
        g.columnconfigure(0, weight=3, uniform="a"); g.columnconfigure(1, weight=2, uniform="a"); g.rowconfigure(0, weight=1)
        L = tk.Frame(g, bg="white"); L.grid(row=0, column=0, sticky="nsew", padx=(0, P(34)))
        R = tk.Frame(g, bg="white"); R.grid(row=0, column=1, sticky="nsew")
        self.lab(L, "인식한 내용을 확인하세요", 22, True).pack(anchor="w")
        self.facts = tk.Frame(L, bg="white"); self.facts.pack(anchor="w", pady=(P(10), P(6)))
        self.notes = tk.Frame(L, bg="white"); self.notes.pack(fill="x")
        self.t_title, self.t_sheet, self.t_start, self.t_n, self.t_opt = (tk.StringVar(self) for _ in range(5))
        self.t_head, self.t_blank = tk.BooleanVar(self, True), tk.BooleanVar(self, True)
        self.t_goal, self.t_ids = tk.StringVar(self, "80"), tk.BooleanVar(self, False)
        q = tk.Frame(L, bg="#eef2ff", padx=P(14), pady=P(10)); q.pack(fill="x", pady=(P(8), 0))
        self.lab(q, "목표 평균", 15, True, bg="#eef2ff").pack(side="left")
        ttk.Entry(q, textvariable=self.t_goal, font=self.f(16, True), width=6, justify="center").pack(side="left", padx=(P(12), P(6)))
        self.lab(q, "점 (100점 만점)", 14, bg="#eef2ff").pack(side="left")
        self.lab(q, "비워 두면 목표와 비교하지 않습니다", 13, fg=SUB, bg="#eef2ff").pack(side="left", padx=P(14))
        q = tk.Frame(L, bg="white"); q.pack(fill="x", pady=(P(10), 0))
        self.lab(q, "보고서 제목", 14, True).pack(side="left", padx=(0, P(10)))
        self.t_irt = tk.StringVar(self, "자동")
        ttk.Combobox(q, textvariable=self.t_irt, values=[t for t, _ in IRTM], state="readonly", font=self.f(14), width=9).pack(side="right", padx=(0, P(8)))
        self.lab(q, "IRT 분석", 14, True).pack(side="right", padx=(P(16), P(10)))
        ttk.Entry(q, textvariable=self.t_title, font=self.f(14)).pack(side="left", fill="x", expand=True)
        self.lab(L, "인식 결과가 다르면 고치세요", 14, True).pack(anchor="w", pady=(P(12), P(3)))
        r = tk.Frame(L, bg="white"); r.pack(fill="x")
        for k, (t, var) in enumerate((("응답 시트", self.t_sheet), ("문항 시작 열", self.t_start), ("문항 수", self.t_n), ("선지", self.t_opt))):
            r.columnconfigure(k, weight=1, uniform="r")
            self.lab(r, t, 13, fg=SUB).grid(row=0, column=k, sticky="w", padx=(0, P(8)))
            if k == 0:
                w = self.cb = ttk.Combobox(r, textvariable=var, state="readonly", font=self.f(14), width=8)
                w.bind("<<ComboboxSelected>>", lambda e: self.redetect(dict(sheet=self.t_sheet.get())))
            else:
                w = ttk.Entry(r, textvariable=var, font=self.f(14), width=8)
                if k < 3:
                    w.bind("<Return>", lambda e: self.apply_pos())
            w.grid(row=1, column=k, sticky="ew", padx=(0, P(8)))
        r = tk.Frame(L, bg="white"); r.pack(fill="x", pady=(P(8), 0))
        ttk.Button(r, text="다시 인식", command=self.apply_pos).pack(side="left")
        ttk.Checkbutton(r, text="첫 행은 문항명", variable=self.t_head, command=self.apply_pos).pack(side="left", padx=P(16))
        ttk.Checkbutton(r, text="전체 무응답자 제외", variable=self.t_blank).pack(side="left")
        ttk.Checkbutton(r, text="응시자 이름 표시", variable=self.t_ids).pack(side="left", padx=P(16))
        r = tk.Frame(L, bg="white"); r.pack(fill="x", pady=(P(12), P(3)))
        self.lab(r, "양호도 판정 기준", 14, True).pack(side="left")
        ttk.Button(r, text="기본값", command=self.reset_t).pack(side="right", padx=(0, P(8)))
        r = tk.Frame(L, bg="white"); r.pack(fill="x"); self.t_T = {}
        for k, (key, t) in enumerate(TH):
            r.columnconfigure(k % 4, weight=1, uniform="t"); self.t_T[key] = tk.StringVar(self)
            self.lab(r, t, 12, fg=SUB, wrap=135).grid(row=k // 4 * 2, column=k % 4, sticky="sw", padx=(0, P(8)), pady=(P(4), 0))
            ttk.Entry(r, textvariable=self.t_T[key], font=self.f(14), width=6).grid(row=k // 4 * 2 + 1, column=k % 4, sticky="ew", padx=(0, P(8)))
        self.reset_t()
        # 정답표
        h = tk.Frame(R, bg="white"); h.pack(fill="x")
        self.lab(h, "정답표", 18, True).pack(side="left")
        ttk.Button(h, text="정답표 파일 열기", command=self.open_key).pack(side="right")
        self.keyinfo = self.lab(R, "", 14, fg=SUB, wrap=390); self.keyinfo.pack(anchor="w", pady=(P(6), P(6)))
        self.lab(R, "칸을 두 번 누르면 고칠 수 있습니다. 엑셀에서 복사한 값은 시작할 칸을 누르고 Ctrl+V로 붙여넣으세요.", 13, fg=SUB, wrap=390).pack(side="bottom", anchor="w", pady=(P(6), 0))
        w = tk.Frame(R, bg=LINE, padx=1, pady=1); w.pack(fill="both", expand=True)
        self.kt = ttk.Treeview(w, columns=("n", "k", "d"), show="headings", selectmode="browse")
        for c, t, wd in (("n", "문항", 80), ("k", "정답", 80), ("d", "영역 (선택)", 170)):
            self.kt.heading(c, text=t); self.kt.column(c, width=P(wd), anchor="w" if c == "d" else "center")
        sb = ttk.Scrollbar(w, command=self.kt.yview); self.kt.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.kt.pack(fill="both", expand=True)
        self.kt.tag_configure("bad", background="#fce2e2"); self.kcol = 1; self.ed = None
        self.kt.bind("<Button-1>", self.k_click); self.kt.bind("<Double-1>", self.k_edit); self.kt.bind("<Return>", self.k_edit)
        self.kt.bind("<Control-v>", self.k_paste); self.kt.bind("<Control-V>", self.k_paste); self.kt.bind("<MouseWheel>", lambda e: self.k_done())
        return v

    def reset_t(self):
        for k, _ in TH:
            self.t_T[k].set("%g" % engine.DEFAULT_T[k])

    def fill(self, c):
        self.cfg = c; P = self.px; self.k_done()
        for w in (*self.facts.winfo_children(), *self.notes.winfo_children()):
            w.destroy()
        for t, x in (("응시자", format(c["persons"], ",") + "명"), ("문항", "%d개" % c["n"]), ("선지", "%d개" % len(c["options"])), ("응답 시트", c["sheet"][:18])):
            q = tk.Frame(self.facts, bg="white"); q.pack(side="left", padx=(0, P(34)))
            self.lab(q, t, 13, fg=SUB).pack(anchor="w"); self.lab(q, x, 23, True).pack(anchor="w")
        for t in c["notes"]:
            w = t.startswith("!")
            self.lab(self.notes, t.lstrip("!"), 13, bg="#fff2d2" if w else SOFT, fg="#7d5200" if w else INK, wrap=590, padx=P(11), pady=P(5)).pack(fill="x", pady=(0, P(4)))
        self.cb.config(values=c["sheets"]); self.pos_back(); self.t_opt.set(",".join(c["options"]))
        self.k_fill(); self.show("setup")

    def pos_back(self):
        c = self.cfg; self.t_sheet.set(c["sheet"]); self.t_start.set(col_name(c["start"])); self.t_n.set(str(c["n"])); self.t_head.set(c["header"])

    def k_fill(self):
        self.kt.delete(*self.kt.get_children())
        for j, i in enumerate(self.cfg["items"]):
            self.kt.insert("", "end", iid=str(j), values=(i["name"], i["key"], i["domain"]), tags=() if i["key"] else ("bad",))
        self.k_info()

    def k_info(self):
        it = self.cfg["items"]; m = sum(not i["key"] for i in it); d = len({i["domain"] for i in it if i["domain"]})
        self.keyinfo.config(text=("정답 %d개가 비어 있습니다." % m if m else "%d문항의 정답을 모두 읽었습니다." % len(it)) + (" 영역은 %d개입니다." % d if d else " 영역 구분은 없습니다."), fg=TT[2] if m else SUB)

    def k_set(self, j, c, val):
        i = self.cfg["items"][j]; i["key" if c == 1 else "domain"] = val.strip()
        self.kt.item(str(j), values=(i["name"], i["key"], i["domain"]), tags=() if i["key"] else ("bad",))

    def k_click(self, e):
        self.k_done(); c = self.kt.identify_column(e.x); self.kcol = 2 if c == "#3" else 1; self.kt.focus_set()

    def k_done(self, save=True):
        if self.ed:
            w, j, c = self.ed; self.ed = None
            if save:
                self.k_set(j, c, w.get()); self.k_info()
            w.destroy()

    def k_edit(self, e=None):
        r = self.kt.focus()
        if not r:
            return "break"
        self.k_done(); b = self.kt.bbox(r, self.kcol)
        if not b:
            return "break"
        w = tk.Entry(self.kt, font=self.f(13), justify="left" if self.kcol == 2 else "center", relief="solid", bd=1)
        w.insert(0, str(self.cfg["items"][int(r)]["key" if self.kcol == 1 else "domain"])); w.select_range(0, "end")
        w.place(x=b[0], y=b[1], width=b[2], height=b[3]); w.focus_set(); self.ed = (w, int(r), self.kcol)

        def nxt(e):
            self.k_done(); n = str(min(int(r) + 1, len(self.cfg["items"]) - 1))
            self.kt.focus_set(); self.kt.selection_set(n); self.kt.focus(n); self.kt.see(n)
            return "break"
        w.bind("<Return>", nxt); w.bind("<Escape>", lambda e: (self.k_done(False), self.kt.focus_set())); w.bind("<FocusOut>", lambda e: self.k_done())
        return "break"

    def k_paste(self, e=None):
        try:
            t = self.clipboard_get()
        except tk.TclError:
            return "break"
        g = [l.split("\t") for l in t.replace("\r", "").rstrip("\n").split("\n")]
        if len(g) == 1 and len(g[0]) > 2:
            g = [[x] for x in g[0]]
        s = int(self.kt.focus() or 0)
        for a, l in enumerate(g):
            for b, x in enumerate(l):
                if s + a < len(self.cfg["items"]) and self.kcol + b <= 2:
                    self.k_set(s + a, self.kcol + b, x)
        self.k_info(); return "break"

    def open_key(self):
        p = filedialog.askopenfilename(parent=self, title="정답표 파일 열기", filetypes=TYPES, initialdir=os.path.dirname(self.path) or None)
        if not p:
            return

        def fn():
            with open(p, "rb") as fp:
                kb = engine.read_book(os.path.basename(p), fp.read())
            return (kb,) + engine.detect(self.book, None, kb)

        def done(r):
            self.keybook, cfg, self.data = r; self.fill(cfg)
        self.work("정답표를 읽는 중입니다", fn, done)

    def apply_pos(self):
        s = col_num(self.t_start.get()); n = self.t_n.get().strip()
        if s is None or s < 0 or not n.isdigit() or int(n) < 2:
            self.pos_back()
            return messagebox.showwarning("문항분석기", "시작 열은 D처럼 열 문자로, 문항 수는 2 이상으로 입력해 주세요.", parent=self)
        self.redetect(dict(sheet=self.cfg["sheet"], start=s, n=int(n), header=self.t_head.get()))

    def redetect(self, o):
        self.k_done(); old = self.cfg

        def done(r):
            c, self.data = r
            if o.get("start") == old["start"]:
                for i, q in zip(c["items"], old["items"]):     # 사용자가 고친 정답·영역 유지
                    i.update(key=q["key"] or i["key"], domain=q["domain"] or i["domain"])
            self.fill(c)
        self.work("다시 인식하는 중입니다", lambda: engine.detect(self.book, o, self.keybook), done); self.after(400, self.pos_sync)

    def pos_sync(self):
        if self.busy:
            self.after(200, self.pos_sync)
        elif self.cfg:
            self.pos_back()

    def analyze(self):
        self.k_done(); c = self.cfg
        if self.t_start.get().strip().upper() != col_name(c["start"]) or self.t_n.get().strip() != str(c["n"]):
            return messagebox.showinfo("문항분석기", "시작 열이나 문항 수를 바꾸셨습니다. ‘다시 인식’을 먼저 눌러 주세요.", parent=self)
        T = {}
        for k, t in TH:
            try:
                T[k] = float(self.t_T[k].get())
            except ValueError:
                return messagebox.showwarning("문항분석기", "판정 기준 ‘%s’에 숫자를 입력해 주세요." % t, parent=self)
        g = self.t_goal.get().strip().rstrip("점").strip()
        try:
            g = float(g) if g else None
        except ValueError:
            return messagebox.showwarning("문항분석기", "목표 평균에 숫자를 입력해 주세요. 목표가 없으면 비워 두면 됩니다.", parent=self)
        si = self.t_ids.get()
        items = [dict(i) for i in c["items"]]; opts = [x for x in self.t_opt.get().replace(",", " ").split() if x]
        bl, ti, src = self.t_blank.get(), self.t_title.get().strip()[:120], os.path.basename(self.path)
        im = dict(IRTM)[self.t_irt.get()]

        def done(r):
            self.res, self.det = r; self.fill_result(); self.show("result")
        self.work("분석하는 중입니다", lambda: engine.analyze(self.data, items, opts, T, bl, ti, src, g, si, im), done)

    # ------------------------------------------------------------ 결과 화면
    def v_result(self):
        P = self.px; v = tk.Frame(self.body, bg="white"); self.nb = ttk.Notebook(v); self.nb.pack(fill="both", expand=True)
        a = tk.Frame(self.nb, bg="white"); self.nb.add(a, text="점수 요약")
        self.c0 = tk.Canvas(a, bg="white", highlightthickness=0, yscrollincrement=P(24)); sb = ttk.Scrollbar(a, command=self.c0.yview)
        self.c0.config(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); self.c0.pack(fill="both", expand=True)
        self.c0.bind("<Configure>", lambda e: self.later("c0", self.draw0)); self.wheel(self.c0)
        a = tk.Frame(self.nb, bg="white"); self.nb.add(a, text="문항 양호도")
        self.c1 = tk.Canvas(a, bg="white", highlightthickness=0, yscrollincrement=P(24)); sb = ttk.Scrollbar(a, command=self.c1.yview)
        self.c1.config(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); self.c1.pack(fill="both", expand=True)
        self.c1.bind("<Configure>", lambda e: self.later("c1", self.draw1)); self.wheel(self.c1)

        b = tk.Frame(self.nb, bg="white"); self.nb.add(b, text="문항별 상세")
        l = tk.Frame(b, bg="white"); l.pack(side="left", fill="y", padx=(P(22), 0), pady=P(14))
        self.t_all = tk.BooleanVar(self, False)
        ttk.Checkbutton(l, text="전체 문항 보기", variable=self.t_all, command=self.fill_list).pack(anchor="w", pady=(0, P(8)))
        self.t_dom = tk.StringVar(self, "전체 영역")
        self.cd = ttk.Combobox(l, textvariable=self.t_dom, state="readonly", font=self.f(13), width=10); self.cd.bind("<<ComboboxSelected>>", lambda e: self.fill_list())
        w = self.li_box = tk.Frame(l, bg=LINE, padx=1, pady=1); w.pack(fill="both", expand=True)
        self.li = ttk.Treeview(w, columns=("n", "g", "r"), show="headings", selectmode="browse")
        for c, t, wd in (("n", "문항", 76), ("g", "판정", 62), ("r", "변별도", 72)):
            self.li.heading(c, text=t); self.li.column(c, width=P(wd), anchor="center", stretch=False)
        s2 = ttk.Scrollbar(w, command=self.li.yview); self.li.config(yscrollcommand=s2.set); s2.pack(side="right", fill="y"); self.li.pack(fill="both", expand=True)
        self.li.bind("<<TreeviewSelect>>", self.on_li)
        self.c2 = tk.Canvas(b, bg="white", highlightthickness=0, yscrollincrement=P(24)); s3 = ttk.Scrollbar(b, command=self.c2.yview); self.c2.config(yscrollcommand=s3.set)
        s3.pack(side="right", fill="y"); self.c2.pack(side="left", fill="both", expand=True); self.c2.bind("<Configure>", lambda e: self.later("c2", self.draw2)); self.wheel(self.c2)

        self.tabs = {}
        for key, name, note in (("t", "문항분석표", "제목을 누르면 정렬되고, 문항을 두 번 누르면 상세 화면으로 이동합니다. 행 색은 판정입니다."),
                                ("o", "선지 반응분포", "정답 선지에는 ● 표시를 붙였습니다. ▲는 ‘정답 점검’에 걸린 오답입니다."),
                                ("d", "영역별 요약", "신뢰도는 문항 수가 적을수록 낮게 나오므로, 문항 수가 비슷한 영역끼리 비교하세요."),
                                ("p", "응시자 능력", "백분위는 이 시험 응시자 가운데 자기보다 낮은 사람의 비율(%)입니다. 값이 같은 사람은 절반만 셉니다. 제목을 누르면 정렬됩니다."),
                                ("i", "IRT 문항표", "변별도(a)가 클수록 능력을 잘 구분하고, 난이도(b)가 클수록 어려운 문항입니다. 척도는 ‘IRT 분석’ 탭에서 고릅니다.")):
            if key == "i":
                self.v_irt()
            fr = tk.Frame(self.nb, bg="white"); self.nb.add(fr, text=name); self.lab(fr, note, 13, fg=SUB).pack(anchor="w", padx=P(22), pady=(P(12), P(6)))
            w = tk.Frame(fr, bg="white"); w.pack(fill="both", expand=True, padx=(P(22), P(8)), pady=(0, P(12)))
            w.rowconfigure(0, weight=1); w.columnconfigure(0, weight=1)
            tv = ttk.Treeview(w, show="headings", selectmode="browse"); y = ttk.Scrollbar(w, command=tv.yview); x = ttk.Scrollbar(w, orient="horizontal", command=tv.xview)
            tv.config(yscrollcommand=y.set, xscrollcommand=x.set); tv.grid(row=0, column=0, sticky="nsew"); y.grid(row=0, column=1, sticky="ns"); x.grid(row=1, column=0, sticky="ew")
            self.tabs[key] = tv; setattr(self, "fr_" + key, fr)
            if key not in "dp":
                tv.bind("<Double-1>", lambda e, tv=tv: self.goto(int(tv.focus())) if tv.identify_region(e.x, e.y) == "cell" and tv.focus() else None)
        for tv in (self.li, self.tabs["t"]):
            for g in (0, 1, 2):
                tv.tag_configure("g%d" % g, background=TB[g] if g else "white", foreground=INK)
        return v

    def wheel(self, c):
        def go(e):
            a, b = c.yview()
            if (a, b) != (0.0, 1.0):
                self.tip.place_forget()
                c.yview_scroll((-1 if (e.delta > 0 or e.num == 4) else 1) * 3, "units")
        for s in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            c.bind(s, go)

    def later(self, k, fn):
        t = getattr(self, "_l" + k, None)
        if t:
            self.after_cancel(t)
        setattr(self, "_l" + k, self.after(60, fn))

    def table(self, key, cols, rows):
        tv = self.tabs[key]; tv.delete(*tv.get_children()); tv.config(columns=[str(i) for i in range(len(cols))])
        raw = {}
        for k, (t, w, a) in enumerate(cols):
            tv.heading(str(k), text=t, anchor=a, command=lambda k=k: srt(k)); tv.column(str(k), width=self.px(w), minwidth=self.px(w), anchor=a, stretch=(k == len(cols) - 1 and a == "w"))
        for iid, tag, cells in rows:
            raw[str(iid)] = [c[0] for c in cells]; tv.insert("", "end", iid=str(iid), tags=(tag,), values=[c[1] for c in cells])
        st = {}

        def srt(k):
            st[k] = not st.get(k, True); num = all(isinstance(r[k], (int, float)) or r[k] is None for r in raw.values())
            o = sorted(raw, key=lambda i: (raw[i][k] is None, raw[i][k] if num and raw[i][k] is not None else 0, "" if num else str(raw[i][k])), reverse=st[k])
            for n, i in enumerate(o):
                tv.move(i, "", n)

    def fill_result(self):
        D = self.res; it = D["items"]; dom = bool(D["domains"]); N = lambda v, d=3: (v, nf(v, d)); C = lambda v: (v, pc(v)); X = lambda v: (v, v)
        st = lambda v: (int(v) if v.isdigit() and all(i["name"].isdigit() for i in it) else v, v)
        cols = [("문항", 74, "center")] + ([("영역", 130, "w")] if dom else []) + [("정답", 74, "center"), ("판정", 60, "center"), ("정답률", 74, "e"), ("변별도", 74, "e"), ("교정 변별도", 98, "e")] + ([("영역 상관", 84, "e")] if dom else []) + \
            [("상하위 차이", 98, "e"), ("제거 시 신뢰도", 118, "e"), ("무응답", 70, "e"), ("점검 사유", 280, "w")]
        self.table("t", cols, [(i["no"], "g%d" % i["grade"], [st(i["name"])] + ([X(i["domain"])] if dom else []) + [X(i["key"]), (i["grade"], GN[i["grade"]]), C(i["p"]), N(i["r"]), N(i["rc"])] + ([N(i["rd"])] if dom else []) +
                                [N(i["D"], 2), N(i["aid"]), C(i["omit"]), X(", ".join(f[1] for f in i["flags"]))]) for i in it])
        rows = []
        for i in it:
            m = lambda o: "● " if o["key"] else "▲ " if o["rev"] else ""
            rows.append((i["no"], "", [st(i["name"])] + [(o["p"], m(o) + pc(o["p"])) for o in i["opts"]] + [(o["r"], m(o) + nf(o["r"])) for o in i["opts"]] + [C(i["multi"]), C(i["omit"])]))
        w = 92 if len(D["options"]) < 6 else 84
        self.table("o", [("문항", 74, "center")] + [("%s번 선택률" % o, w + 8, "e") for o in D["options"]] + [("%s번 상관" % o, w, "e") for o in D["options"]] + [("중복 마킹", 82, "e"), ("무응답", 74, "e")], rows)
        if dom:
            self.nb.add(self.fr_d)
            self.table("d", [("영역", 190, "w")] + [(t, 104, "e") for t in ("문항 수", "평균(100)", "표준편차(100)", "원점수 평균", "원점수 편차", "평균 변별도", "신뢰도", "총점 상관", "양호", "주의", "검토")],
                       [(k, "", [X(d["name"]), X(d["k"]), N(d["m100"], 1), N(d["sd100"], 1), N(d["mean"], 1), N(d["sd"], 1), N(d["r"], 2), N(d["alpha"]), N(d["rt"], 2)] + [X(n) for n in d["n"]]) for k, d in enumerate(D["domains"])])
        else:
            self.nb.hide(self.fr_d)
        E, I = self.det, D.get("irt") or {}; sc = [(k, I["scales"][k]["name"]) for k in E.get("irt", {})]; one = len(I.get("scales", [])) < 2; num = all(str(v).isdigit() for v in E["ids"])
        self.table("p", [("응시자", 130, "center"), ("총점", 70, "e"), ("100점 환산", 96, "e"), ("총점 백분위", 100, "e")] + [(("" if one else n + " ") + t, max(100, 14 * len(n) + 74), "e") for _, n in sc for t in ("능력(θ)", "백분위")],
                   [(r, "", [(int(E["ids"][r]) if num else E["ids"][r], E["ids"][r]), X(int(E["total"][r])), N(E["total"][r] * 100 / D["summary"]["K"], 1), N(E["pct"][r], 1)] + [q for k, _ in sc for q in (N(float(E["irt"][k][0][r]), 2), N(float(E["irt"][k][2][r]), 1))]) for r in sorted(range(len(E["ids"])), key=lambda r: -E["total"][r])])
        self.t_dom.set("전체 영역"); self.cd.config(values=["전체 영역"] + [d["name"] for d in D["domains"]])
        self.cd.pack(fill="x", pady=(0, self.px(8)), before=self.li_box) if dom else self.cd.pack_forget()
        bad = [i for i in it if i["grade"]]
        self.t_all.set(not bad); self.sel = (max(bad, key=lambda i: i["grade"]) if bad else it[0])["no"]
        self.fill_irt(); self.fill_list(); self.nb.select(0); self.c0.yview_moveto(0); self.c1.yview_moveto(0); self.draw0(); self.draw1()

    def fill_list(self):
        self.li.delete(*self.li.get_children())
        for i in self.res["items"]:
            if (self.t_all.get() or i["grade"]) and self.t_dom.get() in ("전체 영역", i["domain"]):
                self.li.insert("", "end", iid=str(i["no"]), values=(i["name"], GN[i["grade"]], nf(i["r"], 3)), tags=("g%d" % i["grade"],))
        k = self.li.get_children(); s = str(self.sel) if str(self.sel) in k else (k[0] if k else None)
        if s:
            self.li.selection_set(s); self.li.focus(s); self.li.see(s)

    def on_li(self, e=None):
        s = self.li.selection()
        if s:
            self.sel = int(s[0]); self.c2.yview_moveto(0); self.draw2()

    def goto(self, n):
        self.sel = n
        if not self.res["items"][n - 1]["grade"]:
            self.t_all.set(True)
        if self.t_dom.get() != self.res["items"][n - 1]["domain"]:
            self.t_dom.set("전체 영역")
        self.fill_list(); self.nb.select(2); self.tip.place_forget()

    # ---- 그리기 도구
    def tx(self, c, x, y, t, size=14, bold=False, fill=INK, anchor="nw", width=0, tags=()):
        return c.create_text(x, y, text=t, font=self.f(size, bold), fill=fill, anchor=anchor, width=width, tags=tags)

    def mark(self, c, g, x, y, r, tags=()):
        if g == 0:
            return c.create_oval(x - r, y - r, x + r, y + r, fill=GC[0], outline="white", tags=tags)
        if g == 1:
            return c.create_polygon(x, y - r * 1.2, x + r * 1.15, y + r * .85, x - r * 1.15, y + r * .85, fill=GC[1], outline=GC[1], tags=tags)
        return c.create_rectangle(x - r, y - r, x + r, y + r, fill=GC[2], outline="white", tags=tags)

    def hover(self, c, tag, text, no=None):
        def on(e):
            self.tip.config(text=text); self.tip.update_idletasks(); w, h = self.tip.winfo_reqwidth(), self.tip.winfo_reqheight()
            x, y = e.x_root - self.winfo_rootx() + self.px(14), e.y_root - self.winfo_rooty() + self.px(16)
            self.tip.place(x=min(x, self.winfo_width() - w - 6), y=y if y + h < self.winfo_height() else y - h - self.px(30)); self.tip.lift(); c.config(cursor="hand2" if no else "")
        c.tag_bind(tag, "<Enter>", on); c.tag_bind(tag, "<Leave>", lambda e: (self.tip.place_forget(), c.config(cursor="")))
        if no:
            c.tag_bind(tag, "<Button-1>", lambda e: self.goto(no))

    def desc(self, i):
        return "%s · %s\n정답률 %s, 변별도 %s" % (label(i), GN[i["grade"]], pc(i["p"]), nf(i["r"], 3)) + ("\n" + ", ".join(f[1] for f in i["flags"]) if i["flags"] else "")

    def draw1(self):
        if not self.res:
            return
        c, P, D = self.c1, self.px, self.res; S, T, it = D["summary"], D["T"], D["items"]; c.delete("all")
        W = min(c.winfo_width(), P(1280)); L, R = P(30), W - P(30); g = S["grades"]; y = P(20)
        if R - L < P(300):
            return
        v = "%d문항 중 %d문항이 양호하고, " % (S["K"], g[0]) + ("%d문항은 내용 검토가 필요합니다." % g[2] if g[2] else "%d문항은 주의해서 볼 필요가 있습니다." % g[1] if g[1] else "점검할 문항은 없습니다.")
        self.tx(c, L, y, v, 18, True); y += P(34); x = L
        for k in range(3):
            if g[k]:
                w = (R - L) * g[k] / S["K"]; c.create_rectangle(x, y, x + w - P(2), y + P(14), fill=GC[k], outline=""); x += w
        y += P(28); x = L
        for k in range(3):
            self.mark(c, k, x + P(6), y + P(1), P(5)); b = self.tx(c, x + P(17), y, "%s %d문항 (%s)" % (GN[k], g[k], pc(g[k] / S["K"], 0)), 14, anchor="w"); x = c.bbox(b)[2] + P(22)
        y += P(18); key = [label(i) for i in it if any(f[1] == "정답 점검" for f in i["flags"])]
        for m in (["정답표를 먼저 확인할 문항: " + ", ".join(key)] if key else []) + (["응시자가 %d명이라 문항 지표가 불안정합니다. 판정은 참고용으로만 보세요." % S["N"]] if S["N"] < 100 else []):
            b = self.tx(c, L, y, m, 14, True, fill=TT[2], width=R - L); y = c.bbox(b)[3] + P(3)
        y += P(16); self.tx(c, L, y, "문항 양호도", 17, True); self.tx(c, L + P(104), y + P(4), "숫자는 변별도입니다. 문항을 누르면 상세 화면으로 이동합니다.", 13, fill=SUB); y += P(32)
        n = max(5, int((R - L) // P(62))); tw = (R - L) / n; th = P(45)
        for d in ([q["name"] for q in D["domains"]] or [None]):
            A = [i for i in it if d is None or i["domain"] == d]
            if d is not None:
                q = next(z["n"] for z in D["domains"] if z["name"] == d); self.tx(c, L, y, "%s  양호 %d, 주의 %d, 검토 %d" % (d, *q), 13, True, fill=SUB); y += P(22)
            for k, i in enumerate(A):
                x0, y0 = L + (k % n) * tw, y + (k // n) * (th + P(4)); t = "i%d" % i["no"]; q = i["grade"]
                c.create_rectangle(x0, y0, x0 + tw - P(4), y0 + th, fill=GB[q], outline="#fff0d1" if q == 1 else GB[q], tags=t)
                self.tx(c, x0 + tw / 2 - P(2), y0 + P(14), i["name"][:7], 13, True, GT[q], "center", tags=t); self.tx(c, x0 + tw / 2 - P(2), y0 + P(32), nf(i["r"], 3), 11, False, GT[q], "center", tags=t)
                self.hover(c, t, self.desc(i), i["no"])
            y += ((len(A) - 1) // n + 1) * (th + P(4)) + P(8)
        y += P(18); self.tx(c, L, y, "난이도와 변별도", 17, True); y += P(34); H = P(360)
        self.scatter(c, D, L, y, R - L, H); y += H + P(24)
        c.config(scrollregion=(0, 0, c.winfo_width(), y))

    def scatter(self, c, D, x, y, w, h):
        P, T = self.px, D["T"]; A = [i for i in D["items"] if i["r"] is not None]; rs = [i["r"] for i in A]
        import math
        y0, y1 = min(0, math.floor((min(rs) - .02) * 10) / 10), max(.4, math.ceil((max(rs) + .02) * 10) / 10)
        l, r, t, b = x + P(46), x + w - P(24), y + P(6), y + h - P(44); X = lambda v: l + v * (r - l); Y = lambda v: t + (y1 - v) / (y1 - y0) * (b - t)
        if Y(T["r_warn"]) > t and T["p_high"] > T["p_warn"]:
            c.create_rectangle(X(T["p_warn"]), t, X(T["p_high"]), Y(T["r_warn"]), fill="#e4f7f0", outline=""); self.tx(c, X(T["p_warn"]) + P(7), t + P(4), "양호 구간", 12, fill=TT[0])
        k = 0; step = .1 if y1 - y0 <= 1.01 else .2
        while y0 + k * step <= y1 + 1e-9:
            v = y0 + k * step; c.create_line(l, Y(v), r, Y(v), fill="#b4bdd3" if abs(v) < 1e-9 else "#e6e9f3"); self.tx(c, l - P(7), Y(v), nf(v, 1), 12, fill=SUB, anchor="e"); k += 1
        for k in range(6):
            self.tx(c, X(k / 5), b + P(7), "%d%%" % (k * 20), 12, fill=SUB, anchor="n")
        c.create_line(l, Y(T["r_low"]), r, Y(T["r_low"]), fill=GC[2], dash=(4, 4)); self.tx(c, l + P(5), Y(T["r_low"]) - P(2), "변별도 " + nf(T["r_low"]), 12, fill=TT[2], anchor="sw")
        self.tx(c, (l + r) / 2, b + P(26), "정답률 (왼쪽일수록 어려움)", 12, fill=SUB, anchor="n"); c.create_text(x + P(8), (t + b) / 2, text="변별도", angle=90, font=self.f(12), fill=SUB)
        if D["summary"]["target"] is not None:
            q = X(D["summary"]["target"] / 100); c.create_line(q, t, q, b, fill=INK, dash=(5, 4)); self.tx(c, q - P(6), t + P(4), "목표 %g%%" % D["summary"]["target"], 12, anchor="ne")
        pts = [(X(i["p"]), Y(i["r"])) for i in A]
        for i in sorted(A, key=lambda i: i["grade"]):
            tg = "s%d" % i["no"]; self.mark(c, i["grade"], X(i["p"]), Y(i["r"]), P(5), tg); self.hover(c, tg, self.desc(i), i["no"])
        used = []
        for i in sorted([i for i in A if i["grade"]], key=lambda i: (-i["grade"], i["r"])):
            px, py = X(i["p"]), Y(i["r"]); tw = P(8) * len(i["name"])
            for dx, dy, a in ((P(9), 0, "w"), (-P(9), 0, "e"), (0, -P(13), "center"), (0, P(14), "center")):
                x0 = px + dx - (tw if a == "e" else tw / 2 if a == "center" else 0); q = py + dy
                if x0 < l or x0 + tw > r or any(abs(u[1] - q) < P(12) and x0 < u[0] + u[2] + 3 and u[0] < x0 + tw + 3 for u in used) or any((u, z) != (px, py) and x0 - P(5) < u < x0 + tw + P(5) and abs(z - q) < P(9) for u, z in pts):
                    continue
                used.append((x0, q, tw)); self.tx(c, px + dx, q, i["name"], 12, i["grade"] == 2, anchor=a); break

    def axis_lo(self, D, low=None):
        S = D["summary"]; m = min(S["min100"] if low is None else low, S["target"] if S["target"] is not None else 100)
        return max(0, int((m - 3) // 10 * 10))

    def goal(self, c, x, y0, y1, right):
        t = self.res["summary"]["target"]; e = x > right - self.px(120)
        c.create_line(x, y0, x, y1, fill=ORG, dash=(5, 4), width=self.px(1.6)); self.tx(c, x + self.px(-6 if e else 6), y0, "목표 평균 %s점" % nf(t, 1), 13, True, ORT, "ne" if e else "nw")

    def draw0(self):
        if not self.res:
            return
        c, P, D = self.c0, self.px, self.res; S = D["summary"]; T = S["target"]; c.delete("all")
        W = min(c.winfo_width(), P(1160)); L, R = P(30), W - P(30); y = P(20)
        if R - L < P(300):
            return
        b = self.tx(c, L, y, D["title"], 22, True, width=R - L); y = c.bbox(b)[3] + P(2)
        self.tx(c, L, y, "응시자 %s명 · %d문항 · 선지 %d개" % (format(S["N"], ","), S["K"], S["opts"]) + (" · 전체 무응답 %d명 제외" % S["excluded"] if S["excluded"] else ""), 14, fill=SUB); y += P(38)
        d = round(S["m100"] - T, 1) if T is not None else 0
        head = "평균은 100점 만점에 %s점입니다." % nf(S["m100"], 1) if T is None else "실제 평균은 %s점으로, 목표 %s점%s." % (nf(S["m100"], 1), nf(T, 1), "보다 %.1f점 %s" % (abs(d), "높습니다" if d > 0 else "낮습니다") if d else "과 같습니다")
        self.tx(c, L, y, head, 19, True); y += P(32)
        if T is not None:
            ci = "평균의 95%% 신뢰구간(%s–%s점)" % (nf(S["ci"][0], 1), nf(S["ci"][1], 1)); inn = S["ci"][0] <= T <= S["ci"][1]
            b = self.tx(c, L, y, ci + ("에 목표가 들어 있어, 목표한 난이도에서 벗어났다고 보기 어렵습니다." if inn else "이 목표를 벗어나, 목표보다 %s 출제된 것으로 보입니다." % ("쉽게" if d > 0 else "어렵게")), 14, fill=SUB, width=R - L); y = c.bbox(b)[3] + P(14)
            for t, v, f in (("목표 평균", T, "#f08a6c"), ("실제 평균", S["m100"], KEY)):
                x0, x1 = L + P(84), R - P(80); self.tx(c, L, y + P(9), t, 14, anchor="w"); c.create_rectangle(x0, y, x1, y + P(18), fill="#eceff8", outline=""); c.create_rectangle(x0, y, x0 + (x1 - x0) * v / 100, y + P(18), fill=f, outline=""); self.tx(c, R, y + P(9), nf(v, 1) + "점", 16, True, anchor="e"); y += P(28)
            y += P(8)
        st = [("표준편차", nf(S["sd100"], 1), "원점수 " + nf(S["sd"], 1)), ("최저–최고", nf(S["min100"], 1) + "–" + nf(S["max100"], 1), "원점수 %d–%d" % (S["min"], S["max"])), ("중앙값", nf(S["med100"], 1), "원점수 %g" % S["median"])] + \
            ([("목표 이상 응시자", format(S["nge"], ",") + "명", "전체의 " + pc(S["nge"] / S["N"]))] if T is not None else []) + [("신뢰도 (α)", nf(S["alpha"], 3), "측정오차 ±%s점" % nf(S["sem"] * 100 / S["K"] if S["sem"] is not None else None, 1))]
        cw = (R - L) / len(st)
        for k, (t, n, m) in enumerate(st):
            x = L + k * cw; c.create_line(x, y, x + cw - P(18), y, fill=LINE); self.tx(c, x, y + P(7), t, 13, fill=SUB); self.tx(c, x, y + P(25), n, 21, True); self.tx(c, x, y + P(55), m, 12, fill=SUB)
        y += P(80); self.tx(c, L, y, "문항당 배점을 같게 보고 100점 만점으로 환산했습니다. 원점수 만점은 %d점입니다." % S["K"], 12, fill=SUB); y += P(42)
        self.tx(c, L, y, "응시자 점수분포", 17, True); y += P(32); self.hist(c, D, L, y, R - L, P(290)); y += P(310)
        few = S["N"] <= FEW; b = self.tx(c, L, y, "응시자별 점수" if few else "응시자 순위별 점수", 16, True)
        self.tx(c, c.bbox(b)[2] + P(14), y + P(3), ("점 하나가 응시자 한 명입니다." + (" 진한 점은 목표 평균 이상, 옅은 점은 미만입니다." if T is not None else "")) if few else "점수가 높은 순으로 세웠을 때 상위 몇 %가 몇 점인지 보여줍니다." + (" 목표 이상은 상위 %s입니다." % pc(S["nge"] / S["N"]) if T is not None else ""), 13, fill=SUB); y += P(32); (self.people if few else self.ranks)(c, D, L, y, R - L, P(270)); y += P(296)
        if D["domains"]:
            self.tx(c, L, y, "영역별 평균과 표준편차", 17, True); y += P(26); self.tx(c, L, y, "점은 영역 평균, 옅은 띠는 평균에서 표준편차 1배 범위입니다.", 13, fill=SUB); y += P(28); y = self.dom_chart(c, D, L, y, R - L) + P(10)
        c.config(scrollregion=(0, 0, c.winfo_width(), y + P(20)))

    def hist(self, c, D, x, y, w, h):
        P, S, K = self.px, D["summary"], D["summary"]["K"]; u = 100 / K; bw = max(1, int(5 / u + .5)); lo = self.axis_lo(D); T = S["target"]
        import math
        l, r, t, b = x + P(44), x + w - P(16), y + P(62), y + h - P(44); X = lambda v: l + (max(lo, v) - lo) / (100 - lo) * (r - l)
        a, bins = (math.ceil(T / u - 1e-9) % bw if T is not None else 0) - bw, []
        while a < K:
            p, q = max(0, a), K if a + bw >= K else a + bw - 1
            if q >= p and q >= S["min"]:
                bins.append((p, q, sum(D["hist"][p:q + 1])))
            a += bw
        mx = max(z[2] for z in bins); st = next((q for q in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if mx / q <= 5), 2000); top = math.ceil(mx / st) * st; Y = lambda n: b - n / top * (b - t)
        for n in range(0, top + 1, st):
            c.create_line(l, Y(n), r, Y(n), fill="#e6e9f3" if n else "#b4bdd3"); self.tx(c, l - P(7), Y(n), format(n, ","), 12, fill=SUB, anchor="e")
        self.tx(c, l - P(7), t - P(18), "명", 12, fill=SUB, anchor="e")
        for k, (p, q, n) in enumerate(bins):
            tg = "h%d" % k; x0, x1 = X(p * u), X(min(K, q + 1) * u)
            if x1 - x0 < 2 or not n:
                continue
            c.create_rectangle(x0 + 1, Y(n), x1 - 1, b, fill=KEY if T is None or p * u >= T - 1e-9 else LOW, outline="", tags=tg)
            self.tx(c, (x0 + x1) / 2, Y(n) - P(2), format(n, ","), 12, True, anchor="s", tags=tg)
            self.hover(c, tg, "%s–%s점 (원점수 %d–%d)\n%s명 (%s)" % (nf(p * u, 1), nf(q * u, 1), p, q, format(n, ","), pc(n / S["N"])))
        for v in range(lo, 101, 10):
            self.tx(c, X(v), b + P(7), str(v), 12, fill=SUB, anchor="n")
        if T is not None:
            self.goal(c, X(T), y, b, r)
        m = X(S["m100"]); e = m > r - P(120); c.create_line(m, y + P(20), m, b, fill=INK, width=P(1.6)); self.tx(c, m + P(-6 if e else 6), y + P(18), "실제 평균 %s점" % nf(S["m100"], 1), 13, True, anchor="ne" if e else "nw")
        self.tx(c, (l + r) / 2, b + P(26), "총점 (100점 환산)", 12, fill=SUB, anchor="n")

    def people(self, c, D, x, y, w, h):
        P, S, A = self.px, D["summary"], D["scores"]; N = len(A); u = 100 / S["K"]; T = S["target"]; lo = self.axis_lo(D); names = D["ids"] and N <= 60
        l, r, t, b = x + P(44), x + w - P(16), y + P(8), y + h - (P(74) if names else P(44)); q = (r - l) / N; X = lambda k: l + (k + .5) * q; Y = lambda v: t + (100 - v) / (100 - lo) * (b - t); rr = max(P(3), min(P(7), q * .34))
        sp = 20 if 100 - lo > 50 else 10
        for v in range(-(-lo // sp) * sp, 101, sp):
            c.create_line(l, Y(v), r, Y(v), fill="#e6e9f3"); self.tx(c, l - P(7), Y(v), str(v), 12, fill=SUB, anchor="e")
        if T is not None:
            c.create_line(l, Y(T), r, Y(T), fill=ORG, dash=(5, 4), width=P(1.6)); up = A[-1] * u < T; self.tx(c, r, Y(T) + P(-3 if up else 4), "목표 평균 %s점" % nf(T, 1), 13, True, ORT, "se" if up else "ne")
        for k in (range(N) if N <= 600 else [*range(0, N - 1, N // 600), N - 1]):
            v = A[k] * u; hit = T is None or v >= T - 1e-9; tg = "p%d" % k; c.create_oval(X(k) - rr, Y(v) - rr, X(k) + rr, Y(v) + rr, fill=KEY if hit else "#9db1ee", outline="", tags=tg)
            if N <= 400:
                self.hover(c, tg, "%s\n%s점 (원점수 %d)" % (D["ids"][k] if D["ids"] else "%d번째" % (k + 1), nf(v, 1), A[k]))
            if names:
                c.create_text(X(k), b + P(6), text=str(D["ids"][k])[:8], angle=90, anchor="e", font=self.f(11), fill=SUB)
        if not names:
            st = next((z for z in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if N / z <= 12), 2000)
            for k in range(st, N + 1, st):
                self.tx(c, X(k - 1), b + P(7), format(k, ","), 12, fill=SUB, anchor="n")
        self.tx(c, (l + r) / 2, y + h - P(18), "응시자 (점수가 높은 순)", 12, fill=SUB, anchor="n")

    def ranks(self, c, D, x, y, w, h):
        P, S, A = self.px, D["summary"], D["scores"]; N = len(A); u = 100 / S["K"]; T = S["target"]; lo = self.axis_lo(D)
        l, r, t, b = x + P(44), x + w - P(16), y + P(8), y + h - P(44); X = lambda p: l + p * (r - l); Y = lambda v: t + (100 - v) / (100 - lo) * (b - t); at = lambda p: A[min(N - 1, max(0, -int(-p * N // 1) - 1))] * u
        cut = N if T is None else S["nge"]
        for a, z, f, g in ((0, cut, KEY, "#dfe7fe"), (cut, N, "#9db1ee", "#eef1fb")):
            if z <= a:
                continue
            p, k = [], a
            while k < z:
                e = k
                while e < z and A[e] == A[k]:
                    e += 1
                p += [X(k / N), Y(A[k] * u), X(e / N), Y(A[k] * u)]; k = e
            c.create_polygon(X(a / N), b, *p, X(z / N), b, fill=g, outline=""); c.create_line(*p, fill=f, width=P(3.5), joinstyle="round", capstyle="round")
        sp = 20 if 100 - lo > 50 else 10
        for v in range(-(-lo // sp) * sp, 101, sp):
            c.tag_lower(c.create_line(l, Y(v), r, Y(v), fill="#e6e9f3")); self.tx(c, l - P(7), Y(v), str(v), 12, fill=SUB, anchor="e")
        if T is not None:
            up = A[-1] * u < T; c.create_line(l, Y(T), r, Y(T), fill=ORG, dash=(5, 4), width=P(1.6)); self.tx(c, r, Y(T) + P(-3 if up else 4), "목표 평균 %s점" % nf(T, 1), 13, True, ORT, "se" if up else "ne")
        for p in (.1, .25, .5, .75, .9):
            v = at(p); q, m = X(p), Y(v); k = P(6); tg = "r%d" % (p * 100); c.create_oval(q - k, m - k, q + k, m + k, fill="white", outline=INK, width=P(2.5), tags=tg)
            near = T is not None and abs(m + P(19) - Y(T)) < P(13); self.tx(c, q, m + P(-10 if near else 10), nf(v, 1), 14, True, anchor="s" if near else "n", tags=tg); self.hover(c, tg, "상위 %d%%: %s점 이상" % (round(p * 100), nf(v, 1)))
        for p, s, a in [(0, "1등", "nw"), (1, format(N, ",") + "등", "ne")] + [(p, "상위 %d%%" % round(p * 100), "n") for p in (.1, .25, .5, .75, .9)]:
            self.tx(c, X(p), b + P(7), s, 12, fill=SUB, anchor=a)
        self.tx(c, (l + r) / 2, y + h - P(18), "응시자 순위 (점수가 높은 순)", 12, fill=SUB, anchor="n")

    def dom_chart(self, c, D, x, y, w):
        P, S = self.px, D["summary"]; T = S["target"]; A = D["domains"] + [dict(name="전체", k=S["K"], m100=S["m100"], sd100=S["sd100"], alpha=S["alpha"], all=1)]
        cols = [("문항 수", 62), ("평균", 58), ("표준편차", 74)] + ([("목표와의 차이", 98)] if T is not None else []) + [("신뢰도", 66)]; tw = P(sum(q[1] for q in cols))
        lo = self.axis_lo(D, min(d["m100"] - d["sd100"] for d in A)); l, r = x + P(140), x + w - tw - P(24); X = lambda v: l + (min(100, max(lo, v)) - lo) / (100 - lo) * (r - l); t = y + P(24); rh = P(42); b = t + rh * len(A)
        for v in range(lo, 101, 10):
            c.create_line(X(v), t, X(v), b, fill="#e6e9f3"); self.tx(c, X(v), b + P(6), str(v), 12, fill=SUB, anchor="n")
        if T is not None:
            self.goal(c, X(T), t - P(20), b, r)
        q = x + w - tw
        for n, cw in cols:
            q += P(cw); self.tx(c, q, t - P(6), n, 12, True, SUB, "se")
        for k, d in enumerate(A):
            m = t + (k + .5) * rh + P(3); al = "all" in d; f = INK if al else KEY; g = "#c9cede" if al else "#c5d3fb"; top = t + k * rh
            c.create_line(x + w - tw - P(6), top, x + w, top, fill=NAVY if al or not k else LINE)
            self.tx(c, l - P(12), m, d["name"][:10], 14, al, anchor="e"); c.create_line(X(d["m100"] - d["sd100"]), m, X(d["m100"] + d["sd100"]), m, fill=g, width=P(9), capstyle="round")
            c.create_oval(X(d["m100"]) - P(6), m - P(6), X(d["m100"]) + P(6), m + P(6), fill=f, outline="white", width=P(1.5)); q = x + w - tw
            for (n, cw), v in zip(cols, [str(d["k"]), nf(d["m100"], 1), nf(d["sd100"], 1)] + ([("+" if d["m100"] > T else "") + nf(d["m100"] - T, 1)] if T is not None else []) + [nf(d["alpha"], 3)]):
                q += P(cw); self.tx(c, q, m, v, 13, al or n in ("평균", "표준편차"), anchor="e")
        return b + P(26)

    def draw2(self):
        if not self.res:
            return
        c, P = self.c2, self.px; i = self.res["items"][self.sel - 1]; g = i["grade"]; c.delete("all"); L, R = P(30), min(c.winfo_width(), P(980)) - P(26)
        if R - L < P(300):
            return
        y = P(18); b = self.tx(c, L, y, label(i), 24, True); x = c.bbox(b)[2] + P(12)
        t = self.tx(c, x + P(10), y + P(17), GN[g], 14, True, TT[g], "w"); q = c.bbox(t); r = c.create_rectangle(q[0] - P(9), q[1] - P(3), q[2] + P(9), q[3] + P(3), fill=TB[g], outline=""); c.tag_lower(r, t)
        y += P(46); st = [("정답", i["key"]), ("정답률", pc(i["p"])), ("변별도", nf(i["r"], 3)), ("교정 변별도", nf(i["rc"], 3)), ("상하위 차이", nf(i["D"])), ("제거 시 신뢰도", nf(i["aid"], 3))]
        if i["domain"]:
            self.tx(c, L, y - P(4), "영역: " + i["domain"] + ", 영역 상관 " + nf(i["rd"], 3), 14, fill=SUB); y += P(24)
        cw = (R - L) / len(st)
        for k, (a, v) in enumerate(st):
            c.create_line(L + k * cw, y, L + (k + 1) * cw - P(12), y, fill=LINE); self.tx(c, L + k * cw, y + P(7), a, 12, fill=SUB); self.tx(c, L + k * cw, y + P(24), v, 18, True)
        y += P(68)
        for f in i["flags"]:
            self.mark(c, f[0], L + P(6), y + P(10), P(5)); self.tx(c, L + P(20), y, f[1], 14, True); b = self.tx(c, L + P(134), y, f[2], 14, width=R - L - P(134)); y = c.bbox(b)[3] + P(5)
        if not i["flags"]:
            self.tx(c, L, y, "점검할 신호가 없습니다.", 14, fill=TT[0]); y += P(24)
        y += P(18); self.tx(c, L, y, "선지별 반응", 17, True); y += P(34); xs = [R - P(222), R - P(148), R - P(74), R]; bl = L + P(44); bm = xs[0] - P(74) - bl
        for v, a in zip(xs, ("선택률", "상위 27%", "하위 27%", "총점 상관")):
            self.tx(c, v, y, a, 12, fill=SUB, anchor="ne")
        self.tx(c, L, y, "선지", 12, fill=SUB); y += P(21); c.create_line(L, y, R, y, fill=NAVY, width=2)
        for o in i["opts"]:
            if o["key"]:
                c.create_rectangle(L, y + 1, R, y + P(32), fill="#eef2ff", outline="")
            m = y + P(16); self.tx(c, L + P(14), m, o["o"], 15, o["key"], "#2350c8" if o["key"] else INK, "center"); c.create_rectangle(bl, m - P(6), bl + max(1, bm * o["p"]), m + P(6), fill=ocol(i, o)[0], outline="")
            for v, a in zip(xs, (pc(o["p"]), pc(o["hi"]), pc(o["lo"]), nf(o["r"], 3))):
                self.tx(c, v - P(4), m, a, 13, o["key"], anchor="e")
            y += P(32); c.create_line(L, y, R, y, fill=LINE)
        self.tx(c, L, y + P(8), "파란 줄이 정답입니다. 무응답 %s, 중복 마킹 %s" % (pc(i["omit"]), pc(i["multi"])), 13, fill=SUB); y += P(50)
        q = self.item_scale(self.sel); on = bool((self.res.get("irt") or {}).get("on")); wide = on and R - L >= P(620); hw = (R - L - P(30)) / 2 if wide else min(R - L, P(660)); y0 = y
        self.tx(c, L, y, "점수 집단별 선택률 (CTT)", 17, True); y += P(28); self.tx(c, L, y, "정답은 점수가 높은 집단으로 갈수록 올라가야 정상입니다.", 13, fill=SUB, width=hw); y += P(44 if wide else 30)
        S = [o for o in i["opts"] if o["key"] or o["p"] > 0]; x = L
        for o in S:
            f, dd = ocol(i, o); c.create_line(x, y + P(9), x + P(24), y + P(9), fill=f, width=P(3 if o["key"] else 2), dash=dd); z = self.tx(c, x + P(28), y, o["o"] + "번" + (" 정답" if o["key"] else ""), 13, o["key"]); x = c.bbox(z)[2] + P(12)
        y += P(32); l, r, t, b = L + P(44), L + hw, y, y + P(230); X = lambda k: l + P(30) + k * (r - l - P(60)) / 3; Y = lambda v: b - v * (b - t)
        for v in (0, .25, .5, .75, 1):
            c.create_line(l, Y(v), r, Y(v), fill="#b4bdd3" if v == 0 else "#e6e9f3"); self.tx(c, l - P(7), Y(v), pc(v, 0), 12, fill=SUB, anchor="e")
        for k, a in enumerate(("하", "중하", "중상", "상")):
            self.tx(c, X(k), b + P(7), a, 12, fill=SUB, anchor="n"); self.tx(c, X(k), b + P(23), format(self.res["summary"]["ng"][k], ",") + "명", 11, fill=SUB, anchor="n")
        for o in sorted(S, key=lambda o: o["key"]):
            p = [(X(k), Y(v)) for k, v in enumerate(o["g"]) if v is not None]; f, dd = ocol(i, o)
            if len(p) > 1:
                c.create_line(*[z for q in p for z in q], fill=f, width=P(3 if o["key"] else 2), dash=dd)
            for u, z in p:
                rr = P(4 if o["key"] else 2.5); c.create_oval(u - rr, z - rr, u + rr, z + rr, fill=f, outline="white")
        if on:
            x, y = (L + hw + P(30), y0) if wide else (L, b + P(64)); self.tx(c, x, y, "문항반응곡선 (IRT)", 17, True); y += P(28)
            if q:
                sc, j = q; bad = j["mis"] or j["over"]
                self.tx(c, x, y, "점(실제 정답률)이 선(%s 모형)에 가까울수록 모형에 맞습니다. %s 척도로 계산했습니다." % (self.res["irt"]["label"], sc["name"]), 13, fill=SUB, width=hw); y += P(44)
                self.tx(c, x, y, j["notes"][0] + "." if bad else "모형과 뚜렷하게 어긋나지 않습니다.", 13, True, TT[2] if j["mis"] else "#2350c8" if j["over"] else TT[0]); y += P(24); self.i_icc(c, sc, j, x, y, hw, P(282)); b = max(b, y + P(260))
            else:
                no = next((w for z in self.res["irt"]["scales"] for n, w in z["excluded"] if n == self.sel), ""); self.tx(c, x, y, "IRT 계산에서 뺀 문항입니다%s." % ("(%s)" % no if no else ""), 13, fill=SUB, width=hw); b = max(b, y)
        c.config(scrollregion=(0, 0, c.winfo_width(), b + P(50)))

    def item_scale(self, no):
        """문항이 들어 있는 대표 척도와 그 문항의 IRT 결과. 전체 척도를 쓰기 어려우면 영역 척도에서 찾는다"""
        D = self.res.get("irt") or {}
        if not D.get("on"):
            return None
        S = D["scales"]
        return next(((s, i) for s in (S[1:] if D["first"] else S[:1]) if s["ok"] for i in s["items"] if i["no"] == no), None)

    # ------------------------------------------------------------ IRT
    def v_irt(self):
        P = self.px; fr = tk.Frame(self.nb, bg="white"); self.nb.add(fr, text="IRT 분석"); self.i_sel = None
        q = self.i_bar = tk.Frame(fr, bg="white"); self.t_sc = tk.StringVar(self)
        self.lab(q, "척도", 14, True).pack(side="left", padx=(P(30), P(10)))
        self.i_cb = ttk.Combobox(q, textvariable=self.t_sc, state="readonly", font=self.f(14), width=24); self.i_cb.pack(side="left")
        self.i_cb.bind("<<ComboboxSelected>>", lambda e: self.pick_scale())
        w = self.i_box = tk.Frame(fr, bg="white"); w.pack(fill="both", expand=True)
        self.c3 = tk.Canvas(w, bg="white", highlightthickness=0, yscrollincrement=P(24)); sb = ttk.Scrollbar(w, command=self.c3.yview)
        self.c3.config(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); self.c3.pack(fill="both", expand=True)
        self.c3.bind("<Configure>", lambda e: self.later("c3", self.draw3)); self.wheel(self.c3)

    def fill_irt(self):
        D = self.res.get("irt") or {}; n = [s["name"] for s in D.get("scales", [])]; on = bool(D.get("on"))
        self.i_cb.config(values=n); self.i_bar.pack_forget()
        if on and len(n) > 1:
            self.i_bar.pack(fill="x", pady=(self.px(14), 0), before=self.i_box)
        if on:
            self.nb.add(self.fr_i); self.t_sc.set(n[D["first"]]); self.pick_scale()
        else:
            self.nb.hide(self.fr_i); self.draw3()

    def scale(self):
        return self.res["irt"]["scales"][max(0, self.i_cb.current())]

    def pick_scale(self):
        self.i_cb.selection_clear(); s = self.scale(); it = self.res["items"]; N = lambda v, d=2: (v, nf(v, d)); num = all(i["name"].isdigit() for i in it)
        nm = lambda no: (int(it[no - 1]["name"]) if num else it[no - 1]["name"], it[no - 1]["name"])
        rows = [(r["no"], "", [nm(r["no"]), (r["p"], pc(r["p"])), N(r["a"]), N(r["sa"]), N(r["b"]), N(r["sb"]), (", ".join(r["notes"]),) * 2]) for r in s.get("items", [])]
        rows += [(no, "", [nm(no), (it[no - 1]["p"], pc(it[no - 1]["p"]))] + [(None, "–")] * 4 + [("제외: " + w,) * 2]) for no, w in s["excluded"]]
        rows.sort(key=lambda r: int(r[0]))
        self.table("i", [("문항", 80, "center"), ("정답률", 90, "e"), ("변별도(a)", 100, "e"), ("a 표준오차", 100, "e"), ("난이도(b)", 100, "e"), ("b 표준오차", 100, "e"), ("비고", 300, "w")], rows)
        self.i_sel = s["items"][0]["no"] if s["ok"] else None; self.c3.yview_moveto(0); self.draw3()

    def pick_item(self, no):
        self.i_sel = no; self.tip.place_forget(); self.draw3()

    def draw3(self):
        if not self.res:
            return
        c, P, D = self.c3, self.px, self.res.get("irt") or {}; c.delete("all"); L, R = P(30), min(c.winfo_width(), P(1160)) - P(30); y = P(20)
        if R - L < P(300):
            return
        if not D.get("on"):
            self.tx(c, L, y, "IRT 분석을 하지 않았습니다", 19, True); self.tx(c, L, y + P(34), D.get("why", ""), 14, fill=SUB, width=R - L)
            return c.config(scrollregion=(0, 0, c.winfo_width(), c.winfo_height()))
        s = self.scale(); b = self.tx(c, L, y, "%s 척도 · %s · %d문항" % (s["name"], D["label"], s["k"]), 19, True)
        if s["ok"] and s["level"] is not None:
            g = s["level"]; x = c.bbox(b)[2] + P(22); t = self.tx(c, x, y + P(13), IL[g], 14, True, TT[g], "w"); q = c.bbox(t)
            c.tag_lower(c.create_rectangle(q[0] - P(9), q[1] - P(3), q[2] + P(9), q[3] + P(3), fill=TB[g], outline=""), t)
        y += P(36)
        for m in (s["msg"] if s["ok"] else [s["why"]]) + D["notes"]:
            b = self.tx(c, L, y, m, 14, width=R - L); y = c.bbox(b)[3] + P(3)
        if s["excluded"]:
            w = {}
            for no, z in s["excluded"]:
                w.setdefault(z, []).append(self.res["items"][no - 1]["name"])
            b = self.tx(c, L, y, "계산에서 뺀 문항: " + ", ".join("%s %s" % (z, "·".join(v)) for z, v in w.items()), 13, fill=SUB, width=R - L); y = c.bbox(b)[3] + P(3)
        if not s["ok"]:
            return c.config(scrollregion=(0, 0, c.winfo_width(), max(y, c.winfo_height())))
        y += P(14); st = [("RMSEA (%.2f 이하 권장)" % irt.FIT_OK[0], nf(s["rmsea"], 3)), ("CFI (%.2f 이상 권장)" % irt.FIT_OK[1], nf(s["cfi"], 3)), ("능력 추정 신뢰도", nf(s["rel"], 3)), ("가장 정확한 능력(θ)", nf(s["peak"], 1)), ("의존 의심 문항 쌍", "%d개" % s["ndep"]), ("모형과 어긋난 문항", "%d개" % s["nmis"])]
        cw = (R - L) / len(st)
        for k, (a, v) in enumerate(st):
            c.create_line(L + k * cw, y, L + (k + 1) * cw - P(12), y, fill=LINE); self.tx(c, L + k * cw, y + P(7), a, 12, fill=SUB); self.tx(c, L + k * cw, y + P(24), v, 18, True)
        y += P(62)
        if s["dep"]:
            n = lambda k: self.res["items"][k - 1]["name"]
            b = self.tx(c, L, y, "의존이 의심되는 쌍(잔차 상관): " + ", ".join("%s–%s (%s)" % (n(i), n(j), nf(v)) for i, j, v in s["dep"][:6]) + (" 외 %d개" % (s["ndep"] - 6) if s["ndep"] > 6 else ""), 13, fill=SUB, width=R - L); y = c.bbox(b)[3]
        y += P(20); g = P(36); w = (R - L - g) / 2; h = P(290); x2 = L + w + g
        self.tx(c, L, y, "응시자 능력과 문항 난이도", 17, True); self.tx(c, x2, y, "검사정보함수", 17, True); y += P(26)
        self.tx(c, L, y, "위는 응시자, 아래는 문항입니다. 두 분포가 겹칠수록 수준에 맞는 시험입니다.", 12, fill=SUB, width=w); self.tx(c, x2, y, "높은 곳일수록 그 능력 수준을 정확하게 잽니다.", 12, fill=SUB, width=w); y += P(36)
        self.i_wright(c, s, L, y, w, h); self.i_info(c, D, s, x2, y, w, h); y += h + P(30)
        self.tx(c, L, y, "능력과 백분위", 17, True); self.tx(c, x2, y, "백분위별 능력수준", 17, True); y += P(26)
        self.tx(c, L, y, "그 능력보다 낮은 응시자가 몇 %인지 보여줍니다. 응시자별 값은 ‘응시자 능력’ 탭에 있습니다.", 12, fill=SUB, width=w); self.tx(c, x2, y, "예상 정답률은 그 능력에서 이 척도의 문항을 맞힐 평균 확률입니다.", 12, fill=SUB, width=w); y += P(36)
        self.i_pct(c, D, s, L, y, w, h); self.i_ptab(c, s, x2, y, w); y += h + P(30)
        two = D["model"] == "2PL"; y0 = y
        self.tx(c, L, y, "문항 난이도와 " + ("변별도" if two else "정답률"), 17, True); self.tx(c, x2, y, "%s 문항반응곡선" % label(self.res["items"][self.i_sel - 1]), 17, True); y += P(26)
        self.tx(c, L, y, "점을 누르면 오른쪽에 문항반응곡선이 나옵니다. 주황색은 비고가 있는 문항입니다.", 12, fill=SUB, width=w); self.tx(c, x2, y, "선은 모형, 점은 능력 집단별 실제 정답률입니다. 가까울수록 모형에 잘 맞습니다.", 12, fill=SUB, width=w); y += P(36)
        self.i_items(c, s, two, L, y, w, h); self.i_icc(c, s, next(i for i in s["items"] if i["no"] == self.i_sel), x2, y, w, h); y += h + P(30)
        self.tx(c, L, y, "모든 문항의 반응곡선", 17, True); y += P(26)
        b = self.tx(c, L, y, ("빨간 제목은 실제 정답률이 모형과 어긋난 %d문항입니다. " % s["nmis"] if s["nmis"] else "모형과 뚜렷하게 어긋난 문항은 없습니다. ") + ("파란 제목은 모형보다 변별이 높은 %d문항으로, 문제로 보지 않습니다. " % s["nover"] if s["nover"] else "") + "곡선이 가파를수록 능력을 잘 구분하고, 오른쪽에 있을수록 어렵습니다. 누르면 위에서 크게 볼 수 있습니다.", 12, fill=SUB, width=R - L); y = c.bbox(b)[3] + P(12)
        y = self.i_grid(c, s, L, y, R - L, y0) + P(20)
        c.config(scrollregion=(0, 0, c.winfo_width(), y))

    def i_axis(self, c, x, y, w, h, ticks, lab, left=46):
        """θ를 가로축으로 쓰는 그래프의 틀. ticks: (값 0~1, 글자)"""
        P = self.px; l, r, t, b = x + P(left), x + w - P(10), y + P(8), y + h - P(44)
        for v, a in ticks:
            q = b - v * (b - t); c.create_line(l, q, r, q, fill="#e6e9f3" if v else "#b4bdd3"); self.tx(c, l - P(7), q, a, 12, fill=SUB, anchor="e")
        for v in range(-4, 5, 2):
            self.tx(c, l + (v + 4) / 8 * (r - l), b + P(7), str(v), 12, fill=SUB, anchor="n")
        self.tx(c, (l + r) / 2, b + P(26), lab, 12, fill=SUB, anchor="n")
        return l, r, t, b

    def i_wright(self, c, s, x, y, w, h):
        P = self.px; l, r, t, b = self.i_axis(c, x, y, w, h, [], "능력(θ)과 난이도(b). 양 끝 칸은 그 밖의 값을 포함합니다", 10); n = s["hist"]; m = [0] * 16; N = sum(n)
        for i in s["items"]:
            m[int(min(15, max(0, (i["b"] + 4) // .5)))] += 1
        z = t + P(16) + (b - t - P(46)) * .55; u = (r - l) / 16; f1, f2 = (z - t - P(16)) / max(n), (b - P(30) - z) / max(m)
        for k in range(16):
            x0 = l + k * u; rg = "%s ~ %s" % (nf(k / 2 - 4, 1), nf(k / 2 - 3.5, 1))
            for v, f, col, a, tg in ((n[k], -f1, KEY, "능력 %s\n응시자 %s명 (%s)" % (rg, format(n[k], ","), pc(n[k] / N)), "p%d" % k), (m[k], f2, "#f2683c", "난이도 %s\n%d문항" % (rg, m[k]), "q%d" % k)):
                if v:
                    c.create_rectangle(x0 + 1, z, x0 + u - 1, z + v * f, fill=col, outline="", tags=tg); self.hover(c, tg, a)
                    self.tx(c, x0 + u / 2, z + v * f + P(-2 if f < 0 else 2), format(v, ","), 11, anchor="s" if f < 0 else "n")
        c.create_line(l, z, r, z, fill="#b4bdd3")
        self.tx(c, l, t, "응시자(명)", 12, True, KEY); self.tx(c, l, b - P(2), "문항(개)", 12, True, "#b8431c", "sw")

    def i_info(self, c, D, s, x, y, w, h):
        P = self.px; m = max(s["info"]); st = next(q for q in (.2, .5, 1, 2, 5, 10, 20, 50, 100, 1000) if m / q <= 5); top = st * max(1, -int(-m // st))
        l, r, t, b = self.i_axis(c, x, y, w, h, [(k * st / top, "%g" % (k * st)) for k in range(int(round(top / st)) + 1)], "능력(θ)")
        X = lambda v: l + (v + 4) / 8 * (r - l); Y = lambda v: b - v / top * (b - t); p = [(X(g), Y(v)) for g, v in zip(D["grid"], s["info"])]
        c.create_polygon([z for q in p + [(r, b), (l, b)] for z in q], fill="#dfe7fe", outline=""); c.create_line([z for q in p for z in q], fill=KEY, width=P(3))
        u = (r - l) / (len(p) - 1)
        for k, (g, v) in enumerate(zip(D["grid"], s["info"])):
            c.create_rectangle(p[k][0] - u / 2, t, p[k][0] + u / 2, b, fill="", outline="", tags="n%d" % k); self.hover(c, "n%d" % k, "능력 %s\n정보량 %s, 표준오차 %s" % (nf(g, 1), nf(v), nf((v + 1) ** -.5)))

    def i_pct(self, c, D, s, x, y, w, h):
        P = self.px; l, r, t, b = self.i_axis(c, x, y, w, h, [(k / 4, "%d" % (k * 25)) for k in range(5)], "능력(θ)"); X = lambda v: l + (min(4, max(-4, v)) + 4) / 8 * (r - l); Y = lambda v: b - v / 100 * (b - t)
        c.create_line([z for g, v in zip(D["grid"], s["cdf"]) for z in (X(g), Y(v))], fill=KEY, width=P(3))
        for p, v in s["pct"]:
            if p in (10, 25, 50, 75, 90):
                q = P(5); tg = "k%d" % p; c.create_oval(X(v) - q, Y(p) - q, X(v) + q, Y(p) + q, fill="white", outline=INK, width=P(2), tags=tg); self.tx(c, X(v) + P(10), Y(p) + P(8), nf(v), 12, True, anchor="w"); self.hover(c, tg, "백분위 %d\n능력 %s" % (p, nf(v)))

    def i_ptab(self, c, s, x, y, w):
        P = self.px; xs = [x + w * k for k in (.2, .28, .66, 1)]; y += P(4)
        for u, a, t in zip(xs, ("ne", "nw", "ne", "ne"), ("백분위", "뜻", "능력(θ)", "예상 정답률")):
            self.tx(c, u, y, t, 12, fill=SUB, anchor=a)
        y += P(21); c.create_line(x, y, x + w, y, fill=NAVY, width=2); it = s["items"]
        for p, v in s["pct"][::-1]:
            m = y + P(15); e = float(irt.prob([i["a"] for i in it], [i["b"] for i in it], v).mean())
            for u, a, t in zip(xs, "ewee", (str(p), "가운데" if p == 50 else "상위 %d%%" % (100 - p) if p > 50 else "하위 %d%%" % p, nf(v), pc(e))):
                self.tx(c, u, m, t, 13, u == xs[0], anchor=a)
            y += P(30); c.create_line(x, y, x + w, y, fill=LINE)

    def i_items(self, c, s, two, x, y, w, h):
        P = self.px; A = s["items"]; m = max(1.5, -int(-max(i["a"] for i in A) * 2 // 1) / 2) if two else 1
        l, r, t, b = self.i_axis(c, x, y, w, h, [(k / 4, "%.2g" % (k * m / 4) if two else "%d%%" % (k * 25)) for k in range(5)] if not two or m % 1 == 0 else [(k * .5 / m, "%.1f" % (k * .5)) for k in range(int(m * 2) + 1)], "난이도(b, 오른쪽일수록 어려움)")
        for i in sorted(A, key=lambda i: (i["no"] == self.i_sel, bool(i["notes"]))):
            u, v = l + (min(4, max(-4, i["b"])) + 4) / 8 * (r - l), b - (i["a"] / m if two else i["p"]) * (b - t); tg = "z%d" % i["no"]; q = P(8 if i["no"] == self.i_sel else 5)
            c.create_oval(u - q, v - q, u + q, v + q, fill=GC[1] if i["notes"] else KEY, outline=INK if i["no"] == self.i_sel else "white", width=P(2) if i["no"] == self.i_sel else 1, tags=tg)
            self.hover(c, tg, "%s\n난이도 %s, 변별도 %s\n정답률 %s" % (label(self.res["items"][i["no"] - 1]), nf(i["b"]), nf(i["a"]), pc(i["p"])) + ("\n" + ", ".join(i["notes"]) if i["notes"] else ""))
            c.tag_bind(tg, "<Button-1>", lambda e, n=i["no"]: self.pick_item(n))

    def i_grid(self, c, s, x, y, w, back):
        """모든 문항의 곡선을 작게 늘어놓는다. back: 문항을 눌렀을 때 돌아갈 높이"""
        P = self.px; n = max(3, int(w // P(165))); g = P(10); cw = (w - g * (n - 1)) / n; ch = P(118)

        def pick(no):
            self.pick_item(no); r = c.cget("scrollregion").split(); c.yview_moveto(max(0, back - P(10)) / max(1, float(r[3])))
        for k, i in enumerate(s["items"]):
            x0, y0 = x + k % n * (cw + g), y + k // n * (ch + g); l, r, t, b = x0 + P(8), x0 + cw - P(8), y0 + P(28), y0 + ch - P(10); tg = "g%d" % i["no"]; on = i["no"] == self.i_sel
            c.create_rectangle(x0, y0, x0 + cw, y0 + ch, fill=(bg := "#fdf1f4" if i["mis"] else "#e8eefe" if i["over"] else SOFT), outline=INK if on else bg, tags=tg)
            self.tx(c, l, y0 + P(6), label(self.res["items"][i["no"] - 1])[:9], 13, True, TT[2] if i["mis"] else "#2350c8" if i["over"] else INK, tags=tg); self.tx(c, r, y0 + P(8), "b " + nf(i["b"]), 11, fill=SUB, anchor="ne", tags=tg)
            for v in (0, .5, 1):
                c.create_line(l, b - v * (b - t), r, b - v * (b - t), fill="#dfe3ef", tags=tg)
            self.i_curve(c, s, i, l, r, t, b, 2, 2.5, 25, tg)
            self.hover(c, tg, "%s\n난이도 %s, 변별도 %s\n정답률 %s" % (label(self.res["items"][i["no"] - 1]), nf(i["b"]), nf(i["a"]), pc(i["p"])) + ("\n" + ", ".join(i["notes"]) if i["notes"] else ""))
            c.tag_bind(tg, "<Button-1>", lambda e, q=i["no"]: pick(q))
        return y + ((len(s["items"]) - 1) // n + 1) * (ch + g)

    def i_curve(self, c, s, i, l, r, t, b, lw, dot, n, tg=()):
        """모형 곡선과 능력 집단별 실제 정답률. 어긋난 문항은 둘 사이를 빨간 선으로 잇는다"""
        P = self.px; X = lambda v: l + (min(4, max(-4, v)) + 4) / 8 * (r - l); Y = lambda v: b - v * (b - t); th = [8 * k / (n - 1) - 4 for k in range(n)]
        pr = irt.prob([i["a"]], [i["b"]], th + s["group"])[:, 0].tolist()
        for g, v, e in zip(s["group"], i["obs"], pr[n:]):
            if i["mis"]:
                c.create_line(X(g), Y(v), X(g), Y(e), fill=GC[2], width=P(lw), tags=tg)
        c.create_line([z for u, v in zip(th, pr) for z in (X(u), Y(v))], fill=KEY, width=P(lw), tags=tg); q = P(dot)
        for k, (g, v) in enumerate(zip(s["group"], i["obs"])):
            c.create_oval(X(g) - q, Y(v) - q, X(g) + q, Y(v) + q, fill="white", outline=GC[2] if i["mis"] else INK, width=P(1.5 if dot < 4 else 2), tags=tg or "o%d" % k)

    def i_icc(self, c, s, i, x, y, w, h):
        P = self.px
        l, r, t, b = self.i_axis(c, x, y, w, h, [(k / 4, "%d%%" % (k * 25)) for k in range(5)], "능력(θ)")
        self.i_curve(c, s, i, l, r, t, b, 3, 5, 81)
        for k, (g, v) in enumerate(zip(s["group"], i["obs"])):
            self.hover(c, "o%d" % k, "능력 %s 집단\n실제 정답률 %s" % (nf(g), pc(v)))
        self.tx(c, l + P(8), t + P(4), "난이도 %s (±%s)\n변별도 %s (±%s)" % (nf(i["b"]), nf(i["sb"]), nf(i["a"]), nf(i["sa"])) + ("\n" + i["notes"][0] if i["mis"] or i["over"] else ""), 12, fill=SUB)

    # ------------------------------------------------------------ 저장
    def ask_save(self, title, name, ext):
        name = "".join("_" if ch in '\\/:*?"<>|' else ch for ch in name)
        return filedialog.asksaveasfilename(parent=self, title=title, initialdir=os.path.dirname(self.path) or None, initialfile=name, defaultextension=ext, filetypes=[(ext[1:].upper() + " 파일", "*" + ext)])

    def write(self, p, make, what):
        if not p:
            return

        def fn():
            b = make()
            with open(p, "wb") as fp:
                fp.write(b)

        def done(_):
            if messagebox.askyesno("문항분석기", "%s 저장했습니다.\n%s\n\n지금 열어 볼까요?" % (what, p), parent=self):
                try:
                    os.startfile(p)
                except (OSError, AttributeError):
                    messagebox.showinfo("문항분석기", "파일을 바로 열 수 없습니다. 저장한 폴더에서 열어 주세요.", parent=self)
        self.work("파일을 만드는 중입니다", fn, done)

    def save_html(self):
        self.write(self.ask_save("보고서 저장", self.stem + "_문항분석보고서.html", ".html"), lambda: export.report_html(self.res), "보고서를")

    def save_xlsx(self):
        self.write(self.ask_save("엑셀 저장", self.stem + "_문항분석결과.xlsx", ".xlsx"), lambda: export.result_xlsx(self.res, self.det), "엑셀 결과표를")

    def save_tpl(self):
        self.write(self.ask_save("입력 양식 저장", "문항분석_입력양식.xlsx", ".xlsx"), export.template_xlsx, "입력 양식을")


if __name__ == "__main__":
    try:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        a = [x for x in sys.argv[1:] if os.path.isfile(x)]
        App(a[0] if a else None).mainloop()
    except Exception:
        log(traceback.format_exc())
        raise
