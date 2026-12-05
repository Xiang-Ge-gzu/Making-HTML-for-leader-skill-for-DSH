"""只抓当前页"可见且可点"的控件，输出 JSON。

关键点（踩过的坑）：
1. 组件所有屏的 DOM 同时存在，必须按可见性过滤，否则会抓到隐藏屏的按钮；
2. 光看 class 会误判 KPI 数值、引言段，必须用 cursor:pointer / onclick / BUTTON 判定；
3. 组件在 ?page=N 之后还要等一小会儿才切换完，探针要 setTimeout 延后执行。

用法：python visible_probe.py <组件文件或目录> [页数]
"""
import io, os, re, sys, json, subprocess

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

PROBE = """
<script>
setTimeout(function(){
  var out=[];
  document.querySelectorAll('*').forEach(function(el){
    var cs=getComputedStyle(el);
    var clickable = cs.cursor==='pointer' || el.onclick || el.tagName==='BUTTON'
                    || el.getAttribute('role')==='button';
    if(!clickable) return;
    var r=el.getBoundingClientRect();
    if(r.width<24||r.height<12) return;
    if(cs.display==='none'||cs.visibility==='hidden'||parseFloat(cs.opacity)===0) return;
    var t=(el.textContent||'').replace(/\\s+/g,' ').trim();
    if(!t||t.length<4||t.length>60) return;
    if(out.indexOf(t)<0) out.push(t);
  });
  var d=document.createElement('div'); d.id='__VIS__'; d.textContent=JSON.stringify(out);
  document.body.appendChild(d);
}, 2500);
</script>
</body>"""


def probe(html_path, page):
    src = io.open(html_path, encoding="utf-8").read()
    tmp = os.path.join(os.environ.get("TEMP", "."), "_vis_probe.html")
    io.open(tmp, "w", encoding="utf-8").write(src.replace("</body>", PROBE, 1))
    url = "file:///" + tmp.replace("\\", "/").replace(" ", "%20") + "?page=%d" % page
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--virtual-time-budget=7000",
                        "--dump-dom", url], capture_output=True, text=True,
                       encoding="utf-8", errors="ignore")
    m = re.search(r'id="__VIS__">(\[.*?\])</div>', r.stdout or "", re.S)
    try:
        return json.loads(m.group(1)) if m else []
    except Exception:
        return []


if __name__ == "__main__":
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    result = {}
    for i in range(1, n + 1):
        result["page%d" % i] = probe(path, i)
        print("page %d:" % i)
        for it in result["page%d" % i]:
            print("   ", it)
    io.open("visible_controls.json", "w", encoding="utf-8").write(
        json.dumps(result, ensure_ascii=False, indent=1))
