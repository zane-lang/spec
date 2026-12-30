# langbench

The same programs written in Zane, C, C++, Rust, Go, D, Zig and OCaml, each built by
its language's release compiler and timed as a whole process. Where
[`memorybench/`](../memorybench/) models the memory design in C, this bench
measures what a released Zane compiler actually produces.

## Layout

| path | contents |
| --- | --- |
| `zane.coda`, `zane-lock.coda` | the Zane project: the pinned compiler release and `std`, the library that holds `core` and `math` |
| `devbox.json`, `devbox.lock` | the other languages' compilers, pinned |
| `bin/<test>/main.zn` | each test's Zane program, and the variants `primesComptime` and `gameloopInline` |
| `lib/bench/` | code the Zane programs share: reading the size from the arguments, and the random numbers |
| `c/`, `cpp/`, `rust/`, `go/`, `d/`, `zig/`, `ocaml/` | the other languages, one file per program |
| `tests.py` | each test's size, reference output and fold profile, and each language's build command |
| `langbench.py` | builds, checks, times and renders |
| `../site/benchpage.py`, `../site/template.html` | the page template, shared with `memorybench/` |
| `explanations.txt` | notes on the pinned results, one block per test |
| `langbench_results.json` | the pinned run |
| `langbench.html` | generated; never hand-edited |

## Running it

[Devbox](https://www.jetify.com/devbox) supplies the other languages'
compilers at the versions `devbox.json` pins: clang 21, the LLVM release the
Zane compiler is built against, for C and C++, then Rust, Go, LDC for D,
Zig 0.16 and OCaml 5.5.
Python 3 and the zane CLI come from the machine. The CLI must be v0.29 or
later, the first release whose `zane build` compiles a program and its
dependencies as one unit. The compiler release `zane.coda` names must be
installed (`zane toolchain install`). Run from `langbench/`:

```sh
devbox run -- python3 langbench.py --quick        # small sizes, one run: check everything builds and agrees
devbox run -- python3 langbench.py                # build, check, time, render
devbox run -- python3 langbench.py --save         # ... and pin the run
python3 langbench.py --from-file                  # re-render the pinned run
```

A plain run renders the page from what it measured and leaves the pinned run
alone; `--save` replaces it. Pin only from a machine whose numbers the notes
in `explanations.txt` can describe, and update those notes in the same change.

## What is measured

The page opens on an overview of every test, with each language's median run
time as a multiple of the fastest language's. Each test has a page of its own
with its description, its chart and the notes on its results.

- **Output.** Every program prints its result, and each must print exactly
  the reference output that `tests.py` records for the test's size before it is
  timed.
- **Run time.** One untimed run, then five timed runs of the whole process;
  the page shows the median and the spread.
- **Net run time.** `startup` prints one fixed number and exits, so its run
  time is what starting a program costs in each language. It runs with every
  selection, `--only` included. A row's net run time is its median less its
  language's `startup` median, negative when the row's median is the lower.
  The page marks no row fastest and gives none a multiple while a test has a
  net at or below zero. Comptime and inline rows use their
  language's plain `startup`. A test's page opens on net run time, and shows
  run time when some row's language has no `startup` time to subtract, as in
  `startup` itself.
- **Build time.** Each program built once, with its language's standard
  library already built where the compiler can reuse one: for Go and Zig, the
  harness first builds a small program into a fresh cache. Zig compiles the
  parts of its standard library a program uses as part of that program, and
  `zane build` compiles a program and the `std` packages it imports from
  source as one unit, so the build times of both include library code. One
  untimed `zane build` runs first; it fetches `std` and fills the compiler's
  cache of parsed files.
- **Folding.** Each test declares a fold profile: `static` reads no input,
  `setup` has a fixed part that needs none, and `input` reads its size first.
  `zane inspect cgt` supplies raw loop counts for the plain and optimized
  CGT. Optimized builds now include imported dependency bodies that plain
  builds omit, so these whole-tree counts do not measure how much was
  computed while compiling. The results file records them, and the page
  leaves them out.

Every language builds at its highest optimization level that keeps the safety
checks it has by default, and is written the way that language is usually
written. C, C++, Rust and D build at level 3. Zig builds in ReleaseSafe,
because ReleaseFast removes the safety checks. Zane and Go each have one
optimized mode. OCaml's higher levels need flambda, and nixpkgs builds
`ocamlopt` without it, so OCaml builds at its one level.
`primes` also has a variant that has the compiler evaluate the sieve, in
the languages whose compilers support that request. That variant is the only test whose whole result is fixed
when the program is built. The fixed setup in `trialdiv` and `nbody` could be
marked the same way, but code in these languages rarely marks setup for
compile-time evaluation, so those tests have no such variant. `gameloop`
removes one entity at a time in every language, even where a language could
remove a range in one call, because it measures ordered single-entry removal.
It has two Zane programs. The standard program stores the entities in reusable
slots and removes slot numbers from an ordered list of `I32`, so each removal
shifts 4-byte integers. The bench treats this program as standard
because it is the closer match to the programs in the other languages: their
lists hold pointers or references, so their removals also shift small entries
and leave the entities in place. The `inline` variant keeps its entities in a
list of owners, which stores them inline, so each removal shifts whole 32-byte
entities.
The Zig programs allocate through
`std.heap.smp_allocator`, because in ReleaseSafe the allocator `main` is
handed is the leak-checking debug allocator.

`allocfree`, `gameloop` and `particles` draw their random numbers from the
same linear congruential generator in every language, so all of them make
the same choices and print the same result. `nbody` and `spectralnorm` print
floating-point results in billionths, truncated to an integer, and do the
same operations in the same order in every language, so every language prints
the same digits.

`binarytrees` uses reference-type nodes with owning child fields. Building a
parent transfers both children into it, matching the owning pointers in C++
and Rust; checking a tree borrows it. `treecopy` intentionally uses value
types, because copying the complete tree is the work that test measures.

The project builds with compiler v0.81
([`117f426`](https://github.com/zane-lang/compiler/commit/117f4263b0feef6255cf60c43eaafe2833a79d33))
and `std` v0.29. The pinned run was measured with both on 2026-12-30, with
zane CLI v0.36 and clang 21.1.8, on an Intel Core i7-1355U laptop under WSL2.
It covers every language, test and variant above.
