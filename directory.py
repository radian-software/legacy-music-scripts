#!/Library/Frameworks/Python.framework/Versions/3.5/bin/python3

from glob import glob
import re
import os
import pickle
import subprocess
import sys
import traceback

def get_representative_song_filenames(music_folder):
    l = []
    for x in os.walk(music_folder):
        g = glob(os.path.join(x[0], '*.mp3'))
        if g: l.append(g[0])
    return l

def fix_newlines(regex):
    return regex.replace(r'\n', r'(?:\r\n?|\n)')

def get_match(l, regex=r'(.+)'):
    regex = fix_newlines(regex)
    if l:
        matches = []
        for s in l:
            match = re.fullmatch(regex, s)
            if match:
                matches.append(match.group(1))
        assert len(matches) == 1, 'Exactly one element in ' + str(l) + ' should match regex /' + regex + '/'
        return matches[0]
    return

def demarcate(s):
    return '\n'.join(map(lambda x: '^' + x + '$', re.split(fix_newlines(r'\n'), s)))

def get_tags(song_filename):
    output = subprocess.run(['mid3v2', song_filename], stdout=subprocess.PIPE).stdout.decode(sys.stdout.encoding)[:-2]
    tag_tuples = re.findall(fix_newlines(r'([A-Z0-9]{4})=(.+(?:\n(?:.{0-4}$|....[^=].*))*)'), output)
    tags = {}
    for tag, value in tag_tuples:
        if tag in tags:
            tags[tag].append(value)
        else:
            tags[tag] = [value]
    try:
        title = get_match(tags.get('TIT2'))
        artist = get_match(tags.get('TPE1'))
        album = get_match(tags.get('TALB'))
        album_artist = get_match(tags.get('TPE2'))
        composer = get_match(tags.get('TCOM'))
        tags = {'title': title,
                'title_sort_as': get_match(tags.get('TSOT')) or title,
                'artist': artist,
                'artist_sort_as': get_match(tags.get('TSOP')) or artist,
                'album': album,
                'album_sort_as': get_match(tags.get('TSOA')) or album,
                'album_artist': album_artist or artist,
                'album_artist_sort_as': get_match(tags.get('TSO2')) or album_artist or artist,
                'composer': composer,
                'composer_sort_as': get_match(tags.get('TSOC')) or composer,
                'year': get_match(tags.get('TYER') or tags.get('TDRC'), r'(\d\d\d\d)(?: / \d\d\d\d)?'),
                'track': get_match(tags.get('TRCK')),
                'disk': get_match(tags.get('TPOS')),
                'comment': get_match(tags.get('COMM'), r'=eng=((?:.|\n)+)')}
        assert tags['title'], 'Track does not have a title'
        assert tags['title_sort_as'], 'Track does not have a sort-as title'
        assert tags['artist'], 'Track does not have an artist'
        assert tags['artist_sort_as'], 'Track does not have a sort-as artist'
        assert tags['album_artist'], 'Track does not have an album artist'
        assert tags['album_artist_sort_as'], 'Track does not have a sort-as album artist'
        assert tags['album'], 'Track does not have an album'
        assert tags['album_sort_as'], 'Track does not have a sort-as album'
        assert tags['year'], 'Track does not have a year'
        assert re.fullmatch(r'\d\d\d\d(?: / \d\d\d\d)?', tags['year']), 'Year is improperly formatted'
        tags['year'] = int(tags['year'][:4])
        if tags['track']:
            match = re.fullmatch(r'(\d+)/(\d+)', tags['track'])
            assert match, 'Track is improperly formatted'
            tags['track'] = int(match.group(1))
            tags['track_count'] = int(match.group(2))
        else:
            tags['track_count'] = None
        assert tags['disk'], 'Track does not have a disk'
        match = re.fullmatch(r'(\d+)/(\d+)', tags['disk'])
        assert match, 'Disk is improperly formatted'
        tags['disk'] = int(match.group(1))
        tags['disk_count'] = int(match.group(2))
        assert tags['comment'], 'Track is missing comment'
        lines = re.split(fix_newlines(r'\n'), tags['comment'])
        assert len(lines) >= 2, 'Comment has less than two lines'
        tags['tags'] = lines[0].split('\\')[1:-1]
        for comment_tag in tags['tags']:
            assert comment_tag in [
                    'Free', 'Paid', 'Pirated', 'Artwork', 'Copyedited',
                    'Renamed', 'Reordered', 'Combined', 'Trimmed', 'Transcoded',
                    'Tag2'], 'Comment contains invalid tag'
        assert len(set(tags['tags'])) == len(tags['tags']), 'Comment contains duplicate tag'
        count = sum([1 for x in tags['tags'] if x in ['Free', 'Paid', 'Pirated']])
        assert count == 1, 'Comment does not contain exactly one of <Free>, <Paid>, <Pirated>)'
        assert 'Tag2' in tags['tags'], 'Comment does not contain <Tag2>'
        tags['sources'] = []
        tags['tracklist'] = None
        for line in lines[1:]:
            match = re.fullmatch(r'(Source|Tracklist): (https?://.+|CD)', line)
            assert match, 'Additional comment line is improperly formatted'
            if match.group(1) == 'Source':
                tags['sources'].append(match.group(2))
            elif match.group(1) == 'Tracklist':
                assert not tags['tracklist'], 'Comment contains multiple tracklists'
                tags['tracklist'] = match.group(2)
            else:
                assert False
        del tags['comment']
    except AssertionError:
        print(demarcate(song_filename))
        print(demarcate(output))
        raise
    return tags

def get_song_filenames(music_folder):
    return [y for x in os.walk(music_folder) for y in glob(os.path.join(x[0], '*.mp3'))]

def artist_and_album(path):
    x = os.path.split(os.path.split(path)[0])
    return os.path.split(x[0])[1] + '/' + x[1]

def partition_by_album(songs):
    albums = []
    i = 0
    while True:
        if i < len(songs):
            album_name = songs[i]['album']
            album = [songs[i]]
            while True:
                i += 1
                if i < len(songs):
                    if album_name == songs[i]['album']:
                        album.append(songs[i])
                    else:
                        break
                else:
                    break
            album.sort(key=lambda song: [song['disk'], not song['track'], song['track'], song['title_sort_as'].lower()])
            albums.append(album)
        else:
            break
    return albums

def require_same(songs, attribute, error=True):
    test = songs[0][attribute]
    for song in songs[1:]:
        if song[attribute] != test:
            if error:
                print(songs[0])
                print(song)
                assert False, 'Inconsistent tag ({})'.format(attribute)
            else:
                return False
    return True

invariant_tags = [
        'album', 'album_sort_as', 'album_artist', 'album_artist_sort_as',
        'disk_count', 'tags', 'sources', 'tracklist']

allowed_invariant_tags = [
        'artist', 'artist_sort_as', 'composer', 'composer_sort_as', 'year']

def make_album(songs):
    for tag in invariant_tags:
        require_same(songs, tag)
    for index, song in enumerate(songs):
        if song['track'] and song['track'] != index + 1:
            print(song)
            assert False, 'Incorrect track number (should be {} or absent)'.format(index + 1)
    for song in songs:
        if song['track'] and song['track_count'] != len(songs):
            print(song)
            assert False, 'Incorrect track count (should be {})'.format(len(songs))
    disk = 1
    for index, song in enumerate(songs):
        if song['disk'] < disk:
            if index != 0:
                print(songs[index - 1])
            print(song)
            assert False, 'Disk number decreased'
        elif song['disk'] > song['disk_count']:
            print(song)
            assert False, 'Disk number greater than disk count ({})'.format(song['disk_count'])
        else:
            disk = song['disk']
    if disk != songs[0]['disk_count']:
        print(songs[-1])
        assert False, 'Not enough disks (need {})'.format(songs[0]['disk_count'])
    album = {}
    album['track_count'] = len(songs)
    for song in songs:
        del song['track_count']
    for tag in invariant_tags:
        album[tag] = songs[0][tag]
        for song in songs:
            del song[tag]
    for tag in allowed_invariant_tags:
        if require_same(songs, tag, error=False):
            album[tag] = songs[0][tag]
            for song in songs:
                del song[tag]
    album['songs'] = songs
    return album

introduction = '''\
Radon Rosborough's iTunes Library
Generated by directory.py

-- Tools --
* CrossOver (https://www.codeweavers.com/)
  * foobar2000 (https://www.foobar2000.org/)
    - set ID3 tags of specific song
    - set ID3 tags of multiple songs
    - set sequential track numbers
    - copy filenames to track names
  * Winamp (http://www.winamp.com/)
    * Alpha-II SPC Player (http://www.alpha-ii.com/Download/Main.html#SNESAmp)
      > (set "Title Formatting" to "%2")
      - read from SPC files
    * Lame MP3 Writer (http://out-lame.sourceforge.net/)
      - write to MP3 files
* Doug's AppleScripts for iTunes (http://dougscripts.com/itunes/index.php)
  * Albumize Selection (http://dougscripts.com/itunes/scripts/ss.php?sp=albumizeselection)
    - set sequential track numbers
  * Filenames to Song Names (http://dougscripts.com/itunes/scripts/ss.php?sp=filenamestosongnames)
    - copy filenames to track names
* iTunes
  - set ID3 tags of specific song
  - set ID3 tags of multiple songs
* Python scripts
  > (required software)
    > Python 2.7 (https://www.python.org/downloads/)
    > Python 3.5 (https://www.python.org/downloads/)
    > lame (http://lame.sourceforge.net/download.php)
    > mid3v2 (https://bitbucket.org/lazka/mutagen/downloads)
    > mp3splt (brew install mp3splt)
  * albw.py
    > (download "A Link Between Worlds")
    - split "A Link Between Worlds" into separate tracks
    - download track information from zeldawiki.org
    - set ID3 tags
  * cc.py
    > (download "Chiptune Compilation")
    > (download tracklist file)
    - parse tracklist file
    - disambiguate dash delimiters
    - match track names with MP3 files
    - set ID3 tags
  * directory.py
    > (clean music library tags)
    - validate music library tags
    - generate this file
  * ff.py
    - bulk download files from ffextreme.com
  * ff7.py
    - download "Final Fantasy VII"
    - download track information from finalfantasy.wikia.com
    - set ID3 tags
  * kh.py
    - bulk download files from khinsider.com
  * mm.py
    - bulk download files from mariomedia.net
  * spc.py
    > (download SPC soundtrack)
    > (convert to MP3 with Winamp)
    > (save M3U playlist with Winamp)
    > (place MP3s and M3U in "winamp_output" folder)
    - use either filenames or ID666 tags as track names (type 'm' to see more examples)
    - trim track numbers from track names with regex (optional)
    - set ID3 tags
  * tlod.py
    > (download "The Legend of Dragoon")
    - split "The Legend of Dragoon" into separate tracks
    - download track information from video description
    - set ID3 tags
  * transcode.py
    > (download corrupted soundtrack)
    - move files to "__old__" subdirectory
    - use lame to reencode the MP3s into the original directory
* YouTube to MP3
  - download audio of YouTube video as MP3
  - download audio of YouTube videos in playlist as MP3s
  - add to iTunes playlist (optional)'''

def album_description(album):
    lines = []
    heading = '"' + album['album'] + '"' + ' by ' + (album.get('artist') or album['album_artist'])
    divider = '+' + '-' * (len(heading) + 2) + '+'
    lines.append(divider)
    lines.append('| ' + heading + ' |')
    lines.append(divider)
    lines.append('')
    lines.append('Album: ' + album['album'])
    lines.append('Album artist: ' + album['album_artist'])
    if 'artist' in album:
        lines.append('Artist: ' + album['artist'])
    if album.get('composer'):
        lines.append('Composer: ' + album['composer'])
    lines.append('Disk count: ' + str(album['disk_count']))
    lines.append('Track count: ' + str(album['track_count']))
    if 'year' in album:
        lines.append('Year: ' + str(album['year']))
    lines.append('')
    for tag in album['tags']:
        if tag == 'Free':
            lines.append('Free (available for free from the author)')
        elif tag == 'Paid':
            lines.append('Paid (available for purchase from the author)')
        elif tag == 'Pirated':
            lines.append('Pirated (not available for purchase from the author, or downloaded illegaly)')
        elif tag == 'Artwork':
            lines.append('Artwork (custom album artwork added)')
        elif tag == 'Copyedited':
            lines.append('Copyedited (formatting of track names changed)')
        elif tag == 'Renamed':
            lines.append('Renamed (track names changed)')
        elif tag == 'Reordered':
            lines.append('Reordered (track numbers changed)')
        elif tag == 'Combined':
            lines.append('Combined (assembled from multiple downloads)')
        elif tag == 'Trimmed':
            lines.append('Trimmed (some tracks removed)')
        elif tag == 'Transcoded':
            lines.append('Transcoded (reencoded to fix corrupted playback)')
        elif tag != 'Tag2':
            assert False
    lines.append('')
    for source in album['sources']:
        lines.append('Source: ' + source)
    if album['tracklist']:
        lines.append('Tracklist: ' + album['tracklist'])
    lines.append('')
    disk = 0
    for song in album['songs']:
        if song['disk'] > disk:
            if disk != 0:
                lines.append('|     ')
            lines.append('+----+' + (' Disk ' + str(song['disk']) if album['disk_count'] > 1 else ''))
            lines.append('|     ')
            disk = song['disk']
        lines.append('| {:>5}{}{}{}'.format(
            str(song['track']) + '. ' if song['track'] else '',
            '"' + song['title'] + '"',
            ' by ' + song['artist'] if 'artist' in song else '',
            ' (composed by ' + song['composer'] + ')' if song.get('composer') and song['composer'] != song.get('artist') else ''))
    lines.append('|     ')
    lines.append('+----+')
    return '\n'.join(lines)

music_folder = '/Users/raxod502/Desktop/iTunes/Music'
if not os.path.isdir(music_folder):
    music_folder = input('Enter music folder: ')
    assert os.path.isdir(music_folder)

script_path = os.path.abspath(__file__)
directory_file = os.path.join(os.path.split(script_path)[0], 'directory.txt')

if '--read-cache' in sys.argv[1:]:
    print('==> READING CACHE')
    with open('/Users/raxod502/Desktop/iTunes/scripts/directory-cache.txt', 'rb') as f:
        songs = pickle.load(f)
else:
    print('==> RUNNING PRELIMINARY SCAN')
    for song_filename in get_representative_song_filenames(music_folder):
        get_tags(song_filename)
    print('==> SCANNING MUSIC LIBRARY')
    songs = []
    last_album = None
    for song_filename in get_song_filenames(music_folder):
        current_album = artist_and_album(song_filename)
        if last_album != current_album:
            last_album = current_album
            print('Processing folder "{}"'.format(current_album))
        songs.append(get_tags(song_filename))
if '--write-cache' in sys.argv[1:]:
    print('==> WRITING CACHE')
    with open('/Users/raxod502/Desktop/iTunes/scripts/directory-cache.txt', 'wb') as f:
        pickle.dump(songs, f)
print('==> VALIDATING ALBUMS')
albums = []
for album_songs in partition_by_album(songs):
    albums.append(make_album(album_songs))
albums.sort(key=lambda album: [album['album_artist_sort_as'].lower(), album['album_sort_as'].lower()])
print('==> CREATING DIRECTORY')
with open(directory_file, 'w') as f:
    f.write(introduction + '\n\n' + '\n\n'.join(map(album_description, albums)))
