# Zane GPU Kernels

This document specifies GPU kernels: which functions the compiler can translate for a GPU, which values can move to a GPU and back, how a kernel's results may differ from the CPU's, and the `gpu` package that runs kernels.

> **See also:** [`functions.md`](functions.md) §7 for function values. [`generics.md`](generics.md) §8.4 and §8.8 for `fill` and `map` on the containers. [`ffi.md`](ffi.md) for the C code through which a package reaches a GPU. [`math.md`](math.md) §2.2 for exact and approximate functions.

---

## 1. Overview

A **kernel** is a function value that the compiler also translates into a program for a GPU. The GPU calls the function many times at once, and each call computes one result.

```zane
type Star = struct { place Vec; mass F32; }

Unit?@primitives$String main(gpu Gpu) {
    gpu!start() ? why { abort @primitives$String(why); }
    stars List[Star] = readStars();
    pulls List[F32] = gpu!map(stars, stars, F32(star Star, all List[Star]) => total(all, star));
    return Unit();
}
```

- **`Ordinary functions`.** A kernel is a lambda like any other. It calls ordinary verbs of any package, such as `total`, and the program may call the same verbs on the CPU (§3).
- **`Types of any package`.** A type's structure alone determines whether its values can move to a GPU. A `struct` a program declares moves on the same terms as `core`'s `Int` (§4).
- **`No privileged package`.** The compiler provides the kernel's text and the bytes of a value. A package runs the text through its own C code, and any package can do so (§6). The `gpu` package is one that does (§7).
- **`No order between calls`.** The calls of one run have no order, and none of them sees another's result (§2.3).
- **`Approximate floats`.** Float operations in a kernel are approximate, and operations on integers and Booleans give the CPU's results (§5.2).

> **Story:** [`stories/kernels.md`](../stories/kernels.md#a-kernel-is-an-ordinary-function-value-and-no-package-is-privileged) — "A kernel is an ordinary function value, and no package is privileged".

---

## 2. Making a Kernel

### 2.1 `kernel` calls a function for each position

`@primitives$String.kernel` takes a function value and gives the text of its kernel, which §6 specifies. It has one overload for each number of inputs, from none to four:

```zane
@primitives$String.kernel(make [R Type|I @kinds$Either])
@primitives$String.kernel(make [R Type|I @kinds$Either, A Type])
@primitives$String.kernel(make [R Type|I @kinds$Either, A Type, B Type])
@primitives$String.kernel(make [R Type|I @kinds$Either, A Type, B Type, C Type])
@primitives$String.kernel(make [R Type|I @kinds$Either, A Type, B Type, C Type, D Type])
```

A **run** of the kernel has a count, and calls `make` once for each position from 1 through that count. Each call receives its position first and then the run's **inputs**, which are the same for every call. The result of the call at position `i` is element `i` of the run's results.

`make` takes its position as a type `I`: `@primitives$I64`, or a type with an implicit constructor from `@primitives$I64`. The position reaches `make` through that constructor, as it does in `ArrayRef.fill` ([`generics.md`](generics.md) §8.4).

`R` **MUST** be a flat type, and each input's type a transferable type (§4.1).

### 2.2 `mapKernel` calls a function for each element

`@primitives$String.mapKernel` gives the text of a kernel whose first input is a list. A run calls `make` once for each element of the list:

```zane
@primitives$String.mapKernel(make [R Type|T Type])
@primitives$String.mapKernel(make [R Type|T Type, I @kinds$Either])
@primitives$String.mapKernel(S Type, make [R Type|T Type, S])
@primitives$String.mapKernel(S Type, make [R Type|T Type, I @kinds$Either, S])
```

`make` receives the element, then the element's position when `make` takes one, then the **state** when there is one. The state is the kernel's second input. The call passes the state's type as the argument `S`, which distinguishes a state from a position.

`T` and `R` **MUST** be flat types, and `S` a transferable type (§4.1).

### 2.3 The calls of a run have no order

The GPU makes the calls of one run at the same time, in groups, or one after another, in any order. A kernel writes nothing outside its own call (§3.2), so no call can observe another, and the order changes none of the results.

### 2.4 The build knows the function

The compiler translates a kernel when it builds the program, so it **MUST** be able to determine the function at build time. The argument is therefore one of these:

- a lambda;
- a lambda-variable ([`functions.md`](functions.md) §7.3) that the program never assigns again, whether a local or a package constant;
- a parameter of the enclosing verb, when every call of that verb passes one of these.

Every other function value is a compile-time error, such as one read from a field or a list, or one of two that the program selects while it runs. A verb can therefore take a kernel's function as a parameter, but a lambda that makes a kernel from its own parameter is a compile-time error, because a call through a function value does not determine the argument.

```zane
@primitives$String shader(make [R Type|Int]) => @primitives$String.kernel(make);

double Int(i Int) => i * 2;

first @primitives$String = shader(Int(i Int) => i * i);   // legal: a lambda
second @primitives$String = shader(double);               // legal: a lambda-variable

chosen [Int|Int] = double;
if(fast) { chosen = Int(i Int) => i + i; }
third @primitives$String = shader(chosen);                // compile error: chosen while the program runs
```

The text of a kernel is constant for a build. Making a kernel calls no function and reads and writes nothing. A `comptime` call ([`effects.md`](effects.md) §5.6) that reaches `kernel` or `mapKernel` is a compile-time error.

---

## 3. Operations in a Kernel

### 3.1 A kernel calls ordinary verbs

Nothing marks a function as a kernel. The compiler checks the function's body and the body of every verb it reaches, in any package, when a program makes a kernel from the function. A kernel may:

- compute with numbers, and with structs, variants, enums, and arrays;
- branch, `match`, repeat, and return from inside a loop;
- call functions and methods, handle their aborts, and pass them lambdas and block arguments;
- hold objects of reference types that it makes itself, and call `mut` methods on them;
- read its inputs, their lists included, and read package constants, which the compiler then evaluates at compile time.

### 3.2 Operations refused in a kernel

A kernel is a compile-time error when the function, or a verb it reaches:

- calls itself, directly or through other verbs;
- makes or reads a string;
- makes a list, or writes an element of one;
- makes or reads a member that [`adt.md`](adt.md) §4 requires to be boxed;
- reads or writes capability-backed state ([`effects.md`](effects.md) §5.2);
- calls a foreign verb ([`ffi.md`](ffi.md) §3);
- uses `spawn` or a worker pool;
- calls a function value that the compiler cannot determine at build time;
- reads a package constant that the compiler cannot evaluate at compile time;
- calls an approximate function of `@math$` ([`math.md`](math.md) §2.6) on an `@primitives$F64`.

The compiler reports the reason and the verb that caused the error. The compiler may also refuse a kernel whose text would exceed a size limit that the compiler sets.

```zane
gpu!fill(100, Int(i Int) => i * i);                      // legal
gpu!fill(100, Int(i Int) => List([i, i])[1]);            // compile error: makes a list
gpu!fill(100, Int(i Int) => factorial(i));               // compile error when factorial calls itself
```

---

## 4. Values a GPU Can Hold

### 4.1 Flat types and transferable types

A GPU has its own memory, where an address in the program's memory names nothing. Whether a value can move to a GPU therefore depends on whether its type holds an address.

A **flat type** is a value type whose values hold no address:

- `@primitives$I32`, `@primitives$I64`, `@primitives$F32`, `@primitives$F64`, `@primitives$U8`, `@primitives$Bool`, and `@primitives$Unit`;
- an `enum`;
- an `@primitives$Array[T, n]` of a flat `T`;
- a `struct` whose every field is of a flat type, and a `variant` whose every payload is;
- a distinct type over a flat type.

A `struct` or `variant` on a containment cycle is never flat, because it boxes a member or holds a list of itself ([`adt.md`](adt.md) §4). Off a cycle, an implementation may choose to box a variant's payload. That choice does not affect whether the variant is flat, and §4.2 specifies the bytes of such a payload.

A **transferable type** is one of these:

- a flat type;
- an `@primitives$List[T]` of a flat `T`;
- a `struct` whose every field is of a transferable type;
- a distinct type over a transferable type.

So `core`'s `List[Star]` is transferable, and so is a struct that holds several lists beside other values. A list of lists is not transferable, nor is a variant or an array that holds a list. A string is neither flat nor transferable, and neither is a type that holds one.

```zane
type Scene = struct { spheres List[Sphere]; lights List[Light]; sky Color; }   // transferable
type Named = struct { name String; place Vec; }                                // not transferable
type Mesh = struct { faces List[List[Int]]; }                                  // not transferable
```

The rules name no package. `core`'s types are flat or transferable because of what they are declared over ([`types.md`](types.md) §2.6).

> **Story:** [`stories/kernels.md`](../stories/kernels.md#a-value-moves-as-its-bytes-when-it-holds-no-address) — "A value moves as its bytes when it holds no address".

### 4.2 `toBytes` and `fromBytes`

Two functions turn a value of a transferable type into bytes and back:

```zane
@primitives$String @primitives$toBytes(value T Type)
T @primitives$fromBytes(T Type, bytes @primitives$String)
```

`toBytes` gives a string of the bytes that hold `value`, those of its lists' elements included. `fromBytes` gives the `T` that `bytes` holds. A `T` that is not transferable is a compile-time error.

`@primitives$fromBytes(T, @primitives$toBytes(value))` is a copy of `value`, and the bytes hold no address. When `value` is a list, its bytes are the bytes of its elements in order, with none before the first element or after the last. Every element takes the same number of bytes, and at least one, even when its type is `@primitives$Unit`. When `value` is a struct that holds lists, its bytes also record the length of each list. A kernel's shader reads its inputs from the same bytes (§6.3).

Bytes that hold no part of the value, such as those beside a variant's shorter payload, are zero. A string from `toBytes` therefore never holds data that another value left in memory.

```zane
type Shape = variant { size Int; sphere Sphere; }

bytes @primitives$String = @primitives$toBytes(Shape.size(1));   // the bytes that only a `sphere` uses are zero
```

The bytes are otherwise unspecified. They follow the layout the compiler chooses for the type ([`memory.md`](memory.md) §3.4), so two builds of one program may give different bytes for one value. The one exception is a payload that the implementation chose to box, whose own bytes stand in the place of its handle. Bytes from `toBytes` therefore do not serve as a file format or a network format.

`fromBytes` checks what it reads. It stops the program ([`packages.md`](packages.md) §6.3) when `bytes` is too short for a `T` or for a list inside it, and when `bytes` holds an `@primitives$Bool`, an enum member, or a variant case that does not exist. A list's bytes after its last whole element are left out.

> **Story:** [`stories/kernels.md`](../stories/kernels.md#the-bytes-beside-a-value-are-zero) — "The bytes beside a value are zero".

---

## 5. The Results of a Run

### 5.1 A stop ends the call, and then the program

An operation that stops the program on the CPU, such as reading an index out of range ([`control-flow.md`](control-flow.md) §5.2), ends the call that performs it when it happens in a kernel. The kernel records the stop in the memory of §6.3. The results of that run are then unspecified, and so are those of every later run that receives the same record.

A package that runs kernels **MUST** read the record before it passes any result to the program, and **MUST** stop the program when the record holds a stop. So a program never computes with the results of a run that stopped.

### 5.2 Floats are approximate

Operations on integers and Booleans give the same results in a kernel as on the CPU. So do comparisons of floats and conversions from a float to an integer, unless an operand is subnormal, an infinity, or a NaN.

Every other operation that gives a float is approximate in a kernel, in the sense of [`math.md`](math.md) §2.2. The approximate operations include the arithmetic of `@operators$`, the conversions to a float, and the functions that `@math$` specifies as exact on the CPU. A GPU may:

- evaluate a chain of operations in another order that would give the same result for real numbers, and round a multiplication and an addition once instead of twice;
- replace a subnormal operand or result by zero, and ignore the sign of a zero;
- give any value for an operation that has an infinity or a NaN as an operand, or whose result on the CPU is one.

The results of one kernel may therefore differ between GPUs, and from the results the same function gives on the CPU. A program that compares them allows a difference.

> **Story:** [`stories/kernels.md`](../stories/kernels.md#floats-are-approximate-and-a-stop-waits-for-the-read) — "Floats are approximate, and a stop waits for the read".

---

## 6. The Kernel's Text

### 6.1 A package runs the text

A kernel's text is a compute shader in WGSL, the shading language of WebGPU, with the 64-bit integer type `i64` added, and the 64-bit float type `f64` where the kernel computes with `@primitives$F64`. A package passes the text to a graphics library through a foreign verb ([`ffi.md`](ffi.md) §3.1). This section specifies what the package's C code provides to the shader.

The shader requires a GPU with 64-bit integers, since every kernel has a position. A package reports a GPU that lacks them to the program.

### 6.2 The first line

The first line of the text is a comment that holds four numbers in decimal:

```text
// zane kernel stride=20 each=0 inputs=1 float64=0
```

| Number | Meaning |
|---|---|
| `stride` | The bytes from one result to the next, at least 1 |
| `each` | For `mapKernel`, the bytes from one element of the first input to the next, at least 1; for `kernel`, `0` |
| `inputs` | The number of inputs |
| `float64` | `1` when the kernel computes with 64-bit floats, otherwise `0` |

The count of a `mapKernel` run is the byte count of the first input divided by `each`.

### 6.3 The buffers

The shader's entry point is `main`. Its buffers are in group 0:

| Binding | Holds before a run | Access |
|---|---|---|
| 0 | 32-bit unsigned integers: the run's count, then the byte count of each input | read |
| 1 | The **stop record**: eight 32-bit integers, all zero until a kernel stops | read and write |
| 2 | Room for the results, all zero, of the count times `stride` bytes | read and write |
| 3 and up | One buffer per input, in order, that holds the input's bytes as `toBytes` gives them | read |

The size of each buffer is rounded up to a multiple of 4 bytes, and is at least 4 bytes. The byte counts in binding 0 are not rounded.

Each input, and the results of a run, take fewer than 2<sup>32</sup> bytes. A package **MUST** stop the program instead of starting a run whose input or results would take more.

After a run, binding 2 holds the bytes of a list of the results, which `@primitives$fromBytes(@primitives$List[R], bytes)` reads. The bytes of one run's results can be an input of a later run.

A stop makes the first number of the stop record nonzero, and leaves the other seven unspecified. A shader whose stop record already holds a stop computes nothing, so a package may start several runs with one stop record and read the record once.

### 6.4 The size of a dispatch

The shader's workgroup holds 64 invocations. A package dispatches workgroups in the first two dimensions, with a third dimension of 1, so that the invocations number at least the count and at most 2<sup>32</sup>. An invocation beyond the count computes nothing.

---

## 7. The `gpu` Package

### 7.1 An ordinary package

The `gpu` package runs kernels for `core`'s types. It is written in Zane over the intrinsics of this document, with C code of its own that drives a graphics library, and it has no standing in the language. Another package may replace it, drive another graphics library, or offer other verbs over the same intrinsics.

`Gpu` is a foreign capability ([`ffi.md`](ffi.md) §5.1) that an entry point receives as a parameter. `start` opens the GPU, and a program calls it before any other verb of the package. It aborts with the reason when the machine has no GPU that can run kernels:

```zane
Unit?String start(this Gpu) mut
String name(this Gpu)
```

### 7.2 `map` and `fill` compute a list

`map` gives one result for each element of a list, and `fill` one result for each position from 1 through a count. Each returns the results as a list, in order:

```zane
List[R] map(this Gpu, values List[T Type], make [R Type|T]) mut
List[R] map(this Gpu, values List[T Type], make [R Type|T, Int]) mut
List[R] map(this Gpu, values List[T Type], state S Type, make [R Type|T, S]) mut
List[R] map(this Gpu, values List[T Type], state S Type, make [R Type|T, Int, S]) mut

List[R] fill(this Gpu, count Int, make [R Type|Int]) mut
List[R] fill(this Gpu, count Int, state S Type, make [R Type|Int, S]) mut
```

```zane
pixels List[Color] = gpu!fill(1920 * 1080, scene, Color(i Int, scene Scene) => trace(scene, i));
ids List[Int] = gpu!map(stars, Int(star Star, i Int) => star.id + i);
```

They are the counterparts of `core`'s `map` ([`generics.md`](generics.md) §8.8) and `fill` on the CPU, and the lambda takes its parameters in the same order: the element, the position, the state. `T` and `R` are flat types, and `S` is a transferable type (§4.1). A struct passes several lists as one state.

Each call copies its arguments to the GPU, waits for the run, and copies the results back. A run that stopped stops the program there (§5.1). A `count` below 1, or an empty `values`, gives an empty list.

### 7.3 A `Buffer` stays on the GPU

A `Buffer[T]` is a reference type that holds a `T` in the GPU's memory. Several runs over the same data then copy the data once:

```zane
^Buffer[T] upload(this Gpu, value T Type) mut
T read(this Gpu, buffer Buffer[T Type]) mut
```

`map` and `fill` have overloads that take buffers and return one. `map` takes a `Buffer[List[T]]` in place of its list, and a `Buffer[S]` in place of its state. `fill` takes from one to three buffers of any transferable types, which its lambda receives after the position. A `fill` with no input has no argument that distinguishes the two forms, so `fillBuffer` is the form that returns a buffer:

```zane
^Buffer[List[R]] map(this Gpu, values Buffer[List[T Type]], state Buffer[S Type], make [R Type|T, S]) mut
^Buffer[List[R]] fill(this Gpu, count Int, a Buffer[A Type], b Buffer[B Type], make [R Type|Int, A, B]) mut
^Buffer[List[R]] fillBuffer(this Gpu, count Int, make [R Type|Int]) mut
```

```zane
near Buffer[List[Star]] = gpu!upload(stars);
masses Buffer[List[F32]] = gpu!map(near, F32(star Star) => star.mass);
shares Buffer[List[F32]] = gpu!map(masses, masses, F32(mass F32, all List[F32]) => mass / sum(all));
result List[F32] = gpu!read(shares);
```

A verb that returns a buffer may return before its run ends. `read` waits for every run started before it, and stops the program when one of them stopped (§5.1). A run that takes the results of another run starts after that run ends. An input is read-only, so a run never changes a buffer and always makes a new one.

> **Story:** [`stories/kernels.md`](../stories/kernels.md#map-and-fill-run-a-kernel-and-there-is-no-run) — "`map` and `fill` run a kernel, and there is no `run`".

---

## 8. Deferred Features

The following are intentionally not specified in this version:

- a kernel that writes the elements of its input in place, as `each` does on the CPU ([`generics.md`](generics.md) §8.8)
- a kernel that writes to positions it computes, combines its calls' results into one value, or shares memory between calls
- a list whose elements hold lists, as an input or as a result

---

## 9. Summary

| Concept | Rule |
|---|---|
| Kernel | A function value the compiler translates for a GPU; nothing marks the function, and the program may also call it on the CPU |
| `kernel` | `@primitives$String.kernel(make)` gives the text of a kernel that calls `make` with each position from 1 through the run's count, and up to four inputs |
| `mapKernel` | `@primitives$String.mapKernel(make)` gives the text of a kernel that calls `make` with each element of its first input, optionally the position, and optionally a state |
| Order | The calls of one run have no order and cannot observe each other |
| Known function | The compiler determines a kernel's function at build time: a lambda, a lambda-variable never assigned again, or a verb's parameter that receives one of these at every call |
| Refused operations | Recursion, strings, new lists, boxed members, capability-backed state, foreign verbs, `spawn`, function values not known at build time, and approximate functions of `@primitives$F64` |
| Flat type | A value type whose values hold no address: numbers, `Bool`, `Unit`, enums, and arrays, structs, and variants of flat types |
| Transferable type | A flat type, a list of a flat type, or a struct of transferable types |
| `toBytes`, `fromBytes` | Turn a value of a transferable type into bytes and back; the bytes follow the build's layout, those that hold no part of the value are zero, and they are otherwise unspecified; bytes that hold no value of the type stop the program |
| Stop in a kernel | Ends that call and is recorded; the package that runs the kernel stops the program before it passes on a result |
| Floats in a kernel | Approximate, for every operation that gives a float; operations on integers and Booleans give the CPU's results |
| Kernel's text | A WGSL compute shader with 64-bit integers, whose first line and buffers §6 specifies |
| `gpu` package | An ordinary package: `map` and `fill` over lists, and over `Buffer`s that stay on the GPU |
