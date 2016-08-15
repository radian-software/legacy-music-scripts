#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import re
import subprocess
import urllib3

http = urllib3.PoolManager()
video_url = 'https://www.youtube.com/watch?v=FzXuyzrMxow'
video_page = http.request('GET', video_url).data.decode('utf-8')
songs = re.findall(r'> - (.+?)<', video_page)
assert len(songs) == 70
tags = ['[@t={}]'.format(song) for song in songs[1:]]
tags.insert(0, '%[@a=Sony,@b=The Legend of Dragoon,@y=1999,@N=1,@t={}]'.format(songs[0]))
filename = input('Enter path to MP3 file: ')
subprocess.run([
    'mp3splt',
    '-g',
    '\'"{}"\''.format(''.join(tags)),
    '-s',
    '-p',
    'nt=70',
    filename])
