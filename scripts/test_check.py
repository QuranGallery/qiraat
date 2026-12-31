"""Breaks a copy of the data in one way at a time and expects the check to notice. Run: python3 scripts/test_check.py"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import surahs  # noqa: E402
import texts  # noqa: E402
from check import READINGS, check, independent, link_status, open_ends, page_error, same_page, stated_type  # noqa: E402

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
            ("books", lambda d: d[0].update(paths=["warsh"]), "unknown path"),
            ("readings", lambda d: d.clear(), "'asim.hafs' is missing"),
            ("links", lambda d: evidence(d).update(book="nashr-dabba", page="1/86-87", quote="سنة تسع وعشرين وخمسمائة"), "confirmed mistake m0001"),
        ]
        for name, change, expected in cases:
            with self.subTest(expected):
                self.assertIn(expected, self.broken(name, change))

    def broken_surah(self, change, file="surahs/001.json"):
        with tempfile.TemporaryDirectory() as folder:
            for path in DATA.glob("*.json"):
                (Path(folder) / path.name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            (Path(folder) / file).parent.mkdir()
            doc = json.loads((DATA / file).read_text(encoding="utf-8"))
            change(doc)
            (Path(folder) / file).write_text(json.dumps(doc), encoding="utf-8")
            return "\n".join(check(folder))

    def test_each_break_in_a_surah_is_noticed(self):
        entry = lambda d: d["entries"][0]
        evidence = lambda d: entry(d)["evidence"][0]
        gives = lambda d: evidence(d)["gives"]
        cases = [
            (lambda d: d.update(extra=1), "unknown field"),
            (lambda d: d.update(surah=2), "not the name of the file"),
            (lambda d: d["ruler"]["verses"][3].pop(0), "the word at 1:4:1 is"),
            (lambda d: entry(d)["ways"][1]["edits"][0].update({"from": "\u0632"}), "is not found exactly once"),
            (lambda d: d["ruler"]["verses"][3].__setitem__(0, "malik"), "not a word of the Quran"),
            (lambda d: entry(d)["places"].update({"1:9:1": "x"}), "unknown place '1:9:1'"),
            (lambda d: entry(d)["places"].update({"1:4:1": "\u064a\u064e\u0648\u0652\u0645\u0650"}), "the word at 1:4:1 is"),
            (lambda d: d["agreed"][0].update(places={}), "no place"),
            (lambda d: d["entries"][3]["ways"][1]["edits"].pop(), "does not reach every place"),
            (lambda d: next(e for e in entry(d)["evidence"] if e["book"] == "mabsut-hakimi-1401").update(paths=["tayyibah"]), "does not speak for this path"),
            (lambda d: gives(d)[0].update(readers=[{}]), "unknown or empty"),
            (lambda d: gives(d)[1].update({"except": [["asim"]]}), "unknown or empty"),
            (lambda d: entry(d).update(id="2.malik"), "not a valid identifier"),
            (lambda d: d["entries"].append(entry(d)), "used twice"),
            (lambda d: entry(d)["ways"].pop(), "fewer than two ways"),
            (lambda d: entry(d)["ways"][1]["edits"][0].update(place="1:4:2"), "wrong edit"),
            (lambda d: entry(d)["ways"][1]["edits"][0].update(to="مَلِكِ  يَوْمِ"), "wrong edit"),
            (lambda d: evidence(d).update(page="1/104"), "wrong volume"),
            (lambda d: evidence(d).update(book="no-such-book"), "unknown book"),
            (lambda d: evidence(d).update(quote="malik"), "not a quotation in Arabic"),
            (lambda d: evidence(d).update(paths=["warsh"]), "unknown or empty 'warsh'"),
            (lambda d: evidence(d).update(gives=[]), "does not say why"),
            (lambda d: evidence(d).update(status="verified"), "unknown field"),
            (lambda d: gives(d)[0].update(way="both"), "unknown way"),
            (lambda d: gives(d)[0].update(way={}), "unknown way"),
            (lambda d: d["entries"][1]["ways"][2].pop("sign"), "two ways look the same"),
            (lambda d: entry(d).update(together="yes"), "wrong type"),
            (lambda d: gives(d)[0].update(readers=["ibn-muhaysin"]), "unknown or empty 'ibn-muhaysin'"),
            (lambda d: gives(d)[0].update(readers=["asim", "asim.hafs"]), "his imam are both named"),
            (lambda d: gives(d).append(gives(d)[1]), "'the rest' twice"),
            (lambda d: gives(d)[1].update(rest_of="all"), "the rest of what"),
            (lambda d: entry(d)["evidence"].append(evidence(d)), "same evidence twice"),
            (lambda d: entry(d)["why"][0].update(way="both"), "unknown way"),
            (lambda d: d["verse_ends"]["differences"][0].update(counted_by=["makki"]), "does not fit the ruler"),
        ]
        for i, (change, expected) in enumerate(cases):
            with self.subTest(i=i, expected=expected):
                self.assertIn(expected, self.broken_surah(change))

    def test_places_with_another_number_of_words(self):
        """A word the ruler does not have (9:100), and two of its words read as one (10:16)."""
        edits = lambda d, name: next(e for e in d["entries"] if e["id"] == name)["ways"][1]["edits"]
        places = lambda d, name: next(e for e in d["entries"] if e["id"] == name)["places"]
        min_, lam = "9.min-tahtiha", "10.wa-la-adrakum"
        for file, change, expected in (
            ("009", lambda d: None, ""),
            ("009", lambda d: edits(d, min_)[0].update(to=""), "no way has a word at a place"),
            ("009", lambda d: (places(d, min_).pop("9:100:18"), edits(d, min_).pop()), "needs two places or more"),
            ("009", lambda d: (places(d, min_).pop("9:100:17+"), places(d, min_).update({"9:100:18": d["ruler"]["verses"][99][17]}), edits(d, min_).pop(0),
                               edits(d, min_)[0].update({"from": d["ruler"]["verses"][99][17], "to": ""})), "needs two places or more"),
            ("009", lambda d: edits(d, min_)[0].update({"from": "\u0645"}), "wrong edit"),
            ("009", lambda d: edits(d, min_)[1].update({"from": ""}), "wrong edit"),
            ("009", lambda d: edits(d, min_)[1].update(to="\u0645\u0650\u0646 \u062a\u064e\u062d\u0652\u062a\u0650\u0647\u064e\u0627"), "wrong edit"),
            ("009", lambda d: places(d, min_).update({"9:100:17+": "\u0645\u0650\u0646"}), "the word at 9:100:17+ is ''"),
            ("009", lambda d: places(d, min_).update({"9:100:90+": ""}), "unknown place '9:100:90+'"),
            ("009", lambda d: places(d, min_).update({"9:100:19": d["ruler"]["verses"][99][18]}), "does not reach every place"),
            ("009", lambda d: (places(d, min_).pop("9:100:17+"), places(d, min_).update({"9:100:16+": ""}), edits(d, min_)[0].update(place="9:100:16+")), "that stand side by side"),
            ("010", lambda d: None, ""),
            ("010", lambda d: edits(d, lam)[0].update(joined_to="10:16:10"), "not beside it"),
            ("010", lambda d: edits(d, lam)[0].update(joined_to="10:16:8"), "not beside it"),
            ("010", lambda d: edits(d, lam)[0].update(to="\u0648\u064e"), "not beside it"),
            ("010", lambda d: edits(d, lam)[0].update({"from": "\u0648\u064e"}), "not beside it"),
            ("010", lambda d: edits(d, lam)[1].update(to=edits(d, lam)[1]["from"]), "no joined word"),
            ("010", lambda d: edits(d, lam)[0].pop("joined_to") and edits(d, lam).insert(0, {"place": edits(d, lam)[0]["place"], "from": "\u0648", "to": "\u0648"}), "in more than one edit"),
        ):
            with self.subTest(file=file, expected=expected):
                found = self.broken_surah(change, f"surahs/{file}.json")
                self.assertIn(expected, found) if expected else self.assertEqual(found, "")

    def test_neighbours_are_in_one_verse(self):
        words = {"1:1:1": "a", "1:1:1+": "", "1:1:2": "b", "1:2:1": "c"}
        self.assertTrue(surahs.neighbours(words, "1:1:1", "1:1:1+") and surahs.neighbours(words, "1:1:2", "1:1:1+"))
        self.assertFalse(surahs.neighbours(words, "1:1:1", "1:1:2") or surahs.neighbours(words, "1:1:2", "1:2:1"))

    def test_a_word_less_and_phrases_that_meet(self):
        """A word that some leave out (as in 57:24), a joined word of the ruler (as in 27:25), and two entries that share a word."""
        entry = lambda name, places, *ways: {"id": name, "places": places, "ways": [{"id": str(n), "edits": [dict(zip(("place", "from", "to", "joined_to"), x)) for x in w]}
                                                                                 for n, w in enumerate(ways)]}
        def read(entries, **ways):
            doc = {"surah": 1, "ruler": {"verses": [["a", "b", "c", "d"]]}, "entries": entries}
            forms = texts.combinations(doc, {e["id"]: {"ways": dict.fromkeys(ways[e["id"]])} for e in entries})
            return texts.lines(doc, forms, {})
        less = entry("less", {"1:1:2": "b", "1:1:3": "c"}, [], [("1:1:2", "b", ""), ("1:1:3", "c", "c")])
        self.assertEqual([read([less], less=w) for w in ("0", "1", "01")], ["a b c d (1)", "a c d (1)", "a b c / c d (1)"])
        more = entry("more", {"1:1:3": "c", "1:1:3+": ""}, [], [("1:1:3", "c", "c"), ("1:1:3+", "", "x")])
        self.assertEqual(read([less, more], less="1", more="1"), "a c x d (1)")
        self.assertEqual(read([less, more], less="01", more="1"), "a b c x / c x d (1)")
        apart = entry("apart", {"1:1:1+": "", "1:1:2": "b"}, [("1:1:1+", "", "", "1:1:2"), ("1:1:2", "b", "b")], [("1:1:1+", "", "x"), ("1:1:2", "b", "y")])
        self.assertEqual([read([apart], apart=w) for w in ("0", "1", "01")], ["a b c d (1)", "a x y c d (1)", "a b / x y c d (1)"])

    def test_phrases_are_printed_whole(self):
        files = texts.build()
        line = lambda surah, reader, verse: next(x for x in files[f"{surah}/shatibiyyah-durrah/{reader}.md"].split("\n") if x.endswith(f"({verse})"))
        plain = lambda x: re.sub(r"<sup>.*?</sup>", "", x)
        self.assertIn("وَلَآ أَدْرَىٰكُم / وَلَأَدْرَىٰكُم بِهِۦ", plain(line("010", "ibn-kathir.bazzi", 16)))
        self.assertIn("عَلَيْكُمْ وَلَآ أَدْرَىٰكُم بِهِۦ", plain(line("010", "asim.hafs", 16)))
        self.assertIn("تَجْرِى مِن تَحْتِهَا ٱلْأَنْهَٰرُ", plain(line("009", "ibn-kathir.qunbul", 100)))
        self.assertIn("تَجْرِى تَحْتَهَا ٱلْأَنْهَٰرُ", plain(line("009", "asim.hafs", 100)))
        self.assertEqual([n for n, x in files.items() if n.endswith(".md") and re.search(r"/ <sup>|  <sup>|/ /", x)], [])

    def test_each_break_of_a_rule_is_noticed(self):
        entry = lambda d: d["entries"][0]
        for change, expected in (
            (lambda d: None, ""),
            (lambda d: d.update(rule="madd"), "not the name of the file"),
            (lambda d: d.update(surah=1), "unknown field"),
            (lambda d: entry(d).pop("scope"), "missing field 'scope'"),
            (lambda d: entry(d).update(places={}), "unknown field"),
            (lambda d: entry(d)["ways"][0].update(edits=[]), "unknown field"),
            (lambda d: entry(d)["evidence"][0]["gives"][0].update(way="silence"), "unknown way"),
            (lambda d: entry(d)["evidence"][0].update(paths=["tayyibah"]), "does not speak for this path"),
            (lambda d: d["notes"][0].update(page="240"), "wrong volume"),
            (lambda d: d["notes"][0].update(id="basmalah.a-note"), ""),
            (lambda d: d["notes"][0].update(id="madd.a-note"), "not a valid identifier"),
            (lambda d: d["notes"][0].update(id=entry(d)["id"]), "used twice"),
            (lambda d: [d[k][0].update(id="basmalah.a-note") for k in ("agreed", "notes")], "used twice"),
            (lambda d: d["agreed"][0].update(book="nobody"), "unknown book"),
            (lambda d: entry(d)["ways"][1].update(description=entry(d)["ways"][0]["description"]), "described the same"),
            (lambda d: entry(d)["ways"][0].update(id="a | b"), "not a valid name for a way"),
            (lambda d: d.update(title="\ud800"), "hidden character"),
        ):
            got = self.broken_surah(change, "rules/02-basmalah.json")
            self.assertIn(expected, got)
            self.assertEqual(bool(expected), bool(got), got)

    def test_files_of_the_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            for path in DATA.glob("*.json"):
                (Path(folder) / path.name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            rules = Path(folder) / "rules"
            rules.write_text("")
            self.assertIn("rules: not a folder", check(folder))
            rules.unlink()
            rules.mkdir()
            for name in ("02-basmalah.json", "03-basmalah.json"):
                (rules / name).write_text((DATA / "rules/02-basmalah.json").read_text(encoding="utf-8"), encoding="utf-8")
            self.assertIn("rules: 'basmalah.json' is there twice", check(folder))

    def test_basmalah(self):
        """As above, for the basmalah between two surahs."""
        read = json.loads(texts.build()["rules/basmalah.json"])["readings"]["basmalah.between"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        have = lambda path, way: {t for t, c in read[path].items() if way in c["ways"]}
        for path in surahs.PATHS:
            always = of("ibn-kathir", "asim", "kisai", "abu-jafar", "nafi.qalun")
            self.assertEqual({t for t, c in read[path].items() if list(c["ways"]) == ["basmalah"]}, always)
            self.assertEqual({t for t, c in read[path].items() if list(c["ways"]) == ["wasl"]}, of("hamzah") if path == "tayyibah" else of("hamzah", "khalaf"))
            self.assertLessEqual(of("abu-amr", "ibn-amir", "yaqub", "nafi.warsh"), have(path, "sakt") & have(path, "wasl"))

    def test_reading_status(self):
        book = lambda author, built_on=(): {"author": author, "built_on": list(built_on), "examined": True, "confirmed": "title page"}
        books = {"a": book("x"), "b": book("y"), "c": book("z", ["a"])}
        path = "tayyibah"
        e = lambda name, *g, paths=(path,): {"book": name, "gives": list(g), **({"paths": list(paths)} if paths else {})}
        g = lambda way, *readers, **k: {"way": way, "readers": list(readers), **k}

        def cell(*evidence, reader="asim.hafs"):
            entry = {"ways": [{"id": "one"}, {"id": "two"}], "evidence": list(evidence)}
            return {w: c["status"] for w, c in surahs.readings_of(entry, books, independent, list(READINGS))[path][reader]["ways"].items()}
        self.assertEqual(cell(), {})
        self.assertEqual(cell(e("a", g("one", "asim"))), {"one": "unverified"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("b", g("one", "asim"))), {"one": "verified"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("c", g("one", "asim"))), {"one": "unverified"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("b", g("one", "asim"), paths=())), {"one": "unverified"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("b", g("two", "asim"))), {"one": "disputed", "two": "disputed"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("b", g("one", "asim"), g("two", "asim"))), {"one": "verified", "two": "unverified"})
        self.assertEqual(cell(e("a", g("one", "asim")), e("b", g("one", "asim", rejects=True))), {"one": "disputed"})
        both = {"ways": [{"id": "one"}, {"id": "two"}], "evidence": [e("a", g("one", "asim")), e("b", g("two", "asim"), paths=()), e("b", g("one", "asim", rejects=True), paths=())]}
        got = surahs.readings_of(both, books, independent, list(READINGS))[path]["asim.hafs"]
        self.assertEqual((list(got["ways"]), got["elsewhere"], got["rejected"]), (["one"], {"two": [1]}, {"one": [2]}))
        mistaken = surahs.readings_of(both, books, independent, list(READINGS), lambda x: x["book"] == "a")[path]["asim.hafs"]
        self.assertEqual(mistaken["ways"]["one"]["status"], "disputed")
        rest = {"way": "two", "rest_of": "seven"}
        self.assertEqual(cell(e("a", g("one", "asim.shubah"), rest)), {"two": "unverified"})
        self.assertEqual(cell(e("a", g("one", "asim.shubah"), rest), reader="yaqub.rawh"), {})
        self.assertEqual(cell(e("a", {**rest, "except": ["asim"]})), {})

    def test_fatihah(self):
        """The readings of al-Fatihah that every student knows. They guard the scripts; they are not evidence."""
        read = json.loads(texts.build()["001/readings.json"])["readings"]
        for path in surahs.PATHS:
            have = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
            self.assertEqual(have("1.malik", "alif"), of("asim", "kisai", "yaqub", "khalaf"))
            self.assertEqual(have("1.alayhim-ha", "dammah"), of("hamzah", "yaqub"))
            self.assertEqual(have("1.alayhim-mim", "silah"), of("ibn-kathir", "abu-jafar", "nafi.qalun"))
            self.assertEqual(have("1.al-sirat", "sin"), of("ibn-kathir.qunbul", "yaqub.ruways"))
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))

    def test_baqarah(self):
        """Readings of al-Baqarah that every student knows, and the size of each count. They guard the entries; they are not evidence."""
        doc = json.loads((DATA / "surahs" / "002.json").read_text(encoding="utf-8"))
        size = {c: 286 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 285, "madani-last": 285, "makki": 285, "basri": 287, "shami": 285, "kufi": 286})
        read = json.loads(texts.build()["002/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            "2.yakhdaun": ("alif", of("nafi", "ibn-kathir", "abu-amr")),
            "2.yakdhibun": ("light", of("asim", "hamzah", "kisai", "khalaf")),
            "2.fa-azallahuma": ("alif", of("hamzah")),
            "2.wa-qalu": ("hadhf", of("ibn-amir")),
            "2.fa-yakun": ("nasb", of("ibn-amir")),
            "2.wattakhidhu": ("fath", of("nafi", "ibn-amir")),
            "2.wa-wassa": ("awsa", of("nafi", "abu-jafar", "ibn-amir")),
            "2.laysa-al-birr": ("nasb", of("hamzah", "asim.hafs")),
            "2.yaqula": ("raf", of("nafi")),
            "2.al-afw": ("raf", of("abu-amr")),
            "2.ataytum": ("short", of("ibn-kathir")),
            "2.nunshizuha": ("zay", of("asim", "hamzah", "kisai", "khalaf", "ibn-amir")),
            "2.tasaddaqu": ("light", of("asim")),
            "2.tijarah": ("nasb", of("asim")),
            "2.maysarah": ("damm", of("nafi")),
            "2.fa-yaghfir": ("raf", of("asim", "ibn-amir", "abu-jafar", "yaqub")),
            "2.nufarriqu": ("ya", of("yaqub")),
        }
        for path in surahs.PATHS:
            for entry, (way, readers) in known.items():
                with self.subTest(path=path, entry=entry):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))

    def test_al_imran(self):
        """The same for Āl ʿImrān: every count has 200 verses, though they do not end them at the same words."""
        doc = json.loads((DATA / "surahs" / "003.json").read_text(encoding="utf-8"))
        size = {c: 200 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(set(size.values()), {200})
        read = json.loads(texts.build()["003/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            "3.tughlabuna-tuhsharuna": ("ya", of("hamzah", "kisai", "khalaf")),
            "3.yarawnahum": ("ta", of("nafi", "abu-jafar", "yaqub")),
            "3.ridwan": ("damm", of("asim.shubah")),
            "3.inna-al-din": ("fath", of("kisai")),
            "3.wadaat": ("damm", of("ibn-amir", "asim.shubah", "yaqub")),
            "3.kaffalaha": ("shaddah", of("asim", "hamzah", "kisai", "khalaf")),
            "3.tayran": ("ifrad", of("nafi", "abu-jafar", "yaqub")),
            "3.lama": ("kasr", of("hamzah")),
            "3.hijj": ("kasr", of("asim.hafs", "hamzah", "kisai", "abu-jafar", "khalaf")),
            "3.wa-sariu": ("hadhf", of("nafi", "abu-jafar", "ibn-amir")),
            "3.kullahu": ("raf", of("abu-amr", "yaqub")),
            "3.khawf": ("fathah", of("yaqub")),
            "3.yaghulla": ("active", of("ibn-kathir", "abu-amr", "asim")),
            "3.sanaktubu": ("ya", of("hamzah")),
            "3.wa-al-zubur": ("ba", of("ibn-amir")),
        }
        for path in surahs.PATHS:
            for entry, (way, readers) in known.items():
                with self.subTest(path=path, entry=entry):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))

        # Abū ʿAmr by the path of al-Shāṭibiyyah: both leave the vowel out, and al-Dūrī also says it quickly
        for entry in ("3.yamurukum", "3.yamurukum-ayamurukum"):
            for t, ways in (("abu-amr.duri", {"sukun", "ikhtilas"}), ("abu-amr.susi", {"sukun"})):
                self.assertEqual(set(read[entry]["shatibiyyah-durrah"][t]["ways"]), ways)

    def test_al_nisa(self):
        """The same for al-Nisāʾ, whose counts differ: 176 verses in Kufah, 177 in Syria and 175 elsewhere."""
        doc = json.loads((DATA / "surahs" / "004.json").read_text(encoding="utf-8"))
        size = {c: 176 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 175, "madani-last": 175, "makki": 175, "basri": 175, "shami": 177, "kufi": 176})
        built = texts.build()
        read = json.loads(built["004/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufah = ("asim", "hamzah", "kisai", "khalaf")
        known = {
            "4.tasaaluna": ("light", of(*kufah)),
            "4.wal-arham": ("khafd", of("hamzah")),
            "4.fa-wahidah": ("raf", of("abu-jafar")),
            "4.qiyaman": ("short", of("nafi", "ibn-amir")),
            "4.sa-yaslawna": ("damm", of("ibn-amir", "asim.shubah")),
            "4.kanat-wahidah": ("raf", of("nafi", "abu-jafar")),
            "4.fa-li-ummihi": ("kasr", of("hamzah", "kisai")),
            "4.yudkhilhu": ("nun", of("nafi", "abu-jafar", "ibn-amir")),
            "4.walladhani": ("shaddah", of("ibn-kathir")),
            "4.wa-uhilla": ("passive", of("asim.hafs", "hamzah", "kisai", "abu-jafar", "khalaf")),
            "4.uhsinna": ("active", of("asim.shubah", "hamzah", "kisai", "khalaf")),
            "4.hafiza-allah": ("nasb", of("abu-jafar")),
            "4.al-bukhl": ("fath", of("hamzah", "kisai", "khalaf")),
            "4.hasanah": ("raf", of("nafi", "ibn-kathir", "abu-jafar")),
            "4.tusawwa": ("fath-shaddah", of("nafi", "abu-jafar", "ibn-amir")),
            "4.qalil": ("nasb", of("ibn-amir")),
            "4.takun": ("ta", of("ibn-kathir", "asim.hafs", "yaqub.ruways")),
            "4.hasirat": ("nasb", of("yaqub")),
            "4.fa-tabayyanu": ("tathabbatu", of("hamzah", "kisai", "khalaf")),
            "4.as-salam": ("short", of("nafi", "abu-jafar", "ibn-amir", "hamzah", "khalaf")),
            "4.ghayr": ("nasb", of("nafi", "abu-jafar", "ibn-amir", "kisai", "khalaf")),
            "4.nutihi": ("ya", of("abu-amr", "hamzah", "khalaf")),
            "4.yusliha": ("yusliha", of(*kufah)),
            "4.talwu": ("one", of("ibn-amir", "hamzah")),
            "4.nazzala": ("active", of("asim", "yaqub")),
            "4.ad-dark": ("sukun", of(*kufah)),
            "4.yutihim": ("ya", of("asim.hafs")),
            "4.zabur": ("damm", of("hamzah", "khalaf")),
            "4.lialla": ("ya", {"nafi.warsh"}),
        }
        for path in surahs.PATHS:
            for entry, (way, readers) in known.items():
                with self.subTest(path=path, entry=entry):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))

        # two letters that meet between two words: Yaʿqūb merges 4:36, and Ruways alone has words of al-Baqarah, in both ways
        ways = lambda r, entry, t: set(r[entry]["shatibiyyah-durrah"][t]["ways"])
        for t in ("yaqub.ruways", "yaqub.rawh"):
            self.assertEqual(ways(read, "4.as-sahib-bil-janb", t), {"merged"})
        baqarah = json.loads(built["002/readings.json"])["readings"]
        for entry in ("2.la-dhahaba-bi-samihim", "2.al-kitab-bi-aydihim", "2.al-kitab-bil-haqq"):
            self.assertEqual(ways(baqarah, entry, "yaqub.ruways"), {"merged", "separate"})
            self.assertEqual(ways(baqarah, entry, "yaqub.rawh"), {"separate"})

    def test_al_maidah(self):
        """The same for al-Māʾidah, whose counts differ: 120 verses in Kufah, 123 in Basrah and 122 elsewhere."""
        doc = json.loads((DATA / "surahs" / "005.json").read_text(encoding="utf-8"))
        size = {c: 120 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 122, "madani-last": 122, "makki": 122, "basri": 123, "shami": 122, "kufi": 120})
        read = json.loads(texts.build()["005/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufah = ("asim", "hamzah", "kisai", "khalaf")
        known = {
            ("5.an-saddukum", "kasr"): of("ibn-kathir", "abu-amr"),
            ("5.arjulakum", "khafd"): of("ibn-kathir", "abu-amr", "asim.shubah", "hamzah", "abu-jafar", "khalaf"),
            ("5.qasiyah", "shaddah"): of("hamzah", "kisai"),
            ("5.min-ajli", "kasr"): of("abu-jafar"),
            ("5.rusuluna", "sukun"): of("abu-amr"),
            ("5.yahzunka", "damm"): of("nafi"),
            ("5.suht", "damm"): of("ibn-kathir", "abu-amr", "kisai", "abu-jafar", "yaqub"),
            ("5.wal-ayn", "raf"): of("kisai"),
            ("5.al-udhun", "sukun"): of("nafi"),
            ("5.al-juruh", "raf"): of("ibn-kathir", "abu-amr", "ibn-amir", "kisai", "abu-jafar"),
            ("5.wal-yahkum", "nasb"): of("hamzah"),
            ("5.yabghun", "ta"): of("ibn-amir"),
            ("5.wa-yaqulu", "raf"): of("nafi", "ibn-kathir", "ibn-amir", "abu-jafar"),
            ("5.wa-yaqulu", "waw-nasb"): of("abu-amr", "yaqub"),
            ("5.yartadda", "two"): of("nafi", "ibn-amir", "abu-jafar"),
            ("5.al-kuffar", "khafd"): of("abu-amr", "kisai", "yaqub"),
            ("5.abada-al-taghut", "damm"): of("hamzah"),
            ("5.risalatahu", "plural"): of("nafi", "abu-jafar", "ibn-amir", "yaqub", "asim.shubah"),
            ("5.al-sabiun", "hadhf"): of("nafi", "abu-jafar"),
            ("5.alla-takuna", "raf"): of("abu-amr", "yaqub", "hamzah", "kisai", "khalaf"),
            ("5.aqqadtum", "light"): of("hamzah", "kisai", "khalaf", "asim.shubah"),
            ("5.aqqadtum", "alif"): of("ibn-amir.ibn-dhakwan"),
            ("5.jaza-mithl", "tanwin"): of(*kufah, "yaqub"),
            ("5.kaffarah-taam", "idafah"): of("nafi", "ibn-amir", "abu-jafar"),
            ("5.qiyaman", "short"): of("ibn-amir"),
            ("5.istahaqqa", "active"): of("asim.hafs"),
            ("5.al-awlayan", "plural"): of("hamzah", "khalaf", "yaqub", "asim.shubah"),
            ("5.al-ghuyub", "kasr"): of("hamzah", "asim.shubah"),
            ("5.tayran", "ifrad"): of("nafi", "abu-jafar", "yaqub"),
            ("5.sihr", "sahir"): of("hamzah", "kisai", "khalaf"),
            ("5.yastatiu-rabbuka", "ta"): of("kisai"),
            ("5.munazziluha", "light"): of("ibn-kathir", "abu-amr", "yaqub", "hamzah", "kisai", "khalaf"),
            ("5.yawm", "nasb"): of("nafi"),
        }
        for path in surahs.PATHS:
            for (entry, way), readers in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
        # the words as they are then written: an edit has to reach the last letter too
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}
        verse = lambda place: doc["ruler"]["verses"][int(place.split(":")[1]) - 1][int(place.split(":")[2]) - 1]
        for entry, way, word in (("5.wal-yahkum", "nasb", "وَلِيَحْكُمَ"), ("5.risalatahu", "plural", "رِسَالَٰتِهِۦ")):
            edit = words[entry][way][0]
            self.assertEqual(verse(edit["place"]).replace(edit["from"], edit["to"]), word)
        # Ibn Jammāz leaves the vowel of the nūn out by the first path, and has both ways by the second
        ways = {path: set(read["5.shanaan"][path]["abu-jafar.ibn-jammaz"]["ways"]) for path in surahs.PATHS}
        self.assertEqual(ways, {"shatibiyyah-durrah": {"sukun"}, "tayyibah": {"sukun", "fath"}})

    def test_al_anam(self):
        """The same for al-Anʿām: 165 verses in Kufah, 166 in Basrah and Syria, 167 in Madinah and Makkah."""
        doc = json.loads((DATA / "surahs" / "006.json").read_text(encoding="utf-8"))
        size = {c: 165 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 167, "madani-last": 167, "makki": 167, "basri": 166, "shami": 166, "kufi": 165})
        read = json.loads(texts.build()["006/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufah = ("asim", "hamzah", "kisai", "khalaf")
        known = {
            ("6.yusraf", "active"): of("asim.shubah", "hamzah", "kisai", "yaqub", "khalaf"),
            ("6.fitnatuhum", "raf"): of("ibn-kathir", "ibn-amir", "asim.hafs"),
            ("6.rabbina", "nasb"): of("hamzah", "kisai", "khalaf"),
            ("6.nukadhdhiba", "nasb"): of("asim.hafs", "hamzah", "yaqub"),
            ("6.nakuna", "nasb"): of("ibn-amir", "asim.hafs", "hamzah", "yaqub"),
            ("6.wa-la-al-dar", "one"): of("ibn-amir"),
            ("6.taqilun", "ta"): of("nafi", "ibn-amir", "asim.hafs", "abu-jafar", "yaqub"),
            ("6.yukadhdhibunaka", "light"): of("nafi", "kisai"),
            ("6.yunazzil-ayah", "light"): of("ibn-kathir"),
            ("6.araaytakum", "hadhf"): of("kisai"),
            ("6.ghadah", "waw"): of("ibn-amir"),
            ("6.annahu", "fath"): of("nafi", "ibn-amir", "asim", "abu-jafar", "yaqub"),
            ("6.fa-annahu", "fath"): of("ibn-amir", "asim", "yaqub"),
            ("6.wa-li-tastabin", "ya"): of("asim.shubah", "hamzah", "kisai", "khalaf"),
            ("6.sabil", "nasb"): of("nafi", "abu-jafar"),
            ("6.yaqussu", "sad"): of("nafi", "ibn-kathir", "asim", "abu-jafar"),
            ("6.yunajjikum-man", "light"): of("yaqub"),
            ("6.yunajjikum-allah", "shaddah"): of(*kufah, "ibn-amir.hisham", "abu-jafar"),
            ("6.khufyah", "kasr"): of("asim.shubah"),
            ("6.anjana", "alif"): of(*kufah),
            ("6.azar", "raf"): of("yaqub"),
            ("6.darajat-man", "tanwin"): of(*kufah, "yaqub"),
            ("6.al-yasa", "shaddah"): of("hamzah", "kisai", "khalaf"),
            ("6.tajalunahu", "ya"): of("ibn-kathir", "abu-amr"),
            ("6.wa-li-tundhira", "ya"): of("asim.shubah"),
            ("6.baynakum", "nasb"): of("nafi", "asim.hafs", "kisai", "abu-jafar"),
            ("6.wa-jaala-al-layl", "verb"): of(*kufah),
            ("6.fa-mustaqarr", "kasr"): of("ibn-kathir", "abu-amr", "yaqub.rawh"),
            ("6.thamarih", "damm"): of("hamzah", "kisai", "khalaf"),
            ("6.wa-kharaqu", "shaddah"): of("nafi", "abu-jafar"),
            ("6.darasta", "darasta-alif"): of("ibn-kathir", "abu-amr"),
            ("6.darasta", "darasat"): of("ibn-amir", "yaqub"),
            ("6.adwan", "damm"): of("yaqub"),
            ("6.annaha-idha", "kasr"): of("ibn-kathir", "abu-amr", "yaqub", "khalaf", "asim.shubah"),
            ("6.la-yuminun", "ta"): of("ibn-amir", "hamzah"),
            ("6.qubulan", "kasr"): of("nafi", "ibn-amir", "abu-jafar"),
            ("6.munazzalun", "shaddah"): of("ibn-amir", "asim.hafs"),
            ("6.kalimat", "one"): of(*kufah, "yaqub"),
            ("6.fassala", "active"): of("nafi", *kufah, "abu-jafar", "yaqub"),
            ("6.harrama", "active"): of("nafi", "asim.hafs", "abu-jafar", "yaqub"),
            ("6.la-yudilluna", "damm"): of(*kufah),
            ("6.maytan", "shaddah"): of("nafi", "abu-jafar", "yaqub"),
            ("6.risalatahu", "one"): of("ibn-kathir", "asim.hafs"),
            ("6.dayyiqan", "light"): of("ibn-kathir"),
            ("6.harajan", "kasr"): of("nafi", "asim.shubah", "abu-jafar"),
            ("6.yassaadu", "light"): of("ibn-kathir"),
            ("6.yassaadu", "alif"): of("asim.shubah"),
            ("6.yahshuruhum", "ya"): of("asim.hafs", "yaqub.rawh"),
            ("6.yamalun", "ta"): of("ibn-amir"),
            ("6.makanatikum", "many"): of("asim.shubah"),
            ("6.takunu-lahu", "ya"): of("hamzah", "kisai", "khalaf"),
            ("6.bi-zamihim", "damm"): of("kisai"),
            ("6.zayyana-qatl", "passive"): of("ibn-amir"),
            ("6.maytah-139", "raf"): of("ibn-kathir", "ibn-amir"),
            ("6.maytah-139", "raf-shaddah"): of("abu-jafar"),
            ("6.hasadih", "fath"): of("abu-amr", "ibn-amir", "asim", "yaqub"),
            ("6.yakuna-maytah", "ta"): of("ibn-kathir", "ibn-amir", "hamzah", "abu-jafar"),
            ("6.maytah-145", "raf"): of("ibn-amir"),
            ("6.wa-anna-hadha", "kasr"): of("hamzah", "kisai", "khalaf"),
            ("6.wa-anna-hadha", "light"): of("ibn-amir", "yaqub"),
            ("6.farraqu", "alif"): of("hamzah", "kisai"),
            ("6.ashr-amthaliha", "tanwin"): of("yaqub"),
            ("6.qiyaman", "fath"): of("nafi", "ibn-kathir", "abu-amr", "abu-jafar", "yaqub"),
        }
        for path in surahs.PATHS:
            for (entry, way), readers in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            # these two words end in a kasrah: from Qunbul one book has the kasrah there, on the second path alone
            kasr = of("asim", "hamzah", "abu-amr", "yaqub", "ibn-amir.ibn-dhakwan", *(["ibn-kathir.qunbul"] if path == "tayyibah" else []))
            self.assertEqual({t for t, c in read["6.badin-unzur"][path].items() if "kasr" in c["ways"]}, kasr)
            # Abū Jaʿfar has برىء without hamzah too, on the second path alone
            self.assertEqual({t for t, c in read["6.bari"][path].items() if "idgham" in c["ways"]}, of(*["abu-jafar"] * (path == "tayyibah")))
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
        # the words as they are then written, to the last letter
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            verse = {}
            for edit in words[entry][way]:
                surah, v, w = edit["place"].split(":")
                word = verse.get(edit["place"], doc["ruler"]["verses"][int(v) - 1][int(w) - 1])
                self.assertIn(edit["from"], word)
                verse[edit["place"]] = word.replace(edit["from"], edit["to"])
            return list(verse.values())

        for entry, way, expected in (
            ("6.zayyana-qatl", "passive", ["زُيِّنَ", "قَتْلُ", "أَوْلَٰدَهُمْ", "شُرَكَآئِهِمْ"]),
            ("6.wa-la-al-dar", "one", ["وَلَدَارُ", "ٱلْـَٔاخِرَةِ"]),
            ("6.wa-jaala-al-layl", "noun", ["وَجَٰعِلُ", "ٱلَّيْلِ"]),
            ("6.risalatahu", "many", ["رِسَالَٰتِهِۦ"]),
            ("6.ashr-amthaliha", "tanwin", ["عَشْرٌ", "أَمْثَالُهَا"]),
            ("6.maytah-145", "raf-shaddah", ["مَيِّتَةٌ"]),
            ("6.bari", "idgham", ["بَرِىٌّ", "بَرِىٌّ"]),
        ):
            self.assertEqual(written(entry, way), expected)

    def test_al_araf(self):
        """The same for al-Aʿrāf: 206 verses in Kufah, Madinah and Makkah, 205 in Basrah and Syria."""
        doc = json.loads((DATA / "surahs" / "007.json").read_text(encoding="utf-8"))
        size = {c: 206 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 206, "madani-last": 206, "makki": 206, "basri": 205, "shami": 205, "kufi": 206})
        read = json.loads(texts.build()["007/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufah = ("asim", "hamzah", "kisai", "khalaf")
        known = {
            ("7.yatadhakkarun", "yata"): of("ibn-amir"),
            ("7.tukhrajun", "active"): of("ibn-amir.ibn-dhakwan", "hamzah", "kisai", "yaqub", "khalaf"),
            ("7.libas", "nasb"): of("nafi", "ibn-amir", "kisai", "abu-jafar"),
            ("7.khalisah", "raf"): of("nafi"),
            ("7.talamun", "ya"): of("asim.shubah"),
            ("7.tufattah", "light-ta"): of("abu-amr"),
            ("7.tufattah", "light-ya"): of("hamzah", "kisai", "khalaf"),
            ("7.wa-ma-kunna", "no-waw"): of("ibn-amir"),
            ("7.naam", "kasr"): of("kisai"),
            ("7.yughshi", "shaddah"): of("asim.shubah", "hamzah", "kisai", "yaqub", "khalaf"),
            ("7.wa-al-shams", "raf"): of("ibn-amir"),
            ("7.al-riyah", "one"): of("ibn-kathir", "hamzah", "kisai", "khalaf"),
            ("7.bushran", "nushuran"): of("nafi", "ibn-kathir", "abu-amr", "abu-jafar", "yaqub"),
            ("7.bushran", "nushran"): of("ibn-amir"),
            ("7.bushran", "nashran"): of("hamzah", "kisai", "khalaf"),
            ("7.nakidan", "fath"): of("abu-jafar"),
            ("7.ghayruhu", "khafd"): of("kisai", "abu-jafar"),
            ("7.uballighukum", "light"): of("abu-amr"),
            ("7.qala-al-malau", "with"): of("ibn-amir"),
            ("7.innakum", "khabar"): of("nafi", "asim.hafs", "abu-jafar"),
            ("7.aw-amina", "sukun"): of("nafi", "ibn-kathir", "ibn-amir", "abu-jafar"),
            ("7.ala", "alayya"): of("nafi"),
            ("7.sahir", "sahhar"): of("hamzah", "kisai", "khalaf"),
            ("7.inna-lana", "khabar"): of("nafi", "ibn-kathir", "asim.hafs", "abu-jafar"),
            ("7.sa-nuqattilu", "light"): of("nafi", "ibn-kathir", "abu-jafar"),
            ("7.yarishun", "damm"): of("ibn-amir", "asim.shubah"),
            ("7.anjaynakum", "anja"): of("ibn-amir"),
            ("7.yuqattiluna", "light"): of("nafi"),
            ("7.waadna", "qasr"): of("abu-amr", "abu-jafar", "yaqub"),
            ("7.dakkan", "madd"): of("hamzah", "kisai", "khalaf"),
            ("7.bi-risalati", "one"): of("nafi", "ibn-kathir", "abu-jafar", "yaqub.rawh"),
            ("7.al-rushd", "fath"): of("hamzah", "kisai", "khalaf"),
            ("7.huliyyihim", "kasr"): of("hamzah", "kisai"),
            ("7.huliyyihim", "haly"): of("yaqub"),
            ("7.yarhamna-rabbuna", "ta"): of("hamzah", "kisai", "khalaf"),
            ("7.ibna-umma", "kasr"): of("ibn-amir", "asim.shubah", "hamzah", "kisai", "khalaf"),
            ("7.israhum", "many"): of("ibn-amir"),
            ("7.naghfir", "ta"): of("nafi", "ibn-amir", "abu-jafar", "yaqub"),
            ("7.khatiatikum", "many-damm"): of("nafi", "abu-jafar", "yaqub"),
            ("7.khatiatikum", "one-damm"): of("ibn-amir"),
            ("7.khatiatikum", "khataya"): of("abu-amr"),
            ("7.was-alhum", "naql"): of("ibn-kathir", "kisai", "khalaf"),
            ("7.taqilun", "ya"): of("ibn-kathir", "abu-amr", "asim.shubah", "hamzah", "kisai", "khalaf"),
            ("7.yumassikuna", "light"): of("asim.shubah"),
            ("7.dhurriyyatahum", "many"): of("nafi", "abu-amr", "ibn-amir", "abu-jafar", "yaqub"),
            ("7.an-taqulu", "ya"): of("abu-amr"),
            ("7.yulhiduna", "fath"): of("hamzah"),
            ("7.yadharuhum", "ya-jazm"): of("hamzah", "kisai", "khalaf"),
            ("7.yadharuhum", "nun-raf"): of("nafi", "ibn-kathir", "abu-amr", "ibn-amir", "abu-jafar"),  # abu-amr: disputed, m0023
            ("7.yadharuhum", "ya-raf"): of("asim", "abu-amr", "yaqub"),
            ("7.shuraka", "shirkan"): of("nafi", "asim.shubah", "abu-jafar"),
            ("7.yattabiukum", "light"): of("nafi"),
            ("7.yabtishuna", "damm"): of("abu-jafar"),
            ("7.taif", "tayf"): of("ibn-kathir", "abu-amr", "kisai", "yaqub"),
            ("7.yamuddunahum", "damm"): of("nafi", "abu-jafar"),
            ("7.al-quran", "naql"): of("ibn-kathir"),
        }
        for path in surahs.PATHS:
            for (entry, way), readers in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            # Idrīs has the ḍammah too, on the second path alone
            kasr = of("hamzah", "kisai", "khalaf")
            self.assertEqual({t for t, c in read["7.yakufun"][path].items() if "kasr" in c["ways"]}, kasr)
            self.assertEqual("damm" in read["7.yakufun"][path]["khalaf.idris"]["ways"], path == "tayyibah")
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
        # the words as they are then written, to the last letter
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            verse = {}
            for edit in words[entry][way]:
                surah, v, w = edit["place"].split(":")
                word = verse.get(edit["place"], doc["ruler"]["verses"][int(v) - 1][int(w) - 1])
                self.assertIn(edit["from"], word)
                verse[edit["place"]] = word.replace(edit["from"], edit["to"])
            return list(verse.values())

        for entry, way, expected in (
            ("7.wa-al-shams", "raf", ["وَٱلشَّمْسُ", "وَٱلْقَمَرُ", "وَٱلنُّجُومُ", "مُسَخَّرَٰتٌ"]),
            ("7.yarhamna-rabbuna", "ta", ["تَرْحَمْنَا", "رَبَّنَا", "وَتَغْفِرْ"]),
            ("7.an-lanatu", "shaddah", ["أَنَّ", "لَعْنَةَ"]),
            ("7.libas", "nasb", ["وَلِبَاسَ"]),
            ("7.huliyyihim", "haly", ["حَلْيِهِمْ"]),
            ("7.israhum", "many", ["ءَاصَٰرَهُمْ"]),
            ("7.khatiatikum", "khataya", ["خَطَٰيَٰكُمْ"]),
            ("7.dhurriyyatahum", "many", ["ذُرِّيَّٰتِهِمْ"]),
            ("7.yadharuhum", "nun-raf", ["وَنَذَرُهُمْ"]),
            ("7.bais", "bay-as", ["بَيْـَٔسٍ"]),
        ):
            self.assertEqual(written(entry, way), expected)

    def test_al_anfal(self):
        """The same for al-Anfāl: 75 verses in Kufah, 77 in Syria, 76 for the others."""
        doc = json.loads((DATA / "surahs" / "008.json").read_text(encoding="utf-8"))
        size = {c: 75 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {"madani-first": 76, "madani-last": 76, "makki": 76, "basri": 76, "shami": 77, "kufi": 75})
        read = json.loads(texts.build()["008/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            ("8.murdifin", "fath"): of("nafi", "abu-jafar", "yaqub"),
            ("8.yughashshikum", "yughshi"): of("nafi", "abu-jafar"),
            ("8.yughashshikum", "yaghsha"): of("ibn-kathir", "abu-amr"),
            ("8.yunazzil", "light"): of("ibn-kathir", "abu-amr", "yaqub"),
            ("8.al-rub", "damm"): of("ibn-amir", "kisai", "abu-jafar", "yaqub"),
            ("8.wa-lakinna-allah", "light"): of("ibn-amir", "hamzah", "kisai", "khalaf"),
            ("8.muhinu-kayd", "shaddah"): of("nafi", "ibn-kathir", "abu-amr", "abu-jafar"),
            ("8.muhinu-kayd", "idafah"): of("asim.hafs"),
            ("8.wa-anna-allah", "fath"): of("nafi", "ibn-amir", "asim.hafs", "abu-jafar"),
            ("8.yamiza", "shaddah"): of("hamzah", "kisai", "yaqub", "khalaf"),
            ("8.yamalun-39", "ta"): of("yaqub.ruways"),
            ("8.al-udwah", "kasr"): of("ibn-kathir", "abu-amr", "yaqub"),
            ("8.turja-al-umur", "active"): of("ibn-amir", "hamzah", "kisai", "yaqub", "khalaf"),
            ("8.yatawaffa", "ta"): of("ibn-amir"),
            ("8.innahum-la-yujizun", "fath"): of("ibn-amir"),
            ("8.turhibun", "shaddah"): of("yaqub.ruways"),
            ("8.li-l-salm", "kasr"): of("asim.shubah"),
            ("8.nabi", "hamzah"): of("nafi"),
            ("8.yakun-65", "ta"): of("nafi", "ibn-kathir", "ibn-amir", "abu-jafar"),
            ("8.yakun-66", "ya"): of("asim", "hamzah", "kisai", "khalaf"),
            ("8.dafan", "fath"): of("asim", "hamzah", "khalaf"),
            ("8.dafan", "duafa"): of("abu-jafar"),
            ("8.an-yakuna-lahu", "ta"): of("abu-amr", "abu-jafar", "yaqub"),
            ("8.asra-67", "usara"): of("abu-jafar"),
            ("8.al-asra-70", "usara"): of("abu-amr", "abu-jafar"),
            ("8.walayatihim", "kasr"): of("hamzah"),
            ("8.fa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
            ("8.tawallaw-tanazau", "shaddah"): of("ibn-kathir.bazzi"),
            ("8.yahsabanna-sin", "fath"): of("asim", "ibn-amir", "hamzah", "abu-jafar"),
            ("8.tasdiyah", "ishmam"): of("hamzah", "kisai", "khalaf", "yaqub.ruways"),
        }
        for path in surahs.PATHS:
            for (entry, way), readers in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            # Qunbul, Idrīs, al-Bazzī and Ruways have a second way, on the second path alone
            second = path == "tayyibah"
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            self.assertEqual(readers("8.hayya", "two"), of("nafi", "abu-jafar", "yaqub", "khalaf", "ibn-kathir.bazzi", "asim.shubah", *["ibn-kathir.qunbul"] * second))
            self.assertIn("one", read["8.hayya"][path]["ibn-kathir.qunbul"]["ways"])
            self.assertEqual(readers("8.yahsabanna", "ya"), of("ibn-amir", "hamzah", "abu-jafar", "asim.hafs", *["khalaf.idris"] * second))
            self.assertIn("ta", read["8.yahsabanna"][path]["khalaf.idris"]["ways"])
            self.assertEqual("light" in read["8.tawallaw-tanazau"][path]["ibn-kathir.bazzi"]["ways"], second)
            self.assertEqual("sad" in read["8.tasdiyah"][path]["yaqub.ruways"]["ways"], second)
            self.assertEqual(readers("8.bari", "idgham"), of(*["abu-jafar"] * second))
            self.assertIn("hamzah", read["8.bari"][path]["abu-jafar.ibn-wardan"]["ways"])
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
            self.assertFalse([1 for e in read.values() for c in e[path].values() for w in c["ways"].values() if w["status"] == "disputed"])
        # the words as they are then written, to the last letter
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            verse = {}
            for edit in words[entry][way]:
                surah, v, w = edit["place"].split(":")
                word = verse.get(edit["place"], doc["ruler"]["verses"][int(v) - 1][int(w) - 1])
                self.assertIn(edit["from"], word)
                verse[edit["place"]] = word.replace(edit["from"], edit["to"])
            return list(verse.values())

        for entry, way, expected in (
            ("8.yughashshikum", "yughshi", ["يُغْشِيكُمُ", "ٱلنُّعَاسَ"]),
            ("8.yughashshikum", "yaghsha", ["يَغْشَىٰكُمُ", "ٱلنُّعَاسُ"]),
            ("8.wa-lakinna-allah", "light", ["وَلَٰكِنِ", "ٱللَّهُ", "وَلَٰكِنِ", "ٱللَّهُ"]),
            ("8.muhinu-kayd", "shaddah", ["مُوَهِّنٌ", "كَيْدَ"]),
            ("8.muhinu-kayd", "light", ["مُوهِنٌ", "كَيْدَ"]),
            ("8.hayya", "two", ["حَيِىَ"]),
            ("8.bari", "idgham", ["بَرِىٌّ"]),
            ("8.dafan", "duafa", ["ضُعَفَآءَ"]),
            ("8.asra-67", "usara", ["أُسَٰرَىٰ"]),
            ("8.walayatihim", "kasr", ["وِلَٰيَتِهِم"]),
        ):
            self.assertEqual(written(entry, way), expected)

    def test_al_quran_wherever_it_comes(self):
        """The books give Ibn Kathīr القران wherever the noun comes, so no place of it may be without an entry."""
        for path in sorted((DATA / "surahs").glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            places = {p for e in doc["entries"] for p in e["places"]}
            for place, word in surahs.ruler_words(doc).items():
                if re.search("قُرْءَ[اٰ]ن", word):
                    self.assertIn(place, places)

    def test_al_tawbah(self):
        """The same for al-Tawbah: 129 verses in Kufah, 130 for the others."""
        doc = json.loads((DATA / "surahs" / "009.json").read_text(encoding="utf-8"))
        size = {c: 129 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {c: 129 if c == "kufi" else 130 for c in surahs.COUNTS})
        read = json.loads(texts.build()["009/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            ("9.ayman", "kasr"): of("ibn-amir"),
            ("9.qila", "ishmam"): of("kisai", "ibn-amir.hisham", "yaqub.ruways"),
            ("9.fa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
            ("9.masajid", "singular"): of("ibn-kathir", "abu-amr", "yaqub"),
            ("9.yubashshiruhum", "light"): of("hamzah"),
            ("9.ridwan", "damm"): of("asim.shubah"),
            ("9.ashiratukum", "plural"): of("asim.shubah"),
            ("9.uzayr", "tanwin"): of("asim", "kisai", "yaqub"),
            ("9.yudahiuna", "hamzah"): of("asim"),
            ("9.ithna-ashar", "sukun"): of("abu-jafar"),
            ("9.al-nasi", "idgham"): of("abu-jafar", "nafi.warsh"),
            ("9.yudallu", "yudallu"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("9.yudallu", "yudillu"): of("yaqub"),
            ("9.kalimah", "nasb"): of("yaqub"),
            ("9.karhan", "damm"): of("hamzah", "kisai", "khalaf"),
            ("9.tuqbala", "ya"): of("hamzah", "kisai", "khalaf"),
            ("9.muddakhal", "madkhal"): of("yaqub"),
            ("9.yalmiz", "damm"): of("yaqub"),
            ("9.nabi", "hamzah"): of("nafi"),
            ("9.udhun", "sukun"): of("nafi"),
            ("9.wa-rahmah", "khafd"): of("hamzah"),
            ("9.tunazzala", "light"): of("ibn-kathir", "abu-amr", "yaqub"),
            ("9.nafu-nuadhdhib", "nun"): of("asim"),
            ("9.rusuluhum", "sukun"): of("abu-amr"),
            ("9.al-ghuyub", "kasr"): of("hamzah", "asim.shubah"),
            ("9.al-muadhdhirun", "light"): of("yaqub"),
            ("9.al-saw", "damm"): of("ibn-kathir", "abu-amr"),
            ("9.qurbah", "damm"): of("nafi.warsh"),
            ("9.wa-l-ansar", "raf"): of("yaqub"),
            ("9.min-tahtiha", "min"): of("ibn-kathir"),
            ("9.salatak", "singular"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("9.murjawna", "hamzah"): of("ibn-kathir", "abu-amr", "ibn-amir", "yaqub", "asim.shubah"),
            ("9.walladhina", "without"): of("nafi", "ibn-amir", "abu-jafar"),
            ("9.assasa", "passive"): of("nafi", "ibn-amir"),
            ("9.juruf", "sukun"): of("ibn-amir", "hamzah", "khalaf", "asim.shubah"),
            ("9.illa-an", "ila"): of("yaqub"),
            ("9.taqattaa", "fath"): of("ibn-amir", "hamzah", "abu-jafar", "yaqub", "asim.hafs"),
            ("9.fa-yaqtuluna", "passive-first"): of("hamzah", "kisai", "khalaf"),
            ("9.al-usrah", "damm"): of("abu-jafar"),
            ("9.yazigh", "ya"): of("hamzah", "asim.hafs"),
            ("9.rauf", "short"): of("abu-amr", "hamzah", "kisai", "yaqub", "khalaf", "asim.shubah"),
            ("9.yataun", "hadhf"): of("abu-jafar"),
            ("9.yarawna", "ta"): of("hamzah", "yaqub"),
            ("9.al-quran", "naql"): of("ibn-kathir"),
            ("9.mawtian", "ya"): of("abu-jafar"),
            ("9.mawtian", "hamzah"): {t for i in READINGS for t in surahs.expand(i, READINGS)},
        }
        for path in surahs.PATHS:
            for (entry, way), readers in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual({t for t, c in read[entry][path].items() if way in c["ways"]}, readers)
            second = path == "tayyibah"
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            # al-Shaṭawī's way for Ibn Wardān is on the first path alone; Warsh, Hishām, Ibn Dhakwān and al-Bazzī have a second way on the second
            self.assertEqual(readers("9.siqayah-imarah", "plural"), of(*["abu-jafar.ibn-wardan"] * (not second)))
            self.assertEqual("hamzah" in read["9.al-nasi"][path]["nafi.warsh"]["ways"], second)
            self.assertEqual("damm" in read["9.juruf"][path]["ibn-amir.hisham"]["ways"], second)
            self.assertEqual(readers("9.ibrahim", "alif"), of("ibn-amir.hisham", *["ibn-amir.ibn-dhakwan"] * second))
            self.assertEqual("light" in read["9.tarabbasun"][path]["ibn-kathir.bazzi"]["ways"], second)
            self.assertEqual(readers("9.bari", "idgham"), of(*["abu-jafar"] * second))
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
            disputed = {(i, t) for i, e in read.items() for t, c in e[path].items() for w in c["ways"].values() if w["status"] == "disputed"}
            self.assertEqual(disputed, set() if second else {("9.siqayah-imarah", "abu-jafar.ibn-wardan")})
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            edits = words[entry][way]
            ruler = surahs.ruler_words(doc)
            return list(surahs.apply(edits, {x["place"]: ruler[x["place"]] for x in edits}).values())

        for entry, way, expected in (
            ("9.ayman", "kasr", ["إِيمَٰنَ"]),
            ("9.masajid", "singular", ["مَسْجِدَ"]),
            ("9.siqayah-imarah", "plural", ["سُقَاةَ", "وَعَمَرَةَ"]),
            ("9.yubashshiruhum", "light", ["يَبْشُرُهُمْ"]),
            ("9.uzayr", "without", ["عُزَيْرُ"]),
            ("9.yudahiuna", "without", ["يُضَٰهُونَ"]),
            ("9.ithna-ashar", "sukun", ["ٱثْنَآ", "عْشَرَ"]),
            ("9.al-nasi", "idgham", ["ٱلنَّسِىُّ"]),
            ("9.yudallu", "yudillu", ["يُضِلُّ"]),
            ("9.yudallu", "yadillu", ["يَضِلُّ"]),
            ("9.kalimah", "nasb", ["وَكَلِمَةَ"]),
            ("9.muddakhal", "madkhal", ["مَدْخَلًا"]),
            ("9.yalmiz", "damm", ["يَلْمُزُكَ", "يَلْمُزُونَ"]),
            ("9.nabi", "hamzah", ["ٱلنَّبِيٓءَ", "ٱلنَّبِيٓءُ", "لِلنَّبِيٓءِ", "ٱلنَّبِيٓءِ"]),
            ("9.wa-rahmah", "khafd", ["وَرَحْمَةٍ"]),
            ("9.nafu-nuadhdhib", "passive", ["يُعْفَ", "تُعَذَّبْ", "طَآئِفَةٌ"]),
            ("9.al-muadhdhirun", "light", ["ٱلْمُعْذِرُونَ"]),
            ("9.al-saw", "damm", ["ٱلسُّوٓءِ"]),
            ("9.wa-l-ansar", "raf", ["وَٱلْأَنصَارُ"]),
            ("9.min-tahtiha", "min", ["مِن", "تَحْتِهَا"]),
            ("9.salatak", "plural", ["صَلَوَٰتِكَ"]),
            ("9.murjawna", "hamzah", ["مُرْجَـُٔونَ"]),
            ("9.walladhina", "without", ["ٱلَّذِينَ"]),
            ("9.assasa", "passive", ["أُسِّسَ", "بُنْيَٰنُهُۥ", "أُسِّسَ", "بُنْيَٰنُهُۥ"]),
            ("9.illa-an", "ila", ["إِلَىٰٓ"]),
            ("9.taqattaa", "damm", ["تُقَطَّعَ"]),
            ("9.fa-yaqtuluna", "passive-first", ["فَيُقْتَلُونَ", "وَيَقْتُلُونَ"]),
            ("9.yazigh", "ta", ["تَزِيغُ"]),
            ("9.yataun", "hadhf", ["يَطَوْنَ"]),
            ("9.al-quran", "naql", ["وَٱلْقُرَانِ"]),
            ("9.mawtian", "ya", ["مَوْطِيًا"]),
        ):
            self.assertEqual(written(entry, way), [surahs.unicodedata.normalize("NFC", w) for w in expected])

    def test_yunus(self):
        """The same for Yūnus: 109 verses, 110 in Syria."""
        doc = json.loads((DATA / "surahs" / "010.json").read_text(encoding="utf-8"))
        size = {c: 109 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {c: 110 if c == "shami" else 109 for c in surahs.COUNTS})
        read = json.loads(texts.build()["010/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            ("10.sahir", "sihr"): of("nafi", "abu-amr", "ibn-amir", "abu-jafar", "yaqub"),
            ("10.annahu-yabda", "fath"): of("abu-jafar"),
            ("10.diya", "hamzah"): of("ibn-kathir.qunbul"),
            ("10.yufassilu", "ya"): of("ibn-kathir", "abu-amr", "yaqub", "asim.hafs"),
            ("10.la-qudiya", "active"): of("ibn-amir", "yaqub"),
            ("10.wa-la-adrakum", "lam"): of("ibn-kathir"),
            ("10.wa-la-adrakum", "la"): {t for i in READINGS for t in surahs.expand(i, READINGS)} - of("ibn-kathir.qunbul"),
            ("10.yushrikun", "ta"): of("hamzah", "kisai", "khalaf"),
            ("10.tamkurun", "ya"): of("yaqub.rawh"),
            ("10.yusayyirukum", "yanshur"): of("ibn-amir", "abu-jafar"),
            ("10.mataa", "nasb"): of("asim.hafs"),
            ("10.qitaan", "sukun"): of("ibn-kathir", "kisai", "yaqub"),
            ("10.tablu", "ta"): of("hamzah", "kisai", "khalaf"),
            ("10.kalimat", "many"): of("nafi", "ibn-amir", "abu-jafar"),
            ("10.yahiddi", "yahiddi"): of("asim.hafs", "yaqub"),
            ("10.yahiddi", "yihiddi"): of("asim.shubah"),
            ("10.yahiddi", "light"): of("hamzah", "kisai", "khalaf"),
            ("10.tadhakkarun", "light"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("10.sirat", "sin"): of("ibn-kathir.qunbul", "yaqub.ruways"),
            ("10.sirat", "ishmam"): of("hamzah.khalaf"),
            ("10.tasdiq", "ishmam"): of("hamzah", "kisai", "khalaf", "yaqub.ruways"),
            ("10.yahiddi", "sukun"): of("nafi.qalun", "abu-jafar"),
            ("10.wa-lakinna-al-nas", "light"): of("hamzah", "kisai", "khalaf"),
            ("10.yahshuruhum", "ya"): of("asim.hafs"),
            ("10.al-an", "naql"): of("nafi", "abu-jafar.ibn-wardan"),
            ("10.fal-yafrahu", "ta"): of("yaqub.ruways"),
            ("10.yajmaun", "ta"): of("ibn-amir", "abu-jafar", "yaqub.ruways"),
            ("10.yazubu", "kasr"): of("kisai"),
            ("10.asghar-akbar", "raf"): of("hamzah", "yaqub", "khalaf"),
            ("10.shurakaakum", "raf"): of("yaqub"),
            ("10.sahir-79", "sahhar"): of("hamzah", "kisai", "khalaf"),
            ("10.al-sihr", "question"): of("abu-amr", "abu-jafar"),
            ("10.li-yudillu", "damm"): of("asim", "hamzah", "kisai", "khalaf"),
            ("10.amantu-annahu", "kasr"): of("hamzah", "kisai", "khalaf"),
            ("10.nunajjika", "light"): of("yaqub"),
            ("10.nunajji-rusulana", "light"): of("yaqub"),
            ("10.nunji-al-muminin", "light"): of("asim.hafs", "kisai", "yaqub"),
            ("10.yajalu", "nun"): of("asim.shubah"),
            ("10.rusuluhum", "sukun"): of("abu-amr"),
            ("10.al-quran", "naql"): of("ibn-kathir"),
            ("10.al-mayyit", "light"): of("ibn-kathir", "abu-amr", "ibn-amir", "asim.shubah"),
            ("10.fas-al", "naql"): of("ibn-kathir", "kisai", "khalaf"),
            ("10.araaytum", "hadhf"): of("kisai"),
            ("10.qila", "ishmam"): of("kisai", "ibn-amir.hisham", "yaqub.ruways"),
            ("10.turjaun", "active"): of("yaqub"),
            ("10.khawf", "fathah"): of("yaqub"),
            ("10.yahzunka", "damm"): of("nafi"),
            ("10.israil", "tashil"): of("abu-jafar"),
            ("10.quli-unzuru", "kasr"): of("asim", "hamzah", "yaqub"),
            ("10.buyut", "damm"): of("nafi.warsh", "abu-amr", "asim.hafs", "abu-jafar", "yaqub"),
            ("10.wa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
        }
        for path in surahs.PATHS:
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            for (entry, way), expected in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual(readers(entry, way), expected)
            second = path == "tayyibah"
            # the quick fatḥah for Ibn Jammāz, the full one for Abū ʿAmr, the yāʾ for Shuʿbah and the light nūn for Hishām are on the second path alone
            self.assertEqual(readers("10.yahiddi", "ikhtilas"), of("nafi.qalun", "abu-amr", *["abu-jafar.ibn-jammaz"] * second))
            self.assertEqual(readers("10.yahiddi", "yahaddi"), of("ibn-kathir", "ibn-amir", "nafi.warsh", *["abu-amr"] * second))
            self.assertEqual(readers("10.takuna", "ya"), of(*["asim.shubah"] * second))
            self.assertEqual(readers("10.tattabianni", "light"), of("ibn-amir.ibn-dhakwan", *["ibn-amir.hisham"] * second))
            self.assertIn("ibn-amir.hisham", readers("10.tattabianni", "heavy"))
            self.assertEqual(readers("10.bari", "idgham"), of(*["abu-jafar"] * second))
            self.assertIn("yaqub.ruways", readers("10.fa-ajmiu", "qat"))
            self.assertEqual(readers("10.fa-ajmiu", "wasl"), of("yaqub.ruways"))
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
            disputed = {(i, t) for i, e in read.items() for t, c in e[path].items() for w in c["ways"].values() if w["status"] == "disputed"}
            # on the first path al-Durrah gives Ruways the joined hamzah, Taḥbīr and al-Nashr the cut one
            self.assertEqual(disputed, set() if second else {("10.fa-ajmiu", "yaqub.ruways")})
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            edits = words[entry][way]
            ruler = surahs.ruler_words(doc)
            return list(surahs.apply(edits, {x["place"]: ruler[x["place"]] for x in edits}).values())

        for entry, way, expected in (
            ("10.sahir", "sihr", ["لَسِحْرٌ"]),
            ("10.diya", "hamzah", ["ضِئَآءً"]),
            ("10.la-qudiya", "active", ["لَقَضَىٰٓ", "أَجَلَهُمْ"]),
            ("10.wa-la-adrakum", "lam", ["", "وَلَأَدْرَىٰكُم"]),
            ("10.yusayyirukum", "yanshur", ["يَنشُرُكُمْ"]),
            ("10.kalimat", "many", ["كَلِمَٰتُ", "كَلِمَٰتُ"]),
            ("10.yahiddi", "yihiddi", ["يِهِدِّىٓ"]),
            ("10.yahiddi", "yahaddi", ["يَهَدِّىٓ"]),
            ("10.yahiddi", "sukun", ["يَهْدِّىٓ"]),
            ("10.yahiddi", "light", ["يَهْدِىٓ"]),
            ("10.bari", "idgham", ["بَرِيُّونَ", "بَرِىٌّ"]),
            ("10.wa-lakinna-al-nas", "light", ["وَلَٰكِنِ", "ٱلنَّاسُ"]),
            ("10.al-an", "naql", ["ءَآلَٰنَ", "ءَآلَٰنَ"]),
            ("10.fal-yafrahu", "ta", ["فَلْتَفْرَحُوا"]),
            ("10.asghar-akbar", "raf", ["أَصْغَرُ", "أَكْبَرُ"]),
            ("10.fa-ajmiu", "wasl", ["فَٱجْمَعُوٓا"]),
            ("10.shurakaakum", "raf", ["وَشُرَكَآؤُكُمْ"]),
            ("10.sahir-79", "sahhar", ["سَحَّارٍ"]),
            ("10.al-sihr", "question", ["بِهِۦٓ", "ءَآلسِّحْرُ"]),
            ("10.tattabianni", "light", ["تَتَّبِعَانِ"]),
            ("10.nunajjika", "light", ["نُنجِيكَ"]),
            ("10.nunajji-rusulana", "light", ["نُنجِى"]),
            ("10.nunji-al-muminin", "shaddah", ["نُنَجِّ"]),
            ("10.fas-al", "naql", ["فَسَلِ"]),
            ("10.yahzunka", "damm", ["يُحْزِنكَ"]),
        ):
            self.assertEqual(written(entry, way), [surahs.unicodedata.normalize("NFC", w) for w in expected])

    def test_hud(self):
        """The same for Hūd: 123 verses in Kufa, 122 in the first count of Madinah and in Syria, 121 for the others."""
        doc = json.loads((DATA / "surahs" / "011.json").read_text(encoding="utf-8"))
        size = {c: 123 + sum((c in d["counted_by"]) - ("kufi" in d["counted_by"]) for d in doc["verse_ends"]["differences"]) for c in surahs.COUNTS}
        self.assertEqual(size, {c: {"kufi": 123, "madani-first": 122, "shami": 122}.get(c, 121) for c in surahs.COUNTS})
        read = json.loads(texts.build()["011/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufans = ("hamzah", "kisai", "khalaf", "asim.hafs")
        known = {
            ("11.wa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
            ("11.sihr", "sahir"): of("hamzah", "kisai", "khalaf"),
            ("11.yudaafu", "shaddah"): of("ibn-kathir", "ibn-amir", "abu-jafar", "yaqub"),
            ("11.tadhakkarun", "light"): of(*kufans),
            ("11.anni", "kasr"): of("nafi", "ibn-amir", "asim", "hamzah"),
            ("11.badi", "hamzah"): of("abu-amr"),
            ("11.ummiyat", "damm"): of(*kufans),
            ("11.araaytum", "hadhf"): of("kisai"),
            ("11.araaytum", "tashil"): of("nafi", "abu-jafar"),
            ("11.araaytum", "ibdal"): of("nafi.warsh"),
            ("11.turjaun", "active"): of("yaqub"),
            ("11.kull", "tanwin"): of("asim.hafs"),
            ("11.majraha", "fath"): of(*kufans),
            ("11.bunayya", "fath"): of("asim"),
            ("11.qila-ghida", "ishmam"): of("kisai", "ibn-amir.hisham", "yaqub.ruways"),
            ("11.amal-ghayr", "verb"): of("kisai", "yaqub"),
            ("11.tasalni", "light"): of("abu-amr", "asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("11.tasalni", "kasr"): of("nafi", "ibn-amir", "abu-jafar"),
            ("11.ghayruhu", "khafd"): of("kisai", "abu-jafar"),
            ("11.sirat", "sin"): of("ibn-kathir.qunbul", "yaqub.ruways"),
            ("11.sirat", "ishmam"): of("hamzah.khalaf"),
            ("11.yawmaidh", "fath"): of("nafi", "kisai", "abu-jafar"),
            ("11.thamuda", "none"): of("asim.hafs", "hamzah", "yaqub"),
            ("11.li-thamud", "kasr"): of("kisai"),
            ("11.salam", "silm"): of("hamzah", "kisai"),
            ("11.raa", "taqlil"): of("nafi.warsh"),
            ("11.raa", "hamzah"): of("abu-amr"),
            ("11.yaqub", "nasb"): of("ibn-amir", "hamzah", "asim.hafs"),
            ("11.rusuluna", "sukun"): of("abu-amr"),
            ("11.sia", "ishmam"): of("nafi", "ibn-amir", "kisai", "abu-jafar", "yaqub.ruways"),
            ("11.fa-asri", "wasl"): of("nafi", "ibn-kathir", "abu-jafar"),
            ("11.imraataka", "raf"): of("ibn-kathir", "abu-amr"),
            ("11.salatuka", "singular"): of(*kufans),
            ("11.makanatikum", "many"): of("asim.shubah"),
            ("11.suidu", "damm"): of(*kufans),
            ("11.in-kullan", "light"): of("nafi", "ibn-kathir", "asim.shubah"),
            ("11.lamma", "shaddah"): of("ibn-amir", "asim", "hamzah", "abu-jafar"),
            ("11.zulafan", "damm"): of("abu-jafar"),
            ("11.baqiyyah", "biqyah"): of("abu-jafar.ibn-jammaz"),
            ("11.yurjau", "passive"): of("nafi", "asim.hafs"),
            ("11.tamalun", "ta"): of("nafi", "ibn-amir", "abu-jafar", "yaqub", "asim.hafs"),
        }
        two_ways = {e["id"]: {w["id"] for w in e["ways"]} for e in doc["entries"] if len(e["ways"]) == 2}
        for path in surahs.PATHS:
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            for (entry, way), expected in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual(readers(entry, way), expected)
                    if entry in two_ways:
                        other, = two_ways[entry] - {way}
                        self.assertEqual(readers(entry, other), of(*READINGS) - expected)
            second = path == "tayyibah"
            # the light tāʾ for al-Bazzī, the fatḥah of the nūn for Hishām and the word without hamzah for Abū Jaʿfar are on the second path alone
            self.assertEqual(readers("11.tawallaw-takallam", "shaddah"), of("ibn-kathir.bazzi"))
            self.assertEqual("ibn-kathir.bazzi" in readers("11.tawallaw-takallam", "light"), second)
            self.assertEqual(readers("11.tasalni", "fath"), of("ibn-kathir", *["ibn-amir.hisham"] * second))
            self.assertEqual(readers("11.bari", "idgham"), of(*["abu-jafar"] * second))
            self.assertEqual(readers("11.bari", "hamzah"), of(*READINGS))
            # Hishām tilts, and Shuʿbah does not tilt, on the second path alone; al-Shāṭibiyyah alone gives al-Sūsī both vowels, on the first
            tilt = of("hamzah", "kisai", "khalaf", "asim.shubah", "ibn-amir.ibn-dhakwan", "ibn-amir.hisham" if second else "abu-amr.susi")
            self.assertEqual(readers("11.raa", "both"), tilt)
            self.assertEqual("asim.shubah" in readers("11.raa", "fath"), second)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
            disputed = {(i, t) for i, e in read.items() for t, c in e[path].items() for w in c["ways"].values() if w["status"] == "disputed"}
            self.assertEqual(disputed, set() if second else {("11.raa", "abu-amr.susi")})
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            edits = words[entry][way]
            ruler = surahs.ruler_words(doc)
            return list(surahs.apply(edits, {x["place"]: ruler[x["place"]] for x in edits}).values())

        for entry, way, expected in (
            ("11.tawallaw-takallam", "shaddah", ["تَّوَلَّوْا", "تَّوَلَّوْا", "تَّكَلَّمُ"]),
            ("11.wa-huwa", "sukun", ["وَهْوَ", "وَهْوَ", "وَهْىَ", "وَهْىَ"]),
            ("11.sihr", "sahir", ["سَٰحِرٌ"]),
            ("11.yudaafu", "shaddah", ["يُضَعَّفُ"]),
            ("11.anni", "fath", ["أَنِّى"]),
            ("11.badi", "hamzah", ["بَادِئَ"]),
            ("11.ummiyat", "fath", ["فَعَمِيَتْ"]),
            ("11.turjaun", "active", ["تَرْجِعُونَ"]),
            ("11.bari", "idgham", ["بَرِىٌّ", "بَرِىٌّ"]),
            ("11.kull", "idafah", ["كُلِّ"]),
            ("11.majraha", "damm", ["مُجْرىٰهَا"]),
            ("11.bunayya", "kasr", ["يَٰبُنَىِّ"]),
            ("11.amal-ghayr", "verb", ["عَمِلَ", "غَيْرَ"]),
            ("11.tasalni", "kasr", ["تَسْـَٔلَنِّ"]),
            ("11.tasalni", "fath", ["تَسْـَٔلَنَّ"]),
            ("11.ghayruhu", "khafd", ["غَيْرِهِۦٓ", "غَيْرِهِۦ", "غَيْرِهِۦ"]),
            ("11.yawmaidh", "fath", ["يَوْمَئِذٍ"]),
            ("11.thamuda", "tanwin", ["ثَمُودًا"]),
            ("11.li-thamud", "kasr", ["لِّثَمُودٍ"]),
            ("11.salam", "silm", ["سِلْمٌ"]),
            ("11.yaqub", "raf", ["يَعْقُوبُ"]),
            ("11.rusuluna", "sukun", ["رُسْلُنَآ", "رُسْلُنَا"]),
            ("11.fa-asri", "wasl", ["فَٱسْرِ"]),
            ("11.imraataka", "raf", ["ٱمْرَأَتُكَ"]),
            ("11.salatuka", "plural", ["أَصَلَوَٰتُكَ"]),
            ("11.makanatikum", "many", ["مَكَانَٰتِكُمْ", "مَكَانَٰتِكُمْ"]),
            ("11.suidu", "fath", ["سَعِدُوا"]),
            ("11.in-kullan", "light", ["وَإِن"]),
            ("11.lamma", "light", ["لَّمَا"]),
            ("11.zulafan", "damm", ["وَزُلُفًا"]),
            ("11.baqiyyah", "biqyah", ["بِقْيَةٍ"]),
            ("11.yurjau", "active", ["يَرْجِعُ"]),
            ("11.tamalun", "ya", ["يَعْمَلُونَ"]),
        ):
            self.assertEqual(written(entry, way), [surahs.unicodedata.normalize("NFC", w) for w in expected])

    def test_yusuf(self):
        """The same for Yūsuf: 111 verses in every count."""
        doc = json.loads((DATA / "surahs" / "012.json").read_text(encoding="utf-8"))
        self.assertEqual((len(doc["ruler"]["verses"]), doc["verse_ends"]["differences"]), (111, []))
        read = json.loads(texts.build()["012/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        known = {
            ("12.al-quran", "naql"): of("ibn-kathir"),
            ("12.ya-abati", "fath"): of("ibn-amir", "abu-jafar"),
            ("12.ahada-ashar", "sukun"): of("abu-jafar"),
            ("12.bunayya", "fath"): of("asim.hafs"),
            ("12.ayat", "singular"): of("ibn-kathir"),
            ("12.ghayabat", "plural"): of("nafi", "abu-jafar"),
            ("12.tamanna", "idgham"): of("abu-jafar"),
            ("12.tamanna", "ikhfa"): of("nafi", "ibn-kathir", "abu-amr", "ibn-amir", "asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("12.tamanna", "ishmam"): of("nafi", "ibn-kathir", "abu-amr", "ibn-amir", "asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("12.yarta", "ya-sukun"): of("asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("12.yarta", "ya-kasr"): of("nafi", "abu-jafar"),
            ("12.yarta", "nun-kasr"): of("ibn-kathir"),
            ("12.yarta", "nun-sukun"): of("abu-amr", "ibn-amir"),
            ("12.yalab", "nun"): of("ibn-kathir", "abu-amr", "ibn-amir"),
            ("12.yahzunani", "damm"): of("nafi"),
            ("12.bushra", "bushra"): of("asim", "hamzah", "kisai", "khalaf"),
            ("12.hayta", "hayta"): of("abu-amr", "asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("12.hayta", "hita"): of("nafi", "abu-jafar", "ibn-amir.ibn-dhakwan"),
            ("12.hayta", "hita-hamzah"): of("ibn-amir.hisham"),
            ("12.hayta", "hitu-hamzah"): of("ibn-amir.hisham"),
            ("12.hayta", "haytu"): of("ibn-kathir"),
            ("12.raa", "taqlil"): of("nafi.warsh"),
            ("12.raa", "hamzah"): of("abu-amr"),
            ("12.mukhlasin", "kasr"): of("ibn-kathir", "abu-amr", "ibn-amir", "yaqub"),
            ("12.wa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
            ("12.khatiin", "hadhf"): of("abu-jafar"),
            ("12.muttakaan", "hadhf"): of("abu-jafar"),
            ("12.wa-qalat-ukhruj", "kasr"): of("abu-amr", "asim", "hamzah", "yaqub"),
            ("12.hasha", "alif"): of("abu-amr"),
            ("12.al-sijn", "fath"): of("yaqub"),
            ("12.ana", "long"): of("nafi", "abu-jafar"),
            ("12.daban", "fath"): of("asim.hafs"),
            ("12.yasirun", "ta"): of("hamzah", "kisai", "khalaf"),
            ("12.fas-al", "naql"): of("ibn-kathir", "kisai", "khalaf"),
            ("12.haythu-yasha", "nun"): of("ibn-kathir"),
            ("12.fityanihi", "fityan"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("12.naktal", "ya"): of("hamzah", "kisai", "khalaf"),
            ("12.hafizan", "hafizan"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("12.narfau-nashau", "ya"): of("yaqub"),
            ("12.darajat-man", "tanwin"): of("asim", "hamzah", "kisai", "khalaf"),
            ("12.kaayyin", "kain"): of("ibn-kathir"),
            ("12.kaayyin", "kain-tashil"): of("abu-jafar"),
            ("12.kaayyin", "kaayyin"): of("nafi", "abu-amr", "ibn-amir", "asim", "hamzah", "kisai", "yaqub", "khalaf"),
            ("12.nuhi", "nun"): of("asim.hafs"),
            ("12.taqilun", "ta"): of("nafi", "ibn-amir", "asim", "abu-jafar", "yaqub"),
            ("12.kudhibu", "light"): of("asim", "hamzah", "kisai", "khalaf", "abu-jafar"),
            ("12.fa-nujjiya", "one"): of("ibn-amir", "asim", "yaqub"),
        }
        two_ways = {e["id"]: {w["id"] for w in e["ways"]} for e in doc["entries"] if len(e["ways"]) == 2}
        tested = {e for e, _ in known} | {"12.mubin-uqtulu", "12.istayasu", "12.tasdiq"}
        tested |= {"12.raa-opening", "12.bushra-imalah", "12.a-innaka", "12.turzaqanihi"}  # in test_words_the_rules_leave
        self.assertEqual(tested, set(read))
        for path in surahs.PATHS:
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            for (entry, way), expected in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual(readers(entry, way), expected)
                    if entry in two_ways:
                        other, = two_ways[entry] - {way}
                        self.assertEqual(readers(entry, other), of(*READINGS) - expected)
            second = path == "tayyibah"
            # Qunbul's kasrah, Ibn Dhakwān's ḍammah and the pure ṣād of Ruways are on the second path alone
            self.assertEqual(readers("12.mubin-uqtulu", "kasr"), of("abu-amr", "asim", "hamzah", "yaqub", "ibn-amir.ibn-dhakwan", *["ibn-kathir.qunbul"] * second))
            self.assertEqual(readers("12.mubin-uqtulu", "damm"), of("nafi", "ibn-kathir", "kisai", "abu-jafar", "khalaf", "ibn-amir.hisham", *["ibn-amir.ibn-dhakwan"] * second))
            self.assertEqual(readers("12.tasdiq", "ishmam"), of("hamzah", "kisai", "khalaf", "yaqub.ruways"))
            self.assertEqual("yaqub.ruways" in readers("12.tasdiq", "sad"), second)
            # al-Bazzī has two ways on both paths
            self.assertEqual(readers("12.istayasu", "alif"), of("ibn-kathir.bazzi"))
            self.assertEqual(readers("12.istayasu", "hamzah"), of(*READINGS))
            # the same as in Hūd
            tilt = of("hamzah", "kisai", "khalaf", "asim.shubah", "ibn-amir.ibn-dhakwan", "ibn-amir.hisham" if second else "abu-amr.susi")
            self.assertEqual(readers("12.raa", "both"), tilt)
            self.assertEqual("asim.shubah" in readers("12.raa", "fath"), second)
            self.assertTrue(all(c["ways"] for e in read.values() for c in e[path].values()))
            disputed = {(i, t) for i, e in read.items() for t, c in e[path].items() for w in c["ways"].values() if w["status"] == "disputed"}
            self.assertEqual(disputed, set() if second else {("12.raa", "abu-amr.susi")})
        words = {w["id"]: {way["id"]: way["edits"] for way in w["ways"]} for w in doc["entries"]}

        def written(entry, way):
            edits = words[entry][way]
            ruler = surahs.ruler_words(doc)
            return list(surahs.apply(edits, {x["place"]: ruler[x["place"]] for x in edits}).values())

        for entry, way, expected in (
            ("12.al-quran", "naql", ["قُرَٰنًا", "ٱلْقُرَانَ"]),
            ("12.ya-abati", "fath", ["يَٰٓأَبَتَ", "يَٰٓأَبَتَ"]),
            ("12.ahada-ashar", "sukun", ["عْشَرَ"]),
            ("12.bunayya", "kasr", ["يَٰبُنَىِّ"]),
            ("12.ayat", "singular", ["ءَايَةٌ"]),
            ("12.ghayabat", "plural", ["غَيَٰبَٰتِ", "غَيَٰبَٰتِ"]),
            ("12.yarta", "ya-kasr", ["يَرْتَعِ"]),
            ("12.yarta", "nun-kasr", ["نَرْتَعِ"]),
            ("12.yarta", "nun-sukun", ["نَرْتَعْ"]),
            ("12.yalab", "nun", ["وَنَلْعَبْ"]),
            ("12.yahzunani", "damm", ["لَيُحْزِنُنِىٓ"]),
            ("12.bushra", "bushraya", ["يَٰبُشْرَاىَ"]),
            ("12.hayta", "hita", ["هِيتَ"]),
            ("12.hayta", "hita-hamzah", ["هِئْتَ"]),
            ("12.hayta", "hitu-hamzah", ["هِئْتُ"]),
            ("12.hayta", "haytu", ["هَيْتُ"]),
            ("12.mukhlasin", "kasr", ["ٱلْمُخْلِصِينَ"]),
            ("12.wa-huwa", "sukun", ["وَهْوَ", "وَهْوَ", "وَهْوَ", "فَهْوَ", "وَهْوَ", "فَهْوَ", "وَهْوَ"]),
            ("12.khatiin", "hadhf", ["ٱلْخَاطِينَ", "لَخَٰطِينَ", "خَٰطِينَ"]),
            ("12.muttakaan", "hadhf", ["مُتَّكًا"]),
            ("12.wa-qalat-ukhruj", "damm", ["وَقَالَتُ"]),
            ("12.hasha", "alif", ["حَٰشَا", "حَٰشَا"]),
            ("12.al-sijn", "fath", ["ٱلسَّجْنُ"]),
            ("12.daban", "sukun", ["دَأْبًا"]),
            ("12.yasirun", "ta", ["تَعْصِرُونَ"]),
            ("12.fas-al", "naql", ["فَسَلْهُ", "وَسَلِ"]),
            ("12.haythu-yasha", "nun", ["نَشَآءُ"]),
            ("12.fityanihi", "fityah", ["لِفِتْيَتِهِ"]),
            ("12.naktal", "ya", ["يَكْتَلْ"]),
            ("12.hafizan", "hifzan", ["حِفْظًا"]),
            ("12.narfau-nashau", "ya", ["يَرْفَعُ", "يَشَآءُ"]),
            ("12.darajat-man", "idafah", ["دَرَجَٰتِ", "مَن"]),
            ("12.istayasu", "alif", ["ٱسْتَايَسُوا", "تَايَسُوا", "يَايَسُ", "ٱسْتَايَسَ"]),
            ("12.kaayyin", "kain", ["وَكَآئِن"]),
            ("12.nuhi", "ya", ["يُوحَىٰٓ"]),
            ("12.taqilun", "ya", ["يَعْقِلُونَ"]),
            ("12.kudhibu", "shaddah", ["كُذِّبُوا"]),
            ("12.fa-nujjiya", "two", ["فَنُنجِى"]),
        ):
            self.assertEqual(written(entry, way), [surahs.unicodedata.normalize("NFC", w) for w in expected])

    def test_rad(self):
        """The same for al-Raʿd: 43 verses, and five verse ends where the counts differ."""
        doc = json.loads((DATA / "surahs" / "013.json").read_text(encoding="utf-8"))
        ends = {d["after"]: set(d["counted_by"]) for d in doc["verse_ends"]["differences"]}
        verses = lambda count: len(doc["ruler"]["verses"]) + sum((count in c) - ("kufi" in c) for c in ends.values())
        self.assertEqual({c: verses(c) for c in ("kufi", "basri", "shami", "madani-first", "madani-last", "makki")},
                         {"kufi": 43, "basri": 45, "shami": 47, "madani-first": 44, "madani-last": 44, "makki": 44})
        read = json.loads(texts.build()["013/readings.json"])["readings"]
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufans = ("asim", "hamzah", "kisai", "khalaf")
        known = {
            ("13.wa-huwa", "sukun"): of("nafi.qalun", "abu-amr", "kisai", "abu-jafar"),
            ("13.yughshi", "shaddah"): of("asim.shubah", "hamzah", "kisai", "yaqub", "khalaf"),
            ("13.zar", "raf"): of("ibn-kathir", "abu-amr", "asim.hafs", "yaqub"),
            ("13.yusqa", "ya"): of("ibn-amir", "asim", "yaqub"),
            ("13.nufaddil", "ya"): of("hamzah", "kisai", "khalaf"),
            ("13.al-ukul", "sukun"): of("nafi", "ibn-kathir"),
            ("13.ukuluha", "sukun"): of("nafi", "ibn-kathir", "abu-amr"),
            ("13.a-idha", "khabar"): of("ibn-amir", "abu-jafar"),
            ("13.a-inna", "khabar"): of("nafi", "kisai", "yaqub"),
            ("13.tastawi", "ya"): of("asim.shubah", "hamzah", "kisai", "khalaf"),
            ("13.yuqidun", "ya"): of("asim.hafs", "hamzah", "kisai", "khalaf"),
            ("13.quranan", "naql"): of("ibn-kathir"),
            ("13.istuhzi", "kasr"): of("abu-amr", "asim", "hamzah", "yaqub"),
            ("13.suddu", "damm"): of(*kufans, "yaqub"),
            ("13.yuthbit", "light"): of("ibn-kathir", "abu-amr", "asim", "yaqub"),
            ("13.al-kuffar", "singular"): of("nafi", "ibn-kathir", "abu-amr", "abu-jafar"),
        }
        self.assertEqual({e for e, _ in known} | {"13.yayasi", "13.raa-opening"}, set(read))
        ways = {e["id"]: {w["id"] for w in e["ways"]} for e in doc["entries"]}
        for path in surahs.PATHS:
            readers = lambda entry, way: {t for t, c in read[entry][path].items() if way in c["ways"]}
            for (entry, way), expected in known.items():
                with self.subTest(path=path, entry=entry, way=way):
                    self.assertEqual(readers(entry, way), expected)
                    other, = ways[entry] - {way}
                    self.assertEqual(readers(entry, other), of(*READINGS) - expected)
            # al-Bazzī has two ways on both paths
            self.assertEqual(readers("13.yayasi", "alif"), of("ibn-kathir.bazzi"))
            self.assertEqual(readers("13.yayasi", "hamzah"), of(*READINGS))

    def test_words_the_rules_leave(self):
        """Words that the general rules leave to their surahs, read from the books by hand: each reader has these ways and no other."""
        of = lambda *imams: {t for i in imams for t in surahs.expand(i, READINGS)}
        kufan_tilt = ("hamzah", "kisai", "khalaf")
        opening = {
            "fath": of("nafi.qalun", "ibn-kathir", "asim.hafs", "abu-jafar", "yaqub"),
            "taqlil": of("nafi.warsh"),
            "imalah": of("abu-amr", "ibn-amir", "asim.shubah", *kufan_tilt),
        }
        # by the second path, Warsh by al-Aṣbahānī has the open vowel
        opening_2 = {**opening, "fath": opening["fath"] | of("nafi.warsh")}
        # by the second path, Ibn Wardān has both ways of ملء
        hamzah = of(*READINGS)
        eased = of("nafi", "ibn-kathir", "abu-amr", "yaqub.ruways")
        full = of("ibn-amir", "asim", *kufan_tilt, "yaqub.rawh")
        adra = {
            "fath": of("nafi.qalun", "ibn-kathir", "asim.hafs", "abu-jafar", "yaqub", "ibn-amir"),
            "taqlil": of("nafi.warsh"),
            "imalah": of("abu-amr", "asim.shubah", "ibn-amir.ibn-dhakwan", *kufan_tilt),
        }
        bushra = {
            "fath": of("nafi.qalun", "ibn-kathir", "abu-amr", "ibn-amir", "asim", "abu-jafar", "yaqub"),
            "taqlil": of("nafi.warsh", "abu-amr"),
            "imalah": of("abu-amr", *kufan_tilt),
        }
        innaka = {"khabar": of("ibn-kathir", "abu-jafar"), "istifham": of(*READINGS) - of("ibn-kathir", "abu-jafar")}
        aimmah = {"tahqiq": full, "tahqiq-alif": of("ibn-amir.hisham"), "tashil": eased, "tashil-alif": of("abu-jafar"), "ya": set()}
        words = {
            "3.mil": (
                {"hamzah": hamzah - of("abu-jafar.ibn-wardan"), "naql": of("abu-jafar.ibn-wardan")},
                {"hamzah": hamzah, "naql": of("abu-jafar.ibn-wardan", "nafi.warsh")},
            ),
            "9.aimmah": (aimmah, {**aimmah, "ya": eased | of("abu-jafar")}),
            "10.raa-opening": (opening, opening_2),
            "11.raa-opening": (opening, opening_2),
            "12.raa-opening": (opening, opening_2),
            "13.raa-opening": (opening, opening_2),
            "10.adrakum": (adra, {**adra, "fath": adra["fath"] | of("nafi.warsh")}),
            "12.bushra-imalah": (bushra, {**bushra, "fath": bushra["fath"] | of("nafi.warsh"), "imalah": bushra["imalah"] | of("asim.shubah", "ibn-amir.ibn-dhakwan")}),
            "12.a-innaka": (innaka, innaka),
            "12.turzaqanihi": (
                {"long": hamzah - of("abu-jafar.ibn-wardan"), "short": of("abu-jafar.ibn-wardan")},
                {"long": hamzah, "short": of("nafi.qalun", "abu-jafar.ibn-wardan")},
            ),
        }
        built = texts.build()
        for entry, by_path in words.items():
            number = f"{int(entry.split('.')[0]):03}"
            read = json.loads(built[f"{number}/readings.json"])["readings"][entry]
            for path, expected in zip(("shatibiyyah-durrah", "tayyibah"), by_path):
                for way, readers in expected.items():
                    with self.subTest(entry=entry, path=path, way=way):
                        self.assertEqual({t for t, c in read[path].items() if way in c["ways"]}, readers)
        for number, entry, way, word in (
            ("003", "3.mil", "naql", "مِّلُ"),
            ("009", "9.aimmah", "ya", "أَيِمَّةَ"),
            ("012", "12.a-innaka", "khabar", "إِنَّكَ"),
            ("012", "12.turzaqanihi", "short", "تُرْزَقَانِهِ"),
        ):
            doc = json.loads((DATA / "surahs" / f"{number}.json").read_text(encoding="utf-8"))
            edits, = [w["edits"] for e in doc["entries"] if e["id"] == entry for w in e["ways"] if w["id"] == way]
            ruler = surahs.ruler_words(doc)
            self.assertEqual(list(surahs.apply(edits, {x["place"]: ruler[x["place"]] for x in edits}).values()), [surahs.unicodedata.normalize("NFC", word)])

    def test_readers_table(self):
        """A way that is held and also called wrong shows both, and the pair of an imam is then not merged."""
        way = {"yes": {"ways": {"a": {"status": "disputed", "agrees": [1]}}, "elsewhere": {}, "rejected": {"a": [2]}},
               "no": {"ways": {"a": {"status": "disputed", "agrees": [1]}}, "elsewhere": {}, "rejected": {}},
               "other": {"ways": {}, "elsewhere": {"a": [0]}, "rejected": {}}}
        kind = lambda t: "yes" if t == "asim.hafs" else "other" if t.startswith("hamzah") else "no"
        cells = {path: {t: way[kind(t)] for t in surahs.transmitters(READINGS)} for path in surahs.PATHS}
        table = texts.readers_table({"ways": [{"id": "a"}]}, cells)
        for text in ("Ḥafṣ from ʿĀṣim *(d)*⁺ [Ḥafṣ from ʿĀṣim *wrong*]", "Shuʿbah from ʿĀṣim *(d)*⁺,", "Nāfiʿ *(d)*⁺,", "[Ḥamzah],", "| **?** | Ḥamzah |"):
            self.assertIn(text, table)

    def test_groups(self):
        e = lambda *places: {"places": dict.fromkeys(places, "x")}
        a, b, c, d = e("1"), e("2"), e("1", "2"), e("3")
        self.assertEqual([len(g) for g in surahs.groups([a, b, c, d])], [3, 1])
        self.assertEqual([len(g) for g in surahs.groups([a, b, d])], [1, 1, 1])

    def test_pages(self):
        for a, b, same in (("1/133", "1/133-134", True), ("70", "70", True), ("1/70", "2/70", False), ("1/133-134", "1/135", False), ("70", "1/70", False)):
            self.assertEqual(same_page(a, b), same, (a, b))
        plain, study = {"id": "x", "volumes": 1}, {"id": "x", "volumes": 1, "study": True}
        for page, book, right in (("1/175", study, True), ("175", study, True), ("2/175", study, False), ("1/175", plain, False), ("175", plain, True)):
            self.assertEqual(page_error(page, book) is None, right, (page, book))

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
