def refs_parent: [.. | strings | select(. == "ParentTarget" or . == "ParentTargetController" or . == "ParentTargetOwner" or . == "ParentTargetSlot")] | length > 0;
def bare_ctx: (.type // "") as $t | ($t == "ParentTarget" or $t == "ParentTargetController" or $t == "ParentTargetOwner" or $t == "ParentTargetSlot");
[to_entries[] | .key as $name
 | [.value.abilities[]?, (.value.triggers[]?.execute // empty)] | .[] 
 | [.. | objects | select(has("condition") and ((.condition.type? // "") | test("Instead")) and (.effect? != null))]
 | .[] | {name: $name, cond: .condition.type, effect: .effect.type, target: (.effect.target // .effect.recipient // null)}
 | select(.target != null and (.target | refs_parent) and ((.target | bare_ctx) | not))]
| unique_by(.name) | map("\(.name) :: \(.cond) :: \(.effect) :: \(.target|tostring|.[0:160])") | .[]
