from google.cloud import storage
from google.cloud.storage import transfer_manager
import argparse
import json
import sys
import os
from datetime import datetime
from pathlib import Path, WindowsPath

def create_ts_string():
    return datetime.now().strftime("%Y-%m-%d_%H%M")


def upload_board(build_id:str, client: storage.Client, bucketname: str, env:str, base_folder):
    bucket = client.get_bucket(bucketname)
    print("Uploading board...", end="")
    board_blob = storage.Blob(f"{env}/{build_id}/boards/game_board.png", bucket)
    board_blob.upload_from_filename(base_folder / "boards" / "Game Board.png")
    print("done.")
    return board_blob.public_url

def upload_decks(build_id:str, client: storage.Client, bucketname: str, env:str, base_folder):
    bucket = client.get_bucket(bucketname)
    decks = {
        "operas": {
            "era1": [],
            "era2": [],
            "era3": [],
        },
        "creatives": {
            "era1": [],
            "era2": [],
            "era3": [],
        }
    }
    for card_type in ["creatives", "operas"]:
        for era in ["era1", "era2", "era3"]:
            base_local_url = WindowsPath(f"{base_folder}/decks/images/{card_type}/{era}/")
            filenames = os.listdir(base_local_url)
            blob_name_prefix = f"{env}/{build_id}/decks/{card_type}/{era}/"
            transfer_manager.upload_many_from_filenames(
                bucket,
                filenames,
                base_local_url,
                blob_name_prefix
            )
            for filename in os.listdir(base_local_url):
                print(f"{card_type}/{era}/{filename}...", end="")
                card_blob = storage.Blob(f"{env}/{build_id}/decks/{card_type}/{era}/{filename}", bucket)
                card_blob.upload_from_filename(base_local_url / filename)
                print("done.")
                decks[card_type][era].append(card_blob.public_url)
    return decks

    





def main():

    parser = argparse.ArgumentParser(description="Upload OperaGame files to a build-unique public bucket")
    parser.add_argument("-e", "--environment", help="main, dev, or feature. Defaults to feature.")
    parser.add_argument("-i", "--id", help="Build Id. Defaults to yyyy-mm-dd_HHmm timestamp.")
    parser.add_argument("-b", "--base", help="Base folder. Defaults to ..")

    args = parser.parse_args()

    storage_client = storage.Client(project = "games-465015")

    bucket_name = "operagame"
    base_folder = args.base if args.base else Path(__file__).resolve().parents[1]
    environment = args.environment if args.environment else "feature"
    build_id = args.id if args.id else create_ts_string()
    print(f"{base_folder=}")
    print(f"{environment=}")
    print(f"{build_id=}")
    print("Uploading board")
    upload_board(build_id, storage_client, bucket_name, environment, base_folder)
    print("Uploading decks")
    upload_decks(build_id, storage_client, bucket_name, environment, base_folder)
    print("Done uploading.")

if __name__ == "__main__":
    main()
