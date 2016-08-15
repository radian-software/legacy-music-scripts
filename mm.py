#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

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
    return folder + '/' + path

try:
    os.mkdir(folder)
except FileExistsError:
    pass
album_url = input('Enter album URL: ')
http = urllib3.PoolManager()
album_page = http.request('GET', album_url).data.decode('iso-8859-1')
matches = re.findall('<td.+?<a href="\./(.+?\.mp3)">(.+?\.mp3)', album_page)
for relative_mp3_url, filename in matches:
    print('Downloading "{}"... '.format(filename[:-4]), end='', flush=True)
    mp3_url = 'http://mariomedia.net/music/{}'.format(relative_mp3_url).replace(' ', '%20')
    with open(relative_path(filename), 'wb') as f:
        f.write(http.request('GET', mp3_url).data)
    print('done.')
