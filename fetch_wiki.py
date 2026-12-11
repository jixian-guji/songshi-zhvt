"""下载维基文库《宋史》496卷原始 wikitext。"""
import urllib.request, ssl, urllib.parse, os, time, sys

ctx = ssl._create_unverified_context()
TOTAL = 496

def raw(vol):
    title = urllib.parse.quote('宋史/卷%03d' % vol)
    url = 'https://zh.wikisource.org/w/index.php?title=%s&action=raw' % title
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60, context=ctx).read().decode('utf-8')

os.makedirs('wiki', exist_ok=True)
ok = fail = skip = 0
fails = []
t0 = time.time()
for v in range(1, TOTAL + 1):
    fp = 'wiki/%03d.txt' % v
    if os.path.exists(fp) and os.path.getsize(fp) > 100:
        skip += 1
        continue
    got = False
    for attempt in range(5):
        try:
            t = raw(v)
            open(fp, 'w', encoding='utf-8').write(t)
            ok += 1
            got = True
            break
        except Exception as e:
            if attempt == 4:
                fail += 1
                fails.append(v)
                print('FAIL', v, repr(e)[:60], flush=True)
            time.sleep(3 * (attempt + 1))
    if v % 50 == 0:
        print('progress %d/%d ok=%d fail=%d skip=%d %.0fs' % (v, TOTAL, ok, fail, skip, time.time() - t0), flush=True)
    time.sleep(0.4)
print('done ok=%d fail=%d skip=%d time=%.0fs' % (ok, fail, skip, time.time() - t0), flush=True)
if fails:
    print('FAILED VOLS:', fails, flush=True)
