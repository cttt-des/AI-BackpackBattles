"""Exact Lightsaber/Scissorswords Character mutex and one idle callback."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY='blinding_idle_consumers'
LIGHT='gd_core_items/Lightsaber.gd'
SCISSORS='gd_core_items/Exclusive/Scissorswords.gd'
DUP='gd_core/Lightsaber.gd'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
CTX='gd_core/CoreContext.gd'
UTIL='gd_core/CoreUtil.gd'
FIELD='blindingLightActive'
DECLARATIONS={'gd_core/CoreContext.gd::_idle_frame_calls': 'c20764e95208308310ae5420aa5af8b3af8214b80b05135483fdd462011752db', 'gd_core/CoreContext.gd::deferred_flush_enabled': '03fa19c99c4c9f1f33b58b01c53c7fc67857348adf038a6001e04b8e1175e878', 'gd_core/CoreContext.gd::util': '2c07ee203fe6cd769766b3fdeb94f09d5eac5763c01962cf9c9e0a10ac495cbf', 'gd_core/CoreUtil.gd::_ctx': 'b46e6cf2abbf129cfc49a70a1013ba48798aea2523347eb1b7061f2235479607'}
EXPECTED_NODES={'onRegenChanged::read': 'cc867e11fb4cb50460db44143f96e24afd2dd47fa9a52c36693fb45854f57ab3', 'onRegenChanged::start': '708f46b25cae7d5cf762c1ee83a64919c6ede1046ed9b5e83843d7c89e71af5a', 'onBlindingLightTimeout::queue': 'a9a2c19fd9f39e99750dffcf4c650026d5508f1e74fb5c96fa758c3ad921c8db'}
LEAVES={259:LIGHT,385:SCISSORS}
SOURCES={LIGHT:'7ddfdf3134c16097e0bb24e4139cdefc6b4479820769dd38980feee00a731de0',
         SCISSORS:'e2cc7239292481345a2072e234530dfb1a44d62cd5e1821631fc1cd3e6a8e4eb'}
METHODS={'gd_core/CoreCharacter.gd::startBlindingLight': 'f554a8b2fce0ea632998ae5748ecc586fa11965c8e0bd9edb6e19197a808cdf4', 'gd_core/CoreCharacter.gd::endBlindingLight': 'c65bf62bda7ec86f39e57a3c325adbbe394891072b59bab10a25ab754eb86d5e', 'gd_core/CoreCharacter.gd::cleanse': '30e9ee04770b1ef9c23a1489a1cf13094bf8b0c1c868a28491515da4d6768031', 'gd_core/CoreContext.gd::_init': '526295ff0897fa0c6ed4766d52ed98c8298eff3e089e63549f238a7284c8a4ba', 'gd_core/CoreContext.gd::connectIdleFrameOnce': '8977fee6bf4838ffc8a166de441607d78b5b868567fed5a3a8901a36a953cab8', 'gd_core/CoreContext.gd::flushIdleFrameCalls': '8f2b9835e1e460b9654a2e83ae659d79b1ae66e20e76e440b040aed75bfeff72', 'gd_core/CoreUtil.gd::callNextFrame': '4617832511d392d51a9f4f59fac2eaf336bb667243bcd77af553fc9ca9391715', 'gd_core/CoreItem.gd::setup': '18ec8b20ef6752b5fcc042c67a35abe88c54548702ec47fc7eda34b5617f679e', 'gd_core/CoreItem.gd::character': 'ffd935c3b05cb67d34765f6c16783cdbc94a723a6a767a7e354f4b287fd1d501', 'gd_core/CoreItem.gd::newItemTimer': '280b30b067b810c8c371c34dc00c05f10957b4cf7bdd50199b6f7ca004295979', 'gd_core/CoreItem.gd::_readyInit': 'a027eea2df1e122a70ac17f11cdbcac661b4c8e29058fc7be5d98acfaec9b9a2'}
EXPECTED_BINDINGS={'calls': {'gd_core/CoreItem.gd::character': {'args': [], 'cpp': 'h.rule_base_character({self})', 'result': 'character'}, 'timer::start': [{'args': [], 'cpp': 'h.rule_timer_start({recv})', 'emits_signals': [], 'result': 'void'}, {'args': ['f64'], 'cpp': 'h.rule_timer_start({recv}, {arg0})', 'emits_signals': [], 'result': 'void'}, {'args': ['i64'], 'cpp': 'h.rule_timer_start({recv}, {arg0})', 'emits_signals': [], 'result': 'void'}, {'args': ['bool'], 'cpp': 'h.rule_timer_start({recv}, {arg0})', 'emits_signals': [], 'result': 'void'}, {'args': ['null'], 'cpp': 'h.rule_timer_start_null({recv})', 'emits_signals': [], 'result': 'void'}], 'timer::stop': {'args': [], 'cpp': 'h.rule_timer_stop({recv})', 'emits_signals': [], 'result': 'void'}}, 'fields': {'gd_core/CoreItem.gd::ctx': {'common_lifecycle_owned': True, 'cpp': 'h.rule_item_context(self)', 'do_not_reinitialize_in_ready': True, 'emits_signals': [], 'field_id': 'core_ctx', 'phase': 'after_setup', 'readonly': True, 'source_annotation': '', 'source_initializer_ast': None, 'storage': 'base', 'type': 'context'}}, 'attributes': {'context::util': {'cpp': 'h.rule_context_util({recv})', 'emits_signals': [], 'phase': 'after_setup', 'readonly': True, 'ready_effect': 'readonly_no_dispatch', 'type': 'core_util'}}, 'timer_factories': {'gd_core/CoreItem.gd::newItemTimer': {'cpp': 'h.rule_new_item_timer({self}, rule_timers::NameKey{{{name_key}}}, MethodId{{{callback_id}}}, {arg0})', 'emits_signals': [], 'operation': 'create', 'phase': 'after_setup', 'result': 'timer', 'timer_dispatch': 'phase_only'}}}
EXPECTED_INVENTORY={'gd_core/CoreCharacter.gd::_init': [['$[0].val', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCharacter.gd::cleanse': [['$[25].target', 'c3a38fb886f5d6be7fb484da6a1a42ed45e973220f5d46cf0d4be6d674503227']], 'gd_core/CoreCharacter.gd::startBlindingLight': [['$[0].target', 'c3a38fb886f5d6be7fb484da6a1a42ed45e973220f5d46cf0d4be6d674503227']], 'gd_core/CoreCharacter.gd::endBlindingLight': [['$[0].target', 'c3a38fb886f5d6be7fb484da6a1a42ed45e973220f5d46cf0d4be6d674503227'], ['$[1].expr.args[1]', '266bb9179ca44a8fa0b0460c78098a6a750385c2f9fa97a784bd20a70ded61c5']], 'gd_core/CoreCombat.gd::_init': [['$[0].val', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombat.gd::physicsTick': [['$[2].branches[0][1][2].expr.callee', 'e4ddf74bb5e461150e67d3ea293ceee27904e3c9d7ff1cb82b729ffadfac6f9c'], ['$[23].expr.callee', 'e4ddf74bb5e461150e67d3ea293ceee27904e3c9d7ff1cb82b729ffadfac6f9c']], 'gd_core/CoreCombatLog.gd::getTimeStamp': [['$[0].expr.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent': [['$[2].seq.elems[0].recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[2].seq.elems[1].recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[2].body[0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::replayHiddenLogEvent': [['$[0].branches[0][1][1].branches[0][1][1].branches[0][0].callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][1][1].branches[0][1][1].branches[0][1][0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::logEvent': [['$[1].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_Attack': [['$[3].branches[0][1][4].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][5].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][6].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][7].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_Damage': [['$[4].init.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[6].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[7].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[8].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[9].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_Heal': [['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].expr.args[0].callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_LoseHealth': [['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].expr.args[0].callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_Stack': [['$[5].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[5].expr.args[0].callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[6].branches[0][1][0].seq.recv.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[6].branches[0][1][0].body[0].branches[0][1][0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[6].branches[0][1][0].body[0].branches[0][1][1].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[7].branches[0][1][0].seq.recv.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[7].branches[0][1][0].body[0].branches[0][1][0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_TemporaryMaxHealth': [['$[2].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_TemporaryMaxStamina': [['$[2].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::createEvent_Reincarnate': [['$[2].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotMetric': [['$[0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotItemMetric': [['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotItemTooltipStat': [['$[3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotItemState': [['$[1].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotGlobalStat': [['$[0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotCharacterStat': [['$[0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreCombatLog.gd::snapshotStack': [['$[0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreContext.gd::_init': [['$[2].target', '72e548125399b8772d4ce25038cb2af75c9f08abc41232462ce7e9d2812dcda4'], ['$[6].target', '05b50b5937e756f8c224c0512565a63f6c0110ac87f7dc6b448fe50583428025'], ['$[8].target', 'e11edd06a60fb0beb0a44246b331b40044df1ba5bff13b7d24305f0dcd917857'], ['$[10].target', '96c3d6a521e65cd081deec002812b4fa2080621f5c0f2ab7306df28b30c987f0']], 'gd_core/CoreContext.gd::flushDeferred': [['$[0].branches[0][0].expr', '51431075a31c9e9b3678a765c510c4cd24a9fe1f85bd244a1f7dbeb2d4330f6f']], 'gd_core/CoreContext.gd::connectIdleFrameOnce': [['$[0].init.callee.recv', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec'], ['$[1].seq.args[0].callee.recv', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec'], ['$[1].body[0].init.recv', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec'], ['$[1].body[2].branches[0][0].left.right.callee.recv', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec'], ['$[2].expr.callee.recv', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec']], 'gd_core/CoreContext.gd::flushIdleFrameCalls': [['$[0].branches[0][0].expr', '51431075a31c9e9b3678a765c510c4cd24a9fe1f85bd244a1f7dbeb2d4330f6f'], ['$[1].init', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec'], ['$[2].target', '57620c8149a0bca850354b33a2cff45dcd82e24c6af7d7ae388ff8d1d4b67dec']], 'gd_core/CoreEventBus.gd::emitAndLog': [['$[0].branches[0][1][0].branches[0][0].expr.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][1][0].branches[0][1][0].branches[0][0].recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][1][0].branches[0][1][0].branches[0][1][0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][1][0].branches[0][1][1].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[5].branches[0][0].left.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[5].branches[0][0].right.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[5].branches[0][1][2].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[9].body[0].branches[0][0].recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[9].body[1].branches[0][0].left.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[9].body[1].branches[0][0].right.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[9].body[1].branches[0][1][3].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[10].branches[0][0].left.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[10].branches[0][0].right.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[10].branches[0][1][0].expr.callee.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreItem.gd::_init': [['$[1].expr.args[0]', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreItem.gd::setup': [['$[0].val', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreItemBook.gd::_sideItems': [['$[0].branches[0][1][0].branches[0][0].left.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][1][1].expr.callee.recv.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[1].branches[0][0].left.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[2].expr.callee.recv.recv.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreTimer.gd::_init': [['$[0].target', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreTimer.gd::start': [['$[3].branches[0][1][0].val.then_e.left.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][0].val.cond_e.left', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][1].branches[0][0].left.left.left', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][1].branches[0][0].left.right.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][1].branches[0][0].right.right.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[3].branches[0][1][1].branches[0][1][0].val.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreTimer.gd::stopCountdownForTimeout': [['$[1].branches[0][0].left.left.left.left', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[1].branches[0][0].left.left.right.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[1].branches[0][0].right.right.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[1].branches[0][1][0].val.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreTimer.gd::tick': [['$[0].branches[0][0].right.left.left', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].branches[0][0].right.right.left.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreTimer.gd::_utilTime': [['$[0].expr.then_e.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899'], ['$[0].expr.cond_e.left', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreUtil.gd::callNextFrame': [['$[0].expr.callee', '3cc50b879afc07eac533bbbe27074e4aaa60c80d9ba5197afeef0b43d0c8ea49'], ['$[0].expr.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreUtil.gd::callDelayed': [['$[0].expr.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/CoreUtil.gd::callDelayed_process': [['$[0].expr.callee.recv', '2d297e33b69c4785d28930cfc29a4f2f5adda69119f7848aa56a9f4777b07899']], 'gd_core/Item.gd::checkIfOutofStorageBounds': [['$[0].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487']], 'gd_core/Item.gd::checkIfOutofStorageBounds2': [['$[0].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487']], 'gd_core/Lightsaber.gd::onPrepare': [['$[1].expr.args[1]', '266bb9179ca44a8fa0b0460c78098a6a750385c2f9fa97a784bd20a70ded61c5']], 'gd_core/Lightsaber.gd::onRegenChanged': [['$[1].branches[0][0].left.expr', 'cc867e11fb4cb50460db44143f96e24afd2dd47fa9a52c36693fb45854f57ab3'], ['$[1].branches[0][1][1].expr.callee', '5618359d414d060f11de03685857c080f2202de00c6e733273040692514894dc']], 'gd_core/Lightsaber.gd::onBlindingLightTimeout': [['$[1].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487'], ['$[1].expr.args[1]', '860b5b010240d537a47f9f247c3c22b7a93411f616ea270b862d1d008cb7fbb5']], 'gd_core_items/Item.gd::checkIfOutofStorageBounds': [['$[0].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487']], 'gd_core_items/Item.gd::checkIfOutofStorageBounds2': [['$[0].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487']], 'gd_core_items/Lightsaber.gd::onPrepare': [['$[1].expr.args[1]', '266bb9179ca44a8fa0b0460c78098a6a750385c2f9fa97a784bd20a70ded61c5']], 'gd_core_items/Lightsaber.gd::onRegenChanged': [['$[1].branches[0][0].left.expr', 'cc867e11fb4cb50460db44143f96e24afd2dd47fa9a52c36693fb45854f57ab3'], ['$[1].branches[0][1][1].expr.callee', '5618359d414d060f11de03685857c080f2202de00c6e733273040692514894dc']], 'gd_core_items/Lightsaber.gd::onBlindingLightTimeout': [['$[1].expr.callee', '45442100581e3030185ae54a9fc379cb03f0f74b70730388f506f1c0a1b00487'], ['$[1].expr.args[1]', '860b5b010240d537a47f9f247c3c22b7a93411f616ea270b862d1d008cb7fbb5']]}
DECLARATION='cdce5b86f3b75d40b16048856748c157186370e2a2caea7608e0d208c18ee0bf'
CALLBACK={'binds': 'not forwarded in frozenCPP;provided effects evaluated in source order then discarded', 'cpp': 'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})', 'emits_signals': [], 'emitters': {'combat_cpp': 'h.rule_combat_emitter()', 'context_cpp': 'h.rule_context_emitter()', 'entity_cpp': 'h.rule_entity_emitter({entity})'}, 'phase': 'after_setup', 'receiver': 'self,never emitter;literal leaf method closure mandatory', 'receiver_field': 'gd_core/CoreItem.gd::ctx', 'source_method': 'gd_core/CoreItem.gd::connectForCombat'}
REFS=('native_sim_cpp/static_v1/generator/blinding_idle_atoms.inc',
      'native_sim_cpp/static_v1/generator/host_methods.inc',
      'native_sim_cpp/static_v1/runtime/rule_timers.hpp',
      'native_sim_cpp/static_v1/runtime/event_runtime.hpp',
      'native_sim_cpp/static_v1/runtime/frame_runtime.hpp',
      'native_sim_cpp/static_v1/runtime/core_frame.inc',
      'native_sim_cpp/static_v1/runtime/battle_state.hpp',
      'native_sim_cpp/static_v1/runtime/assembly_schema.hpp',
      'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp')

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def character_call(node):
    return (type(node).__name__=='CallExpr' and type(node.callee).__name__=='IdentExpr'
            and node.callee.name=='character' and not node.args)

def relevant(node):
    kind=type(node).__name__
    if kind=='AttrExpr' and node.attr==FIELD and character_call(node.recv):return 'read'
    if kind!='CallExpr' or type(node.callee).__name__!='AttrExpr':return None
    if node.callee.attr in ('startBlindingLight','endBlindingLight') and character_call(node.callee.recv):
        return 'start' if node.callee.attr=='startBlindingLight' else 'end'
    if (F.symbol_path(node.callee)=='ctx.util.callNextFrame' and len(node.args)>1
        and type(node.args[1]).__name__=='LitExpr' and node.args[1].kind=='str'
        and node.args[1].val=='endBlindingLight'):return 'queue'
    return None

def named_inventory(program):
    names={FIELD,'startBlindingLight','endBlindingLight','blinding_light_ended',
        '_idle_frame_calls','connectIdleFrameOnce','flushIdleFrameCalls',
        'callNextFrame','deferred_flush_enabled','_ctx'}
    inventory={}
    for owner,info in program.classes.items():
        for var in info.decl.vars:
            if var.name==FIELD and owner!=CHAR:
                raise T.Unsupported(POLICY,'Character mutex has a new/shadow declaration')
            for node,_,_ in F.walk(var.init):
                if ((type(node).__name__=='AttrExpr' and node.attr in names)or
                    (type(node).__name__=='IdentExpr' and node.name in names)or
                    (type(node).__name__=='LitExpr' and node.kind=='str' and node.val in names)):
                    raise T.Unsupported(POLICY,'mutex initializer observer/alias is not certified')
        for fn in info.decl.funcs:
            if fn.name in ('startBlindingLight','endBlindingLight') and owner!=CHAR:
                raise T.Unsupported(POLICY,'Character mutex method is shadowed')
            hits=[]
            for n,path,_ in F.walk(fn.body):
                if ((type(n).__name__=='AttrExpr' and n.attr in names)or
                    (type(n).__name__=='IdentExpr' and n.name in names)or
                    (type(n).__name__=='LitExpr' and n.kind=='str' and n.val in names)):
                    hits.append([path,digest(n)])
            if hits:inventory[owner+'::'+fn.name]=hits
    return inventory

def shape(program):
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    for kind,leaf in LEAVES.items():
        if runtime[kind]['script'].removeprefix('res://')!=leaf:
            raise T.Unsupported(POLICY,'actual registry identity changed')
        expected=[LIGHT,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE]
        if leaf==SCISSORS:expected.insert(0,SCISSORS)
        if program.lineage(leaf)!=expected or F.sha(program.sources[leaf].encode())!=SOURCES[leaf]:
            raise T.Unsupported(POLICY,'actual leaf Source/MRO changed')
        fields=program.fields(leaf)
        for name,declaring in [('ctx',CORE),('blindingLightTimer',LIGHT),('regenNeeded',LIGHT),('blind',LIGHT),('damPerBlind',LIGHT)]:
            if fields.get(name,(None,))[0]!=declaring:
                raise T.Unsupported(POLICY,'actual declaring field owner changed:'+name)
        for name in ('character','setup','newItemTimer'):
            if program.method(leaf,name)[0]!=CORE:
                raise T.Unsupported(POLICY,'setup/nonNull Character/timer factory overridden')
    if any(k not in (LIGHT,SCISSORS) and LIGHT in program.lineage(k)for k in program.classes):
        raise T.Unsupported(POLICY,'new unproved Lightsaber descendant')
    for key,expected in METHODS.items():
        owner,name=key.rsplit('::',1);found=program.method(owner,name)
        if found is None or found[0]!=owner or digest(found[1])!=expected:
            raise T.Unsupported(POLICY,'shared lifecycle/queue/callback method changed:'+key)
    for key,expected in DECLARATIONS.items():
        owner,name=key.rsplit('::',1)
        found=[v for v in program.classes[owner].decl.vars if v.name==name]
        if len(found)!=1 or digest(found[0])!=expected:
            raise T.Unsupported(POLICY,'actual singleton/idle storage declaration changed:'+key)
    declarations=[v for v in program.classes[CHAR].decl.vars if v.name==FIELD]
    if len(declarations)!=1 or digest(declarations[0])!=DECLARATION:
        raise T.Unsupported(POLICY,'actual Bool false mutex declaration required')
    inventory=named_inventory(program)
    if inventory!=EXPECTED_INVENTORY:
        raise T.Unsupported(POLICY,'complete Character mutex observer/writer/signal inventory changed')
    nodes={}
    for name in ('onRegenChanged','onBlindingLightTimeout'):
        for n,_,_ in F.walk(program.method(LIGHT,name)[1].body):
            operation=relevant(n)
            if operation:nodes[(name,operation)]=n
    if set(nodes)!={('onRegenChanged','read'),('onRegenChanged','start'),('onBlindingLightTimeout','queue')}:
        raise T.Unsupported(POLICY,'exact three Source expressions required')
    if {m+'::'+op:digest(n)for(m,op),n in nodes.items()}!=EXPECTED_NODES:
        raise T.Unsupported(POLICY,'actual mutex/idle node structure changed')
    # The complete Source hashes above also fix ready tags,base-before-self385
    # inflict,loss-before-grant and original callback/timer control flow.
    return nodes,inventory

def bindings(contract):
    result={}
    for table,rows in EXPECTED_BINDINGS.items():
        for key,expected in rows.items():
            if contract.get(table,{}).get(key)!=expected:
                raise T.Unsupported(POLICY,'canonical Character/Context/timer binding changed:'+key)
        result[table]=copy.deepcopy(rows)
    if contract.get('callback_connect')!=CALLBACK:
        raise T.Unsupported(POLICY,'actual self-owned callback connection required')
    result['callback_connect']=copy.deepcopy(CALLBACK)
    protected={CHAR+'::'+FIELD,'character::'+FIELD,'character::startBlindingLight',
        'character::endBlindingLight','core_util::callNextFrame',UTIL+'::callNextFrame',
        CTX+'::connectIdleFrameOnce',CTX+'::flushIdleFrameCalls','context::connectIdleFrameOnce'}
    for table in ('attributes','calls','fields','literal_methods','literal_calls','static_calls','entry_points','entries'):
        for key,row in contract.get(table,{}).items():
            if key in protected:
                raise T.Unsupported(POLICY,'no public/generic mutex or idle callback binding:'+key)
    for key in contract.get('fields',{}):
        if key.rsplit('::',1)[-1]in('blindingLightTimer','regenNeeded','blind','damPerBlind',
                                  'luckNeeded','bonusDam','luck','regen')and key.startswith((LIGHT+'::',SCISSORS+'::')):
            raise T.Unsupported(POLICY,'leaf fields require canonical generated storage')
    return result

def make_policy(program,contract):
    nodes,inventory=shape(program)
    return {'enabled':True,'domain':'exact259385_nonnull_character_literal_idle_end',
        'leaves':{str(k):v for k,v in LEAVES.items()},'sources':dict(SOURCES),
        'source_universe_sha256':digest({p:F.sha(s.encode())for p,s in program.sources.items()}),
        'runtime_sha256':F.sha(F.RUNTIME.read_bytes()),'methods':dict(METHODS),
        'nodes':{m+'::'+op:digest(n)for(m,op),n in nodes.items()},'inventory':inventory,
        'bindings':bindings(contract),'refs':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in REFS]}

def lower(lowerer,node,path):
    op=relevant(node)
    if op is None:return None
    if (lowerer.owner!=LIGHT or lowerer.leaf not in LEAVES.values()or
        lowerer.current_method not in ('onRegenChanged','onBlindingLightTimeout')or
        any(name in lowerer.locals for name in ('self','character','ctx'))):
        raise T.Unsupported(path,'only actual self/nonNull Character leaf expressions admitted')
    policy=lowerer.contract.get(POLICY,{})
    if policy.get('enabled')is not True or policy!=make_policy(lowerer.program,lowerer.contract):
        raise T.Unsupported(path,'complete enabled Character mutex/idle proof required')
    nodes,_=shape(lowerer.program)
    if nodes.get((lowerer.current_method,op))is not node:
        raise T.Unsupported(path,'actual Source node identity required')
    target=node.recv if op=='read'else node.callee.recv if op=='start'else node.args[0]
    if not character_call(target):raise T.Unsupported(path,'actual zero-arg base Character producer required')
    value=lowerer.expr(target,path+'.character')
    expected=EXPECTED_BINDINGS['calls'][CORE+'::character']
    if (value.type!='character'or value.op!='call'or value.children or
        value.data.get('key')!=CORE+'::character'or value.data.get('binding')!=expected):
        raise T.Unsupported(path,'canonical setup-injected nonnull Character call required')
    binding={'args':['character'],'result':'bool'if op=='read'else'void','phase':'after_setup',
        'cpp':'h.'+{'read':'rule_blinding_light_active','start':'rule_start_blinding_light',
                   'queue':'rule_queue_blinding_idle'}[op]+'({arg0})','emits_signals':[]}
    if op=='read':binding['ready_effect']='readonly_no_dispatch'
    lowerer.require_phase(binding,path)
    return T.Value(binding['result'],'call',[value],{'key':'blinding_idle_private::'+op,
        'receiver':False,'binding':binding})
