# Zane Packages

This document specifies Zane's package model: how a project's directories form packages, a project's library and its shelves, package declarations, imports, member access, visibility, package-scope state, the program and test packages that start a build, and subpackages. Manifests, fetching, and version pinning live in [`dependencies.md`](dependencies.md).

> **See also:** [`lexical.md`](lexical.md) for identifier formation and leading-`_` privacy. [`functions.md`](functions.md) for methods and functions. [`dependencies.md`](dependencies.md) for package identity, manifests, and the dependency graph. [`syntax.md`](syntax.md) §1.5 and §8 for `import`, `package`, and `$` syntax.

---

## 1. Overview

Zane packages are directory-defined namespaces and compilation units that contain every type, function, constant, and other package-scope declaration in the language.

- **`Three kinds of package`.** A project's packages live in three directories beside its manifest: its library in `lib/`, program packages in `bin/`, and test packages in `test/`.
- **`The directory names the package`.** Every source file of a library or program package declares the name of the directory that holds it, so that a file copied or moved into the wrong package is detected; every test package's files declare `package test` (§7.1).
- **`One compilation unit`.** All source files in a package compile together without source-order dependencies.
- **`A library is made of shelves`.** A project's library is the shelves in its `lib/`, the packages other projects use directly. A project's shelves import one another; a shelf may hold subpackages that only it imports.
- **`An import names where a package comes from`.** An import of another project's shelf names that project's library first, as in `import std.core$`; a package of the file's own project is named alone.
- **`The import form is the spelling`.** An import makes members of one package available to one source file, written in the form the import gives them — qualified, aliased, or bare.
- **`One spelling per entity`.** The spelling an import gives an entity is the only way the file may write that entity.
- **`No implicit packages`.** A file's own package is established by its `package` declaration and its members remain unqualified. Every other package, `core` included, requires an import.
- **`No hidden ambient state`.** Packages expose immutable constants and verbs; time-varying state lives in values.
- **`Programs, plugins and tests start a build`.** A program, plugin, or test package is the root of its build. A program or test package declares `main`; a plugin package declares none and builds a dynamic library that a host loads (§8).
- **`Exports are entry points`.** A package-scope lambda marked `export "cName"` is a C function a host may call. Like `main`, it receives capabilities as capability parameters, which its C function leaves out, and only a root package's entry points call it (§8.2, §8.4).

---

## 2. Projects and Packages

### 2.1 A project's packages live in `lib/`, `bin/`, and `test/`

A **project** is the directory that holds a `zane.coda` manifest ([`dependencies.md`](dependencies.md) §2.1). Its packages live in three directories beside the manifest:

- `lib/` holds the project's **library**: the packages it offers for other projects to use. Each directory directly in `lib/` is a **shelf**, and a shelf may hold subpackages (§2.3). A shelf or a subpackage is a **library package**.
- Each directory directly in `bin/` is a **program package**, the entry point of one program (§6), or a **plugin package**, which builds a dynamic library for a host to load (§8). A `bin/` package that declares `main` is a program package; one that declares no `main` is a plugin package.
- `test/` holds the project's **test packages** (§7).

```zane
geometry/
  lib/
    math/            package math
    _shaders/        package _shaders
    gui/             package gui
      opengl/        package opengl
  bin/
    viewer/          package viewer
  test/
    math/            package test
  zane.coda
```

A project whose `lib/` holds no shelf has no library. Another project reaches a library under the key its manifest gives the dependency ([`dependencies.md`](dependencies.md) §2.1), and its imports name the library's shelves through that key (§3.1).

A package's source files are the `.zn` files directly in its directory. A package may also hold C code, which [`ffi.md`](ffi.md) §2.1 specifies. A `.zn` file directly in `lib/`, `bin/`, or `test/` is a compile-time error, as is a `.zn` file in a subdirectory of a program package. A project holds at least one library or program package.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-projects-packages-move-into-lib-bin-and-test) — "A project's packages move into `lib/`, `bin/` and `test/`".
> **Story:** [`stories/packages.md`](../stories/packages.md#an-import-names-its-dependencys-library-and-a-library-holds-shelves) — "An import names its dependency's library, and a library holds shelves".

### 2.2 A package is named by its directory

A library or program package's name is the name of its directory, in camelCase under [`lexical.md`](lexical.md) §3. A shelf's name may begin with `_`, which makes the shelf private to its project (§4.4). Every test package's name is `test` (§7.1).

A project reaches a dependency's shelf under the shelf's own name, after the key its manifest gives the dependency's library (§3.1, [`dependencies.md`](dependencies.md) §8).

The names within one project are kept apart:

- No library package is named `test`.
- A program or plugin package's name does not begin with `_`.
- A subpackage's name differs from every shelf's name of its project, and does not begin with `_`.

A violation is a compile-time error. A subpackage's name may equal a dependency's shelf's name, since their import paths differ (§3.1).

A program or plugin package may share its name with a shelf of its project: `bin/viewer/` may hold the program of the shelf `lib/viewer/`. The two are separate packages with separate declarations. No package imports a program or plugin package (§4.3), so `import viewer` names the shelf in every file, the program's own files included:

```zane
package viewer;

import viewer;        // the shelf `lib/viewer/`

type Options = struct { verbose Bool; }   // the program's own `Options`

Unit show(options viewer$Options) {       // the shelf's `Options`
	// ...
}
```

> **Story:** [`stories/packages.md`](../stories/packages.md#a-program-may-share-its-name-with-a-shelf) — "A program may share its name with a shelf".

### 2.3 A shelf may hold subpackages

A directory inside a shelf that holds `.zn` files is a **subpackage**, and a subpackage may hold subpackages of its own, to any depth. The package whose directory holds a subpackage's directory is its **parent**. A subpackage is reached only through its parent (§4.3) and is never visible to another project.

> **Story:** [`stories/packages.md`](../stories/packages.md#subpackages-nest-inside-a-library-package) — "Subpackages nest inside a library package".

### 2.4 Every source file declares its package

Every source file **MUST** begin with a `package packageName` declaration whose name exactly matches its package's name (§2.2). A missing or mismatched declaration is a compile-time error.

```zane
package opengl;
```

The directory determines package membership; the declaration asserts that the file is in the package its author intended.

A parameterized package's declaration also carries its parameter list (§2.6), and every source file of the package repeats it: `package bridge[App AppKind];`. A file whose list differs from the others' in names, kinds, or order is a compile-time error, because each file's imports may use the parameters.

### 2.5 A package is one order-independent compilation unit

All source files of one package form a single compilation unit; a parameterized package forms one for each instance (§2.6). Declaration order within a file and file order within the package's directory are semantically irrelevant. A declaration in one file may refer to a declaration in another file of the same package without an import or forward declaration.

> **Story:** [`stories/packages.md`](../stories/packages.md#the-directory-is-the-package) — "The directory is the package".

### 2.6 A library package may take type and number parameters

A library package, a shelf or a subpackage, may declare type and number parameters in its package declaration, in the `[ ]` form a type's header uses ([`generics.md`](generics.md) §2.1). It is then a **parameterized package**, and each distinct argument list applied to it names a **package instance**: `bridge[synth$Synth]` is the full name of a package, as `List[Int]` is the full name of a type. A program, plugin, or test package takes no parameters.

The library `bridge` below adapts an app to one plugin format, and takes the app's type as its one parameter:

```zane
package bridge[App AppKind];

import std.core$;

kind AppKind = Type;
AppKind.id String;
AppKind.name String;
alias AppKind.Dsp = #Type;
alias AppKind.Params = Type;

type Descriptor = struct { id String; name String; }
Descriptor(id String, name String) => init{id; name;}

type Instance = #struct { app App; request App.Params; }
type Audio = #struct { dsp App.Dsp; shown App.Params; }

Descriptor describe() => Descriptor(App.id, App.name);
```

The library reads everything else it needs through the associated members of `App` ([`types.md`](types.md) §3.4), and `AppKind` requires each of them ([`generics.md`](generics.md) §3.11). The app's own package declares them:

```zane
package synth;

import std.core$;

type Synth = struct { _voices Int; }
type Dsp = #struct { _rate Float; }
type Params = struct { volume Float; }

Synth.id String("org.example.synth");
Synth.name String("Synth");
alias Synth.Dsp = Dsp;
alias Synth.Params = Params;
```

One argument therefore names an instance, `bridge[synth$Synth]`, and carries the plugin's types and constants together. `synth$Synth` satisfies `AppKind`, and a type argument that does not is a wrong-kind argument, which the compiler reports at its origin, naming the missing requirement ([`generics.md`](generics.md) §3.6). The requirements name a kind for each associated alias, so `App.Dsp` is of kind `#Type` and `App.Params` of kind `Type` throughout the library ([`generics.md`](generics.md) §3.8).

The rules for the parameters are those of a type's header:

- **Header kinds.** The header holds kinds and `@concepts$Int` entries, as a type's header does ([`generics.md`](generics.md) §3.3). A header may name a kind the package declares itself, as `bridge` names `AppKind`; such a kind and its requirements name none of the package's parameters, so they are the same in every instance. No `&` type fills one of its parameters ([`generics.md`](generics.md) §3.10), and the compiler checks a body under the value rules, the owner rules, or both, by the kind of each parameter ([`generics.md`](generics.md) §3.9).
- **Package-wide names.** A parameter's name is in scope in every file of the package, and no declaration of the package introduces a parameter or symbol of the same name. A parameter therefore takes a name that describes its role, such as `App` or `Sample`.
- **Veiled values.** A value whose type is a package parameter is a veiled value, reached only through verbs and subscripts ([`generics.md`](generics.md) §3.8).

Every instance is a package of its own: two instances with different arguments declare distinct types, and the compiler makes one copy of the package's declarations for each instance a build reaches. An import or an `export` line whose arguments are all concrete creates its instance; an import that passes the importing package's own parameters, or associated aliases reached through them, creates its instance whenever the compiler creates an instance of the importing package (§3.10). The imports among a project's library packages form no cycle (§4.3), so every chain of instances ends in finitely many steps.

An instance belongs to its home package, the parameterized package, whichever package imports it, and its compiled symbols carry the home package's name together with the argument list ([`dependencies.md`](dependencies.md) §6.1). A build links one copy of each instance, however many of its packages import it.

The package's C code is compiled once for the package, never per instance ([`ffi.md`](ffi.md) §2.2), so each C function a foreign verb of the package names exists once, and every instance's copy of the verb calls it. A package parameter therefore appears in a foreign verb's signature only inside the type of the verb's context, which C receives as a `void *` whatever the argument ([`ffi.md`](ffi.md) §3.1).

> **Story:** [`stories/packages.md`](../stories/packages.md#a-library-takes-its-users-types-as-parameters) — "A library takes its user's types as parameters".
> **Story:** [`stories/packages.md`](../stories/packages.md#a-parameterized-library-takes-one-type-and-reads-its-associated-members) — "A parameterized library takes one type and reads its associated members".

### 2.7 A package may list the targets it runs on

A build's **target** is the system and processor its result runs on, written as a target triple such as `x86_64-linux-gnu`, or as `wasm32` for a WebAssembly app. A package runs on every target unless its `package.coda` (§2.8) holds a `targets` list, which restricts the package to the targets its entries match:

```zane
targets [
    *-linux-*
    *-windows-*
]
```

An entry is a pattern or a target:

- **A pattern.** An entry holding a `*` is a pattern over the target triple, in which `*` matches any run of characters. For a WebAssembly app, the toolchain matches the pattern against the name `wasm32`.
- **A target.** An entry without a `*` names one target, spelled as `zane build --target` takes it. The name `wasm32` is the target of a WebAssembly app, which a build makes as a WebAssembly component with 32-bit memory addresses. Here and in `--target`, any other name that starts with `wasm` is an error.

An empty `targets` list is an error.

A build reaches its root package and every package that a reached package imports or names in an `export` line. Each package a build reaches **MUST** run on the build's target, so a package's restriction applies to every program and plugin that uses the package. The toolchain chooses the target of a build by these rules:

1. When the command gives `--target`, the build is for that target.
2. Otherwise, when every reached package runs on the machine that runs the toolchain, the build is for that machine.
3. Otherwise, when the `targets` lists of the reached packages name exactly one target that every reached package runs on, the build is for that target. Patterns name no target.
4. Otherwise, the build is an error.

`zane run` and `zane test` start what they build, so without `--target` their builds are always for the machine that runs the toolchain.

A build for a target that a reached package does not run on is an error, which names the package and the entries of its `targets` list.

For example, a library that shows a user interface in a browser lists `wasm32` alone. A plugin that exports this library therefore builds for `wasm32` with a plain `zane build`, on any machine, and `zane build --target x86_64-linux-gnu` is an error.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-package-lists-the-targets-it-runs-on) — "A package lists the targets it runs on".
> **Story:** [`stories/packages.md`](../stories/packages.md#a-webassembly-apps-target-is-named-after-its-memory) — "A WebAssembly app's target is named after its memory".

### 2.8 A package's settings are in its `package.coda`

A package that runs on some targets only, that gives its dynamic library an extension, that links libraries, or whose C build needs settings holds a file named `package.coda` directly in its directory. It is written by hand, as the package's source is, and no command records anything in it. It holds up to four parts:

| Part | Holds |
|---|---|
| `targets` | the list of the targets the package runs on (§2.7) |
| `package` | a table of the package's own settings |
| `link` | a table of the libraries linked with the package ([`ffi.md`](ffi.md) §2.4) |
| `c` | a table of the settings of the package's C build ([`ffi.md`](ffi.md) §2.3) |

Each table gives one setting per row, and each setting belongs to one table:

```zane
targets [
    *-linux-*
    *-windows-*
]

package [
    setting    value  target
    extension  clap   *
]

link [
    setting  value   target
    system   user32  *-windows-*
]

c [
    setting  value       target
    source   vendor/*.c  *
]
```

Each row records:

- **setting**: a setting of the row's table.
- **value**: the setting's value.
- **target**: a pattern over the target triple, or over the name `wasm32` for a WebAssembly app, in which `*` matches any run of characters. The row applies to a build whose target the pattern matches; `*` alone applies to every build.

The rows of a table apply in the order they are written. A row whose setting belongs to another table is an error. Each part may be left out, and a file that holds none is an error.

The `package` table has one setting:

| Setting | Value | Effect |
|---|---|---|
| `extension` | letters, digits, `.`, `_`, and `-`, without a leading `.` | a dynamic library built from the package, or from a plugin package that exports it, is named with this extension (§8.1) |

The settings belong to the package whose directory holds the file, so they move with it: a package moved to another directory or another project keeps them, and the project's manifest and lock file ([`dependencies.md`](dependencies.md) §2) record none of them.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-packages-settings-have-a-file-of-their-own) — "A package's settings have a file of their own".

---

## 3. Imports and Member Access

### 3.1 Imports are file-scoped

An `import` declaration makes members of another package available in the source file containing it. It does not make them available to other files in the current package.

The package must be one the importing package may import (§4.3). An import names it by its **import path**:

- a package of the importing project, a shelf or a subpackage, is named by its package name alone: `import mesh`;
- a dependency's shelf is named by the dependency's key, then `.`, then the shelf's own name: `import std.core`.

```zane
import mesh;          // this project's shelf `lib/mesh/`
import std.core$;     // the shelf `core` of the library this project's manifest keys `std`
import std.math$[sqrt, pow];
```

A library key appears only in an import path, which holds no expression, so the `.` after it joins the key to a shelf's name and is never field access. The import path ends at the package. A key names a library, never a package, so a key alone never imports from its dependency: `import std` names a package of the importing project called `std`, and is a compile-time error when the project has none. An import path names a dependency's shelf only, never one of its subpackages. An import path whose key no `deps` or `test-deps` row of the project's manifest holds, or whose library offers no shelf under that name, is a compile-time error. So is an import path that names a package of the importing project by a key, or a dependency's shelf without one. The dependency rules of [`dependencies.md`](dependencies.md) §8 settle which shelves a key reaches.

No other package is available without an import. A file's own package is established by its `package` declaration, and its members remain available unqualified (§3.2). There is no ambient or automatically-imported package. `core` is not an exception: a file that writes `Int` imports `core` as it imports any other dependency's shelf (see [`types.md`](types.md) §2.6), most often with the whole-package form `import std.core$` (§3.3), where `std` is the key the project's manifest gives the library that offers `core`.

> **Story:** [`stories/packages.md`](../stories/packages.md#an-import-names-its-dependencys-library-and-a-library-holds-shelves) — "An import names its dependency's library, and a library holds shelves".

### 3.2 Current-package members are unqualified

A source file may refer to any accessible declaration in its own package by its unqualified name, including declarations from other files in the same package.

### 3.3 The import form fixes how its members are written

The import form sets how the file writes the imported members at each use site. The forms follow the import path's package name, and the library key before it never appears at a use site: `import std.math` writes `math$sqrt`, as `import math` would for a shelf of the project's own.

| Form | Members are written as |
|---|---|
| `import pkg` | `pkg$member` |
| `import pkg as alias` | `alias$member` |
| `import pkg$member` | `member` |
| `import pkg$member as alias` | `alias` |
| `import pkg$[memberA, memberB]` | `memberA`, `memberB` |
| `import pkg$` | every accessible member, unqualified |
| `import pkg$ hide [memberA, memberB]` | every accessible member except `memberA` and `memberB`, unqualified |

```zane
import std.math;
import std.math as m;
import std.math$sqrt;
import std.math$sqrt as root;
import std.math$[sqrt, pow];
import std.math$;
import std.math$ hide [max, min];
```

The bracket form is an ordinary flat list under [`lexical.md`](lexical.md) §6.2: `,` separates entries and never trails. The `pkg$` form ends the qualifier at the separator and takes everything past it; it brings only members the importing package may access, so a `_`-prefixed declaration (§4.1) is never included.

A `hide` list follows only the `pkg$` form, and names members that form leaves out of the file. Each name it lists **MUST** name an accessible member of the package, so a list never names a member the package does not have, and each hides every declaration sharing that name, as an import brings them all (§3.5): a verb's whole overload set, or a type with its constructors and associated members. A hidden name is not imported, so the file may declare it or import it from another package as if the `pkg$` import were absent. `hide` is not a reserved word ([`lexical.md`](lexical.md) §4.4), and has its meaning only in this position.

```zane
import std.math$ hide [max];

Int max(values List[Int]) { ... }   // legal: `max` is not imported from `math`
```

For a dependency's shelf, `pkg` is its import path, `key.shelf` (§3.1), and a qualified member is written after the shelf's own name: `import std.math` makes `math$sqrt` legal.

An import is a **spelling**, not a linkage. Every imported name resolves to its fully qualified declaration before any later stage, and the package name a compiled symbol carries is always the defining package's own name, followed for an instance by its argument list (see [`dependencies.md`](dependencies.md) §6.1), whatever spelling the importing file chose.

Every import form works unchanged on an instance's full name (§3.10): `import bridge[synth$Synth] as synthplugin;` lets a file write `synthplugin$Instance`.

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".
> **Story:** [`stories/packages.md`](../stories/packages.md#a-whole-shelf-import-may-hide-members) — "A whole-shelf import may hide members".

### 3.4 Each imported entity has exactly one spelling

An import gives each imported entity one spelling, and the file may use only that spelling. `import std.math as m` makes `m$sqrt` legal and `math$sqrt` illegal; `import std.math$sqrt as root` makes `root` legal and `sqrt` illegal.

```zane
import std.math as m;

result Float = m$sqrt(value);     // legal
result Float = math$sqrt(value);  // ILLEGAL: the file spells this package `m`
```

Two imports that would give one entity two spellings in the same file are a compile-time error, so `import std.math` and `import std.math$sqrt` cannot both appear. So are two imports that would give two packages one spelling: `import std.math` and `import impostor.math` cannot both appear, and an `as` alias on one of them is the remedy.

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".

### 3.5 An imported name carries every declaration that shares it

A `pkg$member` import brings every accessible package-scope declaration in `pkg` named `member`. For a verb the import brings the whole overload set: an overloaded name is a set of candidates that only a call site collapses ([`functions.md`](functions.md) §7.1), so importing one member of the set is not expressible. For a type name the import brings the type together with its constructors ([`types.md`](types.md) §3.1) and its associated members, named constructors among them ([`types.md`](types.md) §3.4), so an imported type can be constructed and its members read. Constructors and associated functions that another package declares for the type are no part of the import; a call finds them through its arguments ([`types.md`](types.md) §3.11). A method is a declaration an import brings only when its subject is a type parameter (§3.6).

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".

### 3.6 Imports affect plain-name resolution only

An import changes how plain names resolve and nothing else. It does not contribute operator candidates ([`operators.md`](operators.md) §2.2), does not affect method lookup except as a plain name does ([`functions.md`](functions.md) §6.1), does not contribute constructors or associated functions to a call beyond those of the home packages it searches ([`types.md`](types.md) §3.11), and does not affect which implicit constructors apply at a coercion site, which the home-package rule of [`types.md`](types.md) §4.5 settles.

Methods and operators are therefore not importable members, because neither is reached by a plain name:

```zane
import shapes$area;  // ILLEGAL: a method is reached by subject:pkg$method()
import std.math$+;   // ILLEGAL: operators resolve by operand home package
```

A cross-package method call is written with the qualifier at the call site instead ([`functions.md`](functions.md) §6.2).

A method whose subject is a type parameter ([`generics.md`](generics.md) §3.7) is the exception, because no subject type's home reaches it: its plain name reaches it, so an import brings it as it brings a function, and the spelling the import gives is the one method lookup searches ([`functions.md`](functions.md) §6.1, step 3). A method name a package declares both for a subject of any type and for a subject type of its own is importable, and the import brings only the methods for a subject of any type; the others stay reached through their subject type's home.

```zane
import std.core$work;  // legal: `work` is declared for a subject of any type
machine!work(step);
```

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".

### 3.7 An alias preserves the casing class

An `as` alias **MUST** have the same initial case as the name it renames, because an initial capital is semantic ([`lexical.md`](lexical.md) §3). A value name cannot be aliased to a type-shaped name, or the reverse.

```zane
import std.math$sqrt as root;     // legal: both lowercase
import shapes$Vector as Vec;      // legal: both uppercase
import std.math$sqrt as Root;     // ILLEGAL: a value renamed to a type-shaped name
```

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".

### 3.8 Colliding bare names are an error at the import

Two imports may bring one bare name into a file only when the result is a legal overload set: every declaration sharing the name must be a verb, and they must differ in the ordered parameter types that determine overload identity ([`functions.md`](functions.md) §4.1). Dispatch is then an ordinary call-site choice.

Any other collision is a compile-time error reported at the import declaration rather than at the use site, so the conflict shows in the file's own import list. A lambda-variable is a symbol rather than a verb and can never accumulate an overload set ([`functions.md`](functions.md) §7.3), so a collision involving one is always an error. A bare name that collides with a member of the file's own package (§3.2) is an error on the same terms; an import never shadows. A local declaration that reuses an imported or package-level identifier falls under [`lexical.md`](lexical.md) §4.5.

The narrower forms of §3.3 are the remedy: where `import pkg$` would collide, a `hide` list leaves out the colliding names, and `import pkg$member` or an `as` alias takes only what the file needs.

> **Story:** [`stories/packages.md`](../stories/packages.md#what-an-import-writes-is-what-the-file-writes) — "What an import writes is what the file writes".

### 3.9 `$` separates a package namespace from its member

The parser treats the left operand of `$` as a package namespace and the right operand as one of its members. `$` is distinct from `.`, which is field access, and from `:` and `!`, which mark method calls.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-barrier-that-still-joins-the-name) — "A barrier that still joins the name".

---

### 3.10 An import of a parameterized package names an instance

A file reaches an instance only through an import (§3.1), and every import of a parameterized package writes its argument list in full after the package name of its import path: `import bridge[synth$Synth];`, or `import audio.bridge[synth$Synth];` for a dependency's shelf. An import without arguments, such as `import bridge$;`, is a compile-time error. So is an argument list on a package that declares no parameters, such as `import std.math[Int];`, and one with more or fewer arguments than the package has parameters. An argument may name a concrete type, a compile-time integer, a parameter of the importing package, or an associated alias reached through such a parameter ([`types.md`](types.md) §3.4), and nothing else; a verb's own type parameter never names an instance, because a file's imports are fixed before any verb introduces a parameter.

```zane
package bridge[App AppKind];

import plugingui[App];           // passes bridge's own parameter
import paramstore[App.Params];   // passes an associated alias of it
```

Inside the instance `bridge[synth$Synth]`, these imports name `plugingui[synth$Synth]` and `paramstore[synth$Params]`. An import may pass some of the importing package's parameters and leave others out. An associated alias reached through a parameter is of whatever kind its requirement names ([`generics.md`](generics.md) §3.8), so `App.Params`, of kind `Type`, fills `package paramstore[P Type];`.

A file writes the members of an instance as the import form gives them (§3.3), with the instance's full name in place of `pkg`: `bridge[synth$Synth]$Instance` after a plain import, or `synthplugin$Instance` after one with an `as` alias. Two instances imported into one file follow the ordinary collision rule (§3.8): the qualified forms `pkg[Int]$f()` and `pkg[Float]$f()` keep them apart, and two `pkg[...]$` imports collide wherever their bare names do.

An `export` line names an instance the same way (§8.3) but gives the file no spelling, so a plugin package that also writes the instance's members imports it as well.

---

## 4. Package Visibility

### 4.1 Leading `_` makes a named declaration package-private

A named package-scope declaration whose name begins with `_` is accessible from every source file in its own package and inaccessible from every other package. This applies to all named declarations, including types, aliases, constants, functions, methods, and constructors. The leading underscore does not change the identifier's lexical class; see [`lexical.md`](lexical.md) §4.2.

An access from another package is illegal even when it uses an explicit `packageName$` qualifier.

A `_` field draws the same boundary: it is private to the package that declares its type ([`types.md`](types.md) §2.3).

> **Story:** [`stories/lexical.md`](../stories/lexical.md#privacy-lives-in-the-name) — "Privacy lives in the name".

### 4.2 Operators are public

Operators are named by operator tokens rather than identifiers and cannot carry a leading `_`. Every operator declaration is therefore public.

### 4.3 Which packages a package may import

What a package may import depends on where it lies in its project:

| Importing package | May import |
|---|---|
| Shelf | the project's other shelves, its own subpackages, and the public shelves of the project's dependencies |
| Subpackage | its own subpackages, the project's shelves other than the shelf it lies within, and the public shelves of the project's dependencies |
| Program package or plugin package | the project's shelves and the public shelves of its dependencies |
| Test package | as §7.3 states |

A package's **own subpackages** are those whose parent it is; a subpackage of one of them is not among them. A subpackage never imports its parent or a sibling. No package imports a program, plugin, or test package, and the imports among a project's library packages form no cycle ([`dependencies.md`](dependencies.md) §10). An import of an instance counts as an import of its parameterized package, so `package a[T Type]; import a[List[T]];` is a cycle.

The **public shelves** of a project are its shelves whose names do not begin with `_`. They are the only packages another project reaches.

A project reaches each public shelf of its dependencies through the dependency's key and the shelf's own name (§3.1, [`dependencies.md`](dependencies.md) §8).

An import of a package outside these sets is a compile-time error.

> **Story:** [`stories/packages.md`](../stories/packages.md#subpackages-nest-inside-a-library-package) — "Subpackages nest inside a library package".

### 4.4 A leading `_` makes a shelf private to its project

A shelf whose name begins with `_` is a **private shelf**: it is importable by its own project's packages under §4.3 and by no other project. Its declarations follow §4.1 like any package's.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-projects-packages-move-into-lib-bin-and-test) — "A project's packages move into `lib/`, `bin/` and `test/`".

---

## 5. Package-Scope State

### 5.1 Packages contain no mutable variables

Package scope may contain immutable constants and verbs. It **MUST NOT** contain mutable variables or any other time-varying package state.

State that changes over time must live in a value, such as a `struct` or reference-typed object, and reach operations through ordinary parameters, subjects, or capability wiring. This keeps mutation visible to the effect model in [`effects.md`](effects.md).

> **Story:** [`stories/packages.md`](../stories/packages.md#state-has-to-be-a-value) — "State has to be a value".

---

## 6. The Root Package

### 6.1 Program, plugin, and test packages are roots

Every build that produces a program or a dynamic library has one **root package**, from which every other package of the build is reached: the program package it builds, the plugin package of a dynamic-library build (§8.1), or the test package of a test build (§7.2). A build that compiles only library packages, such as checking or releasing them, has no root package.

The root package holds the build's `main` (§6.2), its `export` lines (§8.3), or both. The compiler's capabilities ([`effects.md`](effects.md) §6.6) and the foreign capabilities enter the program only as capability parameters of its entry points ([`effects.md`](effects.md) §6.1): `main`, and the exported lambdas the build exports. A library package is never a root, so it reaches a capability only through an instance passed to it, or as a capability parameter of an exported lambda it declares (§8.4).

> **Story:** [`stories/effects.md`](../stories/effects.md#where-the-first-capability-comes-from) — "Where the first capability comes from".

### 6.2 `main` is the entry point

A program starts at `main`, which the root package declares in any of its source files. Every parameter of `main` is a capability parameter ([`effects.md`](effects.md) §6.1), and each capability the program uses is one that a parameter of `main` resolves to, on its own or through a wrapper. Any other parameter is a compile-time error. Its return type may be any type, and the value it returns is discarded.

The program itself calls `main`, so it is the caller that handles an abort of `main` (§6.3). The one abort type `main` may declare is `@primitives$String`, the message the program reports. Any other abort type on `main` is a compile-time error.

Every program package and every test package **MUST** declare `main`. A test package without it is a compile-time error, and a `bin/` package without it is a plugin package (§8.1). A plugin package has no `main`, because its host calls its exports instead.

```zane
package viewer;

import std.core$;

Unit main(console Console) {
    console!print("hello world");
    return Unit();
}
```

> **Story:** [`stories/packages.md`](../stories/packages.md#main-may-abort-with-a-primitivesstring-and-the-program-ends-with-a-status) — "`main` may abort with a `@primitives$String`, and the program ends with a status".

> **Story:** [`stories/effects.md`](../stories/effects.md#entry-points-receive-capabilities-as-parameters) — "Entry points receive capabilities as parameters".

### 6.3 A program ends with an exit status

A program ends with an **exit status**, a number it hands to whatever started it. How the program ends determines the status:

- **`main` returns.** The status is `0`. A program whose printed output could not all be written ends with status `1` instead.
- **`main` aborts.** The program writes what it printed before the abort, then writes the abort's string, followed by a line feed, to its standard error stream. The status is `1`, whether or not those writes succeed.
- **The program stops.** A stop, such as an index out of range or a call that nests too deep ([`memory.md`](memory.md) §3.7), is not an abort, and no handler sees it. The status is not `0`.

A dynamic library runs inside its host's process, so for a dynamic library the program is that process (§8.1). A stop inside a dynamic library ends the host's whole process, as a stop ends a program. The library writes what it printed before the stop, then a message naming the stop to its standard error stream, then ends the process without running any clean-up of the host or of another library loaded into it, so output that the host or another library has not yet written is lost. Writing another party's output could block on a lock that party's thread holds, and its clean-up could wait on threads that never finish, so the process ends without either. An abort never reaches the host, because an exported lambda declares no abort type (§8.2).

```zane
Unit?@primitives$String main(console Console) {
    settings String = readSettings() ? reason {
        abort @primitives$String("cannot read the settings: " + reason);
    }
    console!print(settings);
    return Unit();
}
```

An abort is not a coercion site ([`types.md`](types.md) §4.2), so a `core` `String` message is converted to `@primitives$String` explicitly, through the implicit constructor `core` declares for it ([`types.md`](types.md) §4.1).

> **Story:** [`stories/packages.md`](../stories/packages.md#main-may-abort-with-a-primitivesstring-and-the-program-ends-with-a-status) — "`main` may abort with a `@primitives$String`, and the program ends with a status".

> **Story:** [`stories/packages.md`](../stories/packages.md#a-stop-in-a-dynamic-library-writes-only-the-librarys-own-output) — "A stop in a dynamic library writes only the library's own output".

---

## 7. Test Packages

### 7.1 `test/` mirrors `lib/`

Each directory directly in `test/` that holds `.zn` files is a **top-level test package**. A directory deeper in `test/` that holds `.zn` files is a **nested test package**, and its path under `test/` **MUST** match the path of a subpackage under `lib/`: `test/gui/opengl/` tests `lib/gui/opengl/`. A directory of `test/` may hold both `.zn` files and further directories.

```zane
test/
  math/              tests through any shelf
  gui/               tests through any shelf
    opengl/          tests lib/gui/opengl/
```

Every source file of a test package **MUST** begin with the declaration `package test`.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-librarys-tests-live-in-test-and-import-it-as-a-consumer) — "A library's tests live in `test/` and import it as a consumer".

### 7.2 Each test package is the root of its own test build

A **test build** compiles one test package with the library packages it reaches and runs the result. The test build passes when the program ends with status `0`, and fails otherwise (§6.3). The test package is its root package (§6.1): it declares `main`, which receives the program's capabilities. A test package may carry `export` lines (§8.3); the test build then gives C symbols to the exported lambdas of the libraries they name and keeps those libraries' C names, so the test package's own C code can play a host and call both. The library packages are compiled from the project's `lib/` in every test build, and reach the compiler's capabilities only through an instance the test package passes to them.

A library package under test is a package of its own, distinct from every release of the same project that the build's dependency graph also reaches. When a dependency of the test package itself depends on the project, the two copies coexist in one program as two versions do ([`dependencies.md`](dependencies.md) §11), and a type of one is not a type of the other.

A build that is not a test build leaves `test/` uncompiled. A project's release archives hold only the objects compiled from `lib/` ([`dependencies.md`](dependencies.md) §3.1).

### 7.3 A test package stands where its package's user stands

A top-level test package may import every shelf of its project, private shelves included. A nested test package may import the subpackage it tests and every shelf of its project. Both may import the public shelves of the project's `deps` and `test-deps` ([`dependencies.md`](dependencies.md) §2.1), and only a test package may import a package of `test-deps`.

```zane
package test;

import std.core$;
import math;

Unit main(console Console) {
    v math$Vector(3.0, 4.0);
    len Float = v:math$length();
    console!print("length: \%len");
    return Unit();
}
```

A test package has the same access as a package that imports the package under test. A package's `_`-prefixed declarations are inaccessible from it (§4.1), and a nested test package sees its subpackage as the subpackage's parent does, without the subpackage's own subpackages, which have test packages of their own.

> **Story:** [`stories/packages.md`](../stories/packages.md#subpackages-nest-inside-a-library-package) — "Subpackages nest inside a library package".

## 8. Plugin Packages and Exports

### 8.1 A plugin package builds a dynamic library

A **plugin package** is a package in `bin/` that declares no `main` (§2.1). The toolchain builds it as a **dynamic library** for a **host** to load into its own process and call, instead of as an executable. A plugin package holds `export` lines (§8.3), and may also declare exported lambdas (§8.2) and hold C code of its own ([`ffi.md`](ffi.md) §2.1). A `bin/` package with neither `main` nor any `export` line or exported lambda is a compile-time error, and so is one that declares `main` and an `export` line.

```zane
package synthplugin;

import synth;

export bridge[synth$Synth];
```

A host finds two kinds of C symbol in the dynamic library, both from the plugin package and the libraries its `export` lines name: the C functions of their exported lambdas, and the functions and variables their C code defines, under their C names (§8.3). A symbol a host looks up by a fixed name, such as CLAP's `clap_entry`, comes from C code, which calls the exported lambdas.

The dynamic library's file is named after the plugin package. The `extension` rows of the plugin package and of the libraries its `export` lines name determine the file's extension for the target (§2.8), such as `clap` for a CLAP plugin. Two rows that give different extensions for one target are a compile-time error. Without such a row, the extension is `.so` on Linux, `.dylib` on an Apple target, `.dll` on Windows, and `.wasm` on WebAssembly.

Code in a dynamic library that uses a C name the library defines reaches the library's own definition, even when the host or another library in the host's process defines that name too.

When a host loads the dynamic library, the toolchain's start-up code creates the instances of the compiler's capability types ([`effects.md`](effects.md) §6.6, §6.7) and calls the start-up functions of foreign capabilities ([`ffi.md`](ffi.md) §5.1), once for each loaded file, so two Zane dynamic libraries in one host have two of each instance and two thread pools. `arguments` gives an empty list, because a host passes no command line.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-dynamic-library-is-a-package-without-main) — "A dynamic library is a package without `main`".

### 8.2 An exported lambda is a C function

A package-scope lambda-variable ([`syntax.md`](syntax.md) §3.8) followed by `export "cName"` is an **exported lambda**, in any package. In a build that exports it (§8.3) it becomes a C function named `cName`, which calls the lambda:

```zane
create ^Synth(rate @primitives$F64) {
    return Synth(rate);
} export "synth_create"

setVolume Unit(this Synth, volume @primitives$F64) mut {
    this.volume = Float(volume);
    return Unit();
} export "synth_set_volume"
```

A build exports only lambdas, never verbs, because a lambda is the one callable that is a value ([`functions.md`](functions.md) §7.1): an exported lambda hands a Zane function value to C as a foreign capability hands a C global to Zane ([`ffi.md`](ffi.md) §5.1). Visibility does not determine exports, and a leading `_` does not stop a build from exporting a lambda. An exported lambda introduces no type or number parameter, since C passes no type; in a parameterized package it may use the package's parameters, which are concrete in each instance (§2.6), and declares no abort type, since no Zane caller handles its abort.

An exported lambda's capability parameters ([`effects.md`](effects.md) §6.1) are not parameters of its C function: the start-up code fills them, and C passes the others, in their order. A parameter whose type makes it a capability parameter is one, never a C-held object.

```zane
report Unit(this Synth, console Console) {
    level Float = this.volume;
    console!print("volume: \%level\n");
    return Unit();
} export "synth_report"
```

C calls `synth_report` with the synth alone.

Each other parameter of an exported lambda has a type that a parameter of a function value passed to C may have, and its result a type that such a function value's result may have ([`ffi.md`](ffi.md) §3.6); either may also be a **C-held object** (§8.5):

- a result `^T`, `T` a reference type, hands C an owner of a new C-held object;
- a parameter `T`, or a subject `this T`, borrows a C-held object, and a subject `this T mut` borrows it mutably;
- a parameter `^T` ends a C-held object: C gives up its pointer, and the object dies when the lambda's scope drains.

A result may also be a value whose lists cross as `zane_span` views; an exported lambda returns one only when its subject is `this T mut`, and the views stay valid until the next call that borrows that subject mutably or takes its owner (§8.5).

Every C name is unique in a dynamic library or test build, among the names of the lambdas it exports and the C names it keeps (§8.3). Two definitions of one name are a build error that names the package of each.

> **Story:** [`stories/packages.md`](../stories/packages.md#a-dynamic-library-is-a-package-without-main) — "A dynamic library is a package without `main`".

### 8.3 `export` lines select a build's exports

An `export` line names a library package whose exported lambdas the build gives C symbols and whose C code keeps its C names, by its import path (§3.1): `export somelib;`, `export audio.somelib;` for a dependency's shelf, or, for a parameterized library package, an instance of it (§2.6), `export bridge[synth$Synth];`. Its arguments are concrete. Each C name occurs once in a build (§8.2), so a build exports at most one instance of a parameterized library, and a plugin package that names one provides one plugin. Only a plugin package or a test package (§7.2) carries `export` lines.

An exported lambda becomes a C symbol only in two kinds of build:

- a dynamic-library build, when the lambda lies in the plugin package or in a library one of its `export` lines names;
- a test build, when the lambda lies in the test package or in a library one of the test package's `export` lines names.

In any other build an exported lambda stays an ordinary lambda constant.

In these two kinds of build, the root package and each library its `export` lines name also keep their **C names**: every function and variable that such a package's C code defines with external linkage is a symbol under its own C name, not one that belongs to the package ([`ffi.md`](ffi.md) §2.5). The rule covers every form the C reaches the build in: sources, an archive, and the objects of a release. A host looks these names up in a dynamic library, and a test package's C code calls them. An archive gives a build the members that the build uses, so a name that only an unused member defines is absent. Every other package's C symbols belong to the package, as in a program.

A library so carries the C entry point its hosts look up. A plugin package that exports the library writes no C of its own for the entry point:

```zane
package synthplugin;

import synth;

export clap[synth$Synth];   // the dynamic library offers clap's C function `clap_entry`
```

The `export` lines live in the root package and not in the library, because which exports go into one file is a decision about one build: one library may be exported into a CLAP plugin by one plugin package and into a Python module by another.

> **Story:** [`stories/packages.md`](../stories/packages.md#an-exported-library-keeps-its-c-names) — "An exported library keeps its C names".

### 8.4 Exports have entry-point rights

An exported lambda is an entry point, as `main` is: the operating system calls `main`, and a host calls exported lambdas. In every build, an exported lambda therefore receives capabilities as `main` does, as capability parameters ([`effects.md`](effects.md) §6.1), and its body may write the capabilities they hold ([`effects.md`](effects.md) §3). Two rules keep the capability model intact:

- Only the body of an entry point of the root package, `main` or an exported lambda, may call an exported lambda. The call passes only the parameters that are not capability parameters, and each capability parameter is filled as it is when C calls. For each capability type such a parameter resolves to, the calling entry point **MUST** itself have a capability parameter that resolves to it, so the call gives it nothing it lacked.
- A library package's code calls no exported lambda, its own included, so a library package gains no outside access that no caller handed it.

An object that keeps a capability past the call that made it stores it at construction, as any object does ([`effects.md`](effects.md) §6.2).

> **Story:** [`stories/effects.md`](../stories/effects.md#entry-points-receive-capabilities-as-parameters) — "Entry points receive capabilities as parameters".

### 8.5 C holds an object in a scope of its own

An owner that an exported lambda returns to C settles in a **top-level scope** of its own, nested in no other scope, because a host creates and destroys objects in any order. C holds the object as an opaque pointer, never reads or writes through it, and passes it back only as an argument of exported lambdas. The object stays settled while C holds it ([`memory.md`](memory.md) §2.1), because C keeps its address. An exported lambda whose parameter takes it as `^T` ends it: the body may read the object but never moves it, and the object dies when the lambda's scope drains. Its top-level scope then drains and releases its memory in bulk ([`memory.md`](memory.md) §3.1). A host that never gives an object back leaks it.

```zane
create ^SynthInstance() {
    return SynthInstance(synth$Synth(), synth$Params());
} export "synth_create"

destroy Unit(instance ^SynthInstance) {
    return Unit();
} export "synth_destroy"
```

Neither of two top-level scopes outlives the other, so the store rule ([`lifetimes.md`](lifetimes.md) §1.1) rejects an `&` from one C-held object into another. A C-held object may still reference package constants, capabilities, and its own parts. The only path to a C-held object is therefore the argument C passes, which is what lets a host call exported lambdas from several threads at once under the rules of [`concurrency.md`](concurrency.md) §4.7.

A value an exported lambda returns with its subject `this T mut` lives in that subject's top-level scope, so the `zane_span` views of its lists stay valid after the lambda returns, until the next call that borrows the subject mutably or takes its owner.

> **Story:** [`stories/ffi.md`](../stories/ffi.md#c-holds-a-zane-object-in-a-scope-of-its-own) — "C holds a Zane object in a scope of its own".

---

## 9. Summary

| Concept | Rule |
|---|---|
| Project layout | The library's shelves in `lib/`, program and plugin packages in `bin/`, test packages in `test/`; no `.zn` file directly in any of the three |
| Library and shelf | A project's library is its `lib/`; each directory directly in it is a shelf; a shelf or a subpackage is a library package |
| Package identity | A library, program, or plugin package is named by its directory; every test package is named `test`; a program or plugin package may share a shelf's name |
| Package source | The `.zn` files directly in the package's directory, beside any C code ([`ffi.md`](ffi.md) §2.1) |
| Subpackage | A directory with `.zn` files inside a shelf or a subpackage; imported only by its parent, never by another project |
| Package declaration | Required in every source file; it matches the package's name; a parameterized package's files all repeat its parameter list |
| Parameterized package | A library package with a `[ ]` header of kind and `@concepts$Int` entries; each argument list names a distinct instance, a package of its own, compiled once per build in its home package; parameter names are package-wide; its C code is compiled once, so a foreign verb names a parameter only inside its context's type |
| Instance import | Every import of a parameterized package writes its full argument list, of concrete types, integers, the importing package's own parameters, and associated aliases reached through them, and an import of any other package writes none; every import form works on the instance's full name |
| Targets | A package runs on every target unless the `targets` list of its `package.coda` restricts it; every package a build reaches runs on the build's target; without `--target`, a build is for the machine that runs the toolchain when all of them run on it, and otherwise for the single target that their lists name and that all of them run on |
| `package.coda` | A hand-written file in the package's directory that holds its `targets` list and its settings, each in a row for the targets a pattern matches: the `package` table holds `extension`, `link` holds `archive` and `system`, and `c` holds `source`, `include`, and `define` |
| Compilation unit | All files in one package compile together; file and declaration order are irrelevant |
| Same-package access | Members are available unqualified across all files in the package |
| Import scope | One source file only |
| Importable packages | A library package imports the project's shelves, its own subpackages, and its dependencies' public shelves under the names its manifest gives them, without cycles; nothing imports a program or test package |
| Import path | A package of the importing project by its name alone; a dependency's shelf by the dependency's key, `.`, and the shelf's name, as in `std.core`; the key never appears at a use site |
| Implicit packages | None; the current package comes from the file's declaration, and every other package requires an explicit import, `core` included, as `import std.core$` |
| Import forms | `import pkg`, `import pkg as alias`, `import pkg$member`, `import pkg$member as alias`, `import pkg$[a, b]`, `import pkg$`, `import pkg$ hide [a, b]`; `hide` follows only `pkg$`, names accessible members, and leaves each one out whole |
| Imported member access | Written in the spelling the import gives it, and no other way |
| Imported name contents | Every accessible declaration of that name: a verb's whole overload set, or a type with its constructors; of the methods, only those for a subject of any type (§3.6) |
| Import reach | Plain-name resolution only; never operator candidates, method lookup beyond a method declared for a subject of any type, which its plain name reaches, constructor candidates, or implicit-constructor applicability |
| Alias casing | An `as` alias keeps the initial case of the name it renames |
| Bare-name collision | Legal only as an overload set of verbs differing in parameter types; otherwise a compile-time error at the import, never shadowing |
| Root package | The program package being built, the plugin package of a dynamic-library build, or the test package of a test build; holds `main`, the build's `export` lines, or both |
| `main` | Declared in any source file of the root package, with only capability parameters, and either no abort type or `@primitives$String`; any return type, whose value is discarded; required in every program and test package; a `bin/` package without it is a plugin package |
| Exit status | `0` when `main` returns and its output was written; `1` when `main` aborts, after an attempt to write its message and a line feed to standard error, whether or not the write succeeds; not `0` when the program stops |
| Test result | Passed when the program ends with status `0` |
| Plugin package | A `bin/` package with no `main` and with `export` lines or exported lambdas; built as a dynamic library a host loads, whose file has the target's usual extension or the extension in an `extension` row; the instances of the compiler's capabilities are created, and its foreign capabilities' start-up functions called, once per loaded file |
| Exported lambda | A package-scope lambda followed by `export "cName"`; a C function in a build that exports it; no type parameters, no abort type; boundary types of a C function value, plus C-held objects; its capability parameters are left out of the C function; C names unique per build, among exported lambdas and kept C names |
| `export` line | `export pkg;` or `export pkg[Args];`, the package named by its import path, in a plugin or test package; gives that package's exported lambdas C symbols in this build, and its C code keeps its C names, as the root package's does |
| Entry-point rights | An exported lambda receives capability parameters as `main` does, in every build; only a root package's entry point calls one, and only when it holds every capability the call fills |
| C-held object | An owner returned to C, settled in a top-level scope of its own; borrowed by `T` or `this T mut`, ended by a `^T` parameter, which never moves it; no `&` between two of them |
| Stop in a dynamic library | Ends the host's process after writing the library's own output and a message naming the stop, without the host's or other libraries' clean-up |
| Test package | Each directory of `test/` with `.zn` files; a nested one mirrors a subpackage and imports it, and each is the root of its own test build |
| Package separator | `$`; distinct from field access and method-call markers |
| Package-private member | Any named package-scope declaration beginning with `_` |
| Private shelf | A shelf whose name begins with `_`; never imported by another project |
| Operators | Always public |
| Package state | Immutable constants and verbs only; mutable state lives in values |
