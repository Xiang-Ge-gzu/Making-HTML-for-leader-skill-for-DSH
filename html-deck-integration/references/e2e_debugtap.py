"""端到端点击自测：注入调试钩子 → 逐页点 → 读标题 → 还原并重建。

用法：改 CASES 与路径后直接 python e2e_debugtap.py
依赖：Chrome、build_single.ps1
"""
import io, os, re, subprocess, urllib.parse

# ===== 按项目改这几个路径 =====
BASE = r"E:\path\to\project"
ROOT = os.path.join(BASE, "04_双轨最终成品")
INDEX = os.path.join(ROOT, "index.html")
SINGLE = os.path.join(ROOT, "能源材料公开课.html")
BUILD = os.path.join(ROOT, "build_single.ps1")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# (页ID, 用于点击的控件文字)
CASES = [
    ("C01", "光伏 44%"),
    ("C02-2", "锂离子电池"),
    ("C05-3", "投运储能"),
]


def inject(html: str) -> str:
    html = html.replace(
        "      if (d.__deck === 'tapAck') {\n        lastAck = d.target || '';",
        "      if (d.__deck === 'tapAck') {\n        lastAck = d.target || '';", 1)
    html = html.replace(
        "        if (subHit && subHit.sub) {\n          curSub = lastAck;",
        "        document.title = 'TAP[' + String(lastAck).slice(0,32) + '] SUB[' + "
        "(subHit && subHit.sub ? subHit.sub : 'NONE') + ']';\n"
        "        if (subHit && subHit.sub) {\n          curSub = lastAck;", 1)
    html = html.replace(
        "    function render() {",
        "    var _dt = (location.search.match(/[?&]debugtap=([^&]+)/) || [])[1];\n"
        "    if (_dt) setTimeout(function () {\n"
        "      var f = document.querySelector('#content iframe');\n"
        "      if (f && f.contentWindow) f.contentWindow.postMessage(\n"
        "        { __deck: 'synthTap', x: 0.5, y: 0.5, label: decodeURIComponent(_dt) }, '*');\n"
        "    }, 2600);\n\n    function render() {", 1)
    return html


def main():
    orig = io.open(INDEX, encoding="utf-8").read()
    io.open(INDEX, "w", encoding="utf-8").write(inject(orig))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", BUILD],
                   capture_output=True, text=True)

    url = "file:///" + SINGLE.replace("\\", "/").replace(" ", "%20")
    rows, fails = [], 0
    for pid, label in CASES:
        u = url + "?debugtap=" + urllib.parse.quote(label) + "#" + pid
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu",
                            "--virtual-time-budget=8000", "--dump-dom", u],
                           capture_output=True, text=True, encoding="utf-8", errors="ignore")
        m = re.search(r"<title>([^<]*)</title>", r.stdout or "")
        title = m.group(1) if m else "(none)"
        ok = "SUB[NONE]" not in title and "SUB[" in title
        fails += 0 if ok else 1
        rows.append("%-7s %-16s %s %s" % (pid, label, "OK " if ok else "FAIL", title[:70]))

    io.open(os.path.join(BASE, "e2e_report.txt"), "w", encoding="utf-8").write("\n".join(rows))
    print("\n".join(rows))
    print("FAIL:", fails)

    # 还原并重建（务必执行，否则标题会一直是 TAP[...]）
    io.open(INDEX, "w", encoding="utf-8").write(orig)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", BUILD],
                   capture_output=True, text=True)


if __name__ == "__main__":
    main()
