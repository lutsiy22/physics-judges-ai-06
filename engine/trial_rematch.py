"""Проба переигровки на настоящей физике. Шкала укорочена до 6 ступеней, чтобы тестовые башни выдержали её всю; ответы поддельные (mock.py). python -X utf8 -B trial_rematch.py <рабочая папка> [потоков]"""
import os, sys
os.environ['WORK'] = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
from mock import *
import bracket as C, simulate as S, validate as V
S.MAX = C.MAX = 6; H = '00000000000000000000000000000000000000000000000000000000000170c4'; O = C.draw(H)                    # выдуманный хеш
if not R.ex('draw.json'): R.save(dict(block=C.BLOCK, hash=H, order=O), 'draw.json')
script.update({s: ['LIMIT', 'LIMIT'] for s in ('qwen', 'gemini', 'gpt', 'kimi')}, deepseek=[js(tower('medium'))], grok=[js(tower('strong'))], claude=[js(tower('trick_fence'))]); bank['usage'] = 100.0 + R.spent(); go('towers')
def edge(s, z, d, lv): hi = V.width_at(R.tower_of(s), z, d)[1]; return hit(z, d, round(hi - 0.0005, 3), lv)
script.update(deepseek=[hit(1.4, 0, 0)], grok=[hit(1.4, 0, 0)], claude=[hit(1.4, 0, 0)]); e = go('quarter'); assert not e, e; S.main('quarter', N); assert not R.ex('results', 'quarter.json'), 'переигровка не назначена'
script.update(deepseek=[edge('grok', 1.2, 0, 6)], grok=[edge('deepseek', 1.2, 0, 6)], claude=[hit(1.4, 0, 0.01), 'no json']); e = go('quarter_rematch'); assert not e, e; S.main('quarter', N)
for d in json.loads(R.rw('results', 'quarter.json'))['duels'][:2]: assert d['rematch']; print({k: (s['first']['runs'], s['runs'], s['strike']['direction'], s['half']) for k, s in d['sides'].items()}, d['winner'], d['decided_by'])
print('ПЕРЕИГРОВКА НА ФИЗИКЕ ПРОШЛА')
