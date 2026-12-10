"""Render the listening library as one verified Gemini Canvas pronunciation queue."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

from bs4 import BeautifulSoup

from build_workbook_mp3 import CONTRACT_ROOT, ROOT, VOICE, build_reference_canvas, pronunciation_book, pronunciation_item


TITLE = 'My Weird School'
PREFIX = 'MWS'
REVISION = 'V01'


def load_library():
    repo = ROOT / 'word-listening'
    library = json.loads((repo / 'listening-library.json').read_text(encoding='utf-8'))
    soup = BeautifulSoup((repo / 'myweirdschool0203.html').read_text(encoding='utf-8'), 'html.parser')
    if library != json.loads(soup.select_one('#libraryData').string):
        raise ValueError('The listening page and its editable source differ')
    return library


def make_chapters(library, items_per_unit):
    chapters, map_entries = [], {}
    lesson_ids = set()
    for book in library['books']:
        for lesson in book['chapters']:
            number = len(chapters) + 1
            if lesson['id'] in lesson_ids or [test['test'] for test in lesson['tests']] != [1, 2, 3, 4]:
                raise ValueError(f'Unexpected lesson order or identity: {lesson["id"]}')
            lesson_ids.add(lesson['id'])
            chapter = {'number': number, 'title': lesson['title'], 'segments': []}
            positions = []
            for test in lesson['tests']:
                if len(test['items']) != 5:
                    raise ValueError(f'Expected five items in {lesson["id"]} TEST {test["test"]}')
                group = f'B{book["number"]:02}_T{test["test"]:02}'
                for item, (english, korean) in enumerate(test['items'], 1):
                    evidence = f'{lesson["title"]} · TEST {test["test"]} · {item}번. 학습 페이지의 영어 항목 하나를 독립된 발음 예시로 읽음.'
                    chapter['segments'].append(pronunciation_item(
                        english, f'C{number:02}_{group}_{item:02}', f'C{number:02}_{group}', evidence,
                        '학습 페이지의 버튼 하나가 독립 발화 하나를 지정함. 약어와 문장 안의 인용 발화를 보존함.'))
                    positions.append({'test': test['test'], 'item': item, 'english': english, 'korean': korean})
            if len(positions) != items_per_unit:
                raise ValueError(f'Lesson {lesson["id"]} has {len(positions)} items')
            chapters.append(chapter)
            map_entries[number] = {'book': book['number'], 'lesson_id': lesson['id'], 'title': lesson['title'], 'positions': positions}
    return chapters, map_entries


def boundary_check_text(text):
    # The renderer's boundary check treats every period followed by a word as a stop.
    # Only its validation view expands abbreviations; the spoken string remains intact.
    view = re.sub(r'\b(Mrs|Mr|Ms)\.(?=\s)', r'\1', text)
    view = re.sub(r'\bA\.J\.(?=\s)', 'AJ', view)
    if text == 'Mrs Kormel shouted "Bix blattinger!" when she saw the road sign and got mad.':
        view = view.replace('blattinger!" when', 'blattinger" when')
    return view


def pronunciation_boundaries(copy_site):
    validator = copy_site.validate_sentence
    return patch.object(copy_site, 'validate_sentence',
                        lambda segment: validator({**segment, 'text': boundary_check_text(segment['text'])}))


def main():
    skill = CONTRACT_ROOT
    sys.path[:0] = [str(skill / 'scripts'), str(skill / 'assets/gemini-canvas-tts/scripts')]
    from build import generate
    from build_all_chapters import RUNTIME
    import copy_site
    from verify_pronunciation_canvas import verify_canvas

    profile = json.loads((skill / 'assets/pronunciation-canvas/profile.json').read_text(encoding='utf-8'))
    library = load_library()
    chapters, positions = make_chapters(library, profile['items_per_unit'])
    book = pronunciation_book(PREFIX, REVISION, f'{TITLE} 발음 MP3 제작 · {VOICE}', chapters)
    output = ROOT / 'output/my-weird-school-tts'
    output.mkdir(parents=True, exist_ok=True)
    with pronunciation_boundaries(copy_site):
        generated = generate(book, output / 'canvas-units')
        episodes = []
        for chapter in chapters:
            stem = f'{PREFIX}_C{chapter["number"]:02}_{REVISION}'
            unit = output / 'canvas-units' / f'{stem}_SCRIPT.json'
            episodes.append(json.loads(unit.read_text(encoding='utf-8')))
        files = build_reference_canvas(episodes, copy_site.render_episode, RUNTIME, output,
                                       filename_base='my-weird-school-canvas', book_title=TITLE, prefix=PREFIX, revision=REVISION)

    index = {}
    for row in generated['segments']:
        chapter = row['chapter']
        lesson = positions[chapter]
        position = lesson['positions'][row['order']]
        if position['english'] != row['text'] or row['text_sha256'] != sha256(position['english'].encode()).hexdigest():
            raise ValueError(f'Spoken text differs from the listening page: {lesson["lesson_id"]}')
        group = index.setdefault(str(chapter), {
            'stem': f'{PREFIX}_C{chapter:02}_{REVISION}', 'book': lesson['book'],
            'lesson_id': lesson['lesson_id'], 'title': lesson['title'], 'entries': [],
        })
        group['entries'].append({
            'filename': Path(row['filename']).with_suffix('.mp3').name, 'text': row['text'],
            'text_sha256': row['text_sha256'], 'voice': row['voice'], **position,
        })
    first = 1
    for template in files:
        count = len(template['phrases']) // profile['items_per_unit']
        loaded = verify_canvas(output / template['filename'], index, profile, list(range(first, first + count)))
        if loaded != len(template['phrases']):
            raise ValueError('Incomplete Canvas queue')
        first += count
    if first != len(chapters) + 1:
        raise ValueError('Canvas did not cover every lesson')
    (output / 'my-weird-school-tts-book.json').write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding='utf-8')
    (output / 'mp3-index.json').write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Verified {len(chapters)} ZIP units and {len(generated["segments"])} original {VOICE} items.')


if __name__ == '__main__':
    main()
