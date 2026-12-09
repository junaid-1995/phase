# Plan r2: phase-rs/phase#7850 (refs #10060), phase 1 = Unit A only

"Instead" overrides that name the parent's target through a qualified filter.

BASE_SHA e83bc894563a161dcc58794a88878e05f1e0e99d. Mode: ordinary, scoped to phase 1 (Unit A). Budget: standard. Design round 2.

Changes from r1 (review r1 findings):
- F1: no fixture edit. Every spell is built with `add_spell_to_hand_from_oracle` and verbatim Oracle text, which runs the live parser. Every other permanent and card is a synthetic scenario object.
- F2: PR wording and phase-1 claims replaced.
- F3: A8 relabelled as a preservation row; Invalidation row replaced.
- F4: A9 deleted; A10's hostile cell names Divine Resilience.
- F5: A7's no-threshold branch asserts the prompt.
- F6: the package is `-p phase-engine`.
- F7: the Step 0 wording is corrected.
- F8: the parse-level census is the class record.
- Unit B design removed. It appears only as a DEFERRED section.

## 0. Premise verification (Step 0)

Oracle text, verified verbatim against MTGJSON (`data/mtgjson/AtomicCards.json`, meta.version `5.3.0+20261129`). It was re-read this round from `data/card-data.json`'s `oracle_text`, which carries the MTGJSON text:

- **Stitch Together** (Sorcery, {B}{B}): "Return target creature card from your graveyard to your hand.\nThreshold — Return that card from your graveyard to the battlefield instead if there are seven or more cards in your graveyard."
- **Dispense Justice** (Instant, {2}{W}): "Target player sacrifices an attacking creature of their choice.\nMetalcraft — That player sacrifices two attacking creatures of their choice instead if you control three or more artifacts."
- **To the Slaughter** (Instant, {2}{B}): "Target player sacrifices a creature or planeswalker of their choice.\nDelirium — If there are four or more card types among cards in your graveyard, instead that player sacrifices a creature and a planeswalker of their choice."
- **Epicenter** (Sorcery, {4}{R}): "Target player sacrifices a land of their choice.\nThreshold — Each player sacrifices all lands they control instead if there are seven or more cards in your graveyard."
- **Cremate** (Instant, {B}), used as the row-A8 responder: "Exile target card from a graveyard.\nDraw a card."

The separator after each ability word is U+2014 (em dash). Test constants must copy it exactly.

Parser output on this base (`data/card-data.json`, exported 2026-12-08):

| Card | Parent node | Instead node (ConditionInstead sub) |
|---|---|---|
| Stitch Together | `ChangeZone Graveyard→Hand`, target `Typed{Creature, You, InZone Graveyard}` | `ChangeZone Graveyard→Battlefield`, target `And[ParentTarget, Typed{InZone Graveyard, Owned You}]`, `target_choice_timing: Resolution`, inner `GraveyardSize(Controller) >= 7` |
| Dispense Justice | `Sacrifice Typed{Creature, Attacking, controller TargetPlayer}` count 1 | `Sacrifice Typed{Creature, Attacking, controller ParentTargetController}` count 2 |
| To the Slaughter | `Sacrifice Or[Creature/TargetPlayer, Planeswalker/TargetPlayer]` count 1 | `Sacrifice Typed{Creature, controller ParentTargetController}` count 1, then a sub `Unimplemented{unrecognized_clause_head, "a planeswalker of their choice"}` |
| Epicenter | `Sacrifice Typed{Land, TargetPlayer}` | `Sacrifice Typed{Land, ScopedPlayer}`, count = ObjectCount, `player_scope: All` |

Coverage (`data/coverage-data.json`): Stitch Together, Dispense Justice and Epicenter are `supported: true`. To the Slaughter is `supported: false` (gap `Effect:unrecognized_clause_head`, "a planeswalker of their choice").

**The premise holds.** `apply_instead_swap` (`crates/engine/src/game/ability_utils.rs`) mirrors the sub's targets whenever `sub.effect.target_filter()` is `Some` and not `is_context_ref()`. `TargetFilter::is_context_ref` (`crates/phase-ast/src/types/ability.rs`) recognises bare `ParentTarget` / `ParentTargetController`. It does not recognise `And[ParentTarget, …]` or `Typed{controller: ParentTargetController}`. The sub declares no target of its own, so its list is `[]`, and the mirror replaces the parent's announced target with that empty list.

**Correction to the brief.** To the Slaughter has a second, independent defect, a parser gap. "sacrifices a creature and a planeswalker of their choice" is split into a creature-only Sacrifice followed by an `Unimplemented` leg. Phase 1 makes the delirium branch reach the targeted player for the creature half only. The compound sacrifice is deferred (see DEFERRED). Dispense Justice shares the swap defect (shape `Typed{controller: ParentTargetController}`). #10060's Notes name it ('its outcome was not checked'), and the census confirms the shape.

## Pattern Coverage (Step 0.5) — class record

- `jq --version`: jq-1.8.2. MTGJSON version: 5.3.0+20261129. `python --version`: Python 3 (Windows).
- **Class record: the parse-level census.** The defect is a property of the parsed shape: an `*Instead` node whose effect target is a non-context-ref filter naming the parent. Oracle prose cannot express that shape. It cannot tell an "instead" ConditionInstead swap from a replacement effect ("exile it instead"), a kicker swap, and so on. So the census runs over the parser's output for every printed card.
  - Command: `python -I .git/engine-implementer-runs/st10060/class/parse_census_full.py data/card-data.json`. Output: `.git/engine-implementer-runs/st10060/class/parse_census_full.txt`.
  - It walks every object in each card record. It selects nodes with an `*Instead` condition whose effect contains a parent-ref string (`ParentTarget` / `ParentTargetController` / `ParentTargetOwner` / `ParentTargetSlot`) anywhere. It then classifies each node by its effect's `target` / `recipient` / `player` slot.
  - `data/card-data.json` sha256 prefix `81364ff996082a6d`. The reviewer's independent jq walk (review r1, F8) gives the same figures.

  | Bucket | Nodes | Cards | Behavior under the fix |
  |---|---|---|---|
  | bare `ParentTarget` | 130 | (many) | context ref today, unchanged (first disjunct) |
  | bare `ParentTargetController` | 6 | Burn the Impure, Devour Intellect, Gruesome Discovery, Rest for the Weary, Vengeance Mission, Whispers of Emrakul | context ref today, unchanged |
  | no target slot | 4 | Archmage's Newt, Flare of Faith, Genemorph Imago, Sadistic Sacrament | `target_filter()` is `None`, unchanged (first disjunct) |
  | non-parent target, parent named in a hidden slot | 1 | Divine Resilience | `effect_parent_ref_slots` does not scan `GenericEffect.static_abilities`, so `effect_refs_parent_target` is false. It still adopts its own list, unchanged |
  | **composite** (non-context-ref filter naming the parent) | **3** | **Stitch Together, Dispense Justice, To the Slaughter** | **changed: keeps the parent's announced targets** |

  The predicate changes behavior only when `target_filter()` is a non-context-ref filter and `effect_refs_parent_target` holds. So the change set is exactly the three composite cards. The class is therefore "instead overrides whose subject is the parent's referent through a qualified filter". Today it has 3 printed members, and the fix covers any future card the parser emits in that shape.
- **Why the Oracle-level superset is not the class.** The r1 Oracle regex query (`class/classA.json`, count 213, 489 rulings, sha256 `6dd3bc0b81d5672c8ecffa130517a551ce18e722ed7717d3855bc5f9f0b55a21`) is kept only for reproducibility. It is a prose superset that admits replacement effects, kicker swaps, and context-ref overrides the fix does not touch. The parse census above replaces it as the record. No further Oracle reading round is run (review r1 F8).
- **Rulings that bind the design** (read for the three composite cards, plus Epicenter as the adopt-own control):
  - Stitch Together: "Checks the number of cards in your graveyard when it starts resolving. You may drop below seven cards during resolution, but that won't stop it from resolving." → rows A1 and A3 (boundary 7 vs 6; the target card counts while it is in the graveyard).
  - To the Slaughter: "Some delirium abilities that appear on instants and sorceries use the word "instead." … You only get the upgraded effect, not both effects." → row A5 (only the upgraded sacrifice happens; the parent's "creature or planeswalker" sacrifice does not also happen).
  - Dispense Justice: "The targeted player chooses which attacking creature(s) to sacrifice as Dispense Justice resolves." → row A6 (the targeted player is the chooser in the no-metalcraft prompt).
  - To the Slaughter's hybrid creature-planeswalker ruling binds only the deferred compound sacrifice (DEFERRED below).

## Sizing (phase 1 only)

| Unit | Behavior | Registration surfaces | Discriminating test |
|---|---|---|---|
| **A** | An instead override whose subject is the parent's referent through a qualified filter keeps the parent's announced targets after the swap (CR 608.2c + CR 115.10a) | `crates/engine/src/game/ability_utils.rs` (`apply_instead_swap` + new private predicate + unit test); `crates/engine/tests/integration/instead_override_parent_referent_10060.rs` (new); `crates/engine/tests/integration/shard_3.rs` (one `mod` line) | A1 (Stitch Together at 7 → battlefield) and A6 (Dispense Justice metalcraft → both attackers). Both fail on revert. |

- Dependency edges: none inside phase 1.
- Expected scope-path count: **3**. There are no fixture paths: no file under `crates/engine/tests/fixtures/` changes.
- Phase 1 fixes Stitch Together (closes #7850) and Dispense Justice, and makes To the Slaughter's delirium branch reach the targeted player (creature half only). #10060 stays open until phase 2.
- Phase-1 claims, and nothing more:
  - Stitch Together's threshold branch works.
  - Dispense Justice's metalcraft branch works.
  - To the Slaughter's delirium branch now sacrifices the creature half. The card stays unsupported.

## Step 1: Applicable skills

- `/card-test`: every runtime row uses spell cast → `resolve`, then `final_waiting_for` or an explicit prompt answer, and a completion boundary. The real-card route is `add_spell_to_hand_from_oracle` with verbatim Oracle text (card-test's sanctioned inline-Oracle route). No fixture shard is touched.
- `/casting-stack-conditions`: the instead swap is chain-resolution and condition machinery. Checklist coverage:
  - Condition evaluation (`instead_swap_applies`) is untouched.
  - The swap authority `apply_instead_swap` is the single fix site. Its consumers inherit the fix with no edits: the chain resolver in `effects/mod.rs`, `could_produce.rs`, `effects/stack_reach.rs`, `effects/deal_damage.rs`, `mana_abilities.rs` and `effects/token.rs`.
  - Runtime tests go through `apply()`.
- `/validate-cr-annotations`: every CR number below is grep-verified (Step 5).
- N/A for phase 1, with the reason:
  - `/add-engine-variant`: no variant is added.
  - `/oracle-parser`: no parser file changes.
  - `/add-interactive-effect` and `/add-frontend-component`: no `WaitingFor` or `GameAction` change.
  - `/add-card-data-pipeline`: parser output is unchanged, so there is no coverage flip and no fixture change.

## Step 2: Analogous trace

**Traced: ordinary chain inheritance of parent targets into a parent-referent continuation** (a non-instead "that card" continuation inheriting the parent's targets).

Trace path, in order:
- `crates/phase-ast/src/types/ability.rs`: `filter_refs_parent_target`, `effect_refs_parent_target`, `effect_requires_parent_target_object`, `effect_owns_resolution_zone_choice`, `TargetFilter::is_context_ref`.
- `crates/phase-parser/src/parser/oracle_effect/conditions.rs`: `try_parse_generic_instead_clause` → `build_instead_def` → `parse_child_ability_with_parent_target`, which wraps the result in `ConditionInstead`.
- `crates/engine/src/game/effects/mod.rs`: `resolve_ability_chain_step`. Swapped heads go through `instead_swap_applies` → `ability_utils::apply_instead_swap`. Non-swapped subs go through `should_propagate_parent_targets` → `can_inherit_parent_targets`.
- `crates/engine/src/game/ability_utils.rs`: `apply_instead_swap`, `node_has_stack_target_declaration`, `parent_target_controller`.
- Handlers:
  - `crates/engine/src/game/effects/change_zone.rs`: `resolve_with_arrivals` → `bound_move_members` → `effects::resolved_effect_object_ids` → `targeting::resolved_targets_with`.
  - `crates/engine/src/game/effects/sacrifice.rs`: `resolve` → `resolve_sacrifice_scope` → `targeting::resolve_effect_player_ref` → `ability_utils::parent_target_controller`.
- Tests: `ability_utils.rs::apply_instead_swap_preserves_sub_player_scope_and_optional` and `effects/mod.rs::condition_instead_swaps_when_met`.

What the trace established:
- For non-swapped subs, `can_inherit_parent_targets(sub)` (`effects/mod.rs`) is the single authority for "an empty-targeted child takes the parent's bound targets". It admits Resolution-timed subs when `effect_refs_parent_target(&sub.effect)` holds. It refuses subs that have any of: illegal local slots, an authoritative empty binding, chosen-group links, a resolution-owned zone choice, or a bare exile-link reference.
- The swap is the one path that bypasses it. A swapped node *replaces* the parent clause, so the override's referent question is the same question `can_inherit_parent_targets` answers for a continuation. The swap uses the narrower `is_context_ref()` proxy instead.
- `effect_owns_resolution_zone_choice` is false for Stitch Together's override, because `effect_requires_parent_target_object` is true for `And[ParentTarget, …]`.
- `node_has_stack_target_declaration` returns false at its first guard for Resolution timing (Stitch Together). For the Sacrifice overrides (Stack timing), `effect_stack_target_declaration_matching` reaches only the companion-player arm, which is keyed to `TargetPlayer`. **Unprobed:** I read that it answers false for `ParentTargetController`. Rows A5 and A6 prove it end to end.
- After the fix, the swapped node is `parent.clone()` with the parent's `targets` and target occurrences, because `mirror_targets_from` is not called. `parent_target_controller` returns the `TargetRef::Player`, so `resolve_sacrifice_scope(ParentTargetController)` names the targeted player. **Unprobed:** that `resolved_targets_with` falls through to `ability.targets` for `And[ParentTarget, …]`. Rows A1 and A2 prove it.

## Step 3: Files read

- `crates/engine/src/game/ability_utils.rs`:
  - `apply_instead_swap` and its doc block, re-read this round. It has no `effect_refs_parent_target` import today.
  - The unit test `apply_instead_swap_preserves_sub_player_scope_and_optional`.
  - `node_has_stack_target_declaration[_matching]`, re-read this round.
  - `parent_target_controller`.
- `crates/engine/src/game/effects/mod.rs`: `can_inherit_parent_targets` (`pub(crate)`, re-read this round), `has_resolution_owned_zone_choice`, the swap site in `resolve_ability_chain_step`, `instead_swap_applies`, `condition_instead_swaps_when_met`.
- `crates/engine/src/types/ability.rs`: `pub use phase_ast::types::ability::*;`, so `crate::types::ability::effect_refs_parent_target` resolves.
- `crates/phase-ast/src/types/ability.rs`: `TargetFilter::is_context_ref`, `filter_refs_parent_target`, `effect_refs_parent_target`, `effect_requires_parent_target_object`, `effect_owns_resolution_zone_choice`, `extract_target_filter_from_effect` (the Sacrifice carve-out).
- `crates/engine/src/game/effects/change_zone.rs` (`bound_move_members`), `crates/engine/src/game/effects/sacrifice.rs` (`resolve_sacrifice_scope`, `resolve` counted path through `EffectZoneChoice`), `crates/engine/src/game/targeting.rs` (`resolve_effect_player_ref`).
- Test infrastructure, this round. `crates/engine/src/game/scenario.rs`:
  - `add_spell_to_hand_from_oracle` → `CardBuilder::from_oracle_text` → `from_oracle_text_with_keywords` → `build_face_from_oracle` → `parse_oracle_with_cleave_brackets`, the same parse authority the card-data pipeline uses. So the spell carries the live parser's output for the verbatim text, with no fixture involved.
  - `add_creature`, `add_vanilla`, `add_basic_land`, `add_artifact_from_oracle`, `add_creature_to_graveyard`, `add_land_to_graveyard`, `add_artifact_to_graveyard`, `add_spell_to_graveyard`, `with_graveyard`, `with_library_top`, `CardBuilder::with_mana_cost`.
  - `GameRunner::declare_attackers`, `cast`, `act`, `advance_until_stack_empty`.

  None of these reads the integration fixture.
- `crates/engine/tests/integration/blocked_history_primitive.rs`: the pattern for driving combat and casting a defending player's instant (`add_spell_to_hand_from_oracle(P1, …).with_mana_cost(ManaCost::zero())`, `declare_attackers`, priority hand-off).
- `crates/engine/tests/integration/shard_3.rs`: its header range is [`dark_confidant_upkeep`, `issue_5274_call_the_spirit_dragons`). The neighbours are `instead_override_multi_clause_body` then `integration_adventure`.

## Step 3.5: Probes

No compiled probe was run (memory-limited machine; the caller asked for no builds). The census was re-run (python, above) and reproduces the reviewer's figures.

| Assertion | Status | Discharged by |
|---|---|---|
| The swapped node's targets are `[]` today for the three composite overrides | Owner-measured (v0.141.0 / ab77a9271); not re-measured | A1, A5, A6 fail on revert |
| `node_has_stack_target_declaration(sub)` is false for the Stitch Together override | Read (first guard: timing ≠ Stack) | A1 |
| `node_has_stack_target_declaration(sub)` is false for the Dispense Justice / To the Slaughter overrides | **Unprobed**, read only | A5, A6 |
| `can_inherit_parent_targets(sub)` is true for all three overrides | Read, conjunct by conjunct | A1, A5, A6 |
| ChangeZone resolves the retained parent target through `And[ParentTarget, …]` | **Unprobed** | A1, A2 |
| The scenario's live parse of each verbatim Oracle text gives the same node shape as the card-data export (same parse authority, `parse_oracle_with_cleave_brackets`) | **Unprobed**, read only | A1/A2/A6 positives (a different shape cannot put the card onto the battlefield or sacrifice two attackers) |
| Epicenter's override still adopts its own (empty) list | Read (no parent-ref string in the effect; census bucket confirms) | A7 |
| To the Slaughter's trailing `Unimplemented` sub does not block completion | **Unprobed** | A5's completion boundary (stack empty + `Priority`) |

The executor's first verification step is to run A1 on the unfixed tree and see it fail (red), then make the edit and see it pass (green).

## Step 4: Architectural answers

### Building Blocks
- `crate::game::effects::can_inherit_parent_targets`: the existing single authority for "an empty-targeted child takes the parent's targets". Reused.
- `crate::game::ability_utils::node_has_stack_target_declaration`: the existing declaration-witness authority, including empty optional declarations. It guards the declared-but-empty shape.
- `crate::types::ability::effect_refs_parent_target` (phase-ast, re-exported): the effect-level parent-ref scan.
- `TargetFilter::is_context_ref`: kept as the first disjunct, so behavior is byte-identical for bare context refs and `None` filters.
- **Not extended:** `TargetFilter::is_context_ref`. Making composites context refs would change many consumers that deliberately distinguish "names the parent inside a filter" from "is a bare referent", among them slot building, `fight_subject_needs_target_slot`, `names_resolution_chosen_recipient` and `effect_owns_resolution_zone_choice`. The swap question is narrower and already has an authority.

### Logic Placement
- Owning function: `ability_utils::apply_instead_swap`. It gets a new private predicate, `instead_override_reads_parent_targets(sub: &ResolvedAbility) -> bool`, placed directly above it.
- Callers that need no edits: the `resolve_ability_chain_step` swap site, `could_produce.rs`, `effects/stack_reach.rs`, `effects/deal_damage.rs`, `effects/token.rs`, `mana_abilities.rs`. Stack-reach, could-produce and AI previews become consistent with resolution.
- Consumers whose binding changes, for the three composite cards only:
  - `change_zone::bound_move_members`: returns the retained card, so no pick path is entered.
  - `sacrifice::resolve_sacrifice_scope(ParentTargetController)`: resolves to the targeted player.
  - `could_produce` / `stack_reach`: see the parent target.
- No signature changes.

### Rust Idioms
The fix is a pure predicate over existing types: `Option::is_none_or`, with `&&` / `||` over existing authorities. No new enum, no bool field, no wildcard.

### Nom Compliance
N/A: no file under `crates/phase-parser/src/parser/` changes.

### Extension vs Creation
Extends the swap's target-list rule by delegating to the existing inheritance authority. No new pattern.

### Analogous Trace
See Step 2.

### Variant Discoverability
N/A: no variant is added.

### Identity / Provenance Contract

| Item | Answer |
|---|---|
| Source phrase | "that card" (Stitch Together), "that player" / "That player" (To the Slaughter, Dispense Justice) inside an instead clause |
| Rules concept | CR 608.2c (later text modifies earlier text; the instead clause replaces the instruction). CR 115.10a (being affected is not being a target; the override announces no target). |
| Selected authority | The parent instruction's announced target: an object (Stitch Together) or a player (Dispense Justice, To the Slaughter) |
| Binding time | Announced at cast (CR 601.2c). Re-validated at resolution (CR 608.2b) on the parent node. |
| Live vs latched | The announcement is latched (the parent's `targets` and target occurrences). Legality is re-checked live at resolution. |
| Storage | `ResolvedAbility.targets` and the parent node's target-occurrence records. The swapped node is `parent.clone()` and keeps them. |
| Consumer | `apply_instead_swap` → `change_zone::bound_move_members` / `sacrifice::resolve_sacrifice_scope` |
| Invalidation | Single-target census cards: the spell does not resolve when its only target is illegal (CR 608.2b), so the swap is never reached. Multi-target parents (no census card) would keep the parent's validated list, and `has_authoritative_empty_binding()` blocks fallbacks. |
| Multi-authority hostile | An override that declares its own target which also names the parent keeps adopting its own list, because `node_has_stack_target_declaration` holds. Unit row A10, second case (declared, optional, empty). |

### Verification Matrix

Test file: `crates/engine/tests/integration/instead_override_parent_referent_10060.rs`, registered in `crates/engine/tests/integration/shard_3.rs`.

**Card construction (F1). No fixture is touched.**
- Each spell is built with `scenario.add_spell_to_hand_from_oracle(player, "<Name>", is_instant, <CONST>).with_mana_cost(ManaCost::zero())`, where `<CONST>` is the verbatim MTGJSON Oracle text from Step 0, em dash included.
  - Stitch Together: `false` (sorcery).
  - Dispense Justice: `true` (instant).
  - To the Slaughter: `true` (instant).
  - Epicenter: `false` (sorcery).
  - Cremate: `true` (instant).
- This path runs the live parser (`build_face_from_oracle` → `parse_oracle_with_cleave_brackets`), so the test exercises the real parse of the real text.
- Every other object is a synthetic scenario object that needs no fixture:
  - creatures: `add_creature` / `add_vanilla`
  - lands: `add_basic_land`
  - artifacts: `add_artifact_from_oracle(player, "<name>", "")`
  - graveyard cards: `add_creature_to_graveyard`, `add_land_to_graveyard`, `add_artifact_to_graveyard`, `add_spell_to_graveyard`, `with_graveyard`
  - library cards: `with_library_top`
- No `CardDatabase` and no `add_real_card` is used. A planeswalker is not needed in phase 1.

**Entry point and completion.**
- Entry: `runner.cast(spell).target_object(..)` / `.target_player(..)`, then `.resolve()`. Where a response is needed, use `.commit()` plus `GameAction::PassPriority`.
- Completion boundary: stack empty **and** `WaitingFor::Priority`, or the intended prompt asserted unconditionally.

| # | Claim | Seam | Setup / entry | Revert-failing assertion | Paired positive / reach guard | Hostile / sibling |
|---|---|---|---|---|---|---|
| A1 | Stitch Together with exactly 7 cards in P0's graveyard (the target creature card is one of them) returns the target to the battlefield | `apply_instead_swap` → `change_zone::bound_move_members` | P0 graveyard = target creature card (`add_creature_to_graveyard`) + 6 other cards (`with_graveyard`). P0 casts Stitch Together targeting it in a main phase. | `zone_of(target) == Battlefield`, and the target is not in hand. On revert it stays in the graveyard. | Stack empty + `Priority` | — |
| A2 | Same, with a mixed 7+ graveyard and a second creature card present | same | Two creature cards in the graveyard; target the second | Only the targeted card is on the battlefield | `zone_of(other) == Graveyard` (no fresh resolution pick happened) | Multi-candidate pool: a "pick" regression would prompt or move the wrong card |
| A3 | Boundary: 6 cards in the graveyard (target included) → hand, not battlefield | `instead_swap_applies` (unchanged) + base path | 6 cards in the graveyard | `zone_of(target) == Hand` | A1 is the 7 → Battlefield side | Reference reading R1 |
| A4 | Without threshold (1 card) → hand | base path | Only the target is in the graveyard | `zone_of(target) == Hand` | A1 positive | Reference reading R1 |
| A5 | To the Slaughter with delirium: the swapped Sacrifice reaches the **targeted player**, who sacrifices a creature (creature half only) | `apply_instead_swap` → `sacrifice::resolve_sacrifice_scope(ParentTargetController)` | P0 graveyard with 4 card types: `add_artifact_to_graveyard`, `add_creature_to_graveyard`, `add_spell_to_graveyard(.., true)`, `add_land_to_graveyard`. P1 controls exactly one creature and no planeswalker. P0 controls a creature. P0 casts To the Slaughter targeting P1. | P1's creature is in P1's graveyard. On revert (targets `[]`) nothing is sacrificed. | Stack empty + `Priority`. P0's creature is still on the battlefield (wrong-player fallback guard: `resolve`'s `affected` falls back to `ability.controller` when the scope is empty). | The planeswalker half is **not** asserted (DEFERRED, see below) |
| A6 | Dispense Justice with metalcraft: the targeted player sacrifices two attacking creatures | `apply_instead_swap` → `sacrifice::resolve` counted path | P0 active, at `PreCombatMain`. P0 controls 3 creatures. P1 controls 3 artifacts (`add_artifact_from_oracle(P1, .., "")`) and holds Dispense Justice. P0 declares 2 of its creatures as attackers with `runner.declare_attackers(..)` (attack target P1) and keeps 1 back. Assert `waiting_for == WaitingFor::Priority { player: P0 }` unconditionally. P0 acts `GameAction::PassPriority`, then assert `waiting_for == WaitingFor::Priority { player: P1 }` (CR 117.3d). Do not use `give_priority` or any other direct state write. P1 casts Dispense Justice targeting P0, commits, and both players pass to resolve. Take only the imports and constant layout from `blocked_history_primitive.rs`. | Both attackers are in P0's graveyard. The non-attacker is on the battlefield. On revert, nothing is sacrificed: the caster's fallback (P1) controls no attackers, so the fallback cannot mask a revert. | `Priority` + empty stack | Without metalcraft (P1 controls 2 artifacts): `final_waiting_for()` is `EffectZoneChoice{player: P0, count: 1}`, asserted unconditionally. Answer with one attacker: exactly that one is sacrificed (the Dispense Justice ruling: the targeted player chooses). |
| A7 | Epicenter keeps working (preservation, derived from the Oracle text): with threshold, each player sacrifices all lands they control | the `apply_instead_swap` adopt branch (`effect_refs_parent_target` false) | P0 graveyard ≥7 (`with_graveyard`). Each player controls 2 lands (`add_basic_land`). P0 casts Epicenter targeting P1. | All 4 lands are in graveyards | Without threshold: `final_waiting_for()` is `EffectZoneChoice` for P1 with count 1 (P1 controls 2 lands), asserted unconditionally. Answer with one land: exactly that land is in P1's graveyard, P1's other land and both of P0's lands stay on the battlefield, then stack empty + `Priority`. | Reference reading R2 |
| A8 | (preservation, not revert-failing) With its only target gone from the graveyard, Stitch Together does not resolve (CR 608.2b, the all-targets-illegal sentence). It goes to P0's graveyard and no card moves. This row does not exercise `apply_instead_swap`. | — | P0 has a 7-card graveyard including the target. P1 holds Cremate and has a library card (`with_library_top`), so Cremate's draw is legal. P0 casts Stitch Together and commits, then passes priority. P1 casts Cremate targeting the creature card. Resolve both. | — | The target is in exile. Stitch Together is in P0's graveyard. No card is on P0's battlefield from the graveyard. Stack empty + `Priority`. | — |
| A10 (unit, `ability_utils.rs`) | A parent-referent override with no declaration keeps the parent's list: `And[ParentTarget, Typed{InZone Graveyard}]` ChangeZone, Resolution timing, `targets = []` | `instead_override_reads_parent_targets` | Parent `targets = [Object(c)]` | `swapped.targets == [Object(c)]`. On revert, `[]`. | — | Second case: an "up to one target … that player controls" sub with empty `targets` and Stack timing must adopt its own (empty) list, because the declaration witness holds. No printed card has a declared-target instead override that also names the parent (parse census over every `*Instead` node: 0). Nearest printed card: Divine Resilience, 'Kicker {2}{W} … Target creature you control gains indestructible until end of turn. If this spell was kicked, instead any number of target creatures you control gain indestructible until end of turn.' Its kicked override declares its own, possibly empty, target list (CR 601.2c), and the swap must adopt it rather than the parent's. The guard keeps today's adopt-own semantics for that shape (needed so a zero-target declaration is never widened to the parent's target). |
| A11 (unit, existing) | The three cases in `apply_instead_swap_preserves_sub_player_scope_and_optional` still hold | — | unchanged | unchanged | — | Proves the first disjunct preserves behavior |

Coverage status impact: none.
- Stitch Together, Dispense Justice and Epicenter are already `supported: true`.
- To the Slaughter stays `supported: false`: its `Unimplemented` leg is untouched.
- Parser output is unchanged. No Oracle text is newly accepted, and no card data or fixture is regenerated.

### Reference Readings
- **R1 (A3/A4, base path → hand).** Derived from the Oracle text: "Return target creature card from your graveyard to your hand." When threshold is not met, the instead clause does not apply (CR 608.2c), so the card goes to hand. Today's engine reading is not measured here (the owner reports it correct). A3/A4 assert the derived value, so no parity is copied.
- **R2 (A7, Epicenter).** Derived from the Oracle text. Threshold met: "Each player sacrifices all lands they control" replaces the targeted sacrifice. Threshold not met: only the targeted player sacrifices one land, of their choice. The engine reading is not measured. A7 asserts the derived values, not "same as before".

## Step 5: Implementation steps (phase 1)

CR numbers, grep-verified in `docs/MagicCompRules.txt` this round:

| CR | Line | Subject |
|---|---|---|
| 608.2b | 2795 | targets re-checked; all-illegal → doesn't resolve |
| 608.2c | 2799 | instructions in order; later text modifies earlier |
| 115.10a | 890 | being affected ≠ being a target |
| 601.2c | 2467 | announce targets |
| 701.21a | 3457 | sacrifice |
| 609.3 | 2853 | do as much as possible |
| 117.3d | 958 | a passing player's priority goes to the next player |

Threshold, metalcraft and delirium are ability words with no rules meaning (CR 207.2c, line 1500). Do not cite a CR for them.

1. **`crates/engine/src/game/ability_utils.rs`**
   a. Directly above `apply_instead_swap`, add:
      ```rust
      /// CR 608.2c + CR 115.10a: Whether a swapped-in "instead" override acts on
      /// the parent instruction's announced targets rather than owning a target
      /// choice of its own. A bare context ref ("that card") and a qualified
      /// reference to the parent's referent ("that card from your graveyard",
      /// "that player sacrifices …") declare no target, so the override's own
      /// list is empty by construction; the parent's announced list is the
      /// referent. An override that declares its own target (CR 601.2c) keeps
      /// its own resolution-validated list (CR 608.2b).
      fn instead_override_reads_parent_targets(sub: &ResolvedAbility) -> bool {
          sub.effect
              .target_filter()
              .is_none_or(TargetFilter::is_context_ref)
              || (crate::types::ability::effect_refs_parent_target(&sub.effect)
                  && !node_has_stack_target_declaration(sub)
                  && crate::game::effects::can_inherit_parent_targets(sub))
      }
      ```
      `effect_refs_parent_target` is not imported in this file today. Either use the full path shown, or add it to the existing `use crate::types::ability::{…}` list.
   b. In `apply_instead_swap`, replace the final
      `if sub.effect.target_filter().is_some_and(|filter| !filter.is_context_ref()) { overridden.mirror_targets_from(sub); }`
      with `if !instead_override_reads_parent_targets(sub) { overridden.mirror_targets_from(sub); }`.
      Rewrite the comment above it to say: an override with its own declared target adopts its validated list, and a context-ref **or parent-referent** override retains the parent's announced targets (CR 608.2b + CR 601.2c + CR 608.2c).
   c. Update the function's doc paragraph on `targets` ("a context-ref override preserves the parent's announced targets") to: "an override that names the parent's referent — bare or inside a qualified filter — preserves the parent's announced targets (see `instead_override_reads_parent_targets`)".
   d. In the existing `#[cfg(test)]` module next to `apply_instead_swap_preserves_sub_player_scope_and_optional`, add the unit test `apply_instead_swap_parent_referent_override_keeps_parent_targets`, covering both cases of row A10.
      - Build both cases with `ResolvedAbility::new(...)`, like the neighbouring test, and set `target_choice_timing` explicitly.
      - For the second case, use a non-Sacrifice targeted effect whose filter names the parent (for example `Effect::Destroy` with `Typed{creature, controller: ParentTargetController}`), Stack timing, an "up to one" `multi_target` spec, and empty `targets`. Assert `node_has_stack_target_declaration(&sub)` as a reach guard before asserting `swapped.targets.is_empty()`. If the witness does not hold, stop and report it to the orchestrator. Do not drop the assertion.
2. **`crates/engine/tests/integration/instead_override_parent_referent_10060.rs`** (new): rows A1–A8.
   - Module doc: "Closes #7850; refs #10060". Give the verbatim Oracle text of each card as a `const`, the CR basis (608.2c, 115.10a, 608.2b), and a note that To the Slaughter's planeswalker half is deferred.
   - Imports follow `blocked_history_primitive.rs` (`engine::game::scenario::{GameRunner, GameScenario, P0, P1}`, `engine::game::combat::AttackTarget`, `engine::types::actions::GameAction`, `engine::types::game_state::WaitingFor`, `engine::types::mana::ManaCost`, …).
   - Each test asserts stack empty and `WaitingFor::Priority`, or asserts the intended prompt unconditionally.
3. **`crates/engine/tests/integration/shard_3.rs`**: add `mod instead_override_parent_referent_10060;` between `mod instead_override_multi_clause_body;` and `mod integration_adventure;` (byte order).
4. No fixture, card-data, or coverage file changes.
5. Run `cargo fmt --all`. Then verify (Tilt is not available on this machine; run the targeted tests directly with `-j 2`):
   - `cargo test -j 2 -p phase-engine --test integration_3 instead_override_parent_referent_10060`
   - `cargo test -j 2 -p phase-engine --lib apply_instead_swap`
   - First observe A1, A2, A5, A6 and A10 failing with step 1b reverted, then passing. If any of them passes on the reverted tree, stop and report it.
   - Run clippy on the engine crate (`-j 2`) before handing off.

## DEFERRED (not phase 1): Unit B, the compound "a creature and a planeswalker" sacrifice

This is not designed in this plan. A later phase, or a follow-up issue, needs its own Step 3, its own `/add-engine-variant` gate, and a full plan review.

- Class (r1's census, `class/classB_cards.txt`): To the Slaughter, Structural Collapse, Release (Release // Dawn) and Perilous Predicament. Largepox shares the sacrifice leg only.
- Rows deferred:
  - B1: the parse shape for each class card.
  - B2: To the Slaughter becomes `supported: true`.
  - **B3: To the Slaughter with delirium → the targeted player sacrifices a creature AND a planeswalker.** This is the owner's required runtime test.
  - B4: the prompt, with distinctness.
  - B5: the hybrid creature-planeswalker ruling.
  - B6: Structural Collapse.
  - B7: Release.
  - B8: To the Slaughter without delirium, unchanged.
  - B9: an empty leg (CR 609.3).
- The phase-1 PR says "Closes #7850" and "Refs #10060", never "Closes #10060". #10060's Expected behavior states: "To the Slaughter with delirium makes the targeted player sacrifice a creature and a planeswalker." Phase 1 delivers only the creature half, so the issue's acceptance, and the owner's required runtime test (To the Slaughter delirium → creature AND planeswalker), stays DEFERRED(phase 2). If the owner declines phase 2, #10060 stays open or a follow-up issue is filed for the compound sacrifice before the PR merges.

## Notes for the orchestrator
- Pre-existing, not introduced: an override with Resolution timing that names the parent only through metadata, and also wants a fresh resolution-time recipient, now inherits exactly as an ordinary continuation does (`can_inherit_parent_targets`). The census shows no printed card with that shape.
- Census reproduction artifacts: `.git/engine-implementer-runs/st10060/class/parse_census_full.py` and `parse_census_full.txt`, new this round. The r1 artifacts are retained.
