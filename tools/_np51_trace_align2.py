# -*- coding: utf-8 -*-
"""np51㉛ 对位器 v2：严格逐行对位，输出全部单侧跳行（gd 独有抽）与错位点
用法: python -X utf8 tools/_np51_trace_align2.py <oracle_log> <gd_trace> [限序号]
"""
import io, re, sys

KIND_NORM = {
    'randInBox': 'randf_range', 'randBuffLabelDir': 'randf_range',
    'randBuffLabelPos': 'randf_range', 'randPitch': 'randf_range',
    'pickRandomElement': 'randi_range', 'pickRandomStacks': 'randi_range',
    'pickRandomEngine': 'randi_range', 'flip': 'randi_range', 'roll': 'randf_range',
}

def load_oracle(p):
    rows = []
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\s*(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*=>\s*(\S+)\s*@t=([\d.]+)\s*\|\s*([^|]*)\|\s*st=(\S+)', ln)
        if not m:
            continue
        idx, kind, a, b, val, t, path, st = m.groups()
        kind = kind.split('.')[0]
        rows.append({'kind': KIND_NORM.get(kind, kind), 'a': a, 'b': b, 'val': val,
                     't': t, 'path': path.strip(), 'event': kind == 'EVENT'})
    return rows

def load_kernel(p):
    rows = []
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\s*(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', ln)
        if not m:
            continue
        idx, kind, a, b, val, mark, st = m.groups()
        if kind not in ('randf_range', 'randi_range', 'randf', 'randi', 'EVENT') and kind not in KIND_NORM:
            continue
        rows.append({'kind': KIND_NORM.get(kind, kind), 'a': a, 'b': b, 'val': val,
                     'mark': mark, 'event': kind == 'EVENT'})
    return rows

def key(r):
    try:
        return (r['kind'], float(r['a']), float(r['b']),
                r['val'] if r['event'] else float(r['val']))
    except ValueError:
        return (r['kind'], r['a'], r['b'], r['val'])

def param(r):
    return (r['kind'], r['a'], r['b'])

def main():
    ora = load_oracle(sys.argv[1])
    ker = load_kernel(sys.argv[2])
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    print('oracle %d 行 | gd %d 行' % (len(ora), len(ker)))
    # 锚：oracle 首个非 EVENT 行在 gd 中的 (kind,a,b) 参数+值首现
    a0 = next(i for i, r in enumerate(ora) if not r['event'])
    k0 = next((i for i, r in enumerate(ker) if not r['event'] and key(r) == key(ora[a0])), None)
    if k0 is None:
        print('!! 无精确锚，回退参数锚')
        k0 = next((i for i, r in enumerate(ker) if not r['event'] and param(r) == param(ora[a0])), None)
    print('锚: oracle[%d] ↔ gd[%d]' % (a0, k0))
    i, j = a0, k0
    skips = []   # (oracle_idx, gd_idx, side, rows_skipped, 描述)
    mism = []    # 参数同值不同
    steps = 0
    while i < len(ora) and j < len(ker):
        ro, rk = ora[i], ker[j]
        if ro['event'] and rk['event']:
            i += 1; j += 1
            continue
        if ro['event'] != rk['event']:
            # 一侧是 EVENT：跳 EVENT 少的一侧不记（EVENT 是标记不是抽）
            if ro['event']:
                i += 1
            else:
                j += 1
            continue
        if key(ro) == key(rk):
            i += 1; j += 1
            continue
        if param(ro) == param(rk) and not ro['event'] and not rk['event']:
            mism.append((i, j, ro, rk))
            i += 1; j += 1
            continue
        # 参数不同：找单侧跳行。向前看窗口 30
        W = 30
        # oracle 跳 1..W 行后能与 gd 当前对上？
        adv_o = next((d for d in range(1, W) if i + d < len(ora) and not ora[i + d]['event']
                      and key(ora[i + d]) == key(rk)), None)
        adv_k = next((d for d in range(1, W) if j + d < len(ker) and not ker[j + d]['event']
                      and key(ro) == key(ker[j + d])), None)
        if adv_o is not None and (adv_k is None or adv_o <= adv_k):
            skipped = [ora[i + d] for d in range(adv_o) if not ora[i + d]['event']]
            skips.append(('ORC_SKIP', i, j, adv_o, ro, rk, skipped))
            i += adv_o
        elif adv_k is not None:
            skipped = [ker[j + d] for d in range(adv_k) if not ker[j + d]['event']]
            skips.append(('GD_SKIP', i, j, adv_k, ro, rk, skipped))
            j += adv_k
        else:
            mism.append((i, j, ro, rk))
            i += 1; j += 1
    print('\n=== 单侧跳行 %d 处（=另一侧多出的抽）===' % len(skips))
    for s in skips[:limit]:
        side, oi, kj, n, ro, rk, skipped = s
        tag = 'gd多' if side == 'GD_SKIP' else 'oracle多'
        desc = '; '.join('%s(%s,%s)=>%s[%s]' % (x['kind'], x['a'], x['b'], x['val'],
                        x.get('mark', x.get('path', ''))[:22]) for x in skipped[:4])
        print('%s oracle@%d gd@%d +%d行 | 对位面 O:%s(%s,%s)=>%s K:%s(%s,%s)=>%s | 跳过: %s'
              % (tag, oi, kj, n, ro['kind'], ro['a'], ro['b'], ro['val'],
                 rk['kind'], rk['a'], rk['b'], rk['val'], desc))
    if len(skips) > limit:
        print('… 其余 %d 处省略' % (len(skips) - limit))
    print('\n=== 参数同值不同 %d 处 ===' % len(mism))
    for oi, kj, ro, rk in mism[:limit]:
        print('oracle@%d %s(%s,%s)=>%s | gd@%d %s(%s,%s)=>%s | t=%s mark=%s'
              % (oi, ro['kind'], ro['a'], ro['b'], ro['val'],
                 kj, rk['kind'], rk['a'], rk['b'], rk['val'], ro.get('t', ''), rk.get('mark', '')[:30]))

main()
