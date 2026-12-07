"""Canonical Chess getters;reuse the existing strict scalar binding resolver."""
import copy,hashlib,json
import frontend as F
import typed_pass as T
import chess_source_policy as P
import chess_protocol_policy as Q
from card_chain_tables import _binding

def emit(program,compiler,scalar_plan,items,contract):
    if compiler.program is not program:raise T.Unsupported('chess_tables','different Program')
    raw=F.RUNTIME.read_bytes();registry=list(json.loads(raw)['items'].values())
    enabled=contract.get(P.POLICY,{}).get('enabled') is True
    if enabled:
        Q.require_enabled(contract)
        if contract[P.POLICY].get('canonical_field_tables')!=P.FIELD_TABLES:
            raise T.Unsupported('chess_tables','canonical field schema differs')
    rows={}
    for row in items:
        kind=row['item_id']
        if type(kind) is not int or not 0<=kind<len(registry) or kind in rows:
            raise T.Unsupported('chess_tables','invalid selected kind')
        leaf=registry[kind]['script'].removeprefix('res://')
        if row['script']!=leaf or leaf not in program.classes or not isinstance(row['blocked'],list):
            raise T.Unsupported('chess_tables','actual registry/Source row required')
        rows[kind]=row
    closed=[]
    for kind,row in rows.items():
        leaf=row['script']
        if leaf not in P.PIECE_LEAVES and any(row['entries'].get(name) is not None for name in Q.ENTRIES):
            raise T.Unsupported('chess_tables','private Chess entries escaped to a nonfamily leaf')
        if P.PIECE not in program.lineage(leaf) or row['blocked']:continue
        if not enabled or leaf not in P.PIECE_LEAVES:
            raise T.Unsupported('chess_tables','unproved closed Chess leaf')
        if any(not isinstance(row['entries'].get(name),str) or not row['entries'][name] for name in Q.ENTRIES):
            raise T.Unsupported('chess_tables','closed Chess lacks actual typed Source entries')
        closed.append(kind)
    lines=[];evidence={}
    for table,schema in P.FIELD_TABLES.items():
        values=['nullptr']*len(registry);getters=[]
        key,result=schema['source_field'],schema['result'];cpp=T.cpp_type(contract,result)
        for kind in sorted(closed):
            leaf=rows[kind]['script']
            if leaf not in schema['allowed_leaves']:raise T.Unsupported('chess_tables','getter leaf outside Source authority')
            binding,sources=_binding(program,compiler,scalar_plan,leaf,key,result)
            overlay=dict(contract);overlay['fields']=dict(contract.get('fields',{}));overlay['fields'][key]=binding
            body,value=T.CppEmitter(overlay).expr(T.Value(result,'field',data=key),'    ')
            if value is None:raise T.Unsupported('chess_tables','missing real scalar field value')
            function=T.cpp_name(leaf,'canonical_'+table)
            definition='\n'.join(['template<class Host>',f'inline {cpp} {function}(Host& h, EntityId self) {{',*body,'    return '+value+';','}'])
            lines.append(definition);values[kind]='&'+function+'<Host>'
            getters.append(dict(item_id=kind,leaf=leaf,source_field=key,result=result,binding=copy.deepcopy(binding),
                binding_sources=sources,cpp_name=function,normal_field_emitter_lines=body,normal_field_emitter_result=value,
                function_sha256=hashlib.sha256(definition.encode()).hexdigest()))
        token=T.identifier(table)
        lines.append(f'template<class Host> using ChessField_{token} = {cpp}(*)(Host&, EntityId);')
        lines.append(f'template<class Host> inline constexpr std::array<ChessField_{token}<Host>, {len(values)}> dispatch_{token} = {{')
        lines.extend('    '+', '.join(values[i:i+8])+',' for i in range(0,len(values),8));lines.append('};')
        evidence[table]=dict(source_field=key,result=result,nonnull_kinds=sorted(closed),getters=getters,entries=values)
    header='\n'.join(lines)+'\n'
    return header,dict(schema_version=1,enabled=enabled,registry_sha256=hashlib.sha256(raw).hexdigest(),
        header_sha256=hashlib.sha256(header.encode()).hexdigest(),closed_chess_kinds=sorted(closed),tables=evidence,
        scope='Same accepted scalar fields and normal field emitter;no state mirror or Source body',native_passed=False)
