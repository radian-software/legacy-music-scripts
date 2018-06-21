#!/usr/bin/env python3

import json
import mutagen
import os
import re
import sys

script_dir = os.path.dirname(os.path.realpath(__file__))
music_dir = os.path.join(os.path.dirname(script_dir), "Music")
artist_dirs = []
for artist in os.listdir(music_dir):
    if artist == ".sync":
        continue
    artist_dirs.append(os.path.join(music_dir, artist))
album_dirs = []
for artist_dir in artist_dirs:
    for album in os.listdir(artist_dir):
        album_dirs.append(os.path.join(artist_dir, album))

fail = False
date_added = {}
for album_dir in album_dirs:
    song_file = None
    for song in os.listdir(album_dir):
        if song.endswith(".mp3") or song.endswith(".m4a"):
            song_file = os.path.join(album_dir, song)
            break
    assert song_file, os.listdir(album_dir)
    id3 = mutagen.File(song_file)
    try:
        album = id3["TALB"].text[0]
        assert album not in date_added
        comments = id3["COMM::eng"].text[0]
    except KeyError:
        print(album_dir, id3.keys())
        print("---")
        fail = True
        continue
    if re.search(r"Paid:\d*\\", comments):
        print(comments)
        print("---")
        fail = True
    match = re.search(r"\\Date:(\d{4}-\d{2}-\d{2})\\", comments)
    if match:
        date = match.group(1)
        date_added[album] = date
    else:
        print(comments)
        print("---")
        fail = True

albums_by_date = sorted(date_added.keys(), key=lambda a: date_added[a])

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
