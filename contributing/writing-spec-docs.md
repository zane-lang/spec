# Writing Zane Spec Docs

This guide describes the conventions for writing and maintaining spec documents in this repository. Follow it when adding a new document, extending an existing one, or editing any section.

Spec documents state *the language's behaviour*. The *why* — the reasoning, the alternatives, the accepted costs — lives in a separate place: see [`writing-stories-docs.md`](writing-stories-docs.md) for the stories folder and its conventions. Keeping the two apart is deliberate; this guide governs only the normative spec.

---

## 1. Document Inventory

Every spec document lives in [`spec/`](../spec/), and each file covers one topic area. Each topic has a single *canonical* home document. Its *why* lives in a sibling stories doc at `stories/<same-name>.md`.

If you need to mention a concept that is canonically specified elsewhere, keep the mention brief and add a cross-reference rather than duplicating rules.

When in doubt about where a piece of content belongs, ask: does it describe *the language's behaviour* (topic doc in `spec/`), *how to write a construct* (`syntax.md`), *which term the spec uses for a concept* (`glossary.md`), or *how a decision came to be made that way* (`stories/`)? If a reader needs it to write correct Zane, it is normative and belongs in `spec/`. If it only helps them understand a choice, it belongs in `stories/`.

See [`spec/README.md`](../spec/README.md) for the canonical index of every spec document and its purpose.

---

## 2. Required Document Shape

Every **topic spec document** must follow this top-to-bottom shape:

```
# Zane <Name>

One or two sentences describing what this document covers.

> **See also:** cross-references to related documents (optional but strongly encouraged)

---

## 1. Overview

Short orienting paragraph — what the feature is and why it exists.
Bullet list of the 2–5 core ideas.

---

## 2. <First Topic>

### 2.1 <Subtopic>

...
A section whose reasoning is non-trivial ends with a
> **Story:** pointer into stories/<name>.md   (see §3.4)

---

## N. Language Comparisons    ← only if comparisons apply to this document

Comparison tables and per-language breakdowns (see §4).

---

## N+1. Summary    ← only in topic docs with many rules

Two-column summary table (see §3.5).
```

A topic document **does not** contain a Design Rationale section. The reasoning lives in `stories/` (§3.4). Spec sections carry only the brief, in-place justification that a reader needs to *understand the rule as stated*; the developed why — forks, discarded alternatives, accepted costs — goes in the matching stories doc and is reached by a `> **Story:**` pointer.

### 2.1 Title line

```
# Zane <Name>
```

Always `Zane` followed by a descriptive noun phrase. Examples:
- `# Zane Memory Model`
- `# Zane Error Handling`
- `# Zane Effect Model`

### 2.2 Lead-in prose

One or two sentences immediately after the title, before the first `---`. Describes in plain English what the document covers. No heading — just body text.

```markdown
This document specifies Zane's memory model: how objects are owned and destroyed, how memory is laid out and allocated, and how references are kept from dangling.
```

### 2.3 See also block

Immediately after the lead-in, before the first `---`, if cross-references are useful:

```markdown
> **See also:** [`types.md`](types.md) for class/struct declarations. [`effects.md`](effects.md) for the effect model.
```

Use `>` blockquote with bold `**See also:**`. Link text is the filename. Description is a short phrase. Separate entries with `. ` (period space). Spec documents always link to siblings inside `spec/` using a bare filename — for example, `types.md` rather than `spec/types.md` — since they live in the same directory. A link into the stories folder uses a relative path: `../stories/types.md`.

### 2.4 Section separators (`---`)

Use a bare `---` line:
- Once after the lead-in (and optional “See also” block), before `## 1. Overview`.
- Between every top-level section (`## N.`).

Never put `---` between subsections (`### N.M`).

### 2.5 Section numbering

Top-level sections are numbered `## 1.`, `## 2.` and onward. Subsections are `### 1.1`, `### 1.2` and onward.

Rules:
- Do not skip numbers.
- Do not restart numbering.
- In topic documents, the Overview is always `## 1.`.

### 2.6 Structural exceptions

`syntax.md` is a canonical reference document, not a topic narrative. It still uses the same title style, lead-in prose, `---` separators, and numbered subsections, but it may start directly with grammar categories such as Declarations, Types, and Calls instead of a dedicated `## 1. Overview` section.

`glossary.md` is also a reference document rather than a topic narrative. It should still use the same title style, lead-in prose, `---` separators, and numbered groups / per-term subsections, but it does **not** need a topic-style Overview / Language Comparisons layout. Instead, it should organize terms into clear groups and, for each term, record:

- the preferred term
- a short meaning
- the reason for choosing that term
- the canonical home document for the full rule

Keep an entry short — near the file's median of roughly 50 words. `Meaning` is a summary, not the rule, and length is the mechanism of drift: an entry that reproduces its rule's structure — the enumeration, the exceptions, the cross-cutting conditions — is the entry that silently stops matching once the rule moves. If you find yourself restating the rule, cut back to what distinguishes the term and let the canonical home carry the rest.

For choosing a coined term in the first place — the qualities of a good term and
the weighing of candidates — see [`naming-terms.md`](naming-terms.md).

### 2.7 Blank lines around headings

Leave a blank line above and below every heading, at every level — including a `###` subsection heading whose first line is a table or a bullet list. The document's own title is the exception: nothing precedes it. This is a repository-wide rule, not a spec-only one, and it is machine-checked: see [`markdown-formatting.md`](markdown-formatting.md) for the committed config and the command.

---

## 3. Section Types

### 3.1 Overview

Every topic document begins with `## 1. Overview`. It contains:

- A short paragraph explaining the feature.
- A bullet list of 2–5 core ideas, each formatted as **`keyword`** with a brief explanation.

```markdown
## 1. Overview

Zane uses a **structural effect model** with a single user-facing effect modifier: `mut`.

- **Single ownership.** Every heap object has exactly one owner at all times.
- **Owner and reference.** An object is held by an owner; an `&` reference may access it without controlling its lifetime.
```

The Overview is orientation, not rationale: it describes the feature, and leaves out why it was chosen over the alternatives. If one of the core ideas is non-obvious, name it here in one line and point to the stories doc for the argument.

### 3.2 Core topic sections

Numbered `## 2.` onward. Write prose that explains *the language's behaviour*, grounded in the rules, with enough *why* that the rule reads as sensible rather than arbitrary. The *developed* why — the forks, the rejected designs, the costs — does not go here; it goes in the stories doc (§3.4). Include code examples in every subsection that has a non-obvious behaviour.

Do not include syntax grammar forms in topic docs. Those go in `syntax.md`. Cross-reference with:

```markdown
> **See also:** [`syntax.md`](syntax.md) §1 and §3 for declaration forms.
```

### 3.3 Language Comparisons section

Include this section only when Zane's design is meaningfully different from mainstream alternatives. See §4 for format.

### 3.4 Story cross-references

A spec document records its design reasoning **not** as an in-document table but in a sibling stories doc at `stories/<same-name>.md`, governed by [`writing-stories-docs.md`](writing-stories-docs.md).

At the end of any section whose reasoning is non-trivial, add a pointer:

```markdown
> **Story:** [`stories/memory.md`](../stories/memory.md#single-ownership-by-default) — "Single ownership by default".
```

Rules:
- Put the pointer at the section whose rule it explains, where a curious reader actually is — not only at the foot of the file.
- The quoted text is the story chapter's heading and the href ends in its anchor, so the link lands on the right chapter. A chapter is a theme spanning several decisions, so more than one spec section may point at the same chapter.
- A section whose rule is self-evident needs no pointer. Do not manufacture story chapters for trivial decisions.
- When you add or change a rule, extend the matching chapter (or add one) in the same change (see §8). The story is *appended to*, not rewritten — see [`writing-stories-docs.md`](writing-stories-docs.md) §5.

The `> **Story:**` pointer is a *living* link into the current story; in the other direction, when a story chapter quotes a specific spec rule it pins that reference to a commit with a permalink (see [`writing-stories-docs.md`](writing-stories-docs.md) §4). This replaces the former per-document Design Rationale table. The reason for the move is itself recorded in the stories folder.

### 3.5 Summary section

Include this section only in documents with many small rules that a reader might want to scan quickly.

Format as a two-column table: left column is the concept name, right column is the rule in one sentence.

```markdown
## N. Summary

| Concept | Rule |
|---|---|
| Class body | Fields only — no methods, no constructors |
| Constructor | Package-scope declaration; no `this`; returns `init{ }` |
```

### 3.6 Compiler behaviour a rule enables

The spec is about the language, not about a compiler. Some language rules exist to make compiler behaviour possible, though, and a few of those behaviours are distinctive enough to be part of the language's identity: implicit parallelism ([`concurrency.md`](../spec/concurrency.md) §2) and compile-time evaluation ([`effects.md`](../spec/effects.md) §5.3) are the examples.

Such a behaviour is stated next to the rule that enables it: in the subsection directly after that rule, when one subsection holds it, as compile-time evaluation follows capability access. The statement covers the compiler's permitted behaviour and the guarantee it gives a program, such as that a program cannot observe the behaviour. It never covers how the compiler does it: the algorithm, its bounds, and its heuristics belong in the compiler's own documentation.

Not every compiler behaviour needs a mention. Write a behaviour down only when it makes visible the benefit of the rule that enables it.

---

## 4. Language Comparisons Section

### 4.1 Feature matrix

A multi-column table comparing Zane against other languages on a set of boolean features.

```markdown
| Feature | Zane | C | Go | Rust |
|---|---|---|---|---|
| Unhandled errors are compile-time errors | ✅ | ❌ | ❌ | ✅ |
| Zero-cost (no stack unwinding) | ✅ | ✅ | ✅ | ✅ |
```

Use `✅` and `❌`. Use `⚠️ Note` for partial support.

### 4.2 Per-language comparisons

One subsection per language, formatted as:

1. A one-sentence description of that language's approach.
2. A side-by-side code block — the other language first, then Zane.
3. A two-column problem/solution table.

Example format (note: this example is fenced with four backticks so the inner code fences render correctly):

````markdown
### N.M Zane vs. Go (Multiple Return Values)

Go signals errors through a second return value that the caller is free to ignore.

**Go:**
```go
content, err := os.ReadFile("file.txt")
if err != nil { return "", err }
```

**Zane:**
```zane
 content String = fs:readFile("file.txt") ? err { abort err }
```

| Problem in Go | How Zane Solves It |
|---|---|
| The compiler does not enforce that you check the error return. | Every abortable call **must** have a `?` handler. |
````

The table header is always one of:
- `| Problem in <Language> | How Zane Solves It |` (problem/solution framing), or
- `| Difference | <Language> | Zane |` (neutral comparison framing).

---

## 5. `syntax.md` Conventions

`syntax.md` is the canonical grammar reference. It contains *only* surface syntax — the form of each construct, not its meaning.

### 5.1 What belongs in `syntax.md`

- Grammar production rules written as annotated code blocks.
- Legal and ILLEGAL examples of every syntactic form.
- Positional grammar: where keywords appear relative to each other.
- Nothing about a construct's *behaviour* — that belongs in the topic docs.

### 5.2 What does not belong in `syntax.md`

- Semantics, type rules, or compiler behaviour.
- Design reasoning (the why — that lives in `stories/`) or language comparisons.
- Anything that requires explaining *why*.

### 5.3 Referencing `syntax.md` from topic docs

In a topic doc, replace inline syntax descriptions with a cross-reference:

```markdown
> **See also:** [`syntax.md`](syntax.md) §1 and §3 for the complete declaration forms.
```

### 5.4 Code block language tags

Use the `zane` tag for all Zane source examples and pseudo-grammar forms:

````markdown
```zane
maxHp Int(100);
hp = computeHp();
```
````

Pseudo-grammar forms also use the `zane` tag:

````markdown
```zane
name Type(arg, ...)
name = expr
```
````

When showing declaration syntax, avoid examples that look like a symbol is being re-declared. If the symbol already exists, use `name = expr` rather than `name Type`, `name Type(...)`, or `name Type{...}`.

**Examples elide `import std.core$`.** `core` is a shelf of an ordinary dependency, which the spec's examples key `std`, so a real source file imports it before writing `Int`, `Bool`, `if`, or counted repetition ([`packages.md`](../spec/packages.md) §3, [`types.md`](../spec/types.md) §2.6). Repeating that line in every example would bury the point of each example, so every example is written as though the file already carried it, and `core`'s members appear unqualified. Write an `import` in an example only when the example is *about* imports. The same applies to the intrinsic namespaces, which need no import at all.

**Examples that print use a `console` in scope.** A real program prints through a console it was given: `main` receives one as a capability parameter and passes it on ([`effects.md`](../spec/effects.md) §6.1). Every example that prints is written as though a writable `core` `Console` named `console` were already in scope, and calls `console!print(...)`. A console received as a parameter is read-only ([`effects.md`](../spec/effects.md) §4.1), so an example that shows one being passed prints only where it is reached through `this`. Show where the console comes from only when the example is *about* capabilities.

Use the appropriate language tag (`c`, `go`, `rust`, `swift`, `python`, `zig`) for examples in Language Comparison sections.

### 5.5 ILLEGAL examples

Mark clearly illegal syntax or semantics with a `// ILLEGAL` or `// compile error` comment:

```zane
[Int|Node, Int] mut   // ILLEGAL: mut requires this as first parameter
[Unit|Int, this Node] // ILLEGAL: this must be the first parameter
```

---

## 6. Prose Style

### 6.1 Sentence length and density

Keep sentences short. One idea per sentence. Avoid nested clauses. Use active voice.

Good: *A reference never outlives its owner.*
Bad: *The lifetime associated with a reference is prevented from extending beyond the lifetime associated with its owner.*

### 6.2 Emphasis

Use `**bold**` for the first occurrence of a term being defined or for a key constraint.
Use `` `backtick` `` for all code identifiers, keywords, operators, and type names.
Do not use *italics* for emphasis. Italics are reserved for the names of other documents or for semantic categories the user is not expected to write (e.g., *read-only binding*).

### 6.3 Neutral register

A spec document states rules without arguing for them and without editorial voice. No first person, no "we chose", no "unfortunately". Judgement, opinion, and honest doubt about a decision belong in the stories doc, where the register is explicitly looser (see [`writing-stories-docs.md`](writing-stories-docs.md) §6).

### 6.4 Cross-references

Always link by filename, never by section title text. Include a `§` number after the link:

```markdown
[`memory.md`](memory.md) §3
```

When section numbers change, update inbound and outbound references in the same change. Stories docs do not need updating for a section renumber: a story's spec references are commit-pinned permalinks frozen to the spec as it was (see [`writing-stories-docs.md`](writing-stories-docs.md) §4.2), and the spec's own `> **Story:**` pointers anchor to chapter headings, not section numbers.

To reduce churn:
- Prefer adding new subsections to the end of an existing section when possible.
- Only renumber when necessary (but if you renumber, keep numbering contiguous).

At the end of a section that is closely connected to another document, add a `> **See also:**` line:

```markdown
> **See also:** [`effects.md`](effects.md) for the complete effect model.
```

### 6.5 Describe the present, not a migration

Do not frame a rule in terms of backward compatibility or migrating existing code. A project names the compiler that builds it (see [`dependencies.md`](../spec/dependencies.md) §14), so code keeps compiling with a compiler of the language it was written for; the spec describes only the language as it is now, never a migration path from an older form.

### 6.6 Name an `&` slot by its sigil

Call a field, element, or parameter declared `&T` an **`&` field**, an **`&` element**, or an **`&T` parameter**. Do not call it a "reference field" or "reference parameter". A *reference-type* field or parameter is one whose type is a reference type, and it owns or borrows its object, so a single hyphen would be all that separates owning from not owning.

---

### 6.7 Prose lint

[prose-lint](https://github.com/zane-lang/prose-lint) checks the prose of every Markdown file in the repository, `stories/` included, and the comments of every source file in a language its README lists. It reads no Go, Rust, Zig or D source, so the comments of those `langbench/` ports go unchecked. It reports personified verbs, placeholder nouns, sentences that end on a pronoun for their own subject, and filler endings. Run it from the repository root before committing, at the prose-lint commit that [`.github/workflows/prose.yml`](../.github/workflows/prose.yml) pins:

```sh
git clone https://github.com/zane-lang/prose-lint /tmp/prose-lint
git -C /tmp/prose-lint checkout "$(sed -n 's/^ *ref: //p' .github/workflows/prose.yml)"
uv run --frozen --project /tmp/prose-lint prose-lint .
```

The workflow runs the same command on every pull request. Rewrite a flagged sentence instead of suppressing the finding: prose-lint's README pairs each rule with example rewrites. A `prose-lint: ignore` comment is reserved for a genuine false positive that no natural rewrite avoids.

## 7. Adding a New Spec Document

1. Create `spec/<topic>.md` (kebab-case file name, no `_model` or `_handling` suffixes; the file name should match the term readers will look for).
2. Follow the required shape from §2.
3. Add a row to the appropriate table in [`spec/README.md`](../spec/README.md). A document that the index does not link to is not published on the website.
4. If the document introduces new syntax forms, add them to `syntax.md` and cross-reference from the topic doc.
5. Create the matching `stories/<topic>.md` stories doc (see [`writing-stories-docs.md`](writing-stories-docs.md)) and add `> **Story:**` pointers from the non-trivial sections.
6. If meaningful language comparisons exist, add a Language Comparisons section (§4 format).

Exception: if the document is `glossary.md`, follow the glossary-specific reference shape from §2.6 instead of the topic-document layout. Record each term's meaning, why the name fits, and the canonical home document. Do not add a Language Comparisons section, and do not create a stories doc: `glossary.md` is the one document without one, because a coined term's name is defended in the chapter that introduces the concept it names ([`writing-stories-docs.md`](writing-stories-docs.md) §3.1), leaving a glossary story nothing of its own to tell. `syntax.md` does have one — the decisions a surface form embodies, which no topic document owns, live in [`stories/syntax.md`](../stories/syntax.md).

---

## 8. Editing an Existing Document

- Do not remove section numbers — renumber instead (and update references; stories docs need no update on a renumber — see §6.4).
- Do not add `---` between subsections.
- Do not add semantics to `syntax.md`.
- Do not duplicate content between files — add it in the canonical place and cross-reference from others.
- When you add or change a rule whose reasoning is non-trivial, extend the matching chapter in (or add one to) `stories/<topic>.md` and add or update its `> **Story:**` pointer in the same change; if the change retires a claim a published chapter makes, that chapter also gets a supersession note ([stories guide §5](writing-stories-docs.md#5-updating-a-story-when-the-spec-changes)).
- When adding a new top-level section, insert it before Language Comparisons / Summary as required by §2, adjusting section numbers accordingly.
