#ifndef REFACTORING_RATTLE_H
#define REFACTORING_RATTLE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Build `prefix_max_end[i] = max_{k <= i} s_end[k]`.
 * Preconditions:
 *   - `s_end_len == prefix_max_end_len`
 *   - Non-NULL pointers when length > 0; non-aliasing slices.
 */
void refactoring_rattle_build_prefix_max_end(
    const uint64_t *s_end_ptr,
    size_t s_end_len,
    uint64_t *prefix_max_end_ptr,
    size_t prefix_max_end_len);

/*
 * Full-scan baseline: smallest containing scope index in `0..n`, or `n` if none.
 * Ties in `s_len` break in favor of the smallest index.
 * Preconditions:
 *   - `s_start_len == s_end_len == s_len_len`
 */
size_t refactoring_rattle_smaller_containing_scope_base(
    const uint64_t *s_start_ptr,
    size_t s_start_len,
    const uint64_t *s_end_ptr,
    size_t s_end_len,
    const uint64_t *s_len_ptr,
    size_t s_len_len,
    uint64_t q_start,
    uint64_t q_end);

/*
 * Binary-search-pruned smallest containing scope index in `0..n`, or `n` if none.
 * Proved bit-exact (including tie-breaking) against `smaller_containing_scope_base`.
 * Preconditions:
 *   - `s_start_len == s_end_len == s_len_len == prefix_max_end_len`
 *   - `s_start` sorted non-decreasing
 *   - `prefix_max_end` satisfies `IsPrefixMaxEnd(s_end, prefix_max_end)`
 */
size_t refactoring_rattle_smaller_containing_scope_opt(
    const uint64_t *s_start_ptr,
    size_t s_start_len,
    const uint64_t *s_end_ptr,
    size_t s_end_len,
    const uint64_t *s_len_ptr,
    size_t s_len_len,
    const uint64_t *prefix_max_end_ptr,
    size_t prefix_max_end_len,
    uint64_t q_start,
    uint64_t q_end);

/*
 * Full-scan baseline: count intervals `[s_start[i], s_end[i]]` overlapping `[q_start, q_end]`.
 * Preconditions:
 *   - `s_start_len == s_end_len`
 */
size_t refactoring_rattle_scopes_overlap_count_base(
    const uint64_t *s_start_ptr,
    size_t s_start_len,
    const uint64_t *s_end_ptr,
    size_t s_end_len,
    uint64_t q_start,
    uint64_t q_end);

/*
 * Binary-search-pruned overlap count.
 * Proved exact against `scopes_overlap_count_base`.
 * Preconditions:
 *   - `s_start_len == s_end_len == prefix_max_end_len`
 *   - `s_start` sorted non-decreasing
 *   - `prefix_max_end` satisfies `IsPrefixMaxEnd(s_end, prefix_max_end)`
 */
size_t refactoring_rattle_scopes_overlap_count_opt(
    const uint64_t *s_start_ptr,
    size_t s_start_len,
    const uint64_t *s_end_ptr,
    size_t s_end_len,
    const uint64_t *prefix_max_end_ptr,
    size_t prefix_max_end_len,
    uint64_t q_start,
    uint64_t q_end);

#ifdef __cplusplus
}
#endif

#endif /* REFACTORING_RATTLE_H */
