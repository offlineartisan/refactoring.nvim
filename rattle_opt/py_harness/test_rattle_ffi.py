#!/usr/bin/env python3
"""Direct Python ctypes FFI parity check for `librefactoring_rattle.so`."""

import ctypes
import pathlib
import random
import sys


def load_lib() -> ctypes.CDLL:
    here = pathlib.Path(__file__).resolve().parent.parent
    so_path = here / "build" / "librefactoring_rattle.so"
    if not so_path.exists():
        so_path = here / "bazel-bin" / "librefactoring_rattle.so"
    lib = ctypes.CDLL(str(so_path))

    u64_p = ctypes.POINTER(ctypes.c_uint64)
    sz = ctypes.c_size_t
    u64 = ctypes.c_uint64

    lib.refactoring_rattle_build_prefix_max_end.argtypes = [u64_p, sz, u64_p, sz]
    lib.refactoring_rattle_build_prefix_max_end.restype = None

    lib.refactoring_rattle_smaller_containing_scope_base.argtypes = [
        u64_p, sz, u64_p, sz, u64_p, sz, u64, u64
    ]
    lib.refactoring_rattle_smaller_containing_scope_base.restype = sz

    lib.refactoring_rattle_smaller_containing_scope_opt.argtypes = [
        u64_p, sz, u64_p, sz, u64_p, sz, u64_p, sz, u64, u64
    ]
    lib.refactoring_rattle_smaller_containing_scope_opt.restype = sz

    lib.refactoring_rattle_scopes_overlap_count_base.argtypes = [
        u64_p, sz, u64_p, sz, u64, u64
    ]
    lib.refactoring_rattle_scopes_overlap_count_base.restype = sz

    lib.refactoring_rattle_scopes_overlap_count_opt.argtypes = [
        u64_p, sz, u64_p, sz, u64_p, sz, u64, u64
    ]
    lib.refactoring_rattle_scopes_overlap_count_opt.restype = sz

    return lib


def to_u64_buf(vals):
    arr_t = ctypes.c_uint64 * len(vals)
    arr = arr_t(*vals)
    return arr, len(vals)


def py_smaller_containing(starts, ends, lens, qs, qe):
    n = len(starts)
    best = n
    for i in range(n):
        if starts[i] <= qs and qe <= ends[i]:
            if best == n or lens[i] < lens[best]:
                best = i
    return best


def py_overlap_count(starts, ends, qs, qe):
    c = 0
    for s, e in zip(starts, ends):
        if s <= qe and qs <= e:
            c += 1
    return c


def check_dataset(lib, name, intervals, queries):
    intervals = sorted(intervals, key=lambda t: t[0])
    starts = [t[0] for t in intervals]
    ends = [t[1] for t in intervals]
    lens = [t[2] for t in intervals]
    n = len(intervals)

    s_buf, s_len = to_u64_buf(starts)
    e_buf, e_len = to_u64_buf(ends)
    l_buf, l_len = to_u64_buf(lens)
    pm_buf = (ctypes.c_uint64 * n)()

    lib.refactoring_rattle_build_prefix_max_end(e_buf, e_len, pm_buf, n)
    # Check prefix_max_end matches Python running max
    cur = 0
    for i, ev in enumerate(ends):
        cur = ev if i == 0 else max(cur, ev)
        if pm_buf[i] != cur:
            raise AssertionError(f"{name}: prefix_max_end[{i}]={pm_buf[i]} != {cur}")

    for qs, qe in queries:
        ref_sc = py_smaller_containing(starts, ends, lens, qs, qe)
        base_sc = lib.refactoring_rattle_smaller_containing_scope_base(
            s_buf, s_len, e_buf, e_len, l_buf, l_len, qs, qe
        )
        opt_sc = lib.refactoring_rattle_smaller_containing_scope_opt(
            s_buf, s_len, e_buf, e_len, l_buf, l_len, pm_buf, n, qs, qe
        )
        if not (ref_sc == base_sc == opt_sc):
            raise AssertionError(
                f"{name}: smaller_containing({qs}, {qe}) ref={ref_sc} base={base_sc} opt={opt_sc}"
            )

        ref_ov = py_overlap_count(starts, ends, qs, qe)
        base_ov = lib.refactoring_rattle_scopes_overlap_count_base(
            s_buf, s_len, e_buf, e_len, qs, qe
        )
        opt_ov = lib.refactoring_rattle_scopes_overlap_count_opt(
            s_buf, s_len, e_buf, e_len, pm_buf, n, qs, qe
        )
        if not (ref_ov == base_ov == opt_ov):
            raise AssertionError(
                f"{name}: overlap_count({qs}, {qe}) ref={ref_ov} base={base_ov} opt={opt_ov}"
            )

    return len(queries)


def main():
    lib = load_lib()
    total_queries = 0

    # 1. Empty
    total_queries += check_dataset(lib, "empty", [], [(0, 0), (0, 10), (5, 5)])

    # 2. Single interval & exact boundaries
    total_queries += check_dataset(
        lib,
        "single",
        [(10, 20, 10)],
        [(0, 9), (0, 10), (10, 10), (10, 20), (15, 15), (20, 20), (20, 30), (21, 30), (5, 25)],
    )

    # 3. Exact ties in s_len + nested + sibling + zero-width
    ties = [
        (0, 1000, 1000),
        (10, 50, 40),
        (10, 60, 40),   # identical s_len=40, must pick earlier index
        (12, 48, 40),   # identical s_len=40, later start
        (20, 30, 10),
        (20, 30, 10),   # exact duplicate
        (25, 25, 0),    # zero-width scope
        (100, 200, 100),
        (100, 150, 50),
        (200, 300, 100),
    ]
    tie_queries = [
        (0, 0), (10, 50), (15, 45), (20, 30), (25, 25), (24, 26),
        (50, 100), (100, 100), (120, 140), (160, 190), (200, 200), (999, 1001),
    ]
    total_queries += check_dataset(lib, "ties_and_boundaries", ties, tie_queries)

    # 4. Randomized stress across small, medium, and large scope counts (up to 512)
    rng = random.Random(20261228)
    for n in [1, 2, 3, 7, 16, 41, 121, 301, 512]:
        intervals = []
        # Include outer root scope plus nested & sibling scopes & ties
        intervals.append((0, 100000, 100000))
        for _ in range(n - 1):
            a = rng.randint(0, 99000)
            span = rng.choice([0, 1, 5, 20, 100, 500, 2000, 10000])
            b = min(100000, a + span)
            # Occasionally force tied lengths
            blen = rng.choice([b - a, 42, 100])
            intervals.append((a, b, blen))
        queries = []
        for _ in range(400):
            qa = rng.randint(0, 100500)
            qb = qa + rng.choice([0, 1, 3, 15, 80, 500, 5000])
            queries.append((qa, qb))
        total_queries += check_dataset(lib, f"rand_n{n}", intervals, queries)

    print(f"PASS: direct Python ctypes FFI parity ({total_queries} queries x 2 kernels, 0 mismatches)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
