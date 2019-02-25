#!/usr/bin/env python3

import json
import mutagen
import os
import pathlib
import re
import sys

script_dir = pathlib.Path(__file__).resolve().parent
music_dir = script_dir.parent / "iTunes" / "iTunes Media" / "Music"
artist_dirs = []
for artist_dir in music_dir.iterdir():
    if artist_dir.name in [".sync", "rysn"]:
        continue
    artist_dirs.append(artist_dir)
album_dirs = []
for artist_dir in artist_dirs:
    album_dirs.extend(artist_dir.iterdir())

fail = False
date_added = {}
for album_dir in album_dirs:
    song_file = None
    for path in album_dir.iterdir():
        if path.suffix in [".mp3", ".m4a"]:
            song_file = path
            break
    if not song_file:
        print("** directory with no song files")
        print(album_dir)
        print(os.listdir(album_dir))
        fail = True
        continue
    id3 = mutagen.File(song_file)
    try:
        album = id3["TALB"].text[0]
        if album in date_added:
            print("** duplicate album")
            print(album_dir)
            print("---")
            fail = True
            continue
        comments = id3["COMM::eng"].text[0]
    except KeyError:
        print("** error reading album and comments")
        print(album_dir)
        print(id3.keys())
        print("---")
        fail = True
        continue
    if re.search(r"Paid:\d*\\", comments):
        print("** malformed price")
        print(comments)
        print("---")
        fail = True
    match = re.search(r"\\Date:(\d{4}-\d{2}-\d{2})\\", comments)
    if match:
        date = match.group(1)
        date_added[album] = date
    else:
        print("** malformed or missing date")
        print(comments)
        print("---")
        fail = True

albums_by_date = sorted(date_added.items(), key=lambda a: date_added[a[0]])

if fail:
    sys.exit(1)

out_file = os.path.join(script_dir, "out", "date-added.json")
os.makedirs(os.path.dirname(out_file), exist_ok=True)
with open(out_file, "w") as f:
    json.dump(date_added, f, indent=2, sort_keys=True)
    print(file=f)

out_file_sorted = os.path.join(script_dir, "out", "albums-by-date.json")
os.makedirs(os.path.dirname(out_file_sorted), exist_ok=True)
with open(out_file_sorted, "w") as f:
    json.dump(albums_by_date, f, indent=2, sort_keys=True)
    print(file=f)
