# -*- coding: utf-8 -*-
"""np51㉛ 链位对位器：把 randf_range/randf 抽换算链值 r=(v-a)/(b-a)，
值精确相等=同一 rng 链位。输出 gd 独有链位（gd 多耗）与 oracle 独有链位（gd 少耗）。
用法: python -X utf8 tools/_np51_chain_align.py <oracle_log> <gd_trace> [start_oracle_idx]
"""
import io, re, sys

KIND_NORM = {'randInBox': 'randf_range', 'randBuffLabelDir': 'randf_range',
             'randBuffLabelPos': 'randf_range', 'randPitch': 'randf_range',
             'roll': 'randf_range'}

def load_oracle(p):
    rows = []
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        # ★ np51㉟：放宽解析（栈格式行尾不定长）——只需 idx kind a b => val @t=t
        m = re.match(r'\s*(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*=>\s*(\S+)\s*@t=(\S+)', ln)
        if not m:
            continue
        idx, kind, a, b, val, t = m.groups()
        path = ''
        kind = kind.split('.')[0]
        kind = KIND_NORM.get(kind, kind)
        if kind not in ('randf_range', 'randf'):
            continue  # randi 离散无法精确换算，跳过
        a, b, v = float(a), float(b), float(val)
        r = v if kind == 'randf' else (v - a) / (b - a)
        rows.append({'i': int(idx), 'kind': kind, 'a': a, 'b': b, 'v': v, 'r': r,
                     't': t, 'path': path.strip()})
    return rows

def load_kernel(p):
    rows = []
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\s*(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', ln)
        if not m:
            continue
        idx, kind, a, b, val, mark, st = m.groups()
        kind = KIND_NORM.get(kind, kind)
        if kind not in ('randf_range', 'randf'):
            continue
        a, b, v = float(a), float(b), float(val)
        r = v if kind == 'randf' else (v - a) / (b - a)
        rows.append({'i': int(idx), 'kind': kind, 'a': a, 'b': b, 'v': v, 'r': r})
    return rows

def main():
    ora = load_oracle(sys.argv[1])
    ker = load_kernel(sys.argv[2])
    gd_start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    or_start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    ker = ker[gd_start:]
    ora = ora[or_start:]
    EPS = 1e-5
    # 双指针链位对齐：值精确相等→配对前进；否则独有
    i = j = 0
    pairs, gd_only, or_only = [], [], []
    while i < len(ora) and j < len(ker):
        if abs(ora[i]['r'] - ker[j]['r']) < EPS:
            pairs.append((ora[i], ker[j]))
            i += 1; j += 1
        else:
            # 前向窗口内找配对（容忍少量连续独有）
            W = 6
            mo = next((d for d in range(0, W) if i + d < len(ora)
                       and abs(ora[i + d]['r'] - ker[j]['r']) < EPS), None)
            mk = next((d for d in range(0, W) if j + d < len(ker)
                       and abs(ora[i]['r'] - ker[j + d]['r']) < EPS), None)
            if mo is not None and (mk is None or mo <= mk):
                or_only.extend(ora[i:i + mo]); i += mo
            elif mk is not None:
                gd_only.extend(ker[j:j + mk]); j += mk
            else:
                or_only.append(ora[i]); gd_only.append(ker[j])
                i += 1; j += 1
    or_only.extend(ora[i:]); gd_only.extend(ker[j:])
    print('oracle randf 抽 %d | gd randf 抽 %d | 配对(同链位) %d' % (len(ora), len(ker), len(pairs)))
    print('\n=== oracle 独有链位 %d 处（gd 少耗）===' % len(or_only))
    for r in or_only[:30]:
        print('  O%-4d %s(%s,%s)=>%-14s r=%.6f t=%s %s' % (r['i'], r['kind'], r['a'], r['b'], r['v'], r['r'], r['t'], r['path'][:40]))
    print('\n=== gd 独有链位 %d 处（gd 多耗）===' % len(gd_only))
    for r in gd_only[:30]:
        print('  K%-4d %s(%s,%s)=>%-14s r=%.6f' % (r['i'], r['kind'], r['a'], r['b'], r['v'], r['r']))

main()
