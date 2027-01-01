# -*- coding: utf-8 -*-
"""배포 파일을 만든다.

사용법:  python build/build.py
결과:    dist/ItemAnalyzerIRT_Portable_<버전>.zip   압축만 풀어 쓰는 버전
         dist/ItemAnalyzerIRT_Setup_<버전>.exe/.zip  설치 파일 (makensis가 있을 때만)

버전은 app/main.py의 VERSION 한 곳에서만 관리한다. Windows와 Linux 어디서든 실행할 수 있다.
"""
import hashlib, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE, DIST = os.path.join(ROOT, "build", "cache"), os.path.join(ROOT, "dist")
PY_URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/20241219/"
          "cpython-3.12.8+20241219-x86_64-pc-windows-msvc-install_only.tar.gz")
PY_SHA = "de7e417d1abc46f187790a06a1a691532793f509e0b7f8be79cec25c5fb5f108"
SKIP_PY = re.compile(r"^(include|libs|Scripts)/|\.pdb$|^DLLs/_test|^tcl/(.*/demos/|dde|reg|nmake|tix)"
                     r"|^Lib/(test|idlelib|turtledemo|ensurepip|lib2to3|pydoc_data|venv|site-packages)/|__pycache__")
SKIP_WHL = re.compile(r"/tests/|numpy/_core/(include|lib)/|\.lib$|\.pyi$")


def version():
    with open(os.path.join(ROOT, "app", "main.py"), encoding="utf-8") as f:
        return re.search(r'^APP, VERSION = ".+", "(\d+\.\d+\.\d+)"', f.read(), re.M).group(1)


def download():
    os.makedirs(CACHE, exist_ok=True)
    tgz = os.path.join(CACHE, "python-windows.tar.gz")
    if not os.path.exists(tgz):
        print("Windows용 파이썬을 내려받는 중")
        urllib.request.urlretrieve(PY_URL, tgz + ".part")
        os.replace(tgz + ".part", tgz)
    with open(tgz, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != PY_SHA:
            sys.exit("파이썬 파일의 해시가 다릅니다. %s 파일을 지우고 다시 실행하세요." % tgz)
    wheels = tempfile.mkdtemp(prefix="wheels_", dir=CACHE)
    subprocess.check_call([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--platform", "win_amd64",
                           "--python-version", "3.12", "-d", wheels, "-r", os.path.join(ROOT, "requirements.txt")])
    return tgz, wheels


def stage(out, tgz, wheels):
    with tarfile.open(tgz) as t:
        for m in t:
            n = m.name.split("/", 1)[1] if "/" in m.name else ""
            if not n or SKIP_PY.search(n) or not m.isfile():
                continue
            p = os.path.join(out, "runtime", *n.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                shutil.copyfileobj(t.extractfile(m), f)
    for w in os.listdir(wheels):
        with zipfile.ZipFile(os.path.join(wheels, w)) as z:
            for n in z.namelist():
                if not n.endswith("/") and not SKIP_WHL.search(n):
                    z.extract(n, os.path.join(out, "runtime", "Lib", "site-packages"))
    shutil.copytree(os.path.join(ROOT, "app"), os.path.join(out, "app"), ignore=shutil.ignore_patterns("__pycache__"))


def main():
    v = version()
    os.makedirs(DIST, exist_ok=True)
    tgz, wheels = download()
    out = tempfile.mkdtemp(prefix="stage_", dir=CACHE)
    try:
        stage(out, tgz, wheels)
        p = os.path.join(DIST, "ItemAnalyzerIRT_Portable_%s.zip" % v)
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.write(os.path.join(ROOT, "build", "run.bat"), "ItemAnalyzerIRT/문항분석기 IRT 실행.bat")
            for d, _, fs in os.walk(out):
                for f in fs:
                    z.write(os.path.join(d, f), "ItemAnalyzerIRT/" + os.path.relpath(os.path.join(d, f), out).replace(os.sep, "/"))
        print("완료:", p)
        nsis = shutil.which("makensis") or next((q for q in (r"C:\Program Files (x86)\NSIS\makensis.exe",) if os.path.exists(q)), None)
        if not nsis:
            print("makensis를 찾지 못해 설치 파일은 만들지 않았습니다. NSIS 3을 설치한 뒤 다시 실행하세요.")
            return
        subprocess.check_call([nsis, "-V2", "-INPUTCHARSET", "UTF8", "-DVERSION=" + v, "-DSTAGE=" + out, "-DOUTDIR=" + DIST,
                               os.path.join(ROOT, "build", "installer.nsi")])
        e = os.path.join(DIST, "ItemAnalyzerIRT_Setup_%s.exe" % v)
        with zipfile.ZipFile(e[:-4] + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
            z.write(e, os.path.basename(e))
        print("완료:", e)
    finally:
        shutil.rmtree(out, ignore_errors=True)
        shutil.rmtree(wheels, ignore_errors=True)


if __name__ == "__main__":
    main()
