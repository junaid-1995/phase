## Review r1 text amendments (AUTHORITATIVE; they override the text below where they conflict)

### T1 (step 7 and row R4): build Advanced Reconstruction through the Class route
Plan step 7, the sentence starting "add `const ADVANCED_RECONSTRUCTION_L1` …" up to "(precedent `BARBARIAN_CLASS_L1`)", and the build line beginning "`add_enchantment_from_oracle(P0, "Advanced Reconstruction", ADVANCED_RECONSTRUCTION_L1)`", become:

> add `const ADVANCED_RECONSTRUCTION: &str = "(Gain the next level as a sorcery to add its ability.)\nAt the beginning of your first main phase, mill a card, then exile a card from your graveyard at random. You may play the exiled card this turn.\n{1}{R}: Level 2\nWhenever one or more cards leave your graveyard, this Class deals 2 damage to each opponent.\n{1}{R}: Level 3\nSpells you cast from anywhere other than your hand cost {2} less to cast.";` (verbatim Oracle text, MTGJSON 5.3.0+20261129). Build it through the Class parse route, setting the subtype before parsing (precedent: `gourmands_talent_turn_scoped_food_grant.rs`): `scenario.add_creature(P0, "Advanced Reconstruction", 0, 0).as_enchantment().with_mana_cost(ManaCost::Cost { generic: 3, shards: vec![ManaCostShard::Red] }).with_subtypes(vec!["Class"]).from_oracle_text(ADVANCED_RECONSTRUCTION)`. Hostile guard: after the trigger resolves, P1's life is unchanged. CR 716.2a: the level-2 ability applies only while the Class is level 2 or higher. Pair it with the existing positive that a card left P0's graveyard for exile.

In row R4, "live-Oracle `add_enchantment_from_oracle`" becomes "live verbatim Oracle through the Class route (`as_enchantment().with_subtypes(["Class"]).from_oracle_text`)". Add to its hostile column: "P1 life unchanged (level-2 trigger inactive at level 1, CR 716.2a)". CR 716.2a was grep-verified: "As long as this Class is level N or greater, it has [abilities]".

### T2: package/target names
All cargo commands use `-p phase-engine`; the shard test targets are named `integration_2` / `integration_5` (not shard_2/shard_5).

### T3 (Step 0.5, append to the "U2 class" paragraph)
> Seam census (every card that can reach the changed publication with an earlier producer). Predicate: one ability line, reminder text stripped, not an additional cost, with a producer verb (exile|mill|return|destroy|discard|reveal|look at|create|search|tap|untap|put|surveil|manifest|draw) before a player-chosen `sacrifice(s) (a|an|another|one|two|three|x|any number of|that many|half|up to N) …` sentence, with more text after it. Python scan over AtomicCards 5.3.0+20261129: 17 lines. Dispositions:
> - **Reno and Rude**: the fix target (R3).
> - **Birthing Ritual**: the post-sacrifice reader is `Dig { source: PriorLook }` (reads `private_look_ids`, `effects/dig.rs`) plus `ObjectManaValue { scope: CostPaidObject }`. It never reads the chain set, so it is unaffected.
> - **Iron Man, Titan of Innovation**: the reader is `ObjectManaValue { CostPaidObject }` plus the `SearchLibrary` result. Unaffected.
> - **Vengeful Villagers**: the reader is `PutCounter { target: ParentTarget }`. Unaffected.
> - **Chain of Vapor**: the continuation is the copy offer, with no tracked-set reader. Unaffected.
> - **Lithobraking**: a reflexive "When you do" trigger, a separate ability. Unaffected.
> - **Pox, Pox Plague, Fraying Omnipotence**: the player-scope "each player sacrifices" constructor (`sacrifice.rs` ~L1268, `..Default::default()`) leaves the flag false. Unaffected.
> - **Eumidian Wastewaker, Highway Robbery, Remorseless Punishment, Zoyowa Lava-Tongue, A Golden Opportunity**: discard-or-sacrifice, unless, or cost-shaped choices, not the EffectZoneChoice Sacrifice completion followed by a chain-set reader. Unaffected.
> - **Rite of Belzenlok, The Pit, The Good Time Sleuth**: the sacrifice sits inside a granted quoted ability, which has no earlier producer in its own chain. Unaffected.
> The auto path (`sacrifice.rs` ~L1114, a continuation active and every eligible permanent sacrificed) goes through the same block and changes the same way. No printed card above reaches it with an earlier producer and a chain-set reader.

---

# Plan r1 — address maintainer review 1 on PR #11941 (review-fix loop round 1)

Worktree: `C:\Users\junai\AndroidStudioProjects\phase-pr11941`, branch `claude/project-thread-1xnm7v`.
START_SHA = `2360d9e1bd`; REVIEWED_HEAD = `4b402c7c4858c36e5051a92d2e9c36aec4ad87bc`; PR base `856c72551c`.
Review text: `.git/engine-implementer-runs/ar11941r1/maintainer-review-1.md`.
Mode: ordinary (address-review batch; all findings one task). Commits go on top of START_SHA.

## Dispositions (one line per finding)

- **F1 (MED, Black Widow `nonland` dropped) — fix.** The grant parser keeps the printed qualifier: `"the exiled nonland card"` binds `TrackedSetFiltered { id 0, filter: Typed(card ∧ Non(Land)), caused_by: Exiled }`. Runtime test declines the counter prompt and proves Memnite gets the cast permission and Island none.
- **F2 (MED, AR revert ambiguous with committed fixture) — fix.** The PR-added Advanced Reconstruction sweep (`advanced_reconstruction_exile_outcome` + `advanced_reconstruction_milled_card_gets_no_play_permission`) moves to the live-Oracle scenario path (no `shared_card_db`, no fixture), so a parser-only revert changes its input. Record green and reverted runs.
- **F3 (MED, current-head record) — fix (evidence/PR body; no code).** Produce coverage-detail diff and structural card-data diff with named bases/heads at the final head, full Gate A output with an explicit current upstream base, final review at that head, and cite the actual same-module anchors (see §F3).
- **CodeRabbit r.jsonl:227 (Reno and Rude, 2+ sacrifice candidates) — fix.** Confirmed by source read (below). The paused (interactive / continuation-active) sacrifice completion publishes a *fresh* tracked set, while the inline route of the same instruction *extends* the chain set; the fix makes the paused completion publish the way the inline route does (extend the chain set, stamp `Sacrificed`).

Non-blocking items (body `Closes`, Ark/Gemrazer wording, pre-existing note, Reach note): no change.

## Step 0 — premise (verified)

Source: `data/mtgjson/AtomicCards.json` (canonical checkout), meta version `5.3.0+20261129`.

- **Black Widow, Super Spy** {1}{B} Legendary Creature — Human Spy Hero 2/1: "Menace\nWhenever Black Widow deals combat damage to a player, that player exiles cards from the top of their library until they exile a nonland card. You may put a +1/+1 counter on Black Widow. If you don't, you may cast the exiled nonland card until end of turn and mana of any type can be spent to cast that spell."
- **Advanced Reconstruction** {3}{R} Enchantment — Class: "(Gain the next level as a sorcery to add its ability.)\nAt the beginning of your first main phase, mill a card, then exile a card from your graveyard at random. You may play the exiled card this turn.\n{1}{R}: Level 2\nWhenever one or more cards leave your graveyard, this Class deals 2 damage to each opponent.\n{1}{R}: Level 3\nSpells you cast from anywhere other than your hand cost {2} less to cast."
- **Reno and Rude** {1}{B} Legendary Creature — Human Assassin 2/1: "Menace\nWhenever Reno and Rude deals combat damage to a player, exile the top card of that player's library. Then you may sacrifice another creature or artifact. If you do, you may play the exiled card this turn, and mana of any type can be spent to cast it."
- Board cards: **Memnite** {0} Artifact Creature — Construct 1/1 (no text); **Ornithopter** {0} Artifact Creature — Thopter 0/2 "Flying"; **Island** Basic Land — Island "({T}: Add {U}.)"; **Grizzly Bears** {1}{G} Creature — Bear 2/2 (vanilla).

All four review premises match the printed text.

## Step 0.5 — class census (F1 sibling class)

Command (saved output `.git/engine-implementer-runs/ar11941r1/class.json`; jq `jq-1.8.2`; MTGJSON `5.3.0+20261129`; hash `jq -cS . class.json | sha256sum` = `1b8439272e96d8fc2d81ba700db941d9bfc81216af318db33f35bfa3318fa843`):

```
jq --arg re '(play|cast) the exiled ([a-z]+ )?card (this turn|until (the )?end of turn)' --arg kw '' \
   --argjson add '[]' --argjson drop '[]' '<engine-planner Step 0.5 program>' data/mtgjson/AtomicCards.json
```

Count 7: Advanced Reconstruction, Black Widow Super Spy, Expressive Iteration, Feral Encounter, Florian Voldaren Scion, Nahiri's Warcrafting, Reno and Rude. `masked_only` empty, `add`/`drop` empty. A wider scan (`(play|cast) (the|that) exiled <words> card`, any tail) finds **only Black Widow** carrying a qualifier. So the qualified sibling class the grant parser accepts is exactly `opt("nonland ")` and its one printed card. No other qualifier ("creature", "instant", …) is printed in this grant position; the grammar stays closed (any other qualifier fails `tag("card")` and the clause falls through exactly as at HEAD), which is the fence for unprinted forms.

Rulings: 20 distinct (each carried by one or two cards). Bearing on the design:
- [Advanced Reconstruction, Reno and Rude] "You pay all costs and follow all timing rules for cards played this way. For example, if the exiled card is a land card, you may play it only during your main phase while the stack is empty and only if you have an available land play remaining." → `play` mode (lands included) stays for AR/Reno; drives the sorcery-speed postcombat/main-phase `legal_actions` reads in rows R2–R4.
- [Expressive Iteration] "If there are fewer than three cards in your library, follow the instructions in the order given for any cards that are there. … You won't have the option to exile either of them." → empty current set binds empty (existing unit test `exiled_caused_grant_binds_empty_current_chain_set`, unchanged).
The remaining 18 (Florian life-loss counting, Nahiri excess damage, Feral Encounter delayed trigger timing, AR level 2/3) do not bear on the binding.

U2 class (a cause-bound "the exiled card" reader after a sacrifice in the same chain): python scan over AtomicCards for `exile … . … sacrifice (a|an|another|one|two|any number) … (the exiled card|exiled this way|the exiled cards)` on one line → **1 card, Reno and Rude**. The fix is at the shared publication seam, so it covers every chain (printed or future) where a paused sacrifice follows an earlier producer.

## Source trace of the CodeRabbit finding (read, not probed)

1. `sacrifice.rs::resolve`: with more eligible permanents than the count (Reno with Ornithopter + Grizzly Bears), it parks on `WaitingFor::EffectZoneChoice` (comment block in `perform_collected_player_scope_sacrifices_with_completion`'s rider seed explains this is the ordinary case).
2. `engine_resolution_choices.rs` (EffectZoneChoice answer, `EffectKind::Sacrifice` arm) builds `PendingPlayerScopeSacrificeCompletion { publish_fresh_tracked_set: state.active_ability_continuation().is_some(), .. }`; the grant sub-ability is the pending continuation, so the flag is `true`.
3. `effects/mod.rs::perform_collected_player_scope_sacrifices_with_completion` (the `if completion.publish_fresh_tracked_set` block) calls `publish_fresh_tracked_set_with_causes(state, sacrificed, Sacrificed)`, which allocates a new id and **rebinds `chain_tracked_set_id`** to `{Ornithopter}`.
4. The grant's `TrackedSetFiltered{0, Any, Exiled}` resolves through `filter.rs` `TrackedSetFiltered` arm → `targeting::resolve_tracked_set_id` (chain set first) → `{Ornithopter}` whose cause is `Sacrificed` ≠ `Exiled` → no member. Memnite gets no permission. (At base, bare `TrackedSet{0}` → highest id → Ornithopter gets `PlayFromExile` — also wrong, now from the graveyard.)
5. Inline route of the same instruction (one eligible permanent; existing test `reno_and_rude_grant_reaches_only_the_exiled_card`): sacrifice runs with no continuation active, the flag is `false`, and the outer publisher in `resolve_ability_with_events` (`publish_tracked_set_with_damage_delivery` → normal mode → `publish_tracked_set_with_causes`) **extends** the chain set — the existing test's reach guard asserts the chain set holds both cards.
6. Chain id survives the pause: the EffectZoneChoice drain resumes at depth 1 (comment beside `state.clause_minimum_snapshot = None` in `effects/mod.rs`), and the depth-0 reset `state.chain_tracked_set_id = None` is not reached; the "If you do" reset (`OptionalEffectPerformed` + `!effect_references_tracked_set`) is skipped because the grant references a tracked set.

**Unprobed** (no build was run in planning): items 2–4 and 6 at runtime. Row R3 is the probe — the executor writes it first and must see it fail at START_SHA with "Memnite has no PlayFromExile". If instead it fails because `chain_tracked_set_id` was `None` at completion (so extension would still allocate `{Ornithopter}` alone), stop and report to the orchestrator; do not special-case.

Why this fix and not the sibling interactive producers: `publish_effect_zone_choice_tracked_set` (ChangeZone/BounceAll/Tap/Untap/PutAtLibraryPosition/CastFromZone paused publication) also publishes fresh; that is a selection-scope convention with deliberate narrowing (Expressive Iteration bottom pick) and no finding or printed card in this class names it. Sacrifice is different: the same instruction already extends the chain on its inline route, so the paused route is the outlier. Its `EffectKind::Sacrifice` arm is reached only on the terminal-empty branch (a zero-card selection), where nothing is sacrificed and the "If you do" consumer does not run — unchanged, one-line reason recorded in the code comment.

## Applicable skills

`/oracle-parser` (U1), `/card-test` (all runtime rows), `/casting-stack-conditions` + `/add-interactive-effect` (U2 — continuation/EffectZoneChoice completion seam; no new WaitingFor/GameAction), `/add-engine-variant` — **not triggered** (no new variant; `TrackedSetFiltered`, `TypedFilter::card()`, `TypeFilter::Non/Land` exist). No frontend, AI, card-data-pipeline shape change.

## Analogous trace

- U1: traced the existing typed "nonland cards" pool gate in the same module — `oracle_effect/mod.rs` "from among those nonland cards" arm (`nonland_card_filter = TargetFilter::Typed(TypedFilter::card().with_type(TypeFilter::Non(Box::new(TypeFilter::Land))))`) → `TrackedSetFiltered` with a `Typed` inner filter (`oracle_effect/lower.rs` `parse_untargeted_division_recipient`, "any number of those Wolves") → runtime `game/filter.rs` `TrackedSetFiltered` arm (membership + `caused_by` then inner filter) → `game/effects/grant_permission.rs::resolve` `other =>` arm (`matches_target_filter` over objects).
- U2: traced `effects/mod.rs::publish_tracked_set_with_causes` → `publish_tracked_set` (chain union) → `stamp_member_causes`; vs `publish_fresh_tracked_set_with_causes` → `publish_fresh_tracked_set`; callers `sacrifice.rs::resolve` (auto path) and `engine_resolution_choices.rs` (EffectZoneChoice Sacrifice arm) via `PendingPlayerScopeSacrificeCompletion` (`types/game_state.rs`).
- F2: traced `reno_and_rude_grant_reaches_only_the_exiled_card` (`add_creature_from_oracle`) and `as_enters_dice_counters.rs` `BARBARIAN_CLASS_L1` (`add_enchantment_from_oracle` with a Class's level-1 text).

## Implementation steps

### U1 — parser keeps "nonland" (F1)

1. `crates/phase-parser/src/parser/oracle_target.rs`: add beside `exiled_caused_tracked_set()`:
   ```rust
   /// CR 607.2a + CR 608.2c: the Exiled-caused members of the chain's tracked set
   /// that also match `filter` — a qualified "the exiled <qualifier> card" referent.
   pub(crate) fn exiled_caused_tracked_set_matching(filter: TargetFilter) -> TargetFilter {
       TargetFilter::TrackedSetFiltered { id: TrackedSetId(0), filter: Box::new(filter), caused_by: Some(ThisWayCause::Exiled) }
   }
   ```
   and make `exiled_caused_tracked_set()` delegate: `exiled_caused_tracked_set_matching(TargetFilter::Any)` (single authority, shape unchanged).
2. `crates/phase-parser/src/parser/oracle_effect/mod.rs::try_parse_play_the_exiled_card_grant`:
   - Replace `opt(tag("nonland ")).parse(input)?` with
     `let (input, qualifier) = opt(value(TypeFilter::Non(Box::new(TypeFilter::Land)), tag("nonland "))).parse(input)?;`
     and thread `qualifier` out of the closure in the result tuple.
   - Target: `qualifier.map_or_else(exiled_caused_tracked_set, |type_filter| exiled_caused_tracked_set_matching(TargetFilter::Typed(TypedFilter::card().with_type(type_filter))))`.
   - Rewrite the stale comment ("selects the same tracked exile set, so the grant is identical") to: CR 608.2c + CR 205.2a — the printed "nonland" qualifier narrows "the exiled card" to the exiled member that is not a land (Black Widow, Super Spy's exile-until loop exiles the lands above the nonland card too). Extend the existing target comment to cover the qualified form.
   - Import `exiled_caused_tracked_set_matching` in the existing `oracle_target::{…}` use list at the top of the module.
   - Nom compliance: `opt(value(.., tag(..)))` only; no string dispatch.
3. `crates/phase-parser/src/parser/oracle_effect/tests.rs`:
   - `play_exiled_nonland_card_until_eot_with_any_type_mana_grant`: assert `target == exiled_caused_tracked_set_matching(TargetFilter::Typed(TypedFilter::card().with_type(TypeFilter::Non(Box::new(TypeFilter::Land)))))` (replaces the `exiled_caused_tracked_set()` assertion the review cites).
   - `play_exiled_nonland_card_until_eot_no_mana_conjunct`: add the same target assertion.
   - `play_exiled_card_this_turn_regression_unchanged` keeps `exiled_caused_tracked_set()` (bare form unchanged).

### U2 — paused sacrifice completion extends the chain (CodeRabbit)

4. `crates/engine/src/types/game_state.rs` `PendingPlayerScopeSacrificeCompletion`: rename field `publish_fresh_tracked_set` → `publish_tracked_set`, keep the wire key with `#[serde(default, rename = "publish_fresh_tracked_set")]` (serialized shape unchanged → no protocol bump; state this in the commit body). New doc: the completed sacrifice publishes its sacrificed members into the resolution chain's tracked set with the `Sacrificed` cause, exactly as the inline route's outer publisher does; a replacement pause defers that publication until every selected sacrifice has settled.
5. `crates/engine/src/game/effects/mod.rs::perform_collected_player_scope_sacrifices_with_completion`: in the `if completion.publish_tracked_set` block replace `publish_fresh_tracked_set_with_causes(state, completion.sacrificed.clone(), cause)` with
   `publish_tracked_set_with_causes(state, completion.sacrificed.iter().map(|id| (*id, cause)).collect())`.
   Comment: CR 608.2c + CR 701.21a — a sacrifice is a producer in its resolution chain whether or not it paused for a choice; the paused route publishes into the chain set like the inline route (`resolve_ability_with_events`' outer publisher), so an earlier producer's members stay visible to a later reader ("the exiled card", Reno and Rude) and the cause stamp keeps "sacrificed this way" readers (Hunger Tide Rises #5977) exact. With no earlier producer the chain has no set yet and this allocates one, identical to the previous fresh publication.
6. Rename the field at its two construction sites: `crates/engine/src/game/effects/sacrifice.rs` (auto path) and `crates/engine/src/game/engine_resolution_choices.rs` (EffectZoneChoice Sacrifice arm); update the comment reference in `crates/engine/src/game/effects/choose_and_sacrifice_rest.rs` ("`PendingPlayerScopeSacrificeCompletion.publish_fresh_tracked_set` stays false" → new name). Grep `publish_fresh_tracked_set\b` field uses (not the function) to confirm no other site.

### F2 — AR sweep on live Oracle

7. `crates/engine/tests/integration/advanced_reconstruction_regression.rs`: add
   `const ADVANCED_RECONSTRUCTION_L1: &str = "(Gain the next level as a sorcery to add its ability.)\nAt the beginning of your first main phase, mill a card, then exile a card from your graveyard at random. You may play the exiled card this turn.";` with a doc line: level 1 of the verbatim Oracle text; levels 2–3 are omitted because the Class is at level 1 and they are not under test (precedent `BARBARIAN_CLASS_L1`).
   In `advanced_reconstruction_exile_outcome(seed)` only (leave the pre-existing first test, which existed at base, unchanged): drop `load_db`/`add_real_card`/`rehydrate_game_from_card_db`; build with `GameScenario::new_n_player(2, seed)`:
   `add_enchantment_from_oracle(P0, "Advanced Reconstruction", ADVANCED_RECONSTRUCTION_L1)`; library (bottom first, so Island is on top): `add_creature_to_library_top(P0, "Memnite", 1, 1).as_artifact_creature().with_mana_cost(ManaCost::Cost { generic: 0, shards: vec![] })`, then `add_land_to_library_top(P0, "Island")`; `add_creature_to_graveyard(P0, "Ornithopter", 0, 2).as_artifact_creature().with_mana_cost(<{0}>)`. Return type becomes `ExiledPick` (no `Option`); the sweep drops its early `return`. Keep every assertion. Add a reach-guard assertion that Island was drawn and Memnite was the milled card (already present: `draw_card` in hand; keep). Update the doc comment: "This path parses the Oracle text live, so a parser-only revert flips it."
   If 24 seeds no longer produce both outcomes with the new object layout, extend the seed list until they do (record the list).

### Runtime tests for U1/U2

8. `crates/engine/tests/integration/tracked_set_zone_scan_merged.rs` (already registered in `shard_5.rs`; no new registration): add `const BLACK_WIDOW_SUPER_SPY` (verbatim text above) and `const GRIZZLY_BEARS` not needed (vanilla). Add rows R2 and R3 below, reusing `cost`, `zone_of`, `ready`.

## Verification Matrix

| Row | Claim / seam | Production entry → completion boundary | Revert-failing assertion (fails at REVIEWED_HEAD because…) | Paired positive reach guards | Hostile / sibling |
|---|---|---|---|---|---|
| R1 (F1, parser) | `try_parse_play_the_exiled_card_grant` keeps `nonland` | `parse_effect` (unit) | `target == exiled_caused_tracked_set_matching(Typed(card ∧ Non(Land)))` — at REVIEWED_HEAD the target is the `Any` form | duration/mana asserts in the same tests | bare "the exiled card" stays `exiled_caused_tracked_set()` (`play_exiled_card_this_turn_regression_unchanged`, Ark "that card" control unchanged) |
| R2 (F1, runtime) `black_widow_grant_reaches_only_the_exiled_nonland_card` | Black Widow's grant attaches to the nonland card only | `GameScenario` PreCombatMain; `add_creature_from_oracle(P0, "Black Widow, Super Spy", 2, 1, BLACK_WIDOW_SUPER_SPY)` `.with_subtypes(["Human","Spy","Hero"])`; P1 library: `add_creature_to_library_top(P1,"Memnite",1,1).as_artifact_creature().with_mana_cost({0})` then `add_land_to_library_top(P1,"Island")` (Island on top); P0 `with_library_top(P0, ["Draw A","Draw B","Draw C"])`; `ready`; `advance_to_combat` → `declare_attackers` → `combat_damage()`; assert `WaitingFor::OptionalEffectChoice { .. }` for P0 (the counter prompt); act `DecideOptionalEffect { accept: false }`; completion: `WaitingFor::Priority` + empty stack | `Island` has **no** `PlayFromExile` — at REVIEWED_HEAD the `Any` inner filter grants Island too (maintainer source trace) | Island and Memnite both in `Zone::Exile`; both in the chain set (`chain_tracked_set_id` members) — proves the loop exiled the land first; Memnite carries `PlayFromExile { mode: Cast, granted_to: P0, duration: UntilEndOfTurn, mana_spend_permission: Some(_) }`; Black Widow has no +1/+1 counter (declined); PostCombatMain `legal_actions` offers `CastSpell` for Memnite | negative on Island paired with Memnite positive on the same grant; accept-path not added (gated `Not(OptionalEffectPerformed)` already covered by `swallow_check.rs` Black Widow test) |
| R3 (CodeRabbit) `reno_and_rude_grant_survives_a_chosen_sacrifice` | paused sacrifice completion extends the chain set | as `reno_and_rude_grant_reaches_only_the_exiled_card` plus `add_creature(P0, "Grizzly Bears", 2, 2)` `.with_mana_cost(cost(1, vec![ManaCostShard::Green]))`; accept `DecideOptionalEffect { accept: true }`; assert `WaitingFor::EffectZoneChoice { cards, .. }` with `cards` == {Ornithopter, Grizzly Bears} (the 2+-candidate prompt is reached); act `SelectCards { cards: vec![ornithopter] }`; completion: Priority + empty stack | Memnite carries `PlayFromExile { granted_to: P0, mana_spend_permission: Some(_) }` — at REVIEWED_HEAD the fresh `{Ornithopter}` chain set has no Exiled member, so Memnite gets nothing | Ornithopter in graveyard, Bears on battlefield, Memnite in exile; chain set contains Memnite **and** Ornithopter (post-fix; this is the seam assertion); PostCombatMain `legal_actions` offers Memnite's cast | Ornithopter: no permission and no graveyard cast offer (base-defect guard); Bears: no permission; existing single-candidate test unchanged (inline route); regression sweep `issue_5977_hunger_tide_chapter_iv.rs`, `consuming_vapors_life_gain_5925.rs`, `consuming_vapors_rebound.rs`, `victimize_graveyard_recursion_7898.rs`, `choose_and_sacrifice_rest` unit `sacrifice_unchosen_starts_a_fresh_tracked_set_over_an_active_ancestor_publish` (must stay green — its fresh publish is a different funnel) |
| R4 (F2) `advanced_reconstruction_milled_card_gets_no_play_permission` (live Oracle) | AR grant skips the milled card | live-Oracle `add_enchantment_from_oracle`; `auto_advance_to_main_phase`; P0/P1 pass; completion: empty stack, P0 priority; seeds sweep both picks; casts the exiled card from exile | For the `PreExisting` pick, "the graveyard card must not get a play permission" (milled Memnite) — fails when only the parser line is reverted to `tracked_set_filter()`, since the test no longer reads the fixture | exiled card has `PlayFromExile` and is offered/cast; both outcomes seen | graveyard card's refused cast leaves it in graveyard |
| R5 (regression) | unit tests in `grant_permission.rs` added by the PR | unit | unchanged | — | — |

Coverage: no Oracle text newly accepted; Black Widow, AR and Reno and Rude stay supported. Black Widow's card-data row changes shape (inner filter) — recorded in F3.

## Reference Readings

- R3's "Ornithopter: no permission" / "Memnite permission" are derived from the card: "If you do, you may play the exiled card this turn" — CR 608.2c, the exiled card is the top card of the damaged player's library (Memnite); the sacrificed permanent (CR 701.21a: moved battlefield → graveyard) is not exiled. The existing single-candidate test is a reference reading for the same derived value; measured green at the PR's prior final review. The paused route at REVIEWED_HEAD disagrees with that derivation — a pre-existing defect in the paused publication, fixed in this plan (defective-reference route), not copied.
- R2's expected value derived: the loop exiles Island then Memnite (CR 701.13a); "the exiled nonland card" is Memnite only (CR 608.2c reading of the qualifier; CR 205.2a land is a card type).

## Identity / Provenance

"the exiled [nonland] card": authority = chain tracked set (`chain_tracked_set_id`, resolved by `targeting::resolve_tracked_set_id`), members narrowed by recorded producer action `Exiled` (`tracked_set_member_causes`, stamped at publication) and, for the qualified form, by the live type `Non(Land)` at grant resolution. Bound at grant resolution (same resolution as the exile). Hostile multi-authority fixture: R3 (two producers, exile + paused sacrifice); R2 (one producer, two members, qualifier discriminates); AR R4 (mill + exile).

## CR citations (grep-verified in `phase/docs/MagicCompRules.txt`)

CR 608.2c (instructions in order; read the whole text) · CR 701.13a (exile) · CR 701.17a (mill) · CR 701.21a (sacrifice) · CR 205.2a (card types include land) · CR 607.2a (already in code). No new citation outside these.

## Building blocks / placement / idioms

`exiled_caused_tracked_set` (extended into `…_matching`, oracle_target.rs, single authority); `TypedFilter::card().with_type`, `TypeFilter::Non`; nom `opt`/`value`/`tag`; `publish_tracked_set_with_causes` (existing chain-union authority) replaces the fresh call at one site. Owning functions: `try_parse_play_the_exiled_card_grant` (U1), `perform_collected_player_scope_sacrifices_with_completion` (U2). Consumers affected by changed cardinality: every reader after a paused sacrifice that follows an earlier producer now sees the union (identical to the inline route); cause-bound readers unchanged.

## F3 — evidence the orchestrator produces (no code)

1. After commits, run the PR-preparation handoff: `git fetch upstream`, integrate if needed, `BASE=$(git merge-base upstream/main HEAD)`.
2. Coverage detail: CI coverage sticky comment + artifact for the pushed head (wait for the card-data job); locally `cargo run -j 2 --bin coverage_parse_diff` with base = `856c72551c` (or `$BASE` if rebased) and head = final head; record both SHAs and the card list.
3. Structural card-data diff: `./scripts/gen-card-data.sh` at `$BASE` and at the final head (separate worktree for the base; `-j 2`), then per-card `jq` diff of ability ASTs; record bases/heads and the exact changed-card list. Expected set: the class.json cards whose grant goes through `try_parse_play_the_exiled_card_grant` (at least Advanced Reconstruction, Reno and Rude, Black Widow, Expressive Iteration, Florian, Nahiri's Warcrafting; Feral Encounter if its "cast the exiled card" routes there) — reconcile any difference with the coverage diff and explain it (coverage compares `parse_details`, so shape-only changes show only in the structural diff).
4. Gate A on the final committed head with an explicit base (origin is the fork, so the default merge-base is stale): `./scripts/check-parser-combinators.sh "$BASE"`; paste full output.
5. Final review-impl at that head; Gate B anchors: `crates/phase-parser/src/parser/oracle_effect/mod.rs` `parse_effect_chain_ir_body` `GrantCastingPermission` rewrite (`*target = exiled_caused_tracked_set();`, currently ~L60498) and `rewrite_filter_parent_to_exiled_tracked_set` (~L47740); `oracle_effect/mod.rs` "from among those nonland cards" typed nonland filter (~L42887); `game/filter.rs` `TrackedSetFiltered` arm (runtime consumption). Cite by symbol with line numbers taken at the final head.
6. Revert record for F2: on a scratch copy (no commit), revert only the parser target line to `tracked_set_filter()`; run `cargo test -j 2 -p phase-engine --test integration_2 advanced_reconstruction_milled_card_gets_no_play_permission`; record that it fails at the milled-card permission assertion; restore. Same style of record for R2 (revert U1) and R3 (revert U2) — each must fail at the named assertion.

## Sizing

Units:
1. **U1 parser qualifier** — surfaces: `oracle_target.rs`, `oracle_effect/mod.rs`, `oracle_effect/tests.rs`; tests R1, R2.
2. **U2 paused-sacrifice publication** — surfaces: `effects/mod.rs`, `types/game_state.rs`, `effects/sacrifice.rs`, `engine_resolution_choices.rs`, comment in `effects/choose_and_sacrifice_rest.rs`; test R3.
3. **F2 test conversion** — `advanced_reconstruction_regression.rs`; test R4.
4. **F3 record** — no repo files.
Dependencies: R2 needs U1; R3 needs U2; U1, U2, F2 independent.
Scope-path count: 10 (`oracle_target.rs`, `oracle_effect/mod.rs`, `oracle_effect/tests.rs`, `effects/mod.rs`, `game_state.rs`, `sacrifice.rs`, `engine_resolution_choices.rs`, `choose_and_sacrifice_rest.rs` comment-only, `tracked_set_zone_scan_merged.rs`, `advanced_reconstruction_regression.rs`). No fixtures regenerated; no protocol surface (serde key unchanged).

Verification cadence (Windows, no Tilt, `-j 2`): `cargo fmt --all`; parser unit tests for the three grant tests; engine tests `--test integration_2` (AR), `--test integration_5` (tracked_set_zone_scan_merged), the integration target files named in R3's regression sweep, `grant_permission` and `choose_and_sacrifice_rest` unit tests; then clippy `-D warnings` on engine + phase-parser; `./scripts/check-parser-combinators.sh "$BASE"`. U2 is shared state-machine plumbing → run the full `cargo test -j 2 -p phase-engine` once before the final review; any regression from the fresh→extend change is reported back, not special-cased.
