"""Breaks a copy of the data in one way at a time and expects the check to notice. Run: python3 scripts/test_check.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import check, link_status, open_ends, same_page, stated_type  # noqa: E402

DATA = Path(__file__).parent.parent / "data"


class Checks(unittest.TestCase):
    def broken(self, name, change):
        with tempfile.TemporaryDirectory() as folder:
            for path in DATA.glob("*.json"):
                doc = json.loads(path.read_text(encoding="utf-8"))
                if path.stem == name:
                    change(doc[name])
                (Path(folder) / path.name).write_text(json.dumps(doc), encoding="utf-8")
            return "\n".join(check(folder))

    def test_data_is_clean(self):
        self.assertEqual(check(DATA), [])

    def test_each_break_is_noticed(self):
        evidence = lambda d: d[0]["evidence"][0]
        cases = [
            ("links", lambda d: d[0].update(extra="x"), "unknown field"),
            ("links", lambda d: d[0].pop("type"), "missing field"),
            ("links", lambda d: evidence(d).update(quote=" "), "empty"),
            ("links", lambda d: evidence(d).update(page="near the end"), "not a page"),
            ("links", lambda d: evidence(d).update(book="no-such-book"), "unknown book"),
            ("links", lambda d: d[0].update(to="nobody"), "unknown person"),
            ("links", lambda d: next(x for x in d if x["status"] == "unverified").update(status="verified"), "but the evidence gives 'unverified'"),
            ("links", lambda d: next(x for x in d if x["status"] == "verified").update(status="unverified"), "but the evidence gives 'verified'"),
            ("links", lambda d: d[0].update(type="heard from"), "but the evidence gives 'recited to'"),
            ("links", lambda d: d.append(d[0]), "entered twice"),
            ("links", lambda d: d.append({**d[0], "from": d[0]["to"], "to": d[0]["from"]}), "his own teacher"),
            ("links", lambda d: evidence(d).update(book="nashr-dabba", page="1/87", quote="سنة تسع وعشرين وخمسمائة"), "confirmed mistake m0001"),
            ("people", lambda d: d.append(d[0]), "used twice"),
            ("people", lambda d: d[0].update(id="Bad Id"), "not a valid identifier"),
            ("books", lambda d: d[0].update(built_on=[d[0]["id"]]), "built on itself"),
            ("readings", lambda d: d.pop(0), "'asim' is missing"),
            ("readings", lambda d: d.append({"id": "asim.new", "person": "ibn-mujahid"}), "is not one of the ten"),
            ("readings", lambda d: d.append({"id": "ibn-muhaysin", "person": "ibn-muhaysin"}), "is not one of the ten"),
            ("readings", lambda d: next(r for r in d if r["id"] == "asim.hafs").update(person="shubah"), "belongs to 'hafs-ibn-sulayman'"),
            ("links", lambda d: d.__delitem__(slice(None)), "no chain from 'asim' to 'prophet-muhammad'"),
            ("links", lambda d: [e.update(reported=True) for x in d if x["from"] == "ruways" for e in x["evidence"]], "no chain from 'yaqub.ruways'"),
            ("mistakes", lambda d: d[0].update(kind="typo"), "unknown kind"),
            ("mistakes", lambda d: d[0].update(page="?"), "'?' is not a page"),
            ("mistakes", lambda d: d[0].update(page="87"), "wrong volume"),
            ("mistakes", lambda d: d[0].update(page="9" * 5000), "is not a page"),
            ("mistakes", lambda d: d[0].update(book="no-such-book"), "unknown book"),
            *(("links", lambda d, p=p: evidence(d).update(page=p), "is not a page") for p in ("0", "1/0", "1/99999", "1/\u0661\u0665", "1/155 ")[:4]),
            ("links", lambda d: evidence(d).update(page="1/155-101"), "runs backwards"),
            ("links", lambda d: evidence(d).update(page="155"), "wrong volume"),
            ("links", lambda d: evidence(d).update(page="3/155"), "wrong volume"),
            ("links", lambda d: evidence(d).update(quote="hello there"), "not a quotation in Arabic"),
            ("links", lambda d: evidence(d).update(quote="\u0642\u0631\u0623"), "not a quotation in Arabic"),
            ("links", lambda d: evidence(d).update(quote=evidence(d)["quote"] + "\u202e"), "hidden character"),
            *(("links", lambda d, c=c: evidence(d).update(quote=evidence(d)["quote"] + " " + c + " \u0642\u0631\u0623"), "not a quotation in Arabic")
              for c in ("hello", "\ufe0f", "\u034f", "\u3164", "\u00a0", "\u06cc", "\ufefb")),
            ("mistakes", lambda d: d[0].update(as_it_stands="\u064e"), "is not Arabic words"),
            ("people", lambda d: d.append({**d[0], "id": "again", "ar": d[0]["ar"] + "\u064e"}), "is entered twice"),
            ("links", lambda d: d[0]["evidence"].append(evidence(d)), "same evidence twice"),
            ("links", lambda d: d[0].update(to=d[0]["from"]), "his own teacher"),
            ("people", lambda d: d.append({"id": "nobody", "ar": "\u0644\u0627 \u0623\u062d\u062f", "en": "nobody"}), "not used anywhere"),
            ("people", lambda d: d.append({**d[0], "id": "again"}), "is entered twice"),
            ("books", lambda d: d[0].update(volumes=True), "wrong type"),
            ("books", lambda d: d[0].update(volumes=0), "has no volumes"),
            ("links", lambda d: d[0].update(evidence=5), "wrong type"),
            ("links", lambda d: d[0].update(evidence=[5]), "not a record"),
            ("links", lambda d: d.append(5), "not a record"),
            ("links", lambda d: d[0].update(evidence=[]), "but the evidence gives 'unknown'"),
            ("books", lambda d: d[0].update(built_on=[{}]), "wrong type"),
            ("books", lambda d: d[0].update(built_on=["no-such-book"]), "built on unknown"),
            ("readings", lambda d: d.clear(), "'asim.hafs' is missing"),
            ("links", lambda d: evidence(d).update(book="nashr-dabba", page="1/86-87", quote="سنة تسع وعشرين وخمسمائة"), "confirmed mistake m0001"),
        ]
        for name, change, expected in cases:
            with self.subTest(expected):
                self.assertIn(expected, self.broken(name, change))

    def test_pages(self):
        for a, b, same in (("1/133", "1/133-134", True), ("70", "70", True), ("1/70", "2/70", False), ("1/133-134", "1/135", False), ("70", "1/70", False)):
            self.assertEqual(same_page(a, b), same, (a, b))

    def test_type(self):
        link = lambda *e: {"evidence": [dict(zip(("says", "reported", "denies"), x)) for x in e]}
        self.assertEqual(stated_type(link(("took from",), ("recited to",))), "recited to")
        self.assertEqual(stated_type(link(("took from",), ("recited to", True))), "took from")
        self.assertEqual(stated_type(link(("recited to", True))), "recited to")
        self.assertEqual(stated_type(link(("took from",), ("recited to", False, True))), "took from")

    def test_damaged_files(self):
        for text, expected in (("[" * 100000, "links.json"), ('{"format": true, "links": []}', "must hold only"), ('{"format": 1, "format": 1, "links": []}', "repeated field"), ("", "links.json")):
            with tempfile.TemporaryDirectory() as folder:
                for path in DATA.glob("*.json"):
                    (Path(folder) / path.name).write_text(text if path.stem == "links" else path.read_text(encoding="utf-8"), encoding="utf-8")
                self.assertIn(expected, "\n".join(check(folder)))

    def test_open_ends(self):
        link = lambda a, b, **k: {"from": a, "to": b, "status": "unverified", "evidence": [{"says": "recited to", **k}]}
        data = {"links": [link("a", "prophet-muhammad"), link("b", "a"), link("c", "a", reported=True), link("d", "e")]}
        self.assertEqual(open_ends(data), ["c", "d", "e"])

    def test_status(self):
        book = lambda author, built_on=(), **k: {"author": author, "built_on": list(built_on), "examined": True, "confirmed": "title page", **k}
        books = {"a": book("x"), "b": book("y"), "c": book("z", ["a"]), "d": book("w", confirmed="catalogue"), "e": book("v", examined=False)}
        link = lambda *names, **k: {"type": "recited to", "evidence": [{"book": n, "says": "recited to", **k} for n in names]}
        self.assertEqual(link_status(link("a", "b"), books), "verified")
        for names in (("a",), ("a", "a"), ("a", "c"), ("a", "d"), ("a", "e")):
            self.assertEqual(link_status(link(*names), books), "unverified", names)
        self.assertEqual(link_status(link(), books), "unknown")
        weaker = link("a", "b")
        weaker["evidence"][1]["says"] = "took from"
        self.assertEqual(link_status(weaker, books), "unverified")
        self.assertEqual(link_status(link("a", "b", reported=True), books), "unverified")
        words = lambda kind: [{"kind": kind, "state": "confirmed", "book": "a", "page": "70", "as_it_stands": "\u0642\u0631\u0623 \u0639\u0644\u0649"}]
        quoted = link("a", "b", page="70", quote="\u0642\u0631\u0627\u0654 \u0639\u0644\u0649")
        self.assertEqual(link_status(quoted, books, words("author")), "disputed")
        self.assertEqual(link_status(quoted, books, words("print")), "verified")
        denied = link("a", "b")
        denied["evidence"][1]["denies"] = True
        self.assertEqual(link_status(denied, books), "disputed")


if __name__ == "__main__":
    unittest.main()
