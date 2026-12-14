from google.cloud import storage
from google.cloud.storage import transfer_manager

from upload import upload_board, upload_decks, create_ts_string
from make_tts_deck import build_deck, to_url
import argparse
import json
import subprocess
import shutil
import os
from pathlib import Path, WindowsPath

# upload files
# accept public url names
# pick backs at element 0
# call build_deck fn


def main():

    parser = argparse.ArgumentParser(description="Upload OperaGame files to a build-unique public bucket")
    parser.add_argument("-e", "--environment", help="main, dev, or feature. Defaults to feature.")
    parser.add_argument("-i", "--id", help="Build Id. Defaults to yyyy-mm-dd_HHmm timestamp.")
    parser.add_argument("-b", "--base", help="Base folder. Defaults to project base folder.")
    parser.add_argument("-o", "--output", help="output path. Defaults to TTS saved objects folder.")
    parser.add_argument("-d", "--deck", help="Build the decks with nanDeck. Defaults to true.")



    args = parser.parse_args()

    storage_client = storage.Client(project = "games-465015")

    bucket_name = "operagame"
    base_folder = args.base if args.base else Path(__file__).resolve().parents[1]
    environment = args.environment if args.environment else "feature"
    build_id = args.id if args.id else create_ts_string()
    deck_render = bool(args.deck) if args.deck else True
    output_dir = args.output if args.output else "C:\\Users\\chris\\OneDrive\\Documents\\my games\\Tabletop Simulator\\Saves\\Saved Objects\\operaGame"
    os.makedirs(output_dir + "\\" + build_id, exist_ok=True)
    output_dir += "\\" + build_id
    output = WindowsPath(output_dir) if args.output else WindowsPath("C:\\Users\\chris\\OneDrive\\Documents\\my games\\Tabletop Simulator\\Saves\\Saved Objects\\operaGame")
    print(f"{base_folder=}")
    print(f"{environment=}")
    print(f"{build_id=}")

    if deck_render:
        print("Deleting local")
        try:        
            shutil.rmtree(base_folder / "decks" / "images")
        except Exception as e:
            print(e)
        os.makedirs(base_folder / "decks" / "images" / "creatives" / "era1", exist_ok=True)
        os.makedirs(base_folder / "decks" / "images" / "creatives" / "era2", exist_ok=True)
        os.makedirs(base_folder / "decks" / "images" / "creatives" / "era3", exist_ok=True)
        os.makedirs(base_folder / "decks" / "images" / "operas" / "era1", exist_ok=True)
        os.makedirs(base_folder / "decks" / "images" / "operas" / "era2", exist_ok=True)
        os.makedirs(base_folder / "decks" / "images" / "operas" / "era3", exist_ok=True)

        # shutil.copy(base_folder / "inputImages" / "back-opera-era1.png", base_folder / "decks" / "images" / "operas" / "era1" / "back.png")
        # shutil.copy(base_folder / "inputImages" / "back-opera-era2.png", base_folder / "decks" / "images" / "operas" / "era2" / "back.png")
        # shutil.copy(base_folder / "inputImages" / "back-opera-era3.png", base_folder / "decks" / "images" / "operas" / "era3" / "back.png")

        
        # shutil.copy(base_folder / "inputImages" / "cardBack2-red.jpg", base_folder / "decks" / "images" / "creatives" / "era1" / "back.jpg")
        # shutil.copy(base_folder / "inputImages" / "cardBack2-green.jpg", base_folder / "decks" / "images" / "creatives" / "era2" / "back.jpg")
        # shutil.copy(base_folder / "inputImages" / "cardBack2-blue.jpg", base_folder / "decks" / "images" / "creatives" / "era3" / "back.jpg")

        print("Rendering decks")
        
        subprocess.run(["./tools/nanDECK.exe", "./decks/creatives.txt", "/exec"])
        subprocess.run(["./tools/nanDECK.exe", "./decks/operas.txt", "/exec"])
    print("Uploading board")
    board_result = upload_board(build_id, storage_client, bucket_name, environment, base_folder)
    print("Uploading decks")
    decks_result = upload_decks(build_id, storage_client, bucket_name, environment, base_folder)
    print("Done uploading.")
    
    print("Building decks")
    for card_type in ["creatives", "operas"]:
        for era in ["era1", "era2", "era3"]:
            print(f"Building {card_type}/{era}")
            decklist = decks_result[card_type][era]
            deck_back_ix = [ix for ix, card in enumerate(decklist) if "back" in card][0]
            deck_back = to_url(decklist.pop(deck_back_ix))
            save = build_deck(decklist, deck_back, f"{card_type}-{era}")
            current_deck_output = output / f"{card_type}-{era}.json"
            current_deck_output.write_text(json.dumps(save, indent=2), encoding="utf-8")



if __name__ == "__main__":
    main()
