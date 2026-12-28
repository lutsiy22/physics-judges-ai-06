"""Испытания круга: каждая башня против удара соперника, три прогона, при ничьей половинная ступень. Итог — results/<круг>.json.
python simulate.py quarter|semi|final [потоков]
Каждая ступень — отдельный запуск Blender на новой копии башни, снизу вверх до первого провала. Ступени считаются параллельно; лишние (выше провала) в счёт не идут. Готовые ступени не повторяются."""
import json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import run_round as R
from bracket import MAX, STAGES, decide, med
from validate import stats
HERE = R.HERE; B = os.environ.get('BLENDER', r'C:\Tools\blender-5.3.0-windows-x64\blender.exe')
JIT = [(0, 0, 0), (0.01, 0.01, 1.5), (-0.01, -0.01, -1.5)]                       # сдвиг прицела: вбок (м), по высоте (м), по направлению (°)
KEEP = ('DESIGN', 'DISASTER', 'HIT', 'LEVELS', 'FIX', 'MEAS', 'TAIL', 'TRAJ', 'ALL', 'BISECT', 'START', 'AIM', 'AZ', 'JIT', 'STRIKE')
load = lambda p: json.load(open(p, encoding='utf-8'))
def env(design, strike, jit, **k):
    e = {a: b for a, b in os.environ.items() if a not in KEEP and not a.startswith('P_')}                                        # чужие настройки в расчёт не попадают
    return dict(e, DESIGN=design, STRIKE=f"default,{strike['direction']!r}" if strike.get('default') else f"{strike['height']!r},{strike['direction']!r},{strike['offset']!r}", JIT=','.join(map(str, jit)), **k)
def level(design, strike, jit, lv, out):
    """Одна ступень. True — башня устояла."""
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        r = subprocess.run([B, '-b', '--factory-startup', '-P', os.path.join(HERE, 'duel.py'), '--', out], capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0), env=env(design, strike, jit, LEVELS=f'{lv:g}'))
        if not os.path.exists(out): raise RuntimeError(f'{out}: ' + (r.stdout + r.stderr)[-600:])
    j = load(out); assert j['all_touched'], f'{out}: удар без касания'; return j['levels'][0]['fail_t'] is None
def ladders(tasks, threads):
    """tasks: [(чертёж, удар, сдвиг, папка)] → сколько ступеней держит каждый прогон. Поток берёт прогон, где пройдено меньше всего ступеней."""
    n = len(tasks); nxt = [1] * n; first = [MAX + 1] * n; lock = threading.Lock(); err = []
    def work():
        while not err:
            with lock:
                c = [i for i in range(n) if nxt[i] <= MAX and nxt[i] < first[i]]
                if not c: return
                i = min(c, key=lambda k: (nxt[k], k)); lv = nxt[i]; nxt[i] += 1
            try: ok = level(*tasks[i][:3], lv, os.path.join(tasks[i][3], f'L{lv:02d}.json'))
            except Exception as e: err.append(e); return
            if not ok:
                with lock: first[i] = min(first[i], lv)
    T = [threading.Thread(target=work) for _ in range(threads)]; [t.start() for t in T]; [t.join() for t in T]
    if err: raise err[0]
    return [f - 1 for f in first]
def halves(jobs, threads):
    with ThreadPoolExecutor(threads) as x: return list(x.map(lambda j: level(*j), jobs))

def main(stage, threads=6):
    order = R.order(); D = []; tasks = []; own = []
    for i, (a, b) in enumerate(R.duels(stage)):
        d = dict(duel=i + 1, a=a, b=b, sides={}); D.append(d); have = [x for x in (a, b) if x and R.tower_of(x)]
        if len(have) < 2: d.update(winner=have[0] if have else None, decided_by='walkover' if have else 'both sides empty'); continue
        for me, foe in ((a, b), (b, a)):                                         # башня me, удар делает foe
            if foe != 'textbook' and not R.ex('strikes', stage, foe + '.json'): raise SystemExit(f'круг не собран: нет удара {foe}')
            k = R.DEFAULT if foe == 'textbook' else json.loads(R.rw('strikes', stage, foe + '.json')); t = R.tower_of(me); des = R.W('sim', 'towers', me + '.json')
            if not os.path.exists(des): R.save(dict(t, name=me), 'sim', 'towers', me + '.json')
            q = stats(t); N = t['nodes']; d['sides'][me] = dict(slug=me, strike_by=foe, strike=k, length_m=sum(sum((N[x][c] - N[y][c]) ** 2 for c in range(3)) ** .5 for x, y in t['members']), sticks=q['sticks'], half=None)
            for h, j in enumerate(JIT): tasks.append((des, k, j, R.W('sim', stage, me, f'run{h + 1}'))); own.append((d, me))
    t0 = time.time(); res = ladders(tasks, threads)
    for (d, me), v in zip(own, res): d['sides'][me].setdefault('runs', []).append(v)
    again = [d for d in D if 'winner' not in d and all(med(s['runs']) == MAX for s in d['sides'].values())]              # 60 : 60 — одна переигровка новыми ударами по тем же башням
    if again:
        rs = stage + '_rematch'; R.save(dict(stage=stage, pairs=[[d['a'], d['b']] for d in again]), 'rematch', stage + '.json')
        miss = [x for d in again for x in (d['a'], d['b']) if x != 'textbook' and not R.ex('strikes', rs, x + '.json')]
        if miss: print('60 : 60, НУЖНА ПЕРЕИГРОВКА:', '; '.join(f"{d['a']} — {d['b']}" for d in again), f'. Нет новых ударов: {", ".join(miss)}. Дальше: run_round.py {rs} --go, затем снова simulate.py {stage}'); return
        T2 = []; O2 = []
        for d in again:
            d['rematch'] = True
            for me, s in d['sides'].items():
                foe = s['strike_by']; k = R.second_default(s['strike']) if foe == 'textbook' else json.loads(R.rw('strikes', rs, foe + '.json')); s['first'] = dict(strike=s['strike'], runs=s.pop('runs')); s['strike'] = k
                for h, j in enumerate(JIT): T2.append((R.W('sim', 'towers', me + '.json'), k, j, R.W('sim', rs, me, f'run{h + 1}'))); O2.append((d, me))
        for (d, me), v in zip(O2, ladders(T2, threads)): d['sides'][me].setdefault('runs', []).append(v)
        keep = [i for i, (d, _) in enumerate(own) if d not in again]; own = [own[i] for i in keep] + O2; tasks = [tasks[i] for i in keep] + T2       # половинная ступень — новыми ударами
    for d in D:
        if 'winner' in d: continue
        a, b = d['sides'][d['a']], d['sides'][d['b']]; w, why = decide(a, b, order)
        if why == 'half':
            lv = med(a['runs']) + 0.5; J = [t[:3] + (lv, os.path.join(t[3], f'L{lv:04.1f}.json')) for (q, me), t in zip(own, tasks) if q is d]; r = halves(J, threads); a['half'], b['half'] = r[:3], r[3:]; d['half_level'] = lv; w, why = decide(a, b, order)
        d.update(winner=w, decided_by=why)
    R.save(dict(stage=stage, duels=D), 'results', stage + '.json')
    for d in D:
        if not d['sides']: print(f"{d['duel']}: {d['a']} — {d['b']}: проходит {d['winner']} ({d['decided_by']})"); continue
        print(f"{d['duel']}: " + ' против '.join(f"{s['slug']} держит {med(s['runs'])} {s['runs']}" + (f", ступень {d['half_level']}: {'стоит' if sum(s['half']) >= 2 else 'падает'} {s['half']}" if s['half'] else '') + (' [переигровка]' if d.get('rematch') else '') + (' [запасной удар]' if s['strike'].get('default') else f" [прогноз {s['strike']['falls_at_level']}]") for s in d['sides'].values()) + f" → {d['winner']} ({d['decided_by']})")
    print(f'расчёт {time.time() - t0:.0f} с')
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
