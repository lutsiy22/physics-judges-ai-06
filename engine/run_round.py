"""Запросы к моделям через OpenRouter (выпуск 06, дуэль).
python run_round.py --dry-run            — моделям ничего не отправляет: цены, прогноз и худший случай по кругам, примеры заданий
python run_round.py towers|quarter|semi|final --check   — хватит ли денег на круг; запросов к моделям нет
python run_round.py quarter_rematch|semi_rematch|final_rematch --check|--go — переигровка дуэлей, где обе башни выдержали все 60 ступеней
python run_round.py towers|quarter|semi|final --go      — платный круг. Без --go не запускается. Прерванный круг продолжается с того же места.
Порядок: towers → draw.json (жребий, можно и раньше) → quarter → simulate.py quarter → semi → simulate.py semi → final → simulate.py final.
Деньги: круг начинается, только если остатка до CAP ($30) и баланса OpenRouter хватает на худший случай ВСЕГО круга вместе с возможной переигровкой. Правила сбоев — в RULES.md."""
import http.client, json, os, sys, time, urllib.error, urllib.request
from validate import R, clean, extract_json, forecast, stats, validate, validate_strike, same_strike, weak_spot, width_at
from bracket import BLOCK, STAGES, draw, pairs

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('WORK', HERE); CAP = 30.0; MOCK = False   # MOCK включают только пробные запуски
W = lambda *p: os.path.join(WORK, *p)
rd = lambda *p: open(os.path.join(HERE, *p), encoding='utf-8').read()
rw = lambda *p: open(W(*p), encoding='utf-8').read()
ex = lambda *p: os.path.exists(W(*p))
def save(x, *p):
    os.makedirs(os.path.dirname(W(*p)), exist_ok=True)
    with open(W(*p) + '.tmp', 'w', encoding='utf-8', newline='\n') as f: f.write(x if isinstance(x, str) else json.dumps(x, indent=1, ensure_ascii=False))
    os.replace(W(*p) + '.tmp', W(*p))
MODELS = json.loads(rd('models.json')); LEDGER = W('runs', 'ledger.json')
DEFAULT = dict(height=1.4, direction=0, offset=None, default=True)                  # запасной удар и удар TEXTBOOK: середина ширины башни
def second_default(old): return dict(DEFAULT, direction=(int((old['direction'] % 360) / 90 + 0.5) + 1) * 90 % 360)      # запасной удар переигровки: середина грани, соседней с той, куда бил первый
base = lambda stage: stage.replace('_rematch', '')
REMATCH = [st + '_rematch' for st in STAGES]                                         # переигровка круга: дуэли, где обе башни выдержали все 60 ступеней
NO_TEXT = '(no complete answer)'

def fill(t, **k):                                                  # .replace, а не .format: в тексте есть фигурные скобки JSON
    for a, b in k.items(): t = t.replace('{' + a + '}', str(b))
    return t
def parts(): return dict(strike=rd('part_strike.md').strip(), duel=rd('part_duel.md').strip())
def limit(m, stage): return m['limit_tower'] if stage == 'towers' else m['limit_strike']
def prompt_tower(m): return fill(rd('prompt_tower.md'), **parts(), limit=m['limit_tower'], max_nodes=R['max_nodes'], max_members=R['max_members'])
def first_text(old, tower):
    o = old['offset'] if old['offset'] is not None else sum(width_at(tower, old['height'], old['direction'])) / 2
    return f"height {old['height']:g} m, direction {old['direction']:g} degrees, offset {o:.3f} m" + (' (the default point, because your answers could not be used)' if old.get('default') else '')
def prompt_strike(m, tower, old=None):
    again = '\n\n' + fill(rd('part_rematch.md').strip(), first=first_text(old, tower)) if old else ''
    q = stats(tower); return fill(rd('prompt_strike.md'), again=again, default_direction=second_default(old)['direction'] if old else 0, **parts(), limit=m['limit_strike'], sticks=q['sticks'], length=f"{q['length_m']:.2f}", roof_z=f"{q['height_m']:.3f}", blueprint=json.dumps({k: tower[k] for k in ('nodes', 'members', 'roof')}))

# ---------------------------------------------------------------- сетка
def order():
    d = json.loads(rw('draw.json')); assert d['block'] == BLOCK and d['order'] == draw(d['hash']), 'draw.json не совпадает со жребием из хеша блока'; return d['order']
def tower_of(s): return clean(json.loads(rd('reference', 'textbook.json'))) if s == 'textbook' else json.loads(rw('designs', s + '.json'))['tower'] if ex('designs', s + '.json') else None
def duels(stage):
    res = {st: [d['winner'] for d in json.loads(rw('results', st + '.json'))['duels']] for st in STAGES[:STAGES.index(stage)]}; return pairs(order(), stage, res)
def jobs(stage):
    """Кого и о чём спрашиваем: [(модель, чертёж соперника или None, первый удар в переигровке или None)]. TEXTBOOK не спрашиваем; если соперника или своей башни нет — удар не нужен."""
    if stage == 'towers': return [(m, None, None) for m in MODELS]
    if not ex('draw.json'): raise Stop('жребия ещё нет: круг начинается только после draw.json')
    out = []; M = {m['slug']: m for m in MODELS}
    for m in MODELS:
        if not (ex('designs', m['slug'] + '.json') or ex('runs', 'towers', m['slug'], 'NO_TOWER')): raise Stop('круг башен не закончен: ' + m['label'])
    if stage in REMATCH:
        if not ex('rematch', base(stage) + '.json'): raise Stop('переигровки нет: сначала simulate.py ' + base(stage))
        return [(M[x], tower_of(y), json.loads(rw('strikes', base(stage), x + '.json'))) for a, b in json.loads(rw('rematch', base(stage) + '.json'))['pairs'] for x, y in ((a, b), (b, a)) if x != 'textbook']
    for a, b in duels(stage):
        if a and b and tower_of(a) and tower_of(b): out += [(M[x], tower_of(y), None) for x, y in ((a, b), (b, a)) if x != 'textbook']
    return out

def ledger(): return json.load(open(LEDGER, encoding='utf-8')) if os.path.exists(LEDGER) else []
def spent(): return sum(x.get('cost') or 0 for x in ledger())
def call_cost(m, chars, lim): return (chars * m['in'] + max(m.get('worst_out', 0), lim) * m['out']) / 1e6              # с запасом: токенов в промпте не больше, чем знаков
class Stop(Exception): """Раунд останавливаем и пишем человеку."""

# ---------------------------------------------------------------- сеть (test_path.py подменяет эти три функции)
def api(path, body=None, timeout=60):
    req = urllib.request.Request('https://openrouter.ai/api/v1/' + path, data=body, headers={'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json', 'X-Title': 'Physics Judges AI'})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.load(r)
def key_usage(): return float(api('key')['data']['usage'])                                                       # всего списано по этому ключу, $
def balance(): d = api('credits')['data']; return float(d['total_credits']) - float(d['total_usage'])
def post(body): return api('chat/completions', body, 2700)
NET = (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError, json.JSONDecodeError)     # HTTPError — тоже URLError, ловим его раньше

# ---------------------------------------------------------------- сверка расхода: ключ OpenRouter против ledger
TOL = 0.0005
def unexplained():
    """Сколько списано по ключу с начала выпуска сверх того, что записано в ledger."""
    if not os.path.exists(W('runs', 'key_start.json')): save(dict(usage=key_usage(), at=time.strftime('%Y-%m-%d %H:%M:%S')), 'runs', 'key_start.json')
    return key_usage() - json.loads(rw('runs', 'key_start.json'))['usage'] - spent()
def reconcile(quiet=0):
    """Ждём, пока ключ и ledger сойдутся, и ещё quiet секунд смотрим, не придёт ли запоздалое списание. Лишнее списание — остановка."""
    calm = 0
    for _ in range(90):                                                                                           # не дольше 30 минут
        try: d = unexplained()
        except NET as e: print('  расход ключа не читается:', type(e).__name__, flush=True); time.sleep(20); continue
        if d > TOL: raise Stop(f'по ключу списано на ${d:.4f} больше, чем в ledger: оплаченный запрос потерян. Повтора нет, нужен человек')
        if d >= -TOL:
            if calm >= quiet: return
            calm += 20
        time.sleep(20)
    raise Stop('расход ключа и ledger не сошлись за 30 минут, нужен человек')

def broken(m, resp, lim):
    """Ответ с деньгами, но оборванный провайдером, а не моделью: ошибка внутри ответа или обрыв по длине раньше нашего лимита."""
    c = resp['choices'][0]; n = (resp.get('usage') or {}).get('completion_tokens') or 0
    if c.get('error') or c.get('finish_reason') == 'error': return 'ошибка провайдера внутри ответа'
    if c.get('finish_reason') == 'length' and n < 0.98 * lim: return f'обрыв на {n} токенах при лимите {lim}'
def call(m, messages, tag, rest, lim):
    """Один ответ модели. Сбой провайдера — сверка расхода и повтор, попытка модели не тратится. None — провайдер так и не ответил."""
    body = json.dumps(dict(model=m['id'], messages=messages, max_tokens=lim, usage=dict(include=True), provider=dict(only=[m['provider']], allow_fallbacks=False))).encode()
    for k, wait in enumerate((30, 60, 120, 240, 480, 0), 1):
        reconcile(); t0 = time.time(); quiet = 0
        try:
            resp = post(body)
            if not resp.get('choices'): raise ConnectionError(str(resp.get('error'))[:200])
            u = resp.get('usage') or {}; c = resp['choices'][0]; bad = broken(m, resp, lim); L = ledger()
            if u.get('cost') is None: save(resp, 'runs', 'no_cost', tag.replace('/', '_') + f'_{k}.json'); raise Stop(f'{tag}: ответ пришёл без стоимости, сохранён в runs/no_cost, нужен человек')
            L.append(dict(model=m['id'], tag=tag, cost=u['cost'], prompt_tokens=u.get('prompt_tokens'), completion_tokens=u.get('completion_tokens'), finish=c.get('finish_reason'), native_finish=c.get('native_finish_reason'), provider=resp.get('provider'), id=resp.get('id'), seconds=round(time.time() - t0), at=time.strftime('%Y-%m-%d %H:%M:%S'), **(dict(provider_failure=bad) if bad else {})))
            save(L, 'runs', 'ledger.json')
            if not bad: return resp
            save(resp, 'runs', 'provider_failures', tag.replace('/', '_') + f'_{k}.json'); why = bad
            if spent() + rest() > CAP: raise Stop(f'{tag}: оплаченный сбой провайдера, на худший случай остатка раунда уже не хватает')
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429) and e.code < 500: raise Stop(f'{tag}: HTTP {e.code}, это не сбой провайдера: {e.read()[:300]!r}')
            why = f'HTTP {e.code}'
        except NET as e: why = f'обрыв связи ({type(e).__name__})'; quiet = 600                                    # модель могла дописать ответ без нас: ждём запоздалое списание 10 минут
        fails = json.loads(rw('runs', 'failures.json')) if os.path.exists(W('runs', 'failures.json')) else []
        save(fails + [dict(tag=tag, why=why, at=time.strftime('%Y-%m-%d %H:%M:%S'))], 'runs', 'failures.json')
        print(f'  {m["label"]}: сбой провайдера — {why}; сверяю расход' + (f', повтор через {wait} с' if wait else ''), flush=True)
        time.sleep(wait); reconcile(quiet)
    return None

def finished(stage, s): return (ex('designs', s + '.json') or ex('runs', 'towers', s, 'NO_TOWER')) if stage == 'towers' else ex('strikes', stage, s + '.json')
def prompt(stage, m, tower, old): return prompt_tower(m) if stage == 'towers' else prompt_strike(m, tower, old)
def worst_round(stage):
    """Худший случай остатка круга: каждая модель тратит обе попытки до потолка. Уже полученные ответы не считаем."""
    out = {}
    for m, t, old in jobs(stage):
        if finished(stage, m['slug']): continue
        n = len(prompt(stage, m, t, old)); lim = limit(m, stage); have = [ex('runs', stage, m['slug'], f'response_{a}.json') for a in (1, 2)]
        out[m['slug']] = (0 if have[0] else call_cost(m, n, lim)) + (0 if have[1] else call_cost(m, n + 30000, lim))      # вторая попытка читает и законченный первый ответ со списком ошибок
    return out
def worst_rematch(stage):
    """Худший случай возможной переигровки круга: все его дуэли кончились 60 : 60, и каждая модель снова тратит обе попытки до потолка."""
    if stage not in STAGES: return 0
    return sum(call_cost(m, n, limit(m, stage)) + call_cost(m, n + 30000, limit(m, stage)) for m, t, _ in jobs(stage) for n in [len(prompt_strike(m, t, DEFAULT))])
def need(stage): return sum(worst_round(stage).values()) + worst_rematch(stage)
def gate(stage):
    w = need(stage); left = CAP - spent(); bal = balance()
    print(f'круг {stage}: запросов моделям {len(worst_round(stage))}, худший случай ${w:.2f}{' вместе с переигровкой' if stage in STAGES else ''}, потрачено ${spent():.2f}, остаток до ${CAP:.0f} — ${left:.2f}, баланс OpenRouter ${bal:.2f}', flush=True)
    if w > left: raise Stop(f'остатка ${left:.2f} не хватает на худший случай круга ${w:.2f}')
    if w > bal: raise Stop(f'баланса OpenRouter ${bal:.2f} не хватает на худший случай круга ${w:.2f}')

def retry(messages, text, cut, errors, lim, what):
    """Вторая попытка. Законченный негодный ответ возвращаем целиком со списком ошибок. Оборванный на лимите не возвращаем никому, ни строчки: иначе одна модель получила бы свои заметки, а другая нет."""
    tail = f'This is your one remaining attempt. Your whole answer, including reasoning, is again limited to {lim} tokens. Leave tokens for the answer: stop reasoning in time and end with the {what} as one JSON object in a ```json code block.'
    if cut: return messages + [dict(role='assistant', content=NO_TEXT), dict(role='user', content='Your previous answer reached the token limit before it was finished, so it could not be used. ' + tail)]
    return messages + [dict(role='assistant', content=text or NO_TEXT), dict(role='user', content='Your answer cannot be used:\n- ' + '\n- '.join(errors) + '\n\n' + tail)]
def check(stage, text, tower, old=None):
    """→ (данные для записи, ошибки)"""
    try: d = extract_json(text)
    except Exception as e: return None, [f'Could not read a JSON object from your answer ({e}).']
    if stage == 'towers':
        e = validate(d); return (None, e) if e else (dict(name=str(d['name']), explanation=str(d['explanation']), weak_spot=weak_spot(d), tower=clean(d)), [])
    e = validate_strike(d, tower) or (same_strike(dict(d, direction=float(d['direction']) % 360), old, tower) if old else []); return (None, e) if e else (dict(height=float(d['height']), direction=float(d['direction']) % 360, offset=float(d['offset']), default=False, **forecast(d)), [])
def run(stage):
    gate(stage); reconcile(); wait = []
    for m, tower, old in jobs(stage):
        s = m['slug']; d = ('runs', stage, s); lim = limit(m, stage); messages = [dict(role='user', content=prompt(stage, m, tower, old))]
        if finished(stage, s): print(m['label'], '— уже есть результат'); continue
        for attempt in (1, 2):
            if ex(*d, f'response_{attempt}.json'): resp = json.loads(rw(*d, f'response_{attempt}.json'))             # круг продолжается после остановки
            else:
                save(messages, *d, f'request_{attempt}.json'); resp = call(m, messages, f'{stage}/{s}/{attempt}', lambda: need(stage), lim)
                if resp is None: wait.append(m['label']); break
                save(resp, *d, f'response_{attempt}.json')
            c = resp['choices'][0]; text = c['message'].get('content') or ''; cut = c.get('finish_reason') == 'length'; save(text, *d, f'answer_{attempt}.md')
            got, errors = check(stage, text, tower, old)                                                                   # успела дописать JSON до обрыва — ответ годен
            if not errors:
                save(got, *(('designs', s + '.json') if stage == 'towers' else ('strikes', stage, s + '.json'))); print(m['label'], 'OK с попытки', attempt, stats(got['tower']) if stage == 'towers' else {k: got[k] for k in ('height', 'direction', 'offset', 'falls_at_level')}, f'потрачено ${spent():.2f}', flush=True); break
            save('\n'.join((['Cut off at the token limit.'] if cut else []) + errors), *d, f'errors_{attempt}.txt'); messages = retry(messages, text, cut, errors, lim, 'tower' if stage == 'towers' else 'strike')
        else:
            if stage == 'towers': save('\n'.join(errors), *d, 'NO_TOWER'); print(m['label'], 'БАШНИ НЕТ —', errors[0], flush=True)
            else: save(dict(second_default(old) if old else DEFAULT, falls_at_level=None, reason=None), 'strikes', stage, s + '.json'); save('\n'.join(errors), *d, 'DEFAULT_STRIKE'); print(m['label'], 'удара нет, бьём в запасную точку —', errors[0], flush=True)
    reconcile(0 if MOCK else 60); print(f'потрачено ${spent():.4f}, ledger и ключ сошлись')
    if wait: raise Stop('круг не закончен, провайдер не ответил: ' + ', '.join(wait) + '. Попытки этих моделей целы, повторите команду позже')
    print(f'КРУГ {stage} СОБРАН')

# Прогноз для --dry-run: обычный ответ — от половины лимита до полутора лимитов на модель. На проверку денег не влияет, там только худший случай.
def dry():
    t = clean(json.loads(rd('reference', 'textbook.json'))); m0 = MODELS[0]; P = dict(towers=prompt_tower(m0), strike=prompt_strike(m0, t)); big = dict(towers=len(P['towers']), strike=18000)      # с запасом под чертёж из 200 реек
    print('ПРОБНЫЙ ЗАПУСК: запросов к моделям нет. Знаков в заданиях:', {k: len(v) for k, v in P.items()}); F = {}; Q = {}
    for m in MODELS:
        s = m['slug']; i = lambda k: big[k] / 3 * m['in'] / 1e6
        for k, l in (('towers', m['limit_tower']), ('strike', m['limit_strike'])): F[k, s] = (0.5 * l * m['out'] / 1e6 + i(k), 1.5 * l * m['out'] / 1e6 + 1.5 * i(k))
        for k, lim in (('towers', m['limit_tower']), ('strike', m['limit_strike'])): Q[k, s] = call_cost(m, big[k], lim) + call_cost(m, big[k] + 30000, lim)
        print(f"{m['label']:17}{m['in']:>7g} / {m['out']:<6g} башня ${F['towers', s][0]:.2f}–{F['towers', s][1]:.2f}, худшее ${Q['towers', s]:.2f}; удар ${F['strike', s][0]:.2f}–{F['strike', s][1]:.2f}, худшее ${Q['strike', s]:.2f}")
    tot = [0, 0, 0]
    for st, k, n in (('towers', 'towers', 7), ('quarter', 'strike', 7), ('semi', 'strike', 4), ('final', 'strike', 2)):
        a = sorted(F[k, m['slug']][0] for m in MODELS); b = sorted(F[k, m['slug']][1] for m in MODELS); w = sorted(Q[k, m['slug']] for m in MODELS); r = (sum(a[:n]), sum(b[-n:]), sum(w[-n:])); tot = [x + y for x, y in zip(tot, r)]
        print(f'{st:8} запросов до {n}: обычно ${r[0]:.2f}–{r[1]:.2f}, худший случай ${r[2]:.2f}' + ('' if st == 'towers' else f', с переигровкой всех дуэлей ${2 * r[2]:.2f}')); tot[2] += 0 if st == 'towers' else r[2]
    print(f'ВСЕГО: обычно ${tot[0]:.2f}–{tot[1]:.2f}, худший случай ${tot[2]:.2f}; лимит ${CAP:.0f}')
    P['rematch'] = prompt_strike(m0, t, dict(height=1.2, direction=0.0, offset=0.15)); N = dict(towers='башня', strike='удар', rematch='переигровка')
    for k, p in P.items(): save(p, 'примеры', f'задание — {N[k]}.md')

if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if '--dry-run' in a: dry()
        elif a and a[0] in ['towers'] + STAGES + REMATCH and '--check' in a: gate(a[0]); print('ДЕНЕГ ХВАТАЕТ')
        elif a and a[0] in ['towers'] + STAGES + REMATCH and '--go' in a: run(a[0])
        else: print(__doc__)
    except Stop as e: print('СТОП:', e); sys.exit(2)
