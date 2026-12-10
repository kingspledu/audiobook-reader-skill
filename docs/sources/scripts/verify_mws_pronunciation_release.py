"""Verify the published My Weird School release and optionally recover its C25 input."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import urlopen
from zipfile import ZipFile


ASSETS = Path(__file__).resolve().parents[1] / 'assets/pronunciation-canvas/my-weird-school'
BASE_URL = 'https://kingspledu.github.io/word-listening/'


def get(relative):
    with urlopen(BASE_URL + relative, timeout=20) as response:
        return response.read()


def embedded(html, name):
    found = re.search(rf'<script type="application/json" id="{name}">(.*?)</script>', html, re.S)
    if not found:
        raise ValueError(f'Cannot find #{name}')
    return json.loads(found[1])


def verify_page(receipt, library, index):
    page = get('myweirdschool0203.html?release=' + receipt['commit'][:12]).decode('utf-8')
    if embedded(page, 'libraryData') != library:
        raise ValueError('The live learning library differs from the frozen source.')
    mapping = embedded(page, 'mp3Data')
    paths, fallback = [], []
    for chapter in index.values():
        current = mapping[chapter['lesson_id']]
        for order, row in enumerate(chapter['entries']):
            path = current[str(row['test'])][row['item'] - 1]
            if path is None:
                fallback.append({'lesson_id': chapter['lesson_id'], 'test': row['test'], 'item': row['item'], 'text': row['text']})
            elif path == 'audio/my-weird-school/v1/' + row['filename']:
                paths.append(path)
            else:
                raise ValueError(f'Wrong audio mapping: {chapter["stem"]} order {order}')
    if fallback != receipt['browser_tts'] or set(paths) != set(receipt['mp3_sha256']) or len(paths) != len(set(paths)):
        raise ValueError('Live file coverage differs from the release receipt.')
    return paths


def read_checked_clip(path, receipt):
    data = get(path)
    if sha256(data).hexdigest() != receipt['mp3_sha256'][path]:
        raise ValueError(f'Published MP3 hash differs: {path}')
    return data


def restore_partial(directory, receipt):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / 'MWS_C25_V01_PARTIAL_MP3.zip'
    stems = [f'MWS_C25_V01_MP3_INDEX.{ext}' for ext in ('json', 'csv')]
    manifest = json.loads((ASSETS / stems[0]).read_text(encoding='utf-8'))
    original_clips = [(row['filename'], read_checked_clip('audio/my-weird-school/v1/' + row['filename'], receipt))
                      for row in manifest['segments']]
    with ZipFile(target, 'x') as archive:
        for filename, data in original_clips:
            archive.writestr(filename, data)
        for name in stems:
            archive.writestr(name, (ASSETS / name).read_bytes())
    print(f'Restored {target.name}: same 18 MP3s and both indexes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore-c25-dir', type=Path, help='Rebuild the input from the public MP3s and original indexes')
    args = parser.parse_args()
    receipt, library, index = [json.loads((ASSETS / name).read_text(encoding='utf-8')) for name in
                               ('release-verification.json', 'listening-library.json', 'mp3-index.json')]
    paths = verify_page(receipt, library, index)
    if args.restore_c25_dir:
        restore_partial(args.restore_c25_dir, receipt)
    else:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for _ in pool.map(lambda path: read_checked_clip(path, receipt), paths):
                pass
        print(f'PASS {len(paths)} published MP3s and {len(receipt["browser_tts"])} original TTS buttons.')


if __name__ == '__main__':
    main()
