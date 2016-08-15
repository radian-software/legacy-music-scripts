#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import os
import re
import subprocess
import sys

def levenshtein(s1, s2):
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]

def parse_track(track):
    track = track.replace('_', ' ')
    dashes = track.count(' - ')
    if dashes == 0:
        print('Error: "{}" has no dash delimiter.'.format(track))
        sys.exit(1)
    else:
        if dashes == 1:
            index = track.index(' - ')
        else:
            indices = [m.start() for m in re.finditer(' - ', track)]
            index = indices[int(input('Enter index of dash delimiter (0-{}) for "{}": '.format(len(indices)-1, track)))]
        return {'artist' : track[:index], 'title' : track[index+3:]}

def close_enough(track1, track2):
    return track1 and track2 \
            and track1['title'].lower() == track2['title'].lower() \
            and track1['artist'].lower() == track2['artist'].lower()

def tag_track(filename, track_num):
    subprocess.run([
        'mid3v2',
        '--track=' + str(track_num),
        filename],
        stdout=subprocess.DEVNULL)

with open(input('Enter tracklist file: '), 'r') as f:
    lines = f.read().split('\n')
line1 = lines.index('-- Additional tracks that are present in the module/MP3 packs due to not fitting in the video')
line2 = lines.index('-- Note(s)')
line3 = lines.index('-- Tracklist')
additional_tracks = lines[line1+2:line2-2]
tracks = lines[line3+2:]

for i, additional_track in enumerate(additional_tracks):
    additional_tracks[i] = parse_track(additional_track)
for i, track in enumerate(tracks):
    if len(track) < 11:
        print('Error: "{}" is not long enough.'.format(track))
        sys.exit(1)
    else:
        tracks[i] = parse_track(track[11:])

folder = input('Enter chiptune directory: ')
chiptunes = []
for filename in os.listdir(folder):
    chiptune = parse_track(filename[:-4])
    chiptune['filename'] = filename
    chiptunes.append(chiptune)
i = 0
while True:
    if i == len(chiptunes):
        break
    elif i > len(chiptunes):
        print('Error: An internal error occurred.')
        sys.exit(1)
    chiptune = chiptunes[i]
    for j, additional_track in enumerate(additional_tracks):
        if close_enough(additional_track, chiptune):
            chiptunes.pop(i)
            additional_tracks[j] = None
            break
    else:
        for j, track in enumerate(tracks):
            if close_enough(track, chiptune):
                chiptunes.pop(i)
                tracks[j] = None
                tag_track(os.path.join(folder, chiptune['filename']), j + 1)
                break
        else:
            i += 1
i = 0
while True:
    if i == len(chiptunes):
        break
    elif i > len(chiptunes):
        print('Error: An internal error occurred.')
        sys.exit(1)
    chiptune = chiptunes[i]
    all_tracks = additional_tracks + tracks
    distances = [levenshtein(track['title'], chiptune['title']) + levenshtein(track['artist'], chiptune['artist'])
            if track else 999
            for track in all_tracks]
    distance = min(distances)
    j = distances.index(distance)
    track = all_tracks[j]
    do_tag = distance <= 2
    if not do_tag:
        user_input = input('Does {} match {}? '.format(*
            ['"{}"'.format(s) for s in [track['title'], chiptune['title']]] if track['artist'] == chiptune['artist'] else
            ['"{}"'.format(s) for s in [track['artist'], chiptune['artist']]] if track['title'] == chiptune['title'] else
            ['"{}" by "{}"'.format(*s) for s in [[track['title'], track['artist']], [chiptune['title'], chiptune['artist']]]]))
        do_tag = user_input and user_input[0] in 'yY'
    if do_tag:
        if j < len(additional_tracks):
            chiptunes.pop(i)
            additional_tracks[j] = None
        else:
            chiptunes.pop(i)
            tracks[j - len(additional_tracks)] = None
            tag_track(os.path.join(folder, chiptune['filename']), j - len(additional_tracks) + 1)
    else:
        i += 1
i = 0
while chiptunes:
    i %= len(chiptunes)
    chiptune = chiptunes[i]
    print('Which of the following matches "{}" by "{}"?'.format(chiptune['title'], chiptune['artist']))
    for j, track in enumerate(additional_tracks + tracks):
        if track:
            print('{}. "{}" by "{}"'.format(j + 1, track['title'], track['artist']))
    user_input = input('Match: ')
    if user_input:
        j = int(user_input) - 1
    else:
        i += 1
        continue
    if j < len(additional_tracks):
        chiptunes.pop(i)
        additional_tracks[j] = None
    else:
        chiptunes.pop(i)
        tracks[j - len(additional_tracks)] = None
        tag_track(os.path.join(folder, chiptune['filename']), j - len(additional_tracks) + 1)
