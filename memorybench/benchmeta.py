"""The description of each memorybench test, as its page shows it.

The tables track spec/memory.md. The notes that interpret a run live in
explanations.txt, because they are written after looking at that run.

A test's entry:
    short            its tab, after the test number
    title, setup     the heading and the description under it
    facts            [label, text] pairs listed under the chart
    overview         the row that stands for Zane in the overview table, when
                     it is not the test's first Zane row
    required_rows    rows a results file must time
    required_config  config values a results file must carry, each with the
                     warning shown when it does not
"""

FIXED_GUARD_NOTE = ("These measurements predate the guard region after the fixed-size range: "
                    "every fixed-region bump still compared the frontier against the range's "
                    "end. Rerun the full suite before comparing fixed-region rows with the "
                    "arena.")

SCOPE_FRAMES_NOTE = ("These measurements predate per-scope frame placement. Rerun the full suite "
                     "before attributing per-owner allocator timings to scope frames.")

FRAME_LIMITS = ("placement only, without scope records, object initialization or the page "
                "faults of a first touch")

TEST_META = {
    "Test 1": {
        "short": "Free in order",
        "title": "Allocate, then free in order",
        "setup": "Allocates 100,000 objects of 32 bytes, then frees them in the same order. "
                 "Zane places four owners at fixed offsets in one frame, so it advances the "
                 "allocation frontier once per four objects and resets it at the end.",
        "required_rows": ["Zane (four-owner scope frames)"],
        "required_config": {
            "scope_frames": (True, SCOPE_FRAMES_NOTE),
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [
            ("Per-object fixed bump", "the same region with one bump per object, as a baseline"),
            ("Frame row times", FRAME_LIMITS),
        ],
    },
    "Test 2": {
        "short": "Free in random order",
        "title": "Free in random order",
        "setup": "Frees 100,000 objects of 32 bytes in random order. Allocating and shuffling "
                 "them is not timed. Zane's fixed-size region reclaims everything at once when "
                 "its scope ends, so releasing one object does nothing.",
        "facts": [],
    },
    "Test 3": {
        "short": "Mixed sizes",
        "title": "Mixed sizes, freed in random order",
        "setup": "Allocates 100,000 objects of 8, 16, 32 and 64 bytes in turn, then frees them "
                 "in random order. Zane places one object of each size in a 128-byte frame.",
        "required_rows": ["Zane (four-owner scope frames)"],
        "required_config": {
            "scope_frames": (True, SCOPE_FRAMES_NOTE),
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [
            ("Arena row", "stores pointers and resets without shuffling them; every other row "
                          "also times the shuffle and a record of each object's size"),
            ("Frame row times", FRAME_LIMITS),
        ],
    },
    "Test 4": {
        "short": "Iteration",
        "title": "Iterate over 100,000 entities",
        "setup": "Sums one field over 100,000 entities of 32 bytes in five memory layouts. "
                 "Nothing is allocated or freed while the clock runs. Zane stores an "
                 "Array[Entity, 100000] inline.",
        "facts": [
            ("UList", "a linked list of chunks, 8 entities each"),
            ("CChunked", "an array of pointers to chunks, 64 entities each"),
        ],
    },
    "Test 5": {
        "short": "List growth",
        "title": "Grow a list to 100,000 items",
        "setup": "Appends 100,000 entities of 32 bytes to an empty list. Zane starts with a "
                 "128-byte block and doubles it in place while it can. Past 1 MiB the list moves "
                 "once, into a span with room to grow.",
        "facts": [
            ("Below 1 MiB", "a full list first takes a free block of the doubled size, and "
                            "otherwise grows at the end of its region"),
            ("Past 1 MiB", "the span reserves 64 times its size, and the list grows inside it"),
        ],
    },
    "Test 6": {
        "short": "References",
        "title": "Read through a reference or a pointer",
        "setup": "Reads 100,000 objects through Zane references and through C pointers. A "
                 "reference stores the native address of the owner it names, so both rows "
                 "perform the same access.",
        "facts": [
            ("Cost of a reference", "one native pointer; the owner stores nothing"),
            ("Checked", "every reference names the object it was made from"),
        ],
    },
    "Test 7": {
        "short": "Game loop",
        "title": "Game loop",
        "setup": "Runs 500 frames that each add 30 entities of 32 bytes, remove the 20 oldest "
                 "and any that ran out of health, and update the rest.",
        "required_config": {
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [
            ("Zane row", "one bump per object, without the frames of T1"),
        ],
    },
    "Test 8": {
        "short": "Particles",
        "title": "Particle system",
        "setup": "Runs 500 frames that each add 60 particles of 24 bytes, which live for 10 to "
                 "30 frames. One Zane row splits the update between worker threads.",
        "required_rows": ["Arena (bump + end-of-run reset)"],
        "required_config": {
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [
            ("Dead particles", "Zane and the arena keep their storage until the last frame; the "
                               "pool reuses it"),
            ("Worker threads", "started before the clock"),
        ],
    },
    "Test 9": {
        "short": "Fragmentation",
        "title": "Refill a fragmented heap",
        "setup": "Allocates 100,000 objects of 32 bytes and frees every second one, then times "
                 "50,000 new allocations. Zane does not reuse the gaps in its fixed-size region; "
                 "it allocates past them.",
        "required_config": {
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [],
    },
    "Test 10": {
        "short": "Tree teardown",
        "title": "Tear down a tree",
        "setup": "Visits a tree of about 4,000 nodes from the leaves up, sums their values and "
                 "releases them. In Zane, releasing a node does nothing, and each list of "
                 "children goes back to a stack of equal-sized blocks.",
        "required_rows": ["Arena cascade visit + bulk reset"],
        "required_config": {
            "tree_teardown_checksum": (True, "These measurements predate the checksum-verified teardown and its untimed validation walk; rerun all allocators together before comparing the current harness."),
        },
        "facts": [
            ("Arena row", "the same visit, then one reset; not the reset alone"),
            ("Checked", "the sum and the number of nodes, outside the timed part"),
        ],
    },
    "Test 11": {
        "short": "Stress",
        "title": "Objects and lists together",
        "setup": "Runs 200 cycles that add entities, create lists, append to them, update "
                 "everything and remove some at random. It uses Zane's fixed-size region for the "
                 "entities and its dynamic region for the lists.",
        "required_config": {
            "fixed_guard": (True, FIXED_GUARD_NOTE),
        },
        "facts": [
            ("Sizes", "entities of 32 bytes; list blocks of 128, 256 and 512 bytes"),
        ],
    },
    "Test 12": {
        "short": "Concurrent scan",
        "title": "Scan an array on four threads",
        "setup": "Sums one field over an array of 100,000 entities in four parts of 25,000, "
                 "either in sequence or on four worker threads.",
        "facts": [
            ("Worker threads", "started and warmed up before the clock"),
            ("Checked", "the sum, on every run"),
        ],
    },
    "Test 13": {
        "short": "Block reuse",
        "title": "Reuse blocks in the dynamic region",
        "setup": "Allocates and frees 2,000 blocks each of 128, 256 and 512 bytes, 10 times "
                 "over. Zane keeps a stack of free blocks for every size and alignment, so "
                 "after the first round it allocates from those stacks.",
        "facts": [
            ("Boxed payload", "its type fixes the size, so it indexes its stack directly"),
            ("Backing store", "its size is known at run time, so it looks its stack up"),
            ("Frontier bump only", "never reuses a block"),
            ("Checked", "a block is reused only for its exact size and alignment, last freed "
                        "first, including blocks smaller than a pointer"),
        ],
    },
    "Test 14": {
        "short": "Boxed members",
        "title": "Move, copy and build a boxed tree",
        "setup": "Moves a tree of 8,191 boxed nodes out of its scope, copies it, and builds it "
                 "in place. The move and the copy both allocate every node again; the move also "
                 "returns the old blocks.",
        "overview": "Deep-copy value tree (place source)",
        "facts": [
            ("Move within a scope", "copies only the root's handles, so it is not timed"),
            ("Node", "24 bytes: a value and two handles"),
            ("Checked", "overwriting a boxed member reuses its block, and references to it see "
                        "the new value"),
        ],
    },
}

# The rows that model Zane's design, by how their label starts. The page
# highlights them.
ZANE_ROWS = (
    "Zane",
    "Inline array",                         # T4
    "Native reference",                     # T6
    "Owned Array shards",                   # T12
    "Boxed payload", "Backing store",       # T13
    "Escape roaming", "Deep-copy value", "Construct fresh",  # T14
)

# The overview's other columns: a heading, and how its rows' labels start.
OTHERS = [
    ("malloc", ("malloc", "C realloc")),
    ("Pool", ("Pool",)),
    ("Arena", ("Arena",)),
]


def is_zane(label):
    """Return True when the row labelled *label* models Zane's design."""
    return label.startswith(ZANE_ROWS)
