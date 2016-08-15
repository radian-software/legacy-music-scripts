#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import re
import subprocess
import urllib3

http = urllib3.PoolManager()
album_url = 'http://zeldawiki.org/The_Legend_of_Zelda:_A_Link_Between_Worlds_Original_Soundtrack'
album_page = http.request('GET', album_url).data.decode('utf-8')
songs = re.findall(r'<td>\d+ </td>\n<td> (.+?) </td>', album_page)
assert len(songs) == 105
tags = ['[@t={}]'.format(song) for song in songs[1:]]
tags.insert(0, '%[@a=Nintendo,@b=A Link Between Worlds,@y=2013,@N=1,@t={}]'.format(songs[0]))
filename = input('Enter path to MP3 file: ')
subprocess.run([
    'mp3splt',
    '-g',
    '\'"{}"\''.format(''.join(tags)),
    '-s',
    '-p',
    'nt=105',
    filename])
