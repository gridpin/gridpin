"""offline-address-check against the Monaco smoke sheet: the verdict is the engine's `exists`, except that a house found
from a line that names no town or postcode is never a `yes`."""
import csv
import io
from pathlib import Path

import pytest

gridpin = pytest.importorskip("gridpin")
import offline_address_check as oac  # noqa: E402

SHEET = Path(__file__).resolve().parents[3] / "data" / "mc.bin"


@pytest.fixture(scope="module")
def checker():
    if not SHEET.is_file():
        pytest.skip("the Monaco smoke sheet is built by `make mc`")
    return oac.Checker(SHEET)


def test_a_house_in_the_named_town_is_yes_with_the_spelling_of_the_file(checker):
    row = checker.check("2 avenue de la costa, monaco")
    assert (row["exists"], row["reason"]) == ("yes", "house_found")
    assert (row["street"], row["housenumber"], row["place"]) == ("Avenue de la Costa", "2", "Monaco")
    assert row["lat"] and row["lon"]


def test_the_postcode_names_the_place_too(checker):
    assert checker.check("Avenue de la Costa 2, 98000")["exists"] == "yes"


def test_a_house_from_a_line_without_a_town_is_maybe_no_place(checker):
    # the engine alone says yes here; the same street and number may be in another town
    assert gridpin.Geocoder(str(SHEET)).exists("2 Avenue de la Costa")["exists"] == "yes"
    row = checker.check("2 Avenue de la Costa")
    assert (row["exists"], row["reason"]) == ("maybe", "no_place")
    assert row["housenumber"] == "2"


def test_a_number_the_street_does_not_have_is_no(checker):
    row = checker.check("Avenue de la Costa 9999, Monaco")
    assert (row["exists"], row["reason"]) == ("no", "number_not_on_street")
    assert row["street"] == "Avenue de la Costa"  # the street is there, the nearest house is not offered as the answer
    assert row["housenumber"] != "9999"


def test_an_invented_street_is_no_and_names_nothing(checker):
    row = checker.check("Rue Quorvalix 3, Monaco")
    assert (row["exists"], row["reason"]) == ("no", "empty")
    assert row["street"] == row["lat"] == ""


def test_a_town_the_file_does_not_know_is_not_yes(checker):
    row = checker.check("2 Avenue de la Costa, Paris")
    assert (row["exists"], row["reason"]) == ("maybe", "town_not_on_sheet")


@pytest.mark.parametrize("line", ["", "   "])
def test_an_empty_line_is_no(checker, line):
    assert (checker.check(line)["exists"], checker.check(line)["reason"]) == ("no", "empty")


def test_names_place_does_not_take_a_word_of_the_street_for_the_town():
    hit = {"street": "Avenue de Paris", "commune": "Paris", "flags": ["street_exact"]}
    assert not oac.names_place("12 Avenue de Paris", hit)
    assert oac.names_place("12 Avenue de Paris, Paris", hit)
    assert oac.names_place("12 Avenue de Paris", dict(hit, flags=["street_exact", "pc_exact"]))
    assert not oac.names_place("12 Avenue de Paris", None)


def test_names_place_reads_a_part_of_the_town_name_without_accents():
    hit = {"street": "Rue de Rivoli", "commune": "Paris 4e Arrondissement", "flags": []}
    assert oac.names_place("8 rue de Rivoli, PARIS", hit)
    hit = {"street": "Hauptstraße", "commune": "Köln", "flags": []}
    assert oac.names_place("Hauptstraße 1, Koln", hit)


def test_every_reason_is_described():
    reasons = {"house_found", "postcode_differs", "number_interpolated", "no_number", "town_not_on_sheet",
               "weak_answer", "no_place", "street_corrected", "street_unknown", "number_not_on_street", "wrong_city", "empty"}
    assert set(oac.REASONS) == reasons


def test_the_cli_answers_one_line_with_its_exit_code(capsys):
    if not SHEET.is_file():
        pytest.skip("no smoke sheet")
    assert oac.main(["2 Avenue de la Costa, Monaco", "--country", str(SHEET)]) == 0
    assert capsys.readouterr().out.startswith("yes\thouse_found\t2 Avenue de la Costa, 98000 Monaco")
    assert oac.main(["Rue Quorvalix 3, Monaco", "--country", str(SHEET)]) == 1


def test_the_cli_checks_a_csv_column(tmp_path):
    if not SHEET.is_file():
        pytest.skip("no smoke sheet")
    src = tmp_path / "in.csv"
    src.write_text("id,addr\n1,\"2 Avenue de la Costa, Monaco\"\n2,2 Avenue de la Costa\n3,\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    assert oac.main(["--file", str(src), "--column", "addr", "--country", str(SHEET), "--out", str(out)]) == 0
    rows = list(csv.DictReader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert [(r["exists"], r["reason"]) for r in rows] == [("yes", "house_found"), ("maybe", "no_place"), ("no", "empty")]


def test_a_missing_country_file_without_download_says_what_to_do(monkeypatch):
    class Sheet:
        name, code, size, url, downloaded = "Poland", "pl", 106_000_000, "https://dl.gridpin.dev/x/pl.bin", False

    monkeypatch.setattr(gridpin.sheets, "resolve", lambda c: Sheet)
    monkeypatch.setattr(gridpin.sheets, "fetch", lambda c: pytest.fail("must not download"))
    with pytest.raises(FileNotFoundError, match=r"106 MB.*--download pl"):
        oac.Checker("pl", download=False)


def test_a_download_names_its_size_first(monkeypatch, capsys):
    class Sheet:
        name, code, size, url, downloaded = "Poland", "pl", 106_000_000, "https://dl.gridpin.dev/x/pl.bin", False

    monkeypatch.setattr(gridpin.sheets, "resolve", lambda c: Sheet)
    monkeypatch.setattr(gridpin.sheets, "fetch", lambda c: SHEET)
    if not SHEET.is_file():
        pytest.skip("no smoke sheet")
    oac.Checker("pl")
    assert "106 MB" in capsys.readouterr().err


def test_a_path_that_is_not_there_is_an_error():
    with pytest.raises(FileNotFoundError):
        oac.Checker("/nowhere/xx.bin")


def test_a_street_the_engine_corrected_is_maybe_with_the_spelling_of_the_file(checker):
    # the engine alone says yes: "Avenue" alone is read as Avenue des Spélugues
    assert gridpin.Geocoder(str(SHEET)).exists("Avenue 3, Monaco")["exists"] == "yes"
    row = checker.check("Avenue 3, Monaco")
    assert (row["exists"], row["reason"]) == ("maybe", "street_corrected")
    assert row["street"] == "Avenue des Spélugues"


def test_an_unknown_street_offers_no_place_of_the_town(checker):
    row = checker.check("Monaco")  # the engine answers the town; the check names no street and no point
    assert (row["exists"], row["reason"]) == ("no", "street_unknown")
    assert row["place"] == row["lat"] == ""


def test_a_csv_without_the_column_is_an_error_naming_the_columns(tmp_path):
    if not SHEET.is_file():
        pytest.skip("no smoke sheet")
    src = tmp_path / "in.csv"
    src.write_text("id,addr\n1,x\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="columns: id, addr"):
        oac.main(["--file", str(src), "--column", "address", "--country", str(SHEET)])


def test_a_blank_line_is_not_sent_to_the_engine(checker, monkeypatch):
    monkeypatch.setattr(checker, "_g", None)  # any call to the engine would fail
    assert checker.check("   ")["reason"] == "empty"
