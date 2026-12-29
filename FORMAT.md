# Format of the data

How the rules in [GUIDELINES.md](GUIDELINES.md) are written down. This is format 1. It covers the chain of transmission. The format for
word differences and general rules is added here, with its checks, before the first such entry.

Every file is `data/<name>.json` and holds `format` and one list called `<name>`. Every field is required unless it says otherwise. A
field that is not named here is an error.

**`books.json`**: one record per edition we cite.

| Field | Meaning |
|---|---|
| `id` | Permanent identifier of this edition |
| `title`, `editor`, `publisher`, `edition` | As in [SOURCES.md](SOURCES.md) |
| `author` | A person in `people.json` |
| `confirmed` | `title page`, `title page only`, `stated in the copy` or `catalogue`, as SOURCES.md explains |
| `examined` | `true` once we have looked for what the book was built on (GUIDELINES.md, section 2) |
| `built_on` | Identifiers of the books it was built on |
| `volumes` | How many volumes it has. When there is more than one, every page carries its volume |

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
- `quote` is spelled as printed. The editor's footnote numbers and the leaf numbers of the manuscript are left out. Vowel marks may be left out. Nothing else is changed.

**`mistakes.json`**: `id`, `kind` (`digital`, `print`, `copyist`, `author`, `ours`), `book`, `page`, `as_it_stands`, `correction`,
`state` (`suspected`, `confirmed`, `rejected`) and `evidence`, in words.

## Checking

```
python3 scripts/check.py        # checks the data, and that every reading reaches the Prophet ﷺ;
                                # then lists people whose own chain is not complete yet
python3 scripts/test_check.py   # checks the checker
```

Both need only Python 3.9 or later.
