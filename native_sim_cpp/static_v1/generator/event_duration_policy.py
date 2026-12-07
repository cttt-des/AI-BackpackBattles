"""ExtraAngy's exact duration/default-Int0 read; no general params map."""
import json
import frontend as F
import typed_pass as T

OWNER = 'gd_core_items/Exclusive/ExtraAngy.gd'
METHOD = 'onBattleRageStarted'
GETTER = 'gd_core/CoreEvent.gd'
SECTION = 'event_duration_param'


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


def lower(lowerer, node, receiver, args, path):
    policy = lowerer.contract.get(SECTION, {})
    getter = lowerer.program.method(GETTER, 'getParam')
    member = policy.get('member_fragment', {})
    valid_literals = (len(args) == 2 and type(args[0]).__name__ == 'LitExpr' and
        args[0].kind == 'str' and args[0].val == 'duration' and
        type(args[1]).__name__ == 'LitExpr' and args[1].kind == 'int' and type(args[1].val) is int and args[1].val == 0)
    if (policy.get('enabled') is not True or policy.get('domain') != 'exact_extra_angy_duration_int0' or
            lowerer.owner != OWNER or lowerer.leaf != OWNER or lowerer.current_method != METHOD or
            not valid_literals or receiver.type != 'event' or not T.numeric_fields_enabled(lowerer.contract) or
            policy.get('source') != OWNER or policy.get('method') != METHOD or
            policy.get('effective_source_sha256') != F.sha(lowerer.program.sources[OWNER].encode()) or
            policy.get('call_ast_sha256') != digest(node) or getter is None or getter[0] != GETTER or
            policy.get('getter_source_sha256') != F.sha(lowerer.program.sources[GETTER].encode()) or
            policy.get('getter_method_ast_sha256') != digest(getter[1]) or
            member.get('path') != 'native_sim_cpp/static_v1/generator/event_duration_atoms.inc' or
            member.get('sha256') != F.sha((F.ROOT / member['path']).read_bytes())):
        raise T.Unsupported(path, 'duration query requires exact ExtraAngy Source and literal default-Int0 policy')
    for reference in policy.get('runtime_cpp', []):
        if F.sha((F.ROOT / reference['path']).read_bytes()) != reference['sha256']:
            raise T.Unsupported(path, 'duration EventStore representation changed')
    if {row['path'] for row in policy.get('runtime_cpp', [])} != {'native_sim_cpp/static_v1/runtime/event_runtime.hpp'}:
        raise T.Unsupported(path, 'duration query needs the fixed EventStore payload representation')
    binding = {'args': [], 'result': T.EVOLVING_NUMERIC,
        'cpp': 'h.rule_event_duration_param_zero({recv})', 'phase': 'after_setup',
        'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
    lowerer.require_phase(binding, path)
    return T.Value(T.EVOLVING_NUMERIC, 'call', [receiver],
        {'key': 'event::getParam_duration_int0', 'receiver': True, 'binding': binding,
         'source_literal_arguments': ['duration', 0]})
