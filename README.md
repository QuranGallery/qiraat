# qiraat

The ten readings of the Quran (القراءات العشر) and how they reached us: from the Prophet Muḥammad ﷺ, person by person and book by book,
to the texts read today, such as Ḥafṣ, Warsh and Qālūn. It is open data, and every entry will be cited to the books of the scholars of
qirāʾāt.

> **Status: just started.** The first data is the chain from the Prophet ﷺ to the ten imams and their twenty transmitters. Every link has
> its page. A link is `verified` when two independent books state it in the same way; the rest are `unverified` or `disputed`. The
> first thirteen surahs, *al-Fātiḥah*, *al-Baqarah*, *Āl ʿImrān*, *al-Nisāʾ*, *al-Māʾidah*, *al-Anʿām*, *al-Aʿrāf*, *al-Anfāl*, *al-Tawbah*, *Yūnus*, *Hūd*, *Yūsuf* and *al-Raʿd*, are entered with their word differences, as drafts: read them side by side
> ([al-Fātiḥah](texts/001/compare.md), [al-Baqarah](texts/002/compare.md), [Āl ʿImrān](texts/003/compare.md), [al-Nisāʾ](texts/004/compare.md), [al-Māʾidah](texts/005/compare.md), [al-Anʿām](texts/006/compare.md), [al-Aʿrāf](texts/007/compare.md), [al-Anfāl](texts/008/compare.md), [al-Tawbah](texts/009/compare.md), [Yūnus](texts/010/compare.md), [Hūd](texts/011/compare.md), [Yūsuf](texts/012/compare.md), [al-Raʿd](texts/013/compare.md)) or in each transmitter's own text. The general rules are being entered chapter by chapter; twenty-three are here as drafts, [the words said before reciting](texts/rules/istiadhah.md),
> [the basmalah](texts/rules/basmalah.md), [merging a letter that has a vowel](texts/rules/idgham-kabir.md), [the hāʾ of the pronoun](texts/rules/ha-al-kinayah.md), [lengthening a long vowel](texts/rules/madd.md), [two hamzahs in one word](texts/rules/hamzatan-kalimah.md), [two hamzahs in two words](texts/rules/hamzatan-kalimatayn.md),
> [a hamzah on its own](texts/rules/hamz-mufrad.md), [moving the vowel of the hamzah](texts/rules/naql.md), [the short pause before a hamzah](texts/rules/sakt.md), [stopping on a word with a hamzah](texts/rules/waqf-hamz.md),
> [merging a letter that has no vowel](texts/rules/idgham-saghir.md), [the nūn that has no vowel, and the tanwīn](texts/rules/nun-sakinah.md),
> [tilting an alif](texts/rules/imalah.md), [single words with a tilt](texts/rules/imalah-words.md), [stopping on the hāʾ of the feminine](texts/rules/ha-tanith.md), [the thick and the light rāʾ](texts/rules/ra.md),
> [the thick and the light lām](texts/rules/lam.md), [stopping at the end of a word](texts/rules/waqf-kalim.md),
> [stopping by the written form](texts/rules/waqf-rasm.md), [the yāʾ that means "me" or "my"](texts/rules/ya-idafah.md),
> [the added yāʾs](texts/rules/ya-zawaid.md) and [the hāʾ and the mīm of the plural](texts/rules/ha-mim-jam.md). Nothing in this repository should be used for recitation, teaching or printing until a qualified scholar of
> qirāʾāt has reviewed it and the release says so.

## Why

What the readings are, who transmitted them and where they differ is recorded in detail in the classical books. It is hard to find
in one place as data that shows, for each entry, the book and page it came from. This repository is meant to be that place.

## What will make it different

The readings can already be found on websites, in apps and in datasets. The aim here is to
gather as many books as possible, and to count nothing as checked just because it was gathered. Each entry is meant to answer the questions that are hard to answer elsewhere:

- **Where does it say so?** Book, edition, page and the Arabic words themselves.
- **How did it reach us?** The chain behind each reading, link by link, with a page for every link.
- **Who else says so?** A second book that does not depend on the first is named where one exists. Where none is found, the entry says
  so. Which book was built on which is recorded, so one source repeated five times still counts once.
- **Where do the books differ, or make mistakes?** Disagreements, gaps and mistakes are shown with the research, not smoothed over.
- **Who has checked it?** A scholar's review is recorded by name and is cancelled if the entry changes.

## What it will hold

1. **The chain.** Who read to whom, from the Prophet ﷺ through the Companions to the ten imams, their transmitters (*riwāyāt*), the paths
   (*ṭuruq*), the books and the printed muṣḥafs.
2. **The general rules (*uṣūl*).** How each riwāyah treats madd, hamzah, imālah, idghām and the rest.
3. **The word differences (*farsh*).** Surah by surah: which word, which reading, and who reads it.
4. **The verse counts.** The counting systems, and where they place the end of a verse differently.
5. **The texts.** Each riwāyah as a full text to read by itself, and all of them side by side to compare.
6. **The books.** A record of every book of qirāʾāt we can find, with its text where we have the right to share it.
7. **The research.** Mistakes found in books, prints and digital copies, and how each is known.

[GOAL.md](GOAL.md) has the full goal, the order of work and the rules every entry must meet.
[GUIDELINES.md](GUIDELINES.md) says how the work is done, [SOURCES.md](SOURCES.md) lists the books and editions, and
[FORMAT.md](FORMAT.md) explains the files in `data/` and `texts/`.

## The terms

| Term | Meaning | Example |
|---|---|---|
| Qirāʾah (قراءة) | A reading, named after its imam | Nāfiʿ |
| Riwāyah (رواية) | What a transmitter passed on from that imam | Warsh from Nāfiʿ |
| Ṭarīq (طريق) | A path by which that riwāyah reached later scholars | al-Azraq from Warsh |

## Corrections

If you find a mistake, please open an issue with the book, edition, volume and page.

## Licence

[CC BY 4.0](LICENSE): free to use, share and adapt, with credit to Quran Gallery.
