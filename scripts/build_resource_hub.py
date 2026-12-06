"""Build the supplementary GitHub Pages hub from tracked, original resources."""
from pathlib import Path
import argparse,shutil,json
ROOT=Path(__file__).resolve().parents[1]
def build():
    from build_playbook import render
    from production_kit import reader,art,load,save
    folder=ROOT/'docs/production-kit'
    if folder.exists():
        if folder.resolve().parent!=(ROOT/'docs').resolve():raise ValueError('Unexpected generated directory')
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    original=ROOT/'assets/production-kit/example';working=folder/'example';shutil.copytree(original,working)
    art(argparse.Namespace(book=working/'book.json',plan=working/'scene-plan.json',grid=working/'synthetic-grid.png',inset=0,out=working/'art'))
    book=load(working/'book.json');paras={p['id']:p for c in book['chapters'] for p in c['paragraphs']}
    for s in load(working/'art/BATCH.json')['scenes']:paras[s['insert_before_paragraph_id']].update(image='art/'+s['image'],scene_id=s['id'],alt='Synthetic fixture cell, not generated illustration')
    save(working/'book.json',book)
    reader(argparse.Namespace(book=working/'book.json',out=folder/'reader-demo'))
    cap=(ROOT/'assets/production-kit/canvas-capacity.html').read_text('utf8').replace('<h1>','<nav><a href="./">← 전체 제작 리소스</a></nav><h1>',1)
    (folder/'capacity.html').write_text(cap,'utf8')
    text=(ROOT/'references/COMPLETE_PRODUCTION_RESOURCES.md').read_text('utf8');(folder/'manual.md').write_text(text,'utf8')
    body=render(text,'references/COMPLETE_PRODUCTION_RESOURCES.md')
    actions='<div class="actions"><a href="../">기본 제작 매뉴얼</a><a href="reader-demo/">확장 읽기 창작 예제</a><a href="capacity.html">입력량·시간 실험 도구</a><a href="manual.md" download>리소스 안내 Markdown</a><a href="../reproduction-source.zip" download>관련 전체 소스 ZIP</a><a href="../verification.html">검증 범위</a></div>'
    actions+='<div class="actions"><a href="../sources/assets/production-kit/example-tts/ALL_CHAPTERS_CANVAS.html" download>전체장 TTS 창작 예제 HTML</a><a href="../sources/assets/production-kit/example-print.pdf" download>일반 인쇄 PDF 예제</a><a href="../sources/assets/production-kit/example-print-flattened.pdf" download>Flattened PDF 예제</a></div>'
    page='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>전체 제작 리소스 · 삽화·원문·전체장·인쇄</title><link rel="stylesheet" href="../style.css"><script src="../site.js" defer></script></head><body><main class="ref-main">'+actions+'<article>'+body+'</article></main></body></html>'
    (folder/'index.html').write_text(page,'utf8')
    # Every resource/demo URL is also part of a machine-readable inventory.
    import hashlib
    entries=[dict(path=p.relative_to(folder).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(folder.rglob('*')) if p.is_file()]
    save(folder/'resources.json',dict(schema='production-kit-resources-1',files=entries,synthetic_demo=True,actual_canvas_capacity_test=False))
    return len(entries)
if __name__=='__main__':print(build())
