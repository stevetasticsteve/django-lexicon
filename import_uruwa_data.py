import csv
import logging
import os

import django
from dotenv import load_dotenv

load_dotenv()

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.lexicon import models  # noqa: E402
from apps.lexicon.tasks import update_lexicon_entry_search_field  # noqa: E402


def parse_data():
    rows = []
    data = []
    with open("data/uruwa/uruwa_verbs.csv", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            rows.append(row)
    for row in rows:
        d = {}
        d["text"] = row.get("Verb Root")
        d["eng"] = row.get("English Gloss")
        d["pos"] = row.get("pos")
        d["type"] = row.get("Type")
        data.append(d)
    return data


def create_lexicon_entry(data, project):
    log = logging.getLogger("lexicon")
    entry = models.LexiconEntry.objects.create(
        project=project,
        text=data.get("text"),
        pos=data.get("pos"),
        modified_by="importer",
    )
    verb_paradigm = models.Paradigm.objects.get(name="verb paradigm")
    try:
        models.Sense.objects.create(entry=entry, eng=data.get("eng"))
    except django.db.utils.DataError:
        log.error("Error")
    if entry.pos == "v":
        entry.paradigms.add(verb_paradigm)

    match data.get("type"):
        case "t":
            suffixes = [
                ["dot", "et", "tat", "entat", "itma"],
                ["dorok", "erok", "tarok", "entarok", "irokma"],
                ["dok", "ek", "tak", "entak", "ikma"],
                ["domok", "emok", "tamok", "dantamok", "dinma"],
                ["domolok", "emolok", "tamolok", "dantamolok", "dimorokma"],
                ["domong", "emong", "tamong", "nantamong", "ninma"],
                ["dung", "ing", "tang", "nantang", "ningma"],
            ]
        case "n":
            suffixes = [
                ["dot", "et", "tat", "entat", "itma"],
                ["dorok", "erok", "tarok", "entarok", "irokma"],
                ["dok", "ek", "tak", "entak", "ikma"],
                ["domok", "emok", "amok", "dantamok", "dinma"],
                ["domolok", "emolok", "amolok", "dantamolok", "dimorokma"],
                ["domong", "emong", "among", "nantamong", "ninma"],
                ["dung", "ing", "ang", "nantang", "ningma"],
            ]
        case "v":
            suffixes = [
                ["got", "t", "hat", "wantat", "itma"],
                ["gorok", "rok", "harok", "wantarok", "irokma"],
                ["gok", "k", "hak", "wantak", "ikma"],
                ["gomok", "mok", "wamok", "dantamok", "dinma"],
                ["gomolok", "molok", "wamolok", "dantamolok", "dimorokma"],
                ["gomong", "mong", "wamong", "nantamong", "ninma"],
                ["gung", "ing", "wang", "nantang", "ningma"],
            ]
        case "t-":
            suffixes = [
                ["got", "t", "hat", "wantat", "itma"],
                ["gorok", "rok", "tarok", "wantarok", "irokma"],
                ["gok", "k", "tak", "wantak", "ikma"],
                ["gomok", "mok", "wamok", "dantamok", "dinma"],
                ["gomolok", "molok", "wamolok", "dantamolok", "dimorokma"],
                ["gomong", "mong", "wamong", "nantamong", "ninma"],
                ["gung", "ing", "wang", "nantang", "ningma"],
            ]
        case "p-":
            suffixes = [
                ["pdot", "t", "ptat", "wanntat", "itma"],
                ["pdorok", "rok", "ptarok", "wantarok", "irokma"],
                ["pdok", "k", "ptak", "wantak", "ikma"],
                ["pdomok", "mok", "wamok", "pdantamok", "pdinma"],
                ["pdomolok", "molok", "wamolok", "pdantamolok", "pdimorokma"],
                ["pdomong", "mong", "wamong", "pnantamong", "pninma"],
                ["pdung", "ing", "wang", "pnantang", "pningma"],
            ]
        case "change":
            suffixes = [
                ["got", "t", "at", "wantat", "itma"],
                ["gorok", "rok", "arok", "wantarok", "irokma"],
                ["gok", "k", "ak", "wantak", "ikma"],
                ["gomok", "mok", "amok", "dantamok", "dinma"],
                ["gomolok", "molok", "amolok", "dantamolok", "dimorokma"],
                ["gomong", "mong", "among", "nantamong", "ninma"],
                ["gung", "ing", "ang", "nantang", "ningma"],
            ]
        case "n-":
            suffixes = [
                ["ŋgot", "wat", "ŋkat", "wantat", "itma"],
                ["ŋgorok", "warok", "ŋkarok", "wantarok", "irokma"],
                ["ŋgok", "wak", "ŋkak", "wantak", "ikma"],
                ["ŋgomok", "mok", "wamok", "ŋdantamok", "ŋdinma"],
                ["ŋgomolok", "molok", "wamolok", "ŋdantamolok", "ŋdimorokma"],
                ["ŋgomong", "mong", "wamong", "ŋnantamong", "ŋninma"],
                ["ŋgung", "ing", "wang", "ŋnantang", "ŋningma"],
            ]
        case _:
            suffixes = []

    if suffixes:
        for row, suffix_row in enumerate(suffixes):
            for column, suffix in enumerate(suffix_row):
                if entry.text.endswith("i") and suffix.startswith("i"):
                    conjugation = entry.text + "w" + suffix
                else:
                    conjugation = entry.text + suffix
                models.Conjugation.objects.create(
                    word=entry,
                    paradigm=verb_paradigm,
                    row=row,
                    column=column,
                    conjugation=conjugation,
                )
    update_lexicon_entry_search_field(entry.pk)
    return entry


def create_paradigm() -> None:
    models.Paradigm.objects.create(
        name="verb paradigm",
        project=models.LexiconProject.objects.get(language_code="yuw"),
        part_of_speech="v",
        row_labels=["1s", "2s", "3s", "1dl", "2/3dl", "1p", "2/3p"],
        column_labels=[
            "remote past",
            "near past",
            "present",
            "near future",
            "remote future",
        ],
    )


def __main__():
    log = logging.getLogger("lexicon")
    log.setLevel(logging.INFO)

    overwrite = False

    if overwrite:
        # recreate uruwa project
        try:
            models.LexiconProject.objects.get(language_code="yuw").delete()
        except models.LexiconProject.DoesNotExist:
            pass

        uruwa_project = models.LexiconProject.objects.create(
            language_name="Uruwa",
            language_code="yuw",
            secondary_language="Tok Pisin",
        )
        create_paradigm()

    else:
        uruwa_project = models.LexiconProject.objects.get(language_code="yuw")

    data = parse_data()
    for d in data:
        try:
            create_lexicon_entry(d, uruwa_project)
        except django.db.utils.IntegrityError:
            log.error("Error")

        except Exception as e:
            log.error(f"Error creating entry for data {d}: {e}")


if __name__ == "__main__":
    __main__()
    print("Data import completed successfully.")
