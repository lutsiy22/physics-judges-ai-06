"""Поддельная сеть для пробных запусков: ни одного запроса наружу, ответы и списания выдуманные, всё остальное настоящее. Кто в пробах ошибается и кто выигрывает — выдумано и ничего не говорит о моделях."""
import io, json, os, tempfile, time, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); os.environ.setdefault('WORK', tempfile.mkdtemp(prefix='ep06_')); os.environ.pop('OPENROUTER_API_KEY', None)
import run_round as R
R.MOCK = True; R.time = type('T', (), dict(time=time.time, strftime=time.strftime, sleep=staticmethod(lambda s: None))); bank = dict(usage=100.0, bal=100.0, posts=[], bodies=[]); script = {}
def tower(t):
    d = json.load(open(os.path.join(HERE, 'test_towers', t + '.json'), encoding='utf-8')); d['explanation'] = 'test tower'; d['weak_spot'] = dict(height=1.6, direction=0, offset=0.0, reason='The upper joints bend first.'); return d
js = lambda d: 'Here it is.\n```json\n' + json.dumps(d) + '\n```'
def hit(z, d, o, lv=10, why='One leg there carries the bending of the whole upper half.'): return js(dict(height=z, direction=d, offset=o, falls_at_level=lv, reason=why))
def post(body):
    b = json.loads(body); m = next(m for m in R.MODELS if m['id'] == b['model']); s = m['slug']; bank['posts'].append(s); bank['bodies'].append(b); a = script[s].pop(0); lim = b['max_tokens']
    assert lim in (64000, 32000) and b['provider'] == dict(only=[m['provider']], allow_fallbacks=False)
    if a == '429': raise urllib.error.HTTPError('', 429, 'x', {}, io.BytesIO(b''))
    if a == 'drop': raise ConnectionResetError()
    if a == 'drop_paid': bank['usage'] += 0.1; raise ConnectionResetError()
    fin, n = 'stop', 9000
    if a.startswith('LIMIT'): a, fin, n = a[5:], 'length', lim
    elif a.startswith('OVER'): a, n = a[4:], lim + 9000                                  # провайдер не применил лимит, модель закончила сама
    elif a == 'CUT': a, fin, n = '', 'length', lim // 3
    cost = n * m['out'] / 1e6; bank['usage'] += cost; bank['bal'] -= cost
    return dict(id='x', choices=[dict(message=dict(content=a), finish_reason=fin)], usage=dict(cost=cost, prompt_tokens=1000, completion_tokens=n), provider='mock')
def forbidden(*a, **k): raise AssertionError('сеть запрещена')
R.api = forbidden; R.post = post; R.key_usage = lambda: bank['usage']; R.balance = lambda: bank['bal']
def go(stage):
    try: R.run(stage); return ''
    except R.Stop as e: print('СТОП:', e); return str(e)
