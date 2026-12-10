"""Validate complete Canvas archives and stage audio for the listening library."""
import argparse
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from build_my_weird_school_tts import PREFIX, REVISION, load_library
from build_workbook_mp3 import ROOT, javascript_json, replace_once
from stage_gacrux_release import verified_audio


PAGE = 'myweirdschool0203.html'
AUDIO = Path('audio/my-weird-school/v1')
REPO = ROOT / 'word-listening'
INDEX = ROOT / 'output/my-weird-school-tts/mp3-index.json'
C25_MIXED_STEM = 'MWS_C25_V01'
C25_MISSING_POSITIONS = (13, 14)  # TEST 3 numbers 4 and 5
FULL_CHAPTER_MODE = "c.id=chapter.id; if (mp3Clips[chapter.id]) c.dataset.audio = 'mp3';"
MIXED_CHAPTER_MODE = """c.id=chapter.id;
 const chapterClips = mp3Clips[chapter.id];
 if (chapterClips) c.dataset.audio = Object.values(chapterClips).flat().every(Boolean) ? 'mp3' : 'mixed';"""


def source_groups(index):
    expected = [(book['number'], lesson) for book in load_library()['books'] for lesson in book['chapters']]
    groups = list(index.values())
    if len(groups) != len(expected):
        raise ValueError('Production index does not cover the listening library')
    for chapter, (group, (book, lesson)) in enumerate(zip(groups, expected, strict=True), 1):
        positions = [(test['test'], i, en, ko) for test in lesson['tests'] for i, (en, ko) in enumerate(test['items'], 1)]
        rows = group['entries']
        if ((group['stem'], group['book'], group['lesson_id']) != (f'{PREFIX}_C{chapter:02}_{REVISION}', book, lesson['id']) or
                len(rows) != 20 or any(row['voice'] != 'Gacrux' for row in rows) or
                [(row['test'], row['item'], row['text'], row['korean']) for row in rows] != positions):
            raise ValueError(f'Production index no longer matches the source: {lesson["title"]}')
    return groups


def render(html, mapping, total_lessons):
    data = f'<script type="application/json" id="mp3Data">{javascript_json(mapping)}</script>'
    mp3_count = sum(path is not None for tests in mapping.values() for paths in tests.values() for path in paths)
    remaining = total_lessons * 20 - mp3_count
    fallback = f' · 브라우저 TTS {remaining}개' if remaining else ''
    progress = f'<p class="library-count" id="mp3-status">Gacrux MP3 {mp3_count}개{fallback}</p>'
    if 'id="mp3Data"' in html:
        html, count_data = re.subn(r'<script type="application/json" id="mp3Data">[^\n]*?</script>', lambda _: data, html)
        html, count_progress = re.subn(r'<p class="library-count" id="mp3-status">[^<]*</p>', lambda _: progress, html)
        if (count_data, count_progress) != (1, 1):
            raise ValueError('Unexpected existing MP3 markup')
        if FULL_CHAPTER_MODE in html:
            html = replace_once(html, FULL_CHAPTER_MODE, MIXED_CHAPTER_MODE)
        return html

    html = replace_once(html, '<p><a href="references/">', progress + '<p><a href="references/">')
    html = replace_once(html, "</script><script>\nconst library=", f"</script>{data}<script>\nconst library=")
    html = replace_once(html, "const toast=document.getElementById('toast');let activeButton=null,toastTimer=null;\nfunction stopSpeaking(){window.speechSynthesis?.cancel();clearActiveButton()}",
                        "const mp3Clips = JSON.parse(document.getElementById('mp3Data').textContent);")
    html = replace_once(html, 'c.id=chapter.id;', MIXED_CHAPTER_MODE)
    html = replace_once(html, 'items.forEach(([english,korean])=>', 'items.forEach(([english,korean],index)=>')
    html = replace_once(html, 'button.dataset.speech=english;', '''button.dataset.speech=english;
   const mp3 = mp3Clips[chapter.id]?.[test]?.[index];
   if (mp3) button.dataset.mp3 = mp3;''')
    html = replace_once(html, '()=>speak(button.dataset.speech,button)', '()=>playButton(button)')
    start = html.index('function showToast(')
    end = html.index('</script>', start)
    playback = (ROOT / 'workbook-production/my-weird-school-playback.js').read_text(encoding='utf-8')
    return html[:start] + playback + html[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--allow-c25-mixed', action='store_true', help='Allow only the explicitly approved two C25 TTS fallbacks')
    args = parser.parse_args()
    groups = source_groups(json.loads(INDEX.read_text(encoding='utf-8')))
    html = (REPO / PAGE).read_text(encoding='utf-8')
    existing = re.search(r'<script type="application/json" id="mp3Data">(.*?)</script>', html)
    mapping = json.loads(existing[1]) if existing else {}
    new_audio = {}
    accepted = []
    for chapter, group in enumerate(groups, 1):
        stem = group['stem']
        rows = group['entries']
        paths = {str(test): [f'{AUDIO.as_posix()}/{row["filename"]}' for row in rows if row['test'] == test] for test in range(1, 5)}
        lesson = group['lesson_id']
        mixed_paths = {test: values.copy() for test, values in paths.items()}
        if stem == C25_MIXED_STEM:
            for i in C25_MISSING_POSITIONS:
                row = rows[i]
                mixed_paths[str(row['test'])][row['item'] - 1] = None
        prior = mapping.get(lesson)
        if prior is not None and (prior not in (paths, mixed_paths) or
                                 not all((REPO / path).is_file() for test in prior.values() for path in test if path)):
            raise ValueError(f'Existing published mapping differs: {stem}')
        if prior == paths:
            continue
        archive = args.downloads / f'{stem}_MP3.zip'
        gaps = ()
        if not archive.is_file():
            partial = args.downloads / f'{stem}_PARTIAL_MP3.zip'
            if stem == C25_MIXED_STEM and args.allow_c25_mixed and partial.is_file() and prior != mixed_paths:
                archive, gaps, paths = partial, C25_MISSING_POSITIONS, mixed_paths
            elif partial.is_file():
                with ZipFile(partial) as z:
                    available = {row['filename'] for row in json.loads(z.read(f'{stem}_MP3_INDEX.json'))['segments']}
                missing = [(row['test'], row['item'], row['text']) for row in rows if row['filename'] not in available]
                print(f'PARTIAL {stem} · {group["title"]} · missing {missing}')
                continue
            else:
                continue
        frozen = [{key: row[key] for key in ('filename', 'text', 'text_sha256', 'voice')} for row in rows]
        try:
            verified = verified_audio(archive, frozen, chapter, unit_stem=stem, missing_positions=gaps)
        except (ValueError, KeyError, OSError, BadZipFile) as error:
            print(f'REJECTED {archive.name}: {error}')
            continue
        if new_audio.keys() & verified.keys():
            raise ValueError('Duplicate MP3 names across archives')
        new_audio.update(verified)
        mapping[lesson] = paths
        accepted.append(stem)
    if not accepted:
        print('No new archives passed verification.')
        return
    target = args.out / AUDIO
    target.mkdir(parents=True, exist_ok=True)
    for filename, content in new_audio.items():
        (target / filename).write_bytes(content)
    (args.out / PAGE).write_text(render(html, mapping, len(groups)), encoding='utf-8')
    print(f'Accepted {len(accepted)} new units and {len(new_audio)} MP3s: {accepted}')
    pending = [group['stem'] for group in groups if group['lesson_id'] not in mapping]
    print(f'Covered {len(mapping)}/{len(groups)} units; pending: {pending}')


if __name__ == '__main__':
    main()
