# Plan review r2: st10060 (plan-r2.md, phase 1 = Unit A)

Reviewer mode: ordinary, phase 1 scope. BASE_SHA e83bc894563a161dcc58794a88878e05f1e0e99d (HEAD confirmed). No compiled probe (memory-limited machine, no-build constraint). Evidence is source reads, a re-run of the parse census, a jq read of the Oracle text, and CR greps.

## Verdict

**Text-only round: 0 behavior, 3 text, 0 machinery.** Every r1 finding is closed. The new changes hold: the A6 role swap, the live-parse route, and the A8 Cremate responder. Each finding below carries replacement text, so applying the text closes the round with no further review.

## r1 findings: closure check

- **F1 (behavior, fixture splicing): closed.**
  - Every spell is now built through `add_spell_to_hand_from_oracle` (`scenario.rs:881`). That calls `from_oracle_text` → `build_face_from_oracle` (`scenario.rs:56`) → `parse_oracle_with_cleave_brackets`, the same authority the card-data pipeline uses. Card name and core type are passed through.
  - Every other object comes from generic helpers that never read a fixture: `with_graveyard`, `with_library_top`, `add_*_to_graveyard`, `add_artifact_from_oracle`, `add_basic_land`, `add_creature`.
  - Sizing lists no fixture path (scope-path count 3).
- **F2 (issue wording): closed.** The plan now says "Closes #7850" and "Refs #10060", never "Closes #10060". The phase-1 claims are limited to Stitch Together, Dispense Justice, and the creature half of To the Slaughter.
- **F3 (A8): closed.** A8 is now labelled as a preservation row that does not exercise `apply_instead_swap`, and the Invalidation row was replaced.
- **F4 (A9): closed.** A9 is deleted. A10's hostile cell names Divine Resilience and supplies the "nearest printed card" text.
- **F5 (A7 prompt): closed.** A7's no-threshold branch now asserts the prompt unconditionally.
- **F6 (package name): closed.** The commands use `-p phase-engine`, and `--test integration_3` matches the `[[test]]` entry for `shard_3.rs`.
- **F7 (Dispense Justice was reported): closed.**
- **F8 (class record): closed.**
  - I re-ran `python -I .git/engine-implementer-runs/st10060/class/parse_census_full.py data/card-data.json`. It exits 0, and its output is byte-identical to the saved `parse_census_full.txt`.
  - Bucket counts: 130 bare `ParentTarget`, 6 bare `ParentTargetController`, 4 with no target, 1 hidden slot (Divine Resilience), 3 composite (Dispense Justice, Stitch Together, To the Slaughter).
  - The `data/card-data.json` sha256 prefix is `81364ff996082a6d`, matching the plan.

## New changes reviewed

- **Oracle text.** For each of the five constants (Stitch Together, Dispense Justice, To the Slaughter, Epicenter, Cremate), the `oracle_text` in `data/card-data.json` matches the plan's Step 0 text character for character, em dashes included.
- **Predicate conjuncts.** The plan had read these but not probed them. I re-checked each one:
  - `extract_target_filter_from_effect` returns `None` for every `Effect::Sacrifice` (phase-ast `ability.rs:29443`). So the last arm of `effect_stack_target_declaration_matching` cannot witness a declaration for the Dispense Justice or To the Slaughter overrides.
  - `ability_needs_companion_target_player_slot` (`ability_utils.rs:8063`) is keyed on `effect_references_target_player`. A5 and A6 discharge it at runtime.
  - `effect_owns_resolution_zone_choice` (phase-ast `ability.rs:12050`) is false for `Sacrifice`, and false for Stitch Together's override because `effect_requires_parent_target_object` holds there.
  - `can_inherit_parent_targets` (`effects/mod.rs:7161`) therefore admits all three overrides. Stack timing satisfies the timing disjunct for the Sacrifice overrides, and `effect_refs_parent_target` satisfies it for Stitch Together.
- **Sacrifice counts.** With an eligible pool no larger than the count, `sacrifice.rs` takes the mandatory-all auto path at line ~1109. So A5 (one creature, count 1) and A6 (two attackers, count 2) need no prompt, and "stack empty + Priority" is a valid completion boundary. In the no-metalcraft branch of A6 the pool is 2 and the count is 1, which gives `EffectZoneChoice{player: P0, count: 1}` (line ~1139). That matches the plan.
- **A6 role swap.** P1 is the caster and controls the three artifacts. Metalcraft reads "you control", so the caster controls them. That is correct.
  - On revert, the fallback is the caster (P1), who controls no attackers, so the revert cannot be masked.
  - CR 117.3d (line 958) fits a real pass.
  - The drive itself has a text gap (F2 below).
- **Live parse equals export (unprobed).** This is acceptable as recorded. Both routes go through the same `parse_oracle_with_cleave_brackets`. A different shape would fail A1 and A2 loudly, and the step-5 red observation would catch any vacuous revert in A6.
- **A8 Cremate.** The sequence is legal: Cremate targets "target card from a graveyard", and P1's library card makes the draw legal. Stitch Together then has no legal target and does not resolve (CR 608.2b). The row is correctly marked as not revert-failing.
- **CR numbers.** 608.2b (2795), 608.2c (2799), 115.10a (890), 601.2c (2467), 701.21a (3457), 609.3 (2853), 117.3d (958) and 207.2c (1500) were each grep-verified.
- **Unit B deferral.** It is honest. To the Slaughter keeps its `Unimplemented` leg and `supported: false`. B1–B9 are DEFERRED to phase 2, B3 included, which is the owner's required test. The PR wording is correct. A5's assertion stays true after phase 2.

## Findings

### F1 [text, low]: A10's escape hatch would ship the declaration guard untested
- Coordinate: Step 5, 1d, the last two sub-bullets:
  - "For the second case, give the sub an "up to one" `multi_target` spec if `node_has_stack_target_declaration` needs it to witness the empty optional declaration."
  - "If it does not witness the declaration, record that in the test comment and keep only the assertion that holds."
- Evidence: the `!node_has_stack_target_declaration(sub)` conjunct is the only thing stopping a declared-but-empty override from being widened to the parent's target. If a test does not witness it, nothing pins it. A witness is available. For a non-Sacrifice targeted effect, such as `Effect::Destroy { target: Typed{creature, controller: ParentTargetController} }` with Stack timing, the final arm `extract_target_filter_from_effect(effect).is_some_and(predicate)` of `effect_stack_target_declaration_matching` (phase-ast `ability.rs:29914`) returns true. It does not depend on `multi_target`.
- Replacement for both sub-bullets: "For the second case, use a non-Sacrifice targeted effect whose filter names the parent (for example `Effect::Destroy` with `Typed{creature, controller: ParentTargetController}`), Stack timing, an "up to one" `multi_target` spec, and empty `targets`. Assert `node_has_stack_target_declaration(&sub)` as a reach guard before asserting `swapped.targets.is_empty()`. If the witness does not hold, stop and report it to the orchestrator. Do not drop the assertion."

### F2 [text, low]: A6's combat drive points to a helper that bypasses the CR 117.3d pass
- Coordinate: row A6, Setup: "P0 passes priority in declare-attackers, so P1 receives it (CR 117.3d). … Follow `blocked_history_primitive.rs` for the combat drive."
- Evidence: that file hands priority to the defending player with `give_priority` (`blocked_history_primitive.rs:143`), which writes `priority_player` and `waiting_for` directly. Its post-declare window is also conditional (`if matches!(… Priority …)`, line 61). If the executor follows it, the row no longer exercises the pass it cites. If the engine collapses the window, the row mis-drives.
- Replacement: "P0 declares attackers with `runner.declare_attackers(..)`. Assert `waiting_for == WaitingFor::Priority { player: P0 }` unconditionally. P0 acts `GameAction::PassPriority`, then assert `waiting_for == WaitingFor::Priority { player: P1 }` (CR 117.3d). Do not use `give_priority` or any other direct state write. P1 casts Dispense Justice targeting P0, commits, and both players pass to resolve. Take only the imports and constant layout from `blocked_history_primitive.rs`."

### F3 [text, trivial]: A5's revert claim is not in the red-observation step
- Coordinate: Step 5, item 5: "First observe A1, A6 and A10 failing with step 1b reverted, then passing."
- Evidence: the Verification Matrix (A5) and Step 3.5 both list A5 as revert-failing ("On revert (targets `[]`) nothing is sacrificed"). Its fallback path (`ability.controller` = P0, filter scoped to `ParentTargetController`) has not been measured.
- Replacement: "First observe A1, A2, A5, A6 and A10 failing with step 1b reverted, then passing. If any of them passes on the reverted tree, stop and report it."

## Residual assumptions (non-blocking)

- The swapped node's `targets` are `[]` on BASE for all three composite overrides. This is owner-measured and not re-measured. The step-5 red observation (F3) discharges it.
- `has_authoritative_empty_binding()` is false on a freshly cast override sub. I read this but did not probe it. A1, A5 and A6 discharge it.

## Pre-existing (untagged, non-blocking)

None found within the change's claims.
