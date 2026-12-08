RULE33 = 33

def pivots_33(c):
    n = len(c)
    if n == 0:
        return [], [], {}
    O = c[:, 1]
    H = c[:, 2]
    L = c[:, 3]
    C = c[:, 4]

    hs = []
    ls = []
    known = {}

    def reset_state():
        return {
            'count': 0,
            'prev_o': None,
            'prev_c': None,
            'block': None
        }

    def step(i, d, st):
        o, cl = O[i], C[i]
        is_red = cl < o
        is_green = cl > o
        if d == -1:
            if not is_red:
                if st['count'] > 0 and st['block'] is not None:
                    st['count'] = 0
                    st['block'] = None
                    return False
                if st['count'] > 0:
                    body_low = min(o, cl)
                    st['block'] = body_low if st['block'] is None else min(st['block'], body_low)
                return False
            if st['count'] == 0:
                st['count'] = 1
                st['prev_o'] = o
                st['prev_c'] = cl
                st['block'] = None
                return False
            if o < st['prev_o'] and cl < st['prev_c'] and (st['block'] is None or cl < st['block']):
                st['count'] += 1
                st['prev_o'] = o
                st['prev_c'] = cl
                st['block'] = None
                return st['count'] >= 3
            return False
        else:
            if not is_green:
                if st['count'] > 0 and st['block'] is not None:
                    st['count'] = 0
                    st['block'] = None
                    return False
                if st['count'] > 0:
                    body_high = max(o, cl)
                    st['block'] = body_high if st['block'] is None else max(st['block'], body_high)
                return False
            if st['count'] == 0:
                st['count'] = 1
                st['prev_o'] = o
                st['prev_c'] = cl
                st['block'] = None
                return False
            if o > st['prev_o'] and cl > st['prev_c'] and (st['block'] is None or cl > st['block']):
                st['count'] += 1
                st['prev_o'] = o
                st['prev_c'] = cl
                st['block'] = None
                return st['count'] >= 3
            return False

    def _ext(a, b, d):
        if a > b:
            return -1
        seg = H[a:b + 1] if d > 0 else L[a:b + 1]
        return a + int(np.argmax(seg) if d > 0 else np.argmin(seg))

    state = 'start'
    cand_h = -1
    cand_l = -1
    st_down = {}
    st_up = {}

    for i in range(n):
        o, h, l, cl = O[i], H[i], L[i], C[i]

        if state == 'start':
            cand_h = i
            cand_l = i
            st_down = reset_state()
            st_up = reset_state()
            state = 'both'
            continue

        if state == 'both':
            if h > H[cand_h]:
                cand_h = i
                st_down = reset_state()
            if l < L[cand_l]:
                cand_l = i
                st_up = reset_state()

            if step(i, -1, st_down):
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = _ext(cand_h + 1, i, -1)   # минимум между хаем и подтверждением
                st_up = reset_state()
            elif step(i, +1, st_up):
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = _ext(cand_l + 1, i, +1)   # максимум между лоем и подтверждением
                st_down = reset_state()

        elif state == 'find_low':
            if cand_l == -1:
                cand_l = i
                st_up = reset_state()
            elif l < L[cand_l]:
                cand_l = i
                st_up = reset_state()
            if step(i, +1, st_up):
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = _ext(cand_l + 1, i, +1)   # максимум между лоем и подтверждением
                st_down = reset_state()

        elif state == 'find_high':
            if cand_h == -1:
                cand_h = i
                st_down = reset_state()
            elif h > H[cand_h]:
                cand_h = i
                st_down = reset_state()
            if step(i, -1, st_down):
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = _ext(cand_h + 1, i, -1)   # минимум между хаем и подтверждением
                st_up = reset_state()

    return hs, ls, known


def pivot_known(c, k):
    if k == RULE33:
        _, _, known = pivots_33(c)
        return known
    else:
        hs, ls = pivots(c, k)
        all_pivots = sorted(hs + ls)
        return {i: i + k for i in all_pivots}
