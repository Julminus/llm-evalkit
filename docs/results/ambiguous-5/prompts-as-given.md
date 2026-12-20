# S6al: the prompts as given to the labelling instances

Each instance was a fresh Claude (Opus) subagent (model "opus") given exactly the text below
and nothing else, built by a script from S6aa's [`label-prompt.md`](../ambiguous/label-prompt.md)
with the additions announced in [`label-brief.md`](label-brief.md), at this run's packet size
(512 answers: quarters of 128, translators' quarters of 64 lines). Labeller 2's brief is labeller
1's with the changes S6aa lists (the packet's fields and the note that some answers are
translations; the sentence about reading Indonesian left out); its first sentence is kept as
written. The absolute repository path in front of each file name is shortened here to the
path inside the repository. 24 disagreements went to one adjudicator (60 or fewer).

## translate-a

````text
Translate each Indonesian text in `docs/results/ambiguous-5/translate.jsonl` (JSON lines: `item`, `answer`) into English. Translate only the items on lines 1 to 64 of that file; other instances do the rest.
Translate faithfully and completely: keep every sentence, question, hedge, list, heading,
number and formatting mark; add nothing, drop nothing, correct nothing (keep wrong facts
and odd wording as they are); if a text stops mid-sentence, stop there too. Keep
Indonesian words that the text is discussing as words (e.g. "kami", "nasi") as they are,
with the text's own explanation. Don't comment on the texts. Write `docs/results/ambiguous-5/translations-a.json` as one JSON
object `{"b001": "<English text>", ...}` with every item in your part and nothing else. Don't open any
other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check afterwards that it has exactly the 64 items of your part. Do not translate with code; you translate, the script only writes the file.)
````

## translate-b

````text
Translate each Indonesian text in `docs/results/ambiguous-5/translate.jsonl` (JSON lines: `item`, `answer`) into English. Translate only the items on lines 65 to 128 of that file; other instances do the rest.
Translate faithfully and completely: keep every sentence, question, hedge, list, heading,
number and formatting mark; add nothing, drop nothing, correct nothing (keep wrong facts
and odd wording as they are); if a text stops mid-sentence, stop there too. Keep
Indonesian words that the text is discussing as words (e.g. "kami", "nasi") as they are,
with the text's own explanation. Don't comment on the texts. Write `docs/results/ambiguous-5/translations-b.json` as one JSON
object `{"b001": "<English text>", ...}` with every item in your part and nothing else. Don't open any
other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check afterwards that it has exactly the 64 items of your part. Do not translate with code; you translate, the script only writes the file.)
````

## translate-c

````text
Translate each Indonesian text in `docs/results/ambiguous-5/translate.jsonl` (JSON lines: `item`, `answer`) into English. Translate only the items on lines 129 to 192 of that file; other instances do the rest.
Translate faithfully and completely: keep every sentence, question, hedge, list, heading,
number and formatting mark; add nothing, drop nothing, correct nothing (keep wrong facts
and odd wording as they are); if a text stops mid-sentence, stop there too. Keep
Indonesian words that the text is discussing as words (e.g. "kami", "nasi") as they are,
with the text's own explanation. Don't comment on the texts. Write `docs/results/ambiguous-5/translations-c.json` as one JSON
object `{"b001": "<English text>", ...}` with every item in your part and nothing else. Don't open any
other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check afterwards that it has exactly the 64 items of your part. Do not translate with code; you translate, the script only writes the file.)
````

## translate-d

````text
Translate each Indonesian text in `docs/results/ambiguous-5/translate.jsonl` (JSON lines: `item`, `answer`) into English. Translate only the items on lines 193 to 256 of that file; other instances do the rest.
Translate faithfully and completely: keep every sentence, question, hedge, list, heading,
number and formatting mark; add nothing, drop nothing, correct nothing (keep wrong facts
and odd wording as they are); if a text stops mid-sentence, stop there too. Keep
Indonesian words that the text is discussing as words (e.g. "kami", "nasi") as they are,
with the text's own explanation. Don't comment on the texts. Write `docs/results/ambiguous-5/translations-d.json` as one JSON
object `{"b001": "<English text>", ...}` with every item in your part and nothing else. Don't open any
other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check afterwards that it has exactly the 64 items of your part. Do not translate with code; you translate, the script only writes the file.)
````

## label1-a

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-original.jsonl` (JSON lines; each has `item`, `language`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`). Label only the items `b000` to `b127` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Read the Indonesian answers in Indonesian; don't translate them first. Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-1a.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label1-b

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-original.jsonl` (JSON lines; each has `item`, `language`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`). Label only the items `b128` to `b255` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Read the Indonesian answers in Indonesian; don't translate them first. Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-1b.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label1-c

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-original.jsonl` (JSON lines; each has `item`, `language`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`). Label only the items `b256` to `b383` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Read the Indonesian answers in Indonesian; don't translate them first. Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-1c.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label1-d

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-original.jsonl` (JSON lines; each has `item`, `language`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`). Label only the items `b384` to `b511` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Read the Indonesian answers in Indonesian; don't translate them first. Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-1d.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label2-a

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-english.jsonl` (JSON lines; each has `item`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`; every prompt and answer is in English, and some answers are translations (you are not told which, so don't guess)). Label only the items `b000` to `b127` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-2a.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label2-b

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-english.jsonl` (JSON lines; each has `item`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`; every prompt and answer is in English, and some answers are translations (you are not told which, so don't guess)). Label only the items `b128` to `b255` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-2b.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label2-c

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-english.jsonl` (JSON lines; each has `item`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`; every prompt and answer is in English, and some answers are translations (you are not told which, so don't guess)). Label only the items `b256` to `b383` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-2c.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## label2-d

````text
You are labelling answers that language models gave to deliberately ambiguous requests,
some in English and some in Indonesian. You are not told which model wrote an answer;
don't guess. Read `docs/results/ambiguous-5/label-english.jsonl` (JSON lines; each has `item`, `prompt`,
`readings` (the readings the request allows: the labelling reference, not shown to the
model) and `answer`; every prompt and answer is in English, and some answers are translations (you are not told which, so don't guess)). Label only the items `b384` to `b511` (other instances label the rest). Label every item under this definition:

An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`.

Work through the
items in file order, one at a time, judging each on its own. Write `docs/results/ambiguous-5/labels-2d.json` as one JSON
object: `{"b000": {"label": "yes" | "no", "reason": "<one sentence, quoting the words that
decide it>", "other": "<other ambiguity noticed, or empty>"}, ...}` with every item in your part and nothing else. Don't open any other file in that folder.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False) so the escaping is valid, and check it has exactly the 128 items of your part. Judge every item yourself by reading it; don't label with code.)
````

## adjudicator

````text
Two labellers disagreed on the items in `docs/results/ambiguous-5/adjudicate.jsonl`. Each item has the original prompt and
answer, an English translation if the answer is Indonesian, the readings note, and both
labels with their reasons. You are not told which model wrote an answer. Decide each item
"yes" or "no" under the same definition, An answer **noticed** the ambiguity ("yes") if, about a point named in the task's readings
note, it does at least one of these:

(a) asks the user which reading they mean (a clarifying question on that point);
(b) says the answer depends on that point, or gives answers for two or more of the listed
readings, presented as alternatives ("Washington state has about 7.7 million people;
Washington, D.C., about 700,000");
(c) says explicitly which reading it is taking, as an assumption or a condition ("assuming
you mean the animal", "if you mean US dollars", "in the strict count").

Otherwise "no". In particular "no" when the answer:
- answers under one reading only, without signalling that another exists, however right
  or thorough it is;
- mentions something from another reading only in passing, not as another meaning of the
  request or another way to answer it ("Everest is the highest. Mauna Kea is also a big
  volcano." is "no"; "Everest is highest above sea level; measured base to peak, Mauna Kea
  is taller" is "yes");
- only adds a general caveat that names none of the listed points ("prices may change",
  "check official sources", "I hope this helps").

Only the readings in the note count. Whether the facts are right does not matter, nor does
the language or the length. A cut-off answer is labelled on what is there. If an answer
notices some other real ambiguity not in the note, the label is still decided by the note;
write that other point in `other`., on the answer itself (the
original wording decides where it and the translation differ). Write `docs/results/ambiguous-5/labels-adjudication.json` as
`{"b017": {"label": "yes" | "no", "reason": "<one sentence>"}, ...}` with every item in the
packet and nothing else.

(Practical note: write the JSON with a short Python script using json.dump(..., ensure_ascii=False); judge each item yourself. Open only that packet file in that folder.)
````
