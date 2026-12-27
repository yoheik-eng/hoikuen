"""市のページから幸区の受入可能数を月ごとに取得する"""
import csv, datetime, glob, html, io, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
import pdfplumber

def get(url):
    return urllib.request.urlopen(url, timeout=30).read()

def locate(address):
    if address in cache:
        return cache[address]
    q = address if "市" in address else "川崎市幸区" + address
    hit = json.loads(get("https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(q)))
    time.sleep(1)
    return hit[0]["geometry"]["coordinates"][::-1] if hit else ["", ""]

def parse(url):
    rows = []
    with pdfplumber.open(io.BytesIO(get(url))) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for raw in table:
                    c = [re.sub(r"\s+", "", x) for x in raw if x and x.strip()]
                    i = next((k for k, x in enumerate(c) if re.search(r"(日目?|か月|歳児)～", x)), None)
                    if i is None or i < 4:
                        continue
                    _, name, address = c[:3]
                    nums = [m.group() for x in c[i + 1:] if (m := re.match(r"\d+", x))]
                    nums = nums[:6]  # 駅名の後ろが0〜5歳
                    rows.append([name, address, c[i], *nums, *[""] * (6 - len(nums)), *locate(address)])
    if len(rows) < 20:
        sys.exit(f"読み取れたのは{len(rows)}園だけです。PDFの様式を確認してください: {url}")
    return rows

PAGE = "https://www.city.kawasaki.jp/450/page/0000030624.html"

def links(page, today):
    found = {}
    for part in re.split(r"<h2", page)[1:]:
        title = unicodedata.normalize("NFKC", html.unescape(re.sub(r"<[^>]+>|^[^>]*>", "", part.split("</h2>")[0])))
        m = re.search(r"令和(\d+)年(\d+)月", title)
        if not m or "受入可能数" not in title:
            continue
        ym = f"{2018 + int(m[1])}-{int(m[2]):02}"
        if ym <= today:
            continue
        for href, text in re.findall(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', part, re.S):
            if "幸区" in text:
                # 同じ月に複数あれば二次を優先
                if ym not in found or "二次" in title:
                    found[ym] = (urllib.parse.urljoin(PAGE, href), title.strip())
                break
    return found

HEADER = "name,address,age,c0,c1,c2,c3,c4,c5,lat,lng".split(",")
cache = {}

def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows([[str(v).replace(",", "、") for v in r] for r in rows])

def main():
    os.makedirs("data/m", exist_ok=True)
    for path in glob.glob("data/**/*.csv", recursive=True):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            if r.get("lat"):
                cache[r["address"]] = [r["lat"], r["lng"]]
    today = datetime.date.today().strftime("%Y-%m")
    found = links(get(PAGE).decode("utf-8", "replace"), today)
    if not found:
        sys.exit("受入可能数のリンクが見つかりません。市のページの構成を確認してください。")
    index = {}
    for ym, (url, title) in sorted(found.items()):
        rows = parse(url)
        write(f"data/m/{ym}.csv", rows)
        index[ym] = title
        print(ym, len(rows), "園", url)
    default = max(index)
    with open(f"data/m/{default}.csv", encoding="utf-8") as src, open("data/nurseries.csv", "w", encoding="utf-8") as dst:
        dst.write(src.read())
    index["default"] = default
    json.dump(index, open("data/index.json", "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    main()
