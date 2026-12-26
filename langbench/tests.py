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
# LLVM backend; every language builds at its level-2 optimization, with the
# safety checks it keeps by default. OCaml's compiler without flambda, the
# build nixpkgs provides, has a single optimization level.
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
        "build": ["clang", "-O2", "-o", "{out}", "{src}", "-lm"],
        "flags": "clang -O2",
    },
    "cpp": {
        "name": "C++",
        "ext": "cpp",
        "version": ["clang++", "--version"],
        "build": ["clang++", "-O2", "-std=c++20", "-o", "{out}", "{src}"],
        "flags": "clang++ -O2 -std=c++20",
    },
    "rust": {
        "name": "Rust",
        "ext": "rs",
        "version": ["rustc", "--version"],
        "build": ["rustc", "-C", "opt-level=2", "-o", "{out}", "{src}"],
        "flags": "rustc -C opt-level=2",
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
        "build": ["ldc2", "-O2", "-of={out}", "-od={tmp}", "{src}"],
        "flags": "ldc2 -O2",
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
# (variant, file stem). "memorybench" numbers the memorybench tests of
# the same workload. The test marked "baseline" is the startup baseline:
# each other row's net run time is its median minus its language's baseline
# median.
TESTS = [
    {
        "id": "startup",
        "title": "Startup baseline",
        "profile": "static",
        "baseline": True,
        "summary": "Prints one number and exits. The run time is therefore "
                   "the cost of starting and stopping a program in each "
                   "language: loading it, initializing its runtime and "
                   "writing one line. Every other test pays the same cost, "
                   "so the page subtracts a language's startup time to get "
                   "its net run time.",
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
                   "the whole result in advance, and the run time "
                   "shows how much work it left for the program. In the comptime rows the source requests "
                   "that evaluation: with a comptime call in Zane, constexpr "
                   "and consteval in C++, a const fn in Rust, an enum "
                   "initializer in D and comptime in Zig. C, Go and OCaml "
                   "have no such request.",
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
        "summary": "Builds a table of the primes below 4,000, then counts "
                   "the primes up to N by dividing each number by the primes "
                   "in the table. Integer division takes most of the time. "
                   "The table is the same in every run, so a compiler may "
                   "build it in advance.",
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
        "summary": "Builds, walks and discards many short-lived perfect "
                   "binary trees of depth up to N, while one large tree "
                   "stays alive. It measures allocating and releasing many "
                   "small objects. C, C++, Rust and Zig free each tree "
                   "explicitly or when its owner goes out of scope. Go, D "
                   "and OCaml use a garbage collector. In Zane each node "
                   "owns its children, and the scope that holds a tree "
                   "releases it.",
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
        "summary": "Repeats z = z² + c up to 50 times for every point of an "
                   "N by N grid, and counts the points that stay within "
                   "radius 2. It measures floating-point arithmetic in a "
                   "tight loop that can stop early. Every language does the "
                   "same operations in the same order. The Benchmarks Game "
                   "version writes a bitmap, and this one prints only the "
                   "count.",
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
        "summary": "Visits every permutation of N items. For each one, it "
                   "reverses the first k + 1 items, where k is the first "
                   "item, until the first item is 0. It measures reading and "
                   "rewriting short integer lists in place. Zane has no "
                   "while loop, so the Zane program flips by recursion and "
                   "visits the N! permutations in a counted loop.",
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
        "memorybench": "4",
        "summary": "Fills a list with N entities of four 8-byte fields, then "
                   "sums one field over the whole list 100 times. It "
                   "measures reading memory in order. Every language except "
                   "OCaml stores the entities side by side in the list. An "
                   "OCaml record that mixes integers and floats is a "
                   "separate heap block, so the OCaml array holds pointers.",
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
        "memorybench": "5",
        "summary": "Appends N entities one at a time to an empty list, "
                   "discards the list, and repeats this 20 times. It "
                   "measures how a list reallocates its storage as it fills. "
                   "No program reserves space in advance, so each language's "
                   "own growth policy applies.",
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
        "memorybench": "10",
        "summary": "Builds a complete four-way tree N levels deep, counts "
                   "its nodes and releases it, 10 times over. Every node "
                   "holds a growable list of its children, so a release has "
                   "to reach every node and every child list. In Go, D and "
                   "OCaml the garbage collector does that work.",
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
        "memorybench": "14",
        "summary": "Builds a perfect binary tree N levels deep, then 20 "
                   "times copies it, sums the copy and discards it. It "
                   "measures allocating and copying nested data. The Zane "
                   "tree is a value type, so an ordinary assignment copies "
                   "all of it. The other languages call a clone function, "
                   "written by hand or derived by the compiler.",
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
        "summary": "Simulates the Sun and the four gas giants for N steps, "
                   "and prints the system's energy before and after in "
                   "billionths. It measures floating-point arithmetic, with "
                   "a square root in the inner loop, over five bodies. The "
                   "starting positions are fixed, so a compiler may compute "
                   "the starting energy in advance.",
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
                   "matrix from its N by N corner, with 10 rounds of the "
                   "power method. The program computes each matrix entry "
                   "when it needs one instead of storing it. It measures "
                   "floating-point division and multiplication over lists, "
                   "on one thread.",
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
        "memorybench": "1 and 2",
        "summary": "Allocates N small objects into a list, then removes them "
                   "in random order by moving the last object into each gap, "
                   "10 times over. It measures how an allocator handles "
                   "small objects that are not freed in the order they were "
                   "allocated. In Go, D and OCaml the garbage collector "
                   "decides when to reclaim the removed objects.",
        "args": ["1000000"],
        "expected": "1000000 92416104\n",
        "check_args": ["10000"],
        "check_expected": "10000 1360832322\n",
        "variants": {},
    },
    {
        "id": "gameloop",
        "title": "Game loop with ordered removal",
        "profile": "input",
        "memorybench": "7",
        "summary": "Runs F frames of a game. Each frame adds 30 entities, "
                   "removes the 20 oldest, updates the rest and removes "
                   "those with no hit points left. The list stays in spawn "
                   "order, so each removal shifts every later entry. Every "
                   "program removes one entity at a time. The standard Zane "
                   "program shifts whole 32-byte entities, because its list "
                   "stores them inline; the other languages shift 8-byte "
                   "pointers or references. The indexed Zane row keeps the "
                   "entities in fixed slots and shifts a list of 4-byte slot "
                   "numbers.",
        "args": ["50000"],
        "expected": "50000 1863 4019734260\n",
        "check_args": ["500"],
        "check_expected": "500 1871 34449268\n",
        "variants": {"zane": [("indexed", "gameloopIndexed")]},
    },
    {
        "id": "particles",
        "title": "Particle system",
        "profile": "input",
        "memorybench": "8",
        "summary": "Runs F frames of a particle system. Each frame adds 60 "
                   "particles that live for 10 to 30 frames, moves the "
                   "living ones and removes the expired ones. Order does not "
                   "matter, so the last particle fills the gap an expired "
                   "one leaves. It measures creating, updating and releasing "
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
        "memorybench": "12",
        "summary": "Fills a list with N entities, then sums one field 100 "
                   "times, each time splitting the list between four "
                   "concurrent calls and waiting for all four. It measures "
                   "starting concurrent work as well as reading memory. Zane "
                   "uses spawn, Go goroutines, D tasks in new threads, Zig "
                   "Io.concurrent, OCaml domains, and C, C++ and Rust "
                   "threads. The OCaml array holds pointers to the entities.",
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
