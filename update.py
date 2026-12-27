"""使い方: python update.py <幸区の受入可能数PDFのURL>"""
import csv, io, json, re, sys, time, urllib.parse, urllib.request
import pdfplumber

def get(url):
    return urllib.request.urlopen(url, timeout=30).read()

def locate(address):
    q = address if "市" in address else "川崎市幸区" + address
    hit = json.loads(get("https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(q)))
    time.sleep(1)
    return hit[0]["geometry"]["coordinates"][::-1] if hit else ["", ""]

rows = []
with pdfplumber.open(io.BytesIO(get(sys.argv[1]))) as pdf:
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
    sys.exit(f"読み取れたのは{len(rows)}園だけです。PDFの様式を確認してください。")
with open("data/nurseries.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow("name,address,age,c0,c1,c2,c3,c4,c5,lat,lng".split(","))
    w.writerows([[str(v).replace(",", "、") for v in r] for r in rows])
print(len(rows), "園を書き出しました")
