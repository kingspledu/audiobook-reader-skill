"""Prepare the existing workbook page and a verified Gacrux MP3 release."""
import argparse
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
PAGE = 'wordstest_777grammar.html'
AUDIO = Path('audio/workbook-vol1/v2')
STEM = 'G1B1VOL1_BATCH01_V02'


def prepare_page(chapters=None):
    index = json.loads((ROOT / 'output/workbook-mp3/gacrux-v02/mp3-index.json').read_text(encoding='utf-8'))
    html = (ROOT / 'word-listening' / PAGE).read_text(encoding='utf-8')
    clips = {}
    rows = []
    for book in range(14, 21):
        marker = re.search(rf'\bbook{book}:\s*', html)
        units, _ = json.JSONDecoder().raw_decode(html[marker.end():])
        for number, unit in enumerate(units, 1):
            chapter = (book - 14) * 4 + number
            entries = index[str(chapter)]['entries']
            if [row['text'] for row in entries] != unit['words'] or not all(row['voice'] == 'Gacrux' for row in entries):
                raise ValueError(f'Workbook no longer matches Gacrux index: book{book}-{unit["unit"]}')
            if chapters is None or chapter in chapters:
                clips[f'book{book}-{unit["unit"]}'] = [f'{AUDIO.as_posix()}/{row["filename"]}' for row in entries]
                rows.extend(entries)
    expected_count = 560 if chapters is None else 20 * len(chapters)
    if len(rows) != expected_count or len({row['filename'] for row in rows}) != len(rows):
        raise ValueError(f'Expected {expected_count} unique MP3s')

    existing_mapping = re.search(r'^const workbookClips = (.+);$', html, flags=re.M)
    if existing_mapping and chapters is not None:
        clips = {**json.loads(existing_mapping[1]), **clips}
    mapping = f'const workbookClips = {json.dumps(clips, separators=(",", ":"))};'
    if existing_mapping:
        html = html[:existing_mapping.start()] + mapping + html[existing_mapping.end():]
        return html, rows

    def replace(before, after):
        nonlocal html
        if html.count(before) != 1:
            raise ValueError(f'Page changed at {before}')
        html = html.replace(before, after, 1)

    replace('const toast=document.getElementById("toast");',
            mapping + '\n'
            'let activeMp3;\nconst toast=document.getElementById("toast");')
    replace('button._word=word;', 'button._word=word;\n'
            '      if (workbookClips[key]) button.dataset.mp3 = workbookClips[key][index];')
    replace('`Words I · 교재 ${pages}쪽 · 01–20`', '`Words I · 교재 ${pages}쪽 · 01–20${workbookClips[key] ? " · Gacrux MP3" : ""}`')
    replace('speak(wordButton._word,wordButton);return', '''if (wordButton.dataset.mp3) playWorkbookClip(wordButton);
      else speak(wordButton._word,wordButton);
      return''')
    replace('function cancelSpeech(){speechToken++;', '''function cancelSpeech(){
  const audio = activeMp3;
  activeMp3 = null;
  if (audio) {
    audio.pause();
    audio.removeAttribute('src');
    audio.load();
  }
  speechToken++;''')
    replace('function speak(text,button)', '''function playWorkbookClip(button) {
  cancelSpeech();
  const audio = new Audio(button.dataset.mp3);
  activeMp3 = audio;
  activeButton = button;
  const reportError = () => {
    if (activeMp3 !== audio) return;
    cancelSpeech();
    showToast('음원을 불러오지 못했습니다. 번호를 다시 눌러 주세요.');
  };
  audio.addEventListener('playing', () => {
    if (activeMp3 === audio) button.classList.add('is-speaking');
  });
  audio.addEventListener('ended', () => {
    if (activeMp3 === audio) cancelSpeech();
  });
  audio.addEventListener('error', reportError);
  audio.play().catch(reportError);
}
function speak(text,button)''')
    replace('window.addEventListener("beforeunload",cancelSpeech);', 'window.addEventListener("pagehide",cancelSpeech);')
    return html, rows


def verified_audio(zip_path, rows, chapter=None, *, unit_stem=None, missing_positions=()):
    import av
    import numpy as np

    stem = unit_stem or (STEM if chapter is None else f'G1B1VOL1_C{chapter:02}_V02')
    schema, scope = ('workbook-mp3-batch-1', 'batch') if chapter is None else ('mp3-zip-index-1', 'chapter')
    expected_gaps = {Path(rows[i]['filename']).with_suffix('.wav').name for i in missing_positions}
    included = [(i, row) for i, row in enumerate(rows) if i not in missing_positions]
    with ZipFile(zip_path) as archive:
        members = archive.namelist()
        expected_members = {row['filename'] for _, row in included} | {f'{stem}_MP3_INDEX.{ext}' for ext in ('json', 'csv')}
        if len(members) != len(expected_members) or set(members) != expected_members or archive.testzip() is not None:
            raise ValueError(f'ZIP is damaged or file list does not match {stem}')
        manifest = json.loads(archive.read(f'{stem}_MP3_INDEX.json'))
        segments = manifest['segments']
        if (manifest['schema'] != schema or manifest[scope] != (chapter or 1) or
                manifest['complete'] is not (not expected_gaps) or len(manifest['missing']) != len(expected_gaps) or
                set(manifest['missing']) != expected_gaps or len(segments) != len(included)):
            raise ValueError(f'Unexpected archive completeness or missing list: {stem}')
        csv_rows = list(csv.DictReader(StringIO(archive.read(f'{stem}_MP3_INDEX.csv').decode('utf-8-sig'))))
        csv_fields = ('order', 'filename', 'speaker', 'voice', 'kind', 'text_sha256', 'text', 'bitrate_kbps')
        if len(csv_rows) != len(segments) or any(
                csv_row.get(key) != str(segment[key])
                for csv_row, segment in zip(csv_rows, segments, strict=True) for key in csv_fields):
            raise ValueError(f'CSV index differs from the JSON index: {stem}')
        audio = {}
        for row, (order, expected) in zip(segments, included, strict=True):
            name = expected['filename']
            if (row['order'] != order or row['kind'] != 'narration' or row['source'] != 'browser_generated_cache' or
                    any(row[key] != value for key, value in expected.items()) or
                    hashlib.sha256(row['text'].encode()).hexdigest() != row['text_sha256']):
                raise ValueError(f'Manifest mismatch: {name}')
            content = archive.read(name)
            with av.open(BytesIO(content), format='mp3') as media:
                frames = [frame.to_ndarray().astype(np.float64).ravel() for frame in media.decode(audio=0)]
            samples = np.concatenate(frames) if frames else np.empty(0)
            if not samples.size or not np.isfinite(samples).all() or np.sqrt(np.mean(samples ** 2)) < .001:
                raise ValueError(f'Invalid or near-silent MP3: {name}')
            audio[name] = content
    return audio


def verified_unit_archives(directory, rows):
    groups = [rows[start:start + 20] for start in range(0, len(rows), 20)]
    archives = [directory / f'G1B1VOL1_C{chapter:02}_V02_MP3.zip' for chapter in range(1, len(groups) + 1)]
    missing = [archive.name for archive in archives if not archive.is_file()]
    if missing:
        raise ValueError(f'{len(missing)} unit ZIPs missing. First missing: {missing[0]}')
    audio = {}
    for chapter, (archive, group) in enumerate(zip(archives, groups, strict=True), 1):
        audio.update(verified_audio(archive, group, chapter=chapter))
    if len(audio) != len(rows):
        raise ValueError('Unit ZIPs do not cover all workbook expressions')
    return audio


def verified_available_archives(directory, rows):
    audio, completed = {}, set()
    for chapter, start in enumerate(range(0, len(rows), 20), 1):
        archive = directory / f'G1B1VOL1_C{chapter:02}_V02_MP3.zip'
        if not archive.is_file():
            continue
        try:
            verified = verified_audio(archive, rows[start:start + 20], chapter=chapter)
        except (ValueError, KeyError, OSError, BadZipFile) as error:
            print(f'Skipped {archive.name}: {error}')
            continue
        audio.update(verified)
        completed.add(chapter)
    if not completed:
        raise ValueError('No complete Gacrux unit ZIPs passed verification')
    print('Verified units:', ', '.join(f'C{chapter:02}' for chapter in sorted(completed)))
    return audio, completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    archives = parser.add_mutually_exclusive_group()
    archives.add_argument('--zip', type=Path)
    archives.add_argument('--unit-zips-dir', type=Path)
    archives.add_argument('--unit-zip', type=Path, help='Release one unit while other units keep their current playback')
    archives.add_argument('--available-unit-zips-dir', type=Path, help='Release all completed and verified units in this directory')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    chapter = None
    if args.unit_zip:
        name = re.fullmatch(r'G1B1VOL1_C(\d{2})_V02_MP3\.zip', args.unit_zip.name)
        if not name or not 1 <= int(name[1]) <= 28:
            parser.error('--unit-zip must be a Gacrux V02 unit archive (C01–C28)')
        chapter = int(name[1])
    html, rows = prepare_page({chapter} if chapter else None)
    if args.zip:
        audio = verified_audio(args.zip, rows)
    elif args.unit_zips_dir:
        audio = verified_unit_archives(args.unit_zips_dir, rows)
    elif args.unit_zip:
        audio = verified_audio(args.unit_zip, rows, chapter=chapter)
    elif args.available_unit_zips_dir:
        audio, completed = verified_available_archives(args.available_unit_zips_dir, rows)
        html, rows = prepare_page(completed)
    else:
        audio = {}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / PAGE).write_text(html, encoding='utf-8')
    if audio:
        (args.out / AUDIO).mkdir(parents=True, exist_ok=True)
        for filename, content in audio.items():
            (args.out / AUDIO / filename).write_bytes(content)
    print(f'Prepared {len(rows)} button mappings and verified {len(audio)} Gacrux MP3s.')


if __name__ == '__main__':
    main()
