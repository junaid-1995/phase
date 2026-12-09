# Plan r1 — phase-rs/phase#10060 (and #7850): "instead" overrides that name the parent's target

BASE_SHA e83bc894563a161dcc58794a88878e05f1e0e99d. Mode: ordinary. Budget: standard.

## 0. Premise verification (Step 0)

Oracle text, verified verbatim against MTGJSON AtomicCards (`data/mtgjson/AtomicCards.json`, meta.version `5.3.0+20261129`):

- **Stitch Together**: "Return target creature card from your graveyard to your hand.\nThreshold — Return that card from your graveyard to the battlefield instead if there are seven or more cards in your graveyard." Matches the brief.
- **To the Slaughter**: "Target player sacrifices a creature or planeswalker of their choice.\nDelirium — If there are four or more card types among cards in your graveyard, instead that player sacrifices a creature and a planeswalker of their choice." Matches.
- **Dispense Justice**: "Target player sacrifices an attacking creature of their choice.\nMetalcraft — That player sacrifices two attacking creatures of their choice instead if you control three or more artifacts." Matches.
- **Epicenter**: "Target player sacrifices a land of their choice.\nThreshold — Each player sacrifices all lands they control instead if there are seven or more cards in your graveyard." Matches. (`jq` hit an out-of-memory error while printing this card's rulings; the text comes from `data/card-data.json`'s `oracle_text`, which carries the same MTGJSON text.)

Parser output on this base (`jq '.["<name>"].abilities' data/card-data.json`, an export dated the day of this run):

| Card | Parent node | Instead node (ConditionInstead sub) |
|---|---|---|
| Stitch Together | `ChangeZone Graveyard→Hand`, target `Typed{Creature, You, InZone Graveyard}` | `ChangeZone Graveyard→Battlefield`, target `And[ParentTarget, Typed{InZone Graveyard, Owned You}]`, `target_choice_timing: Resolution`, inner `GraveyardSize(Controller) >= 7` |
| Dispense Justice | `Sacrifice Typed{Creature, Attacking, controller TargetPlayer}` count 1 | `Sacrifice Typed{Creature, Attacking, controller ParentTargetController}` count 2 |
| To the Slaughter | `Sacrifice Or[Creature/TargetPlayer, Planeswalker/TargetPlayer]` count 1 | `Sacrifice Typed{Creature, controller ParentTargetController}` count 1, then a sub `Unimplemented{unrecognized_clause_head, "a planeswalker of their choice"}` |
| Epicenter | `Sacrifice Typed{Land, TargetPlayer}` | `Sacrifice Typed{Land, ScopedPlayer}` count = ObjectCount, `player_scope: All` |

Coverage (`data/coverage-data.json`): Stitch Together, Dispense Justice and Epicenter are `supported: true`. To the Slaughter is `supported: false` (gap: `Effect:unrecognized_clause_head` "a planeswalker of their choice").

**The premise holds, with one correction.** The owner's hypothesis is right about the shared cause. `apply_instead_swap` (`crates/engine/src/game/ability_utils.rs`) mirrors the sub's targets whenever `sub.effect.target_filter()` is `Some` and not `is_context_ref()`. `TargetFilter::is_context_ref` (`crates/phase-ast/src/types/ability.rs`) recognises bare `ParentTarget` / `ParentTargetController`, but not `And[ParentTarget, …]` or `Typed{controller: ParentTargetController}`. The sub declares no target of its own. Its list is therefore `[]`, and the mirror replaces the parent's announced target with that empty list.

**Correction to the brief.** To the Slaughter has a second, independent defect, a parser gap. "sacrifices a creature and a planeswalker of their choice" is split into a creature-only Sacrifice followed by an `Unimplemented` leg. Fixing the swap alone would make the delirium branch sacrifice only a creature. The required test ("a creature AND a planeswalker") needs a second unit: a compound one-of-each sacrifice (Unit B below). Dispense Justice is a third card affected by the same swap defect (shape `Typed{controller: ParentTargetController}`). This was found by the census, not reported.

## Pattern Coverage (Step 0.5)

### Unit A census: instead overrides whose subject is the parent's target through a qualified filter

- `jq --version`: jq-1.8.2. MTGJSON version: 5.3.0+20261129.
- **Oracle-level query (over-inclusive, recorded for reproducibility).** The skill's command was run verbatim with `add: []`, `drop: []`, `kw: ""` and the regex in `.git/engine-implementer-runs/st10060/class/regexA.txt`:
  `\btarget [^.]*\.\s*([^.—]*— )?(If [^,.]*, )?[^.]*(\bthat (card|player|creature|permanent|artifact|land|spell|opponent)\b[^.]*\binstead\b|\binstead\b[^.]*\bthat (card|player|creature|permanent|artifact|land|spell|opponent)\b)`
  Output: `.git/engine-implementer-runs/st10060/class/classA.json`, count 213, 489 distinct rulings, `masked_only` empty, sha256 of `jq -cS . classA.json` = `6dd3bc0b81d5672c8ecffa130517a551ce18e722ed7717d3855bc5f9f0b55a21`.
  Prose regex cannot tell a ConditionInstead swap from a replacement effect ("exile it instead"), a kicker swap, and so on, so this selection is a superset. **Not done:** the 213 cards and 489 rulings were not all read. Only the rulings on the four named cards were read; the shared top rulings (kicker, flashback, landfall) do not bind this design. A reviewer who needs the full Oracle-level reading should treat this as an open item.
- **Design-binding census (parse level).** The engine bug depends on the parsed shape, not the prose. A jq walk over `data/card-data.json` (`.git/engine-implementer-runs/st10060/class/parse_census.jq`, output `parse_census.txt`) lists every ability node, spell or trigger, that:
  - has an `*Instead` condition,
  - has an effect target that names the parent (`ParentTarget` / `ParentTargetController` / `ParentTargetOwner` / `ParentTargetSlot` anywhere inside it),
  - and whose target is **not** a bare context ref.

  Result: **3 cards**, namely Stitch Together (`And`), Dispense Justice and To the Slaughter (`Typed{controller: ParentTargetController}`). A broader walk found every instead node whose effect contains any parent-ref string: **143 nodes**. 129 carry a bare `ParentTarget` and 5 a bare `ParentTargetController`; both are context refs today and are unaffected. The remaining non-bare entries are `GenericEffect.static_abilities[].affected = ParentTarget` (Archmage's Newt, Divine Resilience, Flare of Faith, Genemorph Imago), where `target_filter()` does not expose a composite filter, and SearchLibrary `target_player = ParentTarget` (Sadistic Sacrament). None of these is a composite non-context-ref filter.
- Rulings that bind the design:
  - Stitch Together: "Checks the number of cards in your graveyard when it starts resolving. You may drop below seven cards during resolution, but that won't stop it from resolving." → Verification Matrix row A3 (boundary 6 vs 7; the target card counts while it is in the graveyard).
  - To the Slaughter: "Some delirium abilities that appear on instants and sorceries use the word "instead." … They check that number only while they're resolving and don't count themselves … You only get the upgraded effect, not both effects." → rows A5 and B3 (only the upgraded effect).
  - To the Slaughter: "If the delirium ability applies, that player must sacrifice a creature object and a planeswalker object if able. In the unusual case that the player controls a single permanent that's both a creature and a planeswalker, that player must sacrifice another creature or planeswalker (unless they control no other creatures and no other planeswalkers)." → Unit B, rows B4 and B5.
  - Dispense Justice: "The targeted player chooses which attacking creature(s) to sacrifice as Dispense Justice resolves." → row A6 (the targeted player is the chooser).

### Unit B census: compound one-of-each sacrifice "sacrifices a X and a Y of their choice"

`jq -r 'to_entries[] | select((.value.oracle_text//"") | test("sacrifices (an?|one) [^.:]* and (an?|one) [^.:]* of their choice"; "i")) | .key' data/card-data.json`, saved to `.git/engine-implementer-runs/st10060/class/classB_cards.txt`, gives 4 cards:

- **To the Slaughter**: see above.
- **Structural Collapse**: "Target player sacrifices an artifact and a land of their choice. Structural Collapse deals 2 damage to that player." Today the second leg is `Unimplemented`.
- **Release** (Release // Dawn): "Each player sacrifices an artifact, a creature, an enchantment, a land, and a planeswalker of their choice." Today it is a single `Or` with count 1; coverage reports it `Misparse:wrong_count`.
- **Perilous Predicament**: "Each opponent sacrifices an artifact creature and a nonartifact creature of their choice." Today the second leg is `Unimplemented`.

Largepox ("…then sacrifices an artifact, a creature, an enchantment, a land, a planeswalker, and a tribal permanent, then…", `Misparse:wrong_count`) shares the clause but has other unparsed clauses. It is in the class for the sacrifice leg only. Cost-side "Sacrifice a creature and a Swamp" (Viscerid Drone, Jarad) is CR 118 cost text with no "of their choice", and is outside the class.

## Sizing

Units (one unit = one mechanic, one skill-checklist pass):

| Unit | Behavior | Registration surfaces | Discriminating test |
|---|---|---|---|
| **A** | An instead override whose subject is the parent's target through a qualified filter keeps the parent's announced targets after the swap (CR 608.2c + CR 115.10a) | `crates/engine/src/game/ability_utils.rs` (`apply_instead_swap` + new private predicate + unit tests); `crates/engine/tests/integration/instead_override_parent_referent_10060.rs` (new); `crates/engine/tests/integration/shard_3.rs` (one `mod` line) | A1/A2 (Stitch Together 7+ → battlefield) and A6 (Dispense Justice metalcraft → both attackers). Both fail on revert. |
| **B** | Compound one-of-each sacrifice: "sacrifices a X and a Y [and a Z…] of their choice". Each leg is filled by a distinct permanent; the selection is a maximum assignment (CR 701.21a + CR 609.3 + To the Slaughter ruling) | `crates/phase-ast/src/types/ability.rs` (`SacrificeSelection` variant); `crates/phase-parser/src/parser/oracle_effect/imperative.rs` (sacrifice arm: list-of-legs combinator); `crates/engine/src/game/effects/sacrifice.rs` (resolver branch + matching helper); a resolution prompt carrier (see B-Interaction; at least `crates/engine/src/types/game_state.rs`, `crates/engine/src/game/engine_resolution_choices.rs`, `crates/engine/src/game/interaction.rs`, `crates/engine/src/ai_support/candidates.rs`, the client modal + `client/src/adapter/types.ts`); a protocol-version record if `WaitingFor` changes shape; fixture lines (excluded); tests | B3 (To the Slaughter delirium → creature AND planeswalker), B4 (prompt + distinctness), B6 (Structural Collapse), B7 (Release) |

Dependency edges: **A → B (To the Slaughter's runtime only).** The To the Slaughter test needs Unit A's retention of the targeted player and Unit B's compound sacrifice. Unit B's parser and resolver do not depend on A for Structural Collapse or Release.

Expected scope-path count, using the phase-fit counting rule:
- Unit A: 3 (ability_utils.rs, the new integration test file, shard_3.rs). The fixture shard lines for `s.jsonl` / `d.jsonl` / `e.jsonl` / `t.jsonl` are excluded as test fixtures.
- Unit B: about 10–12 (types/ability.rs (phase-ast), imperative.rs, sacrifice.rs, game_state.rs, engine_resolution_choices.rs, interaction.rs, candidates.rs, phase-ai decision/search if the prompt is new, the client modal + adapter types, a test file, its shard root). The protocol-version record is excluded.
- Total: about 13–15 paths across 2 units, spanning parser, engine, AI and frontend.

**Recommendation to the phase-fit gate: decompose.**
- **Phase 1 = Unit A.** This is a green-tree seam: To the Slaughter keeps its honest `Unimplemented` leg and stays `supported: false`. Phase 1 closes Stitch Together (#10060 / #7850 headline) and Dispense Justice.
- **Phase 2 = Unit B.** It finishes To the Slaughter and fixes Structural Collapse, Release and Perilous Predicament.

Unit B's prompt carrier needs its own Step 3 reading (see B-Interaction) that this round did not finish. Rows that need phase 2 are marked `DEFERRED(phase 2)`.

## Step 1: Applicable skills

- `/card-test`: every runtime row (spell cast → `resolve`, `final_waiting_for`, explicit prompt answers).
- `/casting-stack-conditions`: the instead swap is chain-resolution and condition machinery (Unit A).
- `/validate-cr-annotations`: every CR annotation below was grep-verified (Step 5).
- Unit B (phase 2): `/oracle-parser` (sacrifice arm, nom mandate), `/add-engine-variant` (new `SacrificeSelection` variant; gate run in the phase-2 plan), `/add-interactive-effect` (resolution-time choice), `/add-frontend-component` (only if the prompt carrier is new or changes display), `/add-card-data-pipeline` (coverage flip, fixture splice).

Checklist coverage for Unit A (from `/casting-stack-conditions`): condition evaluation stays untouched (`instead_swap_applies`). The swap authority is the single fix site, and its downstream consumers (`effects/mod.rs` chain resolver, `could_produce.rs`, `stack_reach.rs`, `deal_damage.rs`, `mana_abilities.rs`, `token.rs`) inherit the fix with no edits. Runtime tests go through `apply()`. The add-engine-variant, frontend and AI checklist steps are N/A for Unit A: it adds no variant, no `WaitingFor` and no `GameAction`.

## Step 2: Analogous trace

**Traced: ordinary chain inheritance of parent targets into a parent-referent continuation.** Example: a non-instead "that card" continuation that inherits the parent's targets. Trace path:

`crates/phase-ast/src/types/ability.rs` (`filter_refs_parent_target`, `effect_refs_parent_target`, `effect_requires_parent_target_object`, `effect_owns_resolution_zone_choice`, `TargetFilter::is_context_ref`) → `crates/phase-parser/src/parser/oracle_effect/conditions.rs` (`try_parse_generic_instead_clause` → `build_instead_def` → `parse_child_ability_with_parent_target`, which wraps in `ConditionInstead`) → `crates/engine/src/game/effects/mod.rs` (`resolve_ability_chain_step`: `head_was_swapped` / `instead_swap_applies` → `ability_utils::apply_instead_swap`; for non-swapped subs `should_propagate_parent_targets` → `can_inherit_parent_targets`) → `crates/engine/src/game/ability_utils.rs` (`apply_instead_swap`, `node_has_stack_target_declaration`, `defers_conditional_target_selection`) → handlers `crates/engine/src/game/effects/change_zone.rs` (`resolve_with_arrivals` → `bound_move_members` → `effects::resolved_effect_object_ids` → `targeting::resolved_targets_with`) and `crates/engine/src/game/effects/sacrifice.rs` (`resolve` → `resolve_sacrifice_scope` → `targeting::resolve_effect_player_ref` → `ability_utils::parent_target_controller`) → tests `ability_utils.rs::apply_instead_swap_preserves_sub_player_scope_and_optional`, `effects/mod.rs::condition_instead_swaps_when_met`.

What the trace established:
- For non-swapped subs, `can_inherit_parent_targets(sub)` is the single authority for "an empty-targeted child takes the parent's bound targets". It already admits Resolution-timed subs when `effect_refs_parent_target(&sub.effect)`. It refuses subs with illegal local slots, an authoritative empty binding, chosen-group links, a resolution-owned zone choice, or a bare exile-link reference.
- The swap is the one path that bypasses it. A swapped node *replaces* the parent clause, so the override's referent question is the same question `can_inherit_parent_targets` answers for a continuation. The swap instead uses the narrower `is_context_ref()` proxy.
- `effect_owns_resolution_zone_choice` is false for Stitch Together's override, because `effect_requires_parent_target_object` is true for `And[ParentTarget, …]`. So `has_resolution_owned_zone_choice(sub)` does not block inheritance.
- `extract_target_filter_from_effect` returns `None` for every `Effect::Sacrifice` (CR 701.21a carve-out). For Dispense Justice / To the Slaughter overrides (Stack timing, controller `ParentTargetController`), `node_has_stack_target_declaration(sub)` reaches only its companion-player arm (`ability_needs_companion_target_player_slot`). That arm is keyed to `TargetPlayer`. **Unprobed:** I read that it answers false for `ParentTargetController`; the A6 runtime row proves it end to end.
- After the fix, the swapped node keeps the parent's `targets` and target occurrences (it is `parent.clone()`; `mirror_targets_from` is simply not called). `parent_target_controller` returns the `TargetRef::Player` itself, so `resolve_sacrifice_scope(ParentTargetController)` names the targeted player. For ChangeZone, `bound_move_members` → `resolved_effect_object_ids` reads `ability.targets` for the non-`ParentTargetSlot` / non-SelfRef-`Or` arm. **Unprobed:** that `resolved_targets_with`'s fall-through for `And[ParentTarget, …]` returns `ability.targets`; rows A1/A2 prove it.

## Step 3: Files read

- `crates/engine/src/game/ability_utils.rs`: `apply_instead_swap` and its doc block; the unit test `apply_instead_swap_preserves_sub_player_scope_and_optional` (three cases: parent-retention with context-ref sub, adopt from empty parent, adopt broader list); `defers_conditional_target_selection`; `node_has_stack_target_declaration[_matching]`; `parent_target_controller`.
- `crates/phase-ast/src/types/ability.rs`: `TargetFilter::is_context_ref` (full arm list), `filter_refs_parent_target`, `filter_prop_refs_parent_target`, `effect_refs_parent_target`, `effect_requires_parent_target_object`, `effect_owns_resolution_zone_choice`, `effect_stack_target_declaration_matching`, `extract_target_filter_from_effect` (Sacrifice carve-out), `SacrificeSelection`, `Effect::Sacrifice`, `Effect::ChooseAndSacrificeRest`, `ObjectSelectionCardinality`.
- `crates/engine/src/game/effects/mod.rs`: the swap site in `resolve_ability_chain_step`, `instead_swap_applies`, `should_propagate_parent_targets`, `can_inherit_parent_targets`, `sub_has_independent_object_target_slot`, `effect_object_targets`, `resolved_effect_object_ids[_with]`, the unit test `condition_instead_swaps_when_met`.
- `crates/engine/src/game/effects/change_zone.rs`: `resolve_with_arrivals` up to `bound_move_members`, `bound_move_members`, `optional_zone_pick_is_infeasible`, `resolution_choice_cardinality`.
- `crates/engine/src/game/effects/sacrifice.rs`: `resolve_sacrifice_scope`, `sacrifice_controller_scope`, `sacrifice_candidates`, `can_sacrifice_for_ability`, `optional_sacrifice_is_infeasible`, `resolve` (the full counted path through the `EffectZoneChoice` raise).
- `crates/engine/src/game/targeting.rs`: `find_legal_targets_with_context` (ParentTarget early return), the head of `resolved_targets_with`, `resolve_effect_player_ref` (`ParentTargetController` arm).
- `crates/engine/src/game/effects/choose_and_sacrifice_rest.rs` (`resolve`, `compute_eligible_per_category`, `try_auto_resolve`); `crates/engine/src/game/engine_resolution_choices.rs` (the `CategoryChoice` handler); `crates/engine/src/game/interaction.rs` (`category_selection_projection`); `crates/engine/src/types/game_state.rs` (`CategoryChoice`, `ChooseObjectsSelection`). These were read for Unit B only.
- `crates/phase-parser/src/parser/oracle_effect/imperative.rs`: the sacrifice arm of the targeted-imperative parser (`fold_article_led_type_union`, the unfinished-union guard) and its unit tests `parse_sacrifice_article_led_union_scopes_each_determiner` and `parse_sacrifice_refuses_incomplete_article_led_union`.
- Test infra: `.claude/skills/card-test/SKILL.md`; `crates/engine/src/game/scenario.rs` (`declare_attackers`, graveyard builders, `add_planeswalker_from_oracle`, `add_spell_to_hand_from_oracle`); `crates/engine/src/game/scenario_db.rs` (`add_real_card`); `crates/engine/src/database/integration_fixture.rs`; shard headers `crates/engine/tests/integration/shard_{2..5}.rs`; `tests/integration/choose_creature_resolution.rs` (an `add_real_card` + `from_integration_fixture_typing_faces_on_read` usage).

## Step 3.5: Probes

No compiled probe was run. The machine is memory-limited, and the caller said to prefer reading over building. Every load-bearing runtime assertion below is labelled and is discharged by a revert-failing runtime row:

| Assertion | Status | Discharged by |
|---|---|---|
| Today the swapped node's targets are `[]` for Stitch Together (owner measured on v0.141.0 / ab77a9271) | Owner-measured, not re-measured here | A1 fails on revert |
| `node_has_stack_target_declaration(sub)` is false for the Stitch Together override (Resolution timing → early `false`) | Read from source (the first guard is `target_choice_timing != Stack`) | A1 |
| `node_has_stack_target_declaration(sub)` is false for the Dispense Justice / To the Slaughter overrides | **Unprobed**, read only | A6, A5 |
| `can_inherit_parent_targets(sub)` is true for all three overrides | Read from source, conjunct by conjunct (see Step 2) | A1, A5, A6 |
| ChangeZone resolves the retained parent target through `And[ParentTarget, Typed{InZone Graveyard, Owned You}]` | **Unprobed** | A1/A2 |
| Epicenter's override still adopts its own (empty) list, because `effect_refs_parent_target` is false for `Typed{Land, ScopedPlayer}` + `ObjectCount{ScopedPlayer}` | Read (no parent-ref string in the effect) | A7 |

The executor's first verification step should be row A1 on the unfixed tree, observed failing (red), then green after the edit.

## Step 4: Architectural answers

### Building Blocks
- `crate::game::effects::can_inherit_parent_targets`: the existing single authority for "this empty-targeted child takes the parent's targets". **Reused, not duplicated.**
- `crate::game::ability_utils::node_has_stack_target_declaration`: the existing declaration-witness authority, including empty optional declarations. It guards the "up to one target … chose zero" shape that `can_inherit_parent_targets` alone would admit.
- `crate::types::ability::effect_refs_parent_target` (phase-ast): the effect-level parent-ref scan across every parent-ref slot.
- `TargetFilter::is_context_ref`: kept as the first disjunct, so today's behavior for bare context refs and for `None` filters is byte-identical.
- **Not extended:** `TargetFilter::is_context_ref`. Making `And[ParentTarget, …]` or `Typed{controller: ParentTargetController}` a context ref would change slot building, `fight_subject_needs_target_slot`, `names_resolution_chosen_recipient`, `effect_owns_resolution_zone_choice` and dozens of other consumers. Many of those deliberately distinguish "names the parent inside a filter" from "is a bare referent": `is_tracked_set_population` documents that ParentTarget names announced targets, and `effect_owns_resolution_zone_choice` already reaches the composite through `effect_requires_parent_target_object`. The swap question is narrower: does this override own a target choice? That question already has an authority, `can_inherit_parent_targets`.

### Logic Placement
- Owning function: `ability_utils::apply_instead_swap`, which decides which target list the swapped node carries. It gets a new private predicate `instead_override_reads_parent_targets(sub: &ResolvedAbility) -> bool` in the same file, directly above `apply_instead_swap`.
- Callers that delegate and need **no edits**: `effects/mod.rs` (`resolve_ability_chain_step` swap site), `could_produce.rs` (`walk_performed`), `effects/stack_reach.rs`, `effects/deal_damage.rs` (its swap probe and test), `effects/token.rs`, `mana_abilities.rs`. They all call `apply_instead_swap`, so stack-reach, could-produce and AI previews become consistent with resolution.
- Consumers whose binding changes for the three census cards:
  - `change_zone::resolve_with_arrivals`: Stitch Together's swapped node now has a non-empty `targets`, so `bound_move_members` returns the card. The pick path is never entered.
  - `sacrifice::resolve`: `resolve_sacrifice_scope(ParentTargetController)` now resolves the targeted player.
  - `could_produce` / `stack_reach`: these now see the parent target on the swapped node.

  No signature changes.

### Rust Idioms
A pure predicate over existing types: `Option::is_none_or`, `&&` / `||` of existing authorities. No new enum, no bool field, no wildcard match.

### Nom Compliance
Unit A touches no parser file. Unit B (phase 2) touches `oracle_effect/imperative.rs`; its combinator design is given in the Unit B section below and must be re-stated in full in the phase-2 plan.

### Extension vs Creation
Unit A extends an existing authority (the swap's target-list rule) by delegating to the existing inheritance authority. No new pattern.

### Analogous Trace
See Step 2: chain inheritance through `types/ability.rs` → `oracle_effect/conditions.rs` → `effects/mod.rs` → `ability_utils.rs` → `effects/change_zone.rs` / `effects/sacrifice.rs` → `targeting.rs`.

### Variant Discoverability
Unit A adds no variant. Unit B adds one `SacrificeSelection` variant; `cargo engine-inventory` + `/add-engine-variant` belong to the phase-2 plan. The inventory was not consulted this round, because `data/engine-inventory.json` must be regenerated and that is a build.

### Identity / Provenance Contract (Unit A)
| Item | Answer |
|---|---|
| Source phrase | "that card" (Stitch Together), "that player" (Dispense Justice, To the Slaughter) inside an instead clause |
| Rules concept | CR 608.2c (later text modifies earlier text; the instead clause replaces the instruction), CR 115.10a (being affected is not being a target; the override announces no target) |
| Selected authority | The parent instruction's announced target: an object (Stitch Together) or a player (Dispense Justice, To the Slaughter) |
| Binding time | Announced at cast (CR 601.2c via `TargetSelection`); re-validated at resolution (CR 608.2b) on the parent node |
| Live vs latched | Latched announcement (the parent's `targets` + target occurrences/pins); legality is re-checked live at resolution |
| Storage | `ResolvedAbility.targets` + the target-occurrence records on the parent node; the swapped node is `parent.clone()` and keeps them |
| Consumer | `apply_instead_swap` → handlers (`change_zone::bound_move_members`, `sacrifice::resolve_sacrifice_scope`) |
| Invalidation | If the parent target was illegal at resolution, the parent's list is emptied with `IllegalAnnouncement`. The swapped node keeps the empty list, and `has_authoritative_empty_binding()` blocks fallbacks. The override does nothing (CR 608.2b). |
| Multi-authority hostile | An override with its OWN declared target that also names the parent ("…target creature that player controls instead") keeps adopting its own list, because `node_has_stack_target_declaration` is true. Unit row A9. |

### Verification Matrix

Test file: `crates/engine/tests/integration/instead_override_parent_referent_10060.rs`, registered in `shard_3.rs`: "instead_…" sorts after `dark_confidant_upkeep` and before `issue_5274_call_the_spirit_dragons`.

Cards come from the real card DB: `CardDatabase::from_integration_fixture_typing_faces_on_read()` + `scenario.add_real_card(...)`. The four cards are **not** in the committed fixture today (checked: `grep -c '"key":"<name>"'` on each shard is 0). The executor splices their lines into `t.jsonl` / `s.jsonl` / `d.jsonl` / `e.jsonl` in sorted key position, copied from a current export. Because local MTGJSON vintage differs, splice only these card lines and do not regenerate whole shards. Parser output for these four cards does not change in Unit A, so the spliced lines are exactly the current export's records.

Each test file also carries the verbatim Oracle text as a `const` in a doc comment for review. Entry point: `runner.cast(spell).target_objects/target_player(..).resolve()`. Completion boundary: stack empty **and** `WaitingFor::Priority`.

| # | Claim | Seam | Setup / entry | Revert-failing assertion | Paired positive / reach guard | Hostile / sibling |
|---|---|---|---|---|---|---|
| A1 | Stitch Together with exactly 7 cards in P0's graveyard (the target creature card is one of them) returns the target to the battlefield | `apply_instead_swap` → `change_zone::bound_move_members` | P0 graveyard = target creature card + 6 other cards; cast Stitch Together targeting it | `zone_of(target) == Battlefield`, and the target is not in hand. On revert it stays in the Graveyard. | Stack empty + `Priority` | — |
| A2 | Same, a 7+ graveyard of mixed types, with a second creature card present | same | Two creature cards in the graveyard; target the second | Only the targeted card is on the battlefield; the other creature card is still in the graveyard | `zone_of(other) == Graveyard` (proves no fresh resolution pick happened) | Multi-candidate pool: a "pick" regression would either prompt or move the wrong card |
| A3 | Boundary: 6 cards in the graveyard (target included) → hand, not battlefield (threshold counts the graveyard as resolution starts; Stitch Together itself is on the stack, not in the graveyard) | `instead_swap_applies` (unchanged) + base path | 6 cards in the graveyard | `zone_of(target) == Hand` | Same file has A1 at 7 → Battlefield, so the threshold read is exercised at both sides | Reference reading R1 |
| A4 | Without threshold (e.g. 1 card) → hand | base path | 1 card (the target) in the graveyard | `zone_of(target) == Hand` | A1 positive | Reference reading R1 |
| A5 | To the Slaughter with delirium: the swapped Sacrifice reaches the **targeted player**, who sacrifices a creature. Partial clause; Unit B adds the planeswalker. | `apply_instead_swap` → `sacrifice::resolve_sacrifice_scope(ParentTargetController)` | P0 graveyard with ≥4 card types (artifact, creature, instant, land cards). P1 controls exactly one creature (no planeswalker). Target P1. | The P1 creature is in P1's graveyard. On revert, with targets `[]`, nothing is sacrificed. | Stack empty + `Priority` | **Not** asserting the planeswalker half (`DEFERRED(phase 2)`, row B3). P0 controls a creature too, which must stay on the battlefield (wrong-player fallback guard: `resolve`'s `affected` falls back to `ability.controller` when the scope is empty). |
| A6 | Dispense Justice with metalcraft: the targeted player sacrifices two attacking creatures | `apply_instead_swap` → `sacrifice::resolve` counted path (`eligible.len() <= count` mandatory-all fast path) | P0 controls 3 artifacts. P1 declares 2 attackers + keeps 1 non-attacking creature. P0 casts Dispense Justice (instant) in declare-blockers / after attackers, targeting P1. | Both attackers are in P1's graveyard; the non-attacker is on the battlefield. On revert, nothing is sacrificed. | `Priority` + empty stack | Without metalcraft (2 artifacts): `final_waiting_for()` is `EffectZoneChoice{player: P1, count: 1}` (asserted unconditionally); answer it with one attacker; exactly that one is sacrificed (CR 701.21a chooser = targeted player; Dispense Justice ruling) |
| A7 | Epicenter keeps working (preservation; derived from Oracle): with threshold, each player sacrifices all lands they control | the `apply_instead_swap` adopt branch (`effect_refs_parent_target` false) | P0 graveyard ≥7; both players control 2 lands; target P1 | All 4 lands are in graveyards | Without threshold: P1 sacrifices exactly 1 land and P0 none | Reference reading R2 |
| A8 | Illegal parent target: the Stitch Together target card leaves the graveyard before resolution → no move (CR 608.2b) | the swapped node keeps the emptied parent binding | Remove the target from the graveyard in response (e.g. scenario-move it to exile through a responding instant or a state edit before passing priority, whichever the scenario supports; prefer a real responding spell if one exists in the fixture) | Nothing is put onto the battlefield from P0's graveyard; the other creature card stays put | The A2 positive | Hostile "authoritative empty binding". If no clean public way to remove the target exists, drop this row and say so; do not fake it with a resolver call. |
| A9 (unit, `ability_utils.rs` tests) | An override that owns a Stack-declared target and also names the parent still adopts its own list | `instead_override_reads_parent_targets` | Synthetic `ResolvedAbility`: sub `DealDamage{target: Typed{Creature, controller ParentTargetController}}`, Stack timing, `targets = [Object(x)]`; parent `targets = [Player(P1)]` | `swapped.targets == [Object(x)]` | Companion assertion in the same test: a sub with the same filter but `targets = []` and Resolution timing … see A10 | No printed card has this shape (parse census: 0); the row pins the predicate's declaration guard |
| A10 (unit) | A parent-referent override with no declaration keeps the parent's list: `And[ParentTarget, Typed{InZone Graveyard}]` ChangeZone, Resolution timing, `targets = []` | same | Parent `targets = [Object(c)]` | `swapped.targets == [Object(c)]`. On revert, `[]`. | — | Plus an "up to one target … that player controls" sub with empty `targets` and Stack timing: it must adopt its own (empty) list, because the declaration witness holds |
| A11 (unit, existing) | The existing three cases in `apply_instead_swap_preserves_sub_player_scope_and_optional` still hold | — | unchanged | unchanged | — | Proves the first disjunct is behavior-preserving |

Coverage status impact (Unit A): none. Stitch Together, Dispense Justice and Epicenter are already `supported: true` (they were misbehaving at runtime). To the Slaughter stays `supported: false` until phase 2. Parser output is unchanged, so no Oracle text is newly accepted and no fixture regeneration is needed beyond splicing the four absent cards.

### Reference Readings
- **R1 (A3/A4, base path → hand).** Derived from the Oracle: "Return target creature card from your graveyard to your hand." When threshold is not met, the instead clause does not apply (CR 608.2c), so the card goes to hand. The reference reading (today's engine) was **not measured by me**. The owner reports it correct on v0.141.0. A3/A4 assert the derived value directly, so no parity is copied.
- **R2 (A7, Epicenter preservation).** Derived from the Oracle: threshold met → "Each player sacrifices all lands they control" replaces the targeted sacrifice. Threshold not met → only the targeted player sacrifices one land. The reference reading is **not measured** (coverage says supported; the owner says it works). A7 asserts the derived values, not "same as before".

### Unit B: compound one-of-each sacrifice (phase 2; architecture decisions only)

This is recorded so that the charter / phase-2 plan starts from verified facts. Phase 2 must run its own Step 3 on the prompt carrier and its own `/add-engine-variant` gate.

- **Rules.** CR 701.21a (only a permanent's controller can sacrifice it). CR 609.3 (do as much as possible). The To the Slaughter ruling: each leg is a distinct object, and a creature-planeswalker fills only one leg, with another creature or planeswalker taken if able. That means the sacrificed set is a **maximum distinct assignment** of permanents to legs. All chosen permanents are sacrificed **simultaneously**, as one instruction. Sequential "sacrifice a creature, then sacrifice a planeswalker" is rejected for two reasons: it breaks the hybrid ruling (a greedy first pick can strand the second leg), and it splits one simultaneous event into two batches.
- **Representation.** `Effect::Sacrifice { target: TargetFilter::Or { legs }, count: SacrificeSelection::<OneFromEachLeg>, .. }`. This is a new leaf on the existing `SacrificeSelection` "which members" axis (`EntireReferent | Count(..)`). Each `Or` leg is one slot and already carries its controller/type (TargetPlayer / ParentTargetController / Opponent / All via `player_scope`). No duplicated controller data.
  - Rejected: `CoreType` categories. Perilous Predicament's legs (artifact creature / nonartifact creature) are not core types.
  - Rejected: reusing `ChooseAndSacrificeRest`. Its keep-and-sweep semantics and the `CategoryChoice` handler explicitly allow one permanent to satisfy several slots (see the handler comment "A permanent can legally satisfy multiple category slots"), which contradicts the To the Slaughter ruling.
- **Parser.** In the `sacrifice ` arm of `parse_targeted_action_ast` (`oracle_effect/imperative.rs`), add a list-of-legs combinator before the single-filter fallthrough: `separated_list1` over article-led legs (`alt((tag("an "), tag("a "), tag("one ")))` + the existing type-phrase parser `parse_target_with_ctx` per leg), with separators `alt((tag(", and "), tag(", "), tag(" and ")))`. It requires at least one `and` (so "a creature or planeswalker", an `Or` with count 1, is untouched), consumes the existing `strip_sacrifice_choice_marker` suffix, and applies `apply_actor_default` to each leg. It must reject an incomplete leg the way the existing unfinished-union guard does. No `contains` / `find` / `split_once` dispatch.
- **Resolver.**
  - Eligible per leg = `sacrifice_candidates(state, ability, leg, chooser)`, where the chooser comes from `resolve_sacrifice_scope` over the `Or`.
  - `m` = maximum matching size (small augmenting-path helper in `sacrifice.rs`; legs ≤ 6).
  - Auto-resolve when the union of eligible objects has exactly `m` members. Otherwise raise a prompt.
  - Perform via `perform_collected_player_scope_sacrifices_with_completion` with one batch, so the sacrifices are simultaneous.
- **B-Interaction (open; phase-2 Step 3 must settle it).** Two candidates:
  - (i) A per-leg group prompt that reuses the `CategorySelection` interaction projection (`interaction.rs::category_selection_projection`, `HumanResponseModel::CategorySelection`, the client `CategoryChoiceModal`), generalized from `CoreType` labels to leg labels, with a distinctness + maximality validator.
  - (ii) `ChooseObjectsSelection` with a set-shape constraint.

  Deciding facts that are still unread: how many `WaitingFor` / `GameAction` construction sites each option touches, whether `CategoryChoice`'s CASR-specific fields (`remaining_players`, `all_kept`, `sacrifice_filter`, `scoped_players`) can stay out of a sacrifice-chosen prompt without field-stuffing, and the protocol-version impact.
- **Phase-2 rows (DEFERRED(phase 2)):**
  - B1: the parser produces one Sacrifice with legs for each class card (SHAPE, with zero `Unimplemented`).
  - B2: To the Slaughter is `supported: true` in coverage.
  - **B3: To the Slaughter with delirium → the targeted P1 sacrifices a creature AND a planeswalker. This is the owner's required row.** Revert-failing on both units.
  - B4: P1 has 2 creatures + 1 planeswalker → prompt to P1, answer, chosen creature + the planeswalker are sacrificed simultaneously.
  - B5: P1 controls a creature-planeswalker + another creature, no other planeswalker → both are sacrificed (ruling).
  - B6: Structural Collapse → artifact + land sacrificed and 2 damage to that player.
  - B7: Release → one of each of five types.
  - B8: To the Slaughter without delirium → exactly one creature or planeswalker (unchanged).
  - B9: an empty leg → do as much as possible (CR 609.3).

## Step 5: Implementation steps (Unit A, phase 1)

CR numbers were grep-verified in `docs/MagicCompRules.txt`:
- 608.2b (line 2795): targets re-checked.
- 608.2c (line 2799): instructions in order; later text modifies earlier.
- 115.10a (line 890): being affected ≠ being a target.
- 701.21a (line 3457): sacrifice.
- 609.3 (line 2853): do as much as possible.
- 601.2c (line 2467): announce targets.

Threshold and delirium are ability words with no rules meaning (CR 207.2c, line 1500). Do not cite a CR for "threshold".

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
      Use whichever import path the file already uses for `effect_refs_parent_target` (grep its existing `use` lines; the phase-ast item is re-exported through `crate::types::ability`). (`CR 601.2c` is verified at line 2467. `effect_refs_parent_target` is reachable as `crate::types::ability::effect_refs_parent_target`, since `crates/engine/src/types/ability.rs` re-exports `phase_ast::types::ability::*`.)
   b. In `apply_instead_swap`, replace the final
      `if sub.effect.target_filter().is_some_and(|filter| !filter.is_context_ref()) { overridden.mirror_targets_from(sub); }`
      with `if !instead_override_reads_parent_targets(sub) { overridden.mirror_targets_from(sub); }`.
      Rewrite the comment above it to say: an override with its own declared target adopts its validated list, and a context-ref **or parent-referent** override retains the parent's announced targets (CR 608.2b + CR 601.2c + CR 608.2c).
   c. Update the function's doc paragraph on `targets` ("a context-ref override preserves the parent's announced targets") to "an override that names the parent's referent — bare or inside a qualified filter — preserves the parent's announced targets (see `instead_override_reads_parent_targets`)".
   d. In the existing `#[cfg(test)]` module next to `apply_instead_swap_preserves_sub_player_scope_and_optional`, add unit tests A9 and A10 as `apply_instead_swap_parent_referent_override_keeps_parent_targets` and `apply_instead_swap_declared_override_adopts_own_targets_even_when_it_names_the_parent`. Build them with `ResolvedAbility::new(...)` like the neighbouring test. Set `target_choice_timing` explicitly. For A10's second case, give the sub a `multi_target` "up to one" spec if `node_has_stack_target_declaration` needs it to witness the empty optional declaration. If it does not witness it, record that in the test comment and keep only the assertion that holds.
2. **Fixture splice (test data, excluded from the scope count).** Add the four card records (`stitch together`, `to the slaughter`, `dispense justice`, `epicenter`) to `crates/engine/tests/fixtures/integration_cards/{s,t,d,e}.jsonl` at their sorted key positions. Each record is `{"key":"<lowercase name>","card":<export record>}`, taken from a current export (`client/public/card-data.json` / `data/card-data.json` regenerated at this base if stale). If a test needs other named cards (e.g. a responding instant for A8), splice those too. Do not run `gen-test-fixture.py` over the whole tree.
3. **`crates/engine/tests/integration/instead_override_parent_referent_10060.rs`** (new): rows A1–A8 as described. Module doc: cite #10060 / #7850, put the verbatim Oracle text of each card in a doc comment, and give the CR basis (608.2c, 115.10a, 608.2b). Each test asserts the stack is empty and `WaitingFor::Priority`, or asserts the intended prompt unconditionally. Use `runner.cast(..)` with `.target_objects` / `.target_player`. Use `scenario.declare_attackers` / runner combat helpers for Dispense Justice. Build delirium graveyards from typed graveyard builders (`add_artifact_to_graveyard`, `add_creature_to_graveyard`, `add_land_to_graveyard`, `add_spell_to_graveyard`), so that ≥4 distinct card types are present as cards.
4. **`crates/engine/tests/integration/shard_3.rs`**: add `mod instead_override_parent_referent_10060;` in byte-sorted position.
5. `cargo fmt --all`. Then verify per CLAUDE.md:
   - Tilt is not available on this machine (memory note), so run the targeted tests directly with `-j 2`: `cargo test -j 2 -p engine --test integration_3 instead_override_parent_referent_10060` and `cargo test -j 2 -p engine --lib apply_instead_swap`.
   - First observe A1 / A6 / A10 failing with step 1b reverted, then passing.
   - Clippy on the engine crate (`-j 2`) before handing off.
   - Do not regenerate the coverage or card data (parser output is unchanged).

## Out of scope / notes for the orchestrator
- Unit B (phase 2) is required for the owner's To the Slaughter "creature AND planeswalker" test and is not implementable from this plan alone (the B-Interaction choice is open). The PR for phase 1 can say "Closes #10060" (Stitch Together) and reference #7850. To the Slaughter's full fix lands with phase 2.
- Pre-existing, not introduced: for an override with Resolution timing that names the parent only through metadata and also wants a fresh resolution-time recipient, the swap will now inherit exactly as an ordinary continuation does (`can_inherit_parent_targets`). The census shows no printed card with that shape; any defect there is shared with the chain-inheritance authority.
- The Oracle-level census (213 cards / 489 rulings) was not fully read; see Pattern Coverage.
