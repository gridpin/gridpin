#!/usr/bin/env python3
"""Generate the Spanish rule pack without duplicating maintained common rules."""
import argparse
import json
import re
from pathlib import Path


CODE = Path(__file__).resolve().parent.parent
FAMILIES = frozenset("""
abbrev2 affix_extra capitals city_alias commune_alias countries_mid countries_tail
fr_ord_cities noise noise_after place_junk place_prefix place_type_strip
region_markers street_types_cyr street_types_extra street_types_latin
""".split())
TYPE_FAMILIES = {"street_types_latin", "street_types_extra"}
MARKER = b"# Generated Spanish additions from es_overlay.json.\n"


def expected_pack(common: Path, overlay: Path, marker: bytes = MARKER) -> dict[str, bytes]:
    """Keep every common byte, including comments and column delimiters."""
    names = {p.stem for p in common.glob("*.tsv")}
    if names != FAMILIES:
        raise ValueError(f"common rule families differ: {sorted(names ^ FAMILIES)}")
    additions = json.loads(overlay.read_text(encoding="utf-8"))
    if not isinstance(additions, dict) or set(additions) - (TYPE_FAMILIES | {"city_tail", "abbrev2", "countries_tail"}):
        raise ValueError("overlay contains an unsupported rule family")
    pack = {}
    for name in sorted(FAMILIES):
        rows = additions.get(name, [])
        if name == "abbrev2":
            if not isinstance(rows, list) or any(
                not isinstance(row, str) or len(row.split("\t")) != 3
                or row.split("\t")[0] not in {"street", "recipient"}
                or (row.split("\t")[0] == "recipient" and row.split("\t")[2] != "1")
                or any(not value or value != value.strip() or "\n" in value or "\r" in value
                       for value in row.split("\t")[1:])
                for row in rows
            ):
                raise ValueError("abbrev2: expected street/key/value rows")
        elif not isinstance(rows, list) or any(
            not isinstance(row, str) or not row or row != row.strip()
            or any(c.isspace() for c in row) or row.startswith("#")
            for row in rows
        ):
            raise ValueError(f"{name}: expected single-column type rows")
        if len(rows) != len(set(rows)):
            raise ValueError(f"{name}: duplicate additions")
        raw = (common / f"{name}.tsv").read_bytes()
        if rows:
            separator = b"" if not raw or raw.endswith(b"\n") else b"\n"
            raw += separator + marker + ("\n".join(rows) + "\n").encode("utf-8")
        pack[f"{name}.tsv"] = raw
    if "city_tail" in additions:
        config = additions["city_tail"]
        required = {"enabled", "regions", "forms", "postal_digits", "postal_split"}
        optional = {"street_titles", "street_title_aliases", "postal_extension", "street_type_last", "region_names",
                    "junk_tail", "homonym_prominence", "postal_glue", "type_before_numeral", "number_slash_flat", "plot_segments", "flat_marks", "ordinal_suffixes", "title_retry", "type_lead", "postbox_words", "region_words", "region_markers", "postcode_town", "number_fraction",
    "homonym_doubt", "type_family", "house_glued_to_street", "name_number_last", "postal_zero_bare", "floor_after_number", "code_leads_place", "lettered_house_anchor", "unit_code_letters", "postal_country_prefix", "code_alone_place", "plot_number_whole", "words_after_house", "unfolded_hyphen", "house_group_middle", "joined_type_unhoused", "joined_type_compound", "unfolded_as_written", "next_door_number_last", "fuzzy_long_word_two", "postal_pattern", "quadrant_suffixes", "direction_trailing", "city_first", "unit_hyphen", "number_first_types", "glue_road_numbers", "type_first_siblings", "fuzzy_short_forms", "saint_communes", "interp_max_gap", "interp_max_km", "bare_street_types", "postal_pad_zero", "number_mark", "postal_prefix", "commaless_restore", "postal_near_digits", "postal_street_suffix", "no_number_marks", "unit_slash", "postal_street_typo", "house_spans", "commune_short_words", "silence_to_place", "postal_ignore", "silence_place_segments", "next_place_km", "near_next_door_km", "town_house_km", "postal_pair_off", "fuzzy_next_door_km", "glued_street_words", "typo_street_house", "commaless_type_comma", "fuzzy_long_forms", "placeless_retry_km", "type_run_last", "place_first_retry", "postal_place_first_retry", "postal_comma_retry", "town_part_drop", "street_postal_retry", "postal_alone_glue", "postal_loose_glue", "silence_to_code", "near_to_code", "numberless_street", "written_town_holds", "lone_code_zone", "country_segments", "postal_prefix_first", "postal_hyphen_guard", "postal_hyphen_house_guard", "postal_code_first", "floor_words", "ordinal_comma", "street_postal_silent", "postal_region_digits", "lead_segment_retry", "particle_words", "postal_roster", "poi_named_place", "town_number_city", "slash_second_retry", "street_short_first", "number_last_retry", "fused_type_suffixes", "slashed_unit", "definite_types", "street_directions", "town_typo_retry", "postal_place_first_commaless", "postal_after_house", "place_own_name", "town_drop_retry", "village_segment_retry", "house_glued_to_code", "postal_letter_prefix", "bracket_after_town", "number_words", "landmark_words", "eszett_ss", "eszett_shown", "unit_after_slash", "city_district_code", "before_town_words", "foreign_codes", "type_mistaken", "code_first_town_last", "type_apart_over_elsewhere", "town_street_gives_way", "squeezed_street", "tidy_marks", "umlaut_twins", "two_streets", "short_type_not", "other_name_doubt", "namesake_far", "ending_mistaken", "initial_for_name", "street_without_number", "code_town_point", "no_number_words", "lone_code_town", "written_town_first", "fused_types_first", "postal_place_first_near", "office_number", "region_after_town", "region_word", "code_confirms", "named_town_only", "particles_unwritten", "joined_types", "house_entrances", "stair_flat", "glued_house_number", "known_house_score", "parted_street_word", "silent_code_town", "far_namesakes", "short_words_whole"}
        if not isinstance(config, dict) or not required <= set(config) or set(config) - required - optional:
            raise ValueError("city_tail: expected complete tail grammar")
        # postal_pad_zero: "1" restores the leading zero of a postal code written one digit short (query.rs
        # pad_short_postal, Mexico City "6060" -> "06060").
        if "postal_pad_zero" in config and str(config["postal_pad_zero"]) != "1":
            raise ValueError("city_tail: postal_pad_zero must be \"1\" when present")
        # silence_place_segments: "1" lets silence_to_place try each tail segment as the place (query.rs
        # place_segment_points, New Zealand).
        if "silence_place_segments" in config and str(config["silence_place_segments"]) != "1":
            raise ValueError("city_tail: silence_place_segments must be \"1\" when present")
        # near_next_door_km: an answer near a neighbour on the street written gives way to the very house on
        # that street within so many km (0.1-50) of it (query.rs very_house_next_door, New Zealand).
        if "near_next_door_km" in config and not (
                re.fullmatch(r"(0|[1-9][0-9]?)(\.[0-9])?", str(config["near_next_door_km"]))
                and 0.1 <= float(config["near_next_door_km"]) <= 50):
            raise ValueError("city_tail: near_next_door_km must be 0.1-50 km, one decimal at most, when present")
        # fuzzy_next_door_km: an answer on a street read a letter off gives way to the very house on the street
        # written within so many km (0.1-50) (query.rs very_house_next_door, New Zealand).
        if "fuzzy_next_door_km" in config and not (
                re.fullmatch(r"(0|[1-9][0-9]?)(\.[0-9])?", str(config["fuzzy_next_door_km"]))
                and 0.1 <= float(config["fuzzy_next_door_km"]) <= 50):
            raise ValueError("city_tail: fuzzy_next_door_km must be 0.1-50 km, one decimal at most, when present")
        # postal_pair_off: "1" reads "2703 Te Anga Road" as a house and a word, not the Dutch postcode pair
        # "1012 NZ" (query.rs postal_pair_off, New Zealand).
        # glued_street_words: "1" reads "Camphill Road" as "Camp Hill Road" and back (query.rs glued_word_variants);
        # "fused" also joins the last word, where the type is written into the name ("Stations plein" -> "Stationsplein").
        # typo_street_house: "1" keeps the house number on a street the fuzzy reading fixed (query.rs typo_street_house).
        # commaless_type_comma: "1" puts the commas back after the street type of a comma-less query (query.rs).
        # fuzzy_long_forms: "1" retries a fuzzy lookup with short street types spelled out (query.rs fuzzy_long_rest).
        # placeless_retry_km: a house found without the place named stands within these km of it (query.rs placeless_retry).
        if "placeless_retry_km" in config and not (
                re.fullmatch(r"[1-9][0-9]?", str(config["placeless_retry_km"]))
                and 1 <= int(config["placeless_retry_km"]) <= 50):
            raise ValueError("city_tail: placeless_retry_km must be a whole 1-50 km when present")
        # type_run_last: "1" reads "270 Bay View Road" to its last type word in a row (query.rs address_and_tail).
        # place_first_retry: "1" asks "Wairoa, 12 Okare Road" again with the town last (query.rs place_first_retry).
        # street_short_first: "1" reads a street's first word at the other form of commune_short_words (query.rs).
        # number_last_retry: "1" asks "Wharepapa Road 14, Te Awamutu" again with the number first (query.rs).
        if "number_last_retry" in config and config["number_last_retry"] != "1":
            raise ValueError("city_tail: number_last_retry must be \"1\" when present")
        if "street_short_first" in config and config["street_short_first"] != "1":
            raise ValueError("city_tail: street_short_first must be \"1\" when present")
        if "place_first_retry" in config and config["place_first_retry"] != "1":
            raise ValueError("city_tail: place_first_retry must be \"1\" when present")
        # postal_place_first_retry: "1" asks "686 04 Kunovice, Obchodní 1835" again with the place last (query.rs).
        if "postal_place_first_retry" in config and config["postal_place_first_retry"] != "1":
            raise ValueError("city_tail: postal_place_first_retry must be \"1\" when present")
        # postal_comma_retry: "1" asks "Tyršova 319/28 790 01 Jeseník" again with a comma before the code (query.rs).
        if "postal_comma_retry" in config and config["postal_comma_retry"] != "1":
            raise ValueError("city_tail: postal_comma_retry must be \"1\" when present")
        # town_part_drop: "1" drops "- Staré Město" of "11000 Praha 1 - Staré Město" when Praha is a commune (query.rs).
        if "town_part_drop" in config and config["town_part_drop"] != "1":
            raise ValueError("city_tail: town_part_drop must be \"1\" when present")
        # street_postal_retry: "1" asks "Na Podole, 266 01 Beroun" again without the code (query.rs).
        if "street_postal_retry" in config and config["street_postal_retry"] != "1":
            raise ValueError("city_tail: street_postal_retry must be \"1\" when present")
        # postal_alone_glue: "1" glues "339 01" standing alone in a segment ("Domažlická 909, 339 01") (query.rs).
        if "postal_alone_glue" in config and config["postal_alone_glue"] != "1":
            raise ValueError("city_tail: postal_alone_glue must be \"1\" when present")
        # near_to_code: "1" answers the point of the full code written instead of a house next door far from it (query.rs).
        if "near_to_code" in config and config["near_to_code"] != "1":
            raise ValueError("city_tail: near_to_code must be \"1\" when present")
        # written_town_holds: "1" keeps an answer near the town of the last comma segment, else the town answers (query.rs).
        if "written_town_holds" in config and config["written_town_holds"] != "1":
            raise ValueError("city_tail: written_town_holds must be \"1\" when present")
        # lone_code_zone: "1" answers a line that is only a code the sheet does not keep by the commune of its zone (query.rs).
        if "lone_code_zone" in config and config["lone_code_zone"] != "1":
            raise ValueError("city_tail: lone_code_zone must be \"1\" when present")
        # silence_to_code: "1" answers a silent line by the point of its full code when the code's streets lie close (query.rs).
        if "silence_to_code" in config and config["silence_to_code"] != "1":
            raise ValueError("city_tail: silence_to_code must be \"1\" when present")
        # postal_loose_glue: "1" reads "2700 160" and "4570 - 203" anywhere in a segment as the code (query.rs).
        if "postal_loose_glue" in config and config["postal_loose_glue"] != "1":
            raise ValueError("city_tail: postal_loose_glue must be \"1\" when present")
        # country_segments: whole closing segments that name the country, ";"-separated ("ceska republika;cesko");
        # a single word of them may end a place name, so they are not countries_tail words (query.rs).
        if "country_segments" in config and not all(n.strip() for n in config["country_segments"].split(";")):
            raise ValueError("city_tail: country_segments must be non-empty names separated by \";\"")
        # postal_prefix_first: "1" drops the postal_prefix word ("PSČ 405 02") before the code is glued (query.rs).
        if "postal_prefix_first" in config and (config["postal_prefix_first"] != "1" or "postal_prefix" not in config):
            raise ValueError("city_tail: postal_prefix_first must be \"1\" and needs postal_prefix")
        # postal_hyphen_guard: "1" drops the hyphen retry's house numbered with a code's first group ("739-94") (query.rs).
        if "postal_hyphen_guard" in config and config["postal_hyphen_guard"] != "1":
            raise ValueError("city_tail: postal_hyphen_guard must be \"1\" when present")
        # postal_hyphen_house_guard: "1" drops the hyphen retry's house of any kind when the line writes no number but its
        # code: the first group was its only house number (query.rs house_from_code_only; Portugal).
        if "postal_hyphen_house_guard" in config and config["postal_hyphen_house_guard"] != "1":
            raise ValueError("city_tail: postal_hyphen_house_guard must be \"1\" when present")
        # postal_code_first: "1" puts first a candidate under the whole postcode written when the first answer is under
        # another code (query.rs written_code_first; Portugal, where the seven-digit code names a street).
        if "postal_code_first" in config and config["postal_code_first"] != "1":
            raise ValueError("city_tail: postal_code_first must be \"1\" when present")
        # floor_words: floor and side words dropped after the house number ("1º andar", "r/c esq") (query.rs
        # drop_floor_words; Portugal).
        if "floor_words" in config and (not isinstance(config["floor_words"], str) or not config["floor_words"].split()):
            raise ValueError("city_tail: floor_words must list words")
        # ordinal_comma: "1" reads a comma between a letter and an ordinal mark as a dot ("n,º 845") (query.rs
        # fold_ordinal_comma; Portugal).
        if "ordinal_comma" in config and config["ordinal_comma"] != "1":
            raise ValueError("city_tail: ordinal_comma must be \"1\" when present")
        # street_postal_silent: "1" asks street_postal_retry also after silence, not only after a house next door
        # (query.rs street_postal_after_silence; Portugal). Needs street_postal_retry.
        # postal_region_digits: n > 0 drops a first answer in another postal region than the code written, outside the
        # commune named (query.rs written_region_differs; Portugal). Needs postal_digits.
        if "postal_region_digits" in config and (not config["postal_region_digits"].isdigit() or int(config["postal_region_digits"]) == 0 or "postal_digits" not in config):
            raise ValueError("city_tail: postal_region_digits must be a positive number and needs postal_digits")
        # lead_segment_retry: "1" asks a line again from its first later segment that opens with a street type
        # (query.rs lead_segment_retry; Portugal).
        if "lead_segment_retry" in config and config["lead_segment_retry"] != "1":
            raise ValueError("city_tail: lead_segment_retry must be \"1\" when present")
        # particles_unwritten: the words of a street name a line may leave out ("Rue Lac 10"; query.rs, Switzerland).
        if "particles_unwritten" in config and not config["particles_unwritten"].split():
            raise ValueError("city_tail: particles_unwritten must list words")
        # particle_words: the words a silent line is asked again without (query.rs particle_retry; Portugal).
        if "particle_words" in config and not config["particle_words"].split():
            raise ValueError("city_tail: particle_words must list words")
        # postal_roster: "1" builds the roster postcode -> streets at open and answers a line from the streets under
        # its code (query.rs written_code_street; Portugal). Needs postal_digits.
        if "postal_roster" in config and (config["postal_roster"] != "1" or "postal_digits" not in config):
            raise ValueError("city_tail: postal_roster must be \"1\" and needs postal_digits")
        # eszett_ss: "1" reads "ß" as "ss"; eszett_shown: "1" compares the street an answer shows with the line in "ss"; lone_code_town: "1" gives a line that ends with a code alone the town with most
        # houses under it; written_town_first: "1" keeps the exact street of the written town whatever code stands beside
        # it (query.rs; Switzerland). The last two read or correct the answers of the postal_roster.
        # joined_types: the street types a line may write apart from the name ("Zürcher Strasse"; query.rs, Switzerland).
        if "joined_types" in config and not all(
            re.fullmatch(r"[a-z]+=[a-z]+", pair) for pair in config["joined_types"].split() or [""]
        ):
            raise ValueError("city_tail: joined_types must list written=full pairs")
        # type_family: the forms of one street type, asked in turn while the written one is not a street of the place
        # ("gate,gata,gaten=gt vei,veien,veg,vegen=vn"; after "=" the short forms read without a dot; query.rs, Norway).
        if "type_family" in config and not all(
            re.fullmatch(r"[^\W\d_]+(,[^\W\d_]+)+(=[^\W\d_]+(,[^\W\d_]+)*)?", family)
            for family in config["type_family"].split() or [""]
        ):
            raise ValueError("city_tail: type_family must list families of forms: form,form[=short,short]")
        # fused_types_first: the pairs written in full before the street is looked for ("str.=strasse"); postal_place_first_near:
        # "1" keeps the written street of a line that opens with its place when the house is not on it. Needs the retry.
        # other_name_doubt: the street types a name may be fused with; then the words that say nothing of the name (query.rs)
        if "other_name_doubt" in config and not re.fullmatch(r"[^\W\d_A-Z]{3,}(?: [^\W\d_A-Z]{3,})*(?:;(?: [^\W\d_A-Z]+)+)?", config["other_name_doubt"]):
            raise ValueError("city_tail: other_name_doubt must be lower-case types of three letters or more, then ';' and other words")
        # slashed_unit: the least number of parts behind the house number that are a stair, a floor and a door (query.rs)
        if config.get("slashed_unit", "1") not in ("1", "2"):
            raise ValueError("city_tail: slashed_unit must be 1 or 2")
        if "fused_types_first" in config and not all(
            re.fullmatch(r"[^\s=_]+=[^\s=_]+", pair) for pair in config["fused_types_first"].split() or [""]
        ):
            raise ValueError("city_tail: fused_types_first must list short=full pairs")
        if "postal_place_first_near" in config and "postal_place_first_retry" not in config:
            raise ValueError("city_tail: postal_place_first_near needs postal_place_first_retry")
        # region_word: the word that makes a region of a name a town bears too ("Bern, Bern" -> "Bern, kanton Bern");
        # house_entrances: "1" shows the digits behind a number as its entrance ("1.4", not the span "1-4");
        # named_town_only: "1" makes a house outside the town the line names a guess; code_confirms: "1" lets the written
        # code confirm the exact house of a line without its postal place (query.rs).
        if "region_word" in config and not re.fullmatch(r"[^\s\d]+", config["region_word"]):
            raise ValueError("city_tail: region_word must be one word")
        # office_number: "1" drops the number of the post office behind a town; region_after_town: "1" parts the region code
        # from the town before it (query.rs; Switzerland).
        # city_district_code: the city, what stands before and after the two digits of a district in its codes, the last district
        # ("wien 1 0 23"); code_first_town_last: "1" reads "3512 Melker Straße 24, Mautern" with the code before the town;
        # type_apart_over_elsewhere: "1" prefers "Welser Straße" of the named place to "Welserstraße" of another;
        # town_street_gives_way: "1" lets the house of a street named like the town give way to the village written (query.rs; Austria)
        if "city_district_code" in config and not re.fullmatch(r"[^\W\d_]+ \d \d \d{1,2}", config["city_district_code"]):
            raise ValueError("city_tail: city_district_code must be the city, a digit, a digit and the last district")
        # unit_after_slash: the words of a stair, a floor or a door after the house number; "!" stands without a number (query.rs; Austria)
        if "unit_after_slash" in config and not re.fullmatch(r"[^\W\d_]{2,}!?(?: [^\W\d_]{2,}!?)*", config["unit_after_slash"]):
            raise ValueError("city_tail: unit_after_slash must be words divided by one space")
        # two_streets: the words of a corner ("Seeweg 5 Ecke Hauptstraße"; query.rs one_of_two_streets; Austria)
        if "two_streets" in config and not re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+)*", config["two_streets"]):
            raise ValueError("city_tail: two_streets must be words divided by one space")
        # short_type_not: endings that look like a short form of fused_types_first and are none ("Ing.", "Kirchenweg."; Austria)
        if "short_type_not" in config and (not re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+)*", config["short_type_not"]) or "fused_types_first" not in config):
            raise ValueError("city_tail: short_type_not must be words divided by one space and needs fused_types_first")
        # postal_place_first_commaless: "1" — a town of up to four words; a number — of up to that many (query.rs part_place_first)
        if not re.fullmatch(r"[1-9]", config.get("postal_place_first_commaless", "1")):
            raise ValueError("city_tail: postal_place_first_commaless must be one digit when present")
        # no_number_words: what is written for a missing house number, divided by ";" ("o.nr.;s/n"; query.rs tidy_marks; Austria)
        if "no_number_words" in config and ("tidy_marks" not in config or not all(re.fullmatch(r"[^\s;][^;]*[^\s;]", w) and w == w.lower() for w in config["no_number_words"].split(";"))):
            raise ValueError("city_tail: no_number_words must be lower-case words divided by ';' and needs tidy_marks")
        # ending_mistaken: the street types before which an "er" is left out or put in (query.rs; Austria)
        if "ending_mistaken" in config and not re.fullmatch(r"[a-z]{3,}(?: [a-z]{3,})*", config["ending_mistaken"]):
            raise ValueError("city_tail: ending_mistaken must be street types divided by one space")
        # namesake_far: km between a town and its namesake under the code written (query.rs; Austria)
        if "namesake_far" in config and not re.fullmatch(r"[1-9]\d{0,2}", config["namesake_far"]):
            raise ValueError("city_tail: namesake_far must be whole km")
        for key in ("eszett_ss", "initial_for_name", "eszett_shown", "street_without_number", "code_town_point", "code_first_town_last", "type_apart_over_elsewhere", "town_street_gives_way", "squeezed_street", "tidy_marks", "umlaut_twins", "lone_code_town", "written_town_first", "postal_place_first_near", "office_number", "region_after_town",
                    "code_confirms", "named_town_only", "house_entrances"):
            if key in config and config[key] != "1":
                raise ValueError(f'city_tail: {key} must be "1" when present')
        # "street": an answer in a place stands only on the street written (query.rs town_typo_retry; Austria)
        if config.get("town_typo_retry", "1") not in ("1", "street"):
            raise ValueError('city_tail: town_typo_retry must be "1" or "street" when present')
        for key in ("lone_code_town", "written_town_first"):
            if key in config and "postal_roster" not in config:
                raise ValueError(f"city_tail: {key} needs postal_roster")
        # poi_named_place: "1" — the place layer answers only a line that names the place, never over a found street,
        # and near the streets of the code the line writes (§560); the code check reads the postal_roster
        if "poi_named_place" in config and (config["poi_named_place"] != "1" or "postal_roster" not in config):
            raise ValueError("city_tail: poi_named_place must be \"1\" and needs postal_roster")
        if "street_postal_silent" in config and (config["street_postal_silent"] != "1" or config.get("street_postal_retry") != "1"):
            raise ValueError("city_tail: street_postal_silent must be \"1\" and needs street_postal_retry")
        # town_number_city: "1" answers "Praha 1" (a town and a district number) as the town (query.rs).
        if "town_number_city" in config and config["town_number_city"] != "1":
            raise ValueError("city_tail: town_number_city must be \"1\" when present")
        # slash_second_retry: "1" asks "1224/2" again by its number on the street ("2") (query.rs).
        if "slash_second_retry" in config and config["slash_second_retry"] != "1":
            raise ValueError("city_tail: slash_second_retry must be \"1\" when present")
        if "type_run_last" in config and config["type_run_last"] != "1":
            raise ValueError("city_tail: type_run_last must be \"1\" when present")
        if "fuzzy_long_forms" in config and config["fuzzy_long_forms"] != "1":
            raise ValueError("city_tail: fuzzy_long_forms must be \"1\" when present")
        if "commaless_type_comma" in config and config["commaless_type_comma"] != "1":
            raise ValueError("city_tail: commaless_type_comma must be \"1\" when present")
        if "typo_street_house" in config and config["typo_street_house"] != "1":
            raise ValueError("city_tail: typo_street_house must be \"1\" when present")
        if "glued_street_words" in config and config["glued_street_words"] not in ("1", "fused"):
            raise ValueError("city_tail: glued_street_words must be \"1\" or \"fused\" when present")
        if "postal_after_house" in config and config["postal_after_house"] != "1":
            raise ValueError("city_tail: postal_after_house must be \"1\" when present")
        # place_own_name: "1" — the commune of the place's own name answers it; "near" — only when it lies near the largest
        # place of that name (query.rs, resolve_place).
        # "group" — a name only its postal districts share ("København") is their common centre (Denmark).
        if "place_own_name" in config and config["place_own_name"] not in ("1", "near", "group"):
            raise ValueError("city_tail: place_own_name must be \"1\", \"near\" or \"group\" when present")
        # "near" — asked also after the house next door (query.rs town_drop_after_near, Denmark).
        if "town_drop_retry" in config and config["town_drop_retry"] not in ("1", "near"):
            raise ValueError("city_tail: town_drop_retry must be \"1\" or \"near\" when present")
        # village_segment_retry: "1" — a line that names a village between the address and the postal code is asked again
        # without it (query.rs village_segment_retry, Denmark).
        # house_glued_to_code: "1" — a house number run into the postal code ("264000 Roskilde") is parted (query.rs
        # house_glued_to_code_retry, Denmark).
        for key in ("village_segment_retry", "house_glued_to_code"):
            if key in config and config[key] != "1":
                raise ValueError(f"city_tail: {key} must be \"1\" when present")
        if "postal_pair_off" in config and config["postal_pair_off"] != "1":
            raise ValueError("city_tail: postal_pair_off must be \"1\" when present")
        # town_house_km: a rural address answered by its postal town alone takes the one house of that number on
        # the street written within so many km (1-150) of the town (query.rs house_near_postal_town, New Zealand).
        if "town_house_km" in config and not (str(config["town_house_km"]).isdigit()
                                              and 1 <= int(config["town_house_km"]) <= 150):
            raise ValueError("city_tail: town_house_km must be a whole number 1-150 when present")
        # next_place_km: the radius in km (1-50) around a named place within which silence_to_place takes the
        # very house written (query.rs next_place_radius_km, New Zealand).
        if "next_place_km" in config and not (str(config["next_place_km"]).isdigit()
                                              and 1 <= int(config["next_place_km"]) <= 50):
            raise ValueError("city_tail: next_place_km must be a whole number 1-50 when present")
        # postal_ignore: "1" drops a postal code that closes a segment on a sheet that keeps none (query.rs
        # drop_unkept_postal, New Zealand).
        if "postal_ignore" in config and str(config["postal_ignore"]) != "1":
            raise ValueError("city_tail: postal_ignore must be \"1\" when present")
        # commaless_restore: "1" gives a query written without commas and ending with a postal code its
        # commas back (query.rs restore_commas, Mexico).
        if "commaless_restore" in config and str(config["commaless_restore"]) != "1":
            raise ValueError("city_tail: commaless_restore must be \"1\" when present")
        # postal_near_digits: how many leading digits of the code written a street's postcode must share when a
        # cityless query read nothing inside the code itself (query.rs bare_street_near_code, Mexico).
        if "postal_near_digits" in config and str(config["postal_near_digits"]) not in {"2", "3", "4"}:
            raise ValueError("city_tail: postal_near_digits must be 2, 3 or 4 when present")
        # postal_street_suffix: "1" lets a query that read nothing take the house of the one street inside the
        # postal code whose name ends with the words written (query.rs postal_street_suffix, Mexico).
        if "postal_street_suffix" in config and str(config["postal_street_suffix"]) != "1":
            raise ValueError("city_tail: postal_street_suffix must be \"1\" when present")
        # no_number_marks: words saying the address has no house number ("s/n"); with postal_street_suffix a
        # street-level answer inside the postal code (query.rs postal_street_without_number, Mexico).
        if "no_number_marks" in config and not str(config["no_number_marks"]).strip():
            raise ValueError("city_tail: no_number_marks must name at least one word when present")
        # number_mark: one character dropped before a house number ("Abasolo #508"); postal_prefix: a word of
        # lowercase letters dropped before a postal code ("C.P. 30450" -> "cp"). query.rs strip_number_marks, Mexico.
        if "number_mark" in config and (len(str(config["number_mark"])) != 1 or str(config["number_mark"]).isalnum()):
            raise ValueError("city_tail: number_mark must be one character that is no letter or digit")
        if "postal_prefix" in config and not re.fullmatch(r"[a-z]{1,4}", str(config["postal_prefix"])):
            raise ValueError("city_tail: postal_prefix must be one to four lowercase letters")
        # bare_street_types: type words tried in front of a typeless street when a cityless query ends
        # with a postal code and the answer is not inside it (query.rs bare_street_postal_variants, Mexico).
        if "bare_street_types" in config and not re.fullmatch(r"[a-z]+( [a-z]+)*", str(config["bare_street_types"])):
            raise ValueError("city_tail: bare_street_types must be lowercase words separated by spaces")
        # homonym_prominence: equal-score homonyms of a cityless query go by size before distance to the
        # sheet's anchor commune (query.rs homonym_prominence_first): "1" — the size of the place (communes
        # within 20 km), "commune" — the commune's own count (Poland: suburbs are separate communes).
        if "homonym_prominence" in config and str(config["homonym_prominence"]) not in ("1", "commune"):
            raise ValueError("city_tail: homonym_prominence must be \"1\" or \"commune\" when present")
        # known_house_score, glued_house_number: "1" (Finland). The first weighs the known houses of a cityless line with
        # the size of their towns (query.rs known_house_score), the second parts "Siltakatu15" (part_number_from_street).
        # parted_street_word: "1" reads "Pispalanvaltatie" as "Pispalan valtatie" (parted_word_variants; Finland).
        # silent_code_town: "1" answers the town of a silent line that writes it after its code (town_of_silent_line).
        # far_namesakes: "1" lowers a house whose namesake after the second candidate is far (far_namesake_beyond_the_second).
        # short_words_whole: "1" keeps the short directions and titles of the sheet whole ("Et. Hesperiankatu" is no
        # "Etie", query.rs whole_words); without it "v." after a name is the road of a Norwegian sheet (Finland).
        for key in ("known_house_score", "glued_house_number", "parted_street_word", "silent_code_town", "far_namesakes", "short_words_whole"):
            if key in config and str(config[key]) != "1":
                raise ValueError(f"city_tail: {key} must be \"1\" when present")
        # stair_flat: marks of a flat after the house or its staircase ("9 A as. 12"), query.rs stair_forms (Finland).
        if "stair_flat" in config and not re.fullmatch(r"[a-z]+( [a-z]+)*", str(config["stair_flat"])):
            raise ValueError("city_tail: stair_flat must be lowercase words separated by spaces")
        # type_before_numeral: street-type words dropped before a street named by a date ("ul. 3 Maja 93"), query.rs
        # drop_type_before_numeral (Poland): lowercase words separated by spaces.
        if "type_before_numeral" in config and not re.fullmatch(r"[a-ząćęłńóśźż]+( [a-ząćęłńóśźż]+)*", str(config["type_before_numeral"])):
            raise ValueError("city_tail: type_before_numeral must be lowercase words separated by spaces")
        # number_slash_flat: "1" drops the flat of a house number written "house/flat" ("21a/20" -> "21a"), query.rs
        # drop_flat_after_slash (Poland).
        if "number_slash_flat" in config and str(config["number_slash_flat"]) != "1":
            raise ValueError("city_tail: number_slash_flat must be \"1\" when present")
        # plot_segments: "1" drops the land-plot segments a register writes after the address ("dz. nr 12/14", "361/12"),
        # query.rs drop_plot_segments (Poland, UKE).
        # title_retry: "1" asks a line again with its street titles in the other form ("Świętego" <-> "św"), query.rs
        # short_title_retry (Poland; on Brazil the same pairs lose answers).
        if "title_retry" in config and str(config["title_retry"]) != "1":
            raise ValueError("city_tail: title_retry must be \"1\" when present")
        # type_lead: a street-type word opening a segment put as the sheet keys it ("ul= al=aleja"), query.rs
        # rewrite_leading_type (Poland): pairs short=full, the full side may be empty.
        W = r"[a-ząćęłńóśźż]+"
        if "type_lead" in config and not re.fullmatch(rf"{W}=({W})?( {W}=({W})?)*", str(config["type_lead"])):
            raise ValueError("city_tail: type_lead must be pairs short=full separated by spaces")
        # postbox_words, region_words, region_markers: lowercase words (region names may carry a hyphen), query.rs
        # drop_postbox_segment / drop_region_words (Poland).
        for key in ("postbox_words", "region_words", "region_markers"):
            if key in config and not re.fullmatch(r"[a-ząćęłńóśźż-]+( [a-ząćęłńóśźż-]+)*", str(config[key])):
                raise ValueError(f"city_tail: {key} must be lowercase words separated by spaces")
        # postcode_town: "1" answers a postcode and a town alone with the town, query.rs postcode_town_answer (Poland).
        if "postcode_town" in config and str(config["postcode_town"]) != "1":
            raise ValueError("city_tail: postcode_town must be \"1\" when present")
        # number_fraction: "1" reads "10/16" as the house's whole number (query.rs find_house, Poland, PRG).
        if "number_fraction" in config and str(config["number_fraction"]) != "1":
            raise ValueError("city_tail: number_fraction must be \"1\" when present")
        if "plot_segments" in config and str(config["plot_segments"]) != "1":
            raise ValueError("city_tail: plot_segments must be \"1\" when present")
        # house_glued_to_street: "1" — a house number written with no space after the street ("Storgata5") is parted
        # (query.rs house_glued_to_street_retry); name_number_last: "1" — in a run of numbers the last is the house and
        # the rest name the street ("Vei 232 6"); postal_zero_bare: "1" — a code that lost its zero, with no comma before
        # it, is restored ("48A 553 Oslo"; query.rs postal_zero_bare_retry; needs postal_digits). Norway.
        for key in ("house_glued_to_street", "name_number_last", "postal_zero_bare"):
            if key in config and str(config[key]) != "1":
                raise ValueError(f"city_tail: {key} must be \"1\" when present")
        # code_leads_place: "1" — a line that opens with its postal code names the place behind the code, and a fallback
        # answer stays beside that place (query.rs named_locality_head; Norway). Needs postal_digits.
        if "code_leads_place" in config and (str(config["code_leads_place"]) != "1" or "postal_digits" not in config):
            raise ValueError("city_tail: code_leads_place must be \"1\" and needs postal_digits")
        # lettered_house_anchor: "1" — a house number with its letter ("16A") ends the address like a bare number, so the
        # place behind it is named and holds the fallback answers (query.rs named_locality_anchor; Norway).
        if "lettered_house_anchor" in config and str(config["lettered_house_anchor"]) != "1":
            raise ValueError("city_tail: lettered_house_anchor must be \"1\" when present")
        # unit_code_letters: the letters that open a unit number of the register after the house ("H0201": a letter and
        # four digits), dropped with it (query.rs drop_unit_codes; Norway): lowercase letters, no spaces.
        if "unit_code_letters" in config and not re.fullmatch(r"[a-z]+", str(config["unit_code_letters"])):
            raise ValueError("city_tail: unit_code_letters must be lowercase letters")
        # postal_country_prefix: the country's code of two letters before the postal code ("NO-2430"), dropped like the
        # letter of postal_letter_prefix, which it needs (query.rs drop_postal_letter_prefix; Norway).
        if "postal_country_prefix" in config and (
                not re.fullmatch(r"[a-z]{2}", str(config["postal_country_prefix"])) or "postal_letter_prefix" not in config):
            raise ValueError("city_tail: postal_country_prefix must be two lowercase letters and needs postal_letter_prefix")
        # code_alone_place: "1" counts the town of every postal code at open and gives it to a line that ends with the
        # code alone (query.rs lone_code_named; Norway, which keeps no postal_roster): needs postal_digits.
        if "code_alone_place" in config and (str(config["code_alone_place"]) != "1" or "postal_digits" not in config):
            raise ValueError("city_tail: code_alone_place must be \"1\" and needs postal_digits")
        # plot_number_whole: "1" - a house with a land-plot number ("65/21") written whole in the line is the house of the
        # line for the verdicts (query.rs line_writes_plot_number; Norway).
        if "plot_number_whole" in config and str(config["plot_number_whole"]) != "1":
            raise ValueError("city_tail: plot_number_whole must be \"1\" when present")
        # words_after_house: "1" drops the name of a hotel or a shop behind the house or the place when no house is found
        # (query.rs words_after_house_retry; Norway): needs postal_digits.
        if "words_after_house" in config and (str(config["words_after_house"]) != "1" or "postal_digits" not in config):
            raise ValueError("city_tail: words_after_house must be \"1\" and needs postal_digits")
        # unfolded_hyphen: "1" looks up the words of a hyphenated name one by one in the table of words written without
        # their letters ("Soer-Fron"; query.rs restore_unfolded_words; Norway).
        if "unfolded_hyphen" in config and str(config["unfolded_hyphen"]) != "1":
            raise ValueError("city_tail: unfolded_hyphen must be \"1\" when present")
        # floor_after_number: words of a floor written after its number ("2. etg."), dropped with the number, query.rs
        # drop_floor_after_number (Norway): lowercase words separated by spaces.
        if "floor_after_number" in config and not re.fullmatch(r"[^\W\d_]+( [^\W\d_]+)*", str(config["floor_after_number"])):
            raise ValueError("city_tail: floor_after_number must be lowercase words separated by spaces")
        # flat_marks: marks of a flat written after the house ("m. 24", "lok. 3"), dropped with the flat, query.rs
        # drop_flat_marks (Poland): lowercase words separated by spaces.
        if "flat_marks" in config and not re.fullmatch(r"[a-z]+( [a-z]+)*", str(config["flat_marks"])):
            raise ValueError("city_tail: flat_marks must be lowercase words separated by spaces")
        # ordinal_suffixes: endings of a day written as an ordinal ("3-go Maja", "20-go Stycznia"), dropped from the
        # number so the street is read as the sheet keys it ("3 Maja"), query.rs drop_ordinal_suffixes (Poland):
        # lowercase words separated by spaces.
        if "ordinal_suffixes" in config and not re.fullmatch(r"[a-z]+( [a-z]+)*", str(config["ordinal_suffixes"])):
            raise ValueError("city_tail: ordinal_suffixes must be lowercase words separated by spaces")
        # postal_glue: "1" glues a postal code written with its hyphen at the start of a segment ("31-044 Kraków") into
        # the digits the sheet keys (query.rs glue_split_postcodes, Poland); needs postal_split < postal_digits.
        if "postal_glue" in config and str(config["postal_glue"]) != "1":
            raise ValueError("city_tail: postal_glue must be \"1\" when present")
        # postal_extension: digits of a postal-code extension joined by a hyphen ("62701-1234" -> 4);
        # read by the engine's region_postal form only (query.rs split_region_postal).
        if "postal_extension" in config and not re.fullmatch(r"[1-9]", str(config["postal_extension"])):
            raise ValueError("city_tail: postal_extension must be a single digit 1-9")
        # street_type_last: the street type trails the name ("Main Street"), so type and direction rewrites
        # from abbrev2 also apply to the last word and compose with the leading one (US, 21.10.2026).
        # postal_pattern: an alphanumeric postal code, "A" a letter and "9" a digit, one optional space
        # ("A9A 9A9", Canada); recognised and set aside by the tail grammar (query.rs pattern_postal).
        if "postal_pattern" in config and not re.fullmatch(r"[A9]+( [A9]+)?", str(config["postal_pattern"])):
            raise ValueError("city_tail: postal_pattern must be A/9 letters with at most one space")
        # quadrant_suffixes: direction words the sheet appends to every street of some cities
        # ("105 St Nw", Edmonton, Calgary), tried in turn when the query leaves the quadrant out
        # (query.rs quadrant_variants, Canada 29.10.2026).
        if "quadrant_suffixes" in config and not re.fullmatch(r"[A-Z]{1,2}( [A-Z]{1,2})*",
                                                               str(config["quadrant_suffixes"])):
            raise ValueError("city_tail: quadrant_suffixes must be upper-case direction codes separated by spaces")
        # direction_trailing: the sheet's own (short) direction words, kept after the street type
        # ("10th ave e"); a leading direction in the query is moved there (query.rs
        # direction_trailing_key, Canada 29.10.2026).
        if "direction_trailing" in config and not re.fullmatch(r"[a-z]{1,2}( [a-z]{1,2})*",
                                                                str(config["direction_trailing"])):
            raise ValueError("city_tail: direction_trailing must be short lower-case direction words")
        # city_first: "1" reads "<place> (<address>)", "<place> - <address>" and "<place>, <number> …"
        # address-first as well (query.rs city_first_reordered, Canada 29.10.2026).
        if "city_first" in config and str(config["city_first"]) != "1":
            raise ValueError("city_tail: city_first must be \"1\" when present")
        # unit_hyphen: "1" reads a leading "<unit>-<civic>" as unit and house number (Canada Post form)
        # instead of a range (query.rs unit_hyphen_civic, Canada 29.10.2026).
        if "unit_hyphen" in config and str(config["unit_hyphen"]) != "1":
            raise ValueError("city_tail: unit_hyphen must be \"1\" when present")
        # number_first_types: short street-type words the sheet keys number first ("7 hwy"); "Highway 7",
        # "Highway No. 3" are read that way too (query.rs number_first_key, Canada 29.10.2026).
        if "number_first_types" in config and not re.fullmatch(r"[a-z]+( [a-z]+)*",
                                                                str(config["number_first_types"])):
            raise ValueError("city_tail: number_first_types must be lower-case words")
        # glue_road_numbers: "1" keeps a road's own number in its name ("No. 3 Road" -> "No3", "47 A Avenue"
        # -> "47A") instead of the parser reading it as the house number (query.rs glue_road_numbers).
        if "glue_road_numbers" in config and str(config["glue_road_numbers"]) != "1":
            raise ValueError("city_tail: glue_road_numbers must be \"1\" when present")
        # type_first_siblings: "1" lets a type written in front reach the sheet's other short form of
        # the same type ("Blvd Manseau" -> "boul manseau"; query.rs type_first_sibling_keys).
        if "type_first_siblings" in config and str(config["type_first_siblings"]) != "1":
            raise ValueError("city_tail: type_first_siblings must be \"1\" when present")
        # fuzzy_short_forms: "1" repeats an empty fuzzy street search with type and direction words at the
        # sheet short form ("Ratchfrod Street" -> "ratchfrod st"; query.rs fuzzy_short_rest).
        if "fuzzy_short_forms" in config and str(config["fuzzy_short_forms"]) != "1":
            raise ValueError("city_tail: fuzzy_short_forms must be \"1\" when present")
        # saint_communes: "1" spells out a town opening with "st"/"ste" when the name as written finds no town
        # ("STE-JULIE" -> "sainte julie"; query.rs saint_commune_name).
        if "saint_communes" in config and str(config["saint_communes"]) != "1":
            raise ValueError("city_tail: saint_communes must be \"1\" when present")
        # interp_max_gap / interp_max_km: how wide a bracket of stored house numbers is still interpolated
        # (numbers, km; engine defaults 12 and 0.3) — sparse rural numbering widens both (query.rs
        # interp_limits, Canada 29.10.2026).
        if "interp_max_gap" in config and not re.fullmatch(r"[1-9][0-9]{0,3}", str(config["interp_max_gap"])):
            raise ValueError("city_tail: interp_max_gap must be a whole number 1-9999")
        if "interp_max_km" in config and not re.fullmatch(r"(0|[1-9][0-9]?)\.[0-9]", str(config["interp_max_km"])):
            raise ValueError("city_tail: interp_max_km must be a number of kilometres with one decimal")
        if "street_type_last" in config and str(config["street_type_last"]) not in {"0", "1"}:
            raise ValueError("city_tail: street_type_last must be 0 or 1")
        # junk_tail: words that open a trailing segment the tail grammar ignores ("near the mall", "tel …");
        # read by the engine's city tail only (query.rs junk_tail_segment).
        # "æ" and "ø" are letters the key normalization keeps ("kælder", Denmark 18.12.2026).
        if "junk_tail" in config and not re.fullmatch(r"[a-zæø]+( [a-zæø]+)*", str(config["junk_tail"])):
            raise ValueError("city_tail: junk_tail must be lowercase words separated by single spaces")
        title_keys = {"street_titles", "street_title_aliases"}
        if set(config) & title_keys and not title_keys <= set(config):
            raise ValueError("city_tail: title configuration must be paired")
        if any(not isinstance(v, str) or not v or v != v.strip()
               or "\t" in v or "\n" in v or "\r" in v for v in config.values()):
            raise ValueError("city_tail: expected nonempty single-line values")
        if title_keys <= set(config):
            words = config["street_titles"].split()
            aliases = [pair.split(":") for pair in config["street_title_aliases"].split()]
            if len(set(words)) != len(words) or any(not word.isalpha() for word in words) or any(
                len(pair) != 2 or not pair[0].isalpha() or pair[1] not in words for pair in aliases
            ) or len({pair[0] for pair in aliases}) != len(aliases):
                raise ValueError("city_tail: malformed title vocabulary")
        pack["city_tail.tsv"] = marker + "".join(
            f"{k}\t{config[k]}\n" for k in sorted(config)
        ).encode("utf-8")
    return pack


def check_pack(common: Path, overlay: Path, output: Path, marker: bytes = MARKER) -> list[str]:
    expected = expected_pack(common, overlay, marker)
    actual_names = {p.name for p in output.glob("*.tsv")}
    problems = [f"unexpected family: {name}" for name in sorted(actual_names - expected.keys())]
    for name, raw in expected.items():
        path = output / name
        if not path.is_file() or path.read_bytes() != raw:
            problems.append(f"stale or missing: {name}")
    return problems


def generate_pack(common: Path, overlay: Path, output: Path, marker: bytes = MARKER) -> int:
    pack = expected_pack(common, overlay, marker)
    if output.resolve() == common.resolve():
        raise ValueError("output must not replace the common rules")
    extra = {p.name for p in output.glob("*.tsv")} - pack.keys()
    if extra:
        raise ValueError(f"unexpected output families: {sorted(extra)}")
    output.mkdir(parents=True, exist_ok=True)
    for name, raw in pack.items():
        path = output / name
        if not path.is_file() or path.read_bytes() != raw:
            path.write_bytes(raw)
    return sum(map(len, pack.values()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/es_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/es")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Spanish rule pack current: {len(FAMILIES)} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output)
        print(f"Spanish rule pack generated: {len(FAMILIES)} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
