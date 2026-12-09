"""Reject noncanonical pronunciation queues before building the public handbook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'assets/pronunciation-canvas/profile.json'


def value_after(code, marker):
    return json.JSONDecoder().raw_decode(code[code.index(marker) + len(marker):])[0]


def verify_canvas(page, index, profile, chapters):
    code = page.read_text(encoding='utf-8')
    episodes = value_after(code, 'const allEpisodes = ')
    shared = value_after(code, 'const sharedTurn = ')
    review = value_after(code, 'const sharedReview = ')
    if not chapters or [episode['chapter'] for episode in episodes] != chapters:
        raise ValueError(f'{page.name}: missing, duplicated or out-of-order units')
    if len(episodes) * profile['items_per_unit'] > profile['max_items_per_html']:
        raise ValueError(f'{page.name}: exceeds the HTML item limit')
    if re.search(r'<iframe\b|window\.open\s*\(', code, re.I):
        raise ValueError(f'{page.name}: use one self-contained Canvas queue')
    required = (
        'let originalEpisode = allEpisodes[0]', 'all-chapters-start', 'all-chapters-zips', 'all-chapters-status',
        'if(doneChapters.has(ep.chapter))continue', 'if(stopAfterChapter)break', 'await generateThenPackage()',
        'if(!result||!result.complete)', 'link.href=zipResultUrl', 'doneChapters.add(ep.chapter)',
        f"schema:'{profile['zip_schema']}',chapter:originalEpisode.chapter", 'await makeStoredZip(files)',
        "createElement('details')", 'originalEpisode=ep',
    )
    for marker in required:
        if marker not in code:
            raise ValueError(f'{page.name}: reference queue is missing {marker}')

    all_names = set()
    for episode in episodes:
        chapter = episode['chapter']
        group = index[str(chapter)]
        turns = [dict(shared, **entry) for scene in episode['scenes'] for entry in scene['segments']]
        if (episode['execution_mode'] != 'canvas-host' or episode['language'] != profile['language'] or
                set(episode['voices'].values()) != {profile['voice']} or
                len(turns) != profile['items_per_unit'] or len(turns) != len(group['entries'])):
            raise ValueError(f'{page.name}: chapter {chapter} profile or item count differs')
        for turn, row in zip(turns, group['entries'], strict=True):
            filename = Path(turn['filename']).with_suffix('.mp3').name
            text_hash = sha256(turn['text'].encode('utf-8')).hexdigest()
            turn_review = {**review, **turn['review']}
            if (filename != row['filename'] or not filename.startswith(group['stem'] + '_') or filename in all_names or
                    turn['text'] != row['text'] or text_hash != row['text_sha256'] or
                    turn['voice'] != profile['voice'] or row['voice'] != profile['voice'] or
                    turn['kind'] != 'narration' or turn['performance']['audio_effect'] != 'dry' or
                    any(turn_review.get(key) != 'confirmed' for key in ('attribution', 'classification', 'performance'))):
                raise ValueError(f'{page.name}: index or pronunciation settings mismatch: {filename}')
            all_names.add(filename)
    return len(all_names)


def verify_public_templates():
    profile = json.loads(PROFILE.read_text(encoding='utf-8'))
    folder = PROFILE.parent
    index = json.loads((folder / 'mp3-index.json').read_text(encoding='utf-8'))
    for template in profile['templates']:
        chapters = list(range(template['first_unit'], template['last_unit'] + 1))
        count = verify_canvas(folder / template['file'], index, profile, chapters)
        print(f'PASS {template["file"]}: {len(chapters)} units, {count} {profile["voice"]} expressions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-official', action='store_true', help='Verify the two published workbook templates')
    parser.parse_args()
    verify_public_templates()
