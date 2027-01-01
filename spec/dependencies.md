# Zane Dependency Management

This document specifies how Zane identifies, fetches, versions, caches, and links a project's dependencies.

---

## 1. Overview

Zane treats a project's full source URL as its identity and pins every dependency to an exact tag plus commit hash. A dependency is a whole project: the shelves of its library ([`packages.md`](packages.md) §2.1, §4.3) share its URL, its version, and its pin.

- **`URL identity`.** The repository URL is canonical; local keys are only conveniences.
- **`Exact versioning`.** Each dependency records a specific tag and the commit that tag must resolve to.
- **`Prebuilt distribution`.** Libraries keep source in Git and publish prebuilt object archives as GitHub Release assets. A committed artifact manifest pins their download URLs and SHA-256 hashes. `zane run` normally links the prebuilt objects; `zane build` compiles the program and every dependency from source as one unit.
- **`Global caching`.** Fetched and versioned artifacts are shared across projects on the machine.
- **`Imports by key`.** A project reaches each dependency's library under the key its manifest gives it, and an import names a shelf of that library by the key and the shelf's own name.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#url-identity-and-the-two-file-manifest) — "URL identity and the two-file manifest" weighs URL identity against a central registry and records what the registry road would have bought.

---

## 2. Manifest and Resolution File

Each project records dependencies across two committed files: an intent manifest, `zane.coda`, and a lock file, `zane-lock.coda`.

### 2.1 Manifest (`zane.coda`)

`zane.coda` records what the project wants, by dependency key:

```zane
zane-version v0.14
version-pattern v*.+

deps [
    key      version  from
    std      v1.4     release
    math     v6.2     source
    geometry v0.3     ../geometry
]

remaps [
    https://github.com/zane-lang/math
]
```

Top-level fields:

- **`zane-version`** (required): a compiler release. In the project being built, it is the compiler that builds the project together with every dependency; in a fetched manifest, it is the oldest compiler that builds that project; see [§14 Toolchain Version](#14-toolchain-version).
- **`fixed-region`** (optional): how much memory the fixed-size regions of the program's own nested scopes, and of each call a host makes of an exported lambda, may take together ([`memory.md`](memory.md) §3.7), written as a whole number followed by `MiB` or `GiB`, at least `1MiB`. It is `256MiB` when omitted.
- **`spawned-fixed-region`** (optional): the same bound for each spawned call ([`concurrency.md`](concurrency.md) §3) and each running step of a worker pool ([`concurrency.md`](concurrency.md) §6.4). It is `8MiB` when omitted.
- **`version-pattern`** (required): the project author's declared ABI-compatibility window for this project's *own* versions. Every project declares one; it is established when the project is created and thereafter fixed, so a project's compatibility rule stays stable across its releases. A manifest that omits `version-pattern` is malformed: the toolchain **MUST** reject it with an error rather than treating the project as unversioned or remappable. It grants no permission by itself, and the toolchain uses it only when a downstream project opts into remapping; see [§15 Compatibility Patterns and Remapping](#15-compatibility-patterns-and-remapping).

Each `deps` row records:

- **key**: a camelCase name for the dependency, under [`lexical.md`](lexical.md) §3, that does not begin with `_`; an import names the dependency's library by it (§8), commands name the dependency by it, and it joins the row to `zane-lock.coda`
- **version**: the exact tag requested by the user
- **from**: where the dependency's code comes from — `release` for the pinned release, whose prebuilt objects `zane run` and `zane test` link when they fit the build (§12), `source` for local compilation of the verified checkout in every build (§12.1), or a local project path beginning with `./`, `../`, or `/` (§12.2)

The `from` column takes effect only in the manifest of the project being built. In a transitively fetched manifest it is ignored: `zane run` and `zane test` treat every dependency of that project as `release`, and `zane build` compiles it from source as it does every dependency (§12).

Neither region field has a language-defined maximum. The toolchain checks that its byte count is representable for the target; whether the range can be reserved depends on the system's per-process address-space limits ([`memory.md`](memory.md) §3.7).

`fixed-region` and `spawned-fixed-region` likewise take effect only in the manifest of the project being built, for each program, plugin, and test package it builds. Fields in transitively fetched manifests are ignored, so a library never sets how much memory the program that uses it reserves.

```zane
zane-version v0.14
version-pattern v*.+
fixed-region 1GiB
spawned-fixed-region 16MiB
```

The optional top-level **`test-deps`** block lists the dependencies whose shelves only the project's test packages import ([`packages.md`](packages.md) §7.3). It has the same columns as `deps`, and its rows follow the same rules:

```zane
zane-version v0.14
version-pattern v*.+

deps [
    key  version  from
    std  v1.4     release
]

test-deps [
    key      version  from
    mocks    v0.2     release
    zaneTest v1.1     release
]
```

A `test-deps` block takes effect only in a test build of the project whose manifest holds it. In a transitively fetched manifest it is ignored, so a project's test dependencies never enter its consumers' dependency graphs.

No key appears in both `deps` and `test-deps`.

The optional top-level **`remaps`** block is a bare list of the canonical **URLs** of the dependencies the consumer opts into compatibility-based symbol remapping (a single-column coda array, so it has no header row). It lists URLs rather than keys because a key is only a local nickname scoped to one project, whereas remapping may target a dependency that appears **only transitively** and therefore has no key in this project's `deps`; the URL is the canonical, globally unambiguous identity, so any project in the resolved graph can be named whether or not it is a direct dependency. Listing a URL requires no version pin, since the versions come from the resolved graph. A dependency whose URL is absent from `remaps` is never remapped and its versions coexist side by side (the default). A URL listed in `remaps` that matches no project in the resolved dependency graph is a likely stale entry or typo; the toolchain emits an informational warning during dependency resolution (not an error) so the manifest can be kept clean. `remaps` is the **only** place the remap decision is made; see [§15 Compatibility Patterns and Remapping](#15-compatibility-patterns-and-remapping).

### 2.2 Lock file (`zane-lock.coda`)

`zane-lock.coda` records the commit the toolchain tag resolves to, and how each key resolves to a concrete source and commit:

```zane
zane-commit 9f1c0aa

resolutions [
    key  url                               commit
    std  https://github.com/zane-lang/std  4b7e91c
    math https://github.com/zane-lang/math a3f8c2d
]
```

The **`zane-commit`** field records the exact commit that the `zane-version` toolchain tag of `zane.coda` must resolve to (§14). It is required.

Each `resolutions` row records:

- **key**: matches a `deps` or `test-deps` key in `zane.coda`.
- **url**: the dependency's canonical identity.
- **commit**: the exact commit that the recorded tag must resolve to.

The repository URL is the canonical identity; the key is only a local name, for naming the dependency's library in imports, naming the dependency in commands, and joining the two files. Both files are committed. Users update them through CLI commands rather than by manual editing.

The two files **MUST** stay in sync: every `deps` and `test-deps` key in `zane.coda` **MUST** have exactly one matching `resolutions` row in `zane-lock.coda`, and every `resolutions` row **MUST** correspond to such a key. The toolchain validates this when reading the files (build flow step 1) and **MUST** abort with an error on any missing, extra, or mismatched key rather than guessing the user's intent.

A dependency's `from` value leaves its pinned tag and its `resolutions` row unchanged. A `source` or path dependency keeps both, so setting `from` back to `release` returns to the pinned version.

This pair records a project's **direct** dependencies only; it is not a flattened lock of the whole graph. Transitive dependencies never appear in a project's own `zane-lock.coda` (which is exactly why the [`remaps` block names URLs rather than keys](#21-manifest-zanecoda) — a transitive-only dependency has no row here to key off). Reproducibility of the *entire* graph still holds, because every dependency commits its **own** `zane.coda` / `zane-lock.coda`, each pinning its own direct dependencies to exact commits, and the resolver walks those committed files recursively (build flow step 5). Since every edge is pinned to an immutable commit, the transitive closure of these per-project lock files reproduces the full graph exactly, with no need to flatten transitive entries into the top-level file. The strict sync rule above therefore governs each project's two files in isolation, at every level of the graph.

### 2.3 Files are recorded and updated by commands

`zane add` resolves the requested tag to its current commit hash, writes the key and tag into the `deps` block of `zane.coda`, and writes the key, url, and commit into `zane-lock.coda`. The user does not type the commit hash manually in the normal workflow. `zane add` records `release` in the `from` column unless asked for `source` (§12.1), and writes the row into `test-deps` instead of `deps` when asked with `--test`. A command that records a release (`zane add`, `zane update`, `zane dev off`) records one only when every project the graph links as a release has a `zane-artifacts.coda` in its checkout (§3.1) that it can read, since `zane run` and `zane test` have no prebuilt objects to link for a release that publishes no archive; otherwise it writes nothing, and for the project's own dependency it names `source` as the way to depend on it. The presence of `zane-artifacts.coda` shows only that the release declares archives: a manifest that lists none for the host target is recorded with a warning, and a build that links prebuilt objects checks its target's row and archive when it fetches them (§5). Asked for `source` for a library the project already depends on, at the same URL, `zane add` sets that dependency's `from` to `source` and keeps its pinned tag. `zane dev key path` sets a dependency's `from` to a local path (§12.2), and `zane dev off key` sets it back to `release`. Remap opt-in is recorded separately in the `remaps` block.

`zane update key version` replaces the recorded tag in `zane.coda` and the recorded commit in `zane-lock.coda` for that key, keeping the two files in sync. A whole-project update re-resolves each dependency and refreshes both files.

`zane toolchain update [version]` does the same for the compiler (§14): it writes the toolchain tag named, or else the newest release of the project's current major, into the `zane-version` field of `zane.coda` and the commit that tag resolves to into the `zane-commit` field of `zane-lock.coda`, installing that toolchain if it is missing. Moving the project to another major takes a named tag.

If a tag has moved and the user intentionally wants to trust the new commit, the update flow requires an explicit override flag rather than silently refreshing the hash, for example:

```sh
zane update math v6.2 --accept-tag-move
```

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#url-identity-and-the-two-file-manifest) — "URL identity and the two-file manifest" explains why intent and lock are split, and why drift is contained by a hard sync check rather than by merging the files.
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#where-a-dependencys-code-comes-from) — "Where a dependency's code comes from" explains why `from` is a manifest column rather than a command flag or a lock-file entry, and why the lock file is named `zane-lock.coda`.
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#the-compiler-pin-moves-out-of-resolutions) — "The compiler pin moves out of `resolutions`".
> **Story:** [`stories/packages.md`](../stories/packages.md#a-librarys-tests-live-in-test-and-import-it-as-a-consumer) — "A library's tests live in `test/` and import it as a consumer" explains why test dependencies are a block of the root manifest.
> **Story:** [`stories/memory.md`](../stories/memory.md#the-fixed-size-region-gets-a-bound-the-root-manifest-sets) — "The fixed-size region gets a bound the root manifest sets" explains why the bound is a field of the root manifest, and why a spawned call has its own.

---

## 3. Repository Layout

Project repositories contain source and committed metadata:

```zane
geometry/
  lib/
  bin/
  test/
  templates/
  zane.coda
  zane-lock.coda
  zane-artifacts.coda
```

A project's library lives in `lib/`, its program packages in `bin/`, and its test packages in `test/` ([`packages.md`](packages.md) §2.1). The optional `templates/` holds its project templates (§3.3). A release archive holds the objects of the library's packages alone. Prebuilt object files are published outside the Git tree as release archives (§3.1). The source repository URL remains the project's identity; the artifact download URL is only a location.

### 3.1 Artifact manifest (`zane-artifacts.coda`)

A project with a library commits `zane-artifacts.coda` at its repository root. Its `artifacts` table describes the prebuilt objects of its library packages, with one row per target the release is prebuilt for:

```zane
artifacts [
    target            url                                                                                    sha256
    x86_64-linux-gnu  https://github.com/zane-lang/math/releases/download/v1.1/math-x86_64-linux-gnu.tar.gz  4e07408562bedb8b60ce05c1decfe3ad16b72230967de01f640b7e4729b49fce2
    aarch64-macos     https://github.com/zane-lang/math/releases/download/v1.1/math-aarch64-macos.tar.gz     4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a
]
```

The hashes above illustrate the field format, not actual published archives. Each row records:

- **`target`**: the exact target triple used to select the artifact, spelled as `zane build --target` takes it, such as `x86_64-linux-gnu`, `aarch64-linux-gnu`, `x86_64-macos`, `aarch64-macos`, or `x86_64-windows-gnu`.
- **`url`**: an absolute HTTPS download URL chosen by the project's author. GitHub Releases is the initial publishing host. The fetcher accepts an ordinary HTTPS file URL and does not infer a host, asset name, or release from the source repository URL.
- **`sha256`**: exactly 64 lowercase hexadecimal digits containing the SHA-256 digest of the complete compressed archive bytes.

The toolchain **MUST** reject malformed rows, non-HTTPS URLs, invalid hashes, and duplicate target triples. It reads this file only from the verified source commit (§4), including for transitive dependencies. Consumers do not duplicate the artifact hashes in their own lock files: their pinned commits already pin each dependency's artifact manifest.

Each asset is a gzip-compressed tar archive containing a `build/` directory with the original object files of every library package of the project that runs on the archive's target ([`packages.md`](packages.md) §2.7), subpackages and private shelves included, the objects compiled from their C sources among them ([`ffi.md`](ffi.md) §2.6), and their placeholder-prefixed exports (§6.1). It contains no vendored transitive dependency objects; those dependencies are fetched through their own manifests (§9). The archive contains only directories and regular files under the `build/` directory. Extraction **MUST** reject absolute paths, `..` path components, links, and any entry that would escape the artifact's extraction directory.

### 3.2 Publishing a release

The author builds the objects for each target from the release's source and dependency pins, with the compiler the project's `zane-version` names (§14), packages them, and computes each archive's SHA-256. Every archive of one release comes from the same source and the same compiler, though each may be built on a different machine. `zane pack` does this for one target:

```sh
zane pack --target aarch64-macos
```

It writes the archive and prints its SHA-256, and packs for the host when no target is given. It leaves out each library package that does not run on the target ([`packages.md`](packages.md) §2.7), and fails when none does. It changes nothing in Git or on the host that serves the archives.

The author then commits the URLs and hashes in `zane-artifacts.coda`, tags that commit, and uploads the exact archives at the recorded GitHub Release URLs. The release is usable only after its assets are available. Archives contain the objects, not the artifact manifest, so recording their hashes creates no circular hash dependency.

A release **MUST NOT** be published while any `deps` row of the project's manifest has a path `from` (§12.2), because no other machine can fetch the code such a row names. A `test-deps` row may keep a path `from`, since no consumer reads it.

Changing an archive, or adding one for another target, requires publishing a new release with a new committed `zane-artifacts.coda`. A release published without archives therefore never gains any; a later release of the project may have them. Replacing an asset at an existing URL with different bytes does not update consumers' pins; verification fails (§5).

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#release-assets-with-committed-hashes) — "Release assets with committed hashes".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#zane-pack-builds-one-archive-and-leaves-the-release-to-its-author) — "`zane pack` builds one archive and leaves the release to its author".

### 3.3 Project templates

A **project template** is a project that a repository offers as the start of new projects. It lives in `templates/<name>/` at the repository's root, and has its own packages, `zane.coda`, and `zane-lock.coda`:

```zane
geometry/
  lib/
    math/
  templates/
    viewer/
      bin/
        viewer/      the package a new project names after itself
      zane.coda
      zane-lock.coda
  zane.coda
  zane-lock.coda
```

```sh
zane new https://github.com/zane-lang/geometry sketch --template viewer
```

- A template's name is a package name, and `lib/`, `bin/`, or each of them holds a package of that name in the template. The new project gives every such package a name of its own, in its directory, its declarations, and every import, export, and qualifier that names it: the command above turns `bin/viewer/` into `bin/sketch/`. A template that holds both `lib/viewer/` and `bin/viewer/` becomes a project with `lib/sketch/` and `bin/sketch/`, whose program writes `import sketch` for the shelf.
- A template depends on the project of its repository through a local path (§12.2), `../..`. In the new project, that row and its lock row pin the release that the template came from: `release` or `source` replaces the path in the `from` column (§12.1), and the rows hold the release's tag, the repository's URL, and the tag's commit. No other `deps` or `test-deps` row of the template's manifest has a path `from`.
- Every other dependency keeps the template's pins.
- The new project's `zane-version` has the major of the template's `zane-version`, and is no older (§14).

A template's packages do not belong to the project whose repository holds it. No build of that project compiles them, no consumer reaches them, and its release archives leave them out (§3.1). The rule that a released project's `deps` rows have no path `from` (§3.2) concerns the manifest at the repository's root, not those of its templates.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#new-projects-start-from-a-librarys-own-templates) — "New projects start from a library's own templates".

---

## 4. Tag and Commit Verification

When the toolchain fetches a dependency, it resolves the recorded tag to a current commit hash and compares it to the commit recorded in `zane-lock.coda`.

- If the hashes match, fetch proceeds.
- If the hashes differ, the fetch **MUST** abort with a security error.

This detects moved tags and repository tampering. The source checkout **MUST** be the recorded commit, not merely the default branch or an unverified tag checkout. That commit pins `zane-artifacts.coda`; archive verification (§5) extends the pin to the external binary bytes.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#a-tag-for-humans-a-commit-for-the-machine) — "A tag for humans, a commit for the machine" records why both are pinned and why a moved tag is treated as hostile by default.

---

## 5. Fetching

The toolchain fetches the source with Git and checks out the verified commit (§4). When the build links the dependency's prebuilt objects (§12), the toolchain reads that checkout's `zane-artifacts.coda`, selects the row whose target triple exactly matches the requested target, and downloads the recorded URL over HTTPS. The toolchain follows HTTPS redirects and **MUST** reject a redirect to another scheme. Direct URLs require no GitHub release-discovery API.

Before extraction, symbol rewriting, or linking, the toolchain **MUST** compute SHA-256 over the downloaded archive bytes and compare it to the committed hash. A mismatch aborts with a security error. The toolchain **MUST NOT** accept a replacement hash obtained from the download host or bypass this check through `--accept-tag-move`; that flag accepts a changed source commit through the explicit update flow (§2.3), whose artifact manifest must still be verified normally.

A missing manifest, missing target row, or unavailable asset fails the prebuilt fetch. An invalid archive or one with no usable object files also fails. None of these failures makes the toolchain compile the dependency from source instead; §12.1 lists the cases in which it does. Failed or partial downloads **MUST NOT** become ready cache entries.

Hash verification fixes which bytes the author published. It does not prove that those objects were compiled from the declared source; consuming prebuilts still trusts the author's build.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#release-assets-with-committed-hashes) — "Release assets with committed hashes".

---

## 6. Symbol Versioning

### 6.1 Placeholder-prefix rewriting

A project's library packages are compiled with their exported symbols prefixed by the placeholder marker `!`. When it fetches prebuilt objects, as `zane add` does, the toolchain rewrites those symbols — replacing the `!` prefix with the resolved version tag, a `%` separator, the project's identity hash, and a second `%` — and places the rewritten binaries into `build/`.

Conceptually:

```zane
!math$vec  →  v1.1%3f9a1c02b7e4d6a8%math$vec
```

The **identity hash** is the first 16 hexadecimal digits, in lowercase, of the SHA-256 digest of the UTF-8 encoding of the project's normalized URL — the host-and-path string that also names its cache directory (§7). It is computed from the URL alone, so it is the same for every version of one project and for the HTTPS and SSH spellings of one repository, and it differs between projects at different URLs. The version tag and the identity hash together make a symbol name unique to one version of one project.

The name after the second `%` is the library package's **path** within its project's `lib/` directory, its directory names joined by `.`: `math` for `lib/math/`, `gui.opengl` for `lib/gui/opengl/` ([`packages.md`](packages.md) §2.2). It is baked into the symbol when the project's author compiled it, never the consumer's manifest key, which is a local label (§2.1). Two projects that nickname one library differently therefore link the same symbol, which is what lets the cache share one rewritten artifact between them (§7). The name keeps symbols readable; the identity hash distinguishes two projects' library packages that share a package name.

The first `%` delimits the version, because `%` is reserved as the symbol separator and is forbidden in version tags by path-safety validation (§7). The identity hash contains only hexadecimal digits, so the second `%` always follows the first after exactly 16 characters. (`%` is deliberately not `@`, which ELF reserves for symbol versioning and which Mach-O/PE toolchains may reject.)

Distinct projects in one resolved dependency graph **MUST** have distinct identity hashes. The toolchain checks this during dependency resolution and **MUST** abort with an error naming both URLs if two different normalized URLs produce the same identity hash.

An instance of a parameterized package ([`packages.md`](packages.md) §2.6) has no objects in a release archive, because its arguments are known only to the build that names it. The build compiles it from the package's source, and its symbols take the parameterized package's rewritten prefix and path, followed by the instance's argument list. The list spells each type argument by its full symbol prefix and path, version tag and identity hash included, followed by its name and, for an applied type such as `List[Int]`, its own arguments spelled the same way, and each number argument by its decimal value, so two argument types of one name from different packages never collide, and every build that names one instance names the same symbols. Each object file that needs an instance carries its code as a mergeable copy, and the linker keeps one.

The `!` prefix is reserved for this toolchain placeholder role and is not a valid user-defined identifier prefix. The original `!`-prefixed object files come from the verified release archive and are retained under the cache's `artifacts/<target>/build/` directory; rewritten, version-stamped objects are written under `build/<target>/` (§7). Only the fetched library's own placeholder-prefixed exports are rewritten; already-versioned transitive references remain unchanged. A library compiled from source gets the same version tag and identity hash in its symbols (§12.1).

### 6.2 Why rewrite symbols

Rewritten symbol names allow multiple versions of the same library, and library packages of different projects that share a package name, to coexist in one program without collisions.

### 6.3 Transitive dependencies keep their resolved versions

When a library already depends on another versioned library, the referenced transitive symbols are left as-is. Only the fetched library's own placeholder-prefixed exports are rewritten.

### 6.4 Optional compatibility-based remapping

When a consumer opts in, version-prefixed symbols may additionally be remapped at link time to collapse interchangeable versions of a library onto a single copy. This is layered on the same rewrite step; see [§15 Compatibility Patterns and Remapping](#15-compatibility-patterns-and-remapping).

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#shipping-compiled-objects-and-rewriting-their-symbols) — "Shipping compiled objects, and rewriting their symbols" explains why versioning lives in the linker's namespace, and the separator saga that landed on `%` over `@` and `__`.
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#two-packages-called-math) — "Two packages called `math`" explains why the symbol carries a hash of the URL rather than the URL, the manifest key, or a globally unique name.

---

## 7. Global Dependency Cache

Fetched dependencies are stored in a global cache shared across projects:

```zane
~/.zane/packages/<mangled_url>/<mangled_version>/
  src/
  artifacts/<target>/
    archive.tar.gz
    build/
  build/<target>/
```

The URL and version are mangled into safe path components using Go-style path mangling, after a normalization step that reduces the common Git URL forms to a common host-and-path shape:

1. The URL **scheme** (`https://`, `ssh://`, and the like) is stripped.
2. Any **SSH user prefix** (such as `git@`) is stripped.
3. Any **SCP-style host/path separator** `:` (as in `git@github.com:zane-lang/math`) is normalized to `/`.

Each `/` in the resulting URL then produces a new subdirectory level, so both `https://github.com/zane-lang/math` and `git@github.com:zane-lang/math` normalize to `github.com/zane-lang/math` as nested directories — which also means the HTTPS and SSH forms of one repository share a single cache identity rather than fetching twice. The path-safety check applies to the URL *after* these normalization steps: if the normalized URL or the version tag contains any character that is not safe to use directly as a path component — such as `:`, `@`, `%`, `?`, `#`, or any other character that would be illegal or ambiguous on the host filesystem — `zane add` **MUST** fail immediately with an error rather than attempting to mangle or escape the offending character. (The scheme, the SSH user prefix, and the normalized SCP `:` are exempt by construction; the check screens only the host-and-path remainder that actually becomes directory names.) (`%` is additionally reserved as the symbol separator of §6.1, so forbidding it in tags keeps the boundary after the version unambiguous.) The normalized host-and-path string that names the cache directory is also the input to the identity hash of §6.1, so one cache entry and one symbol identity always correspond.

Beside `packages/`, the cache holds the prebuilt C archives that packages' `package.coda` files name by URL, each as the file `~/.zane/archives/<sha256>`, named by the SHA-256 its row records ([`ffi.md`](ffi.md) §2.4). The hash alone names an entry, so every project and every dependency version that names the same archive shares one file.

The `src/` subdirectory holds the repository checked out at the verified commit, including its `lib/` source tree and artifact manifest. `artifacts/<target>/` holds the verified archive and its extracted original objects under the `build/` directory. `build/<target>/` holds the rewritten objects produced during `zane add`. Target triples used as cache directory names **MUST** be single path-safe components.

A ready prebuilt cache entry records the verified source commit, target triple, archive hash, and toolchain tag and verified commit used for rewriting. Reuse requires all recorded values to match the current request; a different target, changed commit, changed hash, or different rewriting toolchain pin invalidates reuse. Source-built objects are kept separately (§12.1). Adding the same dependency at the same version and target to another project reuses the ready entry without downloading and rewriting it again. The repository URL, not the asset host, determines the dependency's cache and symbol identity.

The path-safety rules above apply to the URL identity and cache components, not to artifact URLs. Artifact URLs are validated as HTTPS URLs (§3.1) and are never used directly as filesystem paths.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#one-cache-many-spellings-of-one-url) — "One cache, many spellings of one URL" explains why one URL identity is mirrored into a browsable path, why the HTTPS and SSH spellings normalize together, and why unsafe characters are rejected rather than escaped.

A fully expanded cache path for the `math` example therefore looks like:

```zane
~/.zane/packages/github.com/zane-lang/math/v1.1/
  src/
  artifacts/x86_64-linux-gnu/
    archive.tar.gz
    build/
  build/x86_64-linux-gnu/
```

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#release-assets-with-committed-hashes) — "Release assets with committed hashes" records how downloaded originals and rewritten objects are kept apart.

---

## 8. Importing a Dependency's Shelves

Source code imports a dependency's shelf by its import path ([`packages.md`](packages.md) §3.1): the key the project's manifest gives the dependency, then `.`, then the shelf's own name:

```zane
import std.math;
```

And uses its members through the shelf's name:

```zane
math$vec(...)
```

The key names the dependency's library in the import and nowhere else; no use site writes it. `import std.math` is one of several import forms; the form a file writes fixes how that shelf's members are spelled at the use site ([`packages.md`](packages.md) §3.3). A project's packages reach the **public shelves** ([`packages.md`](packages.md) §4.3) of its direct dependencies and no others. A shelf that a dependency reaches only through its own dependencies is imported by adding its library to `deps`. Source code never writes version-prefixed names.

Two dependencies may each ship a shelf called `math`, and a dependency's shelf may share its package name with a package of the importing project, since their import paths differ: one file may import `std.math` and another `impostor.math`. A file whose imports would give both the spelling `math` gives one of them an `as` alias ([`packages.md`](packages.md) §3.4):

```zane
import std.math;                   // std's math, as `math`
import impostor.math as fakeMath;  // impostor's math, as `fakeMath`
```

A shelf's members are qualified in each file by the spelling that file's imports give the shelf, so `math$pi` reads `std`'s `math` in a file that imports `std.math` and `impostor`'s in a file that imports `impostor.math`.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#the-manifest-renames-or-drops-a-dependencys-package) — "The manifest renames or drops a dependency's package".
> **Story:** [`stories/packages.md`](../stories/packages.md#an-import-names-its-dependencys-library-and-a-library-holds-shelves) — "An import names its dependency's library, and a library holds shelves".
> **Story:** [`stories/packages.md`](../stories/packages.md#the-manifest-stops-renaming-shelves) — "The manifest stops renaming shelves".

---

## 9. Transitive Dependencies

When a dependency is fetched, the toolchain recursively reads its `zane.coda` and installs all transitive dependencies needed by that version before treating the dependency as ready to link.

A dependency **MUST** have a library with at least one public shelf. Resolution aborts with an error naming any dependency that has none. A dependency's program and test packages are never compiled, and a fetched project's `test-deps` block contributes nothing to the graph (§2.1).

> **Story:** [`stories/packages.md`](../stories/packages.md#a-projects-packages-move-into-lib-bin-and-test) — "A project's packages move into `lib/`, `bin/` and `test/`".

---

## 10. Package Dependency Graph

The package dependency graph **MUST** be a directed acyclic graph (DAG). Cyclic imports across package boundaries are not allowed.

If package `A` imports package `B`, then package `B` **MUST NOT** import package `A`, either directly or transitively through any chain of intermediate packages. A package therefore **MUST NOT** import itself, directly or indirectly. An import of an instance of a parameterized package is an edge to that package ([`packages.md`](packages.md) §2.6), whatever its arguments, so a parameterized package that imports an instance of itself is a cycle, and every chain of instances ends.

The compiler **MUST** detect and reject cyclic package dependencies at build time with an error message that identifies the cycle.

### 10.1 Single-package mutual references

Within a single package, source files may freely reference each other's declarations. A package is compiled as one unit, so mutual references among declarations in the same package are legal and do not constitute a cycle.

The acyclicity requirement applies only to the package-level dependency graph, not to intra-package references.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#no-cycles-between-packages-every-freedom-within-one) — "No cycles between packages, every freedom within one" explains why cross-package cycles are rejected rather than resolved, and why intra-package mutual reference is left untouched.

---

## 11. Multiple-Version Coexistence

Two dependencies may each depend on a different version of the same upstream library. Because symbol names carry the version tag and identity hash from fetch time (§6.1), both versions may coexist in one final link as long as all references are internally consistent. The same holds for two different upstream libraries that each publish a shelf of one name: their identity hashes differ, so their symbols do too.

This side-by-side coexistence is the default. A consumer may opt into collapsing interchangeable versions onto a single copy via compatibility-based remapping; see [§15 Compatibility Patterns and Remapping](#15-compatibility-patterns-and-remapping).

---

## 12. Platform Artifacts

A library publishes a release archive for each target it is prebuilt for and records it in `zane-artifacts.coda` (§3.1). The command that builds a program decides whether the build uses the archives:

- **`zane run` and `zane test` normally link prebuilt objects.** They start a program as soon as they can, and a release's objects arrive already compiled and optimized. §12.1 lists the cases in which they compile a dependency from source instead. Prebuilt objects are usable only if its verified manifest lists the requested target and its archive is available and passes verification (§5).
- **`zane build` compiles everything from source, as one unit.** It makes an optimized build, in which the compiler sees the whole program and adapts each dependency's code to it (§12.1).

Both kinds of build read the same pinned source, so the choice affects how fast a program builds and runs, not the code from which the toolchain builds it.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#zane-run-links-prebuilt-objects-and-zane-build-compiles-from-source) — "`zane run` links prebuilt objects and `zane build` compiles from source".

### 12.1 Compiling a dependency from source

The toolchain compiles a dependency from the verified source checkout under `src/lib/`, instead of linking its prebuilt objects, in three cases:

- **`zane build` makes an optimized build.** It compiles the program, the project's library packages and every dependency, transitive ones included, together from source as one unit. The compiler may therefore inline, evaluate, specialize and remove code across packages, whatever package declares it. `release` and `source` make no difference there, and the code of a path dependency (§12.2) joins the unit too. `zane build` reads no `zane-artifacts.coda` and downloads no release archive, so it can build for a target that a release does not list.
- **The manifest holds `source`.** A user who does not trust the shipped objects records `source` in the dependency's `from` column (§2.1). Every build of the project then compiles that dependency from source, `zane run` and `zane test` included, because the choice is part of the committed manifest. In `zane run` and `zane test`, its own dependencies still count as `release`.
- **The prebuilt objects do not fit the build.** `zane run` and `zane test` compile a `release` dependency from source, and report it, when the compiler has major `0` and the dependency pins a different compiler than the project does (§14), or when the prebuilt objects hold values that a `comptime` call read from the arguments of the build that made them ([`effects.md`](effects.md) §5.6). The dependency's artifact manifest **MUST** still list the requested target. Under a different compiler the toolchain downloads no archive, so an unavailable one does not stop the build. Build arguments show only in the verified archive, so in that case an unavailable or invalid archive is still an error (§5).

```sh
zane add math https://github.com/zane-lang/math v1.1 --from-source
```

Different versions stay apart in one unit as they do in separate objects (§11): the version tag and identity hash of §6.1 belong to each symbol. `zane build` neither reads nor writes compiled objects in the global cache.

`zane run` and `zane test` compile each dependency that they build from source into objects of its own. Those objects get the symbols that rewriting would give them (§6.1), and the toolchain caches them separately from prebuilt ones, with the source commit and compilation toolchain tag and verified commit recorded. An object compiled for the program it links into reads every place that program's spawned calls never write back into ([`concurrency.md`](concurrency.md) §4.4) without a snapshot; it is kept under `build-from-source/<target>.<places>/`, `<places>` naming the hash of the file of those places the compiler writes, and is reused only by a program whose places hash to the same value. An object compiled for any program, as when remapping (§15) moves what it names after it is built, is kept under the `build-from-source/<target>/` directory. A source-build request **MUST NOT** be satisfied by a downloaded prebuilt cache entry.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#zane-run-links-prebuilt-objects-and-zane-build-compiles-from-source) — "`zane run` links prebuilt objects and `zane build` compiles from source".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#prebuilt-objects-link-only-under-the-same-compiler-at-major-0) — "Prebuilt objects link only under the same compiler at major `0`".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#where-a-dependencys-code-comes-from) — "Where a dependency's code comes from".

### 12.2 Local path dependencies

A `from` value that is a path names a local project directory. A path that begins with `/` is absolute, and any other path is relative to the root of the project being built. The toolchain compiles that project's library packages from its `lib/` directory on every build instead of fetching the pinned commit. The path project's own `zane.coda` and `zane-lock.coda` supply its dependencies, which follow the normal pinned fetch rules.

```sh
zane dev geometry ../geometry
```

- In `zane run` and `zane test`, the compiled objects undergo the symbol rewriting of §6.1 with the dependency's pinned version tag and the identity hash of its locked URL, so they link exactly where the pinned release would. In `zane build`, the code is compiled with the rest of the program (§12.1) under the same tag and hash.
- The objects of a path build never enter the global dependency cache (§7). A prebuilt C archive that the path project's library packages name by URL does, since its hash alone names its entry ([`ffi.md`](ffi.md) §2.4).
- A path that does not exist, or holds no `zane.coda`, fails the build with an error naming the key and the path.
- A project whose manifest has a path `from` in a `deps` row cannot be released (§3.2).

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#where-a-dependencys-code-comes-from) — "Where a dependency's code comes from".

---

## 13. Build Flow

At a high level, dependency resolution proceeds in this order:

1. read local `zane.coda` and `zane-lock.coda`, and abort if their keys are out of sync (§2.2)
2. validate the dependency URLs and version tags for path safety (§7)
3. resolve each recorded tag and verify its commit against the corresponding lock file (§4), for every dependency whose `from` is not a path
4. fetch and check out each verified commit into `~/.zane/packages/<mangled_url>/<mangled_version>/src/`
5. recursively read the dependency manifests of each verified checkout and each path dependency (§12.2), apply the same pin checks, and reject cycles, identity-hash collisions, a dependency with no public shelf, or a dependency whose `zane-version` is of a major other than the project's or newer than the project's (§2.1, §6.1, §9, §10, §14)
6. in `zane run` and `zane test`, for each dependency that the build reaches and that counts as `release` (§2.1), read its committed artifact manifest and select the row of the requested target (§3.1), and compare its compiler pin with the project's (§14); compile a reached dependency whose pin does not fit, and every reached `source` or path dependency, as §12.1 and §12.2 describe
7. in `zane run` and `zane test`, for each reached `release` dependency whose compiler pin fits, reuse a matching ready entry (§7), or download the archive, verify its SHA-256 before extraction, and safely extract its original objects into `artifacts/<target>/build/` (§5); when those objects hold values that a `comptime` call read from build arguments, make no ready entry of them and compile the dependency from source instead (§12.1); for every build, download each C archive that a package the build reaches names by URL for the target to `~/.zane/archives/<sha256>`, unless the cache holds it, verifying its SHA-256 ([`ffi.md`](ffi.md) §2.4)
8. on a prebuilt cache miss, rewrite the library's own `!`-prefixed exports with the resolved version tag and identity hash, write the results to `build/<target>/`, and mark that cache entry ready only after success; on a matching ready cache hit, use the existing rewritten objects without repeating the rewrite
9. for any dependency listed in the top-level `remaps` block, group the required versions by declared `version-pattern`, collapse interchangeable versions onto the chosen version, and remap displaced references; keep non-interchangeable versions side by side, warning on divergent patterns (see [§15](#15-compatibility-patterns-and-remapping))
10. in `zane build`, compile the program package and every package it reaches from source as one unit (§12.1), and link it with their C archives; in `zane run` and `zane test`, link the program package being built, with the project's library packages it reaches compiled locally, against the selected target's cached objects, using the separate source-built entry for a dependency compiled from source (§12.1) and the path build for a path dependency

A test build ([`packages.md`](packages.md) §7.2) runs the same steps with the `test-deps` rows counted among the project's direct dependencies, and links the test package as the program.

---

## 14. Toolchain Version

The `zane-version` field in `zane.coda` names a compiler release by its tag, `vMAJOR.MINOR`. It records the oldest compiler that builds the project's code. The `zane-commit` field of `zane-lock.coda` records the commit that tag must resolve to (§2.2).

- **One compiler builds the whole graph.** The compiler the project's own `zane-version` names compiles the project and every dependency built from source or from a path (§12), and it rewrites, remaps, and links every object of the build. A consumer is compiled against its dependencies' source and emits the generic instances it needs from their bodies, so that compiler also reads the source of every library in the graph. Prebuilt objects are the exception: the compiler that the dependency's own `zane-version` names compiled them (§3.2). `zane build` links none, so one compiler makes all of a program's Zane code.
- **A major keeps compatibility.** A compiler builds any code that an earlier compiler of the same major builds, with the same meaning, and links the objects such a compiler wrote. Compilers of different majors make no promise about each other. Major `0` is exempt: a release of major `0` carries no compatibility guarantee toward the releases before it.
- **At major `0`, prebuilt objects need the same compiler.** Two compilers of major `0` may lay out one value differently, and a linker does not detect the mismatch. The toolchain therefore **MUST NOT** link a dependency's prebuilt objects unless the dependency and the project pin the same compiler, by both `zane-version` and `zane-commit`. Otherwise it compiles the dependency from source (§12.1). `zane build` links no prebuilt objects, so the rule never affects it.
- **A dependency's `zane-version` is a floor.** In the manifest of the project being built, `zane-version` names the compiler, for its programs, its library packages, and its tests alike. In a fetched manifest, it names the oldest compiler that builds that project. Dependency resolution **MUST** reject a graph that holds a dependency whose `zane-version` is of a major other than the project's, or newer than the project's, and the error names each such dependency and the compiler it needs.
- The tag covers the compiler alone. The compiler supplies the grammar and the intrinsics — none of which name a declaration in any package ([`syntax.md`](syntax.md) §2.7, [`control-flow.md`](control-flow.md) §4.1) — so pinning it fixes the language without fixing any library.
- **No library is coupled to the toolchain tag, `core`'s included.** Every library, the library that holds `core` among them, is an ordinary dependency, fetched, versioned, pinned, and remapped like any other, with its own `deps` row in `zane.coda` and entry in `zane-lock.coda`.
- Nothing has to preserve backward compatibility across a library's releases. A library that changes incompatibly does not force its consumers forward: versions coexist side by side under version-prefixed symbols (§6, §11), and a project that wants two of them collapsed opts in through `remaps` (§15). That holds for the fundamental types exactly as it holds for anything else — a program may reach two versions of `Int`, and remapping collapses them when their compatibility windows mark the collapse as safe.
- `zane-commit` is subject to the same tag/commit verification as every `resolutions` row (§4): a moved toolchain tag is detected, not silently trusted.
- The `zane` command that reads the manifest is not part of the toolchain the tag pins. It installs the compiler the tag names and runs it, so one installed `zane` command builds projects pinned to any toolchain tag of major `1` or later. Major `0` is exempt: a `zane` command drives only the major-`0` releases that take the command-line interface it was written against, and a project pinned to an earlier one moves its pin to a release the command drives by naming that release's tag to `zane toolchain update` (§2.3).

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#core-becomes-part-of-the-language-again) — "`core` becomes part of the language again".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#core-becomes-an-ordinary-package-over-a-primitive-floor) — "`core` becomes an ordinary package over a primitive floor".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#the-zane-command-is-not-pinned-by-zane-version) — "The `zane` command is not pinned by `zane-version`".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#zane-version-becomes-the-oldest-compiler-a-package-builds-with) — "`zane-version` becomes the oldest compiler a package builds with".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#the-zane-command-drives-only-current-compilers-while-zane-is-at-major-0) — "The `zane` command drives only current compilers while Zane is at major `0`".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#the-compiler-pin-moves-out-of-resolutions) — "The compiler pin moves out of `resolutions`".
> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#prebuilt-objects-link-only-under-the-same-compiler-at-major-0) — "Prebuilt objects link only under the same compiler at major `0`".

---

## 15. Compatibility Patterns and Remapping

By default, when two parts of the dependency graph require different versions of the same library, both versions are linked side by side using version-prefixed symbols (§6, §11). Compatibility-based remapping is an **opt-in** optimization that collapses such versions onto a single copy when doing so is declared safe, eliminating the duplicate.

> **Story:** [`stories/dependencies.md`](../stories/dependencies.md#opt-in-remapping) — "Opt-in remapping" develops the author/consumer split, why `remaps` names URLs rather than keys, and the unchecked-ABI cost the whole design is built to contain.

### 15.1 Roles: author declares, consumer decides

- **Author (`version-pattern`).** A library's author publishes a `version-pattern` in the project's own `zane.coda`. It grants no permission by itself: it declares the range of the project's own versions that are interchangeable at the ABI level. It never forces remapping on or off.
- **Consumer (`remaps`).** The top-level project decides which dependencies to remap via a `remaps` block listing their canonical URLs. This is the **only** place the remap decision is made. A listed URL may name a direct dependency or one that appears only transitively — the URL is the canonical identity, so any project in the resolved graph can be named unambiguously even when it has no local key — and listing it needs no version pin, so opting in a transitive dependency adds no version-management burden. `remaps` blocks in transitively-fetched libraries' manifests are ignored; an intermediate library cannot force a dependency of its own to be remapped or kept separate. There is no wildcard or global opt-in: each remapped dependency is named explicitly in the top-level manifest.

Remapping of a library occurs only when the consumer enables it **and** the published patterns make it ABI-safe. Otherwise the versions coexist unchanged.

### 15.2 Pattern syntax

A `version-pattern` mirrors the shape of the project's version tags, replacing each **numeric** component with a marker:

The conventional tag is `vMAJOR.MINOR`, with the pattern `v*.+`: "same major; prefer the highest minor". It has no patch number, so an author can maintain each major on its own, with every fix a new minor of its major. The language of patterns is not limited to that shape, and the longer patterns below show the rest of it.

- `*` — **fixed boundary.** This component must match exactly for two versions to be interchangeable. It carries no priority and does not participate in selection. (Typically the major component.)
- `+` / `-` — **directional and priority-bearing.** `+` means the component is upward-substitutable (a higher value is a valid replacement); `-` means downward-substitutable. The marker is repeated to encode priority.

Markers replace only numeric components. A leading `v` on a tag or pattern (the conventional version prefix) is stripped first; the remaining string is then split into components on `.`. A component is a **marker position** if and only if it consists entirely of one repeated marker character (`*`, `+`, or `-`), for example `*`, `+`, `++`, `-`, or `--`. Any component that contains any other character — text like `rc`, `alpha`, `0-rc`, or digits — is a **literal position** regardless of whether it begins with a marker character: `-rc` within a component is literal, `-` alone is a marker. No escaping is needed or supported; the rule is unambiguous from the component's content alone. So `v*.+.++` strips to `*.+.++` and splits to the marker components `*`, `+`, `++`, matching the major/minor/patch of a tag like `v6.2.9`. A pattern thus has no directional ordering over pre-release identifiers; they participate only as literal matches.

Because components split strictly on `.`, a pre-release identifier joined by another character — `v1.2.3-rc.1`, whose third component is the literal `3-rc` — fuses the patch number into a literal and so cannot be ordered directionally. An author who wants directional remapping to extend over pre-release numbers should therefore separate them with `.` in the tag itself — `v1.2.3.rc.1`, paired with a pattern like `v*.+.++.rc.+` — so the numeric parts land in their own components where a marker can replace them. This is a tag-naming convention, not a toolchain feature: the pattern language treats whatever the `.` split produces, and only `.`-separated numerics are markable.

**Priority is repetition-based: fewer repeats give higher priority** (as with markdown heading levels, where `#` outranks `##`). `+` outranks `++` outranks `+++`. Priority is always explicit — there is no positional default — so a pattern is fully self-describing in isolation.

Example: for a project that also numbers its patches, `v*.+.++` reads as "same major; among interchangeable versions prefer the highest minor first (`+`, top priority), breaking ties by highest patch (`++`)."

#### 15.2.1 Validation rules

- Every `+`/`-` component **MUST** carry an explicit priority via its repetition count.
- No two `+`/`-` components may share a priority level. A pattern with a duplicate level is **rejected at parse time**; this strict total order makes selection deterministic.
- `*` components carry no priority and are excluded from the ordering.
- A marker position that contains anything other than `*`, `+`, or `-` is malformed and **MUST** be rejected at parse time. Literal positions must contain only the characters of the tag shape they match.

### 15.3 Selection ("best of both")

With remapping enabled for a library, the toolchain considers the set of versions required across the graph and groups them by their declared `version-pattern` string:

1. Within a group sharing an identical pattern, a candidate **replacement** version may **substitute** for a **required** version (the replacement standing in for the required version's references) when every `*` component is equal and the directional components pass a **hierarchical** comparison: the `+`/`-` components are examined in priority order (highest priority — fewest repeats — first), and at the first component where the two versions differ, the **replacement's** value must satisfy that component's declared direction relative to the **required's** — strictly greater for `+`, strictly smaller for `-`. Once a higher-priority component satisfies its direction, lower-priority components are unconstrained — so a minor bump that resets the patch to `0` still substitutes. Versions equal in every component substitute trivially.
2. The **chosen** version is the optimum under this priority order — for `+` the greatest value at the highest-priority component, for `-` the least, with lower-priority components breaking ties — provided it may substitute for every other version in the same interchangeable window (those sharing equal `*` components). The strict total order guarantees a single deterministic winner, so the link is reproducible.
3. References to the displaced versions are remapped onto the chosen version and the displaced copies are dropped from the link.

### 15.4 When versions are not interchangeable

- **Same pattern, out of window** (for example, a `*` major component differs): the versions are kept side by side, as in the default model. This is expected and produces **no warning**.
- **Different patterns**: versions of the same library that declare *different* `version-pattern` strings are never remapped onto each other. They are kept side by side and the toolchain emits a **one-time informational warning during dependency resolution** (not on every build, and not a security error) noting that divergent patterns prevented full deduplication. Other versions that do share a pattern still collapse normally.
- **Tag shape mismatch**: a version tag whose structure does not match the project's `version-pattern` — a different number of numeric components, or extra parts such as pre-release identifiers that the pattern's literals do not match — is treated as non-interchangeable. It is never remapped and is kept side by side. This is an expected consequence of heterogeneous tags and produces **no warning**.

### 15.5 Safety: this is an ABI assertion on compiled objects

In `zane run` and `zane test`, remapping rewrites a caller's symbol references to point at a different version's compiled objects, after the toolchain compiled the caller against the versions its own lock file pins. This holds for prebuilt objects and for objects compiled from source (§12.1). The author's `version-pattern` therefore asserts **ABI** compatibility across the window — identical signatures, type layouts, and calling conventions — which is a stronger promise than source/API compatibility. A wrong assertion produces silent undefined behavior at link time, with no compile-time check to catch it. `zane build` compiles the caller against the chosen version instead, so a signature that no longer fits is a compile-time error there; a program that builds with `zane build` can therefore still rest on a wrong assertion in `zane run`. For this reason remapping is opt-in per consumer — a library is remapped only when listed in `remaps`, and the default is safe coexistence — and it always degrades to safe coexistence when a single common version cannot be shown interchangeable.

### 15.6 Mechanism reuses pull-time rewriting

In `zane run` and `zane test`, remapping is a link-time pass layered on the symbol rewriting of §6.1. In `zane build`, references to a displaced version resolve to the chosen version as the unit is compiled. Exact pins are untouched: every required version — direct or transitive — remains recorded in the `zane.coda` / `zane-lock.coda` of the project that depends on it (§2.2) and is fetched. The link-time pass only chooses which cached objects to link and rewrites the displaced references — conceptually `v6.2%3f9a1c02b7e4d6a8%math$vec → v6.3%3f9a1c02b7e4d6a8%math$vec` — onto the chosen version. Only the version tag changes: every version of one library shares its identity hash, so the rewrite never moves a reference from one library to another.
