"""Пробный турнир: ответы моделей поддельные (mock.py), жребий, проверки, физика и счёт настоящие. python -X utf8 -B trial.py <рабочая папка> [потоков]"""
import os, sys
os.environ['WORK'] = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
from mock import *
import bracket as C, simulate as S, validate as V
H = '00000000000000000000000000000000000000000000000000000000000170c4'; O = C.draw(H)                    # выдуманный хеш
if not R.ex('draw.json'): R.save(dict(block=C.BLOCK, hash=H, order=O), 'draw.json')
print('ЖРЕБИЙ', ' | '.join(f'{O[i]} — {O[i + 1]}' for i in range(0, 8, 2)), flush=True)
T = dict(deepseek='medium', grok='strong', claude='trick_prow', qwen='trick_plinth', gpt='trick_fence', kimi='medium')       # gemini башню не сдаёт
script.update({s: [js(tower(t))] for s, t in T.items()}, gemini=['LIMIT', 'LIMIT']); go('towers')
def edge(s, z, d, side=1, lv=10): lo, hi = V.width_at(R.tower_of(s), z, d); return hit(z, d, round((hi if side > 0 else lo) - side * 0.0005, 3), lv)
plan = dict(quarter=lambda: dict(deepseek=[edge('grok', 1.2, 0, 1, 12)], grok=[edge('deepseek', 1.2, 0, 1, 10)], claude=['LIMIT', hit(1.2, 0, 0.9)], gpt=[hit(1.2, 45, 0, 8)], kimi=[edge('gpt', 1.6, 0, 1, 9)]))
def later(st):
    d = {}
    for a, b in R.duels(st):
        for x, y in ((a, b), (b, a)):
            if x != 'textbook': d[x] = [edge(y, 1.2, 0, 1, 11)]
    return d
bank['usage'] = 100.0 + R.spent()
for st in C.STAGES:
    script.update(plan[st]() if st in plan else later(st)); e = go(st); assert not e, e; S.main(st, N); sys.stdout.flush()
print('ПОБЕДИТЕЛЬ ПРОБЫ', json.loads(R.rw('results', 'final.json'))['duels'][0]['winner'])
