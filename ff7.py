#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import os
import re
import subprocess
import urllib3

script_path = os.path.abspath(__file__)
folder_name = 'ff7'
folder = os.path.join(os.path.split(script_path)[0], folder_name)
os.makedirs(folder, exist_ok=True)

def relative_path(path):
    return os.path.join(folder, path)

http = urllib3.PoolManager()

album_url = 'http://finalfantasy.wikia.com/wiki/Final_Fantasy_VII:_Original_Soundtrack'
album_page = http.request('GET', album_url).data.decode('utf-8')
songs = re.findall(r'<b>"(.+?)" ?<', album_page)
for i, match in enumerate(songs):
    for link, replacement in re.findall(r'(<a .+?>(.+?)</a>)', match):
        match = match.replace(link, replacement)
    songs[i] = match

album_url = 'http://www.ffmages.com/final-fantasy-vii/original-soundtrack/'
album_page = http.request('GET', album_url).data.decode('utf-8')
matches = re.findall(r'<a href="(/ffvii/ost/.+?)">', album_page)
disk_lengths = [23, 21, 23, 18]
track = 1
disk = 1
for abs_track, match in enumerate(matches):
    if track > disk_lengths[0]:
        track = 1
        disk += 1
        disk_lengths.pop(0)
    filename = '{} {}.mp3'.format(str(abs_track + 1).zfill(2), songs[abs_track].replace('/', ':'))
    filepath = relative_path(filename)
    print('Downloading "{}"... '.format(songs[abs_track]), end='', flush=True)
    with open(relative_path(filename), 'wb') as f:
        mp3_url = 'http://www.ffmages.com' + match
        f.write(http.request('GET', mp3_url).data)
    subprocess.run([
        'mid3v2',
        '--song=' + songs[abs_track],
        '--artist=Square',
        '--album=Final Fantasy VII',
        '--TCOM', 'Nobuo Uematsu',
        '--year=1997',
        '--track={}/{}'.format(abs_track + 1, 85),
        '--TPOS', '{}/{}'.format(disk, 4),
        filepath],
        stdout=subprocess.DEVNULL)
    print('done.')
    track += 1
