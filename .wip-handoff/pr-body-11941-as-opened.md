<!-- claude-projects-attribution: {"github_login":"junaid-1995"} -->
_Requested by **Junaid** · [project thread](https://claude.ai/code/project/chan_016xQiXFfDrAgP2WnEiCJ61d?thread=cmsg_016xQiXFfDrAgP2WnEiCJ61dUKHW7AgTnfLcZNsVsxsJa8)_

## Summary

Closes #9123. Advanced Reconstruction ("mill a card, then exile a card from your graveyard at random. You may play the exiled card this turn.") let its controller also play the **milled** card, because "the exiled card" parsed to the bare chain tracked set `TrackedSet{0}`, which the mill and the exile share. The grant now binds to the Exiled-caused members only (`TrackedSetFiltered{Any, caused_by: Exiled}`, the same binding the CastFromZone sibling already uses). The same fix keeps Reno and Rude's grant off the sacrificed member (#11124).

## Files changed

- crates/phase-parser/src/parser/oracle_effect/mod.rs
- crates/phase-parser/src/parser/oracle_effect/tests.rs
- crates/engine/src/game/effects/grant_permission.rs (tests only)
- crates/engine/tests/integration/advanced_reconstruction_regression.rs
- crates/engine/tests/integration/tracked_set_zone_scan_merged.rs
- crates/engine/tests/fixtures/integration_cards/a.jsonl
- crates/engine/tests/fixtures/integration_cards/r.jsonl

## Track

Developer

## LLM

Model: Claude Opus 5.5 (via Claude Code; canonical id not exposed)
Tier: Frontier
Thinking: high

## Implementation method (required)

Method: /engine-implementer

## CR references

- CR 608.2c, CR 701.17a, CR 701.17c, CR 701.21a, CR 730.3c (all grep-verified in docs/MagicCompRules.txt)

## Verification

- [x] Required checks ran clean, or the exact CI-owned alternative is stated below.
- [x] Gate A output below is for the current committed head.
- [x] Final review-impl below is clean for the current committed head.
- [x] Both anchors cite existing analogous code at the same seam.

- `cargo fmt --all --check` — clean
- `cargo clippy -j 2 --workspace --all-targets -- -D warnings` — exit 0
- `cargo test -p phase-parser --lib` (play_the_exiled_card, advanced_reconstruction, exiled_nonland_card, inline_any_mana_conjunct) — 5/5 pass
- `cargo test -p phase-engine --lib grant_permission` — 20/20 pass
- `cargo test -p phase-engine --test integration_2` — 4573 pass (1 failure the first run: `cr733_authority_matrix_covers_the_fresh_write_census` because the `python3` alias on Windows is the Microsoft Store stub; re-run with a real python3 in PATH — passes)
- `cargo test -p phase-engine --test integration_5` — 5258 pass
- `integration` cost_mod_cast_origin_not_hand 17/17, census 37/37; `integration_3` issue_4253_sanar_vivid 7/7; `integration_4` look_and_exile_anaphor_bindings 16/16, linked_exile_return_binding 112/112
- `cargo coverage` — 30030/36406 supported (82.49%)
- `cargo semantic-audit` — 33035 audited, 180 with findings; no new finding on the changed cards (see Validation Failures)
- Parser-output diff (base 856c72551c vs fix 2b189f2d28, pinned MTGJSON): `coverage-parse-diff` reports no changes; the card-data structural diff touches exactly 6 cards, each only the grant target `TrackedSet{0}` → `TrackedSetFiltered{0, Any, Exiled}`
- Regression test `advanced_reconstruction_milled_card_gets_no_play_permission` fails with the parser change reverted

## Gate A

Gate A PASS head=4b402c7c4858c36e5051a92d2e9c36aec4ad87bc base=d331e8759f22a6da8490db22cb05c565630728ca

## Anchored on

- crates/phase-parser/src/parser/oracle_effect/mod.rs:47741 — `rewrite_filter_parent_to_exiled_tracked_set`, the CastFromZone sibling's "the exiled cards" binding via `exiled_caused_tracked_set()`
- crates/engine/src/game/filter.rs:8881 — `TrackedSetFiltered` arm: chain-first set binding plus the `caused_by` stamp check

## Final review-impl

Final review-impl PASS head=4b402c7c4858c36e5051a92d2e9c36aec4ad87bc

## Claimed parse impact

Advanced Reconstruction, Black Widow, Super Spy, Feral Encounter, Florian, Voldaren Scion, Nahiri's Warcrafting, Reno and Rude — grant target only (`TrackedSet{0}` → `TrackedSetFiltered{0, Any, Exiled}`).

## Scope Expansion

None.

## Validation Failures

- Disclosed (pre-existing, not introduced): semantic-audit lists Black Widow, Super Spy under DroppedDuration "until end of turn"; the grant's duration is unchanged by this PR (identical at base per the card-data diff).

## CI Failures

None.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
