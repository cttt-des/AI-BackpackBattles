"""Cheap identity preflight before an expensive whole-kind emission;never refresh proofs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

G=Path('native_sim_cpp/static_v1/generator')
sys.path.insert(0,str(G.resolve()))
import late_prepare_policy as L
from source_identifier_projection import cpp_function
p=argparse.ArgumentParser()
p.add_argument('--contract',type=Path,default=G/'host_contract.json')
p.add_argument('--out',type=Path,required=True)
args=p.parse_args()
cache={};failures=[];catalogue=[];counts=dict(whole_file=0,fragment=0,function=0)
def sha_bytes(value):return hashlib.sha256(value).hexdigest()
def actual_path(path):
    given=Path(path)
    if given.is_file():return given.resolve()
    relative=G/given
    if not given.is_absolute() and relative.is_file():return relative.resolve()
    raise FileNotFoundError(path)
def check(expected,actual,location,path,kind):
    counts[kind]+=1
    if expected!=actual:failures.append(dict(location=location,path=path,kind=kind,expected=expected,actual=actual))
def whole(path,expected,location):
    actual=str(actual_path(path))
    if actual not in cache:cache[actual]=sha_bytes(Path(actual).read_bytes())
    check(expected,cache[actual],location,path,'whole_file')
def walk(v,location=''):
    if isinstance(v,dict):
        # These two catalogues record merge-time inputs;the production Python
        # compiler does not consume them. Preserve those historical hashes.
        # Actual included C++ bytes are bound by the managed build archive.
        if location.startswith(('/merged_additional_fragments/','/cpp_member_includes/')):
            if 'path' in v and 'sha256' in v:
                path=str(actual_path(v['path']))
                if path not in cache:cache[path]=sha_bytes(Path(path).read_bytes())
                catalogue.append(dict(location=location,path=v['path'],expected_at_merge=v['sha256'],
                    current=cache[path],changed=cache[path]!=v['sha256']))
            return
        if all(k in v for k in ['path','begin','end','sha256']):
            ref={**v,'path':str(actual_path(v['path']))}
            check(v['sha256'],sha_bytes(L.implementation_fragment(Path('.'),ref).encode()),location,v['path'],'fragment')
        elif 'path' in v and ('marker' in v or 'begin' in v):
            marker=v.get('marker',v.get('begin'))
            # Installation schemas retain the original function identity as
            # provenance and explicitly seal the required installed body.
            # This checker tests freshness;the policy factory authenticates
            # the complete schema and exact before/after installation.
            expected=v.get('installed_sha256',v.get('function_sha256',v.get('sha256')))
            if expected:
                check(expected,sha_bytes(cpp_function(str(actual_path(v['path'])),marker).encode()),location,v['path'],'function')
        elif 'path' in v and 'sha256' in v:
            whole(v['path'],v['sha256'],location)
        for key,value in v.items():
            if (key.startswith('native_sim_cpp/') and isinstance(value,str) and len(value)==64
                    and all(c in '0123456789abcdef' for c in value)):
                whole(key,value,location+'/'+key)
            walk(value,location+'/'+key)
    elif isinstance(v,list):
        for index,value in enumerate(v):walk(value,location+'/'+str(index))
contract_raw=args.contract.read_bytes()
walk(json.loads(contract_raw))
if args.contract.read_bytes()!=contract_raw:
    failures.append(dict(location='/',path=str(args.contract),kind='contract_snapshot',
                         reason='Contract changed during identity check;receipt is not admissible'))
result=dict(status='passed' if not failures else 'failed',contract=str(args.contract),
    checker=dict(path=str(Path(__file__)),sha256=sha_bytes(Path(__file__).read_bytes())),
    contract_sha256=sha_bytes(contract_raw),single_immutable_contract_snapshot=True,counts=counts,whole_file_hashes=cache,
    mismatches=failures,merge_catalogue=catalogue,
    scope='Active proof identity freshness only;merge provenance/include catalogue preserved separately;not Source equivalence or Native acceptance',native_executions=0)
snapshot=args.out.with_suffix('.checker.py')
with snapshot.open('xb') as f:f.write(Path(__file__).read_bytes())
result['checker']['snapshot']=str(snapshot)
with args.out.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
print(json.dumps({k:result[k] for k in ['status','counts','mismatches']}))
sys.exit(bool(failures))
