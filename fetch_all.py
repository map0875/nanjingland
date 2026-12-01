import re, time, csv, requests, urllib3
urllib3.disable_warnings()

BASE = "https://www.landnj.cn/LandBargainInfo.aspx?Type=0"
DETAIL = "https://www.landnj.cn/LandInfo.aspx?Id={}"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
EXCLUDE = ("高淳", "溧水", "六合")
RESIDENTIAL = ("居住", "R2", "R21", "Rb", "住宅")

s = requests.Session()
s.headers.update({"User-Agent": UA, "Accept": "text/html", "Accept-Language": "zh-CN,zh;q=0.9"})
s.verify = False

def get(url, data=None, tries=8):
    for attempt in range(tries):
        try:
            r = s.get(url, data=data, timeout=30)
            if r.status_code == 200:
                return r.text
            if r.status_code == 403:
                cd = 20 * (attempt + 1)
                print(f"  403 -> cooldown {cd}s", flush=True)
                time.sleep(cd)
                continue
            print(f"  http {r.status_code}", flush=True)
            time.sleep(5)
        except Exception as e:
            print(f"  err {e}", flush=True)
            time.sleep(8)
    return ""

def parse_list(html):
    rows = []
    for b in re.split(r'ctl00\$ContentPlaceHolder1\$GVList\$ctl\d+\$HiddenField1', html)[1:]:
        mid = re.search(r'value="(\d+)"', b)
        mno = re.search(r'lbllandno.*?<a[^>]*>([^<]+)</a>', b, re.S)
        mtown = re.search(r'lbltown.*?<span[^>]*>([^<]+)</span>', b, re.S)
        marea = re.search(r'lblarea.*?<span[^>]*>([\d.]+)</span>', b, re.S)
        mname = re.search(r'lblname.*?<span[^>]*>([^<]+)</span>', b, re.S)
        mtime = re.search(r'lbldate.*?<span[^>]*>([^<]+)</span>', b, re.S)
        if mid:
            rows.append({"id": mid.group(1), "landno": mno.group(1).strip() if mno else "",
                         "town": mtown.group(1).strip() if mtown else "", "area": marea.group(1) if marea else "",
                         "name": mname.group(1).strip() if mname else "", "date": mtime.group(1).strip() if mtime else ""})
    return rows

def vs_from(html):
    m = re.search(r'id="__VIEWSTATE" value="([^"]+)"', html)
    g = re.search(r'id="__VIEWSTATEGENERATOR" value="([^"]+)"', html)
    return (m.group(1) if m else ""), (g.group(1) if g else "")

def parse_detail(html):
    def g(p):
        m = re.search(p, html, re.S)
        return m.group(1).strip() if m else ""
    d = {"landno": g(r'地块编号：\s*([^<\s]+)'),
         "position": re.sub(r'\s+', ' ', g(r'地块位置：\s*(.*?)(?:\s*容积率|$)')).strip(),
         "far": g(r'容积率：\s*([^<\s]+)'),
         "nature": g(r'用地性质：\s*([^<\s]+)'),
         "real_area": g(r'实际出让面积：\s*([\d.]+)'),
         "start_price": g(r'挂牌起始价：\s*([\d.]+)'),
         "deal_time": g(r'成交时间：\s*([^<\s]+)'),
         "total": g(r'成交总额：\s*([\d.]+)'),
         "winner": g(r'竞得人：\s*([^<\s]+)'),
         "bulletin": g(r'公告编号：\s*\[?([^\]]+)\]?')}
    try:
        fa = float(d["real_area"]) if d["real_area"] else 0
        far = float(re.sub(r'[^\d.]', '', d["far"])) if d["far"] else 0
        tot = float(d["total"]) if d["total"] else 0
        if fa and far and tot:
            d["floor_price"] = round(tot / (fa * far))
        else:
            d["floor_price"] = ""
    except Exception:
        d["floor_price"] = ""
    return d

print("=== list ===", flush=True)
html = get(BASE)
vs, vsg = vs_from(html)
all_rows = parse_list(html)
print("page1:", len(all_rows), flush=True)
page = 2
while page <= 120:
    rtext = get(BASE, data={"__VIEWSTATE": vs, "__VIEWSTATEGENERATOR": vsg,
                            "__EVENTTARGET": "ctl00$ContentPlaceHolder1$AspNetPager1", "__EVENTARGUMENT": str(page)})
    if not rtext or "LandInfo.aspx" not in rtext or not parse_list(rtext):
        print("stop at page", page, flush=True); break
    vs, vsg = vs_from(rtext)
    all_rows.extend(parse_list(rtext))
    print(f"page {page}: total {len(all_rows)}", flush=True)
    with open("list_raw.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["id","landno","town","area","name","date"]); w.writeheader(); w.writerows(all_rows)
    page += 1; time.sleep(3)

kept = [r for r in all_rows if not any(e in r["town"] for e in EXCLUDE)]
print(f"total {len(all_rows)} -> kept {len(kept)}", flush=True)

print("=== details ===", flush=True)
cols = ["id","landno","town","nature","far","real_area","start_price","total","floor_price","deal_time","winner","bulletin","position","area","name","date","residential"]
details = []
for i, r in enumerate(kept):
    d = parse_detail(get(DETAIL.format(r["id"])))
    d.update({"id": r["id"], "town": r["town"], "area": r["area"], "name": r["name"], "date": r["date"]})
    d["residential"] = any(k in d["nature"] for k in RESIDENTIAL)
    details.append(d)
    if (i+1) % 25 == 0:
        print(f"detail {i+1}/{len(kept)}", flush=True)
        with open("all_kept.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(details)
    time.sleep(1.5)

res = [d for d in details if d["residential"]]
with open("residential_main.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(res)
with open("all_kept.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(details)
print(f"DONE residential={len(res)} kept={len(details)}", flush=True)
