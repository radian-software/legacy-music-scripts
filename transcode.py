#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

import os
import re
import subprocess

folder = input('Enter music directory: ')
files = [filename for filename in os.listdir(folder) if filename.endswith('.mp3')]
subprocess.run([
    'mkdir',
    os.path.join(folder, '__old__')])
for filename in files:
    print('Processing ' + filename)
    new_filename = os.path.join(folder, filename)
    old_filename = os.path.join(folder, '__old__', filename)
    subprocess.run([
        'mv',
        new_filename,
        old_filename])
    subprocess.run([
        'lame',
        old_filename,
        new_filename])
