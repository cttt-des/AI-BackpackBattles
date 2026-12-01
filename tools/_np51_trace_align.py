# -*- coding: utf-8 -*-
"""np51 双链对位：oracle rng_log ↔ gd rng_trace，按 np24 三件套对齐并找首分歧"""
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
        kind = kind.split('.')[0]          # randInBox.x/y → randInBox
        rows.append({'kind': KIND_NORM.get(kind, kind), 'a': a, 'b': b, 'val': val,
                     't': t, 'path': path.strip(), 'st': st, 'event': kind == 'EVENT'})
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
                     't': '', 'path': mark, 'st': st, 'event': kind == 'EVENT'})
    return rows

def main():
    ora = load_oracle(sys.argv[1])
    ker = load_kernel(sys.argv[2])
    print('oracle %d 行 | kernel %d 行' % (len(ora), len(ker)))
    # 锚：oracle 第一个非 EVENT 行的 (kind,a,b,val) 在 kernel 中首现（考虑 kind 归一+值等价）
    def key(r):
        try:
            return (r['kind'], float(r['a']) if r['a'] not in ('0', '') else r['a'],
                    float(r['b']) if r['b'] not in ('0', '') else r['b'],
                    float(r['val']) if not r['event'] else r['val'])
        except ValueError:
            return (r['kind'], r['a'], r['b'], r['val'])
    anchor_or = next(i for i, r in enumerate(ora) if not r['event'])
    ak = key(ora[anchor_or])
    anchor_k = next((i for i, r in enumerate(ker) if not r['event'] and key(r) == ak), None)
    if anchor_k is None:
        # 放宽：只对 kind+值
        anchor_k = next((i for i, r in enumerate(ker) if not r['event']
                         and r['kind'] == ora[anchor_or]['kind']
                         and r['val'] == ora[anchor_or]['val']), None)
    print('锚: oracle[%d] %s ↔ kernel[%d]' % (anchor_or, ak, anchor_k))
    if anchor_k is None:
        print('kernel 流中找不到锚——打印 kernel 前几个非装配行：')
        for r in ker[:5]:
            print('  ', r)
        return
    # 从锚起逐行对位（双向 skip ≤12）
    i, j, skip = anchor_or, anchor_k, 0
    last_ok = (i, j)
    while i < len(ora) and j < len(ker):
        ro, rk = ora[i], ker[j]
        if ro['event'] != rk['event']:
            # EVENT 标记行不对齐：skip 少的一侧
            if skip > 12:
                break
            # 前进事件少的一侧到下一个同类
            if ro['event']:
                i += 1
            else:
                j += 1
            skip += 1
            continue
        if ro['event'] and rk['event']:
            if ro['val'] != rk['val'] and ro['kind'] != rk['kind']:
                break
            i += 1; j += 1; skip = 0; last_ok = (i, j)
            continue
        if key(ro) == key(rk):
            i += 1; j += 1; skip = 0; last_ok = (i, j)
            continue
        if skip > 12:
            break
        # 尝试单侧跳一行
        if i + 1 < len(ora) and key(ora[i + 1]) == key(rk):
            i += 1
        elif j + 1 < len(ker) and key(ro) == key(ker[j + 1]):
            j += 1
        else:
            i += 1; j += 1
        skip += 1
    print('对位推进至 oracle[%d/%d] kernel[%d/%d]' % (i, len(ora), j, len(ker)))
    if i < len(ora) and j < len(ker):
        print('★ 首分歧 @ oracle[%d] vs kernel[%d]：' % (i, j))
        for k in range(max(0, i - 3), min(len(ora), i + 3)):
            mark = '>>' if k == i else '  '
            r = ora[k]
            print(' %s O%-4d %-12s (%s,%s)=>%s @t=%s | %s' % (mark, k, r['kind'], r['a'], r['b'], r['val'], r['t'], r['path'][:40]))
        for k in range(max(0, j - 3), min(len(ker), j + 3)):
            mark = '>>' if k == j else '  '
            r = ker[k]
            print(' %s K%-4d %-12s (%s,%s)=>%s | %s' % (mark, k, r['kind'], r['a'], r['b'], r['val'], r['path'][:40]))
    else:
        print('两流对齐到底（无分歧）')

main()
