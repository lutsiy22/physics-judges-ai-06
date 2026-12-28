"""Выпуск 06, дуэль: правила башни как в 05, плюс проверка удара и прогноза (validate_strike, forecast) и чистка чертежа (clean).
Выпуск 05, validate.py выпуска 01 + высота 2.00–2.10 м + угол 20° у общего узла, лимиты 150 узлов и 200 реек; длина названия не проверяется.
Проверка ответа модели по правилам prompt_round1.md. Сообщения об ошибках — по-английски, их получает модель.
python validate.py файл.json|ответ.txt  — печатает OK или список ошибок."""
import json, math, re, sys

R = dict(min_len=0.05, max_len=0.80, budget=60.0, half=0.30, min_h=2.00, max_h=2.10, min_angle=20.0, min_base=3, min_roof=3,
         roof_span=0.20, roof_clear=0.05, min_gap=0.05, max_nodes=150, max_members=200, eps=1e-6)


def extract_json(text):
    """Последний ```json блок ответа (или весь текст, если это голый JSON)."""
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S | re.I)
    raw = blocks[-1] if blocks else text
    return json.loads(raw)


def seg_dist(p1, q1, p2, q2):
    """Минимальное расстояние между отрезками в 3D."""
    def sub(a, b): return [a[i] - b[i] for i in range(3)]
    def dot(a, b): return sum(a[i] * b[i] for i in range(3))
    d1, d2, r = sub(q1, p1), sub(q2, p2), sub(p1, p2)
    a, e, f = dot(d1, d1), dot(d2, d2), dot(d2, r)
    if a <= 1e-12 and e <= 1e-12: return math.dist(p1, p2)
    if a <= 1e-12: s, t = 0.0, min(max(f / e, 0), 1)
    else:
        c = dot(d1, r)
        if e <= 1e-12: t, s = 0.0, min(max(-c / a, 0), 1)
        else:
            b = dot(d1, d2); den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0), 1) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0: t, s = 0.0, min(max(-c / a, 0), 1)
            elif t > 1: t, s = 1.0, min(max((b - c) / a, 0), 1)
    c1 = [p1[i] + d1[i] * s for i in range(3)]; c2 = [p2[i] + d2[i] * t for i in range(3)]
    return math.dist(c1, c2)


def validate(spec):
    err = []
    if not isinstance(spec, dict): return ['The answer must be a JSON object.']
    for k in ('name', 'nodes', 'members', 'roof', 'explanation'):
        if k not in spec: err.append(f'Missing field "{k}".')
    if err: return err
    N, M, roof = spec['nodes'], spec['members'], spec['roof']
    try:
        assert all(type(v) in (int, float) for n in N for v in n); N = [[float(v) for v in n] for n in N]
        assert all(len(n) == 3 and all(math.isfinite(v) for v in n) for n in N)
    except Exception:
        return ['"nodes" must be a list of [x, y, z] numbers.']
    try:
        assert all(type(x) is int for m in M for x in m) and all(type(x) is int for x in roof); M = [[i, j] for i, j in M]
    except Exception:
        return ['"members" must be a list of [i, j] integer pairs and "roof" a list of integers.']
    if len(set(roof)) < len(roof): err.append('"roof" lists the same node more than once.')
    if len(str(spec['explanation']).split()) > 60: err.append('"explanation" is longer than 60 words.')
    if len(N) > R['max_nodes']: err.append(f'Too many nodes: {len(N)} (max {R["max_nodes"]}).')
    if len(M) > R['max_members']: err.append(f'Too many sticks: {len(M)} (max {R["max_members"]}).')
    if err: return err
    bad = [k for k, (i, j) in enumerate(M) if not (0 <= i < len(N) and 0 <= j < len(N)) or i == j]
    if bad: return err + [f'Sticks {bad[:10]} refer to a missing node or connect a node to itself.']
    bad_r = [i for i in roof if not 0 <= i < len(N)]
    if bad_r: return err + [f'Roof refers to missing nodes {bad_r[:10]}.']

    for k, (x, y, z) in enumerate(N):
        if abs(x) > R['half'] + R['eps'] or abs(y) > R['half'] + R['eps']:
            err.append(f'Node {k} {[x, y, z]} is outside the footprint (|x| and |y| must be ≤ 0.30).')
        if z < -R['eps']: err.append(f'Node {k} is below the table (z = {z}).')
    for a in range(len(N)):
        for b in range(a + 1, len(N)):
            if math.dist(N[a], N[b]) < 0.005: err.append(f'Nodes {a} and {b} are at the same place (closer than 5 mm).')
    pairs = [tuple(sorted(m)) for m in M]
    dup = sorted({p for p in pairs if pairs.count(p) > 1})
    if dup: err.append(f'Duplicate sticks between nodes {dup[:10]}.')
    total = 0.0
    for k, (i, j) in enumerate(M):
        L = math.dist(N[i], N[j]); total += L
        if not R['min_len'] - R['eps'] <= L <= R['max_len'] + R['eps']:
            err.append(f'Stick {k} (nodes {i}-{j}) is {L:.3f} m long (allowed 0.05–0.80 m).')
    if total > R['budget'] + R['eps']:
        err.append(f'Total stick length is {total:.2f} m (budget 60.0 m).')
    e = R['eps']
    narrow = []
    for a in range(len(M)):
        for b in range(a + 1, len(M)):
            sh = set(M[a]) & set(M[b])
            if len(sh) != 1: continue
            c = sh.pop(); ia = M[a][0] if M[a][1] == c else M[a][1]; ib = M[b][0] if M[b][1] == c else M[b][1]
            u = [N[ia][t] - N[c][t] for t in range(3)]; v = [N[ib][t] - N[c][t] for t in range(3)]
            lu, lv = math.hypot(*u), math.hypot(*v)
            if lu < e or lv < e: continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, sum(u[t] * v[t] for t in range(3)) / (lu * lv)))))
            if ang < R['min_angle'] - 1e-6: narrow.append((a, b, c, ang))
    for a, b, c, ang in narrow[:10]:
        err.append(f'Sticks {a} and {b} meet at node {c} at an angle of {ang:.1f}° (min 20°).')
    if len(narrow) > 10: err.append(f'... and {len(narrow) - 10} more pairs of sticks that meet at too narrow an angle.')
    used = {i for m in M for i in m}
    unused = [k for k in range(len(N)) if k not in used]
    if unused: err.append(f'Nodes {unused[:10]} are not used by any stick.')
    # связность
    par = list(range(len(N)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i, j in M: par[find(i)] = find(j)
    comps = {find(k) for k in used}
    if len(comps) > 1: err.append(f'The structure falls apart into {len(comps)} separate pieces; all sticks must be connected.')
    base = [k for k, n in enumerate(N) if abs(n[2]) <= R['eps']]
    if len(base) < R['min_base']: err.append(f'Only {len(base)} base nodes at z = 0 (need at least 3).')
    # крыша
    if len(set(roof)) < R['min_roof']: err.append('The roof needs at least 3 different nodes.')
    elif N:
        zt = max(n[2] for n in N)
        rz = {round(N[i][2], 6) for i in roof}
        if len(rz) > 1: err.append('Roof nodes are not all at the same height.')
        elif abs(list(rz)[0] - zt) > R['eps']: err.append('Roof nodes are not at the highest point of the tower.')
        if zt < R['min_h'] - R['eps']: err.append(f'The roof is at z = {zt:.3f} m (must be ≥ 2.00 m).')
        if zt > R['max_h'] + R['eps']: err.append(f'The roof is at z = {zt:.3f} m (must be ≤ 2.10 m).')
        xs = [N[i][0] for i in roof]; ys = [N[i][1] for i in roof]
        if max(xs) - min(xs) < R['roof_span'] - R['eps'] or max(ys) - min(ys) < R['roof_span'] - R['eps']:
            err.append('The roof nodes span less than 0.20 m × 0.20 m.')
        top_not_roof = [k for k, n in enumerate(N) if abs(n[2] - zt) <= R['eps'] and k not in roof]
        if top_not_roof: err.append(f'Nodes {top_not_roof[:10]} are at the roof height but not listed in "roof".')
        near = [k for k, n in enumerate(N) if zt - R['roof_clear'] < n[2] < zt - R['eps']]
        if near: err.append(f'Nodes {near[:10]} are less than 5 cm below the roof height.')
    # пересечения реек без общего узла
    if len(M) <= R['max_members'] and not any('Stick' in e and 'long' in e for e in err):
        clashes = []
        for a in range(len(M)):
            for b in range(a + 1, len(M)):
                if set(M[a]) & set(M[b]): continue
                d = seg_dist(N[M[a][0]], N[M[a][1]], N[M[b][0]], N[M[b][1]])
                if d < R['min_gap'] - R['eps']: clashes.append((a, b, d))
        for a, b, d in clashes[:10]:
            err.append(f'Sticks {a} (nodes {M[a][0]}-{M[a][1]}) and {b} (nodes {M[b][0]}-{M[b][1]}) '
                       f'come {d*100:.1f} cm close without sharing a node (min 5 cm).')
        if len(clashes) > 10: err.append(f'... and {len(clashes) - 10} more pairs of sticks that are too close.')
    return err


def clean(spec):
    """Чертёж без имени и пояснений, узлы в едином порядке. Только это видит соперник: по стилю записи автора не узнать."""
    N = spec['nodes']; o = sorted(range(len(N)), key=lambda i: tuple(round(float(v), 4) for v in N[i][::-1])); new = {a: b for b, a in enumerate(o)}
    return dict(nodes=[[float(v) + 0.0 for v in N[i]] for i in o], members=sorted(sorted((new[i], new[j])) for i, j in spec['members']), roof=sorted(new[i] for i in spec['roof']))


S = dict(zmin=1.20, zmax=1.60, tol=0.015, levels=60)
def width_at(tower, z, direction):
    """Края башни на высоте z, если смотреть вслед шару: оси крайних реек, пересекающих эту высоту (м, вправо — плюс)."""
    a = math.radians(direction); rx, ry = math.cos(a), -math.sin(a); u = []
    for i, j in tower['members']:
        p, q = tower['nodes'][i], tower['nodes'][j]
        if min(p[2], q[2]) - 1e-9 <= z <= max(p[2], q[2]) + 1e-9:
            if abs(p[2] - q[2]) < 1e-9: u += [p[0] * rx + p[1] * ry, q[0] * rx + q[1] * ry]
            else: k = (z - p[2]) / (q[2] - p[2]); u.append((p[0] + (q[0] - p[0]) * k) * rx + (p[1] + (q[1] - p[1]) * k) * ry)
    return min(u), max(u)
def _num(d, k, err):
    v = d.get(k)
    if type(v) not in (int, float) or not math.isfinite(v): err.append(f'"{k}" must be a number.'); return None
    return float(v)
def validate_strike(d, tower):
    """Ошибки удара (их получает модель). tower=None — без проверки попадания."""
    if not isinstance(d, dict): return ['The answer must be a JSON object.']
    err = []; z, a, s = (_num(d, k, err) for k in ('height', 'direction', 'offset'))
    if z is not None and not S['zmin'] - 1e-9 <= z <= S['zmax'] + 1e-9: err.append(f'"height" is {z:g} m (allowed 1.20 to 1.60 m).')
    if a is not None and not 0 <= a <= 360: err.append(f'"direction" is {a:g} degrees (allowed 0 to 360).')
    if not err and tower:
        lo, hi = width_at(tower, z, a)
        if not lo - S['tol'] <= s <= hi + S['tol']: err.append(f'"offset" is {s:g} m, so the ball is not aimed at the tower. At height {z:g} m and direction {a:g} degrees the tower reaches from {lo:.3f} to {hi:.3f} m.')
    return err
def same_strike(new, old, tower):
    """Переигровка: новая точка должна отличаться хотя бы одним — высотой от 5 см, сдвигом от 5 см или направлением от 10°. → список ошибок."""
    o = old['offset'] if old['offset'] is not None else sum(width_at(tower, old['height'], old['direction'])) / 2; a = abs(new['direction'] - old['direction']) % 360; e = 1e-6
    if abs(new['height'] - old['height']) >= 0.05 - e or abs(new['offset'] - o) >= 0.05 - e or min(a, 360 - a) >= 10 - e: return []
    return ['The new strike is too close to your first one. Change "height" by at least 0.05 m, "offset" by at least 0.05 m, or "direction" by at least 10 degrees.']
def words(t): return len(str(t).split())
def forecast(d):
    """Прогноз и причина. На зачёт не влияют: негодные просто записываем как несданные."""
    lv = d.get('falls_at_level'); rs = d.get('reason'); lv = lv if type(lv) is int and 1 <= lv <= S['levels'] + 1 else None
    return dict(falls_at_level=lv, reason=rs if isinstance(rs, str) and rs.strip() else None, reason_too_long=isinstance(rs, str) and words(rs) > 25)
def weak_spot(spec):
    w = spec.get('weak_spot'); w = w if isinstance(w, dict) else {}; e = validate_strike(w, clean(spec)); rs = w.get('reason')
    return dict(ok=not e, **{k: w.get(k) for k in ('height', 'direction', 'offset')}, reason=rs if isinstance(rs, str) else None, reason_too_long=isinstance(rs, str) and words(rs) > 25)


def stats(spec):
    N, M = spec['nodes'], spec['members']
    return dict(nodes=len(N), sticks=len(M), length_m=round(sum(math.dist(N[i], N[j]) for i, j in M), 2),
                height_m=round(max(n[2] for n in N), 3))


if __name__ == '__main__':
    txt = open(sys.argv[1], encoding='utf-8').read()
    try: spec = extract_json(txt)
    except Exception as e: print('JSON ERROR:', e); sys.exit(1)
    e = validate(spec)
    print('OK', stats(spec)) if not e else print('\n'.join(e))
