"""Build a Tabletop Simulator saved object (deck) from a decklist file.

The decklist has one card image per line: a local file path or an http(s) URL.
Blank lines and lines starting with '#' are ignored.

Example:
    python make_tts_deck.py images/creatives/era1/exampleDecklist.txt --back images/creatives/era1/back.jpg

Copy the output .json into:
    Documents/My Games/Tabletop Simulator/Saves/Saved Objects/
"""

import argparse
import json
import sys
from pathlib import Path


def to_url(value):
    """Return http(s) URLs unchanged; turn local paths into file:/// URLs."""
    if value.lower().startswith(("http://", "https://", "file:///")):
        return value
    path = Path(value).expanduser().resolve()
    if not path.exists():
        print(f"warning: file not found: {path}", file=sys.stderr)
    return path.as_uri()


def read_decklist(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def transform(y=1.0):
    return {"posX": 0, "posY": y, "posZ": 0, "rotX": 0, "rotY": 180, "rotZ": 180,
            "scaleX": 1, "scaleY": 1, "scaleZ": 1}


def make_card(card_id, nickname, deck_entry):
    deck_key = str(card_id // 100)
    return {
        "Name": "Card",
        "Transform": transform(),
        "Nickname": nickname,
        "CardID": card_id,
        "CustomDeck": {deck_key: deck_entry},
        "ColorDiffuse": {"r": 0.713, "g": 0.713, "b": 0.713},
        "Locked": False,
        "Grid": True,
        "Snap": True,
        "Hands": True,
        "HideWhenFaceDown": True,
        "GUID": f"{card_id:06x}",
    }


def build_deck(faces, back_url, name):
    cards = []
    for i, face in enumerate(faces, start=1):
        deck_entry = {
            "FaceURL": to_url(face),
            "BackURL": back_url,
            "NumWidth": 1,
            "NumHeight": 1,
            "BackIsHidden": True,  # show the back (not the face) when hidden
            "UniqueBack": False,
            "Type": 0,
        }
        nickname = Path(face).stem if "://" not in face else ""
        cards.append(make_card(i * 100, nickname, deck_entry))

    if len(cards) == 1:
        obj = cards[0]
        obj["Nickname"] = name
    else:
        obj = {
            "Name": "Deck",
            "Transform": transform(),
            "Nickname": name,
            "DeckIDs": [c["CardID"] for c in cards],
            "CustomDeck": {k: v for c in cards for k, v in c["CustomDeck"].items()},
            "ColorDiffuse": {"r": 0.713, "g": 0.713, "b": 0.713},
            "Locked": False,
            "Grid": True,
            "Snap": True,
            "Hands": False,
            "HideWhenFaceDown": True,
            "GUID": "deck01",
            "ContainedObjects": cards,
        }

    return {
        "SaveName": "",
        "GameMode": "",
        "Date": "",
        "Gravity": 0.5,
        "PlayArea": 0.5,
        "Table": "",
        "Sky": "",
        "Note": "",
        "Rules": "",
        "XmlUI": "",
        "LuaScript": "",
        "LuaScriptState": "",
        "ObjectStates": [obj],
        "TabStates": {},
        "VersionNumber": "",
    }


def main():
    parser = argparse.ArgumentParser(description="Convert a decklist into a Tabletop Simulator saved object.")
    parser.add_argument("decklist", help="text file with one card image path or URL per line")
    parser.add_argument("-b", "--back", help="card back image path or URL "
                        "(default: back.jpg in the decklist's folder)")
    parser.add_argument("-n", "--name", help="deck name shown in TTS (default: decklist file name)")
    parser.add_argument("-o", "--output", help="output .json path (default: next to the decklist)")
    args = parser.parse_args()

    decklist = Path(args.decklist)
    faces = read_decklist(decklist)
    if not faces:
        parser.error("decklist contains no cards")

    back = args.back or str(decklist.parent / "back.jpg")
    name = args.name or decklist.stem
    output = Path(args.output) if args.output else decklist.with_suffix(".json")

    save = build_deck(faces, to_url(back), name)
    output.write_text(json.dumps(save, indent=2), encoding="utf-8")
    print(f"Wrote {len(faces)} card(s) to {output}")


if __name__ == "__main__":
    main()
