#!/usr/bin/env bash
# End-to-end verification gate for `refactoring.nvim` Rattle proofs (`rattle-opt`).
# Runs:
#   1. Portable Rattle proofs (`@rattle_dsp_proofs//dsp_core` + `//base` + `//opt` + `librefactoring_rattle.so`)
#   2. Zero-axiom / forbidden-token audit
#   3. Zero `ud2` trap audit across all exported `.so` symbols
#   4. `dup_scan.py --min 2 --extra .` zero-duplicate audit against `dsp_core`
#   5. Direct Python `ctypes` FFI parity (`test_rattle_ffi.py`)
set -euo pipefail

RATTLE_DSP="${RATTLE_DSP:-/home/offlineartisan/rattle}"
RATTLE_OPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_ROOT="$RATTLE_OPT_DIR/build"
DISK_CACHE="${RATTLE_BAZEL_DISK_CACHE:-$HOME/.cache/rattle-bazel-disk-cache}"
mkdir -p "$BUILD_ROOT" "$DISK_CACHE"

echo "=== [1/5] Portable Rattle proofs + librefactoring_rattle.so ==="
(
    cd "$RATTLE_OPT_DIR"
    bazel test --disk_cache="$DISK_CACHE" --nocache_test_results \
        @rattle_dsp_proofs//dsp_core:dsp_core_test \
        //base:refactoring_base_test \
        //opt:refactoring_opt_test
    bazel build --disk_cache="$DISK_CACHE" \
        //:refactoring_bridge \
        //:librefactoring_rattle.so
)
SO_PATH="$RATTLE_OPT_DIR/bazel-bin/librefactoring_rattle.so"
test -f "$SO_PATH"
cp -f "$SO_PATH" "$BUILD_ROOT/librefactoring_rattle.so"

echo "=== [2/5] Zero-axiom / forbidden-token audit ==="
if grep -rnE 'proved\s*=\s*False|axioms\s*=|\bunproved\b|\badmit\b|\bsorry\b' \
    "$RATTLE_OPT_DIR/BUILD.bazel" "$RATTLE_OPT_DIR/base" "$RATTLE_OPT_DIR/opt" \
    "$RATTLE_OPT_DIR/src" "$RATTLE_OPT_DIR/proofs" "$RATTLE_DSP/proofs/dsp_core"; then
    echo "FAIL: forbidden axiom/unproved token found!"
    exit 1
fi
echo "Zero-axiom audit: PASS"

echo "=== [3/5] Exported symbol ud2 trap audit ==="
SYMS=(
    refactoring_rattle_build_prefix_max_end
    refactoring_rattle_smaller_containing_scope_base
    refactoring_rattle_smaller_containing_scope_opt
    refactoring_rattle_scopes_overlap_count_base
    refactoring_rattle_scopes_overlap_count_opt
)
for sym in "${SYMS[@]}"; do
    cnt=$(objdump -d --disassemble="$sym" "$BUILD_ROOT/librefactoring_rattle.so" | grep -c '\bud2\b' || true)
    echo "  $sym: ud2=$cnt"
    if [ "$cnt" -ne 0 ]; then
        echo "FAIL: $sym contains $cnt ud2 trap(s)"
        exit 1
    fi
done
echo "ud2 audit: PASS (0 traps across ${#SYMS[@]} exported symbols)"

echo "=== [4/5] dup_scan.py audit ==="
DUP_OUT=$(cd "$RATTLE_OPT_DIR" && python3 "$RATTLE_DSP/docs/dsp/tools/dup_scan.py" --min 2 --extra .)
echo "$DUP_OUT"
if echo "$DUP_OUT" | grep -q "DUPLICATE OF dsp_core"; then
    echo "FAIL: duplicate of dsp_core found!"
    exit 1
fi
echo "dup_scan audit: PASS"

echo "=== [5/5] Direct Python ctypes FFI parity ==="
python3 "$RATTLE_OPT_DIR/py_harness/test_rattle_ffi.py"

echo "=== ALL RATTLE CHECKS PASSED ==="
