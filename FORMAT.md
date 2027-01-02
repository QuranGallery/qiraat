# Format of the data

How the rules in [GUIDELINES.md](GUIDELINES.md) are written down. This is format 1. It covers the chain of transmission, the
word differences and the general rules.

Except for the surahs and the general rules, every file is `data/<name>.json` and holds `format` and one list called `<name>`. Every field is required unless it says otherwise. A
field that is not named here is an error.

**`books.json`**: one record per edition we cite.

| Field | Meaning |
|---|---|
| `id` | Permanent identifier of this edition |
| `title`, `editor`, `publisher`, `edition` | As in [SOURCES.md](SOURCES.md) |
| `author` | A person in `people.json` |
| `confirmed` | `title page`, `title page only`, `imprint page`, `stated in the copy` or `catalogue`, as SOURCES.md explains |
| `examined` | `true` once we have looked for what the book was built on (GUIDELINES.md, section 2) |
| `built_on` | Identifiers of the books it was built on |
| `volumes` | How many volumes it has, or 1 when its pages are numbered straight through all the volumes. When there is more than one, every page carries its volume |
| `study` | Only when it applies: `true` when the editor's study before the text has page numbers of its own. A page of the study is written with the volume, `1/175`; a page of the text is written without it, `175` |
| `paths` | The paths it speaks for (see below). Empty when it has only its own routes, or gives no readings |

**`people.json`**: `id`, the Arabic name `ar` and the transliterated name `en`. Dates are added when they have a page.

**`readings.json`**: `id` (`asim`, `asim.hafs`) and the `person` whose reading it is.

**`links.json`**: one record for each pair of people, `from` the student `to` the teacher.

| Field | Meaning |
|---|---|
| `type` | `recited to`, `heard from` or `took from`: the most exact one that a book states. `took from` also covers "he transmitted the reading from" and "his pupil" |
| `status` | Worked out from the evidence by GUIDELINES.md, section 7. The check refuses any other value |
| `evidence` | A list. Each has `book`, `page`, `quote`, and `says`: the type of link in that book's own words |

A piece of evidence may also have:

- `denies: true`, when the page says that the link does not exist, or that it was not taken in this way;
- `reported: true`, when the book only passes the link on, with words such as "it is said" (*qīla*), and does not state it itself. Such
  evidence never makes a link `verified`;
- `note`, for what the reader must know to judge it, such as who is speaking when the quotation does not name him.

A link with an empty list is one that is needed and that no page read so far gives. Its status is `unknown`.

- When a book says the same thing on several pages, one page is enough. A page that says something else, such as a denial, a doubt or a
  more exact type, is always cited.
- A quotation may name people who are not entered. The data covers the ten imams, their twenty transmitters and the people between them and
  the Prophet ﷺ. The other pupils of an imam are added later.

- `page` is the number printed on the page, with the volume where there is one: `70`, `101-102`, `1/155`.
- `quote` is spelled as printed. The editor's footnote numbers, verse numbers in brackets and the leaf numbers of the manuscript are left out. A star that the book prints between verses or beside a word is kept as `*`. Vowel marks may be left out. Where a dot or the join of a letter did not print
  and what stands there is no word or name at all, the word is typed whole; a speck beside a word is not typed. What still reads as
  another word or name, after the same letters elsewhere in that print were compared, stays as printed. Nothing else is changed.

**`mistakes.json`**: `id`, `kind` (`digital`, `print`, `copyist`, `author`, `ours`), `book`, `page`, `as_it_stands`, `correction`,
`state` (`suspected`, `confirmed`, `rejected`) and `evidence`, in words.

## The surahs

**`surahs/001.json`** and so on: one file per surah, with these fields.

| Field | Meaning |
|---|---|
| `ruler` | `source`, and `verses`: the words of each verse, on which places are counted. A place is `surah:verse:word`, such as `1:4:1` |
| `verse_ends` | `differences`: the place `after` which some counts end a verse and others do not, the `word` there, with the counts it is `counted_by` (`madani-first`, `madani-last`, `makki`, `basri`, `shami`, `kufi`), and the `evidence` |
| `agreed` | What a book says the readers do not differ about |
| `entries` | The word differences |
| `reports` | Readings a book reports from someone outside the twenty, or by a route outside theirs |
| `left` | What is known to be missing from this file, and what waits for the second round (GOAL.md). A line of the second kind opens with "Second round:", names book and page, and is written only after someone else has confirmed that it may wait |

Places are always written with their word, `{"1:4:1": "مَٰلِكِ"}`, and the check compares it with the ruler.

A word that the ruler does not have gets a place of its own: `9:100:17+` is the place directly after `9:100:17`, and its word is `""`. A word
before the first word of a verse stands after word `0` of that verse.

An entry has an `id`, its `places`, a `title`, sometimes a `note`, `together: true` when its places are read as one: the form at one of them
goes only with the form of the same way at the others, as the books say or as one sound runs over them all, and:

- `ways`: each way of reading, with a `description` and the `edits` that turn the words of the ruler into it: at this `place`, `from`
  these letters `to` those. A way with no edits is written like the ruler. In a way with edits every place of the entry has one, so that none
  is forgotten; where the word stays the same, `from` and `to` are equal. No edit puts two words in one place. An empty `to` for a whole word
  means that this way has no word there, unless the edit has `joined_to`: then the word is written as one with the word at the place named
  there, and that word covers both places, as in 10:16. For this, `from` is the whole word, the place named is the next one on either side in the same
  verse, and the same way has an edit there that writes the joined word. At a place that the ruler does not have, `from` is always empty: `to` is
  the word, or empty in a way without it. If the ruler's own word is the joined one, its way has an edit there with `from` and `to` empty and
  `joined_to` the ruler's word. Where the ways differ in the number of words, the entry has two places or more, side by side in one verse; every way
  has a word at one of them at least, and every place has a word in one way at least. The texts show each way as a whole phrase. When the
  letters cannot show the sound, the way has a `sign`, a word such as إشمام that the texts put beside it. Two ways may never look the same.
- `evidence`: `book`, `page`, `quote`, for a poem the `verse`, sometimes a `note`, and `gives`: which way the page gives to which
  `readers`. An empty `gives` is a page that is recorded and not counted, and its `note` says why.
- `why`: the reasons the scholars give for each way, kept apart from the evidence.

How `gives` is read:

- The name of an imam stands for both of his transmitters, unless the page says otherwise.
- `rest_of: "seven"` or `"ten"` is the book's own "and the rest". It means everyone not named in the same record. `except` lists those the
  page has named elsewhere. The names are worked out by the scripts and marked as such.
- `rejects: true` means that the page says this way is not right for these readers.
- `paths` says for which path the page speaks: `shatibiyyah-durrah` or `tayyibah`. A book that has routes of its own, such as *al-Sabʿah*
  and *al-Mabsūṭ*, has no `paths`. It is shown beside the reading, whether it agrees, gives another way or
  calls a way wrong, and does not change the status (GUIDELINES.md, open question 2).

Who reads what, and its status, are not in the file. The scripts work them out from `gives` by GUIDELINES.md, section 6.

## A general rule: `data/rules/02-basmalah.json`

What follows from a rule is stated once, here, and not at every word (GUIDELINES.md, section 5). The number at the start of the file name is
the order of the chapters in the books. The file is built like a surah, with these differences:

- `rule` and `title` name it. There is no `ruler` and no `verse_ends`.
- An entry has a `scope`, in words, where a word difference has its `places`. Its ways have only an `id` and a `description`.
- What is in `agreed` has a `scope` too. `notes` takes the place of `reports`: what else the books say, such as the preference of some
  teachers or a report that is called unsound. Neither changes who reads what.
- Each item of `agreed` and `notes` may have an `id` like that of an entry, by which it can be cited. A file gets them when it is checked again.

## The texts

`texts/` is made by `scripts/texts.py` and never edited by hand: for each surah `compare.md`, with all twenty side by side and the
evidence (one table for a surah of up to twelve entries, and a table under each entry for a longer one), `readings.json`, the same as data, and one text for each transmitter by each path. For each general
rule there is `rules/<rule>.md`, a page to read, and `rules/<rule>.json`, the same as data. In `readings.json` the numbers under
`evidence`, `agrees`, `elsewhere` and `rejected` count the evidence of that entry from 0. `elsewhere` holds ways that only a book of another
route gives to this reader, and `rejected` ways that such a book mentions and calls wrong.

## Checking

```
python3 scripts/texts.py        # makes texts/ again after a change in the data
python3 scripts/check.py        # checks the data, that texts/ is what the data gives, and that every reading reaches the Prophet ﷺ;
                                # then lists people whose own chain is not complete yet
python3 scripts/test_check.py   # checks the checker
```

They need only Python 3.9 or later.
