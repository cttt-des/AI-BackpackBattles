"""Exact Eat-o-matic147 membership; no map value or new runtime primitive."""
import ast
import copy
import json

import frontend as F
import typed_pass as T

POLICY = 'eat_current_membership'
DOMAIN = 'exact147_canAffect_global_primary_current_membership'
LEAF = 'gd_core_items/Exclusive/Eat-o-matic.gd'
CORE = 'gd_core/CoreItem.gd'
CONST = 'gd_core/CoreConst.gd'
METHOD = 'canAffect_global'
FIELD = CORE + '::currentAffectedItems'
HOST_KEY = 'projection::eat_primary_current_contains'
HELPER = 'rule_dynamic_current_affected_contains'
BINDING = {'args': ['item', 'i64'], 'result': 'bool',
           'cpp': 'h.rule_dynamic_current_affected_contains({self}, {arg0}, {arg1})',
           'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
EXPECTED = json.loads(r'''{"source_universe_sha256":"6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c","classes":{"gd_core/CoreItem.gd":{"source_sha256":"c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e","class_ast_sha256":"4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23"},"gd_core/CoreGrid.gd":{"source_sha256":"7a5b537c596f871fbc9bae325ba3f649c741b23608ee9289344624b798b8b8e3","class_ast_sha256":"acd2ce25c7d748bb5b42816a69dcdceca7772812aa18e195c800e7df414177da"},"gd_core/CorruptedArmor.gd":{"source_sha256":"87543c137f8ed0fc2bb975cb12ad627d34b6b9a7dabf3a6571fcf269f98038eb","class_ast_sha256":"468111a1a71c27c9198610124c371619a0be2bf20d5abbe7f9be6342e47a75f5"},"gd_core_items/CorruptedArmor.gd":{"source_sha256":"87543c137f8ed0fc2bb975cb12ad627d34b6b9a7dabf3a6571fcf269f98038eb","class_ast_sha256":"468111a1a71c27c9198610124c371619a0be2bf20d5abbe7f9be6342e47a75f5"},"gd_core_items/Exclusive/SunArmor.gd":{"source_sha256":"38f83817aba82d511b4a183c3b43a34e123ad16f3cbaff96823dc407f2bb99e5","class_ast_sha256":"c36644c872314c52bd4429d3eb794d16a18022be1a392c7db441a2be8d080e25"},"gd_core_items/Exclusive/Eat-o-matic.gd":{"source_sha256":"3c64f28aeb5f442470609657074a109e092f050c1f12643a7316a590400c0568","class_ast_sha256":"0107b0552e34a4faffa870fbebaddb5e9474dbb8fbe224eb32e57ed554221f0d"},"gd_core_items/Item.gd":{"source_sha256":"4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e","class_ast_sha256":"f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972"},"gd_core/CoreConst.gd":{"source_sha256":"a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606","class_ast_sha256":"dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2"}},"reference_owners":["gd_core/CoreItem.gd","gd_core/CoreGrid.gd","gd_core/CorruptedArmor.gd","gd_core_items/CorruptedArmor.gd","gd_core_items/Exclusive/SunArmor.gd","gd_core_items/Exclusive/Eat-o-matic.gd"],"reference_inventory":{"gd_core/CoreItem.gd::setup":"18ec8b20ef6752b5fcc042c67a35abe88c54548702ec47fc7eda34b5617f679e","gd_core/CoreItem.gd::cacheAffectedItemsForCombat":"bef16772cd15f1601e3fea67673089a96a29e5697016e71ef0e9ea9f7eb72c3d","gd_core/CoreItem.gd::addToInventory":"d2a6abac26e05bd9ee0f63187669d43cc33021e4621d994ded6bb86ca61437c4","gd_core/CoreItem.gd::cleanCachedAffectedItems":"ad5c01eac872c7db869ce43802b5c4d3128d04e424041c5246dafe071a3c90d2","gd_core/CoreItem.gd::onItemAdded":"f9d2dd093ea571811905915a35a95ee0da29aa64c4d989a712568d523ffbffc9","gd_core/CoreItem.gd::onItemRemoved":"e41e7193239b4ccc215be6f5ed86481f91e18784cf5b4e68f64f47cfe81aae86","gd_core/CoreItem.gd::onItemTypeChanged":"e45a93a1abfbe0f0cd1d84764221acc8b177076aecd1466575baf2cb194da9fd","gd_core/CorruptedArmor.gd::reactToItemTypeChange":"34501f7899d48d2a7571d3a4b20b4b9cb8cad66c82e22a689c66d9a97c1f0096","gd_core_items/CorruptedArmor.gd::reactToItemTypeChange":"34501f7899d48d2a7571d3a4b20b4b9cb8cad66c82e22a689c66d9a97c1f0096","gd_core_items/Exclusive/SunArmor.gd::reactToItemTypeChange":"4a157a9d78da032874e67fef41a912ed2b099bca89e4bcc974e0211247d3103d","gd_core_items/Exclusive/Eat-o-matic.gd::canAffect_global":"367979889a4fc48f82e74abd16a4888030cb7e0c93ee8367bb5281230adc32d0"},"resolution":[["gd_core_items","Eat-o-matic","gd_core_items/Exclusive/Eat-o-matic.gd"],["gd_core_items","Item","gd_core_items/Item.gd"],["gd_core","CoreItem","gd_core/CoreItem.gd"],["gd_core","CoreConst","gd_core/CoreConst.gd"],["gd_core_items","CoreConst",null]],"leaf_methods":["canAffect","canAffect_global","onPrepare","combatStart","onChargeReceived","onChargeLeft","onCombatEnd","onShopEntered","stopArmAni","onStateChanged","_readyInit"],"method_ast_sha256":"367979889a4fc48f82e74abd16a4888030cb7e0c93ee8367bb5281230adc32d0","node_path":"$.body[1].branches[0][0]","node_ast_sha256":"8266fa04b7fedbfe5fe0ff763a81d5a001cd89960cdf1f9f95358c19674f3031","field_ast_sha256":"c4981b453ade47d772d01f930fb6001f6a321d44ab88898bd1bcfc9102da1d3c","canonical_calls":{"gd_core/CoreItem.gd::hasType":"ae132aa3685777672c7f6b0cfeeb03ef8521ef6f302ffd2119853f247fedbe10","item::hasType":"569f7d34e91aaac6724d8cf25af18875df0be7b5ee62d472eb51421ee71d89a4","gd_core/CoreItem.gd::onItemAdded":"b211807b8db634d7b0b3e68c0e0338f04bbacc5cf09daf0811786df0063aa7d0","gd_core/CoreItem.gd::onItemRemoved":"5f0c60c324d58f32808c28d2f8b4c49919d1154cca327c90107bd0db23035cb9","gd_core/CoreItem.gd::onItemTypeChanged":"9c56336fc930110c879cf4936508258c5606f81955e53d2202555bb8357963fd","gd_core/CoreItem.gd::cacheAffectedItemsForCombat":"7dc0d5344c8632e30bb77eb7009b16a3776e386d734598c1ca4bd70ba008f5be","gd_core/CoreItem.gd::getAffectedItems":"e474621ce1ffb45f8e48d15f29e102991aa43edba3c487ad5d3930ed74bb3a32","gd_core/CoreItem.gd::canAffect_global":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b"},"old_projection_sha256":"f8bddf97dc0d2433f07d7c050e0bf49fe5b675858664226f65de784b95fa0f62","entry_inventory":{"_readyInit":{"args":[],"result":"void"},"canAffect":{"args":["item"],"native_truth_projection":"numeric_or_null","result":"bool"},"combatStart":{"args":[],"result":"void"},"onChargeLeft":{"args":["charge"],"optional":true,"result":"void"},"onChargeReceived":{"args":["charge"],"optional":true,"result":"void"},"onCombatEnd":{"args":[],"result":"void"},"onPrepare":{"args":[],"result":"void"},"onStateChanged_bool":{"args":["bool"],"dependency_only":true,"method":"onStateChanged","result":"void"},"onStateChanged_f64":{"args":["f64"],"dependency_only":true,"method":"onStateChanged","result":"void"},"onStateChanged_i64":{"args":["i64"],"dependency_only":true,"method":"onStateChanged","result":"void"},"onChargeReceived_item":{"method":"onChargeReceived","args":["item"],"result":"void","optional":true},"onChargeLeft_item":{"method":"onChargeLeft","args":["item"],"result":"void","optional":true}},"runtime_bindings":[{"path":"native_sim_cpp/static_v1/generator/dynamic_type_atoms.inc","sha256":"2417f617ceee5706fc91d08646ae8e9665539ecc4fda09410f8f0123a3ed5ce2"},{"path":"native_sim_cpp/static_v1/generator/host_methods.inc","sha256":"8734d25f97b89c83636b5117a5f3bf35f52f05817df90e871362a6e0546f63fd"},{"path":"native_sim_cpp/static_v1/generator/item_query_atoms.inc","sha256":"60c256f05380b722e1fdc17ae5b4f8fd2f9c6a0968243695998fff7b3e8f313b"},{"path":"native_sim_cpp/static_v1/runtime/affected_array_cache.hpp","sha256":"9c82d931bc9c178f79610283795a47648c3e77ee3f36f5286e87569251d09161"},{"path":"native_sim_cpp/static_v1/runtime/geometry_runtime.hpp","sha256":"7a0a34ca33ad2678f3e145f7ed27e88c579ebf96e33c1b031e0441bff24bbb28"},{"path":"native_sim_cpp/static_v1/runtime/battle_state.hpp","sha256":"35c6f5c63685d77bf76005b9ffcbb46000fb190fe096401fd35c669cbe8c5fd5"},{"path":"backpack_native/gd_core_runtime.json","sha256":"850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e"}],"compiler_constants":["NATIVE_TRUTH_ENTRIES","DYNAMIC_RUNTIME_SIGNATURES","DYNAMIC_NOTIFICATION_ENTRIES"],"compiler_surface":{"NATIVE_TRUTH_ENTRIES":"51d516b157547ac0585858495b8fc7a28b1de781737e81ba1c95426fb729f317","DYNAMIC_RUNTIME_SIGNATURES":"99695453390e926ae2e97147029406028239afa8e6826deea59855ecd9e781d6","DYNAMIC_NOTIFICATION_ENTRIES":"62bee5ddc0ace557b021001fae01b22fcef9802e5eaf001b3562a38c1450020e","callback_dispatch_header":"e2ae62a87cf6bd288f5e6d9127e6a2742adeae20001f071739ab650e223ba8d4","Compiler.callback":"f8b4c0d91d8aa24ec9c76847cae811b80684679d30c960e05fed55e378fc8080","Compiler.require_host_dependencies":"65777892d1c351226607d2227c7cd8e6b5681b14e25120f283042d5fa7c8edd9","Compiler.entry":"3bc9b74b5b5b6c8c379d981769b1725eb0c93216f70fb40bcf7d620ac17d29d2"}}''')


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())


def _compiler_surface():
    """Bind automatic entry/alias/callback producers without a wholefile pin."""
    source = F.ROOT / 'native_sim_cpp/static_v1/generator/compile_rules.py'
    module = ast.parse(source.read_text(encoding='utf-8'))
    result = {}
    for node in module.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in EXPECTED['compiler_constants']:
                    result[target.id] = F.sha(ast.dump(node.value, include_attributes=False).encode())
        if isinstance(node, ast.FunctionDef) and node.name == 'callback_dispatch_header':
            result[node.name] = F.sha(ast.dump(node, include_attributes=False).encode())
        if isinstance(node, ast.ClassDef) and node.name == 'Compiler':
            for fn in node.body:
                if isinstance(fn, ast.FunctionDef) and fn.name in ('entry', 'require_host_dependencies', 'callback'):
                    result['Compiler.' + fn.name] = F.sha(ast.dump(fn, include_attributes=False).encode())
    return result


def operation(node):
    if type(node).__name__ != 'BinExpr' or node.op != 'in':
        return False
    right = node.right
    return (type(node.left).__name__ == 'IdentExpr' and node.left.name == 'item' and
            type(right).__name__ == 'IndexExpr' and
            type(right.recv).__name__ == 'IdentExpr' and right.recv.name == 'currentAffectedItems' and
            F.symbol_path(right.key) == 'CoreConst.Affected.Primary')


def _reference_inventory(program):
    result = {}
    for owner in EXPECTED['reference_owners']:
        info = program.classes.get(owner)
        if info is None:
            raise T.Unsupported(POLICY, 'actual current-set reader/writer class absent:' + owner)
        for fn in info.decl.funcs:
            if any((type(n).__name__ == 'IdentExpr' and n.name == 'currentAffectedItems') or
                   (type(n).__name__ == 'AttrExpr' and n.attr == 'currentAffectedItems') or
                   (type(n).__name__ == 'LitExpr' and n.kind == 'str' and n.val == 'currentAffectedItems')
                   for n, _, _ in F.walk(fn)):
                result[owner + '::' + fn.name] = digest(fn)
    return result


def shape(program):
    # A policy regenerated from changed Source must not authorize a new observer.
    if digest({s: F.sha(text.encode()) for s, text in program.sources.items()}) != EXPECTED['source_universe_sha256']:
        raise T.Unsupported(POLICY, 'complete effective Source universe differs')
    for owner, proof in EXPECTED['classes'].items():
        info = program.classes.get(owner)
        if (info is None or F.sha(program.sources[owner].encode()) != proof['source_sha256'] or
                digest(info.decl) != proof['class_ast_sha256']):
            raise T.Unsupported(POLICY, 'actual Source/class AST differs:' + owner)
    if program.lineage(LEAF) != [LEAF, 'gd_core_items/Item.gd', CORE]:
        raise T.Unsupported(POLICY, 'actual Eat-o-matic MRO differs')
    for tree, name, owner in EXPECTED['resolution']:
        if program.by_tree[tree].get(name) != owner:
            raise T.Unsupported(POLICY, 'canonical tree-local symbol differs:' + name)
    target = program.method(LEAF, METHOD)
    if target is None or target[0] != LEAF or digest(target[1]) != EXPECTED['method_ast_sha256']:
        raise T.Unsupported(POLICY, 'actual owned canAffect_global required')
    fn = target[1]
    if len(fn.params) != 1 or fn.params[0].name != 'item':
        raise T.Unsupported(POLICY, 'actual one Item parameter required')
    found = [(n, path) for n, path, _ in F.walk(fn) if operation(n)]
    if (len(found) != 1 or found[0][1] != EXPECTED['node_path'] or
            digest(found[0][0]) != EXPECTED['node_ast_sha256']):
        raise T.Unsupported(POLICY, 'only actual unique Primary membership node is admissible')
    declaration = program.fields(LEAF).get('currentAffectedItems')
    if (declaration is None or declaration[0] != CORE or
            digest(declaration[1]) != EXPECTED['field_ast_sha256']):
        raise T.Unsupported(POLICY, 'canonical declaring current-set field differs')
    if _reference_inventory(program) != EXPECTED['reference_inventory']:
        raise T.Unsupported(POLICY, 'complete known current-set reader/writer AST inventory differs')
    return found[0][0]


def guard_contract(program, contract):
    """Root must call before Host binding selection, including policy off/missing."""
    owned = {LEAF + '::' + name for name in EXPECTED['leaf_methods']}
    names = set(EXPECTED['leaf_methods'])
    for section in ('fields', 'attributes'):
        for key, row in contract.get(section, {}).items():
            if (key == FIELD or key.endswith('::currentAffectedItems') or
                    key.startswith(LEAF + '::')):
                raise T.Unsupported(POLICY, 'owned/current-set field cannot be Host replaced:' + key)
    for key, wanted in EXPECTED['canonical_calls'].items():
        if digest(contract.get('calls', {}).get(key)) != wanted:
            raise T.Unsupported(POLICY, 'canonical live-set/type/placement primitive differs:' + key)
    if digest(contract.get('current_affected_projection')) != EXPECTED['old_projection_sha256']:
        raise T.Unsupported(POLICY, 'existing two-consumer current-set projection must remain exact')
    import chess_protocol_policy as Chess
    entries = {key: row for key, row in contract.get('entry_points', {}).items()
               if isinstance(row, dict) and row.get('method', key) in names and not Chess.authorize_entry_extension(contract,key,row)}
    if entries != EXPECTED['entry_inventory']:
        raise T.Unsupported(POLICY, 'Source leaf entry/remap inventory differs')
    if _compiler_surface() != EXPECTED['compiler_surface']:
        raise T.Unsupported(POLICY, 'automatic color/entry/callback producer surface differs')
    def callback_target(value):
        if isinstance(value, dict):
            if any(key in ('method', 'method_name', 'target_method', 'callback', 'name') and val == METHOD
                   for key, val in value.items()):
                return True
            return any(callback_target(val) for val in value.values())
        return isinstance(value, (list, tuple)) and any(callback_target(val) for val in value)
    for section in ('callback_connect', 'literal_callback_fanouts', 'timer_factories', 'callbacks'):
        if callback_target(contract.get(section, {})):
            raise T.Unsupported(POLICY, 'private membership cannot become a nullable callback target:' + section)
    for section in ('calls', 'literal_calls', 'literal_methods', 'static_calls', 'entries', 'helper_signatures'):
        for key, rows in contract.get(section, {}).items():
            for row in rows if isinstance(rows, list) else [rows]:
                if not isinstance(row, dict):
                    continue
                target = str(row.get('owner')) + '::' + str(row.get('method', key.rsplit('::', 1)[-1]))
                generic = key in names or key in {'item::' + name for name in names}
                if (key in owned or row.get('source_method') in owned or target in owned or
                        generic and any(x in row for x in ('cpp', 'owner', 'source_method')) or
                        row.get('method') == METHOD or key == HOST_KEY or HELPER in str(row.get('cpp', ''))):
                    raise T.Unsupported(POLICY, 'Source body/private membership cannot be Host aliased:' + section + ':' + key)


def make_policy(program, contract):
    node = shape(program)
    guard_contract(program, contract)
    for proof in EXPECTED['runtime_bindings']:
        if F.sha((F.ROOT / proof['path']).read_bytes()) != proof['sha256']:
            raise T.Unsupported(POLICY, 'canonical live ledger/runtime source differs:' + proof['path'])
    return copy.deepcopy({'enabled': True, 'domain': DOMAIN, 'field': FIELD, 'primary': 0,
            'leaf': LEAF, 'method': METHOD, 'node_path': EXPECTED['node_path'],
            'node_ast_sha256': digest(node), 'binding': BINDING,
            'source_universe_sha256': EXPECTED['source_universe_sha256'],
            'reference_inventory': EXPECTED['reference_inventory'],
            'runtime_bindings': EXPECTED['runtime_bindings']})


def validate(program, contract):
    actual = contract.get(POLICY)
    if not isinstance(actual, dict) or actual.get('enabled') is not True:
        raise T.Unsupported(POLICY, 'exact147 membership policy is disabled or absent')
    if actual != make_policy(program, contract):
        raise T.Unsupported(POLICY, 'complete persisted Source/primitive proof differs')


def lower(lowerer, node, path):
    if lowerer.owner != LEAF or lowerer.current_method != METHOD:
        return None
    # Structural relevance only; unrelated text/variable names are not intercepted.
    relevant = any((type(n).__name__ == 'IdentExpr' and n.name == 'currentAffectedItems') or
                   (type(n).__name__ == 'AttrExpr' and n.attr == 'currentAffectedItems')
                   for n, _, _ in F.walk(node))
    if not relevant:
        return None
    if lowerer.leaf != LEAF:
        raise T.Unsupported(path, 'foreign/derived leaf cannot borrow147 membership')
    if getattr(lowerer.session, '_eat_current_authenticated', False) is not True:
        validate(lowerer.program, lowerer.contract)
        lowerer.session._eat_current_authenticated = True
    if node is not shape(lowerer.program):
        raise T.Unsupported(path, 'membership must be actual Source node,not clone/field escape')
    if {'self', 'CoreConst', 'currentAffectedItems'} & set(lowerer.locals):
        raise T.Unsupported(path, 'Source self/enum/current-set is locally shadowed')
    decl = lowerer.fields.get('currentAffectedItems')
    if decl is None or decl[0] + '::' + decl[1].name != FIELD:
        raise T.Unsupported(path, 'current-set field resolves to a foreign owner')
    if 'CoreConst' in lowerer.fields:
        raise T.Unsupported(path, 'Source CoreConst is shadowed by field')
    primary = lowerer.enum('CoreConst.Affected.Primary')
    if primary is None or primary.type != 'i64' or primary.op != 'literal' or primary.data != 0:
        raise T.Unsupported(path, 'actual Source Primary literal Int0 required')
    item = lowerer.expr(node.left, path + '.item')
    if item.type != 'item' or item.op != 'local' or item.data != 'item':
        raise T.Unsupported(path, 'actual Item/Null parameter identity required')
    lowerer.require_phase(BINDING, path)
    lowerer.session.host_calls.add(HOST_KEY)
    return T.Value('bool', 'call', [item, primary],
                   {'key': HOST_KEY, 'receiver': False, 'binding': copy.deepcopy(BINDING)})
