from google.cloud import storage
from google.cloud.storage import transfer_manager

from loguru import logger

from upload import upload_board, upload_decks, create_ts_string
from make_tts_deck import build_deck, to_url
import argparse
import json
import subprocess
import shutil
import os
import stat
import sys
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
    parser.add_argument("-u", "--build", help="Build folder. Defaults to deploy.")
    parser.add_argument("-o", "--output", help="output path. Defaults to TTS saved objects folder.")
    parser.add_argument("-d", "--deck", help="Build the decks with nanDeck. Defaults to true.")



    args = parser.parse_args()

    storage_client = storage.Client(project = "games-465015")

    bucket_name = "operagame"
    base_folder = args.base if args.base else Path(__file__).resolve().parents[1]
    build_folder = args.base if args.base else base_folder / "deploy"
    environment = args.environment if args.environment else "feature"
    build_id = args.id if args.id else create_ts_string()
    deck_render = bool(args.deck) if args.deck else True
    output_dir = args.output if args.output else "C:\\Users\\chris\\OneDrive\\Documents\\my games\\Tabletop Simulator\\Saves\\Saved Objects\\operaGame"
    os.makedirs(output_dir + "\\" + build_id, exist_ok=True)
    output_dir += "\\" + build_id
    output = WindowsPath(output_dir) if args.output else WindowsPath("C:\\Users\\chris\\OneDrive\\Documents\\my games\\Tabletop Simulator\\Saves\\Saved Objects\\operaGame")
    logger.info(f"{base_folder=}")
    logger.info(f"{environment=}")
    logger.info(f"{build_id=}")

    if deck_render:
        
        if "decks" in os.listdir(build_folder) or "boards" in os.listdir(build_folder):
            logger.error("Delete previous build. I'd do it, but Windows complains.")
            sys.exit(1)
                
        # logger.info("Deleting local")
        # try:        
        #     if "images" in os.listdir(build_folder / "decks"):
        #         shutil.rmtree(build_folder / "decks" / "images" )
        #     if "images" in os.listdir(build_folder / "boards"):
        #         shutil.rmtree(build_folder / "boards" )
        # except Exception as e:
        #     logger.error(e)
        #     sys.exit(1)
        logger.info("Making folders")
        os.makedirs(build_folder / "decks" / "images" / "creatives" / "era1", exist_ok=True)
        os.makedirs(build_folder / "decks" / "images" / "creatives" / "era2", exist_ok=True)
        os.makedirs(build_folder / "decks" / "images" / "creatives" / "era3", exist_ok=True)
        os.makedirs(build_folder / "decks" / "images" / "operas" / "era1", exist_ok=True)
        os.makedirs(build_folder / "decks" / "images" / "operas" / "era2", exist_ok=True)
        os.makedirs(build_folder / "decks" / "images" / "operas" / "era3", exist_ok=True)

        logger.info("Copying opera card backs")
        shutil.copy(base_folder / "inputImages" / "back-opera-era1.png", build_folder / "decks" / "images" / "operas" / "era1" / "back.png")
        shutil.copy(base_folder / "inputImages" / "back-opera-era2.png", build_folder / "decks" / "images" / "operas" / "era2" / "back.png")
        shutil.copy(base_folder / "inputImages" / "back-opera-era3.png", build_folder / "decks" / "images" / "operas" / "era3" / "back.png")

        logger.info("Copying creatives card backs")
        shutil.copy(base_folder / "inputImages" / "back-creative-era1.png", build_folder / "decks" / "images" / "creatives" / "era1" / "back.png")
        shutil.copy(base_folder / "inputImages" / "back-creative-era2.png", build_folder / "decks" / "images" / "creatives" / "era2" / "back.png")
        shutil.copy(base_folder / "inputImages" / "back-creative-era3.png", build_folder / "decks" / "images" / "creatives" / "era3" / "back.png")
        

        logger.info("Rendering decks")

        logger.info("Rendering creatives deck")
        subprocess.run(["./tools/nanDECK.exe", "./decks/creatives.txt", "/exec", "/hide"])
        logger.info("Rendering operas deck")
        subprocess.run(["./tools/nanDECK.exe", "./decks/operas.txt", "/exec", "/hide"])
    logger.info("Uploading board")
    board_result = upload_board(build_id, storage_client, bucket_name, environment, base_folder)
    logger.info("Uploading decks")
    decks_result = upload_decks(build_id, storage_client, bucket_name, environment, base_folder)
    logger.info("Done uploading.")
    
    logger.info("Building decks")
    for card_type in ["creatives", "operas"]:
        for era in ["era1", "era2", "era3"]:
            logger.info(f"Building {card_type}/{era}")
            decklist = decks_result[card_type][era]
            deck_back_ix = [ix for ix, card in enumerate(decklist) if "back" in card][0]
            deck_back = to_url(decklist.pop(deck_back_ix))
            save = build_deck(decklist, deck_back, f"{card_type}-{era}")
            current_deck_output = output / build_id / f"{card_type}-{era}.json"
            current_deck_output.write_text(json.dumps(save, indent=2), encoding="utf-8")



if __name__ == "__main__":
    main()
