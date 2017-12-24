#!/usr/bin/env python3


import certifi
import math
import os
import re
import sys
import urllib3

args = sys.argv[1:]

def usage_and_exit():
    print('usage: ./kh.py <OUTPUT-DIR> <ALBUM-URL> [--add-track-numbers]', file=sys.stderr)
    sys.exit(1)

if len(args) < 2 or len(args) > 3:
    usage_and_exit()

if len(args) == 3 and args[-1] != '--add-track-numbers':
    usage_and_exit()

def count_digits(num):
    if num > 0:
        return math.ceil(math.log10(num))
    else:
        return None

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
http = urllib3.PoolManager(cert_reqs='CERT_REQUIRED', ca_certs=certifi.where())
print('GET ' + album_url)
album_page = http.request('GET', album_url).data.decode('utf-8')
matches = re.findall('<td.*?><a href="(.+?\.mp3)">(.+?)</a></td>', album_page)
if not matches:
    print('could not parse album page', file=sys.stderr)
    with open('kh-error.log', 'w') as f:
        f.write(album_page)
    print('wrote html to kh-error.log')
    sys.exit(1)
track_number = 1
track_number_length = count_digits(len(matches))
add_track_numbers = len(args) == 3
for song_url, filename_root in matches:
    if song_url.startswith('/'):
        song_url = 'https://downloads.khinsider.com' + song_url
    filename = filename_root + '.mp3'
    print('GET ' + song_url)
    song_page = http.request('GET', song_url).data.decode('utf-8')
    mp3_url = re.search('href="(.+?\.mp3)"', song_page).group(1)
    track_number_prefix = ((str(track_number).zfill(track_number_length) + ' ')
                           if add_track_numbers else '')
    fname = relative_path(track_number_prefix + filename)
    print('GET ' + mp3_url)
    print('  => ' + fname)
    with open(fname, 'wb') as f:
        f.write(http.request('GET', mp3_url).data)
    track_number += 1
