def pivots(c: np.ndarray, k: int):
    """Индексы фрактальных хаёв и лоёв (строго выше/ниже k слева, не ниже справа)."""
    n = len(c)
    hs, ls = [], []
    h, l = c[:, 2], c[:, 3]
    for i in range(k, n - k):
        if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max():
            hs.append(i)
        if l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min():
            ls.append(i)
    return hs, ls


def zigzag(c: np.ndarray, k: int, upto: int | None = None) -> list[dict]:
    """Чередующиеся свинги с метками HH/LH/HL/LL. upto — последний известный бар."""
    hs, ls = pivots(c, k)
    n = len(c) if upto is None else upto + 1
    pts = [(i, "H") for i in hs if i + k < n] + [(i, "L") for i in ls if i + k < n]
    pts.sort(key=lambda x: (x[0], 0 if x[1] == "L" else 1))
    zz: list[dict] = []
    for i, t in pts:
        p = float(c[i, 2] if t == "H" else c[i, 3])
        if zz and zz[-1]["type"] == t:
            if (t == "H" and p > zz[-1]["p"]) or (t == "L" and p < zz[-1]["p"]):
                zz[-1] = {"i": i, "type": t, "p": p}
            continue
        zz.append({"i": i, "type": t, "p": p})
    last = {"H": None, "L": None}
    for z in zz:
        prev = last[z["type"]]
        if z["type"] == "H":
            z["label"] = "HH" if prev is None or z["p"] > prev else "LH"
        else:
            z["label"] = "LL" if prev is None or z["p"] < prev else "HL"
        last[z["type"]] = z["p"]
    return zz


def analyze(c: np.ndarray, k: int = 5) -> dict:
    """Пробег по барам: тренд, BOS/Confirm, события сломов, SMS."""
    n = len(c)
    hs, ls = pivots(c, k)
    hset, lset = set(hs), set(ls)
    h, l, cl = c[:, 2], c[:, 3], c[:, 4]

    trend = 0
    bos = conf = None          # {"p", "i"}
    weak = None                # слабый экстремум при SMS
    ref = 0                    # с какого бара ищем начало текущего импульса
    lastH = lastL = None       # последние подтверждённые свинги
    events, sms = [], []

    def lvl(i, p):
        return {"i": int(i), "p": float(p)}

    for t in range(n):
        i = t - k                               # свинг в i становится известен сейчас
        if i >= k:
            if i in hset:
                lastH = lvl(i, h[i])
                if trend == 1:
                    if conf is None:
                        if i > ref:
                            conf = lastH
                            r0 = min(ref + 1, i)
                            j = r0 + int(np.argmin(l[r0:i + 1]))
                            bos = lvl(j, l[j])
                    elif lastH["p"] < conf["p"] and lastL and lastL["i"] > conf["i"] and weak is None:
                        weak = lastL                # SMS: лой, из которого не обновили хай
                        sms.append({"i": lastH["i"], "t_known": t, "dir": "up",
                                    "weak": lastL, "conf": conf})
            if i in lset:
                lastL = lvl(i, l[i])
                if trend == -1:
                    if conf is None:
                        if i > ref:
                            conf = lastL
                            r0 = min(ref + 1, i)
                            j = r0 + int(np.argmax(h[r0:i + 1]))
                            bos = lvl(j, h[j])
                    elif lastL["p"] > conf["p"] and lastH and lastH["i"] > conf["i"] and weak is None:
                        weak = lastH
                        sms.append({"i": lastL["i"], "t_known": t, "dir": "down",
                                    "weak": lastH, "conf": conf})

        x = cl[t]
        if trend == 0:
            if lastH and lastL:
                if x > lastH["p"]:
                    trend, ref = 1, lastH["i"]
                    j = lastL["i"]
                    bos, conf = lvl(j, l[j]), None
                    events.append({"type": "BOS", "dir": "up", "from": lastH, "t": t})
                elif x < lastL["p"]:
                    trend, ref = -1, lastL["i"]
                    j = lastH["i"]
                    bos, conf = lvl(j, h[j]), None
                    events.append({"type": "BOS", "dir": "down", "from": lastL, "t": t})
            continue

        d = trend
        brk_level = weak if weak is not None else bos
        if conf is not None and (x - conf["p"]) * d > 0:
            events.append({"type": "Confirm", "dir": "up" if d > 0 else "down", "from": conf, "t": t})
            # новый импульс начинается ПОСЛЕ старого экстремума (свеча самого
            # экстремума не в счёт — её тень могла быть до вершины)
            s0 = min(conf["i"] + 1, t)
            seg = slice(s0, t + 1)
            j = s0 + int(np.argmin(l[seg]) if d > 0 else np.argmax(h[seg]))
            bos = lvl(j, l[j] if d > 0 else h[j])
            ref, conf, weak = conf["i"], None, None
        elif brk_level is not None and (x - brk_level["p"]) * d < 0:
            events.append({"type": "BOS", "dir": "down" if d > 0 else "up",
                           "from": brk_level, "t": t, "sms": weak is not None})
            old_bos = bos
            trend = -d
            # начало нового импульса — экстремум между уровнем слома и текущим баром
            a = conf["i"] if conf else ref
            seg = slice(a, t + 1)
            j = seg.start + int(np.argmax(h[seg]) if trend < 0 else np.argmin(l[seg]))
            bos = lvl(j, h[j] if trend < 0 else l[j])
            # после SMS прежний BOS становится Confirm нового тренда (методичка, 3.2)
            if weak is not None and old_bos is not None and (x - old_bos["p"]) * trend < 0:
                conf = old_bos
            else:
                conf = None
            ref, weak = max(j - 1, 0), None     # сам экстремум j остаётся в поиске

    return {"trend": trend, "bos": bos, "conf": conf, "weak": weak,
            "events": events, "sms": sms}


