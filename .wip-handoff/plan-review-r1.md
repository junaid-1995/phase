# Plan review r1: st10060 (plan-r1.md)

Reviewer mode: ordinary. Scope: Unit A reviewed in full as the phase-1 deliverable; Unit B reviewed only for whether its deferral and the phase-1 claims are honest. BASE_SHA e83bc894563a161dcc58794a88878e05f1e0e99d. No compiled probe was run (memory-limited machine; the caller asked for no builds). Every check below reads source, re-runs a jq census, or greps the CR.

## Verdict

**REVISE: 1 behavior, 5 text, 1 machinery.** The Unit A design holds up: the predicate, the single fix site, the reuse of `can_inherit_parent_targets`, and the CR basis. The census reproduces and the change set is exactly the three cards. The one blocking design-round item is the test-data route: the plan hand-splices fixture shards, which the card-test skill forbids. The remaining items are honesty and wording fixes, and replacement text is supplied for each.

## Findings

### F1 [behavior, medium]: the plan hand-edits the fixture shards, which the card-test skill forbids
- Coordinates: Verification Matrix preamble, "The executor splices their lines into `t.jsonl` / `s.jsonl` / `d.jsonl` / `e.jsonl` … splice only these card lines and do not regenerate whole shards"; Step 5 item 2, "Do not run `gen-test-fixture.py` over the whole tree."
- Evidence: `.claude/skills/card-test/SKILL.md:218` says: "Only `scripts/gen-test-fixture.py` writes it; never edit a shard by hand." The CI check, per card-test lines 237–238, requires that "the committed shards are canonical writer output." `scripts/gen-test-fixture.py` selects cards by scanning the tests for referenced names, so the writer is also what keeps the referenced-card set consistent.
- Required revision: pick one of these.
  - (a) Preferred. Build the four spells with `GameScenario::add_spell_to_hand_from_oracle(player, name, is_instant, oracle_text)` (`crates/engine/src/game/scenario.rs:881`), passing each card's verbatim Oracle text. card-test line 205 names this as a sanctioned route. The test then runs the current parser on the real text, and no fixture edit is needed.
  - (b) Keep `add_real_card`, but add the cards only by running `python3 scripts/gen-test-fixture.py` against an export built at BASE. If the writer churns unrelated lines because of export vintage, stop and report it as an environment blocker instead of splicing.
- Then drop the fixture paths from Sizing / Step 5 if (a) is taken.

### F2 [text, high]: phase 1 cannot "Close #10060"
- Coordinate (Sizing, recommendation): "Phase 1 closes Stitch Together (#10060 / #7850 headline) and Dispense Justice."
  Replacement: "Phase 1 fixes Stitch Together (closes #7850) and Dispense Justice, and makes To the Slaughter's delirium branch reach the targeted player (creature half only). #10060 stays open until phase 2."
- Coordinate (Out of scope, first bullet): "The PR for phase 1 can say \"Closes #10060\" (Stitch Together) and reference #7850."
  Replacement: "The phase-1 PR says \"Closes #7850\" and \"Refs #10060\", never \"Closes #10060\". #10060's Expected behavior states: \"To the Slaughter with delirium makes the targeted player sacrifice a creature and a planeswalker.\" Phase 1 delivers only the creature half, so the issue's acceptance, and the owner's required runtime test (To the Slaughter delirium → creature AND planeswalker), stays DEFERRED(phase 2). If the owner declines phase 2, #10060 stays open or a follow-up issue is filed for the compound sacrifice before the PR merges."
- Evidence: `gh issue view 10060`. Its Expected behavior names both cards, and To the Slaughter's expectation is "a creature and a planeswalker". #7850 is Stitch Together only.

### F3 [text, low]: A8 never reaches the claimed seam
- Coordinates: row A8, "Hostile \"authoritative empty binding\""; the Identity table Invalidation row, "The swapped node keeps the empty list, and `has_authoritative_empty_binding()` blocks fallbacks. The override does nothing (CR 608.2b)."
- Evidence: Stitch Together has exactly one target. CR 608.2b (MagicCompRules.txt:2795) says: "If all its targets, for every instance of the word \"target,\" are now illegal, the spell or ability doesn't resolve." The spell is removed before the chain runs, so `apply_instead_swap` is never reached, and A8 passes with the fix reverted.
- Replacement for row A8: "A8 (preservation, not revert-failing): with its only target gone from the graveyard, Stitch Together does not resolve (CR 608.2b, the all-targets-illegal sentence). It goes to P0's graveyard and no card moves. This row does not exercise `apply_instead_swap`."
- Replacement for the Invalidation row: "Single-target census cards: the spell does not resolve when its only target is illegal (CR 608.2b), so the swap is never reached. Multi-target parents (no census card) would keep the parent's validated list, and `has_authoritative_empty_binding()` blocks fallbacks."
- Alternatively, delete A8.

### F4 [text, low]: A9 is synthetic, names no printed card, and does not pin the guard it claims to
- Coordinate: row A9, "No printed card has this shape (parse census: 0); the row pins the predicate's declaration guard".
- Evidence: A9's sub has `targets = [Object(x)]`, so `can_inherit_parent_targets` returns false on its first conjunct (`sub.targets.is_empty()`, `effects/mod.rs:7162`). A9 passes with or without `!node_has_stack_target_declaration(sub)`. Only A10's second case (declared, optional, empty) discriminates that conjunct.
- Replacement: delete row A9 and step 1d's test `apply_instead_swap_declared_override_adopts_own_targets_even_when_it_names_the_parent`. Add this to row A10's Hostile/sibling cell:
  > "No printed card has a declared-target instead override that also names the parent (parse census over every `*Instead` node: 0). Nearest printed card: Divine Resilience, 'Kicker {2}{W} … Target creature you control gains indestructible until end of turn. If this spell was kicked, instead any number of target creatures you control gain indestructible until end of turn.' Its kicked override declares its own, possibly empty, target list (CR 601.2c), and the swap must adopt it rather than the parent's. The guard keeps today's adopt-own semantics for that shape (needed so a zero-target declaration is never widened to the parent's target)."

### F5 [text, low]: A7's no-threshold branch skips the sacrifice prompt
- Coordinate: row A7, "Without threshold: P1 sacrifices exactly 1 land and P0 none".
- Replacement: "Without threshold: `final_waiting_for()` is `EffectZoneChoice` for P1 with count 1 (P1 controls 2 lands), asserted unconditionally. Answer with one land: exactly that land is in P1's graveyard, P1's other land and both of P0's lands stay on the battlefield, then stack empty + `Priority`."

### F6 [text, low]: the verification commands name a package that does not exist
- Coordinates: Step 5 item 5, "`cargo test -j 2 -p engine --test integration_3 …`" and "`cargo test -j 2 -p engine --lib apply_instead_swap`".
- Evidence: `crates/engine/Cargo.toml` has package `name = "phase-engine"`; `engine` is the lib name.
- Replacement: `cargo test -j 2 -p phase-engine --test integration_3 instead_override_parent_referent_10060` and `cargo test -j 2 -p phase-engine --lib apply_instead_swap`.

### F7 [text, trivial]: Dispense Justice was in the report
- Coordinate (Step 0): "This was found by the census, not reported."
- Replacement: "#10060's Notes name it ('its outcome was not checked'), and the census confirms the shape."

### F8 [machinery, low]: the Step 0.5 Oracle-level selection was never tightened and its rulings were not read
- Coordinate: Pattern Coverage, "Not done: the 213 cards and 489 rulings were not all read."
- Evidence: I re-ran the recorded command at MTGJSON 5.3.0+20261129 with jq-1.8.2.
  - It reproduces: sha256 `6dd3bc0b…5a21`, count 213, 489 rulings, `masked_only` empty.
  - Step 0.5 requires tightening the selection until every selected card is in the class, and reading every ruling. Neither was done.
- Discharge evidence for the orchestrator: the plan's parse-level census is the design-binding instrument for Unit A. I extended it to every object in each card record (`.value | ..`, not only `abilities` / `triggers[].execute`) and to any parent-ref string anywhere in the effect:
  - 130 nodes have a bare `ParentTarget` target.
  - 6 nodes have a bare `ParentTargetController` target.
  - 4 nodes have no target (Archmage's Newt, Flare of Faith, Genemorph Imago, Sadistic Sacrament).
  - 1 node has a non-parent target with the parent named in a hidden slot (Divine Resilience). `effect_parent_ref_slots` does not scan `GenericEffect.static_abilities`, so `effect_refs_parent_target` is false and the node still mirrors.
  - 3 nodes are composite: Stitch Together, Dispense Justice, To the Slaughter.

  The predicate changes behavior only when `target_filter()` is a non-context-ref filter and `effect_refs_parent_target` holds, so the change set is exactly the three composite cards.
- Close by recording this parse-level census as the class record, giving the reason the Oracle superset is not the class. Do not run a further Oracle reading round.

## Checks passed (Unit A)

- **Premise.** `apply_instead_swap` (`ability_utils.rs:453–459`) mirrors whenever `target_filter()` is `Some` and not a context ref. `filter_refs_parent_target` (phase-ast `ability.rs:11984`) covers `And[ParentTarget,…]` and `Typed{controller: ParentTargetController}`. `effect_owns_resolution_zone_choice` returns false for Stitch Together's override, because `effect_requires_parent_target_object` holds. `parent_target_controller` returns `TargetRef::Player` directly (`ability_utils.rs:1246`).
- **Behavior preservation.** The new first disjunct `is_none_or(is_context_ref)` is the exact negation of today's condition, so bare-ref and no-filter overrides keep today's behavior byte for byte. Epicenter keeps adopting its own list, because no parent-ref slot is reachable.
- **Single authority and seam.** The only swap sites are `apply_instead_swap`'s callers: `effects/mod.rs:30672`, `could_produce.rs`, `stack_reach.rs:224`, `token.rs`, `mana_abilities.rs`, and the `deal_damage.rs` test. All of them inherit the fix. No second "instead keeps parent targets" authority exists.
- **CR numbers.** Each was grepped in `docs/MagicCompRules.txt`: 608.2b (2795), 608.2c (2799), 115.10a (890), 601.2c (2467), 701.21a (3457), 609.3 (2853), and 207.2c (1500, ability words such as threshold, which have no rules meaning).
- **Shard placement.** `instead_override_parent_referent_10060` falls in shard_3's range [`dark_confidant_upkeep`, `issue_5274_call_the_spirit_dragons`).
- **Revert-failing rows.** A1, A2, A5 and A6 fail on revert: per the issue's measurement, the swapped node's targets become `[]`. In A6 the attackers are P1's, so the `ability.controller` fallback cannot mask a revert. A5's assertion (the creature is sacrificed) is also correct after phase 2, by the To the Slaughter ruling and CR 609.3.

## Unit B (deferral honesty only)

- The deferral is honest.
  - To the Slaughter keeps its `Unimplemented{unrecognized_clause_head, "a planeswalker of their choice"}` leg.
  - It stays `supported: false`.
  - Rows B1–B9 are marked DEFERRED(phase 2).
- The only overclaim is the "Closes #10060" wording (F2).
- Not reviewed: Unit B's design (the parser leg combinator, the `SacrificeSelection` variant, the B-Interaction carrier). Phase 2 needs its own Step 3, the `/add-engine-variant` gate, and a full review.

## Pre-existing (untagged, non-blocking)

None found within the change's claims.
