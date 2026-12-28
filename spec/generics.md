# Zane Generics and Type Parameters

This document specifies Zane's type-parameter system. A type in Zane is a *templated function*: it takes parameters and is executed to produce a concrete layout. A **type definition** declares its parameters in a `[ ]` header placed after the name (`Vector[T Type]`), because a type is applied positionally (`Vector[Int]`) and that ordered header is its architecture. A **verb** — a function, method, or constructor — has no header: it *introduces* its type and number parameters inline, at their first marked occurrence in its signature (`x T Type`, `this Buffer[T Type, n @concepts$Int]`), and references them by bare name thereafter. Type arguments are written in `[ ]` type expressions; they are never written at a constructor or function call.

> **See also:** [`syntax.md`](syntax.md) §2 for the surface syntax of type expressions. [`types.md`](types.md) §5 for `type` and `alias` declarations and §3 for constructors. [`lexical.md`](lexical.md) §3 for the casing rule that distinguishes types from values. [`functions.md`](functions.md) §5 for the generic-match phase of overload resolution.

> **Story:** [`stories/generics.md`](../stories/generics.md) explains the story behind these rules — the parameter model, the type-expression/call split, the literal-wrapping cost, and the deferred features.

---

## 1. Overview

Zane treats a type as a definition that is *executed*. A type definition takes parameters and produces a concrete layout, the same way a function takes parameters and produces a value. Templating is therefore not a bolt-on feature; it falls directly out of types being executable, and out of types themselves being ordinary compile-time values.

- **`Types are templated functions`.** A parameterized *type* lists its parameters in a `[ ]` header and produces a result. Applying arguments to those parameters (`Vector[Int]`) evaluates the template into a concrete type. A library package may take a header the same way, and each argument list names an instance of it ([`packages.md`](packages.md) §2.6).
- **`Types use a header; verbs introduce inline`.** A type's parameters are applied positionally, so a type keeps its `[ ]` header — an ordered, explicit signature. A verb's parameters are always inferred and never applied positionally, so a verb has no header: it introduces each parameter inline at its first marked occurrence (`x T Type`, `Array[T Type, n @concepts$Int]`) and references it bare elsewhere.
- **`Inferring fills in a type's value`.** Every symbol has a value and a type, and a type is itself a symbol — its value is a type, its type is a kind such as `Type`. An explicit parameter (`T Type`) supplies that type-value directly; an inferred parameter (`x T Type`) leaves it blank, and the compiler reads it off the value argument (§3.1).
- **`A marked occurrence fixes a parameter; a bare one converts to it`.** An argument at a marked occurrence (`x T Type`) fixes `T` to the argument's own type, a literal's concept type included, and is never converted. An argument at a bare occurrence (`y T`) converts to the type fixed elsewhere (§5.2). A concept type fills a parameter like any other type, and an instance that stores it is ill-formed (§3.6).
- **`Parameters are concept-typed`.** A parameter is declared with a kind (a type parameter) or `name @concepts$Int` (a number parameter). A kind states what a type must provide, and a type satisfies it by providing that: every value type satisfies `Type`, every reference type `#Type`, and every type `@kinds$Either`, which require nothing more, and a value type whose home package provides `==` over two of its values, giving `@primitives$Bool` or a type that converts to it, satisfies `@kinds$Equal`, as do `@concepts$Int`, `@concepts$Float`, and `@concepts$String`, which the compiler gives `==`; `core` declares `Either` for `@kinds$Either` and `Equal` for `@kinds$Equal`; `or` and `and` combine kinds in a `kind` declaration, and every other position names one kind (§3.3). The case of a parameter's identifier follows the parameter's concept — `T` is a type, `n` is a number.
- **`A kind's requirements are bodiless declarations`.** A declared kind requires verbs and associated members by declaring them without a body, its own name standing for the satisfying type (`Unit fire(this Weapon) mut;`). A type satisfies `Weapon` when each has a match, declared in the type's home package or, for some verbs, in that of another parameter's type (§3.11, §3.12).
- **`A body is checked once, where it is written`.** A generic body is checked under the value rules for `Type`, the owner rules for `#Type`, and both for a kind that both sides may satisfy (§3.9), and against the requirements of the kinds of its parameters (§3.8). A verb's type parameter is never filled with an `&` type; a reference type's header may be (§3.10).
- **`References are bare`.** Inside a body or a nested type, a parameter is referenced by its bare name (`T`, `n`). There is no sigil: a parameter name is *introduced* once — by a type's header or by a verb's first inline occurrence carrying its concept — and the casing rule keeps type parameters and number parameters distinct.
- **`A subject may be a parameter`.** A method with the subject `this S Either` applies to a subject of any type (§3.7).
- **`A veiled value is reached through its kind`.** A value whose type is a type parameter is a **veiled value**. A generic body may hold one and apply to it what the kind of its type requires, but never reads its fields or otherwise depends on its mould (§3.8).
- **`A type's [ ] describes architecture, () constructs values`.** A type expression such as `Vector[Int]` is a compile-time description that lives in the type system. A `()` call is a runtime construction that lives in the value system. They are different mechanisms, not two syntaxes for one idea.
- **`No type arguments at calls`.** A constructor or function is always called by its bare name with `()`. Type and number parameters reach it either inferred from the value arguments (inline-introduced parameters) or passed as ordinary arguments (kind and `@concepts$Int` value parameters).
- **`Four container primitives`.** `@primitives$Array[T, n]` is `n` contiguous elements of type `T` and a value type; `@primitives$ArrayRef[T, n]` has the same layout and is a reference type. `@primitives$List[T]` and `@primitives$ListRef[T]` are their dynamically sized counterparts, a value type and a reference type; a `ListRef` of owners writes its element type `^X`, and one of references `&X`. `core` declares `Array`, `ArrayRef`, `List`, and `ListRef` over them. Each has a subscript counted from 1, a list grows and shrinks by `push`, `remove`, and `swapRemove`, and a `List` copies, compares, hashes, and sorts ranges of its elements (§8.6). A verb reads a map literal's entries into lists, its values as references where its parameter writes `&` on them, and `core`'s `Map` and `MapRef` take a map literal that way (§8.7).

---

## 2. Types as Templated Functions

### 2.1 A type definition takes parameters

A parameterized type declares its parameters in a `[ ]` header, then produces a layout. The header is the type's *signature*; the right-hand side is what it produces.

```zane
type Vector[T Type] = struct {
    x T;
    y T;
}
```

`Vector` is a template with one type parameter, `T`. It is not yet a concrete type. Applying an argument evaluates it:

```zane
Vector[Int]     // evaluates the template with T = Int
Vector[Float]   // evaluates the template with T = Float
```

Each distinct application is a distinct concrete type with a known, fixed layout.

### 2.2 Parameters may be types or numbers

A header may mix type parameters and number parameters. A type parameter is declared with a kind, such as `Type` (§3.3); a number parameter with `@concepts$Int`, the concept type an integer literal carries ([`lexical.md`](lexical.md) §7).

```zane
type Buffer[T Type, n @concepts$Int] = struct {
    data Array[T, n];
}

Buffer[Int, 64]   // T = Int, n = 64
```

`T` ranges over types; `n` ranges over compile-time integers. The argument `64` is an integer literal, so it fills an `@concepts$Int` slot the way any argument fills a slot of its own type. Inside the body, `n` may also be read as a number value — for example, to compute a length — exactly as `data Array[T, n]` uses it to fix the storage size.

### 2.3 Concrete (non-parameterized) types

A type with no parameters needs no `[ ]` header. Its `[ ]`-free name is already a complete type.

```zane
type Wrapper = struct {
    vec Vector[Int];
    arr Array[Int, 10000];
}
```

`Wrapper` is concrete: every field type is fully applied, so `Wrapper`'s layout is known. A named type is always declared with `type Name = struct { ... }` or `type Name = #struct { ... }` (see [`types.md`](types.md) §2); the `struct { ... }` and `#struct { ... }` bodies are type expressions and do not name a type on their own.

### 2.4 A type may not hold itself at a growing argument

A type definition may lead back to itself through its members, directly or through other types. Each time it does, every argument it passes back **MUST** either be one of its own parameters as written or name none of them. This is the **growing-argument rule**. A definition that passes a parameter back inside a larger argument is a compile-time error:

```zane
type Grow[T Type] = variant { leaf T; more Grow[Array[T, 2]]; }   // ILLEGAL
```

`Grow[Int]` holds a `Grow[Array[Int, 2]]`, which holds a `Grow[Array[Array[Int, 2], 2]]`, with no last type in the chain. Each value is finite, since it ends at a `leaf`. The types are not: every application is a distinct concrete type with a layout of its own (§2.1), and evaluating `Grow[Int]` never reaches a set of types it has already produced. Boxing cannot help, because boxing makes each type on a cycle finite ([`adt.md`](adt.md) §4) and here there is no end to the types.

Leading back at the same arguments, at shuffled ones, or at fixed ones produces finitely many types, so each is legal:

```zane
type Chain[T Type]        = variant { last T; more Chain[T]; }
type Swap[A Type, B Type] = variant { first A; second B; more Swap[B, A]; }
type Mixed[T Type]        = variant { last T; more Mixed[Int]; }
```

The rule follows every member: inline and boxed members, `&` fields, a distinct type's definition, and the element types of `Array`, `ArrayRef`, `List`, and `ListRef`. It also follows a cycle through other generic types, where the argument may grow on any step:

```zane
type A[T Type] = variant { last T; next B[Array[T, 2]]; }   // ILLEGAL
type B[U Type] = variant { last U; next A[U]; }
```

The error is reported at the declaration, on the member that passes the larger argument, whether or not anything applies the type. Unlike a wrong-kind argument (§3.6), such a type is wrong for every argument, so its declaration is where the mistake is.

> **Story:** [`stories/generics.md`](../stories/generics.md#a-type-may-not-hold-itself-at-a-growing-argument) — "A type may not hold itself at a growing argument".

---

## 3. The Parameter Model

### 3.1 Symbols have a value and a type

Every symbol — a variable or a parameter — has a **value** and a **type**. `x Int` declares a symbol `x` of type `Int`; its value at run time might be `Int(3)`.

A type is itself a symbol of exactly this form: a name with a value and a type. The symbol `T` has a value — a concrete type such as `Int` — and a type: a kind, here `Type` (§3.3). So `T Type` declares `T` the same way `x Int` declares `x`: a symbol named `T`, of type `Type`, whose value is a type.

That is the whole parameter model. The two parameter forms differ only in which part you supply:

```zane
Unit func (x Int)        // x : value Int(3), type Int
Unit func2(x T Type)     // x : value Int(3), type T   —  and T : value Int, type Type
Unit func3(  T Type)     //                              T : value Int, type Type
```

- `func3(T Type)` declares the type-symbol `T` directly. The caller supplies its value: `func3(Int)` gives `T` the value `Int`. This is **explicit passing**.
- `func2(x T Type)` declares a value-symbol `x` whose type is `T`, but does not give `T` a value. The caller supplies a value for `x` — `func2(Int(3))` — and the compiler reads `T`'s value off it: `Int(3)` has type `Int`, so `T` is `Int`. This is **inference**.

Inference is therefore not a separate mechanism. It is the same `T Type` binding with its value left blank, to be filled from the value argument. Whether the parameter has a leading value identifier determines which form it is: write it (`x T Type`) and `T`'s value is recovered from that value; omit it (`T Type`) and the caller gives `T`'s value directly.

§3.2 states where a parameter is introduced, and §5.2 and §5.3 state how each form reaches a call; each section applies this same idea.

A number parameter is the one asymmetry. A type can be the type of a value, so a type parameter can be recovered from a value (`x T Type`). A number cannot be the type of a value — `x n @concepts$Int` is meaningless — so a number parameter has no value to read it from, and is instead inferred *structurally*, from a nested type that carries it (`Array[T Type, n @concepts$Int]`, where `n` comes from the argument's length).

> **Story:** [`stories/generics.md`](../stories/generics.md#the-parameter-model) — "The parameter model" develops this, including why dropping the leading name is a legible edit rather than an arbitrary mode flip.

### 3.2 Where parameters are introduced

A type and a verb introduce their parameters in different places, for one concrete reason: a type is applied positionally, a verb is not. A parameterized package declares its parameters in a header as a type does, because an import applies them positionally too ([`packages.md`](packages.md) §2.6); inside the package a verb references them bare, as it references any parameter already introduced.

A **type definition** declares its parameters in a `[ ]` header placed immediately after the name. The header is the type's signature — it fixes the parameters and their order, which is exactly what a use site fills positionally (`Vector[Int]`, `Buffer[Int, 64]`).

```zane
type Vector[T Type] = struct { ... }             // header: one type parameter
type Buffer[T Type, n @concepts$Int] = struct { ... }   // header: a type then a number
```

A **verb** — a function, method, or constructor — has no header. It *introduces* each type or number parameter inline, at the parameter's first **marked** occurrence — the first place the name carries its concept (a kind or `@concepts$Int`):

```zane
Vector[T](x T Type, y T Type) { ... }             // T introduced on a value parameter
T head(arr Array[T Type, n @concepts$Int]) { ... }       // T, n introduced inside a nested type
Int size(this Buffer[T Type, n @concepts$Int]) { ... }   // T, n introduced on the subject
```

A verb has no header because it never needs one: its parameters are always inferred (§5) and never applied positionally, so there is no order to fix and nothing for a header to declare.

A parameter name is introduced by its first **marked** occurrence and referenced bare everywhere else in the signature. A bare reference may appear *before* the introduction: in `T head(arr Array[T Type, n @concepts$Int])` the return type `T` is a bare reference even though it is written first, because the introduction is the marked `T Type` in the parameter list. Within one verb signature every occurrence of a parameter name is the **same** parameter. A later marked occurrence is not a second parameter, but it takes part in inference as the introduction does: `T add(x T Type, y T Type)` reads `T` off both `x` and `y`, and the two arguments **MUST** have the same type. A bare occurrence takes the type the marked occurrences fix: `T add(x T Type, y T)` reads `T` off `x` alone and converts `y` to it (§5.2).

An introduction on a value parameter's own type carries that parameter's passing mode ([`memory.md`](memory.md) §2.9) the way a concrete type does: `x T Type` borrows, `x ^T #Type` takes an owner, and `x &T #Type` takes a reference. The marker belongs to the parameter, so a bare `T` elsewhere in the signature names the type without it. A verb that stores its argument needs the marker, since an introduction is the only place `T` is written on that parameter:

```zane
Box[T](value ^T Either) => init{value;}   // takes the owner, or copies a value, to store it
Pin[T](at &T #Type) => init{at;}          // takes a reference, to store it
```

A nested introduction carries a marker in two places: the element of a value parameter's own `@concepts$Array`, the concept type an array literal carries ([`syntax.md`](syntax.md) §2.9), and the value of a value parameter's own `@concepts$Map`, the concept type a map literal carries ([`syntax.md`](syntax.md) §2.10). Each element or value of the literal is passed on its own, so the marker there is the mode each is passed in, as the marker on a parameter's own type is that parameter's: `values @concepts$Array[^T Either, n @concepts$Int]` takes each element's owner, `values @concepts$Array[&T #Type, n @concepts$Int]` takes a reference to each (§8.4), and `values @concepts$Map[K Equal, &V #Type]` takes a reference to each value (§8.7). Every other nested introduction in a type argument carries no marker, since no other type argument is passed. An `&` or `^` on a nested introduction that fills a header parameter taking `&X` or `^X` (§3.10) is no marker but part of the type argument: in `this @primitives$ListRef[&T #Type]` the list holds references, in `this @primitives$ListRef[^T #Type]` it holds roaming owners, and in both `T` is the type of the objects.

When a value parameter's own type is a function type ([`syntax.md`](syntax.md) §2.13), its return slot and parameter slots take an introduction too, in the form a value parameter's own type uses: `T Type`, `^T Either` or `&T #Type`, each with a kind that its use allows. A slot of a function type already carries a passing mode, so the marker on an introduction there is that slot's mode. As every introduction does, the parameter belongs to the verb whose signature contains the function type. The verb is therefore generic, and each function value a call passes to it is not: the compiler reads the parameter off the function value's own type. Here `make [^T Either|Int]` introduces `T` at the return slot of `make`'s type, and a call passes a lambda that returns an owner of `T`:

```zane
ArrayRef[T, n].fill(n @concepts$Int, make [^T Either|Int]) => init{
	_value = @primitives$ArrayRef.fill(n, make);
}

jars ArrayRef[Jar, 3] = ArrayRef.fill(3, ^Jar(i Int) => Jar(i));   // T is Jar
```

These rules let a reader and the compiler read a bare `T` unambiguously. In a **type**, a name in the enclosing header is a parameter. In a **verb**, a name introduced (marked with its concept) anywhere in the signature is a parameter for that whole signature. A name that is never introduced is a concrete type.

> **Story:** [`stories/generics.md`](../stories/generics.md#a-type-parameters-introduction-carries-the-passing-mode-t-type-and-t-type) — "A type parameter's introduction carries the passing mode: `^T Type` and `&T Type`".
> **Story:** [`stories/memory.md`](../stories/memory.md#an-arrayref-constructor-names-the-mode-of-its-elements) — "An `ArrayRef` constructor names the mode of its elements".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-function-types-slot-may-introduce-a-type-parameter) — "A function type's slot may introduce a type parameter".

### 3.3 A type parameter's concept is a kind

A **kind** states what a type must provide to fill a type parameter, and a type **satisfies** a kind when it provides that (§3.12). A type parameter's concept is a kind, and the parameter ranges over the types that satisfy it. The compiler provides four kinds. Two are base kinds, one for each side of the value/reference axis ([`types.md`](types.md) §2.1): `Type`, a reserved word ([`lexical.md`](lexical.md) §4.4), and `#Type`, which carries the `#` that marks a reference mould. The other two are intrinsics of the `@kinds$` namespace ([`syntax.md`](syntax.md) §2.7): one spans both sides, and the other requires equality:

- **`Type`** is satisfied by every value type and every concept type ([`syntax.md`](syntax.md) §2.8), and requires nothing more.
- **`#Type`** is satisfied by every reference type, and requires nothing more.
- **`@kinds$Either`** is satisfied by every type that satisfies `Type` or `#Type`, and requires nothing more.
- **`@kinds$Equal`** is satisfied by every type with a home package that satisfies `Type` and provides `==`. It carries one requirement, an operator `==` over two values of the type, and its home package matches it with a `==` that takes two values of the type and gives `@primitives$Bool` or a type with an implicit constructor to `@primitives$Bool` ([`types.md`](types.md) §4.1), as `core`'s `Bool ==(left Int, right Int)` gives `core`'s `Bool`. In a body over an `@kinds$Equal` parameter, `a == b` gives `@primitives$Bool`, through that constructor where the match gives another type. `a ~= b` applies the compiler's `~` on `@primitives$Bool` to that result and gives `@primitives$Bool` too, as every derived operator over an `@primitives$Bool` result does ([`operators.md`](operators.md) §2.2, §2.3). The compiler provides `==` over two literals of one concept type ([`operators.md`](operators.md) §2.7), so `@concepts$Int`, `@concepts$Float`, and `@concepts$String` satisfy `@kinds$Equal` as well, and no other concept type does.

`core` declares `kind Either = @kinds$Either;` and `kind Equal = @kinds$Equal;`. Neither declaration adds a requirement, so each name is interchangeable with its intrinsic, and a program that imports `core` writes `T Either` and `K Equal`, as the examples of this document write them.

No type satisfies both `Type` and `#Type`. No kind's name carries `#` but `#Type`'s: `Type` and `#Type` are the value form and the reference form of one base kind, the way `struct` and `#struct` are of one mould. A declared kind's name never carries `#`: whether a declared kind is within `Type`, within `#Type`, or neither follows from its right-hand side alone. A program names a new kind with a `kind` declaration ([`syntax.md`](syntax.md) §1.6), whose right-hand side combines kinds with `and` and `or`, and gives a declared kind requirements of its own (§3.11):

```zane
kind Ranked = Leveled and Equal;     // Leveled of §3.8 and core's Equal

Unit hold(value ^T Either) { ... }    // T is a value type or a reference type
Unit keep(value ^T #Type) { ... }     // T is a reference type
T echo(x T Type) => x;                // T is a value type

kind Weapon = #Type;                  // within #Type by its right-hand side
kind #Shield = #Type;                 // ILLEGAL: no declared name carries #
```

A type satisfies `A or B` when it satisfies `A` or `B`, and `A and B` when it satisfies both, with the grouping [`operators.md`](operators.md) §3 gives the two words. A kind expression that no type can satisfy, such as `Type and #Type`, is a compile-time error where it is written. A kind is **within** `Type` when only value types and concept types can satisfy it, and within `#Type` when only reference types can. A declared kind with no requirements of its own is interchangeable with its kind expression, as an alias is with its type ([`types.md`](types.md) §5.2). A kind expression is written only on the right-hand side of a `kind` declaration. Every other position that takes a kind, such as an introduction or a header entry, names one kind, so `value T Type or #Type` is a compile-time error and `value T Either` is its spelling. An intrinsic depends on no package ([`control-flow.md`](control-flow.md) §4.1), so its signature writes `Type` and `#Type`, which belong to no package, and `@kinds$Either` and `@kinds$Equal`, never `core`'s names for them, as the readers of a map literal do (§8.7).

A kind is not a concept type. A concept type is the type of a source literal or of another source construct ([`syntax.md`](syntax.md) §2.8), and a kind is the type of a type: its values are types, and it **MUST NOT** be used as storage ([`syntax.md`](syntax.md) §2.11). A kind satisfies no kind, so a type passed to a verb is an argument only to an explicit parameter whose concept is a kind (§5.3), and a type passed at an inferred parameter is a wrong-kind argument. A type argument in a `[ ]` type expression, as in `Vector[Int]`, fills a header parameter and is unaffected (§4.1):

```zane
Unit show(x T Type) { ... }
show(Int);                           // ILLEGAL: Int is a type, not a value of one
```

`@concepts$Int` is the concept of a compile-time integer, and is the same concept type an integer literal carries. It is the concept of a number parameter, and it is not a kind. A value of a kind is a type, and a value of concept type `@concepts$Int` is a compile-time integer, whether it arrives as a number argument in a type expression or as an integer literal passed to a verb, because `@concepts$Int` is a leaf concept type ([`syntax.md`](syntax.md) §2.8). Both are available at compile time and may be used in the positions their concept type allows: a type in a type position, an `@concepts$Int` value in a number position.

A type's `[ ]` header holds only kinds and `@concepts$Int`, and a parameterized package's header holds the same ([`packages.md`](packages.md) §2.6). A header parameter's value is substituted into the body it parameterizes, so every such parameter ends in a slot of a compiler-provided type — `@primitives$Array[T, n]` takes a type and an integer (§8.1) — and its concept is the concept of the argument that slot accepts: a type, or an integer. A header entry of any other concept is a compile-time error. A new concept of header parameter comes into being only with a compiler-provided type whose slot accepts it. A verb may still declare a value parameter of another concept type, such as `@concepts$Float` (§5.4) or `@concepts$Block[T]`, to accept a literal or a block argument.

> **Story:** [`stories/generics.md`](../stories/generics.md#splitting-integer-and-float-literals) — "Splitting integer and float literals".
> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-split-type-parameters-into-value-and-reference) — "Kinds split type parameters into value and reference".
> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-gain-requirements-and-a-generic-body-is-checked-once-against-them) — "Kinds gain requirements, and a generic body is checked once against them".
> **Story:** [`stories/generics.md`](../stories/generics.md#only-a-kind-declaration-combines-kinds-and-either-becomes-a-provided-kind) — "Only a `kind` declaration combines kinds, and `Either` becomes a provided kind".
> **Story:** [`stories/generics.md`](../stories/generics.md#the-compiler-provides-equal) — "The compiler provides `Equal`".
> **Story:** [`stories/generics.md`](../stories/generics.md#no-kind-but-type-carries--and-a-kinds-side-stays-on-its-right-hand-side) — "No kind but `#Type` carries `#`, and a kind's side stays on its right-hand side".
> **Story:** [`stories/generics.md`](../stories/generics.md#either-and-equal-move-into-kinds-and-type-becomes-a-reserved-word) — "`Either` and `Equal` move into `@kinds$`, and `Type` becomes a reserved word".
> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-stop-being-concept-types-and-a-type-argument-needs-a-kind-parameter) — "Kinds stop being concept types, and a type argument needs a kind parameter".

### 3.4 References are bare; casing separates types from numbers

A parameter is referenced by its bare name. The casing rule (see [`lexical.md`](lexical.md) §3) separates the two concepts: an uppercase name is a type, a lowercase name is a number. Within one declaration, two occurrences of `T` are the same parameter, and two different names (`T` and `U`) are independent.

```zane
type Pair[T Type, U Type] = struct {
    first T;
    second U;
}
```

`first` and `second` are independent; a use site may apply different types to each (`Pair[Int, Float]`).

### 3.5 Number parameters resolve to values in body positions

A number parameter referenced in a body position (not a type position) resolves to its number value. This is how a method on a parameterized type can read a size as an ordinary number.

```zane
Int size(this Buffer[T Type, n @concepts$Int]) {
    return n;
}
```

Here `n` in the return position is the number the use site supplied for that parameter. The subject type `Buffer[T Type, n @concepts$Int]` introduces `T` and `n` inline; the return position references `n`. The `Array[T, n]` layout inside `Buffer` uses the same `n` to fix the storage size.

> **See also:** [`effects.md`](effects.md) §2 — a number parameter read in a body position is a read-only value-like binding.

### 3.6 A wrong-kind type argument is reported where the concrete type enters

A type argument **MUST** satisfy the kind of its parameter (§3.3, §3.12), and an `&X` or `^X` that fills a parameter of a reference type's header does so when `X` satisfies it (§3.10); one that does not is a **wrong-kind** argument. A slot that takes only one side of the value/reference axis names that side through the kind of the parameter that reaches it, and the compiler checks every declaration against those kinds:

- A value mould holds only value types ([`memory.md`](memory.md) §2.10), so a parameter of a value mould that reaches one of its fields **MUST** have a kind within `Type`. A `List` is a value type, so its parameter is `T Type` (§8.3).
- An `&T` takes only a reference type ([`memory.md`](memory.md) §2.4), so the parameter under an `&` **MUST** have a kind within `#Type`.
- A `^` marks an owner, and only a reference type has one ([`memory.md`](memory.md) §2.9), so the parameter under a `^` **MUST NOT** have a kind within `Type`. A kind that both sides may satisfy, such as `Either`, is legal there: `^T` takes an owner when `T` is a reference type, and is a borrow when `T` is a value type.
- A parameter passed on to another parameter **MUST** satisfy the kind of the other (§3.12). An associated alias reached through a parameter is passed on the same way, and is of whatever kind its requirement names (§3.11): under `alias AppKind.Params = Type;`, `List[App.Params]` is legal.

Each of these is a compile-time error at the declaration that writes it, whether or not anything applies the type. A `^` over a parameter of a kind within `Type` marks no owner for any type that can fill the parameter, and each of the other declarations is wrong for some type that can. A reference mould holds either kind of type:

```zane
type Box[T Either] = #struct {
    value T;
}
Box[T](value ^T Either) => init{value;}

a Box(MainCharacter());  // legal: a reference type may hold a reference type
b Box(Int(3));           // legal: and a value type

type Loose[T Either] = struct { first T; }   // ILLEGAL: a value mould's field takes only Type
Unit aim(at &T Either) { ... }               // ILLEGAL: an & takes only #Type
Unit keep(value ^T Type) { ... }             // ILLEGAL: a ^ takes no kind within Type
```

A concept type ([`syntax.md`](syntax.md) §2.8) is in `Type`, so it fills a type parameter like any other value type. A concept type is never storage, so an instance in which one reaches the type of a local, a field, a return type, an abort type, or an element of a storage type is ill-formed. A concept type may reach a parameter's type, the element type of a `@concepts$Array`, and the key or value type of a `@concepts$Map`:

```zane
Int total(values @concepts$Array[Int, n @concepts$Int]) { ... }
Int sum(values @concepts$Array[T Type, n @concepts$Int]) => total(values);

s Int = sum([1, 2, 3]);  // legal: T is @concepts$Int, and each element converts at total
v Box(3);                // error at 3: T is @concepts$Int, and Box stores T in a field
```

The compiler reports a wrong-kind argument, a type that lacks a match for a requirement among them, and a concept type that reaches storage at the **origin** of the type: the first position, following the type down from where the program writes it into the parameters it fills, at which it is a concrete type rather than a parameter. An explicit type argument is its own origin. An inferred one originates at the value argument it is read from. A parameter that only forwards a type to another parameter is never the origin, so the compiler never reports a caller's mistake at a generic verb that passes `T` on. The diagnostic **MUST** identify the path from the origin to the slot that rejects the type, since the reported line alone does not show why the type was wrong, and for a missing match it **MUST** name the requirement.

```zane
type Pair[T Type] = struct {
    first T;
}
Pair[T](first T Type) => init{first;}
Pair[T] wrap(x T Type) => Pair(x);

alias Crew = Pair[MainCharacter];  // error at MainCharacter: the explicit argument is the origin
q Pair(MainCharacter());           // error at MainCharacter(): the inferred T originates there
r wrap(MainCharacter());           // error at MainCharacter(), not inside wrap
```

> **Story:** [`stories/generics.md`](../stories/generics.md#a-wrong-kind-type-argument-is-reported-at-its-origin) — "A wrong-kind type argument is reported at its origin".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-concept-type-fills-a-type-parameter-and-only-a-bare-t-converts) — "A concept type fills a type parameter, and only a bare `T` converts".
> **Story:** [`stories/generics.md`](../stories/generics.md#no--stands-over-a-type-parameter-of-a-kind-within-type) — "No `^` stands over a type parameter of a kind within `Type`".

### 3.7 A method's subject may be a type parameter

A method may introduce a type parameter as its subject's whole type. `this S Either` makes the method apply to a subject of every type, and `this S Type` to a subject of every value type, with `S` the subject's type at each call:

```zane
Unit work(this S Either, step [Bool|this S] mut) mut {
    this!@controlflow$work(step);
    return Unit();
}

machine!work(Bool(this Machine) mut { ... });   // S is Machine
```

The introduction carries no passing marker, because the subject takes none ([`syntax.md`](syntax.md) §3.2): `this S Either` is a borrow of the caller's value or owner, mutable when the method is `mut` ([`functions.md`](functions.md) §2.4). §3.6 applies to `S` as to any inferred parameter, with the subject expression as its origin.

The subject is a veiled value (§3.8), so the body applies to it only what the kind of `S` requires, and otherwise passes it on: to a function value whose type names `S`, to an intrinsic generic over its subject ([`control-flow.md`](control-flow.md) §4.1), or to another verb generic over a kind that `S` satisfies. `Either` requires nothing, so under it passing the subject on is all the body does. Such a method has no declaring subject type, so method lookup reaches it through the spelling the file has for its package ([`functions.md`](functions.md) §6.1).

> **Story:** [`stories/generics.md`](../stories/generics.md#a-methods-subject-may-be-a-type-parameter) — "A method's subject may be a type parameter".

### 3.8 A generic body reaches a veiled value only through the requirements of the kind of its type

A **veiled value** is a value whose type is a type parameter, a parameterized package's own included ([`packages.md`](packages.md) §2.6): `x` in `Float read(x T Type)`, a value of type `App` inside `package bridge[App AppKind]`, the subject of `this S Either` (§3.7), a local of type `T`, or the result of a call or field read that yields a `T`. A generic body may use a veiled value in two ways:

1. **Hold it.** The body may bind it, store it in a slot of type `T`, return it, and pass it on to a verb whose parameter it satisfies (§3.12), as the memory rules of each side its kind admits allow (§3.9). A concept type that fills `T` is never storage, so for such an instance only passing it on is legal (§3.6).
2. **Apply the requirements of the kind of `T`.** The body may apply every requirement of the kind of `T` (§3.11): call a required method with it as the subject (`x:level()`, `x!reset()`), call a required function on it, and apply a required operator (`x + y`, `x == y`). Through `T` it may construct a value with a required constructor (`T(...)`, `T.name(...)`), read a required associated constant, call a required associated function, and name a required associated alias. A derived operator ([`operators.md`](operators.md) §2.3) is available when the kind of `T` requires every operator its desugaring applies to a veiled value: `a > b` needs `<`, `a ~= b` needs `==`, and `a - b` needs both `+` and unary `~`. An operator the desugaring applies to a result of a concrete type, such as the `~` of `a <= b` applied to the `Bool` that `<` returns, resolves as it does anywhere. The `~` of `a ~= b` over an `Equal` parameter applies to an `@primitives$Bool`, and is `@operators$not` ([`operators.md`](operators.md) §2.3).

Every other use of a veiled value is a compile-time error, reported where the body writes it, whether or not any call instantiates the body:

- reading or writing a field (`x.value`);
- reading an enum map property ([`adt.md`](adt.md) §6), `x.colorName`;
- a `match` on the value ([`adt.md`](adt.md) §5);
- calling the value as a function value, `x(1)`;
- a subscript, which no kind requires (§3.11), and any verb, constructor, or associated member that the kind of `T` does not require, such as `x:level()` under `x T Type`.

A variant case is an associated function ([`types.md`](types.md) §3.4), so a kind that requires it lets a body call `T.done(Unit())`. An enum member is built-in syntax rather than an associated member ([`adt.md`](adt.md) §2), so no kind requires one and a body never writes `T.red`. An associated alias reached through `T` names a type the body cannot see, and is of whatever kind its requirement names: under `alias Shooter.Rifle = Weapon;`, `T.Rifle` is a type parameter of kind `Weapon`, veiled in turn, and under `alias Shooter.Ammo = Int;`, `T.Ammo` is `Int`.

```zane
type Knob = struct { value Float; }
Float level(this Knob) => this.value;

kind Leveled = Type;
Float level(this Leveled);

Float read(x T Leveled) => x:level();   // legal: Leveled requires level
Float skim(x T Type) => x:level();      // error: Type requires nothing
Float peek(x T Leveled) => x.value;     // error: a field of a veiled value
```

The errors on `skim` and `peek` hold even when every caller passes a `Knob`: the rule judges a body by the kinds of its parameters, never by the types that fill them. A body that needs a field's value requires a method that the type's package declares, such as `level` above. Field visibility stays the type package's decision ([`types.md`](types.md) §2.3), and every mould can meet the body's demands, because every mould can declare verbs: methods and functions ([`functions.md`](functions.md) §6.3), operators ([`operators.md`](operators.md) §2.2), and constructors ([`types.md`](types.md) §3.1).

The rule covers only values whose whole type is a type parameter. A generic body sees its type's own structure, so it keeps full access to that structure:

- In a method of `Box[T]`, `this.value` reads a field of `Box`. The field's type is `T`, so the result is a veiled value: `this.value:weight()` is legal when the kind of `T` requires `weight`, and `this.value.weight` is an error.
- A value of type `Pair[T]` or `List[T]` is not veiled; `p.first` and `list[i]` are legal, and only what they yield falls under the rule.
- A parameter of function type, such as `make` in `ArrayRef.fill(n @concepts$Int, make [^T Either|Int])` (§3.2), is not veiled, so `make(i)` is an ordinary call of a function value.
- A number parameter resolves to a number value in body positions (§3.5) and is not veiled.

Each use of a veiled value is checked and resolved this way:

| Use | Legal in the body when | What runs at an instance |
|---|---|---|
| Required method, function, or operator, `x:level()`, `x + y` | the kind of `T` requires it (§3.11) | the match for the type that fills `T` (§3.12) |
| Required constructor of another type, `String(x)` | the kind of `T` requires it | the match for the type that fills `T` |
| Constructor or associated member through `T`, `T(...)`, `T.limit`, `T.Rifle` | the kind of `T` requires it | the type's matching constructor or member |
| Any other verb, `clamp(x)`, `util$clamp(x)` | the generic body's own package or file reaches it ([`packages.md`](packages.md) §3.6), and `T` satisfies the kind of each parameter it fills | that verb |

The compiler checks the body once, where it is written: a use that the kinds of the body's parameters do not require is an error there, whether or not any call instantiates the body. A type that fills `T` satisfies the kind of `T` (§3.6), so every required use has a match, and an instance never fails for a verb or member the body uses. Inside the body a use resolves against requirements, never against the type's own declarations: a verb the type declares beyond its matches is not reached through `T`, and a verb generic over the kind of `T` runs the same body for every type, even for a type that declares a verb of the same name.

A kind's requirements are therefore the whole interface between a generic body and its type arguments, and a generic function value's representation (§9) needs one entry per requirement and never a type argument's field layout.

> **Story:** [`stories/generics.md`](../stories/generics.md#only-verbs-reach-a-veiled-value) — "Only verbs reach a veiled value".
> **Story:** [`stories/types.md`](../stories/types.md#a-type-carries-associated-constants-functions-and-aliases) — "A type carries associated constants, functions, and aliases".
> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-gain-requirements-and-a-generic-body-is-checked-once-against-them) — "Kinds gain requirements, and a generic body is checked once against them".

### 3.9 The compiler checks a generic body once for each side of the value/reference axis

A value type and a reference type obey different memory rules ([`memory.md`](memory.md) §2.3, §2.9), and the kind of a type parameter (§3.3) determines which rules a body obeys when it uses the parameter. The compiler checks a generic body once for each side of the value/reference axis on which the kind of a parameter holds a type, at the declaration, whether or not any call instantiates it:

- **Under `Type`**, a veiled value obeys the value rules. A bare `x T` is a borrow, and so is a `^T` parameter, which only a kind that both sides may satisfy allows (§3.6). Storing, binding, or returning through either one copies the value.
- **Under `#Type`**, a veiled value obeys the owner rules. A bare `x T` is a borrow that is never stored, returned, or moved; a `^T` parameter is taken and moved at most once; and nothing moves out of a field of a borrow.
- **Under a kind that both sides may satisfy**, such as `Either`, both checks apply, and the body is legal only if it is legal under each.

```zane
type Box[T Either] = #struct {
    value T;
}
Box[T](value ^T Either) => init{value;}

Box[T] wrap(value ^T Either) => Box(value);   // legal: takes an owner, or copies a value
Box[T] grab(value T Either) => Box(value);    // ILLEGAL under #Type: passes a borrow on as a take
Box[T] copy(value T Type) => Box(value);      // legal: a value is copied in
T peek(this Box[T Type]) => this.value;       // legal: returns a copy
T pull(this Box[T Either]) => this.value;     // ILLEGAL under #Type: moves out of a borrow
```

A body that needs both sides and different code on each declares two overloads, one with a parameter of a kind within `Type` and one with a parameter of a kind within `#Type` ([`functions.md`](functions.md) §4.1). Every type falls on exactly one side, so at most one of the two is viable at a call.

The compiler judges the body by every type that satisfies a kind, never by the types a program happens to pass, so a body that is legal for each of them stays legal for a type added later. A check under `Type` treats a concept type as any other value type; whether one may reach storage is decided per instance, at its origin (§3.6).

> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-split-type-parameters-into-value-and-reference) — "Kinds split type parameters into value and reference".

### 3.10 A verb never binds a type parameter to a `^` or `&` type

A verb's type parameter is always filled with the type of an object, never with a `^` or `&` type. Inference reads the object an argument names, not the way the caller holds it: a settled `Player`, a roaming `Player`, and an `&Player` passed at `x T #Type` all fill `T` with `Player`. The compiler then accepts or refuses the argument by the parameter's passing mode, as for a concrete type ([`memory.md`](memory.md) §2.9): a bare `T` borrows any of the three, a `^T` takes only a roaming owner or a temporary, and an `&T` takes only a settled place or an existing reference. A `T` in a verb's body therefore always names the object's type, and `T()` constructs one when the kind of `T` requires that constructor (§3.11).

A verb that works on references declares an `&T` parameter, whose `T` has a kind within `#Type` (§3.6). An explicit type parameter may be written `^T #Type` or `&T #Type` too: its argument is written `ListRef(^Enemy)` or `ListRef(&Enemy)`, and `T` is `Enemy` in both. A verb may overload explicit `T`, `^T`, and `&T` parameters against one another, overloads on passing mode that the compiler resolves from the call alone ([`functions.md`](functions.md) §4.1). The control-flow intrinsic `@controlflow$run` overloads a bare `T` against an `&T`, so a block can receive a reference ([`control-flow.md`](control-flow.md) §4.1).

A type's header is different: a type has no behaviour of its own ([`types.md`](types.md) §2.4), so nothing in it reads `T` as an object. A parameter of a reference type's header may be filled with `&X`, for `X` a reference type that satisfies the kind of the parameter, and the type then holds references where it would hold owners: `ListRef[&Enemy]` holds a reference to each enemy (§8.5). It may also be filled with `^X` under the same condition, which marks the objects as roaming owners: `ListRef[^Enemy]` holds an owner of each enemy. The compiler checks the kind of the parameter against `X`, the type of the objects, since an `&` or `^` type declares nothing and so matches no requirement (§3.12). A kind with requirements therefore takes both marks as `#Type` and `Either` do, here with the `Weapon`, `Bow`, and `Vase` of §3.12:

```zane
type Armory[T Weapon] = #struct {
    racks ListRef[T];
}

alias Kept = Armory[^Bow];    // legal: Bow satisfies Weapon, and the list holds owners
alias Lent = Armory[&Bow];    // legal: the list holds references
alias Bare = Armory[Bow];     // error at Bow: the ListRef primitive takes no bare reference type
alias Odd = Armory[&Vase];    // error at Vase: Vase declares no fire
```

The type checks neither mark itself. It passes its argument on, and the storage that receives it checks it: a container primitive's element parameter (§8.4, §8.5), or a field, which never takes a `^` type, since no field is declared roaming ([`memory.md`](memory.md) §2.8.1). So `core`'s `ListRef[T Either]` accepts `Enemy` in its header, and its `@primitives$ListRef[T]` field rejects it. A parameter on which the type's body itself writes `&`, such as `at` in `type Pin[T #Type] = #struct { at &T; }`, takes neither an `&` type nor a `^` type: an `&` of an `&` is no type, and a type never carries `^` and `&` together ([`syntax.md`](syntax.md) §2.3). `Pin[&Bow]` and `Pin[^Bow]` are each a wrong-kind argument, which the compiler reports at the argument. A value type holds no reference ([`memory.md`](memory.md) §2.10), and no parameter of a package's header is filled with a `^` or `&` type either.

A verb reaches a type that holds references or roaming owners through a nested type that writes the `&` or the `^`. `ListRef[T Type]`, `ListRef[^T #Type]`, and `ListRef[&T #Type]` are different parameter types, so a verb may declare one overload for each ([`functions.md`](functions.md) §4.3), and a verb's `T` stays an object type in all three. A type that may hold references gives each mode a constructor of its own, a named constructor for the references:

```zane
Box[&T].ref(value &T #Type) => init{value;}    // builds a Box[&T]
&T look(box &Box[&T #Type]) => box.value;      // copies the stored reference

hero Player();
seen Box.ref(hero);      // a Box[&Player]
kept Box(Player());      // a Box[Player]; the unnamed constructor never builds a Box[&Player]
```

> **Story:** [`stories/generics.md`](../stories/generics.md#a-verb-never-binds-a-type-parameter-to-an--type) — "A verb never binds a type parameter to an `&` type".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-list-of-owners-writes--on-its-element-type) — "A list of owners writes `^` on its element type".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-headers--or--argument-is-checked-by-its-objects-type) — "A header's `&` or `^` argument is checked by its object's type".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-type-that-writes--on-its-parameter-takes-no-marked-argument) — "A type that writes `&` on its parameter takes no marked argument".

### 3.11 A kind's requirements are declarations without a body

A declared kind `K` may carry **requirements**: package-scope declarations in the home package of `K` that write `K` where a type would stand, and end with `;` where a body or a value would follow. A requirement takes any form a type's own verbs and associated members take ([`functions.md`](functions.md) §2, [`types.md`](types.md) §3.4):

```zane
kind Weapon = #Type;
Unit fire(this Weapon) mut;                   // a method

kind Shooter = #Type;
Shooter();                                    // a constructor
Shooter.name String;                          // an associated constant
Int Shooter.maxAmmo();                        // an associated function
alias Shooter.Rifle = Weapon;                 // an associated alias of a type that satisfies Weapon
alias Shooter.Ammo = Int;                     // an associated alias of exactly Int
Unit shoot(this Shooter) mut;                 // a method
Unit reload(this Shooter, ammo Shooter.Ammo) mut;

kind Same = Type;
Bool ==(left Same, right Same);               // an operator

kind Printable = Type;
String(value Printable);                      // a constructor of another type
```

A requirement declares no verb of its own, so the rules on where an operator, a constructor, or an associated function is declared ([`operators.md`](operators.md) §2.2, [`types.md`](types.md) §3.11) govern its matches and not the requirement.

A subscript has no requirement form: its result is the place its body projects ([`functions.md`](functions.md) §2.9), and a requirement has no body.

Inside a requirement of `K`, `K` stands for one type, the type that satisfies `K`, at every occurrence: `left Same` and `right Same` are the same type. A requirement names no other kind as a type, so `Unit hit(this Shooter, target Target);`, with `Target` a kind, is a compile-time error. A requirement may introduce type and number parameters as any verb does (§3.2), and one that does demands a verb generic over them: `Unit hit(this Shooter, target T Target);` demands a `hit` that accepts every type that satisfies `Target`, and `FromInt(value @concepts$Int);` (§5.3) demands a constructor from every integer literal. A requirement that takes one type, which the satisfying type chooses, reaches it through an associated alias, where another kind stands for one type that satisfies it: `alias Shooter.Target = Target;` followed by `Unit hit(this Shooter, target Shooter.Target);`. Any other right-hand side is a type expression that names no kind, and the satisfying type's alias **MUST** name exactly that type.

A declaration with a body never writes a kind's name in place of a type. A verb generic over a kind introduces a parameter of it, `Unit volley(this T Shooter) mut { ... }` (§3.2), and is an ordinary generic verb, not a requirement. A requirement of `K` is reached only through a type parameter of kind `K` (§3.8); method lookup and overload resolution on a concrete type never find it.

`Type`, `#Type`, and `@kinds$Either` carry no requirements, and `@kinds$Equal` carries the one §3.3 gives. A kind declared with `A and B` carries the requirements of `A` and of `B` along with its own, and the name of `A` in a requirement of `A` then stands for the same type as `K` does in a requirement of `K`. A kind declared with `A or B` carries its own and every requirement that `A` and `B` both carry, since a type that satisfies either one provides it. `K` does not carry a requirement that only one of the two carries, since a type that satisfies one of the two need not provide what the other requires. The compiler treats a requirement of `A` and one of `B` as one requirement when replacing `A` and `B` by `K` makes the two declarations equal apart from parameter names: the same form and name, and the same types throughout, among them an alias's right-hand side, a constant's type, and a verb's parameter types, passing modes, `mut`, and return type. Two kinds in them match when they are interchangeable (§3.3), whatever the order of the operands of an `and` or an `or`. The replacement reaches `A` and `B` only where each stands for the satisfying type, never where it is the kind of an introduced parameter, so `Unit f(this A, x T A);` and `Unit f(this B, x T B);` stay two requirements, since a type that satisfies `A` need not accept every `B`. A requirement that writes an associated alias of `A` or `B`, such as `A.Item get(this A);`, is carried only when `K` carries the requirement of that alias too, so `K` carries no `get` when `A.Item` is exactly `Int` and `B.Item` exactly `String`. Each of `A` and `B` carries in turn what its own `and` operands carry, so the rule reaches through `and` at any depth: with `kind A = Polished and Type;` and `kind B = Polished and Type;`, `kind K = A or B;` carries every requirement of `Polished`, and a body may call `x:burnish()` on `x T K` when `Polished` requires `Unit burnish(this Polished);`. Two requirements of `K`, carried or declared by `K` itself, are one requirement when replacing each kind's name by `K` makes them equal, so a kind may restate a requirement it carries, and `kind K = (A or B) and Polished;` carries `burnish` once. Any other two requirements of one kind with one name follow the overload rules of any two verbs ([`functions.md`](functions.md) §4).

> **Story:** [`stories/generics.md`](../stories/generics.md#an-or-kind-keeps-the-requirements-both-sides-carry) — "An `or` kind keeps the requirements both sides carry".

### 3.12 A type satisfies a kind by declaring a match for each requirement

A type satisfies `Type` when it is a value type or a concept type, `#Type` when it is a reference type, `@kinds$Either` when it satisfies either, and `@kinds$Equal` when it satisfies `Type` and its home package declares the match §3.3 gives, or when it is one of the three concept types §3.3 gives `@kinds$Equal`. It satisfies `A and B` when it satisfies both, and `A or B` when it satisfies either. It satisfies a declared kind `K` when it satisfies the kind expression of `K` and each requirement of `K`, with `K` replaced by the type, has a **match**:

- A verb requirement, a method, function, operator, or constructor, is matched by a verb of the same name and signature, apart from parameter names. A generic verb matches when it does so with its own parameters inferred from the type, each satisfying the kind of that parameter. A requirement that introduces a parameter is matched only by a verb that introduces one at the same position, of the same concept as the requirement's parameter there, apart from its name, so `Unit hit(this Bow, target U Target)` matches `Unit hit(this Shooter, target T Target);`.
- An associated constant or associated function requirement is matched by the type's associated member of the same name and of the same type or signature. A variant case is such a member ([`types.md`](types.md) §3.4); an enum member is not one.
- An associated alias requirement is matched by the type's associated alias of the same name, naming a type that satisfies the requirement's right-hand side when that names a kind, or naming exactly the type written there.

A type that has no home package, a type the compiler provides ([`types.md`](types.md) §2.1) or a concept type ([`syntax.md`](syntax.md) §2.8), satisfies a kind that carries no requirement as any type does, and no kind that carries one but `@kinds$Equal` and a declared kind interchangeable with it, such as `core`'s `Equal` (§3.3), which `@concepts$Int`, `@concepts$Float`, and `@concepts$String` satisfy through the `==` the compiler provides (§3.3). The compiler's own verbs on such a type are no matches, and no package may declare one. A program reaches a compiler-provided type through a kind with requirements only by declaring a type around it, as `core` declares `Int` over `@primitives$I64` ([`types.md`](types.md) §2.6). A bare literal fixes a parameter to its concept type (§5.4), so a literal passed to a parameter of a kind that carries a requirement, `@kinds$Equal` and every declared kind interchangeable with it aside, is a wrong-kind argument, which the compiler reports at the literal: `x T Ordered` called with `0` is one, and the call writes `Int(0)`.

A match is declared where a call finds it:

- A match for a constructor, an associated function, or an operator lives in a home package that a call to it searches ([`types.md`](types.md) §3.11, [`operators.md`](operators.md) §2.2): that of the type the constructor or function belongs to, or that of a parameter's type. The parameter types are those the requirement writes.
- A match for any other requirement, a method, a function, an associated constant, or an associated alias, lives in the home package of the type that satisfies `K`.

```zane
package json;

type Json = variant { null Unit; text String; }

kind FromJson = Type;
FromJson(value Json);

String(value Json) { ... }                    // `String` satisfies FromJson
Bool(value Json) { ... }                      // `Bool` satisfies FromJson

T decode(this Json, T FromJson) => T(this);
```

`value:decode(String)` is legal, although `core`, the home package of `String`, declares nothing for `Json`. A package that declares `Point` satisfies `FromJson` for it by declaring `Point(value Json)`. No third package can declare either match.

When several verbs match one requirement, the match is the one overload resolution selects for arguments of the requirement's parameter types ([`functions.md`](functions.md) §5). If it finds them ambiguous, the type argument is an error.

No declaration states that a type satisfies a kind. The compiler checks it wherever a type argument fills a parameter of kind `K` (§3.6). The type and the requirement together name every package that can declare a match, so whether a type satisfies a kind is the same in every program, and no import changes it. A program adapts a type from another package to a kind it does not satisfy by declaring a type of its own around it.

```zane
kind Weapon = #Type;
Unit fire(this Weapon) mut;

type Bow = #struct { _arrows Int; }
Unit fire(this Bow) mut { this._arrows = this._arrows - Int(1); }   // Bow satisfies Weapon

type Vase = #struct { _height Float; }                               // Vase does not

Unit volley(this T Weapon) mut {
    this!fire();
    this!fire();
}
```

`bow!volley()` on a `Bow` is legal, and `vase!volley()` on a `Vase` is a wrong-kind argument, reported at `vase` with the missing `fire` named (§3.6).

Inside a generic body a type parameter satisfies another kind by the same rule, with the requirements of the kind of the parameter in place of the declarations of any package. A parameter `T Shooter` therefore satisfies `#Type`, and satisfies a kind `Aimer` when the requirements of `Shooter`, with `T` for `Shooter`, match each requirement of `Aimer`.

> **Story:** [`stories/generics.md`](../stories/generics.md#kinds-gain-requirements-and-a-generic-body-is-checked-once-against-them) — "Kinds gain requirements, and a generic body is checked once against them".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-requirement-may-be-generic-and-a-primitive-satisfies-no-kind-with-requirements) — "A requirement may be generic, and a primitive satisfies no kind with requirements".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-match-for-a-requirement-may-live-where-a-call-would-find-it) — "A match for a requirement may live where a call would find it".

---

## 4. Type Expressions (`[ ]`)

### 4.1 `[ ]` is the application syntax of the type system

A type expression applies arguments to a parameterized type. It is a compile-time, structural description: it describes the architecture of a value's type, and it does not build a value. Type expressions appear wherever a type is expected:

```zane
type Wrapper = struct {
    vec Vector[Int];
    arr Array[Int, 10000];
}

Vec2 transform(this Vec2, mat Matrix[Float, 3]) { ... }
```

Struct fields, function and method signatures, return types, aliases, and nested arguments are all type-expression positions.

### 4.2 Arguments are positional

Arguments fill the header's parameters left to right. A type argument fills a slot whose concept is a kind it satisfies, or, for an `&X` or `^X` argument, a kind that `X` satisfies (§3.6); a number argument fills an `@concepts$Int` slot.

```zane
Array[Int, 10000]     // T = Int, n = 10000
Matrix[Float, 3]      // type then number
```

A type argument may itself reference a parameter that the surrounding scope has in scope. Inside a declaration whose header binds `T` and `n`, the expression `Array[T, n]` forwards both:

```zane
type Buffer[T Type, n @concepts$Int] = struct {
    data Array[T, n];
}
```

### 4.3 Casing makes `[ ]` unambiguous

The token before a type expression's `[` is always a type, which is always uppercase-initial (see [`lexical.md`](lexical.md) §3). A subscript's `[` follows a value: a lowercase-initial identifier, a literal, or the closing bracket of an expression. So `Vector[Int]` parses as a type application and `values[i]` as a subscript, and the first letter of the token before the `[` determines which. A `[ ]` that holds a `|` is a function type in either position ([`lexical.md`](lexical.md) §5).

> **Story:** [`stories/syntax.md`](../stories/syntax.md#function-types-and-type-arguments-share-square-brackets-and-types-become-operands) — "Function types and type arguments share square brackets, and types become operands".

### 4.4 Inside a verb, a `[ ]` entry may introduce a parameter

A type expression normally *applies* arguments. Inside a verb signature — where there is no header — the same `[ ]` list is also where a nested type or number parameter is introduced: an entry that carries its concept (`T Type`, `T #Type`, `n @concepts$Int`) introduces a parameter; a bare or concrete entry references or applies as usual.

```zane
Int size(this Buffer[T Type, n @concepts$Int]) => n;  // legal: T and n introduced here
T first(arr Array[T, n]) { ... }               // ILLEGAL in a verb: nothing introduces T or n,
                                               // so the bare names are undefined
```

So a `[ ]` list in a verb may mix three sorts of entry: an *introduction* (`T Type`), a *reference* to a parameter already introduced in the same signature (`T`) or in the header of a parameterized package that declares the verb (`App`), and a *concrete argument* (`Int`). The type argument of `@concepts$Block` is the one `[ ]` entry that never carries a concept: it neither introduces a parameter nor repeats one's concept, since a block argument fixes none (§5.5). An introduction there carries no marker, except as the element of a parameter's own `@concepts$Array` or the value of its own `@concepts$Map`, where it may carry the mode each is passed in, and except where `&T` fills a header parameter that takes `&X`, where the `&` is part of the type argument (§3.2). A type definition's or a package's header holds only introductions; a type expression outside any verb — a field, a return type of a non-generic verb, an alias — holds only references and concrete arguments.

---

## 5. Constructor and Function Calls (`()`)

### 5.1 `()` calls; a call never takes a `[ ]` list

A constructor call builds a value at run time; a function call runs a function. Both are invoked by bare name, and **MUST NOT** carry a type-argument list — type arguments belong to type expressions only.

```zane
vec Vector(Int(2), Int(3));  // legal: bare-name constructor call
vec Vector[Int](Int(2));     // ILLEGAL: a call takes no type-argument list
```

A type or number parameter reaches a callable in one of two ways: inferred (introduced inline on a parameter's type or in a nested type) or passed explicitly (declared as a value parameter whose concept is a kind or `@concepts$Int`).

### 5.2 Inferred parameters (inline)

A type or number parameter introduced inline in a verb's signature is inferred from the value arguments. The caller writes no type-argument list; the compiler deduces each parameter from the argument types.

```zane
Vector[T](x T Type, y T Type) {  // T introduced inline; x and y both fix it
    return init{ x; y; }
}

vec Vector(Int(2), Int(3));      // T inferred as Int from the arguments
```

A constructor's name is its return type, so a constructor for a parameterized type names the **applied** type (`Vector[T]`), where the `[...]` holds bare *references* to the inline-introduced parameters — it carries `T`, not `T Type`, so it is a type expression, not a reintroduced header. The call is still by bare name (`Vector(Int(2), Int(3))`); only the declaration shows the applied return type.

An argument at a marked occurrence fixes the parameter to the argument's own type, and the compiler passes it with no conversion. Every marked occurrence of one parameter **MUST** fix the same type. An argument at a bare occurrence takes the type fixed elsewhere — by a marked occurrence, by the subject's type, or by a type value argument (§5.3) — and converts to it through an implicit constructor ([`types.md`](types.md) §4.2):

```zane
T pick(x T Type, y T) { ... }
T same(x T Type, y T Type) { ... }

a Int(3);
b Int = pick(a, 1);       // legal: a fixes T = Int, and 1 converts to Int
c Int = same(a, 1);       // ILLEGAL: a fixes T = Int, and 1 fixes T = @concepts$Int
d Int = same(a, Int(1));  // legal: both arguments fix T = Int
```

> **Story:** [`stories/generics.md`](../stories/generics.md#a-concept-type-fills-a-type-parameter-and-only-a-bare-t-converts) — "A concept type fills a type parameter, and only a bare `T` converts".

### 5.3 Explicit parameters (kind and `@concepts$Int` value parameters)

A type or number can instead be passed as an ordinary argument by declaring a value parameter whose concept is a kind (§3.3) or `@concepts$Int`. The argument is then written positionally in `()`, like any other value.

The distinction from §5.2 is purely structural, read off the parameter's shape. An *inferred* parameter rides on a value parameter's **type** (`x T Type` — a value `x` whose type is the fresh parameter `T`) or in a nested type, so a value argument fixes it. An *explicit* parameter **is** the value parameter (`T Type` — a value parameter named `T` whose concept is the kind `Type`), so the caller passes it directly. The first carries a value name before the concept-typed type; the second does not.

```zane
kind FromInt = Type;
FromInt(value @concepts$Int);

Vector[T](T FromInt) {
    return init{ x = T(0); y = T(0); }
}

Array[T, n](T FromInt, n @concepts$Int) {
    // n elements of type T, each T(0)
}

vec Vector(Int);             // Int passed as the type argument
arr Array(Int, 10000);       // Int passed as the type, 10000 as the size
```

A type value parameter is usable as a type inside the body, through the requirements of the kind of the parameter (§3.8): `T(0)` is legal because `FromInt` requires a constructor from `@concepts$Int`, and `core`'s `Int` declares one. An `@concepts$Int` value parameter is usable as a number. An explicit type parameter written `&T #Type` takes an `&` type, as in `ListRef(&Enemy)`, and `T` names the object type inside the body (§3.10). This is the practical payoff of types being compile-time values: a type handed to a constructor is just an argument the body can execute.

Every verb may declare a type value parameter: a function, a method, a constructor, or an operator, whose operand is then a type ([`operators.md`](operators.md) §2.8). A subscript may declare one among its index parameters ([`functions.md`](functions.md) §2.9). A slot of a function type holds a kind only inside an introduction (§3.2), which belongs to the enclosing verb. A function value that takes a type as its own argument is generic, and §9 defers it.

> **Story:** [`stories/generics.md`](../stories/generics.md#no-turbofish-passing-types-as-values) — "No turbofish: passing types as values" explains why passing a type directly exists: it makes the no-turbofish decision affordable rather than crippling.

### 5.4 A literal fixes a parameter to its concept type

A bare source literal carries a compiler concept type ([`syntax.md`](syntax.md) §2.8). At a marked occurrence it fixes the parameter to that concept type, as any argument fixes a parameter to its own type, so `Vector(2, 3)` fixes `T` to `@concepts$Int`. `Vector` stores its `T` in fields, and a concept type is never storage, so that instance is ill-formed, and the compiler reports the error at `2` (§3.6). The compiler never chooses a storage type such as `Int` for a literal. A program wraps the literal in its destination type, or fixes the destination type elsewhere so that the literal converts to it at a bare occurrence (§5.2):

```zane
vec Vector(Int(2), Int(3));  // legal: T = Int
vec Vector(2, 3);            // ILLEGAL: T = @concepts$Int, and Vector stores T
```

A container literal's concept type carries the types of its entries. A `[ ]` literal's `@concepts$Array[T, n]` ([`syntax.md`](syntax.md) §2.9) carries an element type and a length, and a `{ }` map literal's `@concepts$Map[K, V]` ([`syntax.md`](syntax.md) §2.10) carries a key type and a value type. An entry that is a bare literal gives the container its concept type, so `[1, 2, 3]` carries `@concepts$Array[@concepts$Int, 3]`. At a marked element type, the literal fixes the parameter to that type, as a lone literal does. At a bare element type fixed elsewhere, as by `Int` in the third line below, each element converts to it instead, and a map literal's keys and values convert on the same terms against a bare `K` and `V` ([`types.md`](types.md) §4.2). The map literals below stand on their own; §8.7 gives how a verb reads one:

```zane
arr Array([Int(1), Int(2), Int(3)]);   // legal: T = Int and n = 3
arr Array([1, 2, 3]);                  // ILLEGAL: T = @concepts$Int, and Array stores T
arr Array([1, 2, 3], Int);             // legal: Int fixes T, and each element converts to it

{String("k"), Int(1);}                 // carries @concepts$Map[String, Int]
{"k", 1;}                              // carries @concepts$Map[@concepts$String, @concepts$Int]
```

This single explicit wrap at the call site is the deliberate cost that replaces a type-argument list at every call.

A verb may take that cost on itself instead, by declaring a parameter of the literal's own concept type and doing the wrapping in its body. `@concepts$Int` and `@concepts$Float` are distinct types, so a verb may overload on them ([`functions.md`](functions.md) §4.3), and a call with bare literals selects its overload in the direct phase of resolution ([`functions.md`](functions.md) §5):

```zane
Vector[Int] vec(x @concepts$Int, y @concepts$Int) => Vector(Int(x), Int(y));
Vector[Float] vec(x @concepts$Float, y @concepts$Float) => Vector(Float(x), Float(y));

a Vector[Int] = vec(2, 3);         // legal: selects the @concepts$Int overload
b Vector[Float] = vec(2.5, 3.5);   // legal: selects the @concepts$Float overload
c Vector[Float] = vec(2, 3.5);     // ILLEGAL: no overload takes an integer and then a float
```

No implicit constructor has a concept type as its destination ([`types.md`](types.md) §4.4), so an integer literal never selects a `@concepts$Float` overload and a float literal never selects a `@concepts$Int` one.

> **Story:** [`stories/generics.md`](../stories/generics.md#splitting-integer-and-float-literals) — "Splitting integer and float literals".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-concept-type-fills-a-type-parameter-and-only-a-bare-t-converts) — "A concept type fills a type parameter, and only a bare `T` converts".

### 5.5 A block argument fixes no parameter

A block argument writes no type, so the compiler infers no type parameter from one. The type argument of `@concepts$Block[T]` names a type that the signature or another argument fixes: a concrete type, a parameter introduced at a value parameter (§3.2), or a parameter in the header of the parameterized package that declares the verb (§4.4). A bare literal differs: it carries a concept type, and at a marked occurrence it fixes the parameter to that type (§5.4). A block carries no type of its own, so it takes the type that the rest of the call settles.

```zane
Unit in(values List[T Type], body @concepts$Block[T])   // legal: values introduces T
Unit each(body @concepts$Block[T Type])                 // ILLEGAL: a block's type argument introduces no parameter
```

A block's binder therefore takes its type from the selected callee ([`control-flow.md`](control-flow.md) §2.5), and the type argument takes no part in selecting it ([`functions.md`](functions.md) §4.1).

> **Story:** [`stories/control-flow.md`](../stories/control-flow.md#a-block-receives-one-value-through-an-untyped-binder) — "A block receives one value through an untyped binder".

---

## 6. Array Construction

`Array[T, n]` illustrates both mechanisms together. The element type and the size are both parameters; a constructor supplies them by inference or by explicit argument.

### 6.1 Inferred from a literal

```zane
Array[T, n](values @concepts$Array[T Type, n @concepts$Int]) {
    // T and n inferred from the literal
}

arr Array([Int(1), Int(2), Int(3)]);        // T = Int and n = 3 inferred from the literal
```

The value-parameter type `@concepts$Array[T Type, n @concepts$Int]` introduces `T` and `n` inline and lets the compiler read both from the literal's element type and length. The parameter names the **concept** type an array literal actually carries ([`syntax.md`](syntax.md) §2.9), which is what lets the constructor accept the literal directly and lower it. Declaring the parameter as `Array[T, n]` instead would demand a conversion into the very type being constructed; no implicit constructor is involved here, and the no-chaining rule of [`types.md`](types.md) §4.3 is never engaged.

A constructor that also takes the element type as an explicit parameter accepts a literal of bare literals. Its element type is a bare `T`, and the `T Type` argument fixes `T`, so each element of the literal converts to it ([`types.md`](types.md) §4.2), and the compiler still reads `n` off the literal's length:

```zane
Array[T, n](values @concepts$Array[T, n @concepts$Int], T Type) {
    // T passed, n inferred from the literal
}

arr Array([1, 2, 3, 10], Int);              // T = Int passed, n = 4 inferred, each element converted
```

`core` declares this constructor for `Array`, `ArrayRef`, `List`, and `ListRef`.

> **Story:** [`stories/generics.md`](../stories/generics.md#an-array-literals-bare-elements-convert-where-its-element-type-is-fixed) — "An array literal's bare elements convert where its element type is fixed".

### 6.2 Explicit type and size

```zane
Array[T, n](T FromInt, n @concepts$Int) {  // called as Array(Int, 10000)
    // n elements of type T, each T(0)
}

arr Array(Int, 10000);       // T = Int passed, n = 10000 passed
```

Used when no literal is available — for example, a zero-initialised array of known length.

### 6.3 Type expression

```zane
type Matrix = struct {
    data Array[Float, 9];     // architecture: 9 contiguous Floats, stored inline
}
```

---

## 7. Why Size Must Be in the Type

### 7.1 The cost is loss of uniform stride

It is tempting to leave array size out of the type, since the stack pointer is just a register and an array never resizes after construction. C99 VLAs do exactly this for locals. The real cost of a runtime-sized type is not stack allocation — it is the **loss of uniform stride**. If two values of one type can have different sizes, the following all break:

- `arr[i]` — indexing needs `base + i * stride`, and `stride` must be a compile-time constant for O(1) access.
- Embedding in a struct — the outer struct's layout becomes unknown.
- Copying — requires a runtime size query.
- Calling conventions — ABIs assume fixed-size parameters.

### 7.2 The break propagates outward

An array of variable-size structs loses uniform stride; a struct containing a variable-size struct loses uniform stride; and so on up the containment chain.

### 7.3 Conclusion

Baking the size into the type (`Array[T, n]`) is the mechanism that guarantees every value of a given type is the same number of bytes. That guarantee makes indexing, copying, embedding, and calling all cheap.

> **Story:** [`stories/generics.md`](../stories/generics.md#size-is-part-of-the-type) — "Size is part of the type" weighs the VLA alternative and the stride-loss propagation in full.

---

## 8. Container Storage Primitives

### 8.1 Compiler-provided layout

`@primitives$Array[T, n]` is a value-type storage primitive: `n` contiguous elements of type `T`. Its byte size is `n * sizeof(T)`. It has no header. `core` declares `Array[T, n]` over it, as it declares each of the fundamental types over a storage primitive ([`types.md`](types.md) §2.6), and source writes that name. Both parameters may be supplied as concrete arguments (`Array[Int, 10000]`), forwarded from an enclosing scope (`Array[T, n]`), or inferred by a constructor from a literal (`Array([Int(1), Int(2), Int(3)])`). `@primitives$Array.fill` builds one by calling a lambda once per position, as `ArrayRef.fill` builds an `ArrayRef` (§8.4), and `@primitives$Array.map` builds one from the elements of another (§8.8).

### 8.2 Array is the fixed-size storage base case

Other fixed-size containers (vectors, matrices) are defined in terms of `Array` and need no extra compiler support.

### 8.3 List is the dynamically sized value primitive

`@primitives$List[T]` is the dynamically sized counterpart of `@primitives$Array[T, n]`: a sequence of `T` whose length changes at runtime, so its type carries no `n`. It is a value type, so its parameter is `T Type` ([`memory.md`](memory.md) §2.10), and a value type may contain one. Its elements live in the dynamic region behind a fixed-size handle ([`memory.md`](memory.md) §3.6), so a type that holds one stays statically sized. A copy of a list copies every element into a block of its own, as a copy of a `String` copies its bytes ([`memory.md`](memory.md) §2.3). `core` declares `List[T]` over it as a value type. A list is built empty from its element type (§8.6), or from an array literal by `@primitives$List`, which borrows each element and so copies it in, in written order.

```zane
names List(String);
names!push(String("Ada"));
copy List[String] = names;
copy[Int(1)] = String("Alan");    // names[Int(1)] is still "Ada"
```

> **Story:** [`stories/generics.md`](../stories/generics.md#a-container-whose-size-the-type-cannot-carry) — "A container whose size the type cannot carry".
> **Story:** [`stories/generics.md`](../stories/generics.md#list-becomes-a-value-and-listref-takes-the-reference-form) — "`List` becomes a value, and `ListRef` takes the reference form".

### 8.4 ArrayRef is the fixed-size reference primitive

`@primitives$ArrayRef[T @kinds$Either, n @concepts$Int]` is a reference-type storage primitive: `n` contiguous elements of type `T`, laid out as `@primitives$Array[T, n]` is. `T` may be a value type, a reference type, a `^` type, or an `&` type, since a reference type may contain any of them ([`memory.md`](memory.md) §2.10) and an `^X` or `&X` may fill its header parameter (§3.10). `core` declares `ArrayRef[T, n]` over it as a `#` reference type. Its size is statically known, so it lives inline in the fixed-size region like any other statically sized owner ([`memory.md`](memory.md) §3.5).

An `ArrayRef` is built from an array literal by one of three constructors, by `ArrayRef.map` from another `ArrayRef` (§8.8), or by `ArrayRef.fill`, which calls a lambda once per position, in order, with that position's 1-based index. The lambda takes the position as a type `I`, which the compiler reads off the lambda: `@primitives$I64`, or a type with an implicit constructor from `@primitives$I64` ([`types.md`](types.md) §4.1). Each position reaches the lambda through that constructor, as a worker's step result reaches `@primitives$Bool` ([`control-flow.md`](control-flow.md) §4.1), so the lambda below takes `core`'s `Int`:

```zane
counts ArrayRef([Int(1), Int(2), Int(3)]);
squad ArrayRef.roaming([Enemy(Int(1)), Enemy(Int(2)), Enemy(Int(3))]);
targets ArrayRef.refs([ally, rival]);
grid ArrayRef.fill(100, ^Enemy(i Int) => Enemy(i));
```

The three literal constructors differ only in the passing mode their parameter writes on the element type, and each element of the literal is passed in that mode, as an argument is passed to a parameter declared with it ([`memory.md`](memory.md) §2.9), then stored into the matching element of the result:

- **`ArrayRef`** takes `@concepts$Array[T Type, n @concepts$Int]`, so each element is a value, borrowed and copied in. An owner or an `&` value fills `T` with a reference type, which is outside `Type`, so it is illegal here (§3.10).
- **`ArrayRef.roaming`** takes `@concepts$Array[^T @kinds$Either, n @concepts$Int]`, so each element is taken. An owner moves in, so it is a roaming owner or a temporary ([`lifetimes.md`](lifetimes.md) §1.2), and a value is copied. An `&` value has no owner to hand over, so it is illegal here.
- **`ArrayRef.refs`** takes `@concepts$Array[&T #Type, n @concepts$Int]` and builds an `ArrayRef[&T, n]`, so each element is a settled place that mints a reference, or an existing `&T` value that is copied ([`memory.md`](memory.md) §2.8).

These are ordinary parameter types (§3.2), so a constructor or function declared in Zane may write any of the three and passes a literal's elements the same way. Only `ArrayRef.refs` builds an `ArrayRef` of references, because a verb's `T` is never an `&` type (§3.10).

Above, `ally` and `rival` are settled owners and `targets` is an `ArrayRef[&Enemy, 2]`. Since `ArrayRef.refs` takes each element on its own, one literal may hold both: with `scout` an `&Enemy`, `ArrayRef.refs([ally, scout])` mints a reference from `ally` and copies `scout`. Such a literal has no element type of its own ([`syntax.md`](syntax.md) §2.9), so it is passed only as `&T` elements.

Each element of the literal comes to rest in the matching element of the result, under every literal constructor. An `ArrayRef` with `&` elements therefore carries a reference to each owner its literal named ([`lifetimes.md`](lifetimes.md) §1.10), and every store of it compares those owners' scopes with the destination's, as for a resting place a verb's signature records ([`lifetimes.md`](lifetimes.md) §1.11).

Its elements are fixed storage: they are all present from construction and never come or go, so each element takes its root's state, settled or roaming, as a struct field does ([`memory.md`](memory.md) §2.8.1). An element of a settled `ArrayRef` of a reference type may be referenced. An element is overwritten in place and is never moved out, under either kind of root.

`ArrayRef[^X, n]` is the same type as `ArrayRef[X, n]`. The `^` says that the elements may roam, which they already do under a roaming root, so it changes nothing. The primitive accepts it so that a type which passes one `^X` argument to both container primitives, a `ListRef` and an `ArrayRef`, stays legal (§3.10).

> **Story:** [`stories/memory.md`](../stories/memory.md#arrayref-a-fixed-reference-container-whose-elements-can-be-guested) — "`ArrayRef`: a fixed reference container whose elements can be guested".
> **Story:** [`stories/memory.md`](../stories/memory.md#passing-stays-implicit-and-an-arrayref-takes-its-element-type) — "Passing stays implicit, and an `ArrayRef` takes its element type".
> **Story:** [`stories/memory.md`](../stories/memory.md#an-arrayref-constructor-names-the-mode-of-its-elements) — "An `ArrayRef` constructor names the mode of its elements".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-function-types-slot-may-introduce-a-type-parameter) — "A function type's slot may introduce a type parameter".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-verb-never-binds-a-type-parameter-to-an--type) — "A verb never binds a type parameter to an `&` type".

### 8.5 ListRef is the dynamically sized reference primitive

`@primitives$ListRef[T @kinds$Either]` is a reference-type storage primitive with `List`'s layout (§8.3). `T` is a value type, a `^` type, or an `&` type (§3.10): a list of owners is written `ListRef[^Enemy]`, and a list of references `ListRef[&Enemy]`. A list never holds a settled owner, so a bare reference type, as in `ListRef[Enemy]`, is a compile-time error reported at the type argument. The primitive checks the mark wherever an argument reaches it, through any number of headers that pass it on (§3.10). `core` declares `ListRef[T]` over it as a `#` reference type. A `ListRef` is built empty from its element type, a `^` or `&` type included (§8.6), or from an array literal by `@primitives$ListRef`, `ListRef.roaming`, or `ListRef.refs`. Each passes the literal's elements in the mode its `ArrayRef` namesake writes (§8.4), and pushes them in written order, so `ListRef.roaming` over owners builds a `ListRef[^T]`, and `ListRef.refs` a `ListRef[&T]`.

A `ListRef` grows by `push` (§8.6). A `ListRef[T]` of values takes each new element through a bare `T` parameter, which copies the value in. A `ListRef[^T]` of owners takes each through a `^T` parameter, which moves the owner in. A `ListRef[&T]` takes each through an `&T` parameter, so each new element is a reference minted from a settled place or copied from an existing one, and comes to rest in the list: each push compares its owner's scope with the list's ([`lifetimes.md`](lifetimes.md) §1.11). Its elements are dynamic storage: they come and go while the list lives, so each is roaming whatever the list's state, and none may be referenced ([`memory.md`](memory.md) §2.8.1). Reading an `&` element copies the reference it holds, and overwriting one repoints it.

```zane
squad ListRef(^Enemy);
squad!push(Enemy(Int(1)));
squad[Int(1)].hp = Int(5);

ally Enemy(Int(2));
targets ListRef(&Enemy);
targets!push(ally);               // mints a reference from a settled owner
first &Enemy = targets[Int(1)];   // copies the stored reference
```

> **Story:** [`stories/memory.md`](../stories/memory.md#no-growable-list-of-references) — "No growable list of references".
> **Story:** [`stories/memory.md`](../stories/memory.md#a-list-of-references-after-all) — "A list of references after all".
> **Story:** [`stories/generics.md`](../stories/generics.md#list-becomes-a-value-and-listref-takes-the-reference-form) — "`List` becomes a value, and `ListRef` takes the reference form".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-verb-never-binds-a-type-parameter-to-an--type) — "A verb never binds a type parameter to an `&` type".
> **Story:** [`stories/generics.md`](../stories/generics.md#a-list-of-owners-writes--on-its-element-type) — "A list of owners writes `^` on its element type".

### 8.6 Operations on the container primitives

Each container primitive has a subscript that names the element at a position, counted from 1 ([`control-flow.md`](control-flow.md) §5.1):

```zane
(this @primitives$Array[T Type, n @concepts$Int])[index @primitives$I64]
(this @primitives$ArrayRef[T @kinds$Either, n @concepts$Int])[index @primitives$I64]
(this @primitives$ArrayRef[&T #Type, n @concepts$Int])[index @primitives$I64]
(this @primitives$List[T Type])[index @primitives$I64]
(this @primitives$ListRef[T Type])[index @primitives$I64]
(this @primitives$ListRef[^T #Type])[index @primitives$I64]
(this @primitives$ListRef[&T #Type])[index @primitives$I64]
```

A position outside the container stops the program ([`control-flow.md`](control-flow.md) §5.2). The element is a place, whose state §8.4 and §8.5 give ([`functions.md`](functions.md) §2.9). An `ArrayRef` has two overloads of each verb, one for owners and values and one for references, and a `ListRef` has three, one each for values, owners, and references, because a verb's `T` is never a `^` or `&` type (§3.10).

`@primitives$List(T Type)` and `@primitives$ListRef(T Type)` each build an empty list of values of type `T`, as in `@primitives$List(@primitives$I64)`. `@primitives$ListRef(^T #Type)` builds an empty list of owners, as in `@primitives$ListRef(^Enemy)`, and `@primitives$ListRef(&T #Type)` an empty list of references, as in `@primitives$ListRef(&Enemy)`; the literal constructors of §8.3 and §8.5 build one holding a literal's elements. A list grows and shrinks through four methods. Each has one overload whose subject is a `List` and three whose subject is a `ListRef`, and this section writes the `List` forms:

```zane
@primitives$Unit push(this @primitives$List[T Type], value T) mut
@primitives$I64 size(this @primitives$List[T Type])
T remove(this @primitives$List[T Type], index @primitives$I64) mut
T swapRemove(this @primitives$List[T Type], index @primitives$I64) mut
```

The `ListRef` forms for values write `ListRef[T Type]` for `List[T Type]`. The forms for owners write `ListRef[^T #Type]` and take or return the element as `^T`, and the forms for references write `ListRef[&T #Type]` and take or return the element as `&T`:

```zane
@primitives$Unit push(this @primitives$ListRef[T Type], value T) mut
@primitives$Unit push(this @primitives$ListRef[^T #Type], value ^T) mut
@primitives$Unit push(this @primitives$ListRef[&T #Type], value &T) mut
^T remove(this @primitives$ListRef[^T #Type], index @primitives$I64) mut
&T remove(this @primitives$ListRef[&T #Type], index @primitives$I64) mut
```

- **`push`** adds `value` after the last element. Through a bare `T` parameter a value is copied in, and through a `^T` parameter an owner moves in. Through an `&T` parameter `value` is a reference, minted or copied ([`memory.md`](memory.md) §2.9).
- **`size`** gives the number of elements.
- **`remove`** moves the element at `index` out of the list and returns it. The later elements each move down one position and keep their order.
- **`swapRemove`** moves the element at `index` out and returns it as `remove` does, then moves the last element into the freed position. Only one element moves, so `swapRemove` does not keep the order of the elements.

A position outside the list stops `remove` and `swapRemove` ([`control-flow.md`](control-flow.md) §5.2). An element that moves out of its place is no longer in the list ([`lifetimes.md`](lifetimes.md) §2.1). A reference that `remove` or `swapRemove` returns from a `ListRef[&T]` is one the list carried, so it names the owners the list names ([`lifetimes.md`](lifetimes.md) §1.7).

A `List`, whose elements are values, also has methods that copy a **range**: `count` elements from the position `start`. Each range lies in its list, or the program stops ([`control-flow.md`](control-flow.md) §5.2). A `ListRef` has none of them.

```zane
@primitives$Unit appendRange(this @primitives$List[T Type], from @primitives$List[T], start @primitives$I64, count @primitives$I64) mut
@primitives$Unit appendOwn(this @primitives$List[T Type], start @primitives$I64, count @primitives$I64) mut
@primitives$Unit copyRange(this @primitives$List[T Type], at @primitives$I64, from @primitives$List[T], start @primitives$I64, count @primitives$I64) mut
```

- **`appendRange`** adds copies of the range of `from` after the list's last element, in order.
- **`appendOwn`** does the same with a range of the list itself. A `mut` call cannot also borrow its own subject ([`memory.md`](memory.md) §2.9), so `appendRange` cannot name the list as `from`. `appendOwn` copies the range as it was before the call.
- **`copyRange`** overwrites the `count` elements from the position `at` with copies of the range of `from`. Both ranges lie in their lists, and the list's size does not change.

Each method copies an element as an assignment copies a value ([`memory.md`](memory.md) §2.3), so it accepts every element type, and an element that owns a block is copied whole.

`text` makes a string primitive from a list of bytes ([`types.md`](types.md) §2.12):

```zane
@primitives$String text(this @primitives$List[@primitives$U8])
```

The string's bytes are the list's elements, in order. A `core` `List[U8]` holds a list of `core`'s `U8`, a struct around `@primitives$U8`, so `core`'s `String(bytes List[U8])` builds a list of the primitive from the field of each byte and passes it to `text`.

```zane
row @primitives$List[@primitives$I64] = @primitives$List(@primitives$I64);
row!push(@primitives$I64(4));
row!push(@primitives$I64(1));
row!appendOwn(@primitives$I64(1), @primitives$I64(2));    // 4, 1, 4, 1
```

`core`'s `List` adds the methods that compare, hash, and order elements. Each is an ordinary `core` declaration over a kind with requirements (§3.11): `Equal`, `core`'s name for the compiler's `@kinds$Equal` (§3.3), `Key` (§8.7), which adds `hash`, or `Ordered`, which `core` declares for `<`:

```zane
kind Ordered = Type;
Bool <(left Ordered, right Ordered);

Bool sameRange(this List[T Equal], start Int, other List[T], otherStart Int, count Int)
Int hashRange(this List[T Key], start Int, count Int)
Unit sort(this List[T Ordered]) mut
Unit sortBy(this List[I32], keys List[K Ordered]) mut
```

- **`sameRange`** gives whether the range of the list and the `count` elements of `other` from `otherStart` are equal by `==`, element by element. Both ranges lie in their lists, or the program stops.
- **`hashRange`** gives a hash of the range's elements, built from the `hash` of each. Two ranges whose elements `==` finds equal have the same hash within one run of a program, and the value is not otherwise specified.
- **`sort`** sorts the elements so that they ascend by `<`.
- **`sortBy`** reorders a list whose elements are positions in `keys`, so that the keys they name ascend by `<`. Elements whose keys are equal keep their order. An element that is not a position in `keys` stops the program, even in a list of one element ([`control-flow.md`](control-flow.md) §5.2).

A `<` that orders no two elements consistently leaves the order `sort` and `sortBy` give unspecified, and the program does not stop. Each body uses only the requirements of `Equal`, `Key`, or `Ordered`, so it is checked once, where `core` declares it (§3.8), and it accepts every element type that satisfies `Equal`, `Key`, or `Ordered`, a type of the program's own included. Each call applies the element type's own `==`, `hash`, or `<`. Where that verb compares a storage primitive, as `Int`'s does, an implementation may compile the instance to one pass over the storage, which gives the result the element-by-element calls give.

```zane
scores List[Int] = List(Int);
scores!push(4);
scores!push(1);
scores!push(4);
scores!sort();                                     // 1, 4, 4
same Bool = scores:sameRange(2, scores, 3, 1);     // true
```

> **Story:** [`stories/generics.md`](../stories/generics.md#the-list-primitives-operations-are-specified-and-a-position-outside-a-list-stops-the-program) — "The list primitives' operations are specified, and a position outside a list stops the program".
> **Story:** [`stories/generics.md`](../stories/generics.md#comparing-hashing-and-sorting-a-list-move-into-core) — "Comparing, hashing and sorting a list move into `core`".
> **Story:** [`stories/generics.md`](../stories/generics.md#core-declares-equal-for--alone) — "`core` declares `Equal` for `==` alone".

### 8.7 A map literal's entries are read into lists

A verb that takes a map literal ([`syntax.md`](syntax.md) §2.10) declares a parameter of its concept type, such as `@concepts$Map[K @kinds$Equal, V Type]`, which fixes `K` and `V` from the literal's entries. Like any concept type, the parameter is never storage: the body reads the entries only by passing the parameter to these named constructors.

```zane
@primitives$List.keys(values @concepts$Map[K @kinds$Equal, V @kinds$Either])   // a @primitives$List[K]
@primitives$List.values(values @concepts$Map[K @kinds$Equal, V Type])           // a @primitives$List[V]
@primitives$ListRef.values(values @concepts$Map[K @kinds$Equal, V @kinds$Either])  // a @primitives$ListRef[V] or [^V]
@primitives$ListRef.refValues(values @concepts$Map[K @kinds$Equal, &V #Type])  // a @primitives$ListRef[&V]
```

- **`List.keys`** gives the literal's keys, one per key that the grouping below keeps, in the order each first appears. `K` is a value type, as every `List`'s element is (§8.3), and `V` is of either kind, so a `MapRef` constructor reads the keys of a literal whose values are owners. A parameter that writes `&` on its `V` passes to it too, with `V` the reference type, since a verb's `V` is never an `&` type (§3.10).
- **`List.values`** gives its values in the same order, for a value type `V`.
- **`ListRef.values`** gives its values as a `ListRef[V]` for a value type `V`, and as a `ListRef[^V]` for a reference type `V`: a value is copied in, and an owner moves in. `V` is never an `&` type (§3.10), and each value is taken, so an `&` value or a settled owner written in the literal is illegal there.
- **`ListRef.refValues`** gives its values as a `ListRef[&V]` for a reference type `V`. Its parameter writes `&` on `V`, so each value is passed as an `ArrayRef.refs` element is (§8.4): a settled place mints a reference, and an existing `&V` value is copied. One literal may hold settled places of a reference type `V` and `&V` values both: such a literal carries no value type of its own, and is legal only where the program passes its values as `&V`, which takes each value on its own.

The entries are evaluated once, in written order, where the literal is written, however many of these calls the body makes. Each key and value is taken there: a value is copied in, and an owner moves in, so an owner local written in the literal is spent after the call. Under a parameter that writes `&` on `V`, the program passes each value as an `&V` element instead, and the owner it names stays where it is. The lists hold one entry per key, compared by `==`, so every reader requires `K` to satisfy `@kinds$Equal`, which the compiler provides for that reason (§3.3). The program groups the entries where the literal is written, in written order: it compares each entry's key with the keys already kept, in the order they were kept, and an entry whose key equals one of them replaces the value of the first it equals, which keeps its place. So `{ "a", 1; "b", 2; "a", 3; }` reads as `a` with `3`, then `b` with `2` ([`syntax.md`](syntax.md) §2.10). The `==` is that of the key type where the literal is written, after each key has reached that type through its implicit constructor, where the parameter fixes one ([`types.md`](types.md) §4.2); a literal whose keys are still a concept type there is grouped by the compiler's `==` for that concept type (§3.3). Where a parameter the literal is passed on to converts its keys, the program groups the kept entries again, the same way, by the `==` of the type the keys convert to, so a reader never sees two keys its `K` finds equal. Grouping only merges entries: two string literals whose text is equal are one key, even where converting them would give different values, as `"\n"` and `"\%name"` with `name` holding a backslash and an `n` would through `core`'s `String`, which reads escapes only in the literal's fragments ([`types.md`](types.md) §2.7). The readers of one parameter read one grouping, so the keys and values they give stay paired by position however `==` behaves. Every entry is still evaluated and taken: a replaced value is dropped where the grouping replaces it, so an owner it held is destroyed and a reference it held is released.

`core` declares `Map[K Key, V Type]`, a value type, and `MapRef[K Key, V Either]`, a reference type whose values may be owners or references, written as for a `ListRef`, since its values rest in one: `MapRef[String, ^Enemy]` or `MapRef[String, &Enemy]`. `core` gives each a constructor that takes a map literal this way, and `MapRef` a second, `MapRef.refs`, which reads the values by `ListRef.refValues`. A `MapRef` built by `MapRef.refs` carries a reference to each owner its literal named, as an `ArrayRef` of `&` elements does (§8.4). Both find a key by hashing it in a table written in `core` itself, so `core` declares `Key`, a kind that every key satisfies (§3.11). It carries the `==` of `Equal` (§3.3) and adds `hash`:

```zane
kind Key = Equal;
Int hash(this Key);
```

Two keys that `==` finds equal **MUST** have equal hashes, or a map may hold both and miss either; two different keys may share a hash, and `==` tells them apart. `core` declares `hash` on `Int`, `I32`, `U8`, `Bool`, and `String`, and a type of the program's own declares one like any other method, such as `Int hash(this Point)` for a type `Point`. A key type that does not satisfy `Key`, a float among them, is a wrong-kind argument, reported at the key type's origin with the missing requirement named (§3.6).

The example below uses `core`'s methods, which `core` documents along with the order a map keeps its entries in; this section specifies only how a verb reads a literal and what a key provides.

```zane
ages Map[String, Int] = Map({ String("ada"), Int(36); String("alan"), Int(41); });
ages!set("grace", Int(85));
ages["ada"] = ages["ada"] + 1;
seen Int = ages:getOr("bob", Int(0));    // 0

ally Enemy(Int(1));
rival Enemy(Int(2));
watch MapRef.refs({ String("ally"), ally; String("rival"), rival; });   // a MapRef[String, &Enemy]
```

> **Story:** [`stories/generics.md`](../stories/generics.md#a-map-literals-values-may-be-references) — "A map literal's values may be references".

### 8.8 `map` builds a container from a lambda's results, and `each` writes each element

`core` declares two methods on `Array`, `ArrayRef`, `List`, and `ListRef` that call a lambda once per element. `map` returns a new container of the same sort and length, whose elements are the lambda's results, in order. `each` is `mut` and writes the container's own elements in place.

A lambda captures nothing ([`functions.md`](functions.md) §7.4), so whatever it reads besides the element arrives as a parameter. Each method has four overloads: the lambda takes the element alone, or with the element's position, or with a **state** the call passes, or with both. The lambda takes them in that order, and the call writes the state before the lambda:

```zane
List[R] map(this List[T Type], make [R Type|T])
List[R] map(this List[T Type], make [R Type|T, Int])
List[R] map(this List[T Type], state S, make [R Type|T, S Either])
List[R] map(this List[T Type], state S, make [R Type|T, Int, S Either])

Unit each(this List[T Type], step [Unit|this T] mut) mut
Unit each(this List[T Type], step [Unit|this T, Int] mut) mut
Unit each(this List[T Type], state S, step [Unit|this T, S Either] mut) mut
Unit each(this List[T Type], state S, step [Unit|this T, Int, S Either] mut) mut
```

```zane
moved Array[Star, 2000] = stars:map(dt, Star(star Star, step Float) {
    return Star(star.place + star.speed * step, star.speed);
});
pulls Array[Float, 2000] = stars:map(stars, Float(star Star, all Array[Star, 2000]) {
    return pull(star, all);
});
stars!each(pulls, Unit(this Star, i Int, all Array[Float, 2000]) mut {
    this.speed = this.speed + all[i];
    return Unit();
});
```

- **Element.** `map` lends each element to `make` as an ordinary read-only parameter. `each` calls `step` on the element with `!`, so the lambda takes it as `this` and writes it.
- **Position.** Positions are counted from 1, and the elements are visited from first to last.
- **State.** The call borrows the state once, for its whole duration, and passes it to each run of the lambda without a copy. It may be of any type, a reference type or a capability's wrapper included. It is a read-only parameter of the method and of the lambda, so the lambda reads through it and never writes what it reaches ([`effects.md`](effects.md) §4.1).
- **Borrows.** Both methods are ordinary calls under [`memory.md`](memory.md) §2.9.1. `stars:map(stars, ...)` is legal, since `map` writes nothing. `stars!each(stars, ...)` is an error, since `each` writes the elements its state would read.
- **Aborts and stops.** The lambda's type has no abort type, so the lambda handles whatever aborts inside it ([`error-handling.md`](error-handling.md) §3.1). A program that stops inside the lambda ends there, as anywhere else, and no part of the new container is seen.
- **An empty container.** The lambda is never called. `map` returns an empty container.

The other three containers have the same overloads for each form their element may take (§8.6). `map` on an `ArrayRef` or a `ListRef` returns a container of values or of owners, as the lambda returns, and each owner moves in: `jars:map(^Lid(jar Jar) => Lid(jar.width))` on a `ListRef[^Jar]` builds a `ListRef[^Lid]`. No `map` returns a container of references, because the element is a borrow and no reference may be minted from one ([`memory.md`](memory.md) §2.9). Over a container of `&` elements, `map` lends the object each reference names, and `each` writes that object and leaves the reference as it is.

`each`, and `map` on the two lists, are written in `core` with a loop. An array's length is part of its type, so its elements are all present from construction and none can be left to fill later. `map` on the two arrays is therefore built on a constructor the compiler provides, as `fill` is (§8.4):

```zane
@primitives$Array.map(values @primitives$Array[T @kinds$Either, n @concepts$Int], make [^R @kinds$Either|T])
@primitives$Array.map(values @primitives$Array[T @kinds$Either, n @concepts$Int], make [^R @kinds$Either|T, I @kinds$Either])
@primitives$Array.map(values @primitives$Array[T @kinds$Either, n @concepts$Int], state S @kinds$Either, make [^R @kinds$Either|T, S])
@primitives$Array.map(values @primitives$Array[T @kinds$Either, n @concepts$Int], state S @kinds$Either, make [^R @kinds$Either|T, I @kinds$Either, S])
```

Each builds an `@primitives$Array[R, n]`. `@primitives$ArrayRef.map` has the same four over an `ArrayRef[T @kinds$Either, n @concepts$Int]` and four over an `ArrayRef[&T #Type, n @concepts$Int]`, and each builds an `@primitives$ArrayRef[R, n]`. The constructor evaluates its arguments once, as any call does, then calls `make` for each position in order and moves the result into that position. It reads `I`, the type `make` takes the position as, off the lambda, as `fill` does. The call to `make` is a call through a function value, so the new container is taken to hold every reference that the elements and the state carry, wherever `R` can hold one ([`lifetimes.md`](lifetimes.md) §1.11).

> **See also:** [`kernels.md`](kernels.md) §7.2 for `map` and `fill` on a GPU.

> **Story:** [`stories/generics.md`](../stories/generics.md#map-and-each-take-a-lambda-and-pass-it-a-borrowed-state) — "`map` and `each` take a lambda and pass it a borrowed state".

---

## 9. Deferred Features

The following are intentionally not specified in this version:

- arithmetic on number parameters in type positions (for example `Array[T, rows * cols]`), pending a type-level equality rule for such expressions
- named lane access (`.x`, `.y`, `.z`, `.w`)
- phantom type parameters — an introduced parameter (a type's header parameter, or a verb's inline parameter) with no path from any value argument, subject, or literal that fixes it
- generic function values — a function *value* that is itself polymorphic over type or number parameters; the open question is runtime representation (monomorphization versus dictionary passing), not overload resolution or type checking, since a generic function type is a unique parameter shape (see [`functions.md`](functions.md) §7.6), and the requirements of the kinds of its parameters fix what such a value must carry (§3.8)

> **Story:** [`stories/generics.md`](../stories/generics.md#deferred-what-the-model-promises-but-does-not-yet-deliver) — "Deferred: what the model promises but does not yet deliver" records why each item is open, including the constraints/bounds gap and the type-level equality problem.

---

## 10. Summary

| Concept | Rule |
|---|---|
| Type as template | A type definition lists parameters in a `[ ]` header and produces a result; applying arguments evaluates a type into a concrete type |
| Growing-argument rule | A type that leads back to itself, through any member or other type, passes back each argument as one of its own parameters or as one naming none; passing a parameter inside a larger argument is an error at the declaration |
| Type parameter | Declared `name Kind` with an uppercase name (`T Type`, `T #Type`, `T Either`); ranges over the types that satisfy the kind of the parameter |
| Kind | The concept of a type parameter: what a type must provide to fill it; every value type and concept type satisfies `Type`, and every reference type `#Type`, which require nothing more and share no type; the compiler also provides `@kinds$Either`, which every type satisfies, and `@kinds$Equal`, which every value type whose home package provides `==` over two of its values, giving `@primitives$Bool` or a type that converts to it, satisfies, and `@concepts$Int`, `@concepts$Float`, and `@concepts$String` too, and `core` names them `Either` and `Equal`; `or` and `and` combine kinds only in `kind Name = Expr;`, every other position names one kind, and a kind expression no type can satisfy is an error |
| Requirement | A bodiless declaration in the home package of a kind `K`, writing `K` for the satisfying type: a verb, constructor, associated constant, associated function, or associated alias; names no other kind as a type except on an alias's right-hand side; may introduce type and number parameters, which its match introduces too; `and` combines requirements and `or` keeps those both sides carry |
| Satisfying a kind | A type satisfies a declared kind `K` when it satisfies the kind expression of `K` and each requirement of `K` has a match; a match for a constructor, associated function, or operator lives in a home package a call to it searches, and any other in the type's home package; no declaration states it; a compiler-provided type or a concept type has no home package and satisfies no kind that carries a requirement but `@kinds$Equal` or a kind interchangeable with it, which `@concepts$Int`, `@concepts$Float`, and `@concepts$String` satisfy through the compiler's `==`; a type parameter satisfies a kind through the requirements of the kind of the parameter |
| Number parameter | Declared `name @concepts$Int` with a lowercase name (`n`); ranges over compile-time integers and resolves to a number value in body positions |
| Kinds and `@concepts$Int` | Never storage; `@concepts$Int` is a concept type and a kind is not; a kind satisfies no kind, so a type passed to a verb is an argument only to an explicit kind parameter; the only concepts a type's or a package's `[ ]` header holds |
| Per-kind body check | A generic body is checked at its declaration under the value rules for `Type`, the owner rules for `#Type`, and both for a kind that both sides may satisfy; a body that needs different code on each side declares an overload for each |
| No `&` in a verb's `T` | Inference reads the object, so a settled owner, a roaming owner, and an `&` value all fill `T` with the object's type, and the parameter's mode decides acceptance; a verb works on references through `&T`, an explicit `&T #Type` parameter, or a nested `[&T #Type]`; `&X` or `^X` may fill a reference type's header parameter when the reference type `X` satisfies the kind of that parameter, unless the type writes `&` on it |
| Reference | A parameter is referenced by bare name; casing separates types from numbers. A type's or a package's header, or a verb's inline concept, marks an identifier as a parameter |
| Type expression | `Type[arg, ...]`; a compile-time structural description; used in fields, signatures, returns, aliases, and nested arguments |
| Call | `Type(arg, ...)`; a runtime construction or function call; always by bare name; never takes a type-argument list |
| Inferred parameter | Introduced inline on a verb parameter's type, in a nested type, or in a slot of a verb parameter's function type; deduced from the value arguments at the call |
| Marked and bare occurrences | An argument at a marked occurrence (`x T Type`) fixes `T` to its own type and is never converted, and every marked occurrence fixes the same type; an argument at a bare occurrence (`y T`) converts to the type fixed elsewhere |
| Type-parameter subject | `this S Either` introduces `S` as the subject's whole type, so the method applies to a subject of any type; the subject is a veiled value; lookup reaches it through the spelling the file has for its package |
| Veiled value | A value whose type is a type parameter; a generic body holds it under the memory rules of the kind of `T`, passes it to a verb when `T` satisfies the kind of each parameter it fills, and applies the requirements of the kind of `T`: verbs, constructors, and associated members, variant cases included and enum members excluded; an associated alias reached through `T` is of whatever kind its requirement names; anything else, a field read, enum map read, `match`, or call as a function value among them, is an error where the body writes it; the body is checked once, and an instance never fails for a use the body makes |
| Explicit parameter | Declared as a value parameter whose concept is a kind or `@concepts$Int` in `()`; passed positionally (`Vector(Int)`, `Array(Int, 10000)`); `^T #Type` and `&T #Type` take a `^` or `&` type (`ListRef(^Enemy)`, `ListRef(&Enemy)`) |
| Concept-typed literal | Fixes a parameter at a marked occurrence to its concept type, as `[1, 2]` fixes `T` to `@concepts$Int`; converts at a bare occurrence, element by element for an array literal, as in `Array([1, 2, 3, 10], Int)`; the compiler never picks a storage type in its place |
| Wrong-kind type argument | A value mould's field parameter not within `Type`, an `&` parameter not within `#Type`, a `^` parameter within `Type`, or a forwarded parameter that does not satisfy the kind of its target is an error at the declaration; a type that does not satisfy the kind of its parameter (for a header's `&X` or `^X`, an `X` that does not), or a concept type in any storage, is reported at its origin, with a missing requirement named: the explicit argument, or the value argument an inferred type is read from; the diagnostic names the path from there to the rejecting slot |
| `@primitives$Array[T, n]` | Fixed-size value-type storage primitive: `n` contiguous elements of type `T`; built from a literal, by `fill`, or by `map`; `core` declares `Array` over it |
| `@primitives$ArrayRef[T, n]` | Fixed-size reference-type storage primitive over any `T`, with `Array`'s layout; built from a literal by `ArrayRef`, which copies values, by `ArrayRef.roaming`, which takes owners and copies values, or by `ArrayRef.refs`, which mints or copies references and may mix the two in one literal, by `fill`, whose lambda takes each position as `@primitives$I64` or a type with an implicit constructor from it, or by `map`; its elements take their root's state, may be referenced under a settled root, and are never moved out; `ArrayRef[^X, n]` is `ArrayRef[X, n]`; `core` declares `ArrayRef` over it |
| `@primitives$List[T]` | Dynamically sized value-type storage primitive over a value `T`: elements in the dynamic region behind a fixed-size handle; a copy copies every element; built empty or from a literal, which it copies; `core` declares `List` over it |
| `@primitives$ListRef[T]` | Dynamically sized reference-type storage primitive with `List`'s layout; each element place is roaming whatever the list's state, and holds a value, a roaming owner, or a reference, written `ListRef[T]`, `ListRef[^T]`, or `ListRef[&T]`; a bare reference type is an error, which the primitive reports through any header that passes it on; built empty, `ListRef(^T)` and `ListRef(&T)` included, or from a literal by `ListRef`, `ListRef.roaming`, or `ListRef.refs`, which pass elements as their `ArrayRef` namesakes do; its verbs have one overload each for `ListRef[T Type]`, `ListRef[^T #Type]`, and `ListRef[&T #Type]`; `core` declares `ListRef` over it |
| Container operations | Each container primitive has a subscript counted from 1; `@primitives$List(T)` and `@primitives$ListRef(T)` build an empty list, and `push`, `size`, `remove`, and `swapRemove` grow, measure, and shrink it; a position outside stops the program |
| Map-literal entries | A `@concepts$Map[K, V]` parameter is read only by `@primitives$List.keys`, `@primitives$List.values`, `@primitives$ListRef.values`, and `@primitives$ListRef.refValues`, each giving one entry per key by the `==` of the key type where the literal is written, grouped there and again wherever a parameter converts its keys, in the order each key first appears, with a later value in the place of the first earlier key it equals; every entry is evaluated once and taken where the literal is written, a value under an `&V` parameter passed as an `&V` element instead; `K` satisfies `Equal`, `V` for `List.values` is of kind `Type`, `List.keys` takes a `V` of either kind, and `ListRef.values` takes a `V` of either kind but never an `&` value; `ListRef.refValues` takes an `&V` parameter and mints or copies a reference per value; `core`'s `Map` and `MapRef` take a literal this way, and `MapRef.refs` builds a `MapRef` of references, and their key type satisfies `core`'s `Key`, which carries the `==` of `Equal` and requires `hash`, equal keys hashing equally |
| Range operations | A `@primitives$List` copies ranges with `appendRange`, `appendOwn`, and `copyRange`, for every element type, and `text` takes a list of `@primitives$U8`; `core`'s `List` declares `sameRange` over `Equal`, `hashRange` over `Key`, and `sort` and `sortBy` over `Ordered`; a range outside the list stops the program |
| `map` and `each` | `core` methods of the four containers that call a lambda once per element, first to last; `map` returns a container of the same sort and length holding the results, and `each` writes each element as the lambda's `this`; the lambda may also take the position, counted from 1, and a state, which the call writes before the lambda, borrows, and passes read-only to every element's call; `map` on the two arrays is built on `@primitives$Array.map` and `@primitives$ArrayRef.map` |
| Size in the type | Required for uniform stride and therefore for cheap indexing, copying, embedding, and calls |
