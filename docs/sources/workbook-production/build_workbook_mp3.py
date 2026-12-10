"""Build the Canvas production files and the local MP3 practice page."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'G1B1VOL1'
VOICE_PROFILE = json.loads((ROOT / 'workbook-production/pronunciation-voice.json').read_text(encoding='utf-8'))
VOICE = VOICE_PROFILE['voice']
REVISION = 'V02'
BATCH_SIZE = 1000
PDF_URL = 'https://kingspledu.github.io/word-listening/pdf/grade1_book1_student_workbook_vol1.pdf'
CONTRACT_ROOT = ROOT if (ROOT / 'assets/pronunciation-canvas/profile.json').is_file() else ROOT / 'audiobook-reader-skill'


def javascript_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def pronunciation_item(phrase, item_id, group, evidence, boundary):
    return {
        'text': phrase, 'cast_id': 'teacher', 'kind': 'narration',
        'scene_id': item_id, 'sentence_id': item_id,
        'paragraph_id': group, 'context_before': [], 'context_after': [],
        'review': {
            **dict.fromkeys(('attribution', 'classification', 'performance', 'speaker_pass', 'cue_pass', 'continuity_pass'), 'confirmed'),
            'evidence': evidence,
            'sentence_boundary_evidence': boundary,
        },
        'performance': {
            'emotion': 'neutral', 'intensity': .3, 'pace': 'slightly slower than natural conversation',
            'delivery': 'Read the supplied English phrase exactly once, using clear General American pronunciation.',
            'pause_after_ms': 100, 'acting_notes': 'Speak only the exact phrase. Read numerals and dates naturally in English.',
            'mic_direction': 'Clean and dry at steady volume.', 'nonverbal': 'None.',
            'sentence_persona': 'Give one clear pronunciation example to an English learner.',
            'cue_links': [],
            'design': {
                'addressee_intention': 'Model the phrase for a learner to repeat.',
                'outer_inner': 'Calm, matter-of-fact teaching voice.',
                'pivot': 'Give normal stress to the phrase’s content words.',
                'prosody': 'Use ordinary connected speech with clear endings.',
                'nonverbal': 'Keep the clip free of breath sounds, music or effects.',
                'continuation': 'Finish the expression cleanly as a standalone example.',
            },
        },
    }


def pronunciation_book(prefix, revision, title, chapters):
    return {
        'prefix': prefix, 'title': title, 'revision': revision,
        'language': VOICE_PROFILE['language'], 'model': 'gemini-2.5-flash-preview-tts', 'execution_mode': 'canvas-host',
        'cast': {'teacher': {'name': 'Pronunciation teacher', 'voice': VOICE,
                             'persona': 'One clear General American English speaker modeling short phrases for middle school students. Speak the exact text once with natural stress, slightly slower than conversational pace. No labels, spelling, translation, repeats or additions.'}},
        'chapters': chapters,
    }


def create_book(units_by_book):
    chapters = []
    for book_key, units in units_by_book.items():
        test = int(book_key[4:]) - 9
        for unit in units:
            label = f"Test {test:02} · {unit['unit']}"
            title = f"Test {test:02} · {unit['title']}"
            group = f"T{test:02}_{unit['unit']}"
            chapter = {'number': (test - 5) * 4 + int(unit['unit'][1:]), 'title': title, 'segments': []}
            for number, phrase in enumerate(unit['words'], 1):
                evidence = f'{label} · Words I · {unit["pages"]}쪽 {number:02}번. 교재의 표현을 독립적인 발음 예시로 한 명이 읽음.'
                chapter['segments'].append(pronunciation_item(
                    phrase, f'{group}_{number:02}', group, evidence,
                    '교재에서 번호가 매겨진 표현 하나가 독립 항목 하나에 해당함.'))
            chapters.append(chapter)
    return pronunciation_book(PREFIX, REVISION, f'중1 Book 1 · 1권 발음 MP3 제작 · {VOICE}', chapters)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Canvas template changed around {old[:80]}')
    return text.replace(old, new, 1)


def build_reference_canvas(episodes, render_episode, runtime, output, filename_base='workbook-vol1-canvas', *,
                           book_title='중1 Book 1 · 1권', prefix=PREFIX, revision=REVISION, resume=False):
    """Use the reference's whole-book queue with workbook units as chapters."""
    blocks = [[]]
    block_count = 0
    for episode in episodes:
        count = sum(len(scene['segments']) for scene in episode['scenes'])
        if count > BATCH_SIZE:
            raise ValueError('A reference queue unit exceeds the group limit')
        if block_count + count > BATCH_SIZE:
            blocks.append([])
            block_count = 0
        blocks[-1].append(episode)
        block_count += count

    runtime = replace_once(runtime, '전체 장 순차 생성 · 장별 MP3 ZIP 다운로드', '전체 유닛 순차 생성 · 유닛별 MP3 ZIP 다운로드')
    runtime = replace_once(runtime, '현재 장 후 중지', '현재 유닛 후 중지')
    runtime = replace_once(runtime, '전체 장 낭독 본문 확인', '전체 유닛 낭독 본문 확인')
    runtime = replace_once(runtime, 'const allHelp=document.createElement', '''const countNote = document.createElement('p');
countNote.textContent = `__BOOK_TITLE__ · ${allEpisodes.length}개 유닛 · ${allEpisodes.flatMap(ep => ep.scenes.flatMap(scene => scene.segments)).length}개 표현 · ${turns[0].voice}`;
allPanel.prepend(countNote);
const allHelp=document.createElement'''.replace('__BOOK_TITLE__', book_title))
    runtime = replace_once(runtime, '각 장 생성과 ZIP 다운로드 요청이 끝난 뒤 다음 장으로 이동합니다.', '유닛마다 표현 20개를 생성하고 ZIP 다운로드를 요청한 뒤 다음 유닛으로 이동합니다.')
    runtime = replace_once(runtime, '실패한 장에서 멈추며', '실패한 유닛에서 멈추며')
    runtime = replace_once(runtime, '현재 장 처리가 끝나면 중지합니다.', '현재 유닛 처리가 끝나면 중지합니다.')
    runtime = replace_once(runtime, '현재 장을 확인한 후 다시 시작할 수 있습니다.', '현재 유닛을 확인한 후 다시 시작할 수 있습니다.')
    runtime = replace_once(runtime, '현재 장을 확인하고 다시 시작하세요.', '같은 탭에서 다시 시작해 남은 표현을 생성하세요.')
    runtime = replace_once(runtime, '${allEpisodes.length}장 ZIP', '${allEpisodes.length}개 유닛 ZIP')
    runtime = replace_once(runtime, '아래 링크에서 장별로 다시 받을 수 있습니다.', '아래 링크에서 유닛별로 다시 받을 수 있습니다.')

    reference_files = []
    for i, block in enumerate(blocks, 1):
        first = block[0]
        stem = f'{prefix}_C{first["chapter"]:02}_{revision}'
        count = sum(len(scene['segments']) for episode in block for scene in episode['scenes'])
        label = 'Test 05 U2부터 이어서' if resume else '전체 유닛'
        page = render_episode(first, stem, f'{book_title} · {label} · {count}개 · {VOICE}')
        segments = [segment for ep in block for scene in ep['scenes'] for segment in scene['segments']]
        common = {key: value for key, value in segments[0].items() if all(segment.get(key) == value for segment in segments)}
        common_review = {key: value for key, value in segments[0]['review'].items()
                         if all(segment['review'].get(key) == value for segment in segments)}
        packed = [{**ep, 'scenes': [
            {**scene, 'segments': [{**{key: value for key, value in segment.items() if key not in common},
                                    'review': {key: value for key, value in segment['review'].items() if key not in common_review}}
                                   for segment in scene['segments']]}
            for scene in ep['scenes']]} for ep in block]
        script = f'''const sharedTurn = {javascript_json(common)};
const sharedReview = {javascript_json(common_review)};
const allEpisodes = {javascript_json(packed)}.map(episode => ({{
    ...episode,
    scenes: episode.scenes.map(scene => ({{
        ...scene,
        segments: scene.segments.map(turn => ({{...sharedTurn, ...turn, review: {{...sharedReview, ...turn.review}}}}))
    }}))
}}));
let originalEpisode = allEpisodes[0];
'''
        page, replacements = re.subn(r'const originalEpisode = .*?;\n', lambda _: script, page)
        if replacements != 1:
            raise ValueError('Canvas episode declaration changed')
        # Same return path used by the reference all-chapters builder.
        marker = " }catch(e){zipProgress.textContent='ZIP 실패: '"
        page = replace_once(page, marker, ' return {complete:manifest.complete,filename:link.download};\n' + marker)
        page = replace_once(page, 'try { await packageMp3Zip(); } finally', 'try { return await packageMp3Zip(); } finally')
        block_runtime = runtime
        if resume:
            block_runtime = replace_once(block_runtime, '전체 유닛 순차 생성 · 유닛별 MP3 ZIP 다운로드', '남은 유닛 순차 생성 · 유닛별 MP3 ZIP 다운로드')
            block_runtime = replace_once(block_runtime, '유닛마다 표현 20개를 생성하고 ZIP 다운로드를 요청한 뒤 다음 유닛으로 이동합니다.',
                                         'Test 05 U1의 기존 C01 ZIP은 보관하세요. Test 05 U2부터 유닛별 ZIP을 순서대로 생성합니다.')
        page = replace_once(page, '</script>\n</body>', '\n' + block_runtime + '\n</script>\n</body>')
        filename = f'{filename_base}.html' if i == 1 else f'{filename_base}-{i:02}.html'
        (output / filename).write_bytes(page.encode('utf-8'))
        reference_files.append({'title': f'{label} · {count}개 표현', 'filename': filename, 'html': page, 'phrases': [segment['text'] for segment in segments]})
    return reference_files


def build_player(source, units_by_book, playback_index, batches, destination):
    soup = BeautifulSoup(source, 'html.parser')
    soup.select_one('.other-materials').decompose()
    soup.title.string = '중1 Book 1 · 1권 MP3 발음 연습'
    hero = soup.select_one('.hero')
    hero.h1.string = '중1 Book 1 · 1권 MP3 발음 연습'
    hero.select_one('.resource-home').decompose()
    hero.select_one('.resource-home')['href'] = PDF_URL
    for link in soup.select('.pdf-download a'):
        link['href'] = PDF_URL + '#' + link['href'].split('#', 1)[1]
    panel = BeautifulSoup('''<div class="mp3-import">
      <label for="mp3Zips">전체 또는 유닛별 MP3 ZIP 불러오기</label>
      <p>Canvas에서 받은 ZIP을 선택한 뒤, 교재와 같은 번호를 눌러 들으세요.</p>
      <input id="mp3Zips" type="file" accept=".zip,application/zip" multiple>
      <p id="mp3ImportStatus" role="status" aria-live="polite"></p>
    </div>''', 'html.parser')
    hero.select_one('.test-nav').insert_after(panel)
    soup.style.append('''
.mp3-import{max-width:620px;margin:24px auto 0;padding:18px;border:1px solid var(--line);border-radius:16px;background:#fff;text-align:left}
.mp3-import label{font-weight:800}.mp3-import p{margin:10px 0;color:var(--muted);line-height:1.55}
.mp3-import input{width:100%;font:inherit}.mp3-import [role=status]{white-space:pre-wrap;overflow-wrap:anywhere}
.mp3-import [role=status]:empty{display:none}.word-button.is-loading{box-shadow:0 0 0 4px var(--soft)}
''')
    existing_script = soup.script.string
    interface = existing_script[existing_script.index('document.querySelectorAll(".book-head")'):existing_script.index('function showToast(')]
    interface = interface.replace('cancelSpeech()', 'stopPlayback()')
    interface = interface.replace('    const key=bookKey', '    const chapter = (Number(bookKey.slice(4)) - 14) * 4 + Number(unit.slice(1));\n    const key=bookKey')
    interface = interface.replace('button._word=word;', 'button.dataset.mp3=audioIndex[chapter].entries[index].filename;')
    interface = interface.replace('speak(wordButton._word,wordButton);', 'playMp3(wordButton.dataset.mp3, wordButton);')
    soup.script.string = '\nconst books = ' + javascript_json(units_by_book) + ';\n' + (
        'const audioIndex = ' + javascript_json(playback_index) + ';\n'
        'const batchSpecs = ' + javascript_json([{'stem': batch['stem'], 'count': len(batch['phrases'])} for batch in batches]) + ';\n'
        'const audioDirectory = ' + javascript_json(f'audio/workbook-vol1/v{int(REVISION[1:])}/') + ';\n'
        'const toast = document.getElementById("toast");\n'
        'const twoDigits = n => String(n).padStart(2, "0");\n'
    ) + (ROOT / 'workbook-production/workbook-mp3-player.js').read_text(encoding='utf-8') + '\n' + interface
    destination.write_text(str(soup), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canvas-skill', type=Path, required=True)
    parser.add_argument('--contract-root', type=Path, default=CONTRACT_ROOT)
    args = parser.parse_args()
    contract_root = args.contract_root.resolve()
    sys.path.insert(0, str(contract_root / 'scripts'))
    from verify_pronunciation_canvas import verify_canvas
    profile = json.loads((contract_root / 'assets/pronunciation-canvas/profile.json').read_text(encoding='utf-8'))
    if (VOICE, VOICE_PROFILE['language'], BATCH_SIZE) != (profile['voice'], profile['language'], profile['max_items_per_html']):
        raise ValueError('Pronunciation voice or Canvas limit differs from the published contract')
    output = ROOT / 'output/workbook-mp3' / f'{VOICE.lower()}-{REVISION.lower()}'
    output.mkdir(parents=True, exist_ok=True)
    units_by_book = json.loads((ROOT / 'output/workbook-vol1-listening.json').read_text(encoding='utf-8'))
    assert list(units_by_book) == [f'book{n}' for n in range(14, 21)]
    assert all(len(units) == 4 and all(len(u['words']) == len(u['meanings']) == 20 for u in units) for units in units_by_book.values())
    source = (ROOT / 'word-listening/wordstest_777grammar.html').read_text(encoding='utf-8')
    for key, expected in units_by_book.items():
        marker = re.search(r'\b' + key + r':\s*', source)
        assert marker, key
        current, _ = json.JSONDecoder().raw_decode(source[marker.end():])
        assert current == expected, key
    book = create_book(units_by_book)
    book_file = output / 'workbook-phrases.json'
    book_file.write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding='utf-8')
    scripts = args.canvas_skill / 'scripts'
    sys.path.insert(0, str(scripts))
    from copy_site import extract_episode, render_episode
    from build_all_chapters import RUNTIME as all_chapters_runtime
    canvas = output / 'canvas-units'
    subprocess.run([sys.executable, str(scripts / 'build.py'), str(book_file), '--out', str(canvas)], check=True)
    index = json.loads((canvas / f'{PREFIX}_AUDIO_INDEX_{REVISION}.json').read_text(encoding='utf-8'))
    assert len(index['segments']) == 560
    rows_by_unit = defaultdict(list)
    for row in index['segments']:
        rows_by_unit[row['chapter']].append({**row, 'filename': Path(row['filename']).with_suffix('.mp3').name})
    playback_index = {}
    episodes = []
    for chapter in book['chapters']:
        number = chapter['number']
        stem = f'{PREFIX}_C{number:02}_{REVISION}'
        rows = rows_by_unit[number]
        assert [(r['order'], r['text_sha256']) for r in rows] == [(i, sha256(s['text'].encode()).hexdigest()) for i, s in enumerate(chapter['segments'])]
        playback_index[number] = {
            'label': chapter['title'].split(' · ', 2)[0] + ' · ' + chapter['title'].split(' · ', 2)[1],
            'stem': stem,
            'entries': [{key: row[key] for key in ('filename', 'text', 'text_sha256', 'voice')} for row in rows],
        }
        filename = stem + '_GEMINI_CANVAS_TTS.html'
        html = (canvas / filename).read_text(encoding='utf-8')
        episodes.append(extract_episode(html))
    reference_files = build_reference_canvas(episodes, render_episode, all_chapters_runtime, output)
    continuation = build_reference_canvas(episodes[1:], render_episode, all_chapters_runtime, output,
                                          filename_base='workbook-vol1-canvas-from-u2', resume=True)
    string_key_index = {str(chapter): info for chapter, info in playback_index.items()}
    for series, first_chapter in ((reference_files, 1), (continuation, 2)):
        for template in series:
            count = len(template['phrases']) // profile['items_per_unit']
            chapters_to_check = list(range(first_chapter, first_chapter + count))
            verify_canvas(output / template['filename'], string_key_index, profile, chapters_to_check)
            first_chapter += count
    # Existing single-ZIP archives remain readable by the local practice page.
    legacy_batches = [{'stem': f'{PREFIX}_BATCH01_{REVISION}', 'phrases': index['segments']}]
    build_player(source, units_by_book, playback_index, legacy_batches, output / 'workbook-vol1-mp3-practice.html')
    launcher = (ROOT / 'workbook-production/workbook-mp3-canvas.html').read_text(encoding='utf-8')
    (output / 'workbook-vol1-code-copy.html').write_text(launcher.replace('__CHAPTERS_JSON__', javascript_json(reference_files + continuation)), encoding='utf-8')
    (output / 'mp3-index.json').write_text(json.dumps(playback_index, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Verified 560 exact source phrases, ZIP index entries, audio paths and button mappings across 28 units.')


if __name__ == '__main__':
    main()
