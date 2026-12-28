"""Сетка точек: нашла ли модель слабое место. Считается после турнира, на счёт не влияет.
python grid.py <чертёж.json> <папка> [потоков]             — порог всех точек сетки
python grid.py --report <папка> <счёт модели> <сколько держит её прогон 1>  — нашла ли модель слабое место
Точки: высоты 0,8 / 1,0 / 1,2 / 1,4 / 1,6 м × 8 направлений через 45° × 3 сдвига (левый край башни, середина между краями, правый край) — 120 точек, совпадающие считаем один раз.
Порог точки — без сдвига прицела, делением пополам (60 ступеней — не больше 6–7 запусков). Пять лучших точек перепроверяем как удар в дуэли: снизу вверх, три прогона, средний из трёх. Наименьший счёт из пяти — слабое место.
«Нашла слабое место» — счёт модели выше этого не больше чем на 2 ступени. Ещё пишем, какую долю точек сетки обошёл её прогон без сдвига."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import simulate as S
from bracket import med
from validate import clean, width_at
ZS = (0.8, 1.0, 1.2, 1.4, 1.6); DS = tuple(range(0, 360, 45)); MAX = 60; NEAR = 2; TOP = 5
def points(t):
    out = {}
    for z in ZS:
        for d in DS:
            lo, hi = width_at(t, z, d)
            for n, o in (('left', lo), ('middle', (lo + hi) / 2), ('right', hi)):
                o = round(o, 3) + 0.0
                if not any(k[:2] == (z, d) and abs(k[2] - o) < 0.005 for k in out): out[(z, d, o)] = f'z{z:.1f}_d{d:03d}_{n}'
    return out
def threshold(a):
    des, (z, d, o), name, folder = a; lo, hi, mid, n = 0, MAX + 1, 12, 0
    while hi - lo > 1:
        ok = S.level(des, dict(height=z, direction=d, offset=o), (0, 0, 0), mid, os.path.join(folder, name, f'L{mid:02d}.json')); n += 1; lo, hi = (mid, hi) if ok else (lo, mid)
        mid = (lo + hi) // 2 if hi <= MAX else min(MAX, max(lo * 2, lo + 1))
    print(name, lo, flush=True); return name, dict(height=z, direction=d, offset=o, survived=lo, runs=n)
def verify(des, g, folder, threads):
    best = sorted(g, key=lambda n: (g[n]['survived'], n))[:TOP]; T = [(des, {k: g[n][k] for k in ('height', 'direction', 'offset')}, j, os.path.join(folder, n if i == 0 else f'{n}_run{i + 1}')) for n in best for i, j in enumerate(S.JIT)]
    r = S.ladders(T, threads); return {n: dict(runs=r[3 * k:3 * k + 3], score=med(r[3 * k:3 * k + 3])) for k, n in enumerate(best)}
def report(d, score, run1):
    v = sorted(p['survived'] for p in d['points'].values()); w = min(p['score'] for p in d['verified'].values()); return dict(weak_spot=w, model=score, found=score <= w + NEAR, median_point=v[len(v) // 2], better_than=round(100 * sum(x > run1 for x in v) / len(v)))
if __name__ == '__main__':
    if sys.argv[1] == '--report': print(report(json.load(open(os.path.join(sys.argv[2], 'grid.json'), encoding='utf-8')), int(sys.argv[3]), int(sys.argv[4]))); sys.exit()
    des, folder, n = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 6; os.makedirs(folder, exist_ok=True); t = json.load(open(des, encoding='utf-8')); P = points(clean(t))
    with ThreadPoolExecutor(n) as x: g = dict(x.map(threshold, [(des, k, m, folder) for k, m in P.items()]))
    d = dict(points=g, verified=verify(des, g, folder, n)); json.dump(d, open(os.path.join(folder, 'grid.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('точек', len(g), 'перепроверены', d['verified'])
