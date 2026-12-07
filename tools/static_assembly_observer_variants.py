"""Exact,read-only observer-source whitelist for the managed builder/reader.

No DLL loading/building,source staging,cache access or fallback occurs here.
The default observer identity stays the certified SINGLE strict header SHA.
The opt-in variant identity includes its header and its production guard file.
"""
from __future__ import annotations
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STRICT_VARIANT = 'strict-v1'
BAG_SOCKET_NULL_VARIANT = 'bag-socket-null-v1'
VARIANT_NAMES = (STRICT_VARIANT, BAG_SOCKET_NULL_VARIANT)
STRICT_HEADER = 'native_sim_cpp/static_v1/runtime/assembly_oracle.hpp'
BAG_SOCKET_NULL_HEADER = 'native_sim_cpp/static_v1/runtime/assembly_oracle_bag_socket_null.hpp'
BAG_SOCKET_NULL_GUARD = 'native_sim_cpp/static_v1/runtime/assembly_bag_socket_null_guard.inc'
ASSEMBLY_SCHEMA = 'native_sim_cpp/static_v1/runtime/assembly_schema.hpp'
STRICT_HEADER_SHA256 = 'e53b1493222d4b778aff620e31840c8c542b69226db97e91cf522d84a71127f7'
BAG_SOCKET_NULL_HEADER_SHA256 = '3609711fc17643b09c25cd387edf5b84f0ec5bbdd1bab936c65bb228422d1173'
BAG_SOCKET_NULL_GUARD_SHA256 = '6d117479f1aeaf55cdf9c98a6d346efec7bdef2e089ef031e9487fb81466b0b1'
ASSEMBLY_SCHEMA_SHA256 = '62b49fb3566f506eb3348fc2eedef4c6fb913f5c8bc198029cca44be9189b020'

# These are the ONLY byte changes permitted relative to the certified header.
# All original generic array/shape checks,other fields,exports and schema stay.
INCLUDE_BEFORE = b'inline void capture_item(const Binding& binding) {\n'
INCLUDE_AFTER = b'#include "assembly_bag_socket_null_guard.inc"\n' + INCLUDE_BEFORE
CALL_BEFORE = b'        array(owner,Field::ItemBagInside,bag->f_cachedInsideItems);\n'
CALL_AFTER = (b'        if(bag_socket_null_inside_allowed(binding,*source,*bag,state.phase))\n'
              b'            row(owner,Field::ItemBagInside,bag->f_cachedInsideItems);\n'
              b'        else\n'
              b'            array(owner,Field::ItemBagInside,bag->f_cachedInsideItems);\n')
ALLOWED_HUNKS = ((INCLUDE_BEFORE, INCLUDE_AFTER), (CALL_BEFORE, CALL_AFTER))


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _checked(relative: str, expected: str) -> bytes:
    raw = (ROOT/relative).read_bytes()
    if _sha(raw) != expected:
        raise ValueError('Observer input SHA256 differs: ' + relative)
    return raw


def _file(relative: str, staged_name: str, expected: str) -> dict:
    return {'path': str((ROOT/relative).resolve()), 'relative_path': relative,
            'staged_name': staged_name, 'sha256': expected}


def _exact_delta(base: bytes, variant: bytes) -> dict:
    expected = base
    hunks = []
    for before, after in ALLOWED_HUNKS:
        if base.count(before) != 1 or expected.count(before) != 1:
            raise ValueError('Observer delta anchor is absent or ambiguous')
        line = base[:base.index(before)].count(b'\n') + 1
        hunks.append({'base_line': line, 'before_sha256': _sha(before),
                      'after_sha256': _sha(after), 'before_bytes': len(before),
                      'after_bytes': len(after)})
        expected = expected.replace(before, after, 1)
    if variant != expected:
        raise ValueError('Observer variant contains changes outside its exact two hunks')
    groups = list(difflib.SequenceMatcher(a=base.splitlines(keepends=True),
                                        b=variant.splitlines(keepends=True),
                                        autojunk=False).get_grouped_opcodes(0))
    if len(groups) != 2:
        raise ValueError('Observer variant does not have exactly two finite diff hunks')
    return {'base_header_sha256': _sha(base), 'variant_header_sha256': _sha(variant),
            'exact_reconstruction': True, 'hunk_count': 2, 'hunks': hunks}


def observer_variant(name: str = STRICT_VARIANT) -> dict:
    """Return one explicit certified source choice;reject unknown names/paths.

    Builder stages EVERY files entry under staged_name. Reader binds
    source_observer_sha256 (strict:old header SHA;variant:composite below).
    Build records must also pin this utility's own file SHA externally.
    Schema and guard rows are data returned to Root,not a build authorization.
    """
    if type(name) is not str or name not in VARIANT_NAMES:
        raise ValueError('Unknown static assembly observer variant')
    base = _checked(STRICT_HEADER, STRICT_HEADER_SHA256)
    _checked(ASSEMBLY_SCHEMA, ASSEMBLY_SCHEMA_SHA256)
    schema = _file(ASSEMBLY_SCHEMA, 'assembly_schema.hpp', ASSEMBLY_SCHEMA_SHA256)
    if name == STRICT_VARIANT:
        header = _file(STRICT_HEADER, 'assembly_oracle.hpp', STRICT_HEADER_SHA256)
        return {'variant': name, 'path': header['path'], 'base_path': header['path'],
                'header_sha256': STRICT_HEADER_SHA256, 'base_header_sha256': STRICT_HEADER_SHA256,
                'source_observer_sha256': STRICT_HEADER_SHA256,
                'composite_source_sha256': STRICT_HEADER_SHA256,
                'files': [header], 'auxiliary_files': [], 'schema': schema,
                'proof': {'base_header_sha256': STRICT_HEADER_SHA256,
                          'variant_header_sha256': STRICT_HEADER_SHA256,
                          'exact_reconstruction': True, 'hunk_count': 0, 'hunks': []}}
    variant = _checked(BAG_SOCKET_NULL_HEADER, BAG_SOCKET_NULL_HEADER_SHA256)
    _checked(BAG_SOCKET_NULL_GUARD, BAG_SOCKET_NULL_GUARD_SHA256)
    proof = _exact_delta(base, variant)
    header = _file(BAG_SOCKET_NULL_HEADER, 'assembly_oracle.hpp', BAG_SOCKET_NULL_HEADER_SHA256)
    guard = _file(BAG_SOCKET_NULL_GUARD, 'assembly_bag_socket_null_guard.inc', BAG_SOCKET_NULL_GUARD_SHA256)
    # Canonical source identity is independent of absolute checkout path.
    identity = {'variant': BAG_SOCKET_NULL_VARIANT,
                'files': {row['staged_name']: row['sha256'] for row in (header, guard)}}
    composite = _sha(json.dumps(identity, sort_keys=True, separators=(',', ':'),
                                allow_nan=False).encode('utf-8'))
    return {'variant': name, 'path': header['path'], 'base_path': str((ROOT/STRICT_HEADER).resolve()),
            'header_sha256': BAG_SOCKET_NULL_HEADER_SHA256, 'base_header_sha256': STRICT_HEADER_SHA256,
            'source_observer_sha256': composite, 'composite_source_sha256': composite,
            'composite_source_identity': identity,
            'files': [header, guard], 'auxiliary_files': [guard], 'schema': schema, 'proof': proof}
