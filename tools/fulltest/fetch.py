"""Tải bộ 'Đề thi Vào 10 các tỉnh' từ Drive (thư mục công khai bằng link).
MODE=list: chỉ ghi manifest. MODE=get: tải docx/pdf/audio của các đề trong tools/fulltest/pick.json (hoặc tất cả docx nếu chưa có)."""
import os, re, json, html, time, urllib.request, http.cookiejar, sys
ROOT = "1nIkESclhCJlKtaQ7xN0YY7cF6mLKsi-q"
OUT = "tools/raw/fulltest"; AUD = "audio/fulltest"
MODE = os.environ.get("MODE", "list")
os.makedirs(OUT, exist_ok=True)
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0")]
def get(url):
    for i in range(4):
        try:
            with op.open(url, timeout=180) as r: return r.read(), r.headers.get("Content-Type", "")
        except Exception as e:
            print("retry", url, e); time.sleep(3 + 5 * i)
    return None, ""
def listdir(fid):
    data, _ = get(f"https://drive.google.com/embeddedfolderview?id={fid}#list")
    if not data: return []
    h = data.decode("utf-8", "ignore"); out = []
    for m in re.finditer(r'<div class="flip-entry" id="entry-([\w-]+)".*?<a href="([^"]+)".*?<div class="flip-entry-title">(.*?)</div>', h, re.S):
        eid, href, title = m.group(1), html.unescape(m.group(2)), html.unescape(m.group(3)).strip()
        kind = "folder" if "/folders/" in href else "doc" if "/document/" in href else "sheet" if "/spreadsheets/" in href else "file"
        it = {"id": eid, "title": title, "kind": kind}
        if kind == "folder": it["items"] = listdir(eid)
        out.append(it)
    return out
if MODE == "list":
    tree = listdir(ROOT)
    json.dump(tree, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(tree, ensure_ascii=False)[:3000])
else:
    pick = json.load(open("tools/fulltest/pick.json"))  # [{"n":1,"files":[{"id":..,"kind":..,"title":..,"role":"paper|key|audio"}]}]
    os.makedirs(AUD, exist_ok=True)
    for t in pick:
        d = f"{OUT}/{t['n']:02d}"; os.makedirs(d, exist_ok=True)
        for f in t["files"]:
            fid = f["id"]
            if f["kind"] == "doc":
                for fmt in ("html", "txt", "docx"):
                    p = f"{d}/{f['role']}-{fid}.{fmt}"
                    if os.path.exists(p): continue
                    data, _ = get(f"https://docs.google.com/document/d/{fid}/export?format={fmt}")
                    if data and b"accounts.google.com" not in data[:3000]: open(p, "wb").write(data)
                continue
            low = f["title"].lower()
            ext = os.path.splitext(low)[1] or ".bin"
            if f["role"] == "audio": p = f"{AUD}/{t['n']:02d}-{fid}{ext}"
            else: p = f"{d}/{f['role']}-{fid}{ext}"
            if os.path.exists(p): continue
            data, ct = get(f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t")
            if not data or b"<html" in data[:400].lower(): print("BAD", f); continue
            open(p, "wb").write(data); print("ok", p, len(data))
