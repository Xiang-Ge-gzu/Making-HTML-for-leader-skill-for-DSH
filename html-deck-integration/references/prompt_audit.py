"""提示词覆盖审计：找"多控件共用一段""可点却没子段""关键词冲突"。

输入：visible_controls.json（由 visible_probe.py 生成）+ deck/prompts.html
输出：控制台报告 + prompt_audit.txt

判定逻辑：
- 把可见控件按"去嵌套"（短文字被长文字包含则丢弃）后，逐个匹配子段；
- 同一子段命中 >=2 个不同控件 → 共用（内容可能不贴）；
- 匹配不到 → 未覆盖（若它确实可点，就需要补子段）。
"""
import io, json, os, re, sys

PROMPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                       "04_双轨最终成品", "deck", "prompts.html")

NAV = ("亮场", "重置", "上一页", "下一页", "全屏", "提词", "关闭")


def norm(s: str) -> str:
    return re.sub(r"[\s·:：、，,。.\-—|/（）()]+", "", str(s or ""))


def parse(block_text: str):
    pages, cur = {}, None
    for line in block_text.split("\n"):
        m = re.match(r"^## (\S+)\s*$", line)
        if m:
            cur = {"subs": []}
            pages[m.group(1)] = cur
            continue
        if cur is None:
            continue
        m = re.match(r"^@ (.+)$", line)
        if m:
            cur["subs"].append(m.group(1).strip())
    return pages


def match(pages, pid, label):
    key_label = norm(label)
    for key in pages.get(pid, {"subs": []})["subs"]:
        for alias in key.split("|"):
            sk = norm(alias)
            if sk and (sk in key_label or key_label in sk):
                return key
    return None


def main(controls_path, prompts_path=PROMPTS):
    data = json.load(io.open(controls_path, encoding="utf-8"))
    pages = parse(io.open(prompts_path, encoding="utf-8").read())

    report = []
    for pid, items in data.items():
        if not str(pid).startswith(("C", "P")):
            continue
        items = [x for x in items if not any(n in x for n in NAV)]
        items = [x for x in items if not any(x != y and x in y for y in items)]
        groups, unmatched = {}, []
        for it in items:
            key = match(pages, pid, it)
            (groups.setdefault(key, []).append(it) if key else unmatched.append(it))
        merged = [(k, v) for k, v in groups.items() if len(v) >= 2]
        if merged or unmatched:
            report.append("%s  控件%d  共用%d  未覆盖%d" % (pid, len(items), len(merged), len(unmatched)))
            for k, v in merged:
                report.append("   共用: %s ← %s" % (k[:24], " / ".join(x[:18] for x in v[:4])))
            for u in unmatched:
                report.append("   未覆盖: " + u[:40])

    text = "\n".join(report) or "全部一卡一段，无未覆盖"
    io.open("prompt_audit.txt", "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "visible_controls.json")
