#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

from html.parser import HTMLParser
import math
import os
import re
import urllib3

def count_digits(num):
    return math.ceil(math.log10(num))

script_path = os.path.abspath(__file__)
folder_name = input('Enter folder name: ')
folder = os.path.join(os.path.split(script_path)[0], folder_name)

def relative_path(path):
    return os.path.join(folder, path)

try:
    os.mkdir(folder)
except FileExistsError:
    pass
album_url = input('Enter album URL: ')
game_directory = album_url[album_url.rindex('/', 0, -11)+1:-11]
http = urllib3.PoolManager()
album_page = http.request('GET', album_url).data.decode('iso-8859-1')
matches = re.findall(r'<tr>(?:.|\n)+?\d\d - (.+?)<(?:.|\n)+?id=.+?/.+?/cd(\d+)/(\d+)', album_page)
global_track_number = 1
track_number_length = count_digits(len(matches))
parser = HTMLParser()
for song_name, disk_number, track_number in matches:
    song_name = parser.unescape(song_name)
    print('Downloading "{}"... '.format(song_name), end='', flush=True)
    filename = '{} {}.mp3'.format(
            str(global_track_number).zfill(track_number_length), song_name.replace('/', ':'))
    with open(relative_path(filename), 'wb') as f:
        mp3_url = 'http://www.ffextreme.com/media/{}/music/mp3/cd{}/{}.mp3'.format(
                game_directory, disk_number, str(track_number).zfill(2))
        f.write(http.request('GET', mp3_url).data)
    print('done.')
    global_track_number += 1
