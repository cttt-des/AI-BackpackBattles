# Static rule generator

This directory contains the isolated Phase1 typed rule frontend. The current
execution scope ends at Phase1 and its comparison against frozen v0.6.3; it
contains no trainer changes or Phase2 scheduler implementation.

`frontend.py` checks all663 GD preimages against the frozen1.1.10 recipe, applies
its16 adaptations in memory and reuses only the original lexer/parser. The
registered runtime has519 wire kinds and492 behavior script paths. The dynamic
C++ emitter is never used for typed output; historical dynamic source remains the independent reference. The released static
DLL and its 191-file compile closure are bound in `docs/validation/native_static519_release.json`.

`compile_rules.py` walks real leaf self calls, lexical super calls, callbacks,
timer callbacks and required runtime entries. `typed_pass.py` preserves scalar
coercions and evaluation effects in typed IR. `state_layout.py` allocates
most-derived rule state for actual instantiated kinds and source-ordered field
initialization. Common engine atoms are small source-bound member fragments;
leaf gameplay rules remain generated from the original AST.

Each Host contract binds effective-source and AST hashes, frozen C++ references,
argument and result domains, field ownership and relevant side effects. Unsupported
calls, containers, mutations, mixed return tags and unknown identity domains stop
body admission. There is no GdVal, reflective dispatch or dynamic hot fallback.
Literal method names alone are not authority to omit effects.

Object-or-Null identities retain separate domains and sentinels. ID0 is a real
object where its domain permits it. Descriptor placeholders retain their literal
identity and differ from full registered descriptors. A nullable object cache
remains a field; it is never replaced with a live parameter or descriptor lookup.
Unknown Null/numeric mixtures do not become numeric zero.

The generated files are `rules.hpp` and `scalar_rules.inc`. Generate to fresh
staging filenames, inspect the JSON report, then copy the two validated outputs
to this directory for a managed native build. The compiler intentionally refuses
to overwrite an existing output file.

```powershell
python -B native_sim_cpp/static_v1/generator/compile_rules.py --contract native_sim_cpp/static_v1/generator/host_contract.json --report <new-report.json> --header <new-rules.hpp> --scalar-host <new-scalar.inc>
```

`--scan-all` ignores only the selected target list in memory and reports all519
body candidates and rejection causes. Save and reuse that report. Do not repeatedly
scan an unchanged package, or parse the large report once per item. A target-list
change does not supply missing runtime semantics.

`body_closed_item_ids` proves typed body linkage only. `closed_item_ids` also
requires explicit Host acceptance. Native400B results, complete raw events and
six-phase snapshots have their own candidate/input-specific gates. Candidate
counts, method counts, empty scenes and the temporary legacy19 regression bridge
are separate coverage denominators; none proves a Phase/Wave complete.

Each Wave records its candidate DLL and semantic gates in
`output/_v1110/static_v1/<wave>/gate.json` and its referenced artifacts. Wave1 is
closed; Wave2 completed all519 typed bodies and the final2604 strict check. The development tree can be ahead of the accepted
DLL:use its exact source ZIP and candidate SHA when reusing evidence. These
receipts,rather than a hard-coded count in this README,are the acceptance
authority. Each native build preserves its exact include closure before the
managed build directory is cleaned.

The existing test modules cover scalar/default/evaluation rules, descriptor
identity, event callbacks, timers, property writes and typed state. Run modules
matching the changed mechanism. The full `test_state_layout` suite contains a
whole-source ON/OFF scan and is not a cheap check to repeat after every Host atom.
Pure Python or component checks are never whole-fight or performance acceptance.

Native builds and verification use `output/_v1110/run_native_managed.py`, with
serial experiments, actual input/reference identities and cached dual references.
Final timing used the retained full200 independent-pair implementation. The original
AA failed; user-authorized AB is descriptive evidence, not calibrated acceptance.
See `docs/release_v0.7.0.md` and the portable release evidence manifest.

Choose development batches using the saved canonical2604 packed-input audit:
count both missing-kind frequency and complete cases unlocked by a dependency.
Do not rank work by generated method/body totals alone. Freeze related independent
changes together, run their focused checks, then perform one full emission and
one native integration build. A metadata-only correction does not require another
unchanged emission;record the exact correction beside its preserved build inputs.

The current execution policy is maintained in the Wave's `plan.json`, under
`execution_efficiency_policy`. New diagnostic projections must state their exact
fields and excluded state. The existing480B reader and its cached witnesses stay
separate from new assembly observations;an unchanged reader AST can justify reuse
when only source preparation changes. New native state observations still need
their own identity-bound comparison against the published reference.

`HOST_INTEGRATION.md` documents the integration seams and source obligations.
