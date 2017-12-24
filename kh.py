#!/usr/bin/env python3


import math
import os
import re
import sys
import urllib3

args = sys.argv[1:]

if len(args) != 2:
    print('usage: ./kh.py <OUTPUT-DIR> <ALBUM-URL>', file=sys.stderr)
    sys.exit(1)

def count_digits(num):
    return math.ceil(math.log10(num))

script_path = os.path.abspath(__file__)
folder_name = args[0]
folder = os.path.join(os.path.split(script_path)[0], folder_name)
folder = script_path[:script_path.rindex('/')] + '/' + folder_name

def relative_path(path):
    return folder + '/' + path

try:
    os.mkdir(folder)
except FileExistsError:
    pass
album_url = args[1]
http = urllib3.PoolManager()
album_page = http.request('GET', album_url).data.decode('utf-8')
matches = re.findall('<td><a href="(.+?\.mp3)">(.+?\.mp3)</a></td>', album_page)
track_number = 1
track_number_length = count_digits(len(matches))
while True:
    user_input = input('Add track numbers? ')
    if not user_input or user_input[0] in 'nN':
        add_track_numbers = False
        break
    elif user_input[0] in 'yY':
        add_track_numbers = True
        break
    else:
        print('Invalid response. Please enter \'yes\' or \'no\'.')
for song_url, filename in matches:
    print('Downloading "' + filename[:-4] + '"... ', end='', flush=True)
    song_page = http.request('GET', song_url).data.decode('utf-8')
    mp3_url = re.search('href="(.+?\.mp3)"', song_page).group(1)
    track_number_prefix = ((str(track_number).zfill(track_number_length) + ' ')
                           if add_track_numbers else '')
    with open(relative_path(track_number_prefix + filename), 'wb') as f:
        f.write(http.request('GET', mp3_url).data)
    print('done.')
    track_number += 1
