# Target Sheet: `ThePrimeagen/refactoring.nvim`

## 1. Integration & policy rules

- **Repository:** `ThePrimeagen/refactoring.nvim` (`upstream/master` at `efb07ec`)
- **Effective license:** MIT (repo root `LICENSE`, Copyright (c) 2021 ThePrimeagen). All touched Lua files (`lua/refactoring/utils.lua`, `lua/refactoring/refactor/extract_func.lua`, `tests/test_extract_func.lua`) are under the same root MIT license. No copyleft files or dependencies. `rattle-opt` may be published publicly on our fork `offlineartisan/refactoring.nvim`.
- **AI policy:** None stated in `CONTRIBUTING.md`, `README.md`, or `.github/`. Follow `rattlecage-pr` §2 mandatory AI disclosure.
- **Issue-first / go-ahead rule:** None stated in `CONTRIBUTING.md`. Direct PR to `master` is permitted.
- **PR base branch & template:** `master` (default branch; note `.github/` has no PR template).
- **Formatter & style:** `stylua` (`.github/workflows/format.yml` runs `stylua --check .` with latest version). `.stylua.toml`: `column_width = 120`, `line_endings = "Unix"`, `indent_type = "Spaces"`, `indent_width = 2`, `quote_style = "AutoPreferDouble"`, `call_parentheses = "None"`, `collapse_simple_statement = "ConditionalOnly"`.
- **CI test matrix:** `.github/workflows/test.yml` runs `make test` on Ubuntu with Neovim `stable` and `nightly` via `mini.test` + Tree-sitter parsers + LSP servers (for inline tests).
- **Work in flight (open & recent PRs):**
  - Open PR `#564`: `feat(inline_func): preserve indentation...` — touches `inline_func.lua` only. Does not overlap with `utils.lua` or `extract_func.lua`.
  - Recent merged PRs: `#568` (`efb07ec`), `#567` (`2b0ad21`), `#563` (`6eb1eaf`).
  - Parallel correctness PR (separate subagent): fixes `acc_start = pos(buf, d.identifier:start())` in `lua/refactoring/utils.lua:254`. This performance PR intentionally does NOT alter line 254's behavior or fix that defect, keeping correctness and optimization strictly separated.

## 2. Execution targets & runtime

- **Host / runtime:** Neovim `v0.12.6` (LuaJIT `2.1.1795877850`, RelWithDebInfo) on x86-64 Linux (`AMD Ryzen 9 7900X3D 12-Core Processor`).
- **Shipped code path:** Pure Lua (`lua/refactoring/utils.lua`, `lua/refactoring/refactor/extract_func.lua`, `lua/refactoring/debug/print_var.lua`) executed directly by Neovim's embedded LuaJIT runtime using `vim.treesitter`, `vim.range`, `vim.pos`, and `vim.iter`.
- **Configuration options:** `extract_func` runs with default config (`expandtab`, `shiftwidth`, language-specific `code_generation` and `refactor_scope`/`refactor_reference` Tree-sitter queries). Scope lookup runs unconditionally for every supported language (`lua`, `java`, `kotlin`, `php`, `go`, `powershell`, `python`, `ruby`, `vim`, `rust`, `c`, `cpp`, `c_sharp`, `javascript`/`tsx`).

## 3. Contract (Regime A — exact integer/lexicographic equivalence)

- **Regime A (exact discrete order):** Tree-sitter node coordinates `(row, col)` form a strict total order. All scope containment, overlap, tie-breaking, and declaration-scope resolution predicates must match unmodified `upstream/master` (`efb07ec`) 100% identically:
  - `smaller_containing_scope`: returns the exact same `refactor.Scope` (strict `<` on `s:byte_length()`, first matching scope in `scopes` wins ties; first matching node `s` in `si.scope` wins for a given `si`).
  - `scopes_for_range`: returns the exact same list of `refactor.Scope` objects in original `all_scopes` order, deduplicated when a `si.scope` has multiple disjoint nodes.
  - `get_declaration_scope`: returns the exact same `refactor.Scope|nil` (matching the existing `a.scope[1]:start()` descending sort order and `reference_start >= d_start` check).
  - End-to-end `extract_func`: produces byte-identical buffer contents across all test cases and benchmark workloads.

## 4. Shipped baseline timings (pinned CPU-0, `efb07ec`)

Measured on realistic Lua files with `taskset -c 0`:
- 183 lines (445 refs, 41 scopes): `get_declarations_by_scope` = 6.82 ms, all `get_declaration_scope` = 18.90 ms
- 543 lines (1,325 refs, 121 scopes): `get_declarations_by_scope` = 46.15 ms, all `get_declaration_scope` = 136.69 ms
- 1,353 lines (3,305 refs, 301 scopes): `get_declarations_by_scope` = 281.57 ms, all `get_declaration_scope` = 849.31 ms (1,130.9 ms total)

## 5. Verification coverage

- **Native on x86-64 Linux:**
  - Rattle proofs (`@rattle_dsp_proofs//dsp_core:dsp_core_test`, `//base:refactoring_base_test`, `//opt:refactoring_opt_test`, `//:refactoring_bridge`, `//:librefactoring_rattle.so`) with 0 axioms, 0 `ud2`, `dup_scan.py`, and direct Python `ctypes` FFI parity.
  - Neovim `mini.test` non-LSP suites: `test_extract_func` (16+ cases), `test_extract_var` (20 cases), `test_print_var` (10 cases), `test_print_loc` (6 cases), `test_print_exp` (3 cases), `test_cleanup` (4 cases) = 59 baseline cases + new scope-index unit/regression tests.
  - Pinned CPU-0 (`taskset -c 0`) interleaved benchmarks (`efb07ec` vs `perf/scope-lookup-index`).
- **Not run locally:** LSP-dependent inline suites (`test_inline_func`, `test_inline_var`), macOS/Windows Neovim builds, and `stylua` CLI binary (not installed on this host; formatting manually verified against `.stylua.toml`).
