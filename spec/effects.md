# Zane Effect Model

This document specifies Zane's effect model: `mut`, read-only bindings, what each kind of verb may write, capability access, compile-time evaluation, and the compiler guarantees built on top of those rules.

> **See also:** [`functions.md`](functions.md) §2 for method declarations. [`concurrency.md`](concurrency.md) §2 and §4 for parallelism and conflict rules. [`error-handling.md`](error-handling.md) §5 for the connection between effects and abortability.

---

## 1. Overview

Zane uses a structural effect model with a single user-facing effect modifier: `mut`.

- **`No purity keywords`.** Users do not write `pure`, `readonly`, or capability qualifiers.
- **`Subject-local mutation`.** `mut` grants write access to state reachable through `this`, including through references.
- **`Read-only everywhere else`.** Every other parameter is read-only, and so is every reference derived from one. A `!` call is a write, exactly as an assignment is.
- **`Three kinds of verb`.** A `mut` method writes `this`. A method without `mut` and a function write nothing their caller can see. The signature shows whether a verb is a `mut` method, a method without `mut`, or a function.
- **`Capability-based external effects`.** I/O and external state remain explicit because capability objects must be passed or stored. They enter a program as the capability parameters of its entry points, `main` and exported lambdas, which the program's start-up code fills.

> **Story:** [`stories/effects.md`](../stories/effects.md#inferring-effects-instead-of-naming-them) — "Inferring effects instead of naming them".

---

## 2. Core Definitions

### 2.1 Side effect

A side effect is any observable interaction beyond returning a value, including:

- writing through `this`
- interacting with capability objects

### 2.2 Capability

A **capability** is an instance of a type the compiler supplies in `@capabilities$` (§6.6, §6.7) or of a foreign capability ([`ffi.md`](ffi.md) §5.1). These are the **capability types**, and no other type is a capability. An object that stores one is not a capability itself, and neither is an outside handle a capability makes ([`ffi.md`](ffi.md) §5.3).

A capability stands for a single external resource: the terminal, the clock, a C global. It holds no state of the program. The state its methods read and write is **capability-backed state**, and [`concurrency.md`](concurrency.md) §4.5 serializes conflicting accesses to that state. Each capability type has exactly one instance, which exists from the program's start (§6.6, §6.7, [`ffi.md`](ffi.md) §5.1). No expression constructs one, so a capability's type alone determines which resource it stands for, and a program receives one only through an entry point (§6.1).

Every capability type is a reference type, so a capability is shared by reference or borrow and never copied, and a reference derived from a read-only binding stays read-only wherever it goes (§4.4).

> **Story:** [`stories/effects.md`](../stories/effects.md#capabilities-stay-reference-types-and-get-a-definition) — "Capabilities stay reference types, and get a definition".

### 2.3 `mut`

`mut` is the only effect modifier in the language. It appears on methods and grants write access to state reachable through `this`; the write lands on the caller's object or on state reachable from it. `this` is written bare, in methods with and without `mut`, and carries no marker: it is a **borrow** of the caller's value or owner (see [`functions.md`](functions.md) §2.4). It never takes ownership: a `mut` call may change the caller's object, but the caller still holds it afterwards.

### 2.4 Parameters are read-only

Parameters other than `this` are read-only (§4.1). A number parameter read in a body position resolves to a read-only number value ([`generics.md`](generics.md) §3.5).

> **Story:** [`stories/effects.md`](../stories/effects.md#where-mutation-is-allowed-to-reach) — "Where mutation is allowed to reach".

---

## 3. What Each Kind of Verb May Write

A verb's signature shows what it may write. There are three kinds:

| Verb | Called with | May write |
|---|---|---|
| `mut` method | `!` | `this` and everything reached through it (§4.2) |
| Method without `mut` | `:` | nothing its caller can see |
| Function | a plain call | nothing its caller can see |

Every verb may also write storage it owns itself, which its caller never sees. Whatever a verb calls stays within the same bound: a callee writes only through its own `this`, and the caller supplies that `this` with a `!` call on a place the caller may itself write (§4). So the kind of verb bounds everything the call can write, however deep the calls go.

An entry point is the one exception: its body may write the capabilities its capability parameters hold, which no caller lent it (§6.1).

Storage a verb owns is not always unseen by its caller. An **outside handle** ([`ffi.md`](ffi.md) §4.1), such as an open file or a socket, refers to capability-backed state, so a write through it changes state outside the program whoever owns the handle. A `mut` method writes the outside handles it reaches through `this`, like everything else it reaches there. Any other outside handle a verb holds, in a local or in an object a local owns, it writes only where it may write the capability the handle belongs to: in an entry point's body holding that capability as a capability parameter, or in a `mut` method whose `this` reaches it writably. A function or a method without `mut` therefore writes no outside handle, though it may let one it owns be destroyed ([`ffi.md`](ffi.md) §5.2).

Any verb may read capability-backed state through a `:` call on a capability it reaches. A read is not a write, so it does not change what the verb may write. It matters only for ordering against concurrent writes ([`concurrency.md`](concurrency.md) §4.5) and for what the compiler may evaluate ahead of time (§5.3).

> **Story:** [`stories/effects.md`](../stories/effects.md#a-mutating-call-is-a-write) — "A mutating call is a write".

> **Story:** [`stories/ffi.md`](../stories/ffi.md#an-outside-handle-is-the-subject-of-its-own-methods) — "An outside handle is the subject of its own methods".

---

## 4. Effect Enforcement

### 4.1 A read-only binding admits no write

A verb writes a place in one of two ways: it assigns to the place, or it calls a `mut` method with the place as the subject, and that method writes it. A read-only binding admits neither. The read-only bindings are every parameter other than `this`, and `this` in a method without `mut`. Everything reached through a read-only binding is read-only too: its fields, its elements, and the object each of its references names.

```zane
Unit report(console &Console, msg String) {
    console!print(msg);   // ILLEGAL: console is read-only
    return Unit();
}

Unit log(this Console, msg String) mut {
    this!print(msg);      // legal: the subject of a `mut` method
    return Unit();
}

console!log("hello");
```

### 4.2 `mut` does not authorize arbitrary writes

`mut` makes `this` writable and nothing else: a `mut` method's other parameters stay read-only (§4.1). This applies whether the subject is a value type or a reference type: a value subject is mutated in place through its borrow (see [`functions.md`](functions.md) §2.4), not by returning a replacement.

### 4.3 `&` use sites follow ordinary call rules

Reading through a reference is not a side effect by itself. At use sites, references follow the same field-access and method-call rules as owners. Mutation of the owned object's state must still be expressed through a `mut` method call with that object as the subject.

### 4.4 Read-only follows the reference

A reference derived from a read-only binding is read-only wherever it goes: bound to a local, stored in a field, passed as an argument, or returned. The compiler assumes a `mut` method may write through every reference its subject reaches. A `!` call is therefore a compile-time error when its subject reaches a read-only reference through any chain of fields and references.

```zane
Unit f(console &Console) {
    k &Console = console;
    k!print("hi");        // ILLEGAL: k is derived from read-only console
    app App(console);     // App stores its argument in an `&` field
    app!run();            // ILLEGAL: app reaches a read-only reference
    return Unit();
}
```

Each verb judges read-only status against its own bindings. Inside a verb, its parameters are read-only. At a call site, a reference the verb stores or returns takes the writability of the argument it came from, the same substitution that [`lifetimes.md`](lifetimes.md) §1.11 makes for scopes. So `car!setEngine(engine)` leaves `car` writable when `engine` is the caller's own local, and makes `car` reach a read-only reference when `engine` is a parameter of the caller.

> **Story:** [`stories/effects.md`](../stories/effects.md#a-mutating-call-is-a-write) — "A mutating call is a write".

---

## 5. What the Compiler Derives

### 5.1 Subject reachability drives effects

The compiler uses reachability from `this` to determine which state is writable in a `mut` method and readable in any method.

### 5.2 Capability access

Two facts about a call are not in the signature: whether the call reads capability-backed state, and whether it writes it (§3, §6.6). The compiler derives both from the verb's body and from every verb it calls. It uses them for three decisions only: which computations it may evaluate at compile time, which depends on reads alone (§5.3); what a call marked `comptime` may do (§5.6); and which computations it may run in parallel, which depends on both ([`concurrency.md`](concurrency.md) §2). A foreign verb's body is C, so for it both facts come from its signature instead, and from the function values the call passes it ([`ffi.md`](ffi.md) §5.2).

### 5.3 Compile-time evaluation

A verb receives its inputs through its parameters and through capability-backed state; every other value it uses is a literal, a constant, or a value the verb computes from those. So the compiler can tell which computations depend on neither a parameter nor a read of capability-backed state, and it may evaluate any of them at compile time. It may also leave any of them for run time. Evaluating such a computation at compile time changes none of the program's side effects (§2.1) and nothing it computes: each write the computation makes still happens at run time, at the same point and in the same order. Only how long the program takes to run changes. A call marked `comptime` is evaluated at compile time whether or not the compiler would choose to, and may also read capability-backed state (§5.6).

```zane
Int loud(n Int) {
    console!print("computing\n");
    return n * 2;
}

answer Int = loud(21); // may be evaluated at compile time; "computing" is still printed, before answer is set
```

> **Story:** [`stories/effects.md`](../stories/effects.md#compile-time-evaluation-needs-no-termination-proof-and-sits-beside-capability-access) — "Compile-time evaluation needs no termination proof and sits beside capability access".

### 5.4 Reading through a reference is a read

Reading through an `&` is a read like any other. What a verb may write follows from the kind of verb it is (§3), not from whether it reaches an object through an owner or a reference.

### 5.5 Unknown callees are assumed to touch capabilities

When the compiler cannot see a callee's body, as with a call through a function value it cannot resolve, the compiler treats the call as reading and writing capability-backed state. A foreign verb is the exception: what it reads and writes is what its signature states ([`ffi.md`](ffi.md) §5.2), whatever of its C body the compiler sees.

> **Story:** [`stories/effects.md`](../stories/effects.md#inferring-effects-instead-of-naming-them) — "Inferring effects instead of naming them".

### 5.6 Explicit compile-time evaluation

A call marked `comptime` is evaluated at compile time, and its result is built into the program as a constant. Unlike the evaluation of §5.3, it is not optional: a marked call the compiler cannot evaluate is a compile-time error naming the call.

```zane
notes String = comptime readNotes(files, "notes.txt");
```

`comptime` marks a function or method call, as `spawn` does, and may stand wherever an expression may, a package constant's value included. A call to a verb that declares a `@concepts$Block` parameter **MUST NOT** be marked. Every call the marked call makes is evaluated at compile time with it, and none needs a marker of its own. The evaluation runs to completion: the compiler may give up on a computation under §5.3, but not on a marked one, so a marked call that does not terminate is a build that does not terminate.

A marked call may read capability-backed state. Inside the marked call, a capability stands for its counterpart on the machine that runs the build. A read through such a capability reads that machine's state: `arguments` gives the arguments the build was started with, `monotonicNanoseconds` reads that machine's clock (§6.6), and the filesystem's methods read that machine's files (§6.7). Such a read is not a side effect of the program (§2.1). The call's result reflects what the reads return in the current build; the compiler never reuses a result from an earlier build. A marked call that reaches a foreign function the build has no body for, which the compiler cannot run ([`ffi.md`](ffi.md) §5.4), is a compile-time error.

The result **MUST** be a value type, so no reference, capability, or handle crosses into the program ([`memory.md`](memory.md) §2.10). A marked `!` call is a compile-time error, since its subject is run-time storage. Inside the call, writes to its own locals and to the values it creates are unrestricted.

A marked expression **MUST NOT** write capability-backed state: not in the marked call, its arguments or its handler, and not in a computation an argument depends on. The compiler derives whether a computation writes from the bodies of the verbs it can reach (§5.2), and treats an unknown callee as writing (§5.5). A write on a path the evaluation never takes is therefore still a compile-time error.

```zane
Int setup(verbose Bool) {
    if(verbose) {
        console!print("setting up\n");
    }
    return 42;
}

Int loud(n Int) {
    console!print("computing\n");
    return n * 2;
}

ready Int = comptime setup(false);       // compile error: setup can write the console
twice Int = comptime double(loud(21));   // compile error: the argument writes the console

first Int = loud(21);
thrice Int = comptime triple(first);    // compile error: first depends on a write
```

Every argument **MUST** be computable at compile time, and so must the callee of a call through a function value. An argument qualifies when everything it depends on is a literal, a constant, the result of another marked call, or a computation §5.3 permits to be evaluated at compile time. Such a computation is evaluated at compile time with the marked call. An argument that depends on a read of capability-backed state made outside a marked call is a compile-time error.

```zane
now Time = Time.now(clock);
late String = comptime readNotes(files, String(now));     // compile error: now depends on a run-time read

built Time = comptime Time.now(clock);                    // the build's time
notes String = comptime readNotes(files, String(built));  // String(built) is evaluated at compile time with the call
```

A local an argument depends on **MUST** hold a value type or a capability (§2.2). The statements that bind and assign a value-type local fix its value, so the compiler evaluates them at compile time with the marked call. An object of a reference type can change through another reference that never names the local. A capability holds no state of the program, so no write the program makes changes what it stands for, and inside the marked call it stands for its counterpart on the machine that runs the build.

An argument **MUST NOT** depend on the binder of a `match` arm or an abort handler around the marked call. Only the run of that `match` or that handled call fixes the binder's value. A program that needs the value marks a call that holds the whole `match` instead.

An argument **MUST NOT** depend on a local that the program declares outside a block around the marked call and writes inside it, when the verb that receives the block can run it more than once, as `loop` can ([`control-flow.md`](control-flow.md) §3.4). The compiler derives how often a verb can run its block from the verb's body, and assumes that a function value can run a block it receives more than once. The rule holds wherever in the block the write stands, even when every run writes the same value before the call. A local the program declares inside the block is a new local on each run (`control-flow.md` §2.3), so an argument may depend on it. A program that needs a value the block computes across its runs marks a call that holds the whole loop instead.

A local depends on every statement before the call that binds or assigns it, including one whose value a later assignment replaces. A value-type local whose declaration takes its value from a parameter (`late Int = n;`) therefore fails, whatever the program assigns to it afterwards (`late = 3;`).

```zane
limit Int(4);
grid Int = comptime cells(limit);             // limit is computed at compile time with the call

cache ^Cache = Cache();
hits Int = comptime count(cache);             // compile error: cache holds a reference type

shape Shape = Shape.dot(Vec(3, 4));
area Int = match (shape) {
    d dot => comptime measure(d);             // compile error: d is an arm's binder
    c circle => 0;
};
sized Int = comptime measureShape(shape);     // measureShape holds the whole match

size Int(0);
loop(3) {
    size = 5;
    wide Int = comptime cells(size);          // compile error: the loop writes size
    side Int(5);
    tall Int = comptime cells(side);          // side is declared inside the block
}
sum Int = comptime sumOfCells(3);             // sumOfCells holds the whole loop
```

An abortable marked call carries its `?` or `??` handler on the marked expression, like any abortable call ([`error-handling.md`](error-handling.md) §3.1). The handler is evaluated at compile time with the call, under the same rules, so the whole expression is one constant.

> **See also:** [`syntax.md`](syntax.md) §4.10 for the `comptime` forms.

> **Story:** [`stories/effects.md`](../stories/effects.md#comptime-marks-a-call-not-a-scope) — "`comptime` marks a call, not a scope".

> **Story:** [`stories/effects.md`](../stories/effects.md#a-comptime-call-reads-the-build-machine) — "A `comptime` call reads the build machine".

> **Story:** [`stories/effects.md`](../stories/effects.md#pure-dependencies-join-a-comptime-call-and-reads-need-their-own-marker) — "Pure dependencies join a `comptime` call, and reads need their own marker".

> **Story:** [`stories/effects.md`](../stories/effects.md#a-comptime-expression-writes-nothing-its-arguments-included) — "A `comptime` expression writes nothing, its arguments included".

> **Story:** [`stories/effects.md`](../stories/effects.md#a-comptime-calls-locals-hold-value-types-or-capabilities-never-a-binder) — "A `comptime` call's locals hold value types or capabilities, never a binder".

> **Story:** [`stories/effects.md`](../stories/effects.md#a-loop-that-writes-a-local-keeps-it-from-a-comptime-call) — "A loop that writes a local keeps it from a `comptime` call".

---

## 6. Capability Wiring and Explicit State Flow

### 6.1 Capabilities must be passed or stored explicitly

There is no ambient global I/O capability. Code can reach external state only through capability objects it receives or holds. A capability received as a parameter can be read (§4.1). Writing one takes a `mut` method whose `this` reaches it.

Capabilities enter a program through its **entry points**: `main` ([`packages.md`](packages.md) §6.2) and exported lambdas ([`packages.md`](packages.md) §8.2). A parameter of an entry point is a **capability parameter** when its type is a capability type (§2.2), or a **wrapper**: a type with exactly one **capability constructor**. The parameter **resolves to** the capability type, or to every capability type the wrapper's capability constructor takes. No caller supplies it: the program's start-up code passes a capability type's one instance, and for a wrapper calls the capability constructor with the instances it takes and passes the object it makes.

A capability constructor is an anonymous constructor ([`types.md`](types.md) §3.2, §3.3), declared in the home package of its type, that has at least one parameter, takes an `&` to a capability type in each, and declares no abort type. Every other constructor of the type leaves it a wrapper: one that takes any other parameter too, a named one, or one that another package declares ([`types.md`](types.md) §3.11).

```zane
type Terminal = #struct { _console &@capabilities$Console; _clock &@capabilities$Clock; _prefix String; }

// the capability constructor, so `Terminal` is a wrapper
Terminal(console &@capabilities$Console, clock &@capabilities$Clock) { ... }

// neither is a capability constructor
Terminal(console &@capabilities$Console, clock &@capabilities$Clock, prefix String) { ... }
Terminal.quiet(console &@capabilities$Console, clock &@capabilities$Clock) { ... }
```

```zane
Unit main(console Console, files Filesystem, clock @capabilities$Clock) {
    console!print("hello world");
    return Unit();
}
```

A capability parameter of a capability type names that type's one instance, a settled place that exists for the whole run of the program (§2.2). Its scope outlives every other, as a package constant's does, so an `&` to it may be stored anywhere ([`lifetimes.md`](lifetimes.md) §1.1), into an object an exported lambda returns to C included. A wrapper parameter holds an object the start-up code makes for that call, a settled owner local to the entry point's body, so an exported lambda that keeps a capability in the object it returns takes the capability type and makes the wrapper inside that object. No caller lent either, so the body may write the capability it holds (§3), as it may write a symbol it declares. Every other verb gets a capability from an entry point. Passed as an argument, a capability can be read. Stored into an object at construction, it can be written by that object's `mut` methods (§6.2).

An entry point declares the capability parameters it uses, in any order. A parameter whose type has two capability constructors is a compile-time error, since nothing selects between them.

Capability parameters of one entry point may resolve to the same capability type. Each then reaches its one instance: every parameter of the capability type itself names that instance, and every wrapper is an object of its own that holds an `&` to it. The writes made through them conflict as any two writes to one capability do ([`concurrency.md`](concurrency.md) §4.5).

```zane
Unit main(console Console, terminal Terminal) {   // legal: both reach the program's console
    ...
}
```

> **Story:** [`stories/effects.md`](../stories/effects.md#entry-points-receive-capabilities-as-parameters) — "Entry points receive capabilities as parameters".
> **Story:** [`stories/effects.md`](../stories/effects.md#a-wrapper-may-take-several-capabilities-and-wrappers-may-overlap) — "A wrapper may take several capabilities, and wrappers may overlap".

### 6.2 Constructor injection is ordinary capability wiring

Capabilities may be stored into objects at construction time. This does not create ambient authority; it only records an explicit owning path by which later methods can reach the capability. A capability stored from a writable source can be written by the object's `mut` methods; a capability stored from a read-only source stays read-only (§4.4).

### 6.3 `&` fields can also expose read access paths

Storing an `&` field is another explicit means of making state reachable. This does not create a distinct use-site effect rule; what a verb may write through it still follows from the kind of verb it is (§3).

### 6.4 Context objects are explicit, not magical

A "context object" that groups several capabilities is just another ordinary object in the ownership graph. It may reduce parameter count, but it does not hide effects from the compiler because the reachable capabilities are still explicit in storage and call structure.

### 6.5 Prop drilling is intentional

Passing capabilities through constructors and methods is part of the design. It keeps effects visible in object structure rather than hidden in ambient module state.

> **Story:** [`stories/effects.md`](../stories/effects.md#no-ambient-io-effects-you-can-see-in-the-structure) — "No ambient I/O: effects you can see in the structure".

### 6.6 The compiler's capabilities

The compiler supplies five capability types, all in the intrinsic namespace `@capabilities$` ([`syntax.md`](syntax.md) §2.7):

| Type | Stands for |
|---|---|
| `@capabilities$Console` | The terminal the program prints to |
| `@capabilities$Arguments` | The arguments the program was started with |
| `@capabilities$Clock` | The system's monotonic clock |
| `@capabilities$Threads` | The size of the runtime's thread pool ([`concurrency.md`](concurrency.md) §2.2) |
| `@capabilities$Filesystem` | The program's files (§6.7) |

Each is a reference type that cannot be constructed. A program has one instance of each, created when the program starts, and every part of it that uses one uses that single instance. An entry point receives it as a capability parameter (§6.1). Each stands for its own resource, so code given one reaches none of the others: code given the clock cannot print, and code given the arguments cannot resize the thread pool.

An entry point passes the instances on like any other capability. Passed as an argument, a capability can be read. Stored into an object at construction, it can be written by that object's `mut` methods (§4.4). Either way, a package that uses one shows it in what it receives (§6.1, §6.5). Every package can name the types, which is what lets a verb declare a parameter or field of one.

Their methods are stated over storage primitives, like every intrinsic, and are found through the type's home, `@capabilities$` ([`functions.md`](functions.md) §6.1). `core` wraps the console in its own `Console`, whose methods take `String`. `Console` is a wrapper of `@capabilities$Console`, with a capability constructor from an `&@capabilities$Console`, so an entry point receives it directly:

```zane
Unit main(console Console) {
    console!print("hello world");
    return Unit();
}
```

The console's own method borrows a string primitive ([`types.md`](types.md) §2.7). It writes exactly its length in bytes and does not interpret escapes, so the bytes need no terminator:

```zane
@primitives$Unit print(this @capabilities$Console, text @primitives$String) mut
```

The arguments' one method gives the arguments the program was started with:

```zane
@primitives$List[@primitives$String] arguments(this @capabilities$Arguments)
```

It returns a new list holding one string per argument, in the order they were given, without the program's own name. Where the system passes arguments as bytes, each string holds those bytes unchanged. Where it passes them as UTF-16, each string holds their UTF-8 encoding. A program started with no arguments gets an empty list.

The clock's one method gives the time on the system's monotonic clock, in nanoseconds:

```zane
@primitives$I64 monotonicNanoseconds(this @capabilities$Clock)
```

A reading is made at its place in its verb: the work of the statements before it is finished, and the work of the statements after it has not begun. The compiler moves no work across a reading, so parallelism it adds ([`concurrency.md`](concurrency.md) §2.1) never runs across one, and a program that reads the clock around some work measures that work. A call marked `spawn` is the one exception: what it started may still be running ([`concurrency.md`](concurrency.md) §3). A reading is never less than one made before it in the same run, and two readings in one verb are made in the order they are written. The clock's starting point is unspecified, so a program uses only the difference of two readings.

Writing to the console and resizing the thread pool are writes to capability-backed state. An entry point's body may make them through its capability parameters (§3). Every other verb makes them only as a `mut` method whose `this` reaches the console or the `@capabilities$Threads`. Calling `arguments` or `monotonicNanoseconds` is a read of capability-backed state, so any verb that reaches the arguments or the clock may make it, and no computation that depends on what they return is evaluated at compile time under §5.3. Inside a call marked `comptime`, `arguments` gives the arguments the build was started with, and `monotonicNanoseconds` reads the clock of the machine that runs the build (§5.6).

> **Story:** [`stories/effects.md`](../stories/effects.md#where-the-first-capability-comes-from) — "Where the first capability comes from".
> **Story:** [`stories/effects.md`](../stories/effects.md#the-console-moves-into-core) — "The console moves into `core`".
> **Story:** [`stories/effects.md`](../stories/effects.md#arguments-becomes-the-first-read-of-capability-backed-state) — "`arguments` becomes the first read of capability-backed state".
> **Story:** [`stories/effects.md`](../stories/effects.md#the-capability-types-move-into-capabilities-and-the-runtime-splits-into-three) — "The capability types move into `@capabilities$`, and the runtime splits into three".

### 6.7 The program's filesystem

The program's filesystem is one of the capabilities of §6.6: code given the clock cannot reach a file through it, and code given the filesystem cannot print. Its type, `@capabilities$Filesystem`, is a reference type that cannot be constructed. Its one instance is created when the program starts, and an entry point receives it as a capability parameter (§6.1). `core` wraps it in its own `Filesystem`, whose methods take `String` and abort with a `FileError`, and which is a wrapper of it, with a capability constructor from an `&@capabilities$Filesystem`:

```zane
Unit main(fs Filesystem) {
    fs!write("notes.txt", "milk\n") ?? Unit();
    text String = fs:read("notes.txt") ?? String("");
    return Unit();
}
```

Its own methods borrow string primitives. A path is relative to the directory the program was started in unless it is absolute, and `/` separates its parts on every system:

```zane
@primitives$String?@primitives$I64 readFile(this @capabilities$Filesystem, path @primitives$String)
@primitives$Unit?@primitives$I64 writeFile(this @capabilities$Filesystem, path @primitives$String, bytes @primitives$String) mut
@primitives$Unit?@primitives$I64 appendFile(this @capabilities$Filesystem, path @primitives$String, bytes @primitives$String) mut
@primitives$Unit?@primitives$I64 removeFile(this @capabilities$Filesystem, path @primitives$String) mut
@primitives$Unit?@primitives$I64 makeDirectory(this @capabilities$Filesystem, path @primitives$String) mut
@primitives$Unit?@primitives$I64 removeDirectory(this @capabilities$Filesystem, path @primitives$String) mut
@primitives$List[@primitives$String]?@primitives$I64 listDirectory(this @capabilities$Filesystem, path @primitives$String)
@primitives$Unit?@primitives$I64 rename(this @capabilities$Filesystem, from @primitives$String, to @primitives$String) mut
@primitives$I64 fileKind(this @capabilities$Filesystem, path @primitives$String)
```

- **`readFile`** gives the file's bytes unchanged.
- **`writeFile`** makes the file hold `bytes`, and **`appendFile`** adds `bytes` at its end; each makes the file when it does not exist.
- **`removeFile`** removes a file, and **`removeDirectory`** an empty directory.
- **`makeDirectory`** makes an empty directory inside one that exists.
- **`listDirectory`** gives the names in a directory, without `.` and `..`, sorted bytewise.
- **`rename`** moves a file or a directory, replacing a file at `to`.
- **`fileKind`** gives `0` when nothing is at the path, `1` for a file, `2` for a directory, and `3` for anything else, a path the system cannot inspect included; it never aborts.

Every other operation that fails aborts with a code: `1` when nothing is at the path, `2` when the system denies permission, `3` when a file or a directory is already there, `4` when the path names a directory where a file is required or the other way round, `5` when the directory still holds entries, and `6` for any other failure, a path holding a zero byte included. `core`'s `FileError` is an enum with one member per code, in that order: `notFound`, `denied`, `exists`, `wrongKind`, `notEmpty`, and `failed`. Where the system passes paths as UTF-16, the runtime converts a path's UTF-8 to UTF-16.

The `mut` methods write capability-backed state, which only an entry point's body, or a `mut` method whose `this` reaches the filesystem, may do (§3). `readFile`, `listDirectory`, and `fileKind` read it, so no computation that depends on what they return is evaluated at compile time under §5.3. Inside a call marked `comptime`, they read the files of the machine that runs the build, from the directory the build was started in (§5.6), and a write is a compile-time error.

---

## 7. Constructors, Allocation, and Abortability

### 7.1 Constructors may allocate but are not `mut`

Constructors create values and therefore participate in allocation, but they do not mutate an existing subject.

### 7.2 Allocation and destruction are not writes

Heap allocation and destruction are runtime implementation events, not writes in the sense of §4.1. A verb that allocates and destroys only its own storage writes nothing its caller can see.

### 7.3 Abortability is orthogonal

A verb's abort type and the kind of verb it is (§3) are independent: a verb of any kind may be abortable.

> **Story:** [`stories/effects.md`](../stories/effects.md#memory-machinery-is-deliberately-not-an-effect) — "Memory machinery is deliberately not an effect".

---

## 8. Concurrency Implications

### 8.1 Work that writes nothing is a natural parallelization candidate

A call to a method without `mut` or to a function writes nothing its caller can see (§3). Unless it touches capability-backed state (§5.2), the compiler may reorder it and run it in parallel, subject to profitability heuristics.

### 8.2 Reads compose with concurrent mutation

Multiple concurrent reads are legal. For external, capability-backed state a read that conflicts with a concurrent write to the same state is serialized by the compiler/runtime ([`concurrency.md`](concurrency.md) §4.5). For in-memory value state, a concurrent read instead takes a coherent snapshot rather than blocking (see [`concurrency.md`](concurrency.md) §4.4).

### 8.3 Concurrent mutation is governed by the spawn rules

Concurrent mutation is not a per-`mut`-call property; it is governed by the spawn rules in [`concurrency.md`](concurrency.md) §4. A spawned mutating call's subject **MUST** be a value type, no two concurrent spawns may mutably borrow the same storage, and the spawning scope may not write an owner it lent a spawn until its block drains ([`concurrency.md`](concurrency.md) §4.3). A worker pool's element may be a reference type whose every `&` names a constant ([`concurrency.md`](concurrency.md) §6.4). A value type's transitive alias-freedom (see [`memory.md`](memory.md) §2.10) is what lets the compiler settle the absence of a data race from the subject's type alone.

---

## 9. Summary

| Concept | Rule |
|---|---|
| `mut` method | Called with `!`; writes `this` and everything reached through it |
| Method without `mut`, function | Write nothing their caller can see |
| Read-only binding | Every parameter other than a `mut` method's `this`; accepts neither an assignment nor a `!` call |
| Derived reference | A reference derived from a read-only binding stays read-only wherever it goes; a `!` call whose subject reaches one is an error |
| Outside handle | Written by a `mut` method that reaches it through `this`, or, held in a verb's own storage, only where the verb may write the capability it belongs to |
| Capability constructor | An anonymous constructor declared in the home package of its type, with at least one parameter, an `&` to a capability type in each, and no abort type; other constructors do not affect whether the type is a wrapper |
| Entry point | `main` or an exported lambda; its capability parameters, each a capability type, whose one instance outlives every scope, or a wrapper, a type with exactly one capability constructor, are filled by the program's start-up code, and its body may write what they hold; several may reach the same capability |
| Derived facts | Capability reads and capability writes come from the body and its callees, or for a foreign verb from its signature and the function values it is passed, and govern only compile-time evaluation, the permitted behaviour of a `comptime` call, and parallelism |
| Compile-time evaluation | A computation that depends on no parameter and no read of capability-backed state may be evaluated at compile time, which changes none of the program's side effects and nothing it computes |
| `comptime` call | Evaluated at compile time or the build fails, to completion; may read capability-backed state, through capabilities standing for the build machine's; nothing in the marked expression or what its arguments depend on can write any, judged from the verbs it reaches; writes no subject; its result is a value type; its arguments depend only on constants, other marked calls, computations §5.3 permits, and locals that hold a value type or a capability, never on a binder around the call or on a local the program declares outside a block around the call that can run more than once and writes inside it |
| Capabilities | The instances of the types of `@capabilities$` and foreign capabilities, which hold no state of the program; one instance per type; reference types, reachable only as objects passed or stored; they enter the program as the capability parameters of its entry points |
| Compiler's capabilities | `@capabilities$Console`, `@capabilities$Arguments`, `@capabilities$Clock`, `@capabilities$Threads`, and `@capabilities$Filesystem`, each its own resource; code given one reaches none of the others |
| Program arguments | Read through `@capabilities$Arguments`'s `arguments`; nothing that depends on them is evaluated at compile time under §5.3; inside a `comptime` call they are the build's arguments |
| Program clock | Read through `@capabilities$Clock`'s `monotonicNanoseconds`, a reading made at its place in its verb, which no work is moved across, and never less than an earlier one; nothing that depends on it is evaluated at compile time under §5.3; inside a `comptime` call it reads the build machine's clock |
| Program filesystem | The one instance of `@capabilities$Filesystem`, a capability separate from the others; `readFile`, `fileKind`, and `listDirectory` are reads of capability-backed state and the `mut` methods are writes; every operation but `fileKind` aborts with a code when it fails, and `fileKind` gives `3` for a path it cannot inspect; inside a `comptime` call a read reaches the build machine's files and a write is a compile-time error |
