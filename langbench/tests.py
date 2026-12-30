"""
Per-test metadata and per-language build rules for langbench.py.

Reader-facing prose about each test lives here, not in code comments; the
interpretation of pinned numbers lives in explanations.txt.
"""

# How each language builds one source file into an executable. "{src}" and
# "{out}" are filled in; "{tmp}" is a scratch directory and "{cache}" the
# language's cache for this run. A rule with "copy_src" builds a copy of the
# source placed in "{tmp}", for a compiler that writes its intermediate files
# beside the source. Clang builds C and C++, so they share Zane's
# LLVM backend; every language builds at its highest optimization level that
# keeps its default safety checks. Go, Zane and OCaml's compiler without
# flambda, the build nixpkgs provides, each have a single optimized mode.
LANGUAGES = {
    "zane": {
        "name": "Zane",
        "version": ["zane", "version"],
        "flags": "zane build (zanec --optimize)",
    },
    "c": {
        "name": "C",
        "ext": "c",
        "version": ["clang", "--version"],
        "build": ["clang", "-O3", "-o", "{out}", "{src}", "-lm"],
        "flags": "clang -O3",
    },
    "cpp": {
        "name": "C++",
        "ext": "cpp",
        "version": ["clang++", "--version"],
        "build": ["clang++", "-O3", "-std=c++20", "-o", "{out}", "{src}"],
        "flags": "clang++ -O3 -std=c++20",
    },
    "rust": {
        "name": "Rust",
        "ext": "rs",
        "version": ["rustc", "--version"],
        "build": ["rustc", "-C", "opt-level=3", "-o", "{out}", "{src}"],
        "flags": "rustc -C opt-level=3",
    },
    "go": {
        "name": "Go",
        "ext": "go",
        "version": ["go", "version"],
        "build": ["go", "build", "-o", "{out}", "{src}"],
        "env": {"GOCACHE": "{cache}", "GO111MODULE": "off"},
        "prime": 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("hello") }\n',
        "flags": "go build",
    },
    "d": {
        "name": "D",
        "ext": "d",
        "version": ["ldc2", "--version"],
        "build": ["ldc2", "-O3", "-of={out}", "-od={tmp}", "{src}"],
        "flags": "ldc2 -O3",
    },
    "zig": {
        "name": "Zig",
        "ext": "zig",
        "version": ["zig", "version"],
        "build": ["zig", "build-exe", "-O", "ReleaseSafe", "-femit-bin={out}",
                  "--cache-dir", "{cache}", "--global-cache-dir", "{cache}", "{src}"],
        "prime": 'const std = @import("std");\n\n'
                 'pub fn main() void {\n    std.debug.print("hello\\n", .{});\n}\n',
        "flags": "zig build-exe -O ReleaseSafe",
    },
    "ocaml": {
        "name": "OCaml",
        "ext": "ml",
        "version": ["ocamlopt", "-version"],
        "build": ["ocamlopt", "-o", "{out}", "{src}"],
        "copy_src": True,
        "flags": "ocamlopt",
    },
}

# The order rows appear in on the page.
LANGUAGE_ORDER = ["zane", "c", "cpp", "rust", "go", "d", "zig", "ocaml"]

# What each fold profile leaves for the compiler, shown beside each test.
PROFILES = {
    "static": "the whole program, because it reads no input",
    "setup":  "the fixed setup, but not the work that depends on the input",
    "input":  "nothing of the measured work, because the program reads its "
              "size first",
}

# Each test: the programs, the size the bench runs it at, and the output every
# language must print at that size. "check" is a small size for --quick.
# "variants" lists the extra programs of a language beyond its plain one, as
# (variant, file stem). "memorybench" numbers the memorybench tests of the same
# workload. "differences" lists how the languages' programs differ. "input" is
# the letter the summary gives the program's argument, "N" when absent. The test
# marked "baseline" is the startup baseline: each other row's net run time is
# its median minus its language's baseline median.
TESTS = [
    {
        "id": "startup",
        "title": "Startup baseline",
        "profile": "static",
        "baseline": True,
        "summary": "Prints one number and exits, so it measures the cost of "
                   "starting and stopping a program. Every other test pays "
                   "the same cost, and its net run time subtracts it.",
        "args": [],
        "expected": "0\n",
        "check_args": [],
        "check_expected": "0\n",
        "variants": {},
    },
    {
        "id": "primes",
        "title": "Prime sieve with a fixed size",
        "profile": "static",
        "summary": "Counts and sums the primes below 20,000 with a sieve. "
                   "The program reads no input, so a compiler may compute "
                   "the result in advance. In the comptime rows the source "
                   "requests that.",
        "differences": "The comptime rows use a comptime call in Zane, "
                       "constexpr and consteval in C++, a const fn in Rust, an "
                       "enum initializer in D and comptime in Zig. C, Go and "
                       "OCaml have no such request.",
        "args": [],
        "expected": "2262 21171191\n",
        "check_args": [],
        "check_expected": "2262 21171191\n",
        "variants": {
            "zane": [("comptime", "primesComptime")],
            "cpp": [("comptime", "primes_comptime")],
            "rust": [("comptime", "primes_comptime")],
            "d": [("comptime", "primes_comptime")],
            "zig": [("comptime", "primes_comptime")],
        },
    },
    {
        "id": "trialdiv",
        "title": "Counting primes by trial division",
        "profile": "setup",
        "summary": "Counts the primes up to N by dividing each number by the "
                   "primes below 4,000. It measures integer division.",
        "args": ["10000000"],
        "expected": "10000000 664579\n",
        "check_args": ["100000"],
        "check_expected": "100000 9592\n",
        "variants": {},
    },
    {
        "id": "binarytrees",
        "title": "Binary trees (Benchmarks Game)",
        "profile": "input",
        "summary": "Builds, walks and discards many short-lived binary trees "
                   "while one large tree stays alive. It measures allocating "
                   "and releasing many small objects.",
        "differences": "Go, D and OCaml use a garbage collector. In Zane the "
                       "scope that holds a tree releases it, and in the others "
                       "an owner or an explicit call does.",
        "args": ["16"],
        "expected": None,
        "check_args": ["10"],
        "check_expected": None,
        "variants": {},
    },
    {
        "id": "mandelbrot",
        "title": "Counting points in the Mandelbrot set",
        "profile": "input",
        "summary": "Counts the points of an N by N grid that stay within "
                   "radius 2 for 50 rounds of z = z² + c. It measures "
                   "floating-point arithmetic in a tight loop that can stop "
                   "early.",
        "args": ["3000"],
        "expected": "3000 3572354\n",
        "check_args": ["200"],
        "check_expected": "200 15899\n",
        "variants": {},
    },
    {
        "id": "fannkuch",
        "title": "Fannkuch-redux (Benchmarks Game)",
        "profile": "input",
        "summary": "Visits every permutation of N items and reverses its "
                   "first items, over and over, until item 0 comes first. It "
                   "measures reading and rewriting short integer lists in "
                   "place.",
        "differences": "Zane has no while loop, so its program flips by "
                       "recursion.",
        "args": ["10"],
        "expected": "73196 38\n",
        "check_args": ["7"],
        "check_expected": "228 16\n",
        "variants": {},
    },
    {
        "id": "entities",
        "title": "Scanning a list of entities",
        "profile": "input",
        "memorybench": [4],
        "summary": "Fills a list with N entities of 32 bytes, then sums one "
                   "field over the whole list 100 times. It measures reading "
                   "memory in order.",
        "differences": "OCaml's array holds pointers to the entities. The "
                       "others store them side by side.",
        "args": ["3000000"],
        "expected": "3000000 149999950000000\n",
        "check_args": ["100000"],
        "check_expected": "100000 166665000000\n",
        "variants": {},
    },
    {
        "id": "listgrowth",
        "title": "Growing a list by appending",
        "profile": "input",
        "memorybench": [5],
        "summary": "Appends N entities one at a time to an empty list and "
                   "discards it, 20 times over. It measures how a list "
                   "reallocates its storage as it fills, because no program "
                   "reserves space in advance.",
        "args": ["2000000"],
        "expected": "2000000 53333320\n",
        "check_args": ["100000"],
        "check_expected": "100000 2666660\n",
        "variants": {},
    },
    {
        "id": "ntree",
        "title": "Building and releasing a tree of lists",
        "profile": "input",
        "memorybench": [10],
        "summary": "Builds a four-way tree N levels deep, counts its nodes "
                   "and releases it, 10 times over. Every node holds a "
                   "growable list of its children.",
        "differences": "Go, D and OCaml leave the release to the garbage "
                       "collector.",
        "args": ["10"],
        "expected": "10 13981010\n",
        "check_args": ["6"],
        "check_expected": "6 54610\n",
        "variants": {},
    },
    {
        "id": "treecopy",
        "title": "Copying a whole tree",
        "profile": "input",
        "memorybench": [14],
        "summary": "Builds a binary tree N levels deep, then 20 times copies "
                   "it, sums the copy and discards it. It measures "
                   "allocating and copying nested data.",
        "differences": "The Zane tree is a value type, so an assignment copies "
                       "all of it. The others call a clone function.",
        "args": ["18"],
        "expected": "18 2748773826560 137438691328\n",
        "check_args": ["12"],
        "check_expected": "12 671006720 33550336\n",
        "variants": {},
    },
    {
        "id": "nbody",
        "title": "N-body simulation (Benchmarks Game)",
        "profile": "setup",
        "summary": "Simulates the Sun and the four gas giants for N steps. "
                   "It measures floating-point arithmetic, with a square "
                   "root in the inner loop, over five bodies.",
        "args": ["5000000"],
        "expected": "5000000 -169075163 -169083133\n",
        "check_args": ["1000"],
        "check_expected": "1000 -169075163 -169087605\n",
        "variants": {},
    },
    {
        "id": "spectralnorm",
        "title": "Spectral norm (Benchmarks Game)",
        "profile": "input",
        "summary": "Approximates the largest singular value of an infinite "
                   "matrix from its N by N corner. It measures floating- "
                   "point division and multiplication over lists, on one "
                   "thread.",
        "args": ["2000"],
        "expected": "2000 1274224152\n",
        "check_args": ["100"],
        "check_expected": "100 1274219991\n",
        "variants": {},
    },
    {
        "id": "allocfree",
        "title": "Allocating objects and releasing them in random order",
        "profile": "input",
        "memorybench": [1, 2],
        "summary": "Allocates N small objects, then releases them in random "
                   "order, 10 times over. It measures how an allocator "
                   "handles objects that are not freed in the order they "
                   "were allocated.",
        "differences": "In Go, D and OCaml the garbage collector decides when "
                       "to reclaim the removed objects.",
        "args": ["1000000"],
        "expected": "1000000 92416104\n",
        "check_args": ["10000"],
        "check_expected": "10000 1360832322\n",
        "variants": {},
    },
    {
        "id": "gameloop",
        "input": "F",
        "title": "Game loop with ordered removal",
        "profile": "input",
        "memorybench": [7],
        "summary": "Runs F frames that each add 30 entities, remove the 20 "
                   "oldest and update the rest. The list stays in order, so "
                   "every removal shifts the entries behind it. In the inline "
                   "Zane row the list holds the entities themselves, so a "
                   "removal shifts whole 32-byte entities.",
        "differences": "The standard Zane list holds 4-byte slot numbers, and "
                       "the entities stay in place in reusable slots. The "
                       "other languages shift 8-byte pointers or references.",
        "args": ["50000"],
        "expected": "50000 1863 4019734260\n",
        "check_args": ["500"],
        "check_expected": "500 1871 34449268\n",
        "variants": {"zane": [("inline", "gameloopInline")]},
    },
    {
        "id": "particles",
        "input": "F",
        "title": "Particle system",
        "profile": "input",
        "memorybench": [8],
        "summary": "Runs F frames that each add 60 particles, move the "
                   "living ones and remove the expired ones. Order does not "
                   "matter, so the last particle fills each gap. It measures "
                   "short-lived objects.",
        "args": ["50000"],
        "expected": "50000 1164 22784086869\n",
        "check_args": ["500"],
        "check_expected": "500 1152 223226995\n",
        "variants": {},
    },
    {
        "id": "concscan",
        "title": "Scanning a list on four threads",
        "profile": "input",
        "memorybench": [12],
        "summary": "Sums one field over a list of N entities 100 times, each "
                   "time split between four concurrent calls. It measures "
                   "starting concurrent work as well as reading memory.",
        "differences": "Zane uses spawn, Go goroutines, D tasks in new "
                       "threads, Zig Io.concurrent, OCaml domains, and C, C++ "
                       "and Rust threads. OCaml's array holds pointers.",
        "args": ["3000000"],
        "expected": "3000000 15150000000\n",
        "check_args": ["100000"],
        "check_expected": "100000 505000000\n",
        "variants": {},
    },
]


def expected_binarytrees(depth):
    """The output binary-trees prints at *depth*, computed rather than stored."""
    max_depth = max(depth, 6)
    lines = [f"stretch {max_depth + 1} {2 ** (max_depth + 2) - 1}"]
    for d in range(4, max_depth + 1, 2):
        iterations = 2 ** (max_depth - d + 4)
        lines.append(f"{iterations} {d} {iterations * (2 ** (d + 1) - 1)}")
    lines.append(f"long {max_depth} {2 ** (max_depth + 1) - 1}")
    return "\n".join(lines) + "\n"


for _test in TESTS:
    if _test["id"] == "binarytrees":
        _test["expected"] = expected_binarytrees(int(_test["args"][0]))
        _test["check_expected"] = expected_binarytrees(int(_test["check_args"][0]))

BASELINE = next(_test["id"] for _test in TESTS if _test.get("baseline"))
