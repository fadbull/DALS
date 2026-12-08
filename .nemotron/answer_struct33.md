```python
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

    state = 'start'
    cand_h = -1
    cand_l = -1
    steps_down = 0
    steps_up = 0
    last_red_body_low = 0.0
    last_green_body_high = 0.0

    for i in range(n):
        o, h, l, cl = O[i], H[i], L[i], C[i]
        is_red = cl < o
        is_green = cl > o
        body_low = min(o, cl)
        body_high = max(o, cl)

        if state == 'start':
            cand_h = i
            cand_l = i
            steps_down = 0
            steps_up = 0
            state = 'both'
            continue

        if state == 'both':
            if h > H[cand_h]:
                cand_h = i
                steps_down = 0
            if l < L[cand_l]:
                cand_l = i
                steps_up = 0

            if is_red:
                if steps_down == 0:
                    steps_down = 1
                    last_red_body_low = body_low
                else:
                    if body_low < last_red_body_low:
                        steps_down += 1
                        last_red_body_low = body_low
            elif is_green:
                if steps_down > 0:
                    if body_low < last_red_body_low:
                        pass
                    else:
                        pass

            if is_green:
                if steps_up == 0:
                    steps_up = 1
                    last_green_body_high = body_high
                else:
                    if body_high > last_green_body_high:
                        steps_up += 1
                        last_green_body_high = body_high
            elif is_red:
                if steps_up > 0:
                    if body_high > last_green_body_high:
                        pass
                    else:
                        pass

            if steps_down >= 3:
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = cand_h
                for j in range(cand_h, i + 1):
                    if L[j] < L[cand_l]:
                        cand_l = j
                steps_up = 0
            elif steps_up >= 3:
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = cand_l
                for j in range(cand_l, i + 1):
                    if H[j] > H[cand_h]:
                        cand_h = j
                steps_down = 0

        elif state == 'find_low':
            if l < L[cand_l]:
                cand_l = i
                steps_up = 0
            if is_green:
                if steps_up == 0:
                    steps_up = 1
                    last_green_body_high = body_high
                else:
                    if body_high > last_green_body_high:
                        steps_up += 1
                        last_green_body_high = body_high
            elif is_red:
                if steps_up > 0:
                    if body_high > last_green_body_high:
                        pass
                    else:
                        pass
            if steps_up >= 3:
                ls.append(cand_l)
                known[cand_l] = i
                state = 'find_high'
                cand_h = cand_l
                for j in range(cand_l, i + 1):
                    if H[j] > H[cand_h]:
                        cand_h = j
                steps_down = 0

        elif state == 'find_high':
            if h > H[cand_h]:
                cand_h = i
                steps_down = 0
            if is_red:
                if steps_down == 0:
                    steps_down = 1
                    last_red_body_low = body_low
                else:
                    if body_low < last_red_body_low:
                        steps_down += 1
                        last_red_body_low = body_low
            elif is_green:
                if steps_down > 0:
                    if body_low < last_red_body_low:
                        pass
                    else:
                        pass
            if steps_down >= 3:
                hs.append(cand_h)
                known[cand_h] = i
                state = 'find_low'
                cand_l = cand_h
                for j in range(cand_h, i + 1):
                    if L[j] < L[cand_l]:
                        cand_l = j
                steps_up = 0

    return hs, ls, known


def pivot_known(c, k):
    if k == RULE33:
        _, _, known = pivots_33(c)
        return known
    else:
        hs, ls = pivots(c, k)
        all_pivots = sorted(hs + ls)
        return {i: i + k for i in all_pivots}
```