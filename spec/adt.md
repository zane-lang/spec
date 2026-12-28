# Zane Algebraic Data Types

This document specifies Zane's algebraic data types: the `enum` of uniform peer members, the `variant` sum mould, the body symmetry that ties `variant` to `struct`, matching a variant through the central `match` block, and enum maps.

> **See also:** [`types.md`](types.md) for value and reference types and constructors. [`syntax.md`](syntax.md) §1 and §4.7 for the surface forms. [`memory.md`](memory.md) §2.3 for the deep value copy that lets a value sum recurse, §2.10 for why a value type still cannot hold a reference-type or `&` payload, and §3.6 for the handle a boxed recursive member is represented by. [`lifetimes.md`](lifetimes.md) §1.2 for move-sources. [`generics.md`](generics.md) §7 for the uniform-stride rule. [`error-handling.md`](error-handling.md) §3.5 for `?` handlers on `match`. [`lexical.md`](lexical.md) §3 and §6 for casing and delimiters.

---

## 1. Overview

Zane separates two ideas that other languages often merge. An `enum` is a closed set of interchangeable, payloadless peers. A `variant` is a sum mould whose members each carry a payload. Keeping them distinct lets each stay simple: enums are uniform and tabulatable, variants are heterogeneous and dispatched.

- **`enum is the peer mould`.** A closed set of lowercase, payloadless peer members, all instances of one category; its representations number its members, not their payloads. Per-member data is attached externally by an enum map.
- **`variant is a sum mould`.** A value of the type it declares holds exactly one of its named members. Its body grammar is byte-for-byte identical to a `struct`; the keyword flips product into sum.
- **`The # axis applies to the sum mould`.** A plain `variant` is its value form; `#variant` is its reference form (see [`types.md`](types.md) §2.1). The `#` mark applies the same way to an `enum`.
- **`Reading a variant member is partial`.** A case may not be live, so a member read is abortable. The primary consumer is exhaustive dispatch.
- **`A variant is matched in one central block`.** A `match` block (§5) dispatches a variant on its live tag — variant matching, not pattern matching: no nested destructuring, guards, or shape tests — and must cover every case, with no default arm.
- **`Either sum may recurse`.** A recursive member is an ordinary member the compiler **boxes** — a fixed-size handle inline, payload in the dynamic region (§4). Boxing is placement, not a change of type, so both forms may lead back to themselves: in a `#variant` the boxed member **owns** its child, and in a `variant` the value owns its child outright and copies it deeply (see [`memory.md`](memory.md) §2.3). What a value sum still cannot carry is a reference-type or `&` payload.

---

## 2. Enums

An `enum` is a closed set of **interchangeable peer** members, all instances of one category — colors, brands, weekdays. It is not a sum mould but the **peer mould** — the third mould shape beside the product `struct` and the sum `variant`, declaring a **peer type**. Because its members carry no payload, a peer type has exactly as many representations as it has members, where a sum has as many as its cases' payloads summed; that payloadless uniformity, not a shared body, is what sets it apart (§2.1). Its members are lowercase, payloadless peer values, written as a flat `[ ]` list.

```zane
type Operator = enum [ add, sub, mul, div, eq, lessEq, moreEq, less, more ];

type Colors = enum [ red, green, blue ];
```

A member is written through the type name: `Colors.red`. The type is uppercase and the member is lowercase, so member selection (`Colors.red`) reads exactly like field selection (`vec.x`) and the casing rule (see [`lexical.md`](lexical.md) §3) is never broken.

Naming a member is built-in syntax that constructs a new value of the enum holding that member, with no verb or constant behind it. Each `Colors.red` is a fresh value, so a `#enum` member yields a roaming owner a program may move into a symbol or return from a constructor ([`lifetimes.md`](lifetimes.md) §1.2). A member is not a place, as no member written after a type is ([`types.md`](types.md) §3.4), so the compiler rejects `Colors.red = Colors.blue;`. Nor is a member an associated member of the enum ([`types.md`](types.md) §3.4), so no kind requires one and a generic body never names a member through `T` ([`generics.md`](generics.md) §3.8).

### 2.1 Why an enum is not a variant

The property that distinguishes an `enum` is **uniformity** — any member may stand in for any other in the same role — not structure. Enum members are peers you can iterate, ordinal-index, and build total tables over. The moment a case needs its own heterogeneous payload, it is a `variant`, not an `enum`.

Per-member associated data is attached externally through an enum map (§6), which keeps the members themselves payloadless and interchangeable. The consumers of an enum are iteration, ordinal use, total mapping, and exhaustive matching.

> **Story:** [`stories/adt.md`](../stories/adt.md#separate-enum-and-variant-keywords) — "Separate `enum` and `variant` keywords".
> **Story:** [`stories/types.md`](../stories/types.md#naming-the-last-shape-the-peer-mould) — "Naming the last shape: the peer mould".
> **Story:** [`stories/types.md`](../stories/types.md#a-type-carries-associated-constants-functions-and-aliases) — "A type carries associated constants, functions, and aliases".

### 2.2 Enum constructors

An enum may declare constructors like any other type ([`types.md`](types.md) §3.1). An enum constructor returns one of the enum's members; an enum has no fields, so its constructor uses no `init{ }` and is always positional, never a field constructor ([`types.md`](types.md) §3.3).

```zane
type Colors = enum [ red, green, blue ];

Colors() => Colors.red;
Colors.background() => Colors.blue;

base Colors();                // base : Colors, holding red
shade Colors.background();    // shade : Colors, holding blue
```

A named enum constructor's name differs from every member of the enum ([`types.md`](types.md) §3.4), so `Colors.background` names a constructor and `Colors.red` a member. Naming a member stays built-in syntax with no verb behind it (§2); an enum constructor is a declared verb that returns a member.

> **Story:** [`stories/types.md`](../stories/types.md#every-mould-gets-constructors) — "Every mould gets constructors".

---

## 3. Variants

A `variant` is a **sum mould**. A value of the type it declares holds **exactly one** of the variant's named members at a time. The body uses `{ }` brackets with `;`-terminated members, each a lowercase member name followed by its payload type — the same grammar a `struct` uses.

A plain `variant` is a **value** sum: copied on assignment and transitively value. A `#variant` is a **reference** sum: it has identity, and may hold reference-type and `&` payloads. **Both may recurse** (§4); what separates them there is not whether the recursive child is allowed but what owning it means:

```zane
type Countdown = variant  { done Unit; more Countdown; }   // legal: `more` is a boxed member the value owns
type Chain     = #variant { done Unit; more Chain; }       // legal: `more` is a boxed owning member
```

A `Countdown` is copied whole, so copying one allocates and copies every node beneath it (see [`memory.md`](memory.md) §2.3), and two `Countdown` values never share a node. A `Chain` has identity and is **moved** rather than copied, and its boxed member owns the child it holds. The choice between them is therefore the ordinary value/reference choice, made on the ordinary grounds, and recursion does not force either choice.

> **Story:** [`stories/adt.md`](../stories/adt.md#a-value-sum-may-recurse) — "A value sum may recurse".

The `#` on `Expr` below gives the nodes identity and makes them movable rather than copyable. Its `String` payloads are value types and do not require the reference form. Its `op Operation` payload does: `Operation` is a reference type, and a value sum may not carry one (see [`memory.md`](memory.md) §2.10). Recursion itself would be legal in either form.

```zane
type QualifiedIdent = struct { packageName String; member String; }
type Operation = #struct { left Expr; right Expr; op Operator; }

type Expr = #variant {
    intLit String;
    floatLit String;
    strLit String;
    boolLit Bool;
    ident String;
    qualifiedIdent QualifiedIdent;
    op Operation;
    flip Expr;
    parenthesized Expr;
    funcCall FuncCall;
    funcLambda FuncLambda;
    methLambda MethLambda;
}
```

`left`, `right`, `flip`, and `parenthesized` are ordinary **owning** members: an `Operation` owns the two `Expr` nodes it holds, and an `Expr.flip` owns the `Expr` under it. Every one of them leads back to `Expr`, and the compiler boxes each of `Expr`'s payloads that does, so every type here stays finite and `left` and `right` are inline `Expr` values (§4). No `&` appears, and none is required.

Reading a member of a variant value is **partial**: the case may not be the live case. A member read is therefore an **abortable** access (`?` / `??`, see [`error-handling.md`](error-handling.md)). A variant member projection is not a reference source: a payload is always roaming, because the variant may stay alive while its live case changes and the old payload disappears ([`memory.md`](memory.md) §2.8.1). Code that needs durable access takes a reference to the whole reference variant and performs the case read through that reference when needed (see [`memory.md`](memory.md) §2.8). The primary consumer of a variant is the exhaustive `match` block (§5). A single-payload case, once bound, behaves as its payload, so a binder of the `intLit` case is a `String` and reaches the members of `String` directly.

> **Story:** [`stories/adt.md`](../stories/adt.md#a-variant-payload-is-not-a-guest-source) — "A variant payload is not a guest source".

### 3.1 The struct/variant symmetry

A `struct` and a `variant` share one declaration body. The keyword flips four properties in lockstep. "Interchangeable" applies to the *declaration*, not to consuming code: construction and reads differ between the two.

| | `struct { a A; b B; }` (product) | `variant { a A; b B; }` (sum) |
|---|---|---|
| Meaning | has `a` **and** `b` | has `a` **or** `b` |
| Construct | a constructor sets **all** members with `init{ }` | naming a case supplies **exactly one** payload (§3.2); a constructor returns such a case (§3.3) |
| Read `e.a` | total — always an `A` | partial — abortable, an `A` only if `a` is live |
| Layout | room for every member | room for its widest case, plus a record of which case is live |

> **See also:** [`types.md`](types.md) §2.5 for the same relationship from the struct side.

> **Story:** [`stories/adt.md`](../stories/adt.md#one-body-product-or-sum) — "One body, product or sum".

### 3.2 Constructing a variant

A variant value is built by **naming a case and supplying its payload**: `Expr.intLit("5")` selects the `intLit` case, gives it its payload, and produces an `Expr` with that case live. The form is `<Variant>.<case>(payload)` — `Expr` is the type (uppercase) and `.intLit` the case (lowercase), the same `Type.member` selection that names an `enum` member (§2). A case carries **exactly one** payload type (§3), so the form takes **exactly one** argument.

Each case is an associated function that the compiler declares for the variant ([`types.md`](types.md) §3.4): `Expr.intLit` takes a `String` and returns an `Expr`. It is public whatever the case's name, since a `match` must name every case (§5.2). A `struct` is built by a constructor that sets every field with `init{ }` (see [`types.md`](types.md) §3); a variant has cases, not fields, so its compiler-declared functions build it by selecting one case. That is the construction half of the struct/variant symmetry (§3.1): one body grammar, opposite construction.

The form is an ordinary **expression** of the variant type, legal wherever a value is — an initializer, a `return`, a call argument, or the payload of another case form. It yields the whole variant, so a variable built this way holds the variant type, not a per-case type:

```zane
e Expr = Expr.intLit("5");  // e is an Expr, intLit live
e Expr.intLit("5");         // shorthand: the instantiation form (syntax.md §1.1), e is still an Expr
```

The two lines declare the same variable with the same value. The `.intLit` chooses which case is live; it does not narrow the variable, because the value it produces is the variant. A case is never a type of its own: `Expr.intLit` is lowercase, so it names a function and never stands in a type position.

The payload argument sits at a positional **coercion site** (see [`types.md`](types.md) §4.2), so an applicable `implicit` constructor is inserted there exactly as at any other call argument.

A payload that is itself a constructed value — a `struct` or another variant — is built on its own and passed in. Construction **nests**; it never dots through:

```zane
e Expr.op(Operation.fromParts(a, b));         // build the Operation payload, then wrap it
e Expr.qualifiedIdent(QualifiedIdent{ packageName; member; });
```

Naming a case takes its payload whole; to reach a nested case, write another case form for the payload. There is no `Expr.op.fromParts(...)` reaching into a payload's own construction, and no `Outer.a.b(...)` chaining through one case into another — the mirror, on the construction side, of matching one level and going no deeper (§5.3).

An `enum` member is the payloadless degenerate of the same form: `Colors.red` constructs a member that carries no payload, so it is written with no argument list (§2). A payload-carrying case is called; a payloadless one is named.

A recursive `#variant` case carries an **owning** payload (§4), so it is constructed like any other owning value: `Expr.flip(inner)` takes an `Expr`, and its argument must be a move-source (see [`lifetimes.md`](lifetimes.md) §1.2). A constructor result is one, so a whole tree may be written as a single nested expression:

```zane
program Expr = Expr.op(Operation(Expr.intLit("3"), Expr.intLit("2"), Operator.add));
```

No reference source is needed anywhere, because no reference is involved: each case takes ownership of the node it is given.

A recursive **value** sum is built the same way on the surface and needs even less: its payload is copied, not moved, so any expression of the payload type will do and the move-source rule never comes up. `Countdown.more(n)` deep-copies `n` into the new node's boxed payload (see [`memory.md`](memory.md) §2.3), leaving `n` untouched and independently usable.

```zane
two Countdown = Countdown.more(Countdown.more(Countdown.done(Unit())));
three Countdown = Countdown.more(two);  // legal: `two` is copied, and is still a usable `Countdown` afterwards
```

**One surface, one mechanism.** The `Type.member(args)` form — in both its long (`e Expr = Expr.intLit("5")`) and short (`e Expr.intLit("5")`) declaration — is the surface every associated function uses (see [`types.md`](types.md) §3.4): `v Vector2.diagonal(Float(3.0))` reads and declares just like `e Expr.intLit("5")`. A case is an associated function the compiler declares, and a named constructor one a package declares, so a named constructor's name differs from every case of its type (§3.3).

> **Story:** [`stories/adt.md`](../stories/adt.md#naming-a-case-not-calling-a-constructor) — "Naming a case, not calling a constructor".
> **Story:** [`stories/types.md`](../stories/types.md#a-type-carries-associated-constants-functions-and-aliases) — "A type carries associated constants, functions, and aliases".

### 3.3 Variant constructors

A variant may declare constructors like any other type ([`types.md`](types.md) §3.1). A variant constructor returns a case of the variant, which its body builds by naming the case (§3.2); a variant has cases, not fields, so its constructor uses no `init{ }` and is always positional, never a field constructor ([`types.md`](types.md) §3.3).

```zane
type Countdown = variant { done Unit; more Countdown; }

Countdown() => Countdown.done(Unit());
Countdown.once() => Countdown.more(Countdown.done(Unit()));

start Countdown();          // start : Countdown, with done live
one Countdown.once();       // one : Countdown, with more live
```

A named variant constructor's name differs from every case of the variant ([`types.md`](types.md) §3.4), so `Countdown.once()` calls the declared constructor and `Countdown.more(n)` the case the compiler declares.

> **Story:** [`stories/types.md`](../stories/types.md#every-mould-gets-constructors) — "Every mould gets constructors".

---

## 4. Recursion and Storage

A recursive type's *values* are finite. Every `Countdown` bottoms out at `done`, every expression tree ends in leaves, and no program builds an infinitely deep one. Finite values do not make an inline layout possible, and it is worth being explicit about why, because finite values and a finite layout are easy to conflate.

**Layout is fixed per type, and it is fixed before any value exists** (see [`foundations.md`](foundations.md) §5). The question inline placement has to answer is therefore not how deep some particular value goes, but the single stride that fits every value of the type at once. For

```zane
type Countdown = variant { done Unit; more Countdown; }
```

an inline `more` would require the storage for a `Countdown` to contain the storage for a whole `Countdown`, which contains another, and so on: `size(Countdown) = tag + size(Countdown)`, an equation with no finite solution. Nor can a stride be taken from the deepest value, because there is no deepest value — one `Countdown` holds three nodes and the next holds three million, and uniform stride requires both to be the same size (see [`generics.md`](generics.md) §7). The leaf terminates a *value*; it does not terminate the type's size equation. Inline recursion would be available only in a language whose values carry runtime-varying sizes and whose containers stride variably, which is precisely what fixed layout gives up in order to make indexing and embedding direct.

A recursive variant payload is therefore **boxed**: it stays an ordinary member of its declared type, and the compiler represents it as a fixed-size **handle** stored inline whose payload occupies the enclosing scope's dynamic region — the representation a `List`'s backing store already uses (see [`memory.md`](memory.md) §3.6). An `Expr` is then a tag beside either a handle or a `String`, and an `Operation` holds two `Expr` values and an `Operator` inline; those footprints are finite, so the recursion terminates.

```zane
type Operation = #struct { left Expr; right Expr; op Operator; }
type Expr = #variant { op Operation; intLit String; }

program Expr = Expr.op(Operation(Expr.intLit("3"), Expr.intLit("2"), Operator.add));
```

- **A recursive member owns its child.** `left` and `right` own the `Expr` nodes they hold, and those nodes are destroyed when the `Operation` is. In a reference type that ownership is held by **owners**: the structure is an ownership tree, rooted wherever its outermost node is owned — a local, a field, or a container slot — and it is moved and destroyed whole, like any other ownership subtree (see [`lifetimes.md`](lifetimes.md) §1.2). In a value type it is ordinary value ownership: the tree is copied when the value is copied and freed when the value dies (see [`memory.md`](memory.md) §2.3).
- **A boxed payload breaks a cycle, and a payload may be boxed off one.** The graph this rule reads is one of **owning** edges — members that store an instance of their type, inline or boxed. An `&` member is not one of them: a reference is fixed-size storage whatever it points at, so a cycle closed through `&` needs no boxing and never triggers this rule. Nor is an `Array` or `ArrayRef` of no elements, which stores no instance of its element type. A list's elements are owning edges for every other purpose ([`lifetimes.md`](lifetimes.md) §1.10), but this rule does not follow them: they lie in the list's backing store behind a fixed-size handle ([`memory.md`](memory.md) §3.6), so a cycle through a list already has a finite layout. A variant's case payload **MUST** be boxed when its declared type can lead back to the variant along owning edges, because no finite inline layout exists for it. A field **MUST** be boxed when its declared type can lead back to the enclosing type along owning edges that pass through no such payload; such a cycle runs through fields alone, so its types have no finite value, and boxing its fields only gives them a layout. Every other member on a cycle is inline, since a boxed payload on the cycle already gives each type a finite size. The rule reads only the declarations and the kind of each member, so nothing depends on declaration order or on choosing where to cut the cycle: above, `Expr.op` is boxed, `Operation.left` and `Operation.right` are inline `Expr` values, and every type on the cycle has a finite, statically known size. Off a cycle, an implementation **MAY** box a variant's case payload or inline it as it judges best. Inline is the ordinary choice, but a sum whose widest case dwarfs its common ones is the case an implementation may want to place out of line, and nothing here forecloses that. A field off a cycle is always inline, so a settled owner's fields stay beside it ([`memory.md`](memory.md) §4.1). The choice is made per type, not per instance, so every value of a type is still the same size and uniform stride holds (see [`generics.md`](generics.md) §7); and a program cannot observe which was chosen, because placement is not a language-visible property (see [`memory.md`](memory.md) §3.5), no operator exposes a type's footprint, and `@primitives$toBytes` gives a boxed payload's own bytes in the place of its handle ([`kernels.md`](kernels.md) §4.2).
- **A generic cycle may not grow its arguments.** Boxing makes each type on a cycle finite, so it needs the cycle to come back to a type it has already met. A generic type that leads back to itself with a parameter inside a larger argument, as `Grow[T]` holding `Grow[Array[T, 2]]`, would need a new type at every step and is ill-formed by the growing-argument rule ([`generics.md`](generics.md) §2.4).
- **Nothing is written to request boxing.** The programmer writes `op Operation`; the compiler boxes that payload because inline placement is impossible, exactly as it places list elements out of line. There is no `Box[T]` type and no marker, because placement was never a language-visible property (see [`memory.md`](memory.md) §3.5).
- **Both kinds may recurse.** A recursive value type is legal, because a box is placement rather than a reference-type field. The body syntax is symmetric across all four kinds, and so is recursion: `#` determines identity, aliasing, and copy-versus-move, but not whether a type may contain itself. What a copy of a recursive value costs, and why it shares no node with its original, is the deep-copy rule (see [`memory.md`](memory.md) §2.3).
- **`&` is for aliasing, not for recursion.** A reference expresses non-owning access — a parent back-pointer, a symbol table naming nodes, a genuine graph edge — and a cycle of references is a shape ownership could not express in the first place. An `&` member follows the ordinary reference rules — it must be assigned from a reference source ([`memory.md`](memory.md) §2.8) naming an owner whose scope outlives the scope of the member's root symbol, and every later store of the containing value repeats that check ([`lifetimes.md`](lifetimes.md) §1.1); an owning member, boxed or not, is subject to neither. The owning edges this section describes are also the edges that walk finds an `&` along ([`lifetimes.md`](lifetimes.md) §1.10).

Boxing carries costs, all of them the price of the child actually being owned. Reaching a boxed child costs one indirection, which recursion cannot avoid. Moving a roaming reference-type node copies its handles and leaves its boxed descendants where they are; an escape out of the scope that holds them must leave every one in a scope that lives as long as the destination, and where the compiler did not allocate them there to begin with, relocating them costs time proportional to the tree rather than to its root (see [`memory.md`](memory.md) §3.5) — the same price a `List` pays for its backing store. A recursive **value** type pays that cost more often, because it is copied rather than moved — but only where a copy actually happens. Binding an existing **place** into another slot walks and reallocates the whole structure. Building a fresh one does not: a non-place result is constructed directly in its eventual destination, recursively, so `Countdown.more(Countdown.more(Countdown.done(Unit())))` builds each node once where it will live rather than copying each completed prefix into the next (see [`memory.md`](memory.md) §2.3). Passing one to a parameter does not either, since a value-type parameter is a read-only borrow (§2.9). The O(structure) case is the case that reads like a copy: `b Countdown = a`, or a field, container, or return store whose source is an **existing** value. A store whose source is a fresh non-place result constructs in place instead and costs nothing extra, returns included. Where a tree is large and shared handling is wanted, use the reference form.

> **Story:** [`stories/adt.md`](../stories/adt.md#recursion-through-hosting-not-) — "Recursion through hosting, not `&`".
> **Story:** [`stories/adt.md`](../stories/adt.md#a-value-sum-may-recurse) — "A value sum may recurse".
> **Story:** [`stories/memory.md`](../stories/memory.md#one-box-per-cycle-and-a-first-block-of-four-elements) — "One box per cycle, and a first block of four elements".

---

## 5. Matching a Variant

A `variant` is consumed by a **`match` block**: one central place that lays out every case and dispatches on the live tag. It is Zane's single construct for consuming a variant. A `match` produces the selected arm's value and may appear anywhere an expression is legal, including an initializer, return expression, or call argument.

```zane
result String = match (e) {
    x strLit                   => x;
    [intLit, floatLit]         => "number";
    x [ident, qualifiedIdent]  => nameOf(x);
    b op                       => render(b);
    [boolLit, flip, parenthesized, funcCall, funcLambda, methLambda] => "other";
}

console!print(match (e) {
    x strLit                   => x;
    [intLit, floatLit]         => "number";
    [boolLit, ident, qualifiedIdent, op, flip, parenthesized, funcCall, funcLambda, methLambda] => "other";
});
```

> **See also:** [`syntax.md`](syntax.md) §4.7 for the surface grammar.

### 5.1 The block and its arms

The parenthesized scrutinee is followed by a `{ }` block of **arms**. An arm is an optional binder, a case selector, and a body, which is either `=> expr` followed by a `;` or a `{ }` block, whose closing brace ends the arm as it ends a statement ([`lexical.md`](lexical.md) §6.3):

```zane
[binder] selector => expr ;
[binder] selector { statements }
```

- **Optional binder.** `x strLit => body` binds the payload as `x`; a bare `strLit => body` handles the case without binding. A binder never shadows ([`lexical.md`](lexical.md) §4.5). A scrutinee written as a symbol stays visible, so an arm's binder never takes that symbol's identifier, while two arms may bind the same identifier. An arm head reads exactly like a declaration `x VarType`, with the `Expr.` supplied by the scrutinee — the casing rule (see [`lexical.md`](lexical.md) §3) carries it with no new syntax.
- **Selector.** A single case name (`strLit`) or a `[ ]` group of `,`-separated case names (`[intLit, floatLit]`), written bare like an enum member.
- **Binder type.** A single-case binder behaves as that case's payload (§3). A `[ ]` group is **shorthand for one arm per listed case**: `x [ident, qualifiedIdent] => body` expands to `x ident => body;` and `x qualifiedIdent => body;`, each binding `x` at *its own* case's payload. A single case and a group are therefore the same mechanism — a group is just the arm written once. The bracket is a **case selector, not a type**: no anonymous sub-variant is formed, so every type stays named (see [`types.md`](types.md) §1). Because the binder is always a case's payload, it never stands for the whole variant; when an arm needs the variant itself, it names the scrutinee, which stays in scope.
- **Body.** `=> expr;` is shorthand for `{ return expr; }`; a larger arm uses a `{ }` block body, which takes no `;` after its brace. An arm's body is a body, as a verb's is, not a block argument, so a `return` in it gives the arm's value rather than leaving the verb around the `match`, and an `abort` in it aborts the `match` (§5.4).
- **One result type.** All arms share one return type, which is the type of the `match`.

Because a group is just its arms written once, its cases need not share a payload type. Each expanded arm is checked independently against its own case's payload, so an operation on the binder — `nameOf(x)` above — must resolve for every grouped payload, ordinarily by being overloaded across them. A grouped arm that only ever needs the whole variant simply omits the binder and reads the scrutinee. Zane has no interfaces or constraints over arbitrary types, so a binder shared across *differing* payloads is useful exactly where such an overload family exists, and a heterogeneous "everything else" group is normally left unbound.

A binder names its payload for the whole arm, so an arm with a binder **MUST NOT** write a place that overlaps its scrutinee ([`memory.md`](memory.md) §2.9.1), other than through the binder itself. It neither assigns to the scrutinee nor makes it the subject of a `!` call: either may change the case and destroy the payload the binder still names. A write through the binder changes the payload in place and leaves the case alone.

```zane
power Int = match (slot) {
    e full {
        e!tune();                     // legal: writes the payload in place
        slot = Slot.empty(Unit());    // ILLEGAL: destroys the payload e names
        return e.power;
    }
    empty => Int(0);
}
```

A scrutinee may also be an `enum` rather than a `variant`. Its members are payloadless, so each arm is a bare member (or `[ ]` group) with no binder; this is the enum's exhaustive-matching consumer (§2.1).

> **Story:** [`stories/adt.md`](../stories/adt.md#the-group-is-sugar-not-a-widening) — "The group is sugar, not a widening".
> **Story:** [`stories/adt.md`](../stories/adt.md#a-match-parenthesizes-its-scrutinees-and-a-block-arm-ends-on-its-brace) — "A `match` parenthesizes its scrutinees, and a block arm ends on its brace".
> **Story:** [`stories/memory.md`](../stories/memory.md#a-call-may-not-write-what-it-borrows) — "A call may not write what it borrows".

### 5.2 Exhaustive, with no default arm

Every case **MUST** be covered by exactly one arm, singly or inside one `[ ]` group. The block lowers to an O(1) runtime **tag jump**; if the scrutinee's static type is already a single case (`Expr.strLit`), that arm is chosen statically with no jump.

There is **no default or wildcard arm**. A catch-all carries no case information — it covers only "every case not matched above" — and that set is implicit and unstable: adding a case to the variant, or editing another arm, silently changes it, so a newly added case could vanish into the default unhandled. Requiring every case to be named makes adding a case to the variant a compile-time error at every `match` until the case is placed. If several cases share an arm, name them in a `[ ]` group; there is no shorthand for "the rest."

> **Story:** [`stories/adt.md`](../stories/adt.md#variants-deserve-a-central-place) — "Variants deserve a central place".

### 5.3 Variant matching, not pattern matching

A `match` dispatches on a variant's **tag**, not on the **shape** of its payload. It selects which case is live and binds the payload whole. It does **not** reach into nested variants, destructure a `struct`, test literals, or apply guards — the operations ML-family *pattern matching* bundles together. To act on a nested case, `match` again on the payload. Bracket-grouping selects a **set of tags**; it is never a step toward matching shape.

> **Story:** [`stories/adt.md`](../stories/adt.md#variants-not-patterns) — "Variants, not patterns".

### 5.4 Abort flows through

If a chosen arm's body is abortable, the whole `match` is abortable and takes a `?` (or `??`) handler like any abortable expression. Abortability is not introduced or swallowed by `match`; it flows through.

```zane
result Int = match (token) {
    x number => parse(x);
    x symbol => lookup(x);
} ? msg {
    console!print(msg);
    resolve Int(20);
}
```

> **See also:** [`error-handling.md`](error-handling.md) §3.5 for the `?` integration.

### 5.5 Operations stay open

A variant's cases are fixed at its definition, but operations over it are open. Because every case is visible, any package may write its own function that matches an imported variant:

```zane
String render(e Expr) => match (e) { ... }
```

The type is closed; the operations are open.

### 5.6 Matching several scrutinees

A `match` may take **several scrutinees**, written as a comma-separated list inside its `( )`. Each arm then gives one selector per scrutinee position, in order and comma-separated, and the block dispatches on all the tags jointly.

```zane
type State = enum [ idle, running, paused ];
type Event = enum [ keyPress, timeout, reset ];

newState State = match (state, event) {
    [idle, running, paused], keyPress => State.running;
    running,                 timeout  => State.paused;
    [idle, paused],          timeout  => State.idle;
    [idle, running, paused], reset    => State.idle;
}
```

- **A list, not a tuple.** The scrutinees are independent values matched together, not a product value taken apart. The `( )` delimits the list, as it delimits an argument list, and builds no value: Zane has no tuple for `(state, event)` to form, so the arms select tags and never destructure a shape (§5.3).
- **Per-position selectors.** Each arm carries one `[binder] selector` per scrutinee, in order. A `[ ]` group's commas sit inside its brackets and the position commas sit outside them, so the two never collide.
- **Cross-product exhaustiveness.** Every combination of cases **MUST** be covered, with no default. Because there is no wildcard, a "regardless of `state`" arm names every state in a `[ ]` group; adding a case to either variant is a compile-time error until the new combinations are placed.

> **Story:** [`stories/adt.md`](../stories/adt.md#variants-deserve-a-central-place) — "Variants deserve a central place".
> **Story:** [`stories/adt.md`](../stories/adt.md#a-match-parenthesizes-its-scrutinees-and-a-block-arm-ends-on-its-brace) — "A `match` parenthesizes its scrutinees, and a block arm ends on its brace".

---

## 6. Enum Maps

An enum map attaches **uniform external data** to an enum's members. It is a package-scope, exhaustive, **access-only** declaration — there is no value form, like a method — and it is read field-style with `.`.

```zane
Colors.colorName String {
    red = "Red";
    green = "Green";
    blue = "Blue";
}

Colors.red.colorName   // "Red" — a String value
```

The form is `<Enum>.<property> <VarType> { member = value; ... }`. Its body pairs an enum member with a value for each entry, so it is a `{ }` body with `;`-terminated entries like every other such form ([`lexical.md`](lexical.md) §6.1) — the `enum` body it ranges over is a flat list of bare members and keeps `[ ]`. The declaration names the property where it is read, and reserves **no keyword**, so `Map` and `Dict` stay free for a future dictionary type. The property is read on a member, not on the enum, so it is no associated member of the enum ([`types.md`](types.md) §3.4); its name still differs from every associated member of the enum, since both are declared under the enum's name.

A value entry sits at a **coercion site** (see [`types.md`](types.md) §4.2): the header declares the property's type and each entry fills it, so an applicable `implicit` constructor is inserted there.

- An enum map is **not a passable value**. The mapping is static, so there is nothing to dispatch over; only its *result* is a value. A genuinely dynamic `Colors → String` transform is a lambda (`[String|Colors]`), not a map.
- Enum maps belong to enums specifically — uniform peers paired with uniform external data. A `variant` would never want one, because its data is intrinsic to each case.

> **Story:** [`stories/adt.md`](../stories/adt.md#payloadless-peers-keep-their-data-outside) — "Payloadless peers keep their data outside".
> **Story:** [`stories/types.md`](../stories/types.md#no-exception-for-the-bare-literal) — "No exception for the bare literal" explains why an entry here is a coercion site.
> **Story:** [`stories/lexical.md`](../stories/lexical.md#the-enum-map-takes-braces) — "The enum map takes braces" explains why this body moved from `[ ]` to `{ }`.

---

## 7. Language Comparisons

### 7.1 Difference summary

| Difference | Rust / OCaml | Zane |
|---|---|---|
| Enum vs. sum type | a single construct (`enum` / variant type) serves both payloadless constants and payload-carrying alternatives | two distinct constructs: `enum` for uniform peers, `variant` as the sum mould |
| Payloadless constants | a degenerate case of the sum type | a first-class `enum`, kept uniform and tabulatable |
| Per-member data | attached by writing a payload on a case | attached externally by an enum map, keeping members interchangeable |
| Matching model | **pattern matching**: an arm dispatches on the tag *and* destructures shape — nested patterns, tuple/record/literal patterns, guards | **variant matching**: an arm dispatches on the tag only and binds the payload whole; `match` again to go deeper (§5.3) |
| Match arms | dedicated pattern-match arm syntax | a central `match` block of tag arms, each `=> expr;` or a `{ }` block; a `[ ]` group shares one arm across several cases |
| Default arm | `_` wildcard absorbs unlisted cases | no default; every case is named, so adding a case is a compile error until placed (§5.2) |
| Multiple scrutinees | matched as a tuple pattern | a parenthesized comma list of scrutinees, matched jointly on tags — no tuple, so no shape destructuring (§5.6) |

### 7.2 Zane vs. Rust

Rust's `enum` is a sum type: payloadless variants and payload-carrying variants are the same construct, and matching is pattern matching — arms destructure shape, nest, and guard.

**Rust:**
```rust
enum Color { Red, Green, Blue }            // payloadless
enum Expr { IntLit(String), Flip(Box<Expr>) }  // payload-carrying
```

**Zane:**
```zane
type Colors = enum [ red, green, blue ];   // uniform peers
type Expr = #variant { intLit String; flip Expr; }   // recursive sum: reference type
```

| Difference | Rust | Zane |
|---|---|---|
| One keyword vs. two | `enum` covers both roles | `enum` for peers, `variant` for sums |
| Iteration / total tables | available, but mixed with payload cases | first-class on `enum`, whose members stay payloadless |
| Recursive boxing | `Box<T>` written on the recursive field | nothing written: the recursive member is an ordinary member the compiler boxes (§4) |
| Match | pattern matching (destructures shape, nests, guards) | variant matching (tag only; no nesting or guards) |

> **Story:** [`stories/adt.md`](../stories/adt.md#separate-enum-and-variant-keywords) — "Separate `enum` and `variant` keywords".

---

## 8. Summary

| Concept | Rule |
|---|---|
| `enum` | The **peer mould**: a closed set of lowercase, payloadless peer members in a `[ ]` list; naming a member, `Type.member`, is built-in syntax that constructs a new value, so a `#enum` member is a move-source; a member is not an associated member and is never assigned to; representations number its members, not a sum mould |
| Enum constructor | A declared verb that returns a member; a named one's name differs from every member |
| `variant` | Sum mould; a value holds exactly one named member at a time; `{ }` body with `;`-terminated `member FieldType` entries, identical to a `struct` body |
| Variant construction | `Variant.case(payload)` calls the associated function the compiler declares for the case, public whatever its name, and yields the whole variant; a case is never a type of its own; a variant may also declare constructors, each returning a case; an expression legal anywhere; the shorthand `e Variant.case(payload)` is the instantiation form and still declares `e` at the variant type; payloads compose by nesting, never by dotting through a case; a payloadless `enum` member is the argument-less degenerate, built-in syntax that constructs a new value; shares its `Type.member(args)` surface and its mechanism with a named constructor ([`types.md`](types.md) §3.4), so a named constructor's name differs from every case |
| Variant member read | Partial and therefore abortable; a single-payload case behaves as its payload once bound |
| struct/variant symmetry | One body grammar; the keyword flips meaning, construction, read totality, and layout; the `#` modifier picks value versus reference |
| `#variant` / `#enum` | `#variant` is the sum mould's reference form (identity, aliasable, moved); `#enum` is a reference cell holding a tag; the `#` modifier applies uniformly |
| Recursion | A recursive member is a member the compiler boxes — a fixed-size handle inline, payload in the dynamic region — so a recursive type owns its children; boxing is written nowhere and is available to **both** kinds: a `#variant`/`#struct` owns its children and is moved, a `variant`/`struct` owns its children and deep-copies them; a generic type may not lead back to itself with a parameter inside a larger argument ([`generics.md`](generics.md) §2.4) |
| Variant storage | `variant` is the sum mould's value form, laid out inline apart from any boxed member; `#variant` is its reference form, carrying a tag, and is placed by the reference-type rules |
| `match` block | Expression legal in any expression position; `match (scrutinee) { [binder] selector => expr; [binder] selector { ... } ... }`; one result type; runtime tag jump; static narrowing selects the arm at compile time; abort flows through with `?` |
| Match arm | `[binder] selector => expr;` or `[binder] selector { ... }`, whose brace ends the arm with no `;`; binder optional and never shadows; selector is a case or a `[ ]` group of cases; a `[ ]` group is shorthand for one arm per case, each binding its own case's payload; the bracket is a selector, not a type; for the whole variant an arm reads the scrutinee |
| Exhaustiveness, no default | Every case covered by exactly one arm, singly or in a `[ ]` group; no wildcard, so adding a case is a compile error until placed |
| Variant matching, not pattern matching | `match` dispatches on the tag and binds the payload whole; no nested destructuring, guards, or shape tests |
| Multiple scrutinees | `match (a, b) { sel, sel => expr; ... }`; a comma list in `( )`, never a tuple; one selector per position; cross-product exhaustiveness, no default |
| Open operations | The variant is closed; any package may match it in its own function |
| Enum map | Package-scope, exhaustive, access-only `<Enum>.<property> <VarType> { member = value; ... }`; read field-style; not a passable value |
