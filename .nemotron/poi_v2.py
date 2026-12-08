def find_poi_v2(c, n_counter=2, min_main=3, move_atr=1.5, horizon=10,
                min_touch=1, lookback_extreme=60, max_zones=40, max_w_atr=2.0) -> list[dict]:
    from dal_structure import pivots_33
    import numpy as np

    # 1. Вершины
    hs, ls, known = pivots_33(c, n_counter)
    n = len(c)
    if n == 0:
        return []

    # ATR массив
    atr_arr = atr(c, 14)
    atr_median = float(np.nanmedian(atr_arr)) if np.any(~np.isnan(atr_arr)) else 1.0
    tol = 0.1 * atr_median

    # 2. Свечной набор «3» в основную сторону
    def _count_steps_high(start_idx, end_idx):
        """Зелёные ступени: close > open и close выше всех предыдущих close на участке."""
        max_close = -np.inf
        steps = 0
        for k in range(start_idx, end_idx + 1):
            o, cl = c[k, 1], c[k, 4]
            if cl > o and cl > max_close:
                steps += 1
                max_close = cl
        return steps

    def _count_steps_low(start_idx, end_idx):
        """Красные ступени: close < open и close ниже всех предыдущих close на участке."""
        min_close = np.inf
        steps = 0
        for k in range(start_idx, end_idx + 1):
            o, cl = c[k, 1], c[k, 4]
            if cl < o and cl < min_close:
                steps += 1
                min_close = cl
        return steps

    # Собираем все вершины в общий список (idx, type)
    all_peaks = [(int(i), 'H') for i in hs] + [(int(i), 'L') for i in ls]
    all_peaks.sort(key=lambda x: x[0])

    # Для быстрого поиска предыдущей вершины противоположного типа
    hs_set = set(int(i) for i in hs)
    ls_set = set(int(i) for i in ls)

    # 3. Значимость + 4. Полоса по телу + 5. Экстремумная вершина
    bands = []  # список dict: lo, hi, idx, type, move_atr, extreme, body_lo, body_hi
    for idx, typ in all_peaks:
        if idx >= n:
            continue

        # --- 2. Проверка ступеней ---
        if typ == 'H':
            # предыдущая вершина-лой
            prev_lows = [i for i in ls if i < idx]
            start = prev_lows[-1] if prev_lows else max(0, idx - 30)
            steps = _count_steps_high(start, idx)
        else:
            prev_highs = [i for i in hs if i < idx]
            start = prev_highs[-1] if prev_highs else max(0, idx - 30)
            steps = _count_steps_low(start, idx)

        if steps < min_main:
            continue

        # --- 3. Значимость ---
        if typ == 'H':
            end_h = min(n, idx + 1 + horizon)
            move = c[idx, 2] - np.min(c[idx + 1:end_h, 3]) if idx + 1 < end_h else 0.0
        else:
            end_h = min(n, idx + 1 + horizon)
            move = np.max(c[idx + 1:end_h, 2]) - c[idx, 3] if idx + 1 < end_h else 0.0

        atr_val = atr_arr[idx] if not np.isnan(atr_arr[idx]) else atr_median
        if move < move_atr * atr_val:
            continue
        move_atr_ratio = move / atr_val if atr_val > 0 else 0.0

        # --- 4. Полоса по телу ---
        o, cl = c[idx, 1], c[idx, 4]
        body_lo = min(o, cl)
        body_hi = max(o, cl)

        # Доджи: расширить до 0.05 * ATR
        if body_hi - body_lo < 1e-12:
            half = 0.05 * atr_val
            body_lo -= half
            body_hi += half

        # Разворотная свеча i+1
        if idx + 1 < n:
            o1, cl1 = c[idx + 1, 1], c[idx + 1, 4]
            body1_lo = min(o1, cl1)
            body1_hi = max(o1, cl1)
            body1_h = body1_hi - body1_lo
            body_h = body_hi - body_lo
            if typ == 'H' and cl1 < o1 and body_h > 2 * body1_h and body1_h > 1e-12:
                body_lo, body_hi = body1_lo, body1_hi
            elif typ == 'L' and cl1 > o1 and body_h > 2 * body1_h and body1_h > 1e-12:
                body_lo, body_hi = body1_lo, body1_hi

        # --- 5. Экстремумная вершина ---
        extreme = False
        band_lo, band_hi = body_lo, body_hi
        lb_start = max(0, idx - lookback_extreme)
        if typ == 'H':
            if idx > 0 and c[idx, 2] >= np.max(c[lb_start:idx, 2]):
                extreme = True
                band_hi = c[idx, 2]  # включаем тень
        else:
            if idx > 0 and c[idx, 3] <= np.min(c[lb_start:idx, 3]):
                extreme = True
                band_lo = c[idx, 3]  # включаем тень

        bands.append({
            'lo': band_lo,
            'hi': band_hi,
            'idx': idx,
            'type': typ,
            'move_atr': move_atr_ratio,
            'extreme': extreme,
            'body_lo': body_lo,
            'body_hi': body_hi,
        })

    if not bands:
        return []

    # 6. Объединение в зоны (жадный алгоритм по нижней границе)
    bands.sort(key=lambda b: b['lo'])
    zones = []
    cur = None
    for b in bands:
        if cur is None:
            cur = {
                'lo': b['lo'],
                'hi': b['hi'],
                'members': [b],
            }
        else:
            # пересечение с допуском tol
            # методичка: не склеивать далёкие реакции в одну гигантскую зону
            if (b['lo'] <= cur['hi'] + tol and b['hi'] >= cur['lo'] - tol
                    and max(cur['hi'], b['hi']) - min(cur['lo'], b['lo']) <= max_w_atr * atr_median):
                cur['lo'] = min(cur['lo'], b['lo'])
                cur['hi'] = max(cur['hi'], b['hi'])
                cur['members'].append(b)
            else:
                zones.append(cur)
                cur = {
                    'lo': b['lo'],
                    'hi': b['hi'],
                    'members': [b],
                }
    if cur is not None:
        zones.append(cur)

    # 7. Формирование выходных словарей зон
    out = []
    for z in zones:
        mems = z['members']
        touches = len(mems)
        if touches < min_touch:
            continue

        highs = [m['idx'] for m in mems if m['type'] == 'H']
        lows = [m['idx'] for m in mems if m['type'] == 'L']
        first_idx = min(m['idx'] for m in mems)
        last_idx = max(m['idx'] for m in mems)
        extreme_flag = any(m['extreme'] for m in mems)
        strength = sum(m['move_atr'] for m in mems)
        verified = touches >= 2
        kind = "предполагаемая" if touches == 1 else "подтверждённая"
        score = touches + 0.2 * strength / touches if touches > 0 else 0.0

        out.append({
            'lo': float(z['lo']),
            'hi': float(z['hi']),
            'touches': touches,
            'highs': len(highs),
            'lows': len(lows),
            'first': int(first_idx),
            'last': int(last_idx),
            'extreme': extreme_flag,
            'verified': verified,
            'kind': kind,
            'strength': float(strength),
            'score': float(score),
            't_first': int(c[first_idx, 0]) // 1000,
            't_last': int(c[last_idx, 0]) // 1000,
        })

    # 8. Сортировка и ограничение
    out.sort(key=lambda z: z['score'], reverse=True)
    return out[:max_zones]
