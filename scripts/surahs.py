"""Checks data/surahs/*.json and data/rules/*.json and works out who reads what, by which path, with its status. Used by check.py and texts.py."""
import itertools
import json
import re
import unicodedata
from pathlib import Path

PATHS = {  # the two paths, and the readers beyond the seven who are in both
    "shatibiyyah-durrah": "al-Shāṭibiyyah and al-Durrah",
    "tayyibah": "Ṭayyibat al-Nashr",
}
SEVEN = ("nafi", "ibn-kathir", "abu-amr", "ibn-amir", "asim", "hamzah", "kisai")
TEN = SEVEN + ("abu-jafar", "yaqub", "khalaf")
COUNTS = ("madani-first", "madani-last", "makki", "basri", "shami", "kufi")
PLACE = re.compile(r"([1-9][0-9]{0,2}):([1-9][0-9]{0,2}):([1-9][0-9]{0,2})")
VERSE = re.compile(r"[1-9][0-9]{0,3}(-[1-9][0-9]{0,3})?")
QURAN = re.compile(r"[\u0621-\u063a\u0640-\u0655\u0670\u0671\u06e5-\u06e7]+")
GAP = re.compile(r"([1-9][0-9]{0,2}):([1-9][0-9]{0,2}):(0|[1-9][0-9]{0,2})\+")  # after this word, for a word the ruler does not have: من in 9:100
TOP = ({"format", "surah", "ruler", "verse_ends", "agreed", "entries", "reports", "left"}, set())
RECORDS = {
    "ruler": ({"source", "verses"}, set()),
    "verse_ends": ({"evidence", "differences"}, set()),
    "difference": ({"after", "word", "counted_by"}, set()),
    "citation": ({"book", "page", "quote"}, {"verse", "note"}),
    "agreed": ({"places", "book", "page", "quote", "says"}, set()),
    "report": ({"places", "book", "page", "quote", "says"}, set()),
    "entry": ({"id", "places", "title", "ways", "evidence", "why"}, {"note", "together"}),
    "way": ({"id", "description", "edits"}, {"sign"}),
    "edit": ({"place", "from", "to"}, {"joined_to"}),
    "evidence": ({"book", "page", "quote", "gives"}, {"verse", "paths", "note"}),
    "why": ({"way", "book", "page", "quote", "says"}, set()),
}
RULE_TOP = ({"format", "rule", "title", "agreed", "entries", "notes", "left"}, set())
RULE_RECORDS = {  # a rule has a stated scope where a word difference has its places
    "agreed": ({"scope", "book", "page", "quote", "says"}, {"verse", "id"}),
    "note": ({"scope", "book", "page", "quote", "says"}, {"verse", "id"}),
    "entry": ({"id", "scope", "title", "ways", "evidence", "why"}, {"note"}),
    "way": ({"id", "description"}, set()),
}
LISTS = {"notes", "verses", "evidence", "differences", "counted_by", "ways", "edits", "gives", "paths", "why", "readers", "except",
         "agreed", "entries", "reports", "left"}


def transmitters(readings):
    return [r for r in readings if "." in r]


def expand(reader, readings):
    """An imam stands for both of his transmitters."""
    return [reader] if "." in reader else [r for r in readings if r.startswith(reader + ".")]


def given(evidence, readings):
    """What one piece of evidence gives: [(transmitter, way, rejects, worked out by us)]"""
    out, named = [], set()
    for g in evidence["gives"]:
        for r in g.get("readers", ()):
            for t in expand(r, readings):
                if not g.get("rejects"):
                    named.add(t)
                out.append((t, g["way"], bool(g.get("rejects")), False))
    for g in evidence["gives"]:
        if "rest_of" in g:
            left_out = named | {t for r in g.get("except", ()) for t in expand(r, readings)}
            for imam in SEVEN if g["rest_of"] == "seven" else TEN:
                out += [(t, g["way"], False, True) for t in expand(imam, readings) if t not in left_out]
    return out


def readings_of(entry, books, independent, readings, against=lambda e: False):
    """{path: {transmitter: {"ways": {way: {"status", "evidence", "agrees"}}, "elsewhere": {way: [...]}, "rejected": {way: [...]}}}}

    A transmitter with no way is unknown. `elsewhere` are ways that books of other routes give him and the books of this path do not;
    `rejected` are ways that such a book gives him and calls wrong. Both are shown and change no status (open question 2).
    `against` tells whether a confirmed mistake of the author stands against a piece of evidence."""
    result = {}
    for path in PATHS:
        by = {t: {} for t in transmitters(readings)}  # transmitter -> book -> ways
        rejected, where, other, denied = set(), {}, {}, {}
        for i, e in enumerate(entry["evidence"]):
            for t, way, rejects, _ in given(e, readings):
                if path in e.get("paths", ()):
                    if rejects:
                        rejected.add((t, way))
                    else:
                        if against(e):
                            rejected.add((t, way))
                        by[t].setdefault(e["book"], set()).add(way)
                        where.setdefault((t, way), []).append(i)
                elif not e.get("paths"):
                    (denied if rejects else other).setdefault((t, way), []).append(i)
        result[path] = {}
        for t, ways_by_book in by.items():
            differ = any(not a & b for a, b in itertools.combinations(ways_by_book.values(), 2))
            cell = {}
            for way in (w["id"] for w in entry["ways"]):
                if (t, way) not in where:
                    continue
                here = sorted({entry["evidence"][i]["book"] for i in where[t, way]})
                if differ or (t, way) in rejected:
                    status = "disputed"
                elif any(independent(a, b, books) and books[a]["confirmed"] == books[b]["confirmed"] == "title page"
                         for a, b in itertools.combinations(here, 2)):
                    status = "verified"
                else:
                    status = "unverified"
                # books of another route that agree and depend on none of the books above. Shown, not counted (open question 2)
                agrees = [i for i in other.get((t, way), ()) if all(independent(entry["evidence"][i]["book"], b, books) for b in here)]
                cell[way] = {"status": status, "evidence": where[t, way], "agrees": agrees}
            of = lambda table, *without: {w: i for (x, w), i in table.items() if x == t and w not in without}
            result[path][t] = {"ways": cell, "elsewhere": of(other, *cell), "rejected": of(denied)}
    return result


def apply(edits, words):
    """words: {place: word}. Each edit must match exactly once."""
    for x in edits:
        if words[x["place"]].count(x["from"]) != 1:
            raise ValueError(f"'{x['from']}' is not found exactly once in '{words[x['place']]}' at {x['place']}")
        words[x["place"]] = unicodedata.normalize("NFC", words[x["place"]].replace(x["from"], x["to"]))
    return words


def forms(entry, way, words):
    """The words at the places of this entry when it is read this way: {place: word}"""
    way = next(w for w in entry["ways"] if w["id"] == way)
    read = apply(way["edits"], dict(words))
    return {p: read[p] + (f" ({way['sign']})" if "sign" in way and read[p] else "") for p in entry["places"]}


def groups(entries):
    """The entries in groups: two entries that share a place are in one group."""
    out = []
    for e in entries:
        near = [g for g in out if any(e["places"].keys() & x["places"].keys() for x in g)]
        out = [g for g in out if g not in near] + [[x for g in near for x in g] + [e]]
    return out


def ruler_words(doc):
    """{place: word}, and an empty word at each place that an entry has between two words of the ruler."""
    verses = doc["ruler"]["verses"]
    words = {f"{doc['surah']}:{v}:{w}": word for v, verse in enumerate(verses, 1) for w, word in enumerate(verse, 1)}
    named = [p for e in doc["entries"] if isinstance(e, dict) and isinstance(e.get("places"), dict) for p in e["places"]]
    for surah, v, w in (m.groups() for m in map(GAP.fullmatch, named) if m):
        if int(surah) == doc["surah"] and int(v) <= len(verses) and int(w) <= len(verses[int(v) - 1]):
            words[f"{surah}:{v}:{w}+"] = ""
    return words


def position(place):
    """For sorting: a place between two words comes after the first of them."""
    return *map(int, place.rstrip("+").split(":")), place.endswith("+")


def neighbours(words, a, b):
    order = sorted(words, key=position)
    return a in words and b in words and position(a)[:2] == position(b)[:2] and abs(order.index(a) - order.index(b)) == 1


def phrase(entry):
    """The places of an entry that is printed as one phrase, since its ways do not have the same number of words there."""
    uneven = any(p.endswith("+") for p in entry["places"]) or any(x["to"] == "" and x["from"] == entry["places"].get(x["place"]) for w in entry["ways"] for x in w["edits"])
    return sorted(entry["places"], key=position) if uneven else []


def phrases(entries):
    """The phrases of these entries; two that share a place are one."""
    out = []
    for new in filter(None, map(phrase, entries)):
        near = [p for p in out if set(p) & set(new)]
        out = [p for p in out if p not in near] + [sorted({*new, *itertools.chain(*near)}, key=position)]
    return out


def load(folder, kind="surahs"):
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((Path(folder) / kind).glob("*.json"))}


def check_doc(name, doc, books, readings, mistakes, tools, rule=False):
    """A surah, or a general rule. tools: the helpers of check.py (page_error, text_error, carries, QUOTE, WORD, MARKS)"""
    errors = []

    def record(where, item, kind):
        required, optional = (RULE_TOP if rule else TOP) if kind == "top" else {**RECORDS, **(RULE_RECORDS if rule else {})}[kind]
        if not isinstance(item, dict):
            errors.append(f"{where}: not a record")
            return False
        bad = [f"missing field '{f}'" for f in sorted(required - item.keys())] + [f"unknown field '{f}'" for f in sorted(item.keys() - required - optional)]
        for f, v in item.items():
            want = int if f in ("format", "surah") else bool if f == "together" else dict if f in ("ruler", "verse_ends", "places") else list if f in LISTS else str
            if type(v) is not want or (want is str and not v.strip() and f not in ("from", "to")):
                bad.append(f"'{f}' is empty or of the wrong type")
            elif want is str and tools.text_error(v):
                bad.append(f"'{f}' {tools.text_error(v)}")
        errors.extend(f"{where}: {b}" for b in bad)
        return not bad

    def strings(where, items, known=None):
        for x in items:
            if not isinstance(x, str) or not x.strip() or (known is not None and x not in known):
                errors.append(f"{where}: unknown or empty '{x}'")
        if len({str(x) for x in items}) != len(items):
            errors.append(f"{where}: the same thing twice")

    def cited(where, c):
        if c["book"] not in books:
            errors.append(f"{where}: unknown book '{c['book']}'")
            return
        wrong = tools.page_error(c["page"], books[c["book"]])
        if wrong:
            errors.append(f"{where}: {wrong}")
            return
        if "paths" in c and not set(map(str, c["paths"])) <= set(books[c["book"]]["paths"]):
            errors.append(f"{where}: '{c['book']}' does not speak for this path")
        if "verse" in c and not VERSE.fullmatch(c["verse"]):
            errors.append(f"{where}: '{c['verse']}' is not a verse")
        if not tools.QUOTE.fullmatch(c["quote"]) or len(tools.WORD.findall(tools.MARKS.sub("", c["quote"]))) < 2:
            errors.append(f"{where}: '{c['quote']}' is not a quotation in Arabic")
        errors.extend(f"{where}: the quotation carries the confirmed mistake {m['id']}" for m in mistakes
                      if m["kind"] in ("digital", "ours") and tools.carries(m, c))

    def placed(where, places):
        for p, word in places.items():
            if p not in words:
                errors.append(f"{where}: unknown place '{p}'")
            elif words[p] != word:
                errors.append(f"{where}: the word at {p} is '{words[p]}', not '{word}'")
        if not places:
            errors.append(f"{where}: no place")

    if not record(name, doc, "top"):
        return errors
    if doc["format"] != tools.FORMAT or (name[3:] != f"{doc['rule']}.json" if rule else name != f"{doc['surah']:03d}.json" or not 1 <= doc["surah"] <= 114):
        errors.append(f"{name}: wrong format number, or not the name of the file")
    if not rule and not record(f"{name} ruler", doc["ruler"], "ruler"):
        return errors
    verses = [] if rule else doc["ruler"]["verses"]
    if not rule and (not verses or not all(isinstance(v, list) and v and all(isinstance(w, str) and QURAN.fullmatch(w) and w == unicodedata.normalize("NFC", w) for w in v) for v in verses)):
        return errors + [f"{name}: the ruler has something that is not a word of the Quran"]
    words = {} if rule else ruler_words(doc)
    strings(f"{name} left", doc["left"])

    if not rule and record(f"{name} verse_ends", doc["verse_ends"], "verse_ends"):
        if not doc["verse_ends"]["evidence"]:
            errors.append(f"{name} verse_ends: no evidence")
        for c in doc["verse_ends"]["evidence"]:
            if record(f"{name} verse_ends", c, "citation"):
                cited(f"{name} verse_ends", c)
        for d in doc["verse_ends"]["differences"]:
            if record(f"{name} verse_ends", d, "difference"):
                placed(f"{name} verse_ends", {d["after"]: d["word"]})
                strings(f"{name} verse_ends", d["counted_by"], COUNTS)
                if not 0 < len(d["counted_by"]) < len(COUNTS):
                    errors.append(f"{name} verse_ends: {d['after']} is not a difference")
                last = d["after"] in {f"{doc['surah']}:{v}:{len(x)}" for v, x in enumerate(verses, 1)}
                if last != ("kufi" in d["counted_by"]):
                    errors.append(f"{name} verse_ends: {d['after']} does not fit the ruler, which has the Kufan count")
    seen = set()
    for kind, items in (("agreed", doc["agreed"]), ("note", doc["notes"]) if rule else ("report", doc["reports"])):
        for i, x in enumerate(items):
            where = f"{name} {kind}[{i}]"
            if record(where, x, kind):
                if not rule:
                    placed(where, x["places"])
                cited(where, x)
                if "id" in x:
                    if x["id"] in seen or not tools.ID.fullmatch(x["id"]) or not x["id"].startswith(f"{doc['rule']}."):
                        errors.append(f"{where}: '{x['id']}' is not a valid identifier, or used twice")
                    seen.add(x["id"])

    order = []
    for i, entry in enumerate(doc["entries"]):
        where = f"{name} entries[{i}]"
        if not record(where, entry, "entry"):
            continue
        before = len(errors)
        where = f"{name} '{entry['id']}'"
        if entry["id"] in seen or not tools.ID.fullmatch(entry["id"]) or not entry["id"].startswith(f"{doc['rule' if rule else 'surah']}."):
            errors.append(f"{where}: not a valid identifier, or used twice")
        seen.add(entry["id"])
        if not rule:
            placed(where, entry["places"])
        if not entry["evidence"]:
            errors.append(f"{where}: no evidence")
        ways = []
        for w in entry["ways"]:
            if not record(where, w, "way"):
                continue
            ways.append(w["id"])
            if rule:
                if not tools.ID.fullmatch(w["id"]):
                    errors.append(f"{where}: '{w['id']}' is not a valid name for a way")
                if [x.get("description") for x in entry["ways"] if isinstance(x, dict)].count(w["description"]) > 1:
                    errors.append(f"{where}: two ways are described the same")
                continue
            for x in w["edits"]:
                if not record(where, x, "edit"):
                    continue
                gap = x["place"].endswith("+")
                if x["place"] not in entry["places"] or not (x["from"] == "" if gap else QURAN.fullmatch(x["from"])) or not (QURAN.fullmatch(x["to"]) or x["to"] == ""):
                    errors.append(f"{where}: way '{w['id']}' has a wrong edit")
                elif "joined_to" in x and not (x["to"] == "" and x["from"] == words.get(x["place"]) and neighbours(words, x["place"], x["joined_to"])
                                               and any(isinstance(y, dict) and y.get("place") == x["joined_to"] and y.get("to") and (gap or y["to"] != y.get("from")) for y in w["edits"])):
                    errors.append(f"{where}: way '{w['id']}' joins a word to a place that is not beside it, or that has no joined word")
            if any(x.get("to") == "" and [y.get("place") for y in w["edits"]].count(x.get("place")) > 1 for x in w["edits"] if len(errors) == before):
                errors.append(f"{where}: way '{w['id']}' takes a word away in more than one edit")
            if w["edits"] and len(errors) == before and {x["place"] for x in w["edits"]} != set(entry["places"]):
                errors.append(f"{where}: way '{w['id']}' does not reach every place")
        if not rule and len(errors) == before and (places := phrase(entry)):
            if len(places) < 2 or not all(neighbours(words, a, b) for a, b in zip(places, places[1:])):
                errors.append(f"{where}: its ways differ in the number of words, so it needs two places or more that stand side by side")
            else:
                try:
                    read = [forms(entry, w, words) for w in ways]
                except ValueError:  # an edit that does not fit its word is reported below
                    read = []
                if any(p.endswith("+") and not any(x[p] for x in read) for p in places if read) or not all(any(x.values()) for x in read):
                    errors.append(f"{where}: no way has a word at a place, or a way has no word at all")
        if len(set(ways)) != len(ways) or len(ways) < 2:
            errors.append(f"{where}: fewer than two ways, or one used twice")
        for j, e in enumerate(entry["evidence"]):
            at = f"{where} evidence[{j}]"
            if e in entry["evidence"][:j]:
                errors.append(f"{at}: the same evidence twice")
            if not record(at, e, "evidence"):
                continue
            cited(at, e)
            if "paths" in e:
                strings(at, e["paths"], PATHS)
                if not e["paths"]:
                    errors.append(f"{at}: an empty list of paths")
            if not e["gives"] and "note" not in e:
                errors.append(f"{at}: gives nothing and does not say why")
            named, rests = {}, 0
            for g in e["gives"]:
                keys = set(g) if isinstance(g, dict) else set()
                if keys not in ({"way", "readers"}, {"way", "readers", "rejects"}, {"way", "rest_of"}, {"way", "rest_of", "except"}) or g.get("rejects", True) is not True:
                    errors.append(f"{at}: 'gives' has wrong fields")
                    continue
                if g["way"] not in ways:
                    errors.append(f"{at}: unknown way '{g['way']}'")
                    continue
                if "rest_of" in g:
                    rests += 1
                    if g["rest_of"] not in ("seven", "ten"):
                        errors.append(f"{at}: the rest of what?")
                names = g.get("readers", g.get("except", []))
                if not isinstance(names, list) or ("rest_of" not in g and not names) or ("except" in g and not names):
                    errors.append(f"{at}: no readers")
                    continue
                strings(at, names, readings)
                if not g.get("rejects"):
                    for r in filter(lambda r: isinstance(r, str), names):
                        named.setdefault(r, []).append(g["way"])
            if rests > 1:
                errors.append(f"{at}: 'the rest' twice")
            errors.extend(f"{at}: '{r}' and his imam are both named" for r in named if isinstance(r, str) and "." in r and r.rsplit(".", 1)[0] in named)
            errors.extend(f"{at}: '{r}' is given one way twice" for r, w in named.items() if len(set(w)) != len(w))
        for x in entry["why"]:
            if record(f"{where} why", x, "why"):
                cited(f"{where} why", x)
                if x["way"] not in ways:
                    errors.append(f"{where} why: unknown way '{x['way']}'")
        if len(errors) == before and not rule:
            try:
                shown = [tuple(forms(entry, w, words).values()) for w in ways]
            except ValueError as problem:
                errors.append(f"{where}: {problem}")
                continue
            if len(set(shown)) != len(shown):
                errors.append(f"{where}: two ways look the same in the texts; give one a 'sign'")
            order.append(entry)
    if errors:
        return errors
    for group in groups(order):
        for combo in itertools.product(*(e["ways"] for e in group)):
            try:
                apply([x for w in combo for x in w["edits"]], dict(words))
            except ValueError as problem:
                return [f"{name}: {problem}"]
    return []
