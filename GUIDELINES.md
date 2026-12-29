# Guidelines

[GOAL.md](GOAL.md) says what this project is for and the rules every entry must meet. This file says how the work is done.
If the two disagree, GOAL.md wins and this file is corrected.

> **Status: in force.** The open questions at the end are for a scholar. Until they are answered, the stricter reading applies.

## 1. Four layers, kept apart

| Layer | Holds | Written by |
|---|---|---|
| Sources | Each book: author, edition, editor, publisher, year, and the books it was built on | Hand |
| Evidence | What a page says: source, volume, page, short Arabic quotation, and which reading it gives to whom | Hand, from the page |
| Entries | What we conclude: this place, these readings, these transmitters, resting on that evidence | Hand |
| Outputs | Tables, statistics and other formats | Generated, never edited by hand |

What a book says and what we conclude from it are never mixed. If a conclusion turns out wrong, the evidence still stands.

## 2. Sources

- **The edition is part of the citation.** Page numbers belong to an edition, not to a book. The words of *al-Taysīr* on
  `مالك يوم الدين` are on p. 129 of the edition of al-Shaghdalī (1436/2015) and on p. 18 of the edition of Pretzl (1404/1984, edition not yet
  confirmed). A page without its edition cannot be checked.
- **Edition details are read from the title page**, not taken from a catalogue or from software. [SOURCES.md](SOURCES.md) lists each
  edition and how it was confirmed. Until its title page has been read, no entry that needs that edition can be `verified`.
  Only `title page` in that list counts; `stated in the copy` and `catalogue` do not.
- **A poem is cited by its verse and its words.** Verse numbers differ between printings, so a number alone is not a citation.
- **The author's words and the editor's are separate.** An introduction or footnote by a modern editor is cited as the editor's.
- **Each source records whether it has been examined, and which books it was built on.** "Examined, and built on none of our books" is a
  finding with a page, like any other.
- **Two books are independent** only when all of these hold: both have been examined, their authors are different, neither was built on
  the other, and they were not built on the same book. "Built on" means directly or through another book. A commentary counts with the book it explains.

What the books say about themselves and each other so far (editions in SOURCES.md):

| Book | Built on | Where it is said |
|---|---|---|
| *al-Kanz* (al-Wāsiṭī) | *al-Irshād* and *al-Taysīr*, with additions | *al-Nashr*, ed. al-Ḍabbāʿ, 1/94 |
| *al-Shāṭibiyyah* (al-Shāṭibī) | *al-Taysīr*, abridged | its introduction, verse 68 |
| *al-Durrah* (Ibn al-Jazarī) | *Taḥbīr al-Taysīr* | its introduction, verse 4 |
| *Taḥbīr al-Taysīr* (Ibn al-Jazarī) | *al-Taysīr* | its introduction, p. 93 |
| *Itḥāf* (al-Bannāʾ) | *al-Nashr*, *al-Ṭayyibah* and others | its introduction, p. 5 |
| *al-Budūr al-Zāhirah* (al-Qāḍī) | *al-Shāṭibiyyah*, *al-Durrah*, *al-Taysīr*, *al-Taḥbīr* | its introduction, 1/5 |

So none of these six can be the second witness for a book it was built on. They are still useful for finding and explaining a passage.
A book that is not in this table has not been examined yet, and until it is, nothing can be `verified` by it. *Al-Taysīr*, *al-Sabʿah*,
*al-Mabsūṭ* and *al-Irshād* come first.

## 3. Names and identifiers

- An identifier is permanent. It is never renamed, reused or given a new meaning.
- It is written in plain lowercase ASCII and always carries the full chain: `nafi`, `nafi.warsh`, `nafi.warsh.azraq`. The chain is
  needed because one man can appear twice: al-Dūrī transmits from both Abū ʿAmr and al-Kisāʾī, and Khalaf is both a transmitter from
  Ḥamzah and one of the ten.
- Arabic names and transliterations are data. They can be corrected without touching the identifier.

## 4. Places in the Quran

- **A verse number always names its counting system.** The systems differ, so the same words can have different numbers.
- **A place is a position and the word itself.** If the word at that position is not the word recorded, the check fails. This catches
  numbers that have slipped.
- **The number of words is not fixed.** A reading may have a word that another does not, or join two words into one. The format must
  allow a reading to match no word, one word or several, and a place to lie between two words. In 9:100 Ibn Kathīr reads `من تحتها`
  where the rest of the seven read `تحتها` (*al-Taysīr*, ed. Pretzl, edition not yet confirmed, p. 119).
  A place between two words is checked by the words on either side of it.
- **The ruler.** Positions are counted on the text of Ḥafṣ in the Madinah muṣḥaf, with the Kufan verse count. The exact file, its version and its checksum are fixed when it is added.
- **No reading is the "normal" one.** The ruler only measures. The other readings are not described as departures from it.
- **Two different counts.** The counting system a reader is associated with, and the one a printed muṣḥaf of his reading uses, are
  recorded separately. One is never worked out from the other.

## 5. Entries

- **All twenty are accounted for.** Each word difference covers all twenty transmitters. One whose reading is not yet known is listed as `unknown`.
- **"The rest" is written out with care.** `والباقون` in a book of the seven means the rest of the seven. In a book of the ten it means
  the rest of the ten, and in a book of the fourteen the rest of the fourteen. The names are written out and marked as worked out by us, and the book's own words are kept in the evidence.
- **Silence is not evidence.** If a book does not mention a place, that is not recorded as agreement. The one
  exception is a book that states its own rule for silence: *al-Durrah* (verse 8) says it mentions a reader only where he differs from
  the reader he is based on. Such a reading cites that rule and is marked as worked out by us.
- **More than one way.** When a transmitter has two ways, both are recorded, each with its path. We do not choose a default. If a
  book prefers one, that is recorded as the book's view.
- **Paths are not mixed.** What is true by the path of *al-Shāṭibiyyah* may not be true by the path of *al-Ṭayyibah*. Every entry says
  which path it speaks for.
- **Rules and word differences are linked, not repeated.** What follows from a general rule is stated once, in the rule.

## 6. Status

Status belongs to **one transmitter's reading at one place by one path**, not to the whole entry. A book of the seven says nothing about
the other three, so one entry can hold readings of different status.

The first row that fits is the status:

| Status | Meaning |
|---|---|
| `unknown` | No page read so far gives the reading |
| `disputed` | Books that speak for the same path differ, on pages that have been read, in identified editions. Every view is recorded with its source |
| `verified` | Two independent books agree, on pages that have been read, in editions confirmed from the title page, and the other rules in GOAL.md are met |
| `unverified` | Anything else |

- A difference between two paths is not a dispute. It is two ways, each recorded under its path.
- The status is worked out by the checks from what each piece of evidence says. Nobody types it in.
- Scholar review is recorded separately: who, when, which entries and which version. It covers the entry and everything the entry rests
  on. **Any later change to the entry, its evidence, its sources or a linked rule cancels the review.**

## 7. How an entry is made

1. **Read.** Find the passage and record the evidence.
2. **Conclude.** Write the entry from the evidence only.
3. **Check again from the start.** A second reader works from the pages without seeing the first result. Differences are settled
   from the page, not by a vote.
4. **Run the checks.**
5. **Send to a scholar.**

Software and AI may do steps 1 to 4, but they are never evidence. A dataset, website, app or other project is never evidence either.
It may show where to look. Datasets often copy each other, so many of them agreeing proves nothing.

## 8. Automatic checks

The checks are written before the first data is added. They run on every change, and a failure stops the change. They confirm that:

- every file matches the published format, and an unknown field is an error;
- every identifier exists and is unique, and none has disappeared since the last release;
- every citation has a source, edition, page and quotation, and the quotation is found on that page of our copy;
- every place in the Quran matches its word, or the words on either side of it;
- every word difference accounts for all twenty transmitters;
- each status is the one that sections 2 and 6 give;
- the four readings beyond the ten do not appear among the ten;
- the outputs are exactly what the data generates.

A check is never loosened to let an entry through. Passing the checks shows that the data is consistent. It does not show that it is
correct: only the books and the scholars can show that.

## 9. Text and files

- Plain JSON in UTF-8, one file per surah for word differences, so that it can be read in fifty years without our software.
- Arabic is stored exactly as read. It is simplified only for comparing or searching, never in the stored text.
- The format has a version number. A change that breaks it comes with a script that converts the old data.

## 10. Changes and corrections

- A wrong entry that has been released is withdrawn, with the reason. It does not silently disappear.
- Every correction names the page that shows it.
- Versions stay at 0.x until a scholar has reviewed the first complete part.

## 11. Rights

- The data and documents are under CC BY 4.0 ([LICENSE](LICENSE)): free to use, with credit. Quotations from books
  and the ruler text are not ours to license; the ruler text keeps its own licence.
- Quotations are short. Whole chapters, scans and printed muṣḥafs are not added. The one exception is the plain text used
  as the ruler (section 4), with its origin and licence.
- Anything reused from another project keeps its licence and is credited. If its origin or licence is unknown, it is not used.

## 12. When a surah is finished

Every word difference in it is recorded, all twenty transmitters are accounted for in each, the second reading (section 7) is done,
the checks pass, and what is still `unknown`, `unverified` or `disputed` is listed. It is **final** only after scholar review.

## Open questions for a scholar

1. **The books of Ibn al-Jazarī as a second witness.** In *al-Nashr* he names *al-Taysīr* (1/58), *al-Sabʿah* (1/81), *al-Irshād* (1/86)
   and *al-Kanz* (1/94) among the books he transmits from, and he uses *al-Ghāyah* of Ibn Mihrān, the author of *al-Mabsūṭ* (1/110).
   Can *al-Nashr*, *al-Ṭayyibah*, *al-Taḥbīr* or *al-Durrah* stand as a second witness beside them? This is a question for the scholar.
   Until it is answered, none of them counts as a second witness beside those books.
2. **Agreement across paths.** The books of the path of *al-Shāṭibiyyah* are one family, so two independent books for that path may not
   exist. Can a book of another path confirm the reading, and if so, only for the imam or also for the transmitter? This too is for the
   scholar. Until it is answered, such readings stay `unverified`.
3. **The review.** Who reviews, and how the review is recorded.

Questions 1 and 2 decide how much can ever be called `verified`. Until they are answered, entries can be
made, and those the questions affect stay `unverified`.
