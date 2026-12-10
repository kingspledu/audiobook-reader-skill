"""Build a continuation queue and exact-clip repairs for missing My Weird School audio."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from bs4 import BeautifulSoup

from build_my_weird_school_tts import PREFIX, REVISION, TITLE, pronunciation_boundaries
from build_workbook_mp3 import CONTRACT_ROOT, ROOT, build_reference_canvas, replace_once
from stage_gacrux_release import verified_audio
from stage_my_weird_school_release import PAGE, REPO, source_groups


def missing_from_partial(path, group, chapter):
    stem = group['stem']
    with ZipFile(path) as archive:
        data = json.loads(archive.read(f'{stem}_MP3_INDEX.json'))
        rows = data['segments']
        by_name = {row['filename']: row for row in rows}
        expected = group['entries']
        known = {entry['filename'] for entry in expected}
        indexes = {f'{stem}_MP3_INDEX.{ext}' for ext in ('json', 'csv')}
        if (archive.testzip() is not None or data['schema'] != 'mp3-zip-index-1' or data['chapter'] != chapter or
                data['complete'] is not False or len(by_name) != len(rows) or not by_name.keys() < known or
                len(archive.namelist()) != len(by_name) + len(indexes) or set(archive.namelist()) != by_name.keys() | indexes):
            raise ValueError(f'Invalid partial archive: {path.name}')
        missing = []
        for order, entry in enumerate(expected):
            filename = entry['filename']
            row = by_name.get(filename)
            if row is None:
                missing.append(order)
                continue
            if (row['order'] != order or row['source'] != 'browser_generated_cache' or
                    any(row[k] != entry[k] for k in ('filename', 'text', 'voice', 'text_sha256'))):
                raise ValueError(f'Partial archive does not match {filename}')
        if set(data['missing']) != {Path(expected[i]['filename']).with_suffix('.wav').name for i in missing}:
            raise ValueError(f'Wrong missing list: {path.name}')
    return missing


def make_repair(episode, positions, output, render_episode):
    chapter = episode['chapter']
    stem = f'{PREFIX}_C{chapter:02}_{REVISION}'
    repair_stem = f'{stem}_RECOVERY'
    originals = [turn for scene in episode['scenes'] for turn in scene['segments']]
    turns = [originals[position] for position in positions]
    sections = [{**episode['scenes'][0], 'segments': turns}]
    repair = {**episode, 'scenes': sections}
    title = f'{episode["title"]} · 누락 {len(turns)}개 재생성 · Gacrux'
    html = render_episode(repair, repair_stem, title)
    html = replace_once(html, "const stem=turns[0].filename.replace(/_\\d{4}_.*$/,'');", f"const stem='{repair_stem}';")
    html = replace_once(html, "schema:'mp3-zip-index-1',chapter:originalEpisode.chapter",
                        "schema:'mp3-recovery-index-1',chapter:originalEpisode.chapter")
    html = replace_once(html, 'rows.push({order:input.index,filename:name',
                        f'rows.push({{order:{json.dumps(positions)}[input.index],filename:name')
    html = replace_once(html, 'if (!inlineData) throw new Error("음성 데이터가 없습니다. Canvas 실행 환경의 음성 생성 지원과 모델을 확인하세요.");', '''if (!inlineData?.data) {
                const promptBlock = data.promptFeedback?.blockReason || '표시 없음';
                const finish = (data.candidates || []).map(candidate => candidate.finishReason).filter(Boolean).join(', ') || '표시 없음';
                throw new Error(`Gemini가 음성을 반환하지 않았습니다. HTTP ${response.status} · 입력 차단 사유 ${promptBlock} · 응답 종료 사유 ${finish}`);
            }''')
    html = replace_once(html, "status.textContent = '실패 · 계속 진행 가능'; if (!batchRunning) showMessage(error.message);",
                        "status.textContent = `음성 생성 실패 · ${error.message}`; if (!batchRunning) showMessage(error.message);")
    html = replace_once(html, 'try { await packageMp3Zip(); } finally { generateZipButton.disabled=false; }', '''try {
  if (!fileEntries.some(entry => entry.getUrl())) {
   const failure = fileEntries.find(entry => entry.state.failed)?.state.reason;
   zipProgress.textContent = `음성 생성 0/${turns.length}개 · ${failure || '생성 결과가 비어 있습니다.'}`;
   return;
  }
  await packageMp3Zip();
 } finally { generateZipButton.disabled=false; }''')
    html = replace_once(html, "document.body.prepend(zipPanel);", """document.body.prepend(zipPanel);
zipPanel.querySelector('h2').textContent = `누락 표현 ${turns.length}개 다시 생성`;
zipPanel.querySelector('p').textContent = '기존 PARTIAL ZIP을 보관하세요. 이 파일은 누락분만 별도 RECOVERY ZIP으로 저장합니다.';""")
    file = output / f'my-weird-school-c{chapter:02}-recovery-canvas.html'
    file.write_bytes(html.encode('utf-8'))
    return file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', type=Path, required=True)
    args = parser.parse_args()
    skill = CONTRACT_ROOT
    sys.path[:0] = [str(skill / 'scripts'), str(skill / 'assets/gemini-canvas-tts/scripts')]
    import copy_site
    from build_all_chapters import RUNTIME
    from verify_pronunciation_canvas import verify_canvas

    base = ROOT / 'output/my-weird-school-tts'
    output = base / 'missing'
    output.mkdir(exist_ok=True)
    profile = json.loads((skill / 'assets/pronunciation-canvas/profile.json').read_text(encoding='utf-8'))
    index = json.loads((base / 'mp3-index.json').read_text(encoding='utf-8'))
    groups = source_groups(index)
    page = BeautifulSoup((REPO / PAGE).read_text(encoding='utf-8'), 'html.parser')
    published = json.loads(page.select_one('#mp3Data').string)
    units, repairs = [], []
    for chapter, group in enumerate(groups, 1):
        if group['lesson_id'] in published:
            continue
        stem = group['stem']
        complete = args.downloads / f'{stem}_MP3.zip'
        partial = args.downloads / f'{stem}_PARTIAL_MP3.zip'
        rows = group['entries']
        if complete.is_file():
            frozen = [{key: row[key] for key in ('filename', 'text', 'text_sha256', 'voice')} for row in rows]
            verified_audio(complete, frozen, chapter, unit_stem=stem)
            continue
        episode = json.loads((base / 'canvas-units' / f'{stem}_SCRIPT.json').read_text(encoding='utf-8'))
        originals = [turn for scene in episode['scenes'] for turn in scene['segments']]
        if any(turn['text'] != row['text'] or sha256(turn['text'].encode()).hexdigest() != row['text_sha256'] or
               turn['voice'] != profile['voice'] or Path(turn['filename']).with_suffix('.mp3').name != row['filename']
               for turn, row in zip(originals, rows, strict=True)):
            raise ValueError(f'Unit script does not match the source: {stem}')
        if partial.is_file():
            repairs.append((episode, missing_from_partial(partial, group, chapter)))
        else:
            units.append(episode)

    with pronunciation_boundaries(copy_site):
        if units:
            files = build_reference_canvas(units, copy_site.render_episode, RUNTIME, output,
                                           filename_base='my-weird-school-remaining-canvas',
                                           book_title='My Weird School · 미생성 학습 세트', prefix=PREFIX, revision=REVISION)
            cursor = 0
            for item in files:
                count = len(item['phrases']) // profile['items_per_unit']
                chapters = [episode['chapter'] for episode in units[cursor:cursor + count]]
                verify_canvas(output / item['filename'], index, profile, chapters)
                cursor += count
                print(f'{item["filename"]}: {len(item["phrases"])} clips, units {chapters}')
        for episode, positions in repairs:
            file = make_repair(episode, positions, output, copy_site.render_episode)
            print(f'{file.name}: {len(positions)} clips, original positions {[i + 1 for i in positions]}')


if __name__ == '__main__':
    main()
