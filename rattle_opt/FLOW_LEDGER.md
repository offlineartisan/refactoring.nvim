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

- **Branch & commit:** `perf/scope-lookup-index` off `upstream/master` (`efb07ec`), head commit `625b132a8039804f0b9274b2951f3046f9dc3f4a`.
- **Touched files:** `lua/refactoring/utils.lua`, `lua/refactoring/refactor/extract_func.lua`, `tests/test_scope_lookup.lua`. Zero `rattle_opt/` or `deps/` files tracked. `lua/refactoring/utils.lua` `acc_start = pos(buf, d.identifier:start())` intentionally untouched.
- **Test suites run (Neovim v0.12.6, x86-64 Linux):**
  - `make test_extract_func test_extract_var test_print_var test_print_loc test_print_exp test_cleanup test_scope_lookup`: **63/63 PASS** (`16 + 20 + 10 + 6 + 3 + 4 + 4`).
- **Native Lua planted-bug checks (all 4 caught RED, then reverted):**
  1. Inverted tie-break (`idx < best_idx` → `idx > best_idx`) in `smaller_containing_scope_indexed` → **FAIL** (`tests/test_scope_lookup.lua`, exit 2).
  2. Wrong binary-search bound (`upper_bound_pos` → `lower_bound_pos`) in `get_declaration_scope` → **FAIL** (`tests/test_scope_lookup.lua`, exit 2).
  3. Inverted `is_after` comparison (`== -1` → `== 1`) in `extract_func.lua` → **FAIL** (`tests/test_extract_func.lua`, 4 failures, exit 2).
  4. Wrong binary-search bound (`lower_bound_pos` → `upper_bound_pos`) in `scopes_for_range` → **FAIL** (`tests/test_scope_lookup.lua`, exit 2).
- **Pinned CPU-0 interleaved Neovim benchmarks (`taskset -c 0`, AMD Ryzen 9 7900X3D, Neovim v0.12.6 / LuaJIT 2.1.1795877850, 5 interleaved rounds):**

| Lua file | Refs | Scopes | Operation | `efb07ec` (base) | `perf/scope-lookup-index` | Speedup | Output SHA-256 |
|---|---:|---:|---|---:|---:|---:|---|
| 9 lines | 18 | 3 | end-to-end `extract_func` | 1.22 ms | 1.08 ms | 1.13x | `4986e1376820e890` |
| 183 lines | 524 | 41 | `get_declarations_by_scope` | 7.31 ms | 0.29 ms | 25.15x | `4fc39ba1ed31ec6e` |
| 183 lines | 524 | 41 | all `get_declaration_scope` | 22.40 ms | 1.82 ms | 12.29x | identical |
| 183 lines | 524 | 41 | scope total | 29.71 ms | 2.11 ms | 14.06x | identical |
| 183 lines | 524 | 41 | end-to-end `extract_func` | 46.95 ms | 5.36 ms | 8.76x | `4fc39ba1ed31ec6e` |
| 543 lines | 1,564 | 121 | `get_declarations_by_scope` | 55.50 ms | 0.82 ms | 67.91x | `09d8e86a420b131e` |
| 543 lines | 1,564 | 121 | all `get_declaration_scope` | 162.61 ms | 4.25 ms | 38.26x | identical |
| 543 lines | 1,564 | 121 | scope total | 218.11 ms | 5.07 ms | 43.04x | identical |
| 543 lines | 1,564 | 121 | end-to-end `extract_func` | 317.23 ms | 11.43 ms | 27.75x | `09d8e86a420b131e` |
| 1,353 lines | 3,904 | 301 | `get_declarations_by_scope` | 369.46 ms | 2.41 ms | 153.48x | `e4beb50688555843` |
| 1,353 lines | 3,904 | 301 | all `get_declaration_scope` | 1,104.94 ms | 14.48 ms | 76.31x | identical |
| 1,353 lines | 3,904 | 301 | scope total | 1,474.40 ms | 16.89 ms | 87.31x | identical |
| 1,353 lines | 3,904 | 301 | end-to-end `extract_func` | 1,903.54 ms | 24.94 ms | 76.32x | `e4beb50688555843` |

## 4. Staging & upstream PR

- **Pinned proof commit URL:** `https://github.com/offlineartisan/refactoring.nvim/blob/bb9f6b627dbd8510cfea29860fc4c96ec9450986/rattle_opt/opt/src/lib.rt` (verified HTTP `200` logged out).
- **Fork staged draft PR:** `https://github.com/offlineartisan/refactoring.nvim/pull/2` (audited diff: 0 leaks, `acc_start` untouched; closed after upstream submission).
- **Upstream PR:** `https://github.com/ThePrimeagen/refactoring.nvim/pull/570` (`master` ← `offlineartisan:perf/scope-lookup-index`, head `625b132a8039804f0b9274b2951f3046f9dc3f4a`, diff byte-identical to staged draft).
