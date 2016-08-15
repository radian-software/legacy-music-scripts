#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import os
import random
import re
import subprocess
import sys

def replace_several(s, from_strs, to_strs):
    for from_str, to_str in zip(from_strs, to_strs):
        s = s.replace(from_str, to_str)
    return s

script_path = os.path.abspath(__file__)
folder = os.path.join(os.path.split(script_path)[0], 'winamp_output')
filenames = os.listdir(folder)
mp3_filenames = []
m3u_filename = None
for filename in filenames:
    if re.match(r'.+\.mp3', filename):
        mp3_filenames.append(filename)
    elif re.match(r'.+\.m3u8?', filename):
        if m3u_filename:
            print('Error: found more than one M3U file in winamp_output.')
            sys.exit(1)
        else:
            m3u_filename = filename
if not m3u_filename:
    print('Error: couldn\'t find an M3U file in winamp_output.')
    sys.exit(1)
with open(os.path.join(folder, m3u_filename), 'r') as f:
    contents = f.read()
    track_names = re.findall(r'#EXTINF:\d+,(.+)', contents)
    for i in range(len(track_names)):
        unused = True
        for j in range(i):
            if track_names[i] == track_names[j]:
                unused = False
                break
        if not unused:
            count = 0
            while True:
                new_track_name = '{}-{}'.format(track_names[i], count)
                for j in range(i):
                    if new_track_name == track_names[j]:
                        break
                else:
                    break
                count += 1
            track_names[i] = new_track_name
    extension = input('Enter music file extension: ') or 'spc'
    song_filenames = re.findall(r'.+?winamp_input\\(.+)\.{}'.format(extension), contents)
while True:
    user_input = input('Use filenames (e.g. "{}") or track names (e.g. "{}")? '.format(
        song_filenames[0], track_names[0]))
    if not user_input or user_input[0] in 'tT':
        song_names = track_names
        break
    elif user_input[0] in 'fF':
        song_names = song_filenames
        break
    elif user_input[0] in 'mM':
        print('Filename | Track name')
        pairs = list(zip(song_filenames, track_names))
        random.shuffle(pairs)
        for song_filename, track_name in pairs[:10]:
            print('{} | {}'.format(song_filename, track_name))
    else:
        print('Invalid response. Please enter \'filenames\' or \'track names\' to continue, or \'more\' to see more examples.')
for song_name in song_names:
    print(song_name)
song_name_regex = input('Enter song name regex: ') or '(.+)'
album_name = input('Enter album name: ')
for mp3_filename in mp3_filenames:
    for index, (track_name, song_name) in enumerate(zip(track_names, song_names)):
        if mp3_filename == replace_several('{}.mp3'.format(track_name), ':/?', '_-.'):
            subprocess.run([
                'mid3v2',
                '--album=' + album_name,
                '--song=' + re.match(song_name_regex, song_name).group(1),
                '--track=' + str(index + 1),
                os.path.join(folder, mp3_filename)],
                stdout=subprocess.DEVNULL)
            break
    else:
        print('Error: couldn\'t find an entry for "{}" in the M3U file.'.format(mp3_filename))
        sys.exit(1)
