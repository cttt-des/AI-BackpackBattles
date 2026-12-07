"""Shared workflow helpers: exact whole-file identities and enabled Main policies."""
import hashlib,importlib,json
from pathlib import Path
G=Path('native_sim_cpp/static_v1/generator')
sha=lambda b:hashlib.sha256(b).hexdigest()
encoded=lambda d:(json.dumps(d,indent=2)+'\n').encode()
def read_documents():
    docs={p:json.loads(p.read_bytes()) for p in sorted(G.glob('*.json'))}
    return docs,{str(p.resolve()):sha(p.read_bytes()) for p in docs}
def refresh_references(docs,changes):
    updated=[];history=[]
    def resolve(n):
        p=Path(n);return str((p if p.is_file() else G/p).resolve())
    for path,doc in docs.items():
        touched=[]
        def walk(v,loc=''):
            if loc.startswith(('/merged_additional_fragments/','/cpp_member_includes/')):return
            if isinstance(v,dict):
                if 'path'in v and 'sha256'in v and not any(k in v for k in ('marker','begin')):
                    pair=changes.get(resolve(v['path']))
                    if pair:
                        if v['sha256']not in pair:
                            assert path.name!='host_contract.json',(str(path),loc,v)
                            history.append(dict(path=str(path),location=loc));return
                        if v['sha256']!=pair[1]:v['sha256']=pair[1];touched.append(loc)
                for k,x in v.items():
                    pair=changes.get(resolve(k))if k.startswith('native_sim_cpp/')else None
                    if pair and isinstance(x,str)and len(x)==64:
                        if x not in pair:
                            assert path.name!='host_contract.json',(str(path),loc,k)
                            history.append(dict(path=str(path),location=loc+'/'+k));continue
                        if x!=pair[1]:v[k]=pair[1];touched.append(loc+'/'+k)
                    else:walk(x,loc+'/'+k)
            elif isinstance(v,list):
                for i,x in enumerate(v):walk(x,loc+'/'+str(i))
        walk(doc)
        if touched:updated.append(dict(path=str(path),locations=touched))
    return updated,history
def stabilize_imports(docs,before):
    updates=[];history=[]
    for _ in range(8):
        changes={str(p.resolve()):(before[str(p.resolve())],sha(encoded(d)))for p,d in docs.items()
                 if before[str(p.resolve())]!=sha(encoded(d))}
        touched,old=refresh_references(docs,changes);updates+=touched;history+=old
        if not touched:return updates,history
    raise AssertionError('unstable/cyclic active JSON import identities')
def remake_main_policies(program,cfg,extras=()):
    # Explicit factory signatures preserve the existing policies,including
    # the few policies whose factory deliberately has no contract parameter.
    entries=[
      ('source_origin_policy',None,'make_puzzlebag_policy',True),
      ('affected_nocache_policy','affected_items_nocache','make_policy',False),
      ('steal_stack_policy','steal_stack_consumer','make_policy',True),
      ('ring_bridge_policy','ring_typed_bridge','make_policy',False),
      ('ring_param_policy','ring_param_keys','make_policy',True),
      ('ring_projection_policy','ring_cold_projection','make_policy',False),
      ('bag_null_truth_policy','bag_null_truth_projection','make_policy',True)]
    for stem in ('chainsaw_fraction','priority_steal','source_item_dict','character_reincarnate',
                 'character_tail','water_event_truth','rope_ledger','blinding_idle',
                 'combat_tail','mr_struggles','stamina_capability','spike_inventory','perpetuum'):
        entries.append((stem+'_policy',None,'make_policy',True))
    entries.append(('late_scalar_tail_policy','late_scalar_tail_initialization','make_policy',True))
    entries.extend((stem,None,'make_policy',True) for stem in extras)
    for stem,key,method,with_contract in entries:
        module=importlib.import_module(stem)
        if key is None:key=getattr(module,'POLICY',None)or getattr(module,'PUZZLE_SECTION',None)
        assert key
        if key not in cfg:continue
        cfg[key]=getattr(module,method)(program,cfg) if with_contract else getattr(module,method)(program)
def write_documents(docs,*,before=None):
    planned=[(p,encoded(d),p.read_bytes())for p,d in docs.items()]
    # Check every preimage before the first write. Shared-file writers still
    # coordinate, but a stale snapshot must never silently replace their work.
    if before is not None:
        for p,raw,current in planned:
            if sha(current)not in (before[str(p.resolve())],sha(raw)):
                raise RuntimeError('JSON changed after snapshot;no documents written:'+str(p))
    for p,raw,current in planned:
        if current!=raw:p.write_bytes(raw)
def replace_once(path,old,new):
    path=Path(path);raw=path.read_bytes();a=old.encode();b=new.encode()
    if raw.count(a)==0 and b'\r\n'in raw:
        a=a.replace(b'\n',b'\r\n');b=b.replace(b'\n',b'\r\n')
    assert raw.count(a)==1,(str(path),old)
    path.write_bytes(raw.replace(a,b))
