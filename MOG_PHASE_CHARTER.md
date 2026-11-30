# Phase charter: "each player who discarded/sacrificed a <filter> this way" (Mog, Moogle Warrior's Dance; #9752 arm)

Run root: `.git/engine-implementer-runs/mog-dance`. Run-level BASE_SHA `b7f43da70`. Budget standard. Charter round 3 (revised after charter review r1: D1, C1–C6; and r2: DF1, C1–C5), derived from the unreviewed draft `plan_mog.md` (planner r1) after the phase-fit gate fired (T1: 5 units; T2: about 20 paths). The run ships as one PR.

## Surviving steps (charter mode)

- **Step 0, premise.** Re-checked against `data/mtgjson/AtomicCards.json` (5.3.0+20261123). Mog, Infernal Offering and Borderland Explorer match the task and the draft verbatim. Mog's type line includes Moogle, so Mog receives the counter. Phase 1's collateral texts (Weird Harvest, 70,000 Light-Years from Home, I Call on the Ancient Magics) were read from the same file.
- **Step 0.5, class attribution.** The record is `C:\Users\junai\.claude\jobs\3bfcd105\tmp\census\class.json`, MTGJSON `5.3.0+20261123`, `jq -cS . | sha256sum` = `940f74ad3cb8aebadc36ae695a433e3d0dc39169a670ae1c9ecf60b3ebd0ee09` (re-hashed for this charter).
  - Regex: `each (player|opponent) who (discarded|sacrificed) (a|an) [^.]*this way`.
  - Drop: Desolation (the clause is an object, not a subject) and Scythe Specter (a nested superlative).
  - **Count 6:** Azra Bladeseeker, Borderland Explorer, Distract the Hydra, Infernal Offering, Mog, Vaevictis Asmadi.
  - The 11 rulings were read; they are in `census\rulings_notes.md`.
  - Intended outcome: Mog, Infernal Offering and Borderland Explorer go live, each with runtime tests. Azra, Vaevictis and Distract the Hydra stay fail-closed (phase 3, decision 5).
  - Phase 1 collateral outcome (outside the class record, measured by phase 1's own predicate): Weird Harvest is expected to go live (its only gap is the confirmed-misparse row on the clause phase 1 fixes), with its row deleted and a runtime row added; I Call on the Ancient Magics goes live the same way only if phase 1's plan measures that the fix reaches it. 70,000 Light-Years from Home, Jungle Wayfinder and Noble Benefactor stay supported with a changed shape.
  - The two dropped regex matches stay unsupported (measured against the local coverage snapshot `data/coverage-data.json`, generated 2026-11-25 before base `b7f43da70`; phase 3's plan re-measures on card-data regenerated at its PHASE_BASE_SHA): Desolation keeps its first-sentence `unbound_subject` gap ("each player who tapped a land for mana this turn"), and Scythe Specter's own clause is declined by phase 3's grammar (a type phrase not followed by "this way").
  - Every phase plan cites this record and does not re-run the query.
- **Step 1, skills.**
  - `/oracle-parser`: phases 1 and 3.
  - `/add-interactive-effect`: phase 2.
  - `/casting-stack-conditions`: phases 2 and 3.
  - `/add-engine-variant`: phase 3. The decision is that no variant is added.
  - `/card-test`: every phase.
  - `/validate-cr-annotations`: every phase.
  - `project-reference` § Protocol version changes: phase 2.
- **Step 2, analogous traces (they inform the seams).**
  - Kwain's `PerformedActionThisWay` subject arm: `strip_performed_action_this_way_clause` (`crates/phase-parser/src/parser/oracle_effect/lower.rs`) delegates its verb table to the population-agnostic `parse_who_action_this_way` (`crates/phase-parser/src/parser/oracle_quantity.rs`), the single authority for that table across the quantity and subject scopes. Phase 3's parser seam and its two-scope delegation pattern.
  - `parse_tracked_set_possessor_this_way` (`crates/phase-parser/src/parser/oracle_quantity.rs`): already parses "[population] who <possession verb> a <object tail> this way" and returns `TrackedSetPossessor`'s fields (relation, `PossessionAxis`, filter, `Option<ThisWayCause>`) on the quantity path (Faerie Slumber Party). Phase 3's parser grammar authority.
  - Faerie Slumber Party's `TrackedSetPossessor` with `possessed_tracked_set_member`: phase 3's possession authority.
  - The player-scope sidecar flow (driver → `PendingContinuation` → drain → `OptionalEffectFrame::live_offer` → optional-choice handler): phase 2's seam.
  - #11405's draw antecedent ledger (`keeps_this_way_ledger_for_following_head`): phase 3's ledger authority.
  - `mark_independent_mana_spent_gates` → `ReplicatedOrBranch`: phase 3's gate-independence authority.
- **Step 3, reading.** Scoped to the anchors named below.

## Phase order and why it differs from the draft

The draft orders the phases U1 → U5 → (U2+U3+U4). This charter orders them **U5 → U1 → (U2+U3+U4)**.

- **U5 goes first because it gates the whole deliverable.** U2's subject arm is class-level, so Borderland Explorer parses the moment Mog does. A class arm cannot exclude one card without a card-specific special case, which CLAUDE.md forbids. So Mog cannot ship until Borderland is correct.
- **U5 carries the run's only open root cause.** Its probe has a stop rule: a cause outside the search-delivery lowering triggers an expansion case. Putting it first surfaces that risk before any other work lands.
- **U5 is small and independent.** It is discriminated by Jungle Wayfinder.
- **U1 goes second, next to its consumer.** That keeps the DEFERRED gap between the infrastructure and its consumer to a single phase boundary.

Merges were considered and rejected:
- **U1+U3** (both are sidecar engine work): 2 units plus U1's compiler-forced sites, about 17 paths. That trips T1∧T2, and U3's discriminators need U2 anyway.
- **U5+U1**: the same conjunction.

No merge produces a phase that stays below the conjunction.

## Wire-version decision (one bump for the run)

- The run makes **at most one** `RESOLUTION_STATE_WIRE_VERSION` bump (17 → 18) and **at most one** protocol-change record. **Phase 2** owns both, because it is the first phase to change a serialized type (`OptionalEffectFrame`).
- If a later phase adds another optional field to a serialized resolution type, it does not bump again. It extends v18's doc line to name the field.
  - Justification: versions are measured against the integration base. The run ships as one PR, so no artifact outside this branch ever carries a v18 without that field. A second bump would only record an intermediate state of the branch that nothing can serialize.
  - The draft's v19 was needed only by its U3 design: a new `this_way_antecedent_ledger` field on `PendingPlayerScopeTail`. Phase 3 decides whether that field is needed. If it is, it rides v18.
- **Re-charter condition:** if the phases are ever shipped as separate PRs, this decision breaks, and the remaining phases need their own bumps.

---

## Phase 1: possessive-agnostic search-to-hand delivery (U5, D5)

**Addenda file:** `.git/engine-implementer-runs/mog-dance/addenda/phase-1`

**Goal.** Fix the lowering of the possessive search-to-hand form, "search <possessive> library …, reveal it, put it into <possessive> hand, then shuffle", whether or not it sits under a player scope. The defect follows the possessive, not the scope: 70,000 Light-Years from Home ("Its controller may search their library …, put it into their hand, then shuffle") has no player scope and, in the 2026-11-25 coverage snapshot, carries the same extra `ChangeZone{origin: None, ParentTarget}` → Hand node; the phase plan re-measures this at base, and decision 4 governs if the duplicate is gone. After the fix, each found card is delivered once to its searcher's hand and each searcher's library is shuffled; under a per-seat scope this holds per seat. Nothing may be left that runs once, unscoped, and can bind the trigger source. The fix is discriminated by Jungle Wayfinder. It is a precondition for Borderland Explorer going live in phase 3.

**Collateral set (predicate, not a list).** The affected set is whatever this query returns against the run's MTGJSON:
`jq -r '.data|to_entries[]|select(any(.value[];(.text//"")|test("search(es)? (their|that player.s|his or her|its controller.s|its owner.s) library[^.]*put (it|them|that card|those cards|the card|the cards) into (their|that player.s|his or her|its owner.s) hand";"i")))|.key' data/mtgjson/AtomicCards.json`
At 5.3.0+20261123 it returns 7 cards; dispositions measured against the 2026-11-25 coverage snapshot (pre-base; #11404/#11418/#11463 change search delivery after it) and `crates/phase-ast/data/confirmed-misparses.toml` at base; the phase plan re-measures them on card-data regenerated at its PHASE_BASE_SHA:
- Jungle Wayfinder: supported; shape changes; the discriminator.
- Noble Benefactor: supported; shape changes.
- 70,000 Light-Years from Home: supported; shape changes; gets a runtime row.
- Weird Harvest: unsupported only through `Misparse:target_wrong` on "put them into their hand," (`confirmed-misparses.toml` line 2577), exactly the clause this phase fixes, so the fix is expected to make it live: delete its row in the same change and add a runtime row. If the plan's measurement shows the fix does not resolve that clause, the phase's goal is unmet for this card and the plan must say why before scope-freeze.
- Demo Tables (`unparsed_quantity`) and New Player's Journey (`unparsed_quantity`, an unparsed trigger): unsupported for other gaps; they stay unsupported.
- Borderland Explorer: phase 3.
Nearby outside the regex: I Call on the Ancient Magics ("each other player searches their library for a card, reveals it, and puts it into their hand", confirmed-misparse `wrong_object`, line 1025, its only gap). The phase plan measures whether the fix reaches it; if it does, the same rule applies (delete the row, add a runtime row).
Coverage rule: no supported card may lose support, and any card the fix makes live must delete its confirmed-misparse row in the same change and get a runtime row.

**Scope rule.**
- `crates/phase-parser/src/parser/oracle_effect/`: the search-delivery absorption site, which the phase plan locates.
- `crates/phase-parser/src/parser/oracle_effect/tests.rs`.
- `crates/engine/tests/integration/`: one new runtime test file plus its shard-root `mod` line (rows for Jungle Wayfinder, 70,000 Light-Years from Home, and every card this phase makes live).
- `crates/phase-ast/data/confirmed-misparses.toml`: deletion of the row of each card this phase makes live (Weird Harvest; I Call on the Ancient Magics if reached). No other edits.
- `crates/engine/tests/fixtures/integration_cards/`: regenerated only by `scripts/gen-test-fixture.py`.
- Standing classes are implied.

**Architecture decisions.**
1. **Fix the lowering, not the detach.** The possessive form, scoped or not, must lower to the same Search → ChangeZone{Library→Hand} → Shuffle shape as the "your" form (Lay of the Land): one delivery node, with no `ChangeZone{origin: None, ParentTarget}` duplicate. The fix widens the existing "put it into <possessive> hand" absorption to the possessive axis with nom alternation, or reuses an existing possessive combinator. Rules: CR 701.23a and CR 608.2c.
2. **Do not teach the detach about the duplicate.** Adding a new local pair to `is_player_scope_local_continuation` to tolerate a duplicate node would be a workaround.
3. **Lay of the Land's "your" chain must not change.** It is the reach guard.
4. If the duplicate is absent at base, stop and raise an expansion case: Borderland's self-bounce cannot be exercised before phase 3's subject arm.

**Deferral list.**
- Borderland Explorer end-to-end (Explorer stays on the battlefield on all-decline and partial-decline paths; searches are offered only to discarders, after all discards): **DEFERRED(phase 3)**. Borderland's subject is U2's arm. Interim evidence: Jungle Wayfinder rows on the same delivery shape, plus parser shape tests.
- Borderland parse-shape assertion with the subject bound: **DEFERRED(phase 3)**.

**Seam notes.** The phase touches parser lowering, its tests, the integration-test shard root's `mod` line and the confirmed-misparse rows the fix resolves; no engine source registration file is involved. Collateral shape changes across the predicate's set are expected. The phase's card-data check applies the coverage rule above: no supported card may lose support, and any card the fix makes live must delete its confirmed-misparse row in the same change and get a runtime row.

---

## Phase 2: the optional-offer frame carries the player-scope sidecar (U1, D1)

**Addenda file:** `.git/engine-implementer-runs/mog-dance/addenda/phase-2`

**Goal.** When a later seat of a per-seat optional ("each player may …") fan-out pauses on its offer, the answer resumes the remaining seats and then the clause's detached tail under the same sidecar, with every seat's results available. That covers the linked-exile batch, the created-token union and the zone-change ledger.

**Scope rule.**
- Paths:
  - `crates/engine/src/types/resolution.rs`: the `OptionalEffectFrame` field, `live_offer`, the legacy decode, the wire version and its doc line, and in-file tests.
  - `crates/engine/src/types/game_state.rs`: the visibility of `PendingPlayerScopeTail` as the field type requires.
  - `crates/engine/src/game/effects/mod.rs`: the drain's completed-scope block.
  - `crates/engine/src/game/engine_payment_choices.rs`: the optional-choice handler.
  - `protocol/changes/`: at most one new record. Excluded from T2 as a protocol surface.
  - `crates/engine/tests/integration/`: an interim row, if one exists, plus its shard `mod` line.
  - `crates/engine/tests/fixtures/integration_cards/`: regenerated only by `scripts/gen-test-fixture.py` (only if an interim row needs it).
- Compiler-forced `OptionalEffectFrame` literal sites, including those in `crates/phase-ai/`, are a standing class.

**Architecture decisions.**
1. **The frame captures the sidecar.** `OptionalEffectFrame::live_offer` captures `state.resolving_player_scope_tail`, in the same way `PendingContinuation::new` does. The new field is `Option`, defaults to absent and is omitted when absent. Legacy frames decode it as absent. Rules: CR 608.2c, CR 608.2d and CR 608.2f.
2. **One authority runs a completed tail.** The drain's completed-scope block becomes the single authority that runs a completed tail: link the exile batch, hand off the created-token union, publish the ledger, settle entries, and resolve the tail. Both the drain and the optional-choice handler call it.
   - The handler installs the captured sidecar around the answered seat's resolution.
   - It runs the completed tail only under the same guard the drain uses: no pending resolution choice and no active continuation.
   - Otherwise it drops its copy, and any frame or continuation created meanwhile owns the sidecar, exactly as in the drain.
   - No second tail-running path exists.
3. **Any-player polls are out of scope.** "An opponent may" / any-player polls are not per-seat `player_scope` legs. Their handler leaves the field unread on purpose and says so in a comment.
4. **Wire.** This phase owns the run's single resolution-wire bump (v18) and any protocol record (see the wire-version decision above).
5. **No new variant, no `WaitingFor` change, no `GameAction` change.**

**Deferral list.**
- The Mog later-seat pause/resume row, including a serialize/deserialize round-trip while a later seat's offer is open: **DEFERRED(phase 3)**.
- The Mog multi-card discard-choice-under-pause row (no double tail): **DEFERRED(phase 3)**.
- If no base-reproducing card exists, the phase's interim verification is:
  - a green tree and existing suites;
  - a unit test that `live_offer` captures an installed sidecar;
  - a unit test that the frame round-trips through the resolution wire at v18;
  - a unit test that a v17 payload without the key decodes as absent.

**Seam notes.**
- `effects/mod.rs` is shared with phase 3. Phase 3 publishes the antecedent ledger through the tail authority this phase extracts, so phase 3 must not fork that authority.
- `engine_payment_choices.rs` is touched only here.

---

## Phase 3: the subject arm and its consumers (U2 + U3 + U4); three cards go live

**Addenda file:** `.git/engine-implementer-runs/mog-dance/addenda/phase-3`

**Goal.** Parse "each player|opponent who discarded|sacrificed a|an <type phrase> this way <verb phrase>" as a player scope over the possessors of the preceding instruction's cause-stamped tracked set. Then make the ledger and gate behavior after that scope rules-correct, so that Mog, Infernal Offering (both paragraphs) and Borderland Explorer go live with runtime tests. Every other #9752 clause stays fail-closed.

**Scope rule.**
- `crates/phase-parser/src/parser/oracle_effect/lower.rs`: the subject arm and the shared relation helper.
- `crates/phase-parser/src/parser/oracle_quantity.rs`: the population-agnostic "who discarded|sacrificed a|an <type phrase> this way" combinator and its composition into `parse_tracked_set_possessor_this_way`.
- `crates/phase-parser/src/parser/oracle_effect/assembly.rs`: gate independence.
- `crates/phase-parser/src/parser/oracle_effect/tests.rs`.
- `crates/phase-ast/src/types/ability.rs`: the doc comment on `TrackedSetPossessor` only.
- `crates/engine/src/game/effects/mod.rs`: clause-ledger publication and sidecar seeding.
- `crates/engine/src/types/game_state.rs`: only if the sidecar needs an antecedent channel.
- `crates/engine/src/types/resolution.rs`: the v18 doc line only, and only when such a channel is added.
- `crates/engine/src/game/effects/draw.rs`: only if U3's paused-draw (Dredge) antecedent rule lives in the draw frame.
- `crates/engine/tests/integration/`: the Mog file, the class file and their shard `mod` lines.
- `crates/engine/tests/fixtures/integration_cards/`: regenerated only by `scripts/gen-test-fixture.py`.

**Architecture decisions.**
1. **U2, subject.**
   - **Grammar authority.** The "who discarded|sacrificed a|an <type phrase> this way" tail is one population-agnostic nom combinator in `crates/phase-parser/src/parser/oracle_quantity.rs`. It is composed into `parse_tracked_set_possessor_this_way` as a sibling of that function's existing controlled/owned arm (quantity scope), so the quantity path and the subject path share one grammar. It yields `TrackedSetPossessor`'s non-relation fields (`PossessionAxis`, filter, `Option<ThisWayCause>`); each scope supplies the relation. No second verb or possession table is written in `lower.rs`.
   - **Subject arm.** It is a nom sibling arm of Kwain's `PerformedActionThisWay` arm inside the each-player subject ladder, placed after it. It calls the `oracle_quantity.rs` combinator (subject scope), exactly as Kwain's `strip_performed_action_this_way_clause` calls `parse_who_action_this_way`.
   - The two subject arms share one extracted relation helper (each player → `All`, each opponent → `Opponent`), an exhaustive match that replaces Kwain's inline match.
   - It lowers to the existing `PlayerFilter::TrackedSetPossessor`. The verb axis selects existing enums:
     - `discarded` → (`Owner`, `Discarded`), per CR 701.9a and CR 108.3;
     - `sacrificed` → (`Controller`, `Sacrificed`), per CR 701.21a and CR 109.4.
   - **No new enum variant.**
   - It declines, by grammar: no article (Snort); a type phrase not followed by "this way" (Scythe Specter); no "this way" (Creeping Dread); every "didn't" form.
   - The player set is determined once, when the scoped clause fans out (CR 608.2h).
   - Possession is read only through `possessed_tracked_set_member`.
2. **U2, timing (Design A).**
   - The subject is its own instruction, run after every seat's discard or sacrifice, over the union (CR 608.2c; Borderland ruling 4).
   - It is not a per-seat gate interleaved with the discards (Kroxa's shape is rejected).
3. **U3, a draw is not the antecedent.**
   - `keeps_this_way_ledger_for_following_head` is the single authority for "a draw is not the antecedent of the 'this way' head" (CR 121.1, CR 608.2c).
   - It is reused at:
     - the player-scope clause publication, both unpaused and paused;
     - sidecar seeding, so that a paused player-scoped draw (Dredge, CR 702.52a) never extends the antecedent with drawn or milled cards.
   - The antecedent is published through phase 2's tail authority.
   - Whether this needs a new sidecar channel or can reuse the existing ledger channel with suppressed extension is a phase-plan decision. A new serialized field rides v18 and gets no new bump.
4. **U4, independent gates.**
   - Differing root `ZoneChangedThisWay` gates after a gated clause are independent siblings (CR 608.2c; the Mog ruling). This generalizes `mark_independent_mana_spent_gates`; there is no new marker.
   - Identical gates keep `ContinuationStep` (Civilized Scholar is unchanged).
   - Old Rutstein, Bonehoard Dracosaur and Lord Windgrace keep their behavior.
   - U4 is conditional on its probe. If the noncreature-only Mog row is green without U4, U4 is dropped and the drop is recorded by addendum.
5. **Fail-closed discipline (the lesson from abandoned 79f8fc4ff).**
   - After card-data is regenerated, measured against phase 3's own base (after phase 1's collateral flips), exactly Mog, Infernal Offering and Borderland flip to supported, and no supported card loses support. None of the three has a confirmed-misparse row at base, so no row deletion is expected; if the phase's measurement shows another card flipping live, the phase stops and reports rather than shipping it untested.
   - Azra Bladeseeker, Vaevictis Asmadi and Distract the Hydra must stay unsupported. In the 2026-11-25 coverage snapshot (re-measured by the phase plan at its PHASE_BASE_SHA): Azra carries `unrecognized_clause_head` ("each player on your team"); Vaevictis carries `unparsed_quantity`; Distract the Hydra's "each player who didn't sacrifice a creature" stays `unbound_subject`, since every "didn't" form is declined by grammar.
   - Desolation and Scythe Specter (the quantity-path composition can reach their sentences) stay unsupported: Desolation's first sentence stays `unbound_subject`, and Scythe Specter's clause is declined by grammar.
   - If any of them would go live, the phase stops and reports. It does not ship one untested.
   - Every class card that goes live has runtime rows through production entry points.
   - Infernal Offering's paragraph 2 goes live with it, so it gets its own rows. A failure there that is unrelated to the subject takes the defective-reference route.

**Deferral list.** None. This is the final consumer phase. It lands every row that phases 1 and 2 deferred:
- Borderland end-to-end and its parse shape;
- Mog's later-seat pause/resume with a save/restore round-trip;
- Mog's multi-card discard under a pause.

**Seam notes.**
- `effects/mod.rs` is shared with phase 2.
- The other #9752 clauses (Kefka, Kynaios and Tiro, Creeping Dread, Grudge Keeper, Grim Reminder, Papalymo) stay fail-closed. The run does not touch them.

---

## Recursive phase-fit check (T1 ∧ T2, per phase)

| Phase | Units | T1 (≥2 units) | Expected counted paths | T2 (≥13) | Fires? |
|---|---|---|---|---|---|
| 1 | U5 | no | 3 (the absorption site, `oracle_effect/tests.rs` and `confirmed-misparses.toml`) | no | no |
| 2 | U1 | no | 4 anchors plus every non-test file holding an `OptionalEffectFrame {` literal (`rg -l 'OptionalEffectFrame *\{' crates --glob '!crates/engine/tests/**'`, minus the anchors), materialized at scope-freeze | yes | **no**: T1 is false |
| 3 | U2, U3, U4 | yes | 6–9 (lower.rs, assembly.rs, oracle_effect/tests.rs, ability.rs doc, effects/mod.rs, oracle_quantity.rs, and optionally game_state.rs, resolution.rs, draw.rs) | no | no |

Test fixtures (in this run including hand-written files under `crates/engine/tests/integration/` and their shard-root `mod` lines, the convention the draft's Sizing used), protocol records and regenerated card-data are excluded from these counts; every scope-freeze re-adjudication uses the same convention.

- **Phase 2** is the degenerate large-single-unit case that the conjunction lets through by design.
- **Phase 3** must re-adjudicate at its scope-freeze. The `PendingPlayerScopeTail {` literal sites (`rg -l 'PendingPlayerScopeTail *\{' crates`) are materialized at scope-freeze. If materialization pushes phase 3 to 13 or more, the conjunction fires and the route is a re-charter that splits phase 3: U2 alone first, then U3 and U4.
