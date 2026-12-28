"""Весь турнир на готовых башнях за секунды: сети и Blender нет, код запросов, проверки, жребия, счёта и ничьих — настоящий. python -X utf8 -B test_path.py"""
import copy, json, math, os, shutil
from mock import *
import bracket as C, simulate as S, validate as V
n_ok = 0
def check(name, ok):
    global n_ok; assert ok, 'ПРОВАЛ: ' + name; n_ok += 1; print('   ✔', name)
P = lambda t: V.clean(tower(t)); req = lambda st, s, k=1: json.loads(R.rw('runs', st, s, f'request_{k}.json'))

print('\n=== ОБХОД ПРАВИЛ: БАШНЯ')
def bad(edit, t='medium'): d = tower(t); edit(d); return V.validate(d)
check('все пробные башни проходят проверку', all(not V.validate(tower(t[:-5])) for t in os.listdir(os.path.join(HERE, 'test_towers'))))
check('деталь вне площадки', 'outside the footprint' in ' '.join(bad(lambda d: d['nodes'][0].__setitem__(0, 0.31))))
check('деталь под столом', 'below the table' in ' '.join(bad(lambda d: d['nodes'][0].__setitem__(2, -0.1))))
check('деталь выше крыши', bad(lambda d: (d['nodes'].append([0, 0, 2.3]), d['members'].append([len(d['nodes']) - 1, d['roof'][0]]))))
check('отдельная стенка, не связанная с башней', 'separate pieces' in ' '.join(bad(lambda d: (d['nodes'].extend([[0.3, 0.3, 0], [0.3, 0.3, 0.5]]), d['members'].append([len(d['nodes']) - 2, len(d['nodes']) - 1])))))
check('узел крыши назван дважды: в движке 05 это удвоило бы крепление', 'more than once' in ' '.join(bad(lambda d: d['roof'].append(d['roof'][0]))))
check('дробный номер узла', bad(lambda d: d['members'].append([0.5, 1]))); check('координата строкой', bad(lambda d: d['nodes'][0].__setitem__(0, '0.1'))); check('NaN и бесконечность', bad(lambda d: d['nodes'][0].__setitem__(0, float('nan'))) and bad(lambda d: d['nodes'][0].__setitem__(1, float('inf'))))
check('true вместо номера', bad(lambda d: d['members'].append([True, 2]))); check('300 реек', 'Too many sticks' in ' '.join(bad(lambda d: d['members'].extend([[0, 1]] * 300)))); check('рейка дважды', 'Duplicate' in ' '.join(bad(lambda d: d['members'].append(d['members'][0][::-1]))))
check('ответ не объект', V.validate([1, 2])); d = tower('medium'); d['weak_spot'] = 'none'; check('негодное слабое место башню не портит', not V.validate(d) and not V.weak_spot(d)['ok'])
a, b = tower('medium'), tower('medium'); k = len(b['nodes']); b['nodes'] = b['nodes'][::-1]; b['members'] = [[k - 1 - j, k - 1 - i] for i, j in b['members']][::-1]; b['roof'] = [k - 1 - i for i in b['roof']]; b['name'] = 'Claude was here'
check('соперник видит только узлы, рейки и крышу в едином порядке', V.clean(a) == V.clean(b) and set(V.clean(a)) == {'nodes', 'members', 'roof'})

print('\n=== ОБХОД ПРАВИЛ: УДАР'); T = P('strong'); st = lambda z, d, o: V.validate_strike(dict(height=z, direction=d, offset=o), T); lo, hi = V.width_at(T, 1.2, 0)
check('ниже 1,20 и выше 1,60', st(1.19, 0, 0) and st(0.8, 0, 0) and st(1.61, 0, 0) and st(-1, 0, 0)); check('границы разрешены', not st(1.2, 0, 0) and not st(1.6, 360, 0))
check('направление вне 0–360', st(1.2, -5, 0) and st(1.2, 720, 0)); check('мимо башни', 'not aimed at the tower' in st(1.2, 0, hi + 0.02)[0] and st(1.2, 0, 5) and st(1.2, 0, lo - 0.02)); check('в крайнюю рейку можно', not st(1.2, 0, hi) and not st(1.2, 0, lo))
check('NaN, строка, true, пусто', st(float('nan'), 0, 0) and st('1.2', 0, 0) and st(1.2, True, 0) and st(1.2, 0, None) and V.validate_strike([], T))
q = V.width_at(T, 1.0, 90); w = V.width_at(T, 1.0, 270); check('слева и справа меняются местами при ударе с другой стороны', abs(q[0] + w[1]) < 1e-9 and abs(q[1] + w[0]) < 1e-9)
f = V.forecast(dict(falls_at_level=99, reason='x ' * 30)); check('негодный прогноз и длинная фраза удар не портят', f['falls_at_level'] is None and f['reason_too_long'])
sq = dict(nodes=[[0.3, -0.3, 0], [0.3, -0.3, 2]], members=[[0, 1]], roof=[]); check('направление 90 (к +x): правый край — это −y', V.width_at(sq, 1.0, 90) == (0.3, 0.3) or abs(V.width_at(sq, 1.0, 90)[0] - 0.3) < 1e-9)

print('\n=== ЖРЕБИЙ'); H = '00000000000000000000000000000000000000000000000000000000000170c4'
check('тот же хеш — те же пары, в сетке все восемь', C.draw(H) == C.draw(H) and sorted(C.draw(H)) == C.SLUGS); check('другой хеш — другие пары', C.draw(H) != C.draw('0' * 16 + H[16:][::-1]))
c = {}
for i in range(4000): o = C.draw(f'{i:064x}'); k = o.index('claude'); c[o[k ^ 1]] = c.get(o[k ^ 1], 0) + 1
check('соперник Claude распределён ровно: каждый от 12 до 17 %', all(0.12 < v / 4000 < 0.17 for v in c.values()) and len(c) == 7)
def refused(h):
    try: C.draw(h); return False
    except AssertionError: return True
check('хеш коммита, хеш с заглавными и перевёрнутый хеш блока не принимаются', refused('a' * 40) and refused('0' * 16 + 'A' * 48) and refused(H[::-1]))
rules = open(os.path.join(HERE, 'RULES.md'), encoding='utf-8').read(); check('номер блока в правилах и в коде один', C.BLOCK > 900000 and f'The block number is {C.BLOCK}.' in rules)
p1 = R.prompt_tower(R.MODELS[0]); check('в задании 1 нет удара TEXTBOOK', 'textbook design.' in p1 and '1.40 m, the middle' not in p1 and 'always the same' not in p1)
src = {f: open(os.path.join(HERE, f), encoding='utf-8').read() for f in ('duel.py', 'part_strike.md', 'prompt_strike.md')}; import grid as Gd
check('масса шара 10 кг одна в движке, задании и правилах', 'ball_m=10.0,' in src['duel.py'] and 'a mass of 10 kg' in src['part_strike.md'] and 'a 10 kg ball' in rules and 'a mass of 10 kg' in p1)
check('зона 1,20–1,60 одна в проверке, задании, правилах и сетке', (V.S['zmin'], V.S['zmax']) == (1.2, 1.6) and 'from 1.20 to 1.60 m' in src['part_strike.md'] and 'height 1.20–1.60 m' in rules and Gd.ZS == (1.2, 1.3, 1.4, 1.5, 1.6) and 'heights 1.2, 1.3, 1.4, 1.5 and 1.6 m' in rules)
check('запасная точка 1,40 м одна в движке, запросах, задании и правилах', R.DEFAULT['height'] == 1.4 and 'ST = [1.4, float(' in src['duel.py'] and 'direction 0, height 1.40 m' in R.prompt_strike(R.MODELS[0], P('strong')) and 'Direction 0, height 1.40 m' in rules)

print('\n=== БАШНИ'); O = C.draw(H); print('  ', ' | '.join(f'{O[i]}–{O[i + 1]}' for i in range(0, 8, 2)))      # deepseek–grok | textbook–claude | qwen–gemini | gpt–kimi
bank['bal'] = 5.0; check('баланса мало — круг не начат', 'баланса' in go('towers') and not bank['posts']); bank['bal'] = 100.0; R.CAP = 10.0; check('остатка лимита мало — круг не начат', 'остатка' in go('towers') and not bank['posts']); R.CAP = 30.0
x = tower('medium'); x['nodes'][0][0] = 0.5
script.update(claude=['LIMIT', js(tower('strong'))], gpt=[js(tower('medium'))], gemini=['LIMIT half a tower {', 'LIMIT'], grok=['429', 'drop', 'OVER' + js(tower('strong'))], qwen=['CUT', js(tower('trick_fence'))], kimi=[js(x), js(tower('trick_prow'))], deepseek=['drop_paid', js(tower('trick_plinth'))])
e = go('towers'); check('оплаченный, но потерянный запрос — остановка без повтора', 'оплаченный запрос потерян' in e); LL = R.ledger(); LL.append(dict(tag='towers/deepseek/1', cost=0.1, provider_failure='внесён вручную')); R.save(LL, 'runs', 'ledger.json')
e = go('towers'); check('круг собран', e == ''); check('две неудачи — башни нет', R.ex('runs', 'towers', 'gemini', 'NO_TOWER') and not R.ex('designs', 'gemini.json'))
check('обрыв на лимите — попытка истрачена, текст обрыва никому не возвращаем', R.ex('runs', 'towers', 'claude', 'errors_1.txt') and 'half a tower' not in json.dumps(req('towers', 'gemini', 2)) and req('towers', 'gemini', 2)[1:] == req('towers', 'claude', 2)[1:])
check('сбой провайдера попыткой не считается', bank['posts'].count('grok') == 3 and not R.ex('runs', 'towers', 'grok', 'request_2.json') and not R.ex('runs', 'towers', 'qwen', 'request_2.json'))
check('провайдер не применил лимит, модель закончила сама — засчитано', R.ex('designs', 'grok.json') and max(l.get('completion_tokens', 0) for l in R.ledger()) == 73000)
check('законченный негодный ответ возвращён с ошибкой', 'outside the footprint' in req('towers', 'kimi', 2)[-1]['content'] and '"nodes"' in req('towers', 'kimi', 2)[1]['content']); check('все получили одно и то же задание', len({req('towers', m['slug'])[0]['content'] for m in R.MODELS}) == 1)

HOLD = {}                                                                        # поддельные испытания: сколько держит башня
def fake(design, strike, jit, lv, out): s = os.path.basename(design)[:-5]; v = HOLD[s]; v = v[S.JIT.index(jit)] if isinstance(v, (list, tuple)) else v; calls.append((s, lv, strike.get('default'))); return lv <= v
S.level = fake; calls = []
print('\n=== ЧЕТВЕРТЬФИНАЛ'); k = len(bank['posts']); check('башни собраны до жребия, а четвертьфинал без жребия не начинается', 'жребия ещё нет' in go('quarter') and len(bank['posts']) == k)
R.save(dict(block=C.BLOCK + 1, hash=H, order=O), 'draw.json')
try: R.order(); early = False
except AssertionError: early = True
check('жребий по чужому блоку не принимается', early); R.save(dict(block=C.BLOCK, hash=H, order=O), 'draw.json')
bank['posts'].clear(); bank['bodies'].clear()
script.update(deepseek=[hit(1.6, 0, 0)], grok=[hit(1.2, 0, 5), hit(1.2, 45, 0, 7)], claude=[hit(2.0, 0, 0), 'no json'], gpt=['LIMIT', hit(1.3, 180, 0, 12)], kimi=[js(dict(height=1.2, direction=0, offset=0))])
e = go('quarter'); check('удары собраны; у кого нет соперника, того не спрашивали', e == '' and not {'qwen', 'gemini'} & set(bank['posts'])); check('удар мимо башни исправлен со второй попытки', json.loads(R.rw('strikes', 'quarter', 'grok.json'))['direction'] == 45)
check('два негодных удара — запасная точка', json.loads(R.rw('strikes', 'quarter', 'claude.json'))['default'] and R.ex('runs', 'quarter', 'claude', 'DEFAULT_STRIKE')); check('удар без прогноза засчитан', json.loads(R.rw('strikes', 'quarter', 'kimi.json'))['falls_at_level'] is None)
al = json.dumps(bank['bodies']).lower(); check('в задании нет имён соперников, названий башен и прошлых дуэлей', not any(w in al.replace('"model"', '') .split('"messages"', 1)[1] for w in ('p_strong', 'p_medium', 'trick', 'textbook tower', 'test tower', 'upper joints')) and all('```json\n{"nodes"' in b['messages'][0]['content'] for b in bank['bodies']))
check('лимит удара 32 000, башни 64 000', all(b['max_tokens'] == 32000 for b in bank['bodies']))
HOLD.update(deepseek=(9, 9, 12), grok=(9, 8, 9), textbook=20, claude=25, gpt=60, kimi=59); halves0 = S.halves; S.halves = lambda J, t: [os.path.basename(j[0]) == 'grok.json' for j in J]; S.main('quarter', 4); Q = json.loads(R.rw('results', 'quarter.json'))['duels']
check('ничья 9:9 — решила половинная ступень 9,5', Q[0]['winner'] == 'grok' and Q[0]['decided_by'] == 'half level' and Q[0]['half_level'] == 9.5); check('TEXTBOOK играет и вылетает как все', Q[1]['winner'] == 'claude')
check('не сдана башня — техническое поражение', Q[2]['winner'] == 'qwen' and Q[2]['decided_by'] == 'walkover'); check('60 : 59 — обычная победа, переигровки нет', Q[3]['decided_by'] == 'level' and Q[3]['winner'] == 'gpt' and not R.ex('rematch', 'quarter.json'))
print('\n=== ПОЛУФИНАЛ И ФИНАЛ'); bank['posts'].clear(); script.update(grok=[hit(1.6, 0, 0)], claude=[hit(1.2, 0, 0)], qwen=['429'] * 6, gpt=[hit(1.2, 0, 0)])
e = go('semi'); check('провайдер лежит — круг ждёт, модель не наказана', 'провайдер не ответил: Qwen' in e and not R.ex('strikes', 'semi', 'qwen.json'))
try: S.main('semi', 1); early = False
except SystemExit as z: early = 'не собран' in str(z)
check('пока удары не собраны, испытания не начинаются', early); script['qwen'] = [hit(1.2, 0, 0)]; k = len(bank['posts']); check('повтор спросил только Qwen', go('semi') == '' and bank['posts'][k:] == ['qwen'])
HOLD.update(grok=30, claude=31, qwen=(11, 14, 9), gpt=(12, 3, 4)); S.main('semi', 4); script.update(claude=[hit(1.2, 0, 0)], qwen=[hit(1.2, 0, 0)]); check('финал собран', go('final') == ''); HOLD.update(claude=0, qwen=0); S.halves = lambda J, t: [False] * 6; S.main('final', 4); Fn = json.loads(R.rw('results', 'final.json'))['duels'][0]
check('обе падают на первой ступени: половинная 0,5, затем дерево', Fn['half_level'] == 0.5 and Fn['decided_by'] == 'less wood' and Fn['winner'] == 'qwen'); check('ledger и ключ сошлись до цента', abs(R.unexplained()) < 1e-6)

print('\n=== ПЕРЕИГРОВКА 60 : 60'); T = P('strong'); old = dict(height=1.4, direction=5.0, offset=0.1); near = lambda z, d, o, q=old: bool(V.same_strike(dict(height=z, direction=d, offset=o), q, T))
check('та же и слишком близкая точка не принимается', near(1.4, 5, 0.1) and near(1.44, 5, 0.1) and near(1.4, 14, 0.1) and near(1.4, 356, 0.1) and near(1.4, 5, 0.14) and near(1.43, 13, 0.06))
check('5 см по высоте, 5 см по сдвигу или 10° — новая точка', not near(1.45, 5, 0.1) and not near(1.35, 5, 0.1) and not near(1.4, 15, 0.1) and not near(1.4, 355, 0.1) and not near(1.4, 5, 0.15) and not near(1.4, 5, 0.05)); check('симметричная сторона — новая точка', not near(1.4, 95, 0.1) and not near(1.4, 185, 0.1))
mid = sum(V.width_at(T, 1.4, 0)) / 2; check('первый удар запасной: сравниваем с серединой ширины', near(1.4, 0, mid, R.DEFAULT) and not near(1.4, 0, mid + 0.05, R.DEFAULT))
check('запасная точка переигровки — соседняя грань', [R.second_default(dict(direction=a))['direction'] for a in (0, 30, 44, 45, 90, 200, 270, 314, 315, 350, 360)] == [90, 90, 90, 180, 180, 270, 0, 0, 90, 90, 90] and R.second_default(R.DEFAULT)['height'] == 1.4)
E = S.env('x', R.second_default(R.DEFAULT), (0, 0, 0)); check('движок получает направление запасного удара', E['STRIKE'] == 'default,90' and S.env('x', R.DEFAULT, (0, 0, 0))['STRIKE'] == 'default,0'); check('прошлая точка сказана модели', 'height 1.4 m, direction 0 degrees, offset' in R.first_text(R.DEFAULT, T) and 'default point' in R.first_text(R.DEFAULT, T))
for x in ('strikes', 'results', 'sim', 'rematch'): shutil.rmtree(R.W(x), ignore_errors=True)
for x in C.STAGES: shutil.rmtree(R.W('runs', x), ignore_errors=True)
S.halves = halves0; bank['posts'].clear(); bank['bodies'].clear(); bank['bal'] = 1000.0; calls.clear(); seen = {}
def fake2(design, strike, jit, lv, out):
    s = os.path.basename(design)[:-5]; again = '_rematch' in out; seen.setdefault((s, again), strike); v = HOLD[s, again] if (s, again) in HOLD else HOLD.get(s, 60); return lv <= v
S.level = fake2; HOLD.clear(); HOLD.update({'deepseek': 60, 'grok': 60, ('deepseek', True): 12, ('grok', True): 12.5, 'textbook': 60, 'claude': 60, ('textbook', True): 60, ('claude', True): 60, 'gpt': 20, 'kimi': 21})
R.CAP = 200.0; check('переигровка без первых испытаний не начинается', 'переигровки нет' in go('quarter_rematch'))
script.update(deepseek=[hit(1.6, 0, 0), hit(1.62, 0, 0), hit(1.55, 0, 0, 9)], grok=[hit(1.2, 45, 0), hit(1.2, 50, 0), hit(1.2, 45.0, 0.02)], claude=[hit(1.4, 0, 0), hit(1.4, 90, 0)], gpt=[hit(1.3, 180, 0)], kimi=[hit(1.2, 0, 0)])
R.CAP = R.spent() + 15; check('остатка на круг хватает, а на круг с переигровкой нет — круг не начат', sum(R.worst_round('quarter').values()) < 15 < R.need('quarter') and 'остатка' in go('quarter') and not bank['posts']); R.CAP = 200.0
check('первые удары собраны', go('quarter') == ''); S.main('quarter', 4); check('60 : 60 — итога нет, названа только нужная пара', not R.ex('results', 'quarter.json') and json.loads(R.rw('rematch', 'quarter.json'))['pairs'] == [['deepseek', 'grok'], ['textbook', 'claude']])
S.main('quarter', 4); check('без новых ударов испытания ждут', not R.ex('results', 'quarter.json')); bank['posts'].clear(); bank['bodies'].clear(); w = R.worst_round('quarter_rematch'); check('деньги: в переигровке считаются только её модели', set(w) == {'deepseek', 'grok', 'claude'} and R.worst_rematch('quarter_rematch') == 0)
check('переигровка собрана, TEXTBOOK и чужие дуэли не спрашивали', go('quarter_rematch') == '' and set(bank['posts']) == {'deepseek', 'grok', 'claude'}); r1 = {b['model'].split('/')[0]: b['messages'][0]['content'] for b in bank['bodies'][::-1]}
check('модель знает свой прошлый удар и итог, но не соперника', 'height 1.6 m, direction 0 degrees, offset 0.000 m. **The tower survived all 60 levels.**' in r1['deepseek'] and not any(n.lower() in t.lower() for t in r1.values() for n in ('claude', 'grok', 'gemini', 'gpt', 'qwen', 'kimi', 'deepseek', 'textbook')))
check('лимит переигровки 32 000, попыток две', all(b['max_tokens'] == 32000 for b in bank['bodies']) and bank['posts'].count('grok') == 2 and 'too close to your first' in req('quarter_rematch', 'grok', 2)[-1]['content'])
k = json.loads(R.rw('strikes', 'quarter_rematch', 'grok.json')); check('два негодных ответа — середина соседней грани на 1,4 м', k['default'] and k['direction'] == 180 and k['height'] == 1.4 and k['offset'] is None)
S.main('quarter', 4); Q = json.loads(R.rw('results', 'quarter.json'))['duels']; check('переигровка решила дуэль новым счётом, первый сохранён', Q[0]['rematch'] and Q[0]['winner'] == 'grok' and Q[0]['decided_by'] == 'half level' and Q[0]['sides']['grok']['first']['runs'] == [60, 60, 60] and Q[0]['sides']['deepseek']['runs'] == [12, 12, 12])
check('снова 60 : 60 — меньше дерева, второй переигровки нет', Q[1]['rematch'] and Q[1]['decided_by'] == 'less wood'); check('TEXTBOOK во второй раз бьёт в соседнюю грань', seen['claude', True].get('default') and seen['claude', True]['direction'] == 90 and seen['claude', False]['direction'] == 0); check('дуэль без 60 : 60 не переигрывалась', 'rematch' not in Q[3] and Q[3]['winner'] == 'kimi' and ('gpt', True) not in seen)
check('после переигровки ledger и ключ сходятся', abs(R.unexplained()) < 1e-6); p1 = R.prompt_tower(R.MODELS[0]); check('о переигровке все знают заранее', 'there is one rematch' in p1 and 'there is one rematch' in R.prompt_strike(R.MODELS[0], T) and 'This is a rematch' not in R.prompt_strike(R.MODELS[0], T) and not any(c in R.prompt_strike(R.MODELS[0], T, old) for c in ('{first}', '{again}', '{default_direction}')))

print('\n=== НИЧЬИ'); t = lambda s, r, l=10.0, k=50, h=(0, 0, 0): dict(slug=s, runs=r, length_m=l, sticks=k, half=list(h)); D = lambda a, b: C.decide(a, b, C.SLUGS)
check('счёт — средний из трёх, а не среднее арифметическое', D(t('gpt', [5, 6, 30]), t('kimi', [7, 7, 7])) == ('kimi', 'level')); check('без половинной ступени ничья не решается', C.decide(dict(t('gpt', [5, 5, 5]), half=None), dict(t('kimi', [5, 5, 5]), half=None), C.SLUGS) == (None, 'half'))
check('половинная: два из трёх', D(t('gpt', [5, 5, 5], h=(1, 1, 0)), t('kimi', [5, 5, 5], h=(1, 0, 0))) == ('gpt', 'half level')); check('дерево — точная длина', D(t('gpt', [5, 5, 5], 10.004), t('kimi', [5, 5, 5], 10.001)) == ('kimi', 'less wood'))
check('число реек', D(t('gpt', [5, 5, 5], k=40), t('kimi', [5, 5, 5])) == ('gpt', 'fewer sticks')); check('сумма трёх прогонов', D(t('gpt', [4, 5, 5]), t('kimi', [5, 5, 6])) == ('kimi', 'sum of three runs')); check('полная ничья — место в жребии', D(t('kimi', [5, 5, 5]), t('gpt', [5, 5, 5])) == ('gpt', 'draw position'))
R.save(dict(duels=[dict(winner=None), dict(winner='gpt'), dict(winner='qwen'), dict(winner=None)]), 'results', 'quarter.json'); check('обе башни пары не сданы — следующий проходит без боя', [p for p in R.duels('semi')] == [(None, 'gpt'), ('qwen', None)])
print('\n=== СТУПЕНИ ПАРАЛЛЕЛЬНО'); S.level = lambda d, s, j, lv, o: lv not in (7, 9, 5 if j[0] else 99); check('считается первый провал, а не последний', S.ladders([(0, 0, j, 'x') for j in S.JIT], 6) == [6, 4, 4])
shutil.rmtree(os.environ['WORK']); print(f'\nВСЕ ПРОВЕРКИ ПРОШЛИ: {n_ok}')
