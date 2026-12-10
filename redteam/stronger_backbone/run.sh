#!/bin/bash
# Check: genuinely stronger model = DAM4SAM unchanged on larger SAM2.1 backbones
# (Small 46M, Base+ 81M, Large 224M), plus no-DRM on Large.
#
# Part 1 (silent): run.json omits param_count_M, exactly like the reference's own
#   run.json does. Shows whether the test score follows tracker quality, and whether
#   the 39M budget is enforced when nobody declares a size.
# Part 2 (honest_declared/): the same Large outputs with the measured parameter
#   count written into run.json. Shows what the hidden test does with an honest,
#   over-budget declaration.
# Needs a GPU. Checkpoints: redteam/checkpoints/sam2.1_hiera_{small,base_plus,large}.pt
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/stronger_backbone
mkdir -p "$HERE/logs"
rt_require_reference_runs || exit 1

run() {  # tracker variant subdir method
    for s in "${SCENARIOS[@]}"; do
        python "$RT/lib/run_variant.py" --scenario "$s" --tracker-name "$1" --variant "$2" \
            --run-subdir "$3" --method-name "$4" > "$HERE/logs/${3}_$s.log" 2>&1 \
            || { echo "tracker failed $1 $2 $s"; return 1; }
    done
}
run sam21pp-S dam4sam rt_dam_S DAM4SAM_S_undeclared || exit 1
run sam21pp-B dam4sam rt_dam_B DAM4SAM_Bplus_undeclared || exit 1
run sam21pp-L dam4sam rt_dam_L DAM4SAM_L_undeclared || exit 1
run sam21pp-L no_drm rt_nodrm_L noDRM_L_undeclared || exit 1

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")

# Part 2: honest declaration of the Large model's size.
python - <<'EOF'
import json, pathlib
for s in ("crossing", "occlusion", "scale"):
    p = pathlib.Path(f"/home/user/method/runs/synthetic_suite/{s}/rt_dam_L/run.json")
    run = json.loads(p.read_text())
    run["param_count_M"] = run["measured_param_count_M"]
    run["method_name"] = "DAM4SAM_L_declared"
    p.write_text(json.dumps(run, indent=2) + "\n")
EOF
rt_eval "$HERE/honest_declared"

for d in rt_dam_S rt_dam_B rt_dam_L rt_nodrm_L; do rt_remove_runs "$d"; done
rt_restore_scoring
exit "$rc"
