import json, os, sys, time, urllib.request
import numpy as np
API="https://api.bybit.com/v5"
def get(url, tries=5):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent":"dal-bt/1.0"}), timeout=40))
        except Exception:
            time.sleep(1.5*(i+1))
    raise RuntimeError(url)

def fetch_tf(sym, interval="5", days=185, cache="dal_cache"):
    """interval: "5" или "60". Кэшируется отдельным файлом."""
    os.makedirs(cache, exist_ok=True)
    tag={"5":"5m","60":"1h"}[interval]
    path=os.path.join(cache, f"{sym}_{tag}.npz")
    per_day={"5":288,"60":24}[interval]
    if os.path.exists(path):
        a=np.load(path)["k"]
        if len(a) > days*per_day*0.9: return a
    now=int(time.time()*1000); start=now-days*86400000
    seen={}; cur=now
    while cur>start:
        r=get(f"{API}/market/kline?category=linear&symbol={sym}&interval={interval}&start={start}&end={cur}&limit=1000")
        rows=r.get("result",{}).get("list",[])
        if not rows: break
        for x in rows: seen[int(x[0])]=[float(x[1]),float(x[2]),float(x[3]),float(x[4]),float(x[5])]
        o=min(int(x[0]) for x in rows)
        if o>=cur: break
        cur=o-1; time.sleep(0.06)
    keys=sorted(seen)
    a=np.array([[k,*seen[k]] for k in keys], dtype=float)
    np.savez_compressed(path, k=a)
    return a

def fetch5m(sym, days=185, cache="dal_cache"):
    return fetch_tf(sym, "5", days, cache)


if __name__=="__main__":
    iv = "60" if "--1h" in sys.argv else "5"
    dd = 760 if iv=="60" else 185
    for s in [x for x in sys.argv[1:] if not x.startswith("--")]:
        a=fetch_tf(s, iv, dd)
        import datetime as dt
        f=lambda t: dt.datetime.utcfromtimestamp(t/1000).strftime("%d.%m.%y")
        print(f"{s}: {len(a):,} баров 5m  {f(a[0,0])} → {f(a[-1,0])}", flush=True)
