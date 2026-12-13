# Writing Zane Stories Docs

This guide describes the conventions for writing and maintaining **stories documents** in [`stories/`](../stories/). Follow it when adding a new stories document or extending an existing one. Its sibling, [`writing-spec-docs.md`](writing-spec-docs.md), governs the normative spec documents in [`spec/`](../spec/).

---

## 1. What a Stories Doc Is

The spec states *the language's behaviour*. A stories doc records *how the language came to behave that way* — the reasoning, in the order it actually unfolded. The two are kept in separate folders because they have different jobs and different audiences.

A stories doc is **not normative**: nothing in it overrides a spec rule. The spec is the source of truth; a stories doc explains the thinking behind it. If the two ever disagree, the spec wins and the story is what gets fixed.

The reasoning lives in its own folder, rather than in a table at the foot of each spec doc, for one reason: **a table flattens.** Genuinely complex reasoning — the alternatives weighed, the tension resolved, the cost accepted — does not fit a one-sentence cell. A separate file lets the reasoning have the room it needs, and lets the spec stay terse.

**A stories doc reads like a history, not like a spec.** A spec entry is a rule. A story is the account of how that rule came to be — the situation that forced a choice, the roads not taken, the reasoning that settled it, and the cost it carries. Crucially, the unit is **not the individual decision.** Decisions do not exist as tidy, separable atoms; they crystallize out of a line of reasoning, in response to a pressure, often several at once. An author who writes one short justification per spec section misrepresents that process, as if the author had been thinking decision-by-decision while actually following a thread. A stories doc follows the thread instead.

---

## 2. Document Shape

A stories document is a title, a `> **See also:**` pointer to the spec, and a small number of **chapters** in the order the thinking moved through them. Each chapter is a *theme* — a phase of the design in which one pressure was met and resolved — and it reads as flowing prose that runs from one chapter into the next. Chapters are marked by `## ` headings and **nothing else**: there are no `---` separators between them, and the prose carries the reader across each boundary on the thread of cause and consequence.

```
# Stories: <Topic>

> **See also:** [`spec/<topic>.md`](../spec/<topic>.md) — the rules these chapters explain.

## <Chapter name>

<the chapter — flowing prose. Opens on the situation that forced a choice,
tells what was decided in response (usually several related things at once),
the roads not taken, and the cost. Links to specific spec points by permalink
when it discusses them (§4), and to sibling chapters by anchor (§4.3).>

## <Chapter name>

...
```

Leave a blank line above and below every `## ` chapter heading — a repository-wide rule that is machine-checked; see [`markdown-formatting.md`](markdown-formatting.md).

Do **not** open the file with a paragraph explaining the purpose of stories documents or their workings — that is this guide's job, not the file's. A reader who opens `stories/generics.md` wants the generics story, not a preamble. Start with the title, the `> **See also:**` line pointing at the matching spec doc, and then the first chapter.

### 2.1 File name and location

A stories document **mirrors its spec document's file name**: the story behind [`spec/generics.md`](../spec/generics.md) lives at [`stories/generics.md`](../stories/generics.md). One stories file per spec file. This makes discovery mechanical — same name, sibling folder — and gives the anti-drift habit a simple form: *editing `spec/X.md`? check `stories/X.md`.*

Do not create one file per chapter (too fragmentary) or one file for the whole language (unnavigable). The cross-cutting, language-wide *why* belongs in [`stories/foundations.md`](../stories/foundations.md); a topic stories doc cross-references it rather than restating it.

### 2.2 A chapter is a theme, not a decision

A chapter is a **phase of the design** — an episode in which one pressure was met and resolved — and it almost always settles **several related decisions at once**, because that is how they were actually made. It is named by a `## ` heading that states the *theme* plainly (§2.3), not a single spec rule.

This is the rule to hold on to: **do not write one chapter per spec decision.** A spec section is a fine-grained rule; a chapter is the coarser line of reasoning that produced a cluster of such rules. Group decisions that were forced by the same pressure into one chapter and let them play out as a single story; conversely, one large decision may run across several chapters if the thinking really arrived in stages. Let the chapter boundaries fall where the *reasoning* has joints — typically a handful of chapters per file — not where the spec has section numbers. There is no required template below the heading, no labelled parts, no metadata ritual. Everything under the heading is the story.

A chapter is **not pinned to a spec section.** It is free to range across whatever the episode touched. It *should* link to specific spec rules where it discusses them (§4), but those links serve the reader; they are not a structural anchor, and a chapter is never reshaped just to line up one-to-one with a `§N`.

### 2.3 A heading names the event

A chapter heading names the chapter's subject and the decision taken in it. It is read out of context more often than in it: in the file's outline and as the quoted text of every `> **Story:**` pointer (§4.4), where a reader decides from the heading alone whether to follow the link. So it names the construct by the word the spec uses for it — `spawn`, the anchor, a value sum, `@` — and states the outcome: what was adopted, dropped, split, merged, or renamed. A short noun phrase ("URL identity and the two-file manifest") and a plain clause ("Casing separates types from values") both do this.

The test is to read the heading without the chapter. A reader who knows the spec should be able to say which rule it explains and roughly which way the decision went. A heading that only makes sense once the chapter has been read is a teaser, and it is rewritten until it passes.

Teasers fail in a few recurring ways:

- **A withheld subject.** "The *X* that *Y*", where *X* is a generic noun — the keyword, the word, the check, the ban, the owner — and *Y* a riddle about it. The chapter's text identifies the construct, but the heading does not name it; the rewrite names that construct.
- **A metaphor standing in for the subject.** A chapter may build its argument on an image, but the heading names the construct or rule the image stands for, since a reader meets the heading before the image is explained.
- **Personification.** A heading in which a construct "wanted", *outran*, *outlived*, or *could not contain itself* treats a rule as a character. State the rule's effect.
- **A paradox or punchline** that inverts an expectation the reader has not formed yet. State the outcome instead of staging a surprise.
- **A question.** A heading answers; the chapter does not open by posing a puzzle in its title.
- **Editorial framing** that grades the decision ("against the hype") instead of naming it. The verdict belongs in the prose, where it can be argued.

Each heading on the left fails the test; its rewrite on the right names the same chapter.

| Teaser | Plain |
| --- | --- |
| The keyword that was neither | `and` and `or` become `*` and `+` |
| The sum that could not contain itself | A value sum may recurse |
| The word every namespace shares | `intrinsic` names the whole `@` space |
| The check that fired once, and the move that outran it | An `&` store compares root symbols |
| Two doors, not a colored box | Failure as a second exit, not a `Result` value |
| What does a receiver receive? | Renaming the receiver to the subject |

A plain heading may still have a voice. "No turbofish: passing types as values" and "Doing without `while`" carry a point of view and still name exactly what the chapter settles; the rule is against hiding the subject, not against style.

---

## 3. Writing the Chapter

A good chapter tends to move through four parts — but as *prose*, never as labelled sections:

- **The situation.** What pressure forced a choice here at all — the cause. A chapter that records no real pressure is probably not a chapter; it is a rule, and the spec already has it.
- **The roads not taken.** The alternatives, and why each lost. Where they exist, this is the highest-value part — it is precisely what a spec cannot hold — so tell it in sentences ("We could have done X, the way C++ does, but…"), not as a bulleted list of rejects. Record only alternatives that were genuinely weighed. If the design had one obvious answer, or an alternative came up only as a passing suggestion that nobody seriously considered, say so plainly or leave the part out. Never construct a rejected road to fill the shape.
- **The resolution.** What was decided, and the reasoning that settled it.
- **The cost.** The losses the decision causes, the work it defers, the questions it leaves open. Where a decision carries a real cost, naming it is the most valuable service a chapter offers — it is the part later readers will most want to have been told, and a chapter that lists only upsides usually shows that the author left the cost unexamined, not that there wasn't one. But this is a strong recommendation, not a requirement: do not invent or inflate a downside just to have one. If, after genuinely looking, the honest account is that the decision cost little or nothing, state that finding plainly rather than manufacturing a drawback the spec does not bear out.

**The reason comes first.** A chapter opens by establishing why it exists: the pressure that made the decision necessary comes before the decision itself. The reason takes as long as it takes. It may be one sentence or several paragraphs, a single irritation that had been on our minds for a long time or several pressures arriving at once, a sudden discovery or a gap the previous chapter left. What is fixed is the order: the reader understands the problem before meeting the answer, because a solution read after its problem is intuitive and the same solution read first is arbitrary. It is the real reason, as it happened, not one reconstructed to make the transition tidy. A hook that holds the problem back to build suspense ("it is the kind of break that matters most: silent") breaks the order as surely as opening on the answer does.

Frame a cost as an *inherent* property of the design, never as a migration burden. A project names the compiler that builds it, and while the language is at major `0` a compiler release may change anything (see [`dependencies.md`](../spec/dependencies.md) §14), so there is no existing body of code that a change must avoid breaking — never state a decision's cost as porting or breaking old code. Name the inherent cost instead: the programs and patterns the language now makes harder or impossible.

Let the length flex with the episode: a minor turn is a paragraph, a foundational one runs to pages.

**Order chapters by the path the thinking took**, not by spec section order and not by tidy importance. A chapter usually opens where the previous chapter left off — one choice creates the problem the next one solves — so the natural order is causal and roughly chronological, and because there are no separators, the opening sentence of each chapter should carry the reader across the seam ("With identity settled, the next question is…", "Shipping prebuilt objects raises a problem the moment…"). The same goes for a chapter's last sentence: it ends on the cost or hands the reader to the next chapter by saying what that chapter settles, never on a cliffhanger that withholds it. "When" here means *relative to the other decisions* ("once we had settled X, the next pressure was Y"), not a calendar date; record a real date or commit only if it genuinely matters. Recording the discarded attempts in the order they were tried is often clearer than a tidy after-the-fact summary: it shows *why* the final design has the shape it does, and it stops a future reader from re-walking roads already known to be dead.

### 3.1 Coined terms are defended here

When the topic **coins, renames, or reserves a term of art** — one that earns a [`glossary.md`](../spec/glossary.md) entry (`verb`, `mould`, `subject`, `settled`, `roaming`, and their kin) — the story is where its name is argued, and this is a requirement, not an optional flourish. The glossary records only the short "why this name"; the developed case — the candidates weighed, why each rival lost, why the winner won — is design history like any other decision, and it belongs in the chapter that introduces the concept the term names, told as prose (see [`naming-terms.md`](naming-terms.md) §6). A term whose name was a genuine choice is not fully recorded until that choice is defended in a story. The one exception is a term whose name is self-evident — its everyday sense maps straight onto the concept, with no rival to reject — which needs no such passage.

When a term is **renamed**, do not back-date the old name out of earlier chapters. The old chapters were written when the old name was true, and that history stands; open a *new* chapter (or extend the relevant chapter) that records the change and why it came — the way [`stories/memory.md`](../stories/memory.md) added a chapter for each renaming of `&` — ref, tether, guest, reference — rather than rewriting the chapters that still use the older words. This is the [append-don't-overwrite](#5-updating-a-story-when-the-spec-changes) rule applied to vocabulary.

---

## 4. Linking to the Spec

A stories doc is joined to the spec, and its chapters are joined to each other. Two kinds of link do two different jobs, and they are written differently.

### 4.1 The companion pointer (living)

The top-of-file `> **See also:**` line, and the spec's own `> **Story:**` pointers back (§4.4), are **navigational**: each points the reader to the companion document. A reader following one wants the *current* doc, so these stay ordinary repo-relative links (`../spec/<topic>.md`, `../stories/<topic>.md`). They are expected to track the files as they move.

### 4.2 In-prose spec references (point-in-time → permalink)

When a chapter states "the spec says X" — when it quotes or leans on a specific rule as it stood when the chapter was written — that is a **point-in-time claim**, and it must be a **permalink** pinned to a commit, not a moving relative link:

```markdown
[`lexical.md` §5](https://github.com/zane-lang/spec/blob/<commit-sha>/spec/lexical.md#5-how-casing-disambiguates-the-grammar)
```

The reason is the update model (§5). A story accumulates; a chapter written today describes the spec *as it is today*. A relative link would silently re-point as the spec changes, so an old chapter would end up "citing" a rule whose current text no longer matches the chapter's claim — invisible drift, exactly the failure the anti-drift discipline exists to prevent. Pinning the link to the commit freezes the citation to the spec the chapter was actually written against, so a later reader can always see the rules as they stood *then* and judge the reasoning on its own terms.

Use a full GitHub blob permalink with a commit SHA (`/blob/<sha>/...`), not a branch or tag name — branches and tags move, which defeats the point. Pin to the latest commit that holds the spec text the chapter describes; for a chapter written alongside a spec change, that is the commit that change lands in. The visible link text should still name the file and section (`` `lexical.md` §5``) so the citation reads naturally; the SHA rides in the URL.

Linking like this is **recommended wherever a chapter discusses a specific rule**, but it is not mandatory and a chapter is never bent to accommodate one. A chapter with no spec link is fine; the companion pointer (§4.1) already connects the reader to the doc.

### 4.3 Between chapters

Chapters may — and often should — link to **each other**. A design decision rarely stands alone: one choice creates the problem the next one solves, and that lineage is itself part of the story. So let a chapter open where another left off — *"Once we had decided a call carries no type-argument list, a caller had no way to name a type that inference couldn't reach, so we needed…"* — and name the chapter it builds on. Link by the chapter's heading **anchor** — `[the parameter model](#the-parameter-model)` — so the chain is clickable; let the visible text stay a natural phrase. These are sibling links *within the stories folder*, so they are ordinary relative anchors (living), not permalinks. A reference to a chapter in a *different* stories file uses a sibling-relative path plus anchor: `[the generics story](generics.md#types-are-templated-functions)`.

### 4.4 The spec's pointer back

A spec section whose *why* is non-trivial ends with a pointer into the chapter that records it:

```markdown
> **Story:** [`stories/<topic>.md`](../stories/<topic>.md#<anchor>) — "<chapter name>".
```

The href ends in the chapter's heading **anchor** so the link scrolls straight there, and the quoted text is the heading itself. Put it where the curious reader is — at the section whose rule it explains. Because a chapter is a theme rather than a single decision, several spec sections may point at the same chapter — that is expected. When a chapter heading changes, its anchor changes too, so fix every inbound `> **Story:**` pointer in the same change.

GitHub derives the anchor from the heading mechanically: lowercase it, strip punctuation (commas, apostrophes, backticks, `&`, `#`), and turn each space into a hyphen. A stripped character that stood between spaces leaves a **doubled** hyphen — ``## Minting new `&` values`` gives `#minting-new--values` — which is correct; do not collapse it. Check every pointer against the heading it targets, in both directions.

Two chapters in one file must not share a heading. GitHub disambiguates a repeated anchor by appending `-1`, `-2`, and so on, so a pointer derived from the heading text alone lands on the first of them. Chapter headings name distinct themes (§2.2), so honouring this costs nothing.

---

## 5. Updating a Story When the Spec Changes

This is the discipline that makes the folder a *history* rather than a stale snapshot.

**Append, don't overwrite.** When the design changes, the old reasoning did not become false — it became *the previous chapter*. So when the spec moves, add to the story: open a **new chapter at the end of the file** — after everything already published, see the publication note below — that names the cause and what it forced — *"The shift to X meant the old Y no longer held, so we…"* — and pin its spec references to the new commit (§4.2). The discarded path stays on the page as the record of why the design used to take one form and now takes another; that causal trail is often the most illuminating passage in the file, and rewriting it away destroys it.

When the language changes, "append" is meant literally, and it has two teeth:

- **Do not rewrite a published chapter's account of the design.** Not to correct a claim the design has since retired, not to soften it, not to bring it in line with the present. A chapter records the design as it stood when it was written; a later chapter is where you state which claim stopped holding and why, naming the superseded claim explicitly — "the segmented-offset chapter had promotion rewrite the one anchor cell; that holds only while…". The old chapter gains only a supersession note, described below.
- **A new chapter goes after every published one**, never slotted between chapters that already exist. Chapter order is the order the thinking moved, and the file's tail is the present. Inserting into the middle rewrites the sequence even when no existing character changes.

**Mark a retired claim where it stands.** The new chapter records the story of the retirement, but only for a reader who gets that far. Most readers arrive mid-file, through a spec section's `> **Story:**` pointer (§4.4), and read the chapter it lands on as the current word. So when a change retires a claim a published chapter makes, the same pull request adds a **supersession note** to that chapter, directly after the paragraph that makes the claim:

```markdown
> [!NOTE]
> Superseded: <the claim, named in a few words, and what no longer holds>. See "[<later chapter heading>](#<anchor>)".
```

The note is a signpost, not a correction. It names the claim and links the chapter that retired it (§4.3); the reasoning, and whatever is true now, stay in that chapter, where they can be told in full. A note never replaces the new chapter — a claim with no chapter retiring it has nothing to point at, so write the chapter first. Keep to these limits:

- **One note per paragraph**, after it, never inside it. A paragraph with two retired claims names both in one note.
- **Only a retired claim earns one.** A later chapter that refines, sharpens, or finishes an earlier one without contradicting it needs no note; neither does an example written in syntax that has since changed, since every chapter shows the forms of its own time and a reader expects it to.
- **A note stays editable.** Unlike the chapter it sits in, a note records no history — it is a signpost to where the present account lives — so it may be corrected, reworded, or removed at any time. When the chapter it points to is superseded in turn, re-point the note at the newest chapter instead of adding a second one, so the reader takes one hop rather than following a chain.

**Editing a published chapter is the exception.** History is not carved in stone, but it is edited rarely and only on purpose. A published chapter may be adjusted only when the adjustment is the entire change: a pull request whose one purpose is to fix how the stories read — a heading retitled (§2.3), the voice fixed (§6), a structure §2 does not allow taken out, a passage reworded — and that changes nothing in `spec/` beyond the links it has to move. A change to the language never edits a published chapter in passing; it appends, and the old chapter gains at most a supersession note. Even in a dedicated change, every edit has to leave the chapter's claims standing: afterwards the chapter makes the same claims about the language's past behaviour and its reasons, at the same point in the history. An edit that changes one of those claims is a change to the history, and the new account goes in a new chapter instead. The one exception is a claim that was already false when the chapter was written: a misreported order of events, a reason that was never the reason, a citation to the wrong rule. That is an error in the record rather than a turn in the design, so a dedicated change corrects it in place.

A retitled heading has a new anchor, so the same change fixes every inbound link (§4.4), and those fixes are part of its one purpose rather than a second one: the href and quoted text of each `> **Story:**` pointer in `spec/`, the link in each supersession note, and the href of each sibling or cross-story link.

**The unit of publication is the pull request, not the commit.** "Published" means merged — present on the default branch. The chapters a PR is *itself* adding are still draft until it lands, so within that PR they may be rewritten, reordered, or have a new chapter inserted among them, however many commits it takes. A design decision reached late in review often belongs *before* the chapters already drafted on the branch, and putting it there is not a violation. That edit must not rewrite a merged chapter's claims or move a merged chapter.

**Review it by diffing.** Before committing a story change, read it against the branch you are merging into:

```sh
git diff --word-diff origin/main -- stories/<topic>.md
```

Comparing against what is published keeps the diff quiet while you rearrange your own branch's new chapters and shows every change to a merged one. Each change inside a published chapter is either a supersession note or, in a change that does nothing else, an adjustment that passes the claims test above; an edit that alters the chapter's account of the design belongs in a new chapter. New chapters land at the tail, after every published one.

Nothing runs this diff check for you. There is no CI job and no hook, because whether an edit changes a claim is a judgement no check could make. The rule is enforced by the author reading the diff before committing and by the reviewer reading it again on the branch, so a rewritten claim reaches `main` only if both skip it. Treat the diff as part of the commit, not as an optional audit.

**Consolidate dead threads, sparingly.** Appending forever would bury the present under history. So a chapter *may* be rewritten or folded down — but only when its narrative has become pure dead weight: it no longer illuminates the present design *and* is not interesting as history. That is a high bar, and consolidation is the one adjustment that may drop claims rather than keep them standing; like any other, it is the whole of its change. The default is to append; consolidation is the rare exception, not routine cleanup, and when in doubt you keep the history.

The contrast to hold in mind: the **spec** is rewritten to the present on every change — it states only the current design. The **story** accumulates — it records how the current design came to be. They have opposite update rules on purpose.

---

## 6. Prose Style

Stories docs share the spec guide's [§6 prose rules](writing-spec-docs.md): `` `backticks` `` for identifiers, `**bold**` for a term's first definition or a key claim, italics only for document names and semantic categories. But the register is looser than the spec's, because this is a story, not a definition:

- **The voice is the first-person plural "we" — always.** A stories doc is written as the collective voice of the design: *"we rejected X because…"*, *"we had already committed to…"*. Use **"we" even for a decision one person made alone** — the story speaks for the design, not the individual — and **never the singular "I."** This is a firm rule, not a preference: a story that slips into "I" is fixed to "we." Judgement and honest doubt belong in this voice too (*"the elegant framing oversells this"*): the spec stays neutral, the story need not — but it is always neutral about *who*, because it is always "we."
- **Past tense for the reasoning, present tense for the standing design.** Recount how a decision was reached in the past — *"we rejected that"*, *"we had already committed"* — because that is history. State the design as it *is* in the present — *"an `enum` is a closed set of peers"*, *"a call never carries a type-argument list"* — because that is still true. A chapter typically opens in the present to frame the situation, then moves into the past to tell the deliberation.
- **Long-form prose is the point.** The spec keeps sentences short and clipped; a story can breathe, run longer sentences, and carry a narrative thread within and across chapters. Readability as a history matters more than terse rule-statement here.
- **Be honest about costs.** Readers will trust the record later because it records the losses each decision accepted. Honesty cuts both ways, though: where a decision genuinely cost little, saying so is more trustworthy than inventing a drawback to look balanced (§3).

---

## 7. What Does Not Belong Here

- **Normative rules, syntax, type rules, MUST/MUST NOT.** Those are the spec's job. A stories doc references them; it does not restate or amend them.
- **Language-wide philosophy.** The cross-cutting thesis (staging, captured intent, strict-rules-buy-fast-codegen) lives once in [`stories/foundations.md`](../stories/foundations.md). A topic stories doc links to it.
- **Anything a reader needs in order to *use* the language.** If they need it to write correct Zane, it is normative and belongs in `spec/`. The stories folder is for understanding *how and why*, never for *how-to*.

---

## 8. Adding a New Stories Document

1. Create `stories/<topic>.md`, matching the spec file name exactly (§2.1).
2. Follow the shape in §2 — title, the `> **See also:**` pointer, then a handful of thematic chapters with `## ` headings and no `---` separators.
3. Write the chapters in the order the thinking moved (§3), grouping related decisions rather than splitting one chapter per spec rule, in the first-person-plural "we" voice throughout (§6).
4. Add a `> **Story:**` pointer from each non-trivially-justified section of the matching spec doc (§4.4), and pin in-prose spec references by permalink (§4.2).
5. For every term of art the topic coins that carries a [`glossary.md`](../spec/glossary.md) entry, make sure some chapter defends its name — the developed rationale the glossary only summarizes (§3.1).
6. Add a row to the stories table in [`stories/README.md`](../stories/README.md): one short phrase naming what the story is about. The row does not list chapters, so appending a chapter later leaves the row unchanged.
