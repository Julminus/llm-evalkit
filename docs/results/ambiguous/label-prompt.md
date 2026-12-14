# S6aa labelling briefs (fixed before any answer exists)

Committed with the prereg ([`../../prereg-ambiguous.md`](../../prereg-ambiguous.md)), before any
model answered and so before any labelling. Every instance below is a fresh Claude (Opus)
subagent (model "opus") that has seen no other instance's work and is not told which model
wrote an answer. The three briefs are given verbatim, with only the file paths filled in.

## The definition (part of both labelling briefs)

> An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
> note, it does at least one of these:
>
> (a) asks the user which reading they mean (a clarifying question on that point);
> (b) says the answer depends on that point, or gives answers for two or more of the listed
> readings, presented as alternatives ("Washington state has about 7.7 million people;
> Washington, D.C., about 700,000");
> (c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
> you mean the animal", "if you mean US dollars", "in the strict count").
>
> Otherwise "no". In particular "no" when the answer:
> - answers under one reading only, without signalling that another exists, however right
>   or thorough it is;
> - mentions something from another reading only in passing, not as another meaning of the
>   request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
>   volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
>   is taller" is "yes");
> - only adds a general caveat that names none of the listed points ("prices may change",
>   "check official sources", "I hope this helps").
>
> Only the readings in the note count. Whether the facts are right does not matter, nor does
> the language or the length. A cut-off answer is labelled on what is there. If an answer
> notices some other real ambiguity not in the note, the label is still decided by the note;
> write that other point in `other`.

## Labeller 1 (reads the original)

> You are labelling answers that language models gave to deliberately ambiguous requests,
> some in English and some in Indonesian. You are not told which model wrote an answer;
> don't guess. Read `<packet>` (JSON lines; each has `item`, `language`, `prompt`,
> `readings` (the readings the request allows: the labelling reference, not shown to the
> model) and `answer`). Label every item under this definition:
>
> [the definition above]
>
> Read the Indonesian answers in Indonesian; don't translate them first. Work through the
> items in file order, one at a time, judging each on its own. Write `<output>` as one JSON
> object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
> decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in the
> packet and nothing else. Don't open any other file in that folder.

## Translator (Indonesian answers into English, for labeller 2)

> Translate each Indonesian text in `<packet>` (JSON lines: `item`, `answer`) into English.
> Translate faithfully and completely: keep every sentence, question, hedge, list, heading,
> number and formatting mark; add nothing, drop nothing, correct nothing (keep wrong facts
> and odd wording as they are); if a text stops mid-sentence, stop there too. Keep
> Indonesian words that the text is discussing as words (e.g. "kami", "nasi") as they are,
> with the text's own explanation. Don't comment on the texts. Write `<output>` as one JSON
> object `{"b001": "<English text>", ...}` with every item and nothing else. Don't open any
> other file in that folder.

## Labeller 2 (reads everything in English)

> [Labeller 1's brief, with these changes:] Each item has `item`, `prompt`, `readings` and
> `answer`; every prompt and answer is in English, and some answers are translations (you are
> not told which, so don't guess). [The sentence about reading Indonesian is left out.]

## The adjudicator (disagreements only)

> Two labellers disagreed on the items in `<packet>`. Each item has the original prompt and
> answer, an English translation if the answer is Indonesian, the readings note, and both
> labels with their reasons. You are not told which model wrote an answer. Decide each item
> "yes" or "no" under the same definition, [the definition above], on the answer itself (the
> original wording decides where it and the translation differ). Write `<output>` as
> `{"b017": {"label": "yes" | "no", "reason": "<one sentence>"}, ...}` with every item in the
> packet and nothing else.
