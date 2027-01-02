"""Checks the data against GUIDELINES.md, section 12. Standard library only.

Run: python3 scripts/check.py [data-folder]
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import surahs

FORMAT = 1
ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+(-[a-z0-9]+)*)*")
PERSON_LINKS = ("recited to", "heard from", "took from")  # the most exact first
PROPHET = "prophet-muhammad"
READINGS = {  # the ten and their twenty transmitters: identifier -> person
    "nafi": "nafi", "nafi.qalun": "qalun", "nafi.warsh": "warsh",
    "ibn-kathir": "ibn-kathir", "ibn-kathir.bazzi": "al-bazzi", "ibn-kathir.qunbul": "qunbul",
    "abu-amr": "abu-amr", "abu-amr.duri": "al-duri", "abu-amr.susi": "al-susi",
    "ibn-amir": "ibn-amir", "ibn-amir.hisham": "hisham", "ibn-amir.ibn-dhakwan": "ibn-dhakwan",
    "asim": "asim", "asim.shubah": "shubah", "asim.hafs": "hafs-ibn-sulayman",
    "hamzah": "hamzah", "hamzah.khalaf": "khalaf", "hamzah.khallad": "khallad",
    "kisai": "al-kisai", "kisai.abu-al-harith": "abu-al-harith", "kisai.duri": "al-duri",
    "abu-jafar": "abu-jafar", "abu-jafar.ibn-wardan": "ibn-wardan", "abu-jafar.ibn-jammaz": "ibn-jammaz",
    "yaqub": "yaqub", "yaqub.ruways": "ruways", "yaqub.rawh": "rawh",
    "khalaf": "khalaf", "khalaf.ishaq": "ishaq-al-warraq", "khalaf.idris": "idris",
}
STATUSES = {"unknown", "disputed", "verified", "unverified"}
FIELDS = {  # file: (required, optional)
    "books": ({"id", "title", "author", "editor", "publisher", "edition", "confirmed", "examined", "built_on", "volumes", "paths"}, {"study"}),
    "people": ({"id", "ar", "en"}, set()),
    "readings": ({"id", "person"}, set()),
    "links": ({"from", "to", "type", "evidence", "status"}, set()),
    "mistakes": ({"id", "kind", "book", "page", "as_it_stands", "correction", "state", "evidence"}, set()),
}
EVIDENCE = ({"book", "page", "quote", "says"}, {"note", "denies", "reported"})
PAGE = re.compile(r"([1-9][0-9]?/)?[1-9][0-9]{0,3}(-[1-9][0-9]{0,3})?")
MARKS = re.compile(r"[\u064b-\u065f\u0670\u0640]")
# Arabic letters and vowel marks, a plain space, the punctuation and brackets of our books, and their three signs for praise and blessings
QUOTE = re.compile(r"[\u0621-\u063a\u0641-\u0652\u0670\u0671\u06e5\u06e6\u06e7 !\"()*.:\[\]\u00ab\u00bb\u060c\u061b\u061f\ufd3e\ufd3f\ufd41\ufdfa\ufdff-]+")
WORD = re.compile(r"[\u0621-\u063a\u0641-\u064a]{2,}")


def plain(text):
    """For comparing only. The stored text is never changed."""
    text = MARKS.sub("", unicodedata.normalize("NFC", text)).replace("ى", "ي")
    return " ".join(re.sub(r"[^\w\s]", " ", re.sub(r"[أإآ]", "ا", text)).split())


def no_repeated_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"repeated field in {keys}")
    return dict(pairs)


def pages(text):
    """'1/133-134' -> ('1', 133, 134)"""
    volume, _, span = text.rpartition("/")
    first, _, last = span.partition("-")
    return volume, int(first), int(last or first)


def page_error(text, book):
    if not PAGE.fullmatch(text):
        return f"'{text}' is not a page"
    volume, first, last = pages(text)
    if first > last:
        return f"'{text}' runs backwards"
    if book.get("study") and volume == "1":
        return None
    if (book["volumes"] > 1) != bool(volume) or (volume and int(volume) > book["volumes"]):
        return f"'{text}' has the wrong volume for '{book['id']}'"
    return None


def text_error(text):
    # the two signs are newer than the tables of Python 3.9, which would call them unassigned
    if any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cn", "Cs") and c not in "\ufd41\ufdff" for c in text):
        return "has a hidden character"
    return None if text == text.strip() else "begins or ends with a space"


def carries(mistake, e):
    return mistake["state"] == "confirmed" and mistake["book"] == e["book"] and same_page(mistake["page"], e["page"]) and (
        plain(mistake["as_it_stands"]) in plain(e["quote"]))


def same_page(a, b):
    a, b = pages(a), pages(b)
    return a[0] == b[0] and a[1] <= b[2] and b[1] <= a[2]


def stated_type(link):
    """The most exact type a book states itself; if every book only passes the link on, the most exact one passed on."""
    states = [e for e in link["evidence"] if not e.get("denies")]
    says = {e["says"] for e in states if not e.get("reported")} or {e["says"] for e in states}
    return next((t for t in PERSON_LINKS if t in says), None)


def ancestors(book, books):
    found, todo = set(), [book]
    while todo:
        for b in books.get(todo.pop(), {}).get("built_on", []):
            if b not in found:
                found.add(b)
                todo.append(b)
    return found


def independent(a, b, books):
    x, y = books[a], books[b]
    if not (x["examined"] and y["examined"]) or x["author"] == y["author"]:
        return False
    # Two editions of one book have the same author, so they never count as two sources.
    up_a, up_b = ancestors(a, books) | {a}, ancestors(b, books) | {b}
    return not up_a & up_b


def link_status(link, books, mistakes=()):
    """GUIDELINES.md, section 7: the first row that fits."""
    states = [e for e in link["evidence"] if not e.get("denies")]
    if not link["evidence"]:
        return "unknown"
    if states and any(m["kind"] == "author" and carries(m, e) for m in mistakes for e in states):
        return "disputed"
    if len(states) < len(link["evidence"]):
        return "disputed" if states else "unverified"
    good = sorted({e["book"] for e in states if e["says"] == link["type"] and not e.get("reported") and books[e["book"]]["confirmed"] == "title page"})
    if any(independent(a, b, books) for i, a in enumerate(good) for b in good[i + 1:]):
        return "verified"
    return "unverified"


def find_cycle(links):
    graph = {}
    for link in links:
        if link["type"] in PERSON_LINKS and link["status"] != "disputed":
            graph.setdefault(link["from"], []).append(link["to"])
    done = set()
    for start in graph:
        stack = [(start, iter(graph.get(start, ())))]
        path = [start]
        while stack:
            nxt = next(stack[-1][1], None)
            if nxt is None:
                done.add(stack.pop()[0])
                path.pop()
            elif nxt in path:
                return path[path.index(nxt):] + [nxt]
            elif nxt not in done:
                stack.append((nxt, iter(graph.get(nxt, ()))))
                path.append(nxt)
    return None


def reaches(start, goal, links):
    seen, todo = set(), [start]
    while todo:
        person = todo.pop()
        if person == goal:
            return True
        if person not in seen:
            seen.add(person)
            todo += [x["to"] for x in links if x["from"] == person and x["status"] != "disputed"
                     and any(not e.get("denies") and not e.get("reported") for e in x["evidence"])]
    return False


def open_ends(data):
    """People whose teachers are not entered far enough to reach the Prophet. Work still to do, not an error."""
    return sorted(p for p in {x[k] for x in data["links"] for k in ("from", "to")} if not reaches(p, PROPHET, data["links"]))


def check(folder):
    errors, data = [], {}

    def fields(where, item, required, optional):
        if not isinstance(item, dict):
            errors.append(f"{where}: not a record")
            return False
        for f in sorted(required - item.keys()):
            errors.append(f"{where}: missing field '{f}'")
        for f in sorted(item.keys() - required - optional):
            errors.append(f"{where}: unknown field '{f}'")
        for f, v in item.items():
            kind = int if f == "volumes" else list if f in ("evidence", "built_on", "paths") and not where.startswith("mistakes") else bool if f in ("examined", "denies", "reported", "study") else str
            if type(v) is not kind or (kind is str and not v.strip()) or (f in ("built_on", "paths") and not all(isinstance(x, str) for x in v)):
                errors.append(f"{where}: '{f}' is empty or of the wrong type")
            elif kind is str and text_error(v):
                errors.append(f"{where}: '{f}' {text_error(v)}")
        return required <= item.keys()

    for path in sorted(Path(folder).glob("*")):
        if path.name not in ("surahs", "rules") and (path.suffix != ".json" or path.stem not in FIELDS):
            errors.append(f"{path.name}: unexpected file")
    for kind, form in (("surahs", r"[0-9]{3}\.json"), ("rules", r"[0-9]{2}-[a-z][a-z-]*\.json")):
        if (Path(folder) / kind).exists() and not (Path(folder) / kind).is_dir():
            errors.append(f"{kind}: not a folder")
        for path in sorted((Path(folder) / kind).glob("*")):
            if not re.fullmatch(form, path.name):
                errors.append(f"{kind}/{path.name}: unexpected file")
                continue
            try:
                data.setdefault(kind, {})[path.name] = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_repeated_keys)
            except (OSError, ValueError, RecursionError) as e:
                errors.append(f"{kind}/{path.name}: {e}")
    for name, (required, optional) in FIELDS.items():
        path = Path(folder) / f"{name}.json"
        try:
            doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_repeated_keys)
        except (OSError, ValueError, RecursionError) as e:
            errors.append(f"{path.name}: {e}")
            continue
        if not isinstance(doc, dict) or doc.keys() != {"format", name} or type(doc["format"]) is not int or doc["format"] != FORMAT or not isinstance(doc[name], list):
            errors.append(f"{path.name}: must hold only 'format': {FORMAT} and a list '{name}'")
            continue
        data[name] = doc[name]
        for i, item in enumerate(doc[name]):
            fields(f"{name}[{i}]", item, required, optional)
        if name == "links":
            for i, link in enumerate(doc[name]):
                for j, e in enumerate(link["evidence"] if isinstance(link, dict) and isinstance(link.get("evidence"), list) else []):
                    fields(f"links[{i}].evidence[{j}]", e, *EVIDENCE)
    chapters = [name[3:] for name in data.get("rules", {})]
    errors += [f"rules: '{x}' is there twice" for x in sorted({x for x in chapters if chapters.count(x) > 1})]
    if errors:
        return errors  # the checks below need well-formed records

    books = {b["id"]: b for b in data["books"]}
    people = {p["id"] for p in data["people"]}
    for name in ("books", "people", "readings", "mistakes"):
        ids = [x["id"] for x in data[name]]
        errors += [f"{name}: '{i}' is used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
        errors += [f"{name}: '{i}' is not a valid identifier" for i in ids if not ID.fullmatch(i)]
    for b in books.values():
        if b["author"] not in people:
            errors.append(f"books: '{b['id']}' has an unknown author '{b['author']}'")
        if b["confirmed"] not in ("title page", "title page only", "imprint page", "stated in the copy", "catalogue"):
            errors.append(f"books: '{b['id']}' has an unknown 'confirmed' value")
        if b["volumes"] < 1:
            errors.append(f"books: '{b['id']}' has no volumes")
        errors += [f"books: '{b['id']}' is built on unknown '{x}'" for x in b["built_on"] if x not in books]
        if b["id"] in ancestors(b["id"], books):
            errors.append(f"books: '{b['id']}' is built on itself")
    readings = {r["id"] for r in data["readings"]}
    for r in data["readings"]:
        if r["person"] not in people:
            errors.append(f"readings: '{r['id']}' has an unknown person")
        if r["id"] not in READINGS:
            errors.append(f"readings: '{r['id']}' is not one of the ten or their twenty transmitters")
        elif r["person"] != READINGS[r["id"]]:
            errors.append(f"readings: '{r['id']}' belongs to '{READINGS[r['id']]}'")
    errors += [f"readings: '{i}' is missing" for i in READINGS if i not in readings]
    names = [plain(p["ar"]) for p in data["people"]]
    errors += [f"people: '{n}' is entered twice" for n in sorted({n for n in names if names.count(n) > 1})]

    for m in data["mistakes"]:
        errors += [f"mistakes: '{m['id']}': '{f}' is not Arabic words" for f in ("as_it_stands", "correction")
                   if not QUOTE.fullmatch(m[f]) or not WORD.search(m[f])]
        if m["kind"] not in ("digital", "print", "copyist", "author", "ours") or m["state"] not in ("suspected", "confirmed", "rejected"):
            errors.append(f"mistakes: '{m['id']}' has an unknown kind or state")
        if m["book"] not in books:
            errors.append(f"mistakes: '{m['id']}' names an unknown book")
        elif page_error(m["page"], books[m["book"]]):
            errors.append(f"mistakes: '{m['id']}': {page_error(m['page'], books[m['book']])}")
    if errors:
        return errors  # the checks below need known books and real pages

    seen = set()
    for link in data["links"]:
        name = f"link {link['from']} -> {link['to']}"
        key = (link["from"], link["to"])
        if key in seen:
            errors.append(f"{name}: entered twice")
        seen.add(key)
        errors += [f"{name}: unknown person '{x}'" for x in key if x not in people]
        if link["from"] == link["to"]:
            errors.append(f"{name}: a person is his own teacher")
        if any(e in link["evidence"][:i] for i, e in enumerate(link["evidence"])):
            errors.append(f"{name}: the same evidence twice")
        if link["type"] not in PERSON_LINKS:
            errors.append(f"{name}: unknown type '{link['type']}'")
        if link["status"] not in STATUSES:
            errors.append(f"{name}: unknown status '{link['status']}'")
        bad = [e for e in link["evidence"] if e["book"] not in books or e["says"] not in PERSON_LINKS]
        if bad:
            errors += [f"{name}: evidence with an unknown book or link type: {e['book']}, {e['says']}" for e in bad]
            continue
        wrong = [w for w in (page_error(e["page"], books[e["book"]]) for e in link["evidence"]) if w]
        if wrong:
            errors += [f"{name}: {w}" for w in wrong]
            continue
        for e in link["evidence"]:
            if not QUOTE.fullmatch(e["quote"]) or len(WORD.findall(MARKS.sub("", e["quote"]))) < 2:
                errors.append(f"{name}: '{e['quote']}' is not a quotation in Arabic")
            for m in data["mistakes"]:
                if m["kind"] in ("digital", "ours") and carries(m, e):
                    errors.append(f"{name}: the quotation carries the confirmed mistake {m['id']}")
        stated = stated_type(link)
        if stated and link["type"] != stated:
            errors.append(f"{name}: type is '{link['type']}' but the evidence gives '{stated}'")
        right = link_status(link, books, data["mistakes"])
        if link["status"] != right:
            errors.append(f"{name}: status is '{link['status']}' but the evidence gives '{right}'")
    used = {x for link in data["links"] for x in (link["from"], link["to"])} | {b["author"] for b in data["books"]}
    errors += [f"people: '{p}' is not used anywhere" for p in sorted(people - used)]
    person = {r["id"]: r["person"] for r in data["readings"]}
    for r in data["readings"]:
        goal = person.get(r["id"].rsplit(".", 1)[0]) if "." in r["id"] else PROPHET
        if goal and not reaches(r["person"], goal, data["links"]):
            errors.append(f"readings: no chain from '{r['id']}' to '{goal}'")
    cycle = find_cycle(data["links"])
    if cycle:
        errors.append("a person is his own teacher: " + " -> ".join(cycle))
    for b in data["books"]:
        errors.extend(f"book '{b['id']}': unknown path '{x}'" for x in b["paths"] if x not in surahs.PATHS)
    for kind in ("surahs", "rules"):
        for name, doc in data.get(kind, {}).items():
            errors += surahs.check_doc(name, doc, books, list(READINGS), data["mistakes"], sys.modules[__name__], rule=kind == "rules")
    return errors


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "data"
    problems = check(folder)
    if not problems and len(sys.argv) == 1:
        import texts
        problems = texts.differences()
    print("\n".join(problems) if problems else "All checks passed.")
    if not problems:
        links = json.loads((Path(folder) / "links.json").read_text(encoding="utf-8"))
        print("Not yet traced to the Prophet: " + (", ".join(open_ends(links)) or "nobody"))
        print("Without evidence: " + str(sum(not x["evidence"] for x in links["links"])))
    sys.exit(bool(problems))
