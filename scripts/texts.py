"""Makes the folder texts/ from the data. Nothing in that folder is written by hand.

Run: python3 scripts/texts.py
"""
import json
import sys
from pathlib import Path

import check
import surahs

ROOT = Path(__file__).parent.parent
LABEL = ("**A draft. Not for recitation, teaching or printing.** No scholar has reviewed this text. The general rules, such as the length of the madd "
         "and how to stop, are recorded apart and are not applied here, and the text has not been compared with a printed muṣḥaf of its reading.")
RULE_LABEL = "**A draft.** No scholar has reviewed this page."
KEY = ("**bold**: verified. *(d)*: disputed. No mark: unverified, which is every reading that rests on one family of books. **?**: not known yet. "
       "⁺ after a way: a book of another route, which does not depend on the books of this path, gives it too. "
       "Ways in square brackets are not of this path: a book of another route, or a report whose route is not known, gives them to this reader, or (*wrong*) a book mentions them and calls them wrong.")
LONG_KEY = KEY.replace("after a way:", "after a reader:").replace("gives it too.", "gives him this way too.").replace(
    "Ways in square brackets are not of this path: a book of another route, or a report whose route is not known, gives them to this reader, or (*wrong*) a book mentions them and calls them wrong.",
    "A reader in square brackets does not have the way by this path: a book of another route, or a report whose route is not known, gives it to him, or (*wrong*) a book mentions it from him and calls it wrong.")
NAMES = {
    "nafi": "Nāfiʿ", "ibn-kathir": "Ibn Kathīr", "abu-amr": "Abū ʿAmr", "ibn-amir": "Ibn ʿĀmir", "asim": "ʿĀṣim", "hamzah": "Ḥamzah",
    "kisai": "al-Kisāʾī", "abu-jafar": "Abū Jaʿfar", "yaqub": "Yaʿqūb", "khalaf": "Khalaf (one of the ten)",
    "qalun": "Qālūn", "warsh": "Warsh", "bazzi": "al-Bazzī", "qunbul": "Qunbul", "duri": "al-Dūrī", "susi": "al-Sūsī", "hisham": "Hishām",
    "ibn-dhakwan": "Ibn Dhakwān", "shubah": "Shuʿbah", "hafs": "Ḥafṣ", "abu-al-harith": "Abū al-Ḥārith", "khallad": "Khallād",
    "ibn-wardan": "Ibn Wardān", "ibn-jammaz": "Ibn Jammāz", "ruways": "Ruways", "rawh": "Rawḥ", "ishaq": "Isḥāq", "idris": "Idrīs",
}
COUNTS = {"madani-first": "first Madinan", "madani-last": "last Madinan", "makki": "Makkan", "basri": "Basran", "shami": "Syrian", "kufi": "Kufan"}


def name(reader):
    imam, _, transmitter = reader.partition(".")
    if not transmitter:
        return NAMES[imam]
    return f"{'Khalaf' if reader == 'hamzah.khalaf' else NAMES[transmitter]} from {NAMES[imam]}"


def arabic(text):
    return f'<div dir="rtl" lang="ar">\n\n{text}\n\n</div>'


def cite(c, books):
    verse = f", verse {c['verse']}" if "verse" in c else ""
    return f"*{books[c['book']]['title']}* {'' if '/' in c['page'] else 'p. '}{c['page']}{verse}"


def cites(evidence, numbers, books):
    return "; ".join(dict.fromkeys(cite(evidence[i], books) for i in numbers))


def combinations(doc, cells):
    """Every form of each word this reader has: {place: [form, ...]}, the forms of one entry kept together. Where the ways do not have the
    same number of words, the first place has the whole phrase in each way, and the others have none."""
    ruler = surahs.ruler_words(doc)
    forms = {p: [word] for p, word in ruler.items()}
    if not all(cells[e["id"]]["ways"] for e in doc["entries"]):
        return None
    for group in surahs.groups(doc["entries"]):
        found = {p: [] for e in group for p in e["places"]}
        phrases = surahs.phrases(group)
        for combo in surahs.itertools.product(*([(e, w) for w in e["ways"] if w["id"] in cells[e["id"]]["ways"]] for e in group)):
            words = surahs.apply([x for _, w in combo for x in w["edits"]], {p: ruler[p] for p in found})
            for e, w in combo:
                for p in filter(words.get, e["places"] if "sign" in w else ()):
                    words[p] += f"<sup>{w['sign']}</sup>"
            for first, *others in phrases:
                words[first] = " ".join(filter(None, [words[first], *(words.pop(p) for p in others)]))
            for place, word in words.items():
                if word not in found[place]:
                    found[place].append(word)
        forms.update(found)
    return forms


def lines(doc, forms, numbers):
    out, order = [], sorted(forms, key=surahs.position)
    phrases = {places[0]: places for places in surahs.phrases(doc["entries"])}
    for v, places in surahs.itertools.groupby(order, lambda p: surahs.position(p)[1]):
        parts = []
        for place in places:
            if forms[place]:
                marks = "".join(f"[{n}]" for n in sorted({n for p in phrases.get(place, [place]) for n in numbers.get(p, ())}))
                parts.append(" / ".join(forms[place]) + (f"<sup>{marks}</sup>" if marks else ""))
        out.append(" ".join(parts) + f" ({v})")
    return "\n\n".join(out)


def shown(cell):
    """One cell of a table: the ways, their status, and what books of other routes say."""
    show = lambda w, c: (f"**{w}**" if c["status"] == "verified" else w + (" *(d)*" if c["status"] == "disputed" else "")) + ("⁺" if c["agrees"] else "")
    return (" / ".join(show(w, c) for w, c in cell["ways"].items()) or "**?**") + "".join(f" [{w}]" for w in cell["elsewhere"]) + "".join(
        f" [{w} *wrong*]" for w in cell["rejected"])


def readers_table(e, cells):
    """One entry of a long surah: a row for each way, a column for each path, and in each cell the readers."""
    def who(path, mark):
        marks = {t: mark(cells[path][t]) for t in surahs.transmitters(check.READINGS)}
        out = []
        for imam in surahs.TEN:
            pair = surahs.expand(imam, check.READINGS)
            whole = len({marks[t] for t in pair}) == 1
            out += [marks[t].format(name(r)) for r, t in ([(imam, pair[0])] if whole else zip(pair, pair)) if marks[t]]
        return ", ".join(out)

    def way(w):
        def mark(cell):
            out = "[{0}]" if w in cell["elsewhere"] else ""
            if w in cell["ways"]:
                c = cell["ways"][w]
                out = {"verified": "**{0}**", "disputed": "{0} *(d)*"}.get(c["status"], "{0}") + ("⁺" if c["agrees"] else "")
            return " ".join(filter(None, (out, "[{0} *wrong*]" if w in cell["rejected"] else "")))
        return mark

    rows = [(w["id"], [who(path, way(w["id"])) for path in surahs.PATHS]) for w in e["ways"]]
    rows.append(("**?**", [who(path, lambda cell: "" if cell["ways"] else "{0}") for path in surahs.PATHS]))
    return "\n".join(["| Way | " + " | ".join(f"By the path of {title}" for title in surahs.PATHS.values()) + " |", "|---" * (len(surahs.PATHS) + 1) + "|"]
                     + [f"| {w} | " + " | ".join(row) + " |" for w, row in rows if w != "**?**" or any(row)])


def quoted(x):
    return f"\n  <br><span dir=\"rtl\" lang=\"ar\">{x['quote']}</span>"


def evidence_rows(e, books):
    rows = []
    for x in e["evidence"]:
        says = []
        for g in x["gives"]:
            if "rest_of" in g:
                named = [t for t, way, _, ours in surahs.given(x, list(check.READINGS)) if ours and way == g["way"]]
                whole = [i for i in surahs.TEN if set(surahs.expand(i, check.READINGS)) <= set(named)]
                single = [t for t in named if t.split(".")[0] not in whole]
                says.append(f"{g['way']}: the rest of the {g['rest_of']}, worked out by us as {', '.join(map(name, whole + single))}")
            else:
                says.append(f"{g['way']}{' (rejected)' if g.get('rejects') else ''}: {', '.join(map(name, g['readers']))}")
        route = ", ".join(surahs.PATHS[p] for p in x.get("paths", ())) or "its own route"
        rows.append(f"- {cite(x, books)} ({route}). {'; '.join(says) + '. ' if says else ''}{x.get('note', '')}".rstrip() + quoted(x))
    return "\n".join(rows)


def rule_page(doc, result, books):
    """A general rule: who follows which way, and what the books say."""
    listed = lambda items: "\n".join(f"- {x['scope']}: {x['says']} {cite(x, books)}{quoted(x)}" for x in items)
    page = [f"# General rule: {doc['title']}", RULE_LABEL, "Made by `scripts/texts.py` from `data/`.", KEY]
    for e in doc["entries"]:
        page += [f"## {e['title']}", f"Where: {e['scope']}.", "\n".join(f"- **{w['id']}**: {w['description']}." for w in e["ways"])]
        if "note" in e:
            page.append(e["note"])
        page.append("\n".join(["| Reader | " + " | ".join(f"By the path of {title}" for title in surahs.PATHS.values()) + " |", "|---" * (len(surahs.PATHS) + 1) + "|"] + [
            f"| {name(t)} | " + " | ".join(shown(result[e["id"]][path][t]) for path in surahs.PATHS) + " |" for t in surahs.transmitters(check.READINGS)]))
        page += ["### What the books say", evidence_rows(e, books)]
        if e["why"]:
            page += ["### Why, as the scholars explain it", "\n".join(f"- **{x['way']}**: {x['says']} {cite(x, books)}{quoted(x)}" for x in e["why"])]
    for title, items in (("What the books say is agreed", doc["agreed"]), ("What else the books say", doc["notes"])):
        if items:
            page += [f"## {title}", listed(items)]
    return "\n\n".join(page + ["## Not entered yet", "\n".join(f"- {x}" for x in doc["left"])]) + "\n"


def build(folder=ROOT / "data"):
    """{file name: content}"""
    read = lambda n: json.loads((Path(folder) / f"{n}.json").read_text(encoding="utf-8"))[n]
    books = {b["id"]: b for b in read("books")}
    author = [m for m in read("mistakes") if m["kind"] == "author"]
    against = lambda e: any(check.carries(m, e) for m in author)
    readers = surahs.transmitters(check.READINGS)
    files = {}
    for doc in surahs.load(folder, "rules").values():
        result = {e["id"]: surahs.readings_of(e, books, check.independent, list(check.READINGS), against) for e in doc["entries"]}
        files[f"rules/{doc['rule']}.md"] = rule_page(doc, result, books)
        files[f"rules/{doc['rule']}.json"] = json.dumps({"rule": doc["rule"], "label": RULE_LABEL.replace("**", ""), "readings": result}, ensure_ascii=False, indent=1) + "\n"
    for doc in surahs.load(folder).values():
        number, entries = f"{doc['surah']:03d}", doc["entries"]
        result = {e["id"]: surahs.readings_of(e, books, check.independent, list(check.READINGS), against) for e in entries}
        files[f"{number}/readings.json"] = json.dumps({"surah": doc["surah"], "label": LABEL.replace("**", ""), "readings": result}, ensure_ascii=False, indent=1) + "\n"
        numbers = {}
        for n, e in enumerate(entries, 1):
            for p in e["places"]:
                numbers.setdefault(p, []).append(n)
        ruler = surahs.ruler_words(doc)
        places = lambda e: ", ".join(e["places"])
        word = lambda e: " ".join(filter(None, dict.fromkeys(ruler[p] for p in e["places"])))

        long = len(entries) > 12  # one table for the whole surah would be too wide to read
        whole = lambda path, t: all(result[e["id"]][path][t]["ways"] for e in entries)
        both = [f"# Surah {doc['surah']}: the readings side by side", LABEL,
                "Made by `scripts/texts.py` from `data/`. Places are surah:verse:word, on the text of Ḥafṣ with the Kufan count.",
                LONG_KEY if long else KEY]
        for path, title in surahs.PATHS.items():
            both.append(f"## By the path of {title}")
            if long:
                both.append("The whole text of each reader: " + (", ".join(f"[{name(t)}]({path}/{t}.md)" for t in readers if whole(path, t)) or "none yet") + ".")
                continue
            head = "| Reader | " + " | ".join(f"{word(e)}<br>{e['title']}<br>{places(e)}" for e in entries) + " |"
            rows = [head, "|---" * (len(entries) + 1) + "|"]
            for t in readers:
                cells = [shown(result[e["id"]][path][t]) for e in entries]
                rows.append(f"| {f'[{name(t)}]({path}/{t}.md)' if whole(path, t) else name(t)} | " + " | ".join(cells) + " |")
            both.append("\n".join(rows))
        both.append("## The differences, and what the books say")
        for n, e in enumerate(entries, 1):
            both += [f"### {n}. {word(e)} ({places(e)}): {e['title']}", "\n".join(f"- **{w['id']}**: {w['description']}." for w in e["ways"])]
            if long:
                both.append(readers_table(e, result[e["id"]]))
            if "note" in e:
                both.append(e["note"])
            both.append(evidence_rows(e, books))
            if e["why"]:
                both += ["Why, as the scholars explain it:", "\n".join(f"- **{x['way']}**: {x['says']} {cite(x, books)}\n  <br><span dir=\"rtl\" lang=\"ar\">{x['quote']}</span>" for x in e["why"])]
        listed = lambda items: "\n".join(f"- {', '.join(x['places'])}: {x['says']} {cite(x, books)}\n  <br><span dir=\"rtl\" lang=\"ar\">{x['quote']}</span>" for x in items)
        both += ["## What the books say is agreed", listed(doc["agreed"])] if doc["agreed"] else []
        both += [] if not doc["reports"] else ["## Reports from outside the twenty transmitters", "They are recorded because the books have them. They are not among the readings above.", listed(doc["reports"])]
        ends = doc["verse_ends"]
        both += ["## Where the counts end a verse differently",
                 "\n".join(f"- After {d['after']} ({ruler[d['after']]}): counted by the {', '.join(COUNTS[c] for c in d['counted_by'])}; not by the "
                           f"{', '.join(COUNTS[c] for c in COUNTS if c not in d['counted_by'])}." for d in ends["differences"]) or "In no place.",
                 "\n".join(f"{cite(c, books)}\n<br><span dir=\"rtl\" lang=\"ar\">{c['quote']}</span>" + (f"\n\n{c['note']}" if "note" in c else "") for c in ends["evidence"]),
                 "## Not entered yet", "\n".join(f"- {x}" for x in doc["left"])]
        files[f"{number}/compare.md"] = "\n\n".join(both) + "\n"

        for path, title in surahs.PATHS.items():
            for t in readers:
                cells = {e["id"]: result[e["id"]][path][t] for e in entries}
                forms = combinations(doc, cells)
                if forms is None:
                    continue  # section 9: no text while a reading in it is unknown
                text = [f"# Surah {doc['surah']}: {name(t)}", LABEL, f"By the path of {title}. A stroke separates two ways of the same reader. A small word above the line names a sound that the letters cannot show. "
                        "The text shows how the words are read, not how a muṣḥaf of this reading spells them. Verses are numbered by the Kufan count.",
                        arabic(lines(doc, forms, numbers)), "## The numbered places"]
                for n, e in enumerate(entries, 1):
                    rows = []
                    single = [x for f in entries if f is not e and len(cells[f["id"]]["ways"]) == 1
                              for w in f["ways"] if w["id"] in cells[f["id"]]["ways"] for x in w["edits"]]
                    for way, c in cells[e["id"]]["ways"].items():
                        described = next(w for w in e["ways"] if w["id"] == way)["description"]
                        if e.get("together") and len(cells[e["id"]]["ways"]) > 1:
                            read_so = surahs.forms(e, way, surahs.apply(single, dict(ruler)))
                            described += f" (read together: {' … '.join(filter(None, read_so.values()))})"
                        also = f" The same way, by another route: {cites(e['evidence'], c['agrees'], books)}." if c["agrees"] else ""
                        rows.append(f"   - {described}. *{c['status']}*: {cites(e['evidence'], c['evidence'], books)}.{also}")
                    for key, say in (("elsewhere", "Not of this path: {}. A book of another route has it for this reader"), ("rejected", "Called wrong: {}. A book of another route mentions this way and calls it wrong")):
                        for way, found in cells[e["id"]][key].items():
                            described = next(w for w in e["ways"] if w["id"] == way)["description"]
                            rows.append(f"   - {say.format(described)}: {cites(e['evidence'], found, books)}.")
                    if len(e["places"]) > 1 and len(cells[e["id"]]["ways"]) > 1 and not e.get("together"):
                        rows.append("   - Whether one way may be used at one of these places and the other way at another is not known from the pages read so far.")
                    text.append(f"{n}. {places(e)}\n" + "\n".join(rows) + (f"\n\n   {e['note']}" if "note" in e else ""))
                    notes = [x for x in dict.fromkeys(e["evidence"][i].get("note", "") for c in cells[e["id"]]["ways"].values() for i in c["evidence"]) if x]
                    if len(cells[e["id"]]["ways"]) > 1 and notes:
                        text.append("\n".join(f"   > {x}" for x in notes))
                double = [n for n, e in enumerate(entries, 1) if len(cells[e["id"]]["ways"]) > 1]
                if len(double) > 1:
                    text.append(f"Places {', '.join(map(str, double))} each have two ways here. Which of them go together is not recorded, beyond what the notes above say, so they may not simply be combined.")
                text.append(f"The words without a number are those of the ruler. We have entered no word difference among the twenty in them. The evidence, the reasons and what is not entered yet are in [the comparison](../compare.md).")
                files[f"{number}/{path}/{t}.md"] = "\n\n".join(text) + "\n"
    return files


def differences(folder=ROOT / "texts"):
    """The outputs are exactly what the data generates."""
    wanted = build()
    there = {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in Path(folder).rglob("*") if p.is_file() and p.name != ".DS_Store"}
    return [f"texts/{n}: not what the data generates; run scripts/texts.py" for n in sorted(wanted.keys() | there.keys()) if wanted.get(n) != there.get(n)]


if __name__ == "__main__":
    problems = check.check(ROOT / "data")
    if problems:
        sys.exit("\n".join(problems))
    wanted = build()
    for file, content in wanted.items():
        path = ROOT / "texts" / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"{len(wanted)} files written.")
    print("\n".join(differences()))  # files that the data no longer generates are named, not deleted
