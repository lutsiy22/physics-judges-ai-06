"""Жребий, сетка и правила победы в дуэли (выпуск 06).
python bracket.py <хеш блока биткоина BLOCK>  — печатает пары; тот же хеш всегда даёт те же пары. Номер блока записан до фиксации правил.
Жребий: для каждого участника SHA-256 от строки «хеш_блока:имя»; сортируем по возрастанию — это места 1–8. Дуэли: 1–2, 3–4, 5–6, 7–8, затем победители соседних пар."""
import hashlib, re, sys
SLUGS = ['claude', 'deepseek', 'gemini', 'gpt', 'grok', 'kimi', 'qwen', 'textbook']
BLOCK = 982162                                                                        # номер блока; ставится при фиксации, он же в RULES.md
STAGES = ['quarter', 'semi', 'final']; MAX = 60

def draw(block_hash):
    assert re.fullmatch(r'0{16}[0-9a-f]{48}', block_hash), 'нужен хеш блока, как в обозревателе: 64 знака, строчными, с нулями впереди'
    return sorted(SLUGS, key=lambda s: hashlib.sha256(f'{block_hash}:{s}'.encode()).hexdigest())
def pairs(order, stage, results):
    """Пары круга. results — готовые круги {'quarter': [победитель или None, ...], ...}. None — место пустое: обе башни пары не сданы."""
    row = order
    for st in STAGES[:STAGES.index(stage)]: row = results[st]
    return [(row[i], row[i + 1]) for i in range(0, len(row), 2)]
med = lambda v: sorted(v)[1]
def decide(a, b, order):
    """a, b: dict(slug, runs=[3 числа], length_m, sticks, half=[3 × устояла ли на половинной ступени] или None). → (победитель, чем решено) или (None, 'half'), если нужна половинная ступень."""
    A, B = med(a['runs']), med(b['runs'])
    if A != B: return (a if A > B else b)['slug'], 'level'
    if A < MAX:                                                           # обе прошли все 60 — выше шкалы половинной ступени нет
        if not a.get('half') or not b.get('half'): return None, 'half'
        ha, hb = sum(a['half']) >= 2, sum(b['half']) >= 2
        if ha != hb: return (a if ha else b)['slug'], 'half level'
    for k, sign, why in (('length_m', 1, 'less wood'), ('sticks', 1, 'fewer sticks')):
        x, y = a[k], b[k]
        if abs(x - y) > 1e-9: return (a if (x < y) == (sign > 0) else b)['slug'], why
    if sum(a['runs']) != sum(b['runs']): return (a if sum(a['runs']) > sum(b['runs']) else b)['slug'], 'sum of three runs'
    return min((a['slug'], b['slug']), key=order.index), 'draw position'
if __name__ == '__main__':
    o = draw(sys.argv[1])
    for i in range(0, 8, 2): print(f'{i // 2 + 1}: {o[i]} — {o[i + 1]}')
