"""Tải mọi file trong manifest (docx + zip), giải nén zip, ghi danh sách."""
import os, re, json, time, urllib.request, http.cookiejar, zipfile, shutil, unicodedata
OUT = "tools/raw/fulltest"; TMP = "/tmp/ft"
os.makedirs(TMP, exist_ok=True)
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0")]
def get(url):
    for i in range(4):
        try:
            with op.open(url, timeout=300) as r: return r.read()
        except Exception as e:
            print("retry", url, e); time.sleep(3 + 5 * i)
    return None
tree = json.load(open(f"{OUT}/manifest.json"))
listing = {}
def num(t):
    m = re.match(r"\s*(\d+)", t); return int(m.group(1)) if m else None
for fo in tree:
    if fo["kind"] != "folder": continue
    for it in fo["items"]:
        if it["kind"] != "file": continue
        data = get(f"https://drive.usercontent.google.com/download?id={it['id']}&export=download&confirm=t")
        if not data or b"<html" in data[:400].lower(): print("BAD", it["title"]); continue
        if it["title"].lower().endswith(".zip"):
            n = num(it["title"]); zp = f"{TMP}/{n}.zip"; open(zp, "wb").write(data)
            d = f"{TMP}/z{n:02d}"; shutil.rmtree(d, ignore_errors=True)
            try:
                with zipfile.ZipFile(zp) as z:
                    names = [(i.filename, i.file_size) for i in z.infolist()]
                    z.extractall(d)
            except Exception as e:
                print("zip err", n, e); continue
            listing[f"zip{n:02d}"] = names
            for root, _, fs in os.walk(d):
                for f in fs:
                    src = os.path.join(root, f); low = f.lower()
                    if low.endswith((".mp3", ".m4a", ".wav", ".mp4", ".aac", ".ogg", ".wma")):
                        dst = f"audio/fulltest/src{n:02d}/{f}"
                    else:
                        dst = f"{OUT}/zip{n:02d}/{f}"
                    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
        else:
            n = num(fo["title"]); dst = f"{OUT}/f{n:02d}/{it['title']}"
            os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, "wb").write(data)
json.dump(listing, open(f"{OUT}/zip-listing.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(listing, ensure_ascii=False)[:5000])
