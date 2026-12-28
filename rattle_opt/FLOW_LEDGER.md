# Flow Ledger: `refactoring.nvim` Scope Lookup Optimization

## 1. Project rules & PR gate (`rattlecage-pr` §1)

1. **Effective license:** MIT (root `LICENSE`, all touched Lua files under root MIT). `rattle-opt` is safe to push publicly on `offlineartisan/refactoring.nvim`.
2. **AI policy:** None stated in `CONTRIBUTING.md`, `README.md`, or `.github/`. Mandatory `rattlecage-pr` §2 AI disclosure will be included verbatim.
3. **Issue-first / go-ahead rule:** None in `CONTRIBUTING.md`; direct PR to `master` is permitted.
4. **Base branch & template:** `master`; no `.github/pull_request_template.md` present.
5. **Tests / formatting / checks required:** `make test` (Neovim `stable` & `nightly` via `mini.test`) and `stylua --check .` (`.stylua.toml`: 2-space indent, 120 col width, double quotes, `call_parentheses = "None"`, `collapse_simple_statement = "ConditionalOnly"`).
6. **Overlapping PRs:**
   - Open upstream `#564` touches `inline_func.lua` only (no overlap).
   - Separate correctness PR handles `utils.lua:254` (`acc_start = pos(buf, d.identifier:start())`); this PR does NOT alter line 254's semantics.

## 2. Rattle proofs (`rattle_opt/`, branch `rattle-opt`)

- **Reused `dsp_core` spec:** `Rattle.dsp_core.specs.SortSearch.SortedU32` (0 duplicates reported by `dup_scan.py --min 2 --extra .`).
- **Crates proved (`#![targets("x86_64-linux")]`, `#![total]`, `0` axioms):**
  - `//base:refactoring_base` (`smaller_containing_scope_base`, `scopes_overlap_count_base`) — PASSED (`refactoring_base_test`)
  - `//opt:refactoring_opt` (`build_prefix_max_end`, `lower_bound`, `upper_bound`, `smaller_containing_scope_opt`, `scopes_overlap_window_opt`, `scopes_overlap_count_opt`) — PASSED (`refactoring_opt_test`)
  - `//:refactoring_bridge` & `//:librefactoring_rattle.so` — BUILT (`o3 = True, whole_program = True`)
  - `@rattle_dsp_proofs//dsp_core:dsp_core_test` — PASSED
- **Exact theorems proved:**
  - `build_prefix_max_end`: establishes `IsPrefixMaxEnd(s_end, prefix_max_end)` (length equality, pointwise dominance `s_end[i] <= prefix_max_end[i]`, and monotonicity `SortedU32 prefix_max_end`).
  - `smaller_containing_scope_opt`: given `SortedU32 s_start` and `IsPrefixMaxEnd s_end prefix_max_end`, binary-searching `lo = lower_bound(prefix_max_end, q_end)` and `hi = upper_bound(s_start, q_start)` and scanning `lo..hi` returns the **exact same** smallest-containing-scope index (including strict `<` first-match tie-breaking) as full scan `0..n` (`scan_smaller_range ... 0 n`).
  - `scopes_overlap_window_opt`: proves every interval outside `[lower_bound(prefix_max_end, q_start), upper_bound(s_start, q_end))` has `overlaps_interval = false`.
  - `scopes_overlap_count_opt`: proves scanning `lo..hi` returns the exact same overlap count as full scan `0..n` (`count_overlaps_range ... 0 n`).
- **`ud2` trap audit (`objdump -d` on `librefactoring_rattle.so`):**
  - `refactoring_rattle_build_prefix_max_end`: 0 `ud2`
  - `refactoring_rattle_smaller_containing_scope_base`: 0 `ud2`
  - `refactoring_rattle_smaller_containing_scope_opt`: 0 `ud2`
  - `refactoring_rattle_scopes_overlap_count_base`: 0 `ud2`
  - `refactoring_rattle_scopes_overlap_count_opt`: 0 `ud2`
- **Direct Python `ctypes` FFI parity (`rattle_opt/py_harness/test_rattle_ffi.py`):**
  - 3,624 queries across empty, single-element boundary, tied-length/zero-width, and randomized datasets (`n = 1..512`), comparing Python reference vs `rattle_base` vs `rattle_opt` for both `smaller_containing_scope` and `scopes_overlap_count`: **0 mismatches**.
- **Rattle planted-bug checks (`bazel build //opt:refactoring_opt`):**
  1. Changed `s_len[i] < s_len[best]` to `s_len[i] <= s_len[best]` in `smaller_containing_scope_opt` → **REJECTED** (exit 1, counterexample at `i = 1`, `best = 1` vs spec `0`).
  2. Changed `lower_bound(prefix_max_end, q_start)` to `upper_bound(prefix_max_end, q_start)` in `scopes_overlap_window_opt` → **REJECTED** (exit 1, open goal `scopes_overlap_window_opt-returns-clause-skip_lo`).
- **End-to-end gate:** `./scripts/check.sh` exited `0`.

## 3. Native Lua backport (`perf/scope-lookup-index`) & benchmarks

*(To be filled after implementing, testing, planted-bug checking, and benchmarking `perf/scope-lookup-index`.)*

## 4. Staging & upstream PR

*(To be filled after staging and opening the upstream PR.)*
