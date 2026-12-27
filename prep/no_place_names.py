#!/usr/bin/env python3
"""Norway: the Sami and Kven names of municipalities and places -> eval/reference/no/place_names.tsv (checked in).

The address file carries one name of a municipality and of a postal place ("KARASJOK"); a letter may be addressed to
"Kárášjohka" or "Kaarasjoki". The names come from the central place name register (Sentralt stadnamnregister, Kartverket,
CC BY 4.0: one object, its names by language) and, for municipalities, from eval/reference/no/municipality_names.tsv
(the parts of the official names, Statistics Norway KLASS 131, and Wikidata, CC0). Historic, private and foreign
names are left out; the word for "municipality" after a Sami or Kven name ("suohkan", "gielda", "tjïelte") is dropped.

    python3 prep/no_place_names.py [--register data/no_matrikkel/20261223/stedsnavn] [--check]

Output: `municipality|place \\t municipality number \\t Norwegian name (empty for a municipality) \\t other name \\t language`.
"""
import argparse
import re
import zipfile
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
REGISTER = CODE / "data/no_matrikkel/20261223/stedsnavn"
MUNICIPALITIES = CODE / "eval/reference/no/municipality_names.tsv"
OUTPUT = CODE / "eval/reference/no/place_names.tsv"
LANGUAGES = {"nordsamisk": "se", "lulesamisk": "smj", "sørsamisk": "sma", "skoltesamisk": "sms", "kvensk": "fkv"}
SETTLEMENTS = frozenset({"by", "tettsted", "tettbebyggelse", "bygdelagBygd", "grend", "poststed", "boligfelt"})
SPELLINGS = frozenset({"godkjent", "vedtatt", "vedtattNavneledd", "uvurdert", "foreslått"})
MUNICIPALITY_WORDS = frozenset({"suohkan", "gielda", "tjïelte", "kunta", "komuuni"})
FIELD = re.compile(r"<app:([^ >]+)>([^<]*)</app:")


def without_word(name: str) -> str:
    """"Romssa suohkan" -> "Romssa"."""
    head, _, last = name.rpartition(" ")
    return head if head and last.lower() in MUNICIPALITY_WORDS else name


def objects(lines):
    """(type, municipality numbers, [(name, language, status of the name, status of the spelling)]) per register object."""
    record = current = None
    for line in lines:
        text = line.strip()
        if text.startswith("<app:Sted "):
            record, current = {"names": [], "numbers": [], "type": ""}, {}
        elif record is None:
            continue
        elif text.startswith("<app:Stedsnavn>"):
            current = {}
        elif text.startswith("</app:Skrivemåte>"):
            record["names"].append(tuple(current.get(k, "") for k in ("komplettskrivemåte", "språk", "navnestatus",
                                                                      "skrivemåtestatus")))
        elif text.startswith("</app:Sted>"):
            yield record["type"], record["numbers"], record["names"]
            record = None
        elif m := FIELD.match(text):
            field, value = m[1], " ".join(m[2].replace("&amp;", "&").split())
            if field == "kommunenummer":
                record["numbers"].append(value)
            elif field == "navneobjekttype":
                record["type"] = value
            elif field in ("komplettskrivemåte", "språk", "navnestatus", "skrivemåtestatus"):
                current[field] = value


def rows(lines, municipalities) -> list[tuple[str, ...]]:
    out = {("municipality", number, "", without_word(name), language) for number, name, language in municipalities}
    for kind, numbers, names in objects(lines):
        if kind != "kommune" and kind not in SETTLEMENTS:
            continue
        good = [(n, lang) for n, lang, use, spelling in names if n and use != "historisk" and spelling in SPELLINGS]
        other = [(n, LANGUAGES[lang]) for n, lang in good if lang in LANGUAGES]
        for number in numbers:
            if kind == "kommune":
                out |= {("municipality", number, "", without_word(n), lang) for n, lang in other}
            else:
                out |= {("place", number, own, n, lang) for own, language in good if language == "norsk" for n, lang in other}
    return sorted(out)


def read_municipalities(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()[1:]
    return [tuple(line.split("\t")[:3]) for line in lines]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--register", type=Path, default=REGISTER)
    ap.add_argument("--output", type=Path, default=OUTPUT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    [archive] = sorted(args.register.glob("*.zip"))
    with zipfile.ZipFile(archive) as z, z.open(z.namelist()[0]) as gml:
        body = "".join("\t".join(r) + "\n" for r in
                       rows((line.decode("utf-8") for line in gml), read_municipalities(MUNICIPALITIES)))
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != body:
            print(f"stale or missing: {args.output}")
            return 1
        print(f"NO place names current: {body.count(chr(10))} names")
        return 0
    args.output.write_text(body, encoding="utf-8")
    print(f"NO place names written: {body.count(chr(10))} names")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
