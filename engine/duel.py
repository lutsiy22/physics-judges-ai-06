# ВЫПУСК 06, ДУЭЛЬ. Копия движка 05 (disasters.py); добавлены точка и направление удара, половинные ступени. Физика та же, шар тяжелее: 10 кг вместо 5.
# STRIKE="высота,направление,сдвиг" (м, градусы, м) или STRIKE=default[,направление] — середина ширины башни на 1,4 м, направление 0, в переигровке — соседняя грань. JIT="dx,dz,dугол" — сдвиг прицела прогона.
# Направление — куда летит шар: 0 — в сторону +y, 90 — +x, 180 — −y, 270 — −x. Сдвиг — вправо по ходу шара от вертикальной оси x = y = 0.
# Дальше — описание движка 05.
# Выпуск 05: один движок на три бедствия (этап 2 прототипа, 24.12.2026). Старые shake_table.py и impact.py не меняются.
# DESIGN=файл.json DISASTER=quake|ball|rock|none HIT=0|1|2 [LEVELS=1:30] blender -b --factory-startup -P disasters.py -- <out.json>
# quake — ступени подряд в одном прогоне, HIT = фаза тряски (сцена и порядок сборки — как в shake_table.py выпуска 01).
# ball, rock — каждая ступень на новой целой башне, снизу вверх до первого провала (ALL=1 — все заданные ступени).
# Провал: центр крыши ниже 75 % начальной высоты. P_<имя>=число меняет параметр (калибровка).
# FIX=1 (по умолчанию): как только узел разорван и детали разошлись, они снова сталкиваются друг с другом. FIX=0 — как в 01–04.
# До провала включаем только детали с зазором больше 2 мм (толчка нет, счёт не меняется); после провала счёт решён, и расталкиваем всё остальное.
# MEAS=1 — замер прохода деталей друг сквозь друга; TAIL — сколько секунд считать после провала; TRAJ=файл.npz — траектория для рендера.
import bpy, json, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix
E = os.environ; OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
P = dict(fps=60, substeps=20, iters=60, stick=0.03, density=500.0, roof_mass=8.0, thr=0.15, thr_m=0.01, fail=0.75,
         freq=2.0, level_s=6.0, ramp_s=0.5, pga_step=0.1, levels=30,
         ball_r=0.35, ball_m=10.0, rope=6.0, ball_z=1.0, ball_dv=0.12,
         rock_r=0.175, rock_m=3.0, rock_off=0.08, rock_dv=0.21, after=3.0, touch_mm=2.0, free_mm=3.0, apart_mm=1.0, jam_deg=15.0, roof_deg=2.0, free_max=60.0, free_step=1.0)
for k in P:
    if 'P_' + k in E: P[k] = type(P[k])(float(E['P_' + k]))
DIS = E.get('DISASTER', 'ball'); HIT = int(E.get('HIT', 0)); FIX = E.get('FIX', '1') == '1'; MEAS = E.get('MEAS') == '1'
TAIL = float(E.get('TAIL', 0)); TRAJ = E.get('TRAJ'); QUAKE = DIS == 'quake'; G = 9.81
lv_ = E.get('LEVELS', '1:30')
LEVELS = [float(x) if '.' in x else int(x) for x in lv_.split(',')] if ':' not in lv_ else list(range(int(lv_.split(':')[0]), int(lv_.split(':')[1]) + 1))
spec = json.load(open(E['DESIGN'], encoding='utf-8'))
order = sorted(range(len(spec['nodes'])), key=lambda i: tuple(round(v, 4) for v in spec['nodes'][i][::-1]))   # порядок не зависит от ответа модели
new = {o: k for k, o in enumerate(order)}
SK = E.get('STRIKE'); JIT = [float(v) for v in E.get('JIT', '0,0,0').split(',')]
if SK: DIS = 'ball'; QUAKE = False
DEF = bool(SK) and SK.split(',')[0] == 'default'
ST = [1.4, float((SK.split(',') + ['0'])[1]), None] if DEF else [float(v) for v in SK.split(',')] if SK else None
NODES = [spec['nodes'][i] for i in order]; MEM = sorted(tuple(sorted((new[i], new[j]))) for i, j in spec['members'])
ROOF = sorted(new[i] for i in spec['roof'])

def box(name, size, loc):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def rb(o, kind='ACTIVE', mass=1.0, shape='BOX', damp=(0.05, 0.1), kinematic=False):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind)
    r = o.rigid_body; r.collision_shape = shape; r.collision_margin = 0.001; r.use_margin = not QUAKE   # в 01 use_margin не включали
    r.friction = 0.6; r.restitution = 0.0; r.linear_damping, r.angular_damping = damp
    if kind == 'ACTIVE': r.mass = mass
    r.kinematic = kinematic; o.select_set(False); return r
TPL = {}                                                                      # крепления копируем с образца: оператор Blender на каждое пересчитывал всю сцену (90 % времени)
def con(a, b, at, kind, thr):
    if kind not in TPL:
        e = bpy.data.objects.new('J', None); bpy.context.collection.objects.link(e)
        bpy.context.view_layer.objects.active = e; e.select_set(True); bpy.ops.rigidbody.constraint_add(type=kind); e.select_set(False); TPL[kind] = e
    else:
        e = TPL[kind].copy(); bpy.context.collection.objects.link(e)
    e.location = at; c = e.rigid_body_constraint; c.object1, c.object2 = a, b; c.disable_collisions = True
    c.use_override_solver_iterations = True; c.solver_iterations = 80; c.use_breaking = thr is not None
    if thr is not None: c.breaking_threshold = thr
    return e
def joint(a, b, at, k=1.0):
    return [con(a, b, at, 'FIXED', P['thr_m'] * k), con(a, b, at, 'POINT', P['thr'] * k)]

def table_x(t):
    k = int(t // P['level_s']); w = 2 * math.pi * P['freq']; ph = [0.0, 2 * math.pi / 3, 4 * math.pi / 3][HIT]; pga = [round(P['pga_step'] * (i + 1), 2) for i in range(P['levels'])]
    if k >= len(pga):
        u = min(1.0, t - len(pga) * P['level_s']); u = u * u * (3 - 2 * u); return pga[-1] * G / w**2 * (1 - u) * math.sin(w * t + ph), None
    a0 = pga[k - 1] * G / w**2 if k else 0.0; a1 = pga[k] * G / w**2
    u = min(1.0, (t - k * P['level_s']) / P['ramp_s']); u = u * u * (3 - 2 * u); return (a0 + (a1 - a0) * u) * math.sin(w * t + ph), k

# ---------------------------------------------------------------- геометрия: расстояния между брусками и шаром (точные, не «по оси рейки»)
def sphere_gap(c, X, R, H):                                           # расстояние от точки c до брусков (центр X, поворот R, полуразмеры H)
    q = np.abs(np.einsum('nij,ni->nj', R, c - X)) - H
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
def seg_d(X, U, h, a, b):                                             # расстояние между осями реек a и b
    r = X[a] - X[b]; d1, d2 = U[a], U[b]; B = (d1 * d2).sum(1); c = (d1 * r).sum(1); f = (d2 * r).sum(1); den = np.maximum(1 - B * B, 1e-9)
    s = np.clip((B * f - c) / den, -h[a], h[a]); t = np.clip(B * s + f, -h[b], h[b]); s = np.clip(B * t - c, -h[a], h[a])
    return np.linalg.norm(r + d1 * s[:, None] - d2 * t[:, None], axis=1)
def sat(Xa, Ra, Ha, Xb, Rb, Hb):                                      # точный зазор/глубина для двух брусков: >0 — врозь, <0 — глубина прохода
    T = Xb - Xa; ax = [Ra[:, :, i] for i in range(3)] + [Rb[:, :, i] for i in range(3)] + [np.cross(Ra[:, :, i], Rb[:, :, j]) for i in range(3) for j in range(3)]
    g = np.full(len(Xa), -9.0)
    for A in ax:
        n = np.linalg.norm(A, axis=1); ok = n > 1e-4; A = A / np.maximum(n, 1e-9)[:, None]
        v = np.abs((T * A).sum(1)) - (np.abs(np.einsum('ni,nij->nj', A, Ra)) * Ha).sum(1) - (np.abs(np.einsum('ni,nij->nj', A, Rb)) * Hb).sum(1); g = np.where(ok, np.maximum(g, v), g)
    return g
def aim_x(X, R, H):                                                   # шар целит в середину башни на высоте удара, а не в центр стола: иначе башня в углу получает удар вскользь
    ext = (np.abs(R) * H[:, None, :]).sum(2); on = (X[:, 2] - ext[:, 2] < P['ball_z'] + P['ball_r']) & (X[:, 2] + ext[:, 2] > P['ball_z'] - P['ball_r'])
    return round(float((X[on, 0] - ext[on, 0]).min() + (X[on, 0] + ext[on, 0]).max()) / 2, 3) + 0.0 if on.any() else 0.0
def first_touch(X, R, H, x0):                                         # y центра шара при первом касании: шар идёт по +y на высоте ball_z
    f = lambda y: sphere_gap(np.array([x0, y, P['ball_z']]), X, R, H).min() - P['ball_r']
    y = -1.0
    while f(y) > 1e-6 and y < 1.0: y += f(y)                          # шаг не больше зазора: первое касание не проскочить
    return y if y < 1.0 else None

def run(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    TPL.clear(); sc = bpy.context.scene; sc.render.fps = P['fps']; bpy.ops.rigidbody.world_add(); T0 = time.time()
    ang = [0.0, math.pi, math.pi / 2][HIT] if DIS == 'ball' else 0.0          # спереди, сзади, сбоку: поворачиваем башню
    if ST: ang = math.radians(ST[1] + JIT[2]); P['ball_z'] = ST[0] + JIT[1]
    Q = Matrix.Rotation(ang, 3, 'Z'); N = [Q @ Vector(n) for n in NODES]; s = P['stick']
    tsz = (2.6, 1.2) if QUAKE else (4, 4)                                      # стол землетрясения — как в 01
    tbl = box('ShakeTable', (*tsz, 0.45), (0, 0, -0.225)); rb(tbl, 'PASSIVE', kinematic=QUAKE)
    gnd = box('Ground', (60, 60, 2.0), (0, 0, -1.45)); rb(gnd, 'PASSIVE')
    at = {i: [] for i in range(len(N))}; sticks = []; total = 0
    for k, (i, j) in enumerate(MEM):
        d = N[j] - N[i]; L = d.length; total += L
        o = box(f'm{k:03d}', (s, s, max(L - s, 0.01)), (N[i] + N[j]) / 2)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
        rb(o, 'ACTIVE', P['density'] * s * s * L); sticks.append(o); at[i].append(k); at[j].append(k)
    nS = len(sticks); J = []                                                   # J: узел, деталь a, деталь b, связи; деталь nS — крыша
    for i, ob in at.items():
        for a in range(len(ob)):
            for b in range(a + 1, len(ob)): J.append((i, ob[a], ob[b], joint(sticks[ob[a]], sticks[ob[b]], N[i])))
        if N[i].z < 1e-6:
            for o in ob: con(tbl, sticks[o], N[i], 'FIXED', None)              # ноги приклеены намертво, как в 01
    top = [Vector(NODES[i]) for i in ROOF]; c = sum(top, Vector()) / len(top)
    xs = [p.x for p in top]; ys = [p.y for p in top]; rs = (max(xs) - min(xs) + 0.04, max(ys) - min(ys) + 0.04, 0.04)
    roof = box('roof', rs, Q @ (c + Vector((0, 0, s / 2 + 0.02))))
    roof.rotation_mode = 'QUATERNION'; roof.rotation_quaternion = Q.to_quaternion(); rb(roof, 'ACTIVE', P['roof_mass'])
    for i in ROOF:
        for o in at[i]: J.append((i, nS, o, joint(roof, sticks[o], N[i], 3.0)))
    body = sticks + [roof]; H = np.array([[s / 2, s / 2, max((N[j] - N[i]).length - s, 0.01) / 2] for i, j in MEM] + [[r / 2 for r in rs]])
    def pose(objs):
        M = np.array([o.matrix_world for o in objs]); return M[:, :3, 3], M[:, :3, :3]
    bpy.context.view_layer.update(); X, R = pose(body)
    ztop = max(p.z for p in top) + s / 2 + 0.04; hitter = None; t_hit = 0.0; energy = 0; rad = 0; y0 = None; piv = None
    if DIS == 'ball':
        x0 = aim_x(X, R, H)
        if ST: x0 = round((x0 if ST[2] is None else ST[2]) + JIT[0], 4)
        y0 = first_touch(X, R, H, x0)
        if y0 is None: raise SystemExit(f'ОШИБКА: шар не может коснуться башни {spec["name"]}, удар {HIT}')
        h = (P['ball_dv'] * level) ** 2 / (2 * G); energy = P['ball_m'] * G * h; rad = P['ball_r']   # нижняя точка дуги = первое касание
        piv = Vector((x0, y0, P['ball_z'] + P['rope'])); th = math.acos(1 - h / P['rope'])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=24, ring_count=12, location=piv + Vector((0, -P['rope'] * math.sin(th), -P['rope'] * math.cos(th))))
        hitter = bpy.context.active_object; rb(hitter, 'ACTIVE', P['ball_m'], 'SPHERE', (0.0, 0.05))
        pv = box('Pivot', (0.05, 0.05, 0.05), piv); rb(pv, 'PASSIVE'); con(pv, hitter, piv, 'POINT', None)
        t_hit = 0.5 * math.pi * math.sqrt(P['rope'] / G) * 1.05
    elif DIS == 'rock':
        h = (P['rock_dv'] * level) ** 2 / (2 * G); energy = P['rock_m'] * G * h; rad = P['rock_r']; ox = [0, -1, 1][HIT] * P['rock_off']
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=24, ring_count=12, location=(c.x + ox, c.y, ztop + rad + h))
        hitter = bpy.context.active_object; rb(hitter, 'ACTIVE', P['rock_m'], 'SPHERE', (0.0, 0.05)); t_hit = math.sqrt(2 * h / G)
    if QUAKE:
        frames = int(P['levels'] * P['level_s'] * P['fps']) + P['fps']
        for f in range(1, frames + 1): tbl.location.x = table_x((f - 1) / P['fps'])[0]; tbl.keyframe_insert('location', index=0, frame=f)
    else: frames = int((t_hit + (P['after'] if DIS != 'none' else 6.0) + TAIL) * P['fps'])
    sc.frame_start, sc.frame_end = 1, frames
    w = sc.rigidbody_world; w.substeps_per_frame = P['substeps']; w.solver_iterations = P['iters']
    w.point_cache.frame_start, w.point_cache.frame_end = 1, frames; bpy.context.view_layer.update()
    X, R = pose(body); ja = np.array([j[1] for j in J]); jb = np.array([j[2] for j in J]); jn = np.array([N[j[0]] for j in J])
    pa = np.einsum('nij,ni->nj', R[ja], jn - X[ja]); pb = np.einsum('nij,ni->nj', R[jb], jn - X[jb])
    groups = {}
    for k in range(len(J)): groups.setdefault((J[k][1], J[k][2]), []).append(k)
    sa, sb = -np.sign(pa[:, 2]), -np.sign(pb[:, 2])
    rq0 = np.einsum('nji,njk->nik', R[ja], R[jb]); waiting = dict(groups); freed = set(); age = {}; brk = np.zeros(len(J), bool); apart = brk.copy(); dmax = np.zeros(len(J)); jammed = {}; njam = 0; aprev = None; glued = np.array([min(N[i].z, N[j].z) < 1e-6 for i, j in MEM] + [False])
    IA, IB = np.triu_indices(nS, 1); adj = {(min(a, b), max(a, b)) for a, b in groups}; isadj = np.array([(a, b) in adj for a, b in zip(IA, IB)]) if MEAS else None
    pen = {}; hang = {}; Xp = None; vmax = 0.0; ke = []
    def note(kind, depth, f, who):
        r = pen.setdefault(kind, dict(max_mm=0.0, frames=0, last=0)); mm = round(float(depth) * 1000, 1)
        if mm > 5: r.setdefault('pairs', {}).setdefault(str(who), []).append((f, mm))
        if mm > r['max_mm']: r.update(max_mm=mm, t=round((f - 1) / P['fps'], 2), who=who)
        if mm > 5 and r['last'] != f: r['frames'] += 1; r['last'] = f
    rz0 = X[nS][2]; broken = {}; fail = None; fail_lv = None; near = 9.0; zmin = 9.0; stop = frames; tr = []; sway = {}
    for f in range(1, frames + 1):
        sc.frame_set(f); t = (f - 1) / P['fps']; lvl = table_x(t)[1] if QUAKE else None
        check = not QUAKE or f % 6 == 0                                       # землетрясение 01 проверяло провал 10 раз в секунду
        X, R = pose(body); z = X[nS][2]; zmin = min(zmin, z); hp = np.array(hitter.matrix_world.translation) if hitter else None
        if hitter is not None: near = min(near, float(sphere_gap(hp, X, R, H).min()) - rad)
        d = np.linalg.norm(np.einsum('nij,nj->ni', R[ja], pa) + X[ja] - np.einsum('nij,nj->ni', R[jb], pb) - X[jb], axis=1); brk |= d > 0.02; apart |= d * 1000 > P['apart_mm']; dmax = np.maximum(dmax, d)
        if TRAJ: tr.append((X.copy(), R.copy(), brk.copy(), hp, tbl.matrix_world.translation.x))
        if check:
            for k in np.nonzero(brk)[0]:
                i = J[k][0]
                if i not in broken and (not QUAKE or lvl is not None): broken[i] = dict(t=round(t, 2), level=lvl + 1 if QUAKE else level, node=order[i], xyz=[round(v, 3) for v in NODES[i]], roof_joint=i in ROOF)
            if QUAKE and lvl is not None and fail is None: sway[lvl + 1] = round(float(max(sway.get(lvl + 1, 0), abs(X[nS][0] - tbl.matrix_world.translation.x - (Q @ c).x) * 1000)), 1)
            if fail is None and z < P['fail'] * rz0:
                fail = round(t, 3); fail_lv = lvl + 1 if QUAKE and lvl is not None else level; stop = min(frames, f + int(TAIL * P['fps']))
        if FIX and waiting:                                                    # разорванные и разошедшиеся детали снова видят друг друга
            rq = np.einsum('nji,njk->nik', R[ja], R[jb]); bent = np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', rq, rq0) - 1) / 2, -1, 1)))
            pin = (ja == nS) & (bent > P['roof_deg'])                          # крыша держится на шарнире: рейка под ней уже не должна входить в плиту
            cand = [g for g, ks in waiting.items() if (apart[ks] | (pin[ks] & (fail is not None))).all()]
            if cand:
                a = np.array([g[0] for g in cand]); b = np.array([g[1] for g in cand]); g_ = sat(X[a], R[a], H[a], X[b], R[b], H[b])
                for g, gap in zip(cand, g_):
                    age[g] = age.get(g, 0) + (fail is not None)
                    lim = 2.0 if fail is None else -min(P['free_mm'] + P['free_step'] * age[g], P['free_max'])   # до провала — только полностью разошедшиеся: иначе расталкивание ломает стоящую башню
                    if gap * 1000 > lim:
                        for k in waiting.pop(g):
                            for n_, e in enumerate(J[k][3]):
                                live = n_ == 1 and not apart[k]                # целый шарнир крыши остаётся: пересобираем его в текущем положении
                                if live: e.location = Vector(R[ja[k]] @ pa[k] + X[ja[k]])
                                e.rigid_body_constraint.enabled = live; e.rigid_body_constraint.disable_collisions = False
                        freed.add(g)
        if FIX and fail is not None and P['jam_deg'] > 0:                                           # рейки сложились на целом шарнире: упёрлись и дальше друг в друга не входят
            ua = sa[:, None] * R[ja][:, :, 2]; ub = sb[:, None] * R[jb][:, :, 2]; an = np.degrees(np.arccos(np.clip((ua * ub).sum(1), -1, 1))); an[ja == nS] = 180
            nxt = an + (an - aprev if aprev is not None else 0); aprev = an
            for k in np.nonzero(~brk & ((an < P['jam_deg']) | (nxt < P['jam_deg'] / 2)))[0]:
                if k in jammed or apart[k]: continue
                jammed[k] = round(t, 2); e = J[k][3][0]; e.location = Vector(R[ja[k]] @ pa[k] + X[ja[k]]); cc = e.rigid_body_constraint; cc.breaking_threshold = P['thr']; cc.enabled = True; cc.disable_collisions = True
            for k in [k for k in jammed if apart[k]]:                          # шарнир всё-таки порвался — упор снимаем
                del jammed[k]; njam += 1
                if (J[k][1], J[k][2]) in waiting: J[k][3][0].rigid_body_constraint.enabled = False
        if MEAS and Xp is not None:
            V = np.linalg.norm(X - Xp, axis=1) * P['fps']; vmax = max(vmax, float(V[:nS].max())); ke.append(round(float((V[:nS] ** 2).mean()), 2))
        Xp = X
        if MEAS and f > 1:
            near_ = seg_d(X, R[:, :, 2], H[:, 2], IA, IB) < 0.0425; a, b, ad = IA[near_], IB[near_], isadj[near_]
            if len(a):
                g_ = -sat(X[a], R[a], H[a], X[b], R[b], H[b])
                for x, y, q, dep in zip(a, b, ad, g_):
                    if dep < 0.001: continue
                    if not q: note('рейка-рейка чужие', dep, f, [int(x), int(y)])
                    elif all(brk[k] for k in groups[(x, y)]): note('рейка-рейка: ' + ('включены' if (x, y) in freed else 'не разошлись'), dep, f, [int(x), int(y)])
            hinge = ~brk & (ja < nS)
            if hinge.any():                                                    # сложились на шарнире почти вплотную: направления от общего узла
                a, b = ja[hinge], jb[hinge]; ua = -np.sign(pa[hinge][:, 2])[:, None] * R[a][:, :, 2]; ub = -np.sign(pb[hinge][:, 2])[:, None] * R[b][:, :, 2]
                cs = (ua * ub).sum(1); m = int(cs.argmax()); an = math.degrees(math.acos(min(1, cs[m]))); L_ = 2 * min(H[a[m]][2], H[b[m]][2])
                hang.setdefault('min_deg', 180.0)
                if an < hang['min_deg']: hang.update(min_deg=round(an, 1), t=round(t, 2), who=[int(a[m]), int(b[m])])
                hang['frames_lt8'] = hang.get('frames_lt8', 0) + (an < 8); hang['pairs_lt8'] = max(hang.get('pairs_lt8', 0), int((cs > math.cos(math.radians(8))).sum()))
            rs_ = np.arange(nS); g_ = -sat(np.repeat(X[nS:nS + 1], nS, 0), np.repeat(R[nS:nS + 1], nS, 0), np.repeat(H[nS:nS + 1], nS, 0), X[:nS], R[:nS], H[:nS])
            for k in np.nonzero(g_ > 0.001)[0]:
                ks = groups.get((nS, int(k)))
                if ks is None or all(brk[ks]): note('крыша-рейка: ' + ('чужая' if not ks else 'включены' if (nS, int(k)) in freed else 'не разошлись'), g_[k], f, int(k))
            ext = (np.abs(R) * H[:, None, :]).sum(2); lowz = X[:, 2] - ext[:, 2]; tx = tbl.matrix_world.translation.x
            n_ = len(X); dt = -sat(np.tile([tx, 0, -0.225], (n_, 1)), np.tile(np.eye(3), (n_, 1, 1)), np.tile([tsz[0] / 2, tsz[1] / 2, 0.225], (n_, 1)), X, R, H)   # точный проход в стол, а не «конец ниже нуля»: рейка может свисать с края
            for k in np.nonzero(~glued & (dt > 0.001))[0]: note('стол', dt[k], f, int(k))
            for k in np.nonzero(lowz < -0.451)[0]: note('земля', -0.45 - lowz[k], f, int(k))
            if hitter is not None:
                g_ = rad - sphere_gap(hp, X, R, H); k = int(g_.argmax())
                if g_[k] > 0.001: note('шар/камень-' + ('крыша' if k == nS else 'рейка'), g_[k], f, k)
                if hp[2] - rad < -0.001 and max(abs(hp[0]) - 2, abs(hp[1]) - 2) < 0: note('шар/камень-стол', rad - hp[2], f, None)
                if piv is not None:
                    pX = (np.array(piv) + hp) / 2; v = np.array(piv) - hp; L_ = np.linalg.norm(v); XX = np.vstack([X[:nS], pX]); UU = np.vstack([R[:nS, :, 2], v / L_]); hh = np.append(H[:nS, 2], L_ / 2)
                    dd = seg_d(XX, UU, hh, np.arange(nS), np.full(nS, nS)); k = int(dd.argmin())
                    if dd[k] < 0.02: note('трос-рейка', 0.02 - dd[k], f, k)
        if f >= stop and fail is not None: break
    touch = hitter is None or near * 1000 <= P['touch_mm']
    if TRAJ:
        os.makedirs(os.path.dirname(os.path.abspath(TRAJ)), exist_ok=True)
        np.savez_compressed(TRAJ, X=np.array([a[0] for a in tr], 'f4'), R=np.array([a[1] for a in tr], 'f4'), brk=np.array([a[2] for a in tr]), hit=np.array([a[3] for a in tr], 'f4') if hitter else np.zeros(0),
                            tx=np.array([a[4] for a in tr], 'f4'), H=H, ja=ja, jb=jb, jnode=np.array([j[0] for j in J]), rad=rad, piv=np.array(piv) if piv else np.zeros(0), fail=fail or -1, fps=P['fps'], ang=ang, dis=DIS, level=level)
    r = dict(level=level, fail_t=fail, touch=bool(touch), gap_min_mm=round(near * 1000, 2), y0=round(y0, 4) if y0 is not None else None, x0=x0 if y0 is not None else None, energy_J=round(energy, 2), roof_z_min=round(float(zmin), 4),
             broken_nodes=len(broken), first_breaks=list(broken.values())[:8], freed=len(freed), sec=round(time.time() - T0, 1), frames=f, length_m=round(total, 2))
    if QUAKE: r.update(level=None, fail_level=fail_lv, sway_mm=sway)
    if MEAS: r.update(pen={k: {a: b for a, b in v.items() if a not in ('last', 'pairs')} | dict(pairs={w: [len(q), q[0][0], q[-1][0], max(m for _, m in q)] for w, q in v.get('pairs', {}).items()}) for k, v in pen.items()}, hinge=hang, vmax=round(vmax, 1), v2_peak=max(ke), jam=len(jammed) + njam, dmax_whole_mm=round(float(dmax[~brk].max() * 1000), 2) if (~brk).any() else None, d_hist=[int(((dmax[~brk] * 1000 > x)).sum()) for x in (1, 2, 5, 10)], never=sum(1 for g, ks in waiting.items() if brk[ks].all()))
    if not touch: print(f'ВНИМАНИЕ: ступень {level}, удар {HIT}: касания нет, зазор {near * 1000:.1f} мм')
    return r
res = []
if QUAKE or DIS == 'none': res.append(run(0))
elif E.get('BISECT'):                                                    # порог делением пополам: lo держит, hi падает
    lo, hi = 0, int(E['BISECT']); mid = int(E.get('START', 12))
    while hi - lo > 1:
        res.append(run(mid)); 
        if res[-1]['fail_t'] is None: lo = mid
        else: hi = mid
        mid = (lo + hi) // 2 if hi < int(E['BISECT']) or lo * 2 >= hi else lo * 2
    LEVELS = [lo]; res.sort(key=lambda r: r['level'])
else:
    for lv in LEVELS:
        res.append(run(lv))
        if res[-1]['fail_t'] is not None and E.get('ALL') != '1': break
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if QUAKE: sv = res[0]['fail_level'] - 1 if res[0]['fail_t'] is not None else P['levels']
else: sv = next((r['level'] - 1 for r in res if r['fail_t'] is not None), LEVELS[-1] if LEVELS else 0)
json.dump(dict(name=spec['name'], disaster=DIS, hit=HIT, strike=ST, default=DEF, jit=JIT, survived=sv, fix=FIX, all_touched=all(r['touch'] for r in res), params=P, levels=res), open(OUT, 'w', encoding='utf-8'), indent=1)
print('RES', os.path.basename(OUT), 'держит', sv, 'касание везде' if all(r['touch'] for r in res) else 'КАСАНИЯ НЕТ', 'сек', round(sum(r['sec'] for r in res)))
