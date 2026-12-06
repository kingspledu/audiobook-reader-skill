"""Build a dependency-free, AI-readable GitHub Pages production handbook."""
from pathlib import Path
import hashlib, html, json, re, shutil, zipfile

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'docs'
URL='https://kingspledu.github.io/audiobook-reader-skill/'
MANUAL='references/PRODUCTION_PLAYBOOK_KO.md'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def source_files():
    return sorted(p for p in ROOT.rglob('*') if p.is_file()
                  and p.relative_to(ROOT).parts[0] not in ('docs','verification','.git')
                  and '__pycache__' not in p.parts
                  and p.name!='CONTENT_MANIFEST.json' and p.suffix not in ('.pyc','.mp3','.wav'))
def ref_name(name): return re.sub(r'[^A-Za-z0-9_-]','-',name.removesuffix('.md'))+'.html'

def render(text, source):
    """Small documented Markdown subset: fences, headings, tables, lists, links."""
    text=re.sub(r'^---\r?\n.*?\r?\n---\r?\n','',text,flags=re.S)
    def inline(s):
        literals=[]
        def code(m): literals.append('<code>'+html.escape(m[1])+'</code>');return f'ZZCODE{len(literals)-1}ZZ'
        s=re.sub(r'`([^`]+)`',code,s);s=html.escape(s)
        def link(m):
            label,address=m.groups();address=html.unescape(address)
            if not address.startswith(('https://','http://','#','mailto:')):
                target=(ROOT/source).parent/address.split('#')[0]
                try:name=target.resolve().relative_to(ROOT).as_posix()
                except ValueError:name=''
                if name in DOCUMENTS: address=URL+'reference/'+ref_name(name)
                elif (ROOT/name).is_file() and name:address=URL+'sources/'+name
                else:address='https://github.com/kingspledu/audiobook-reader-skill/blob/main/'+name
            return '<a href="'+html.escape(address,quote=True)+'">'+label+'</a>'
        s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',link,s)
        s=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)
        for i,literal in enumerate(literals):s=s.replace(f'ZZCODE{i}ZZ',literal)
        return s
    result=[];code=[];fenced=False;table=False;listing=None;paragraph=[];heading=0
    def close_paragraph():
        if paragraph:result.append('<p>'+inline(' '.join(paragraph))+'</p>');paragraph.clear()
    def close_list():
        nonlocal listing
        if listing: result.append('</'+listing+'>');listing=None
    for line in text.splitlines():
        if line.startswith('```'):
            close_paragraph();close_list()
            if fenced:result.append('<pre><code>'+html.escape('\n'.join(code))+'</code></pre>');code=[]
            fenced=not fenced;continue
        if fenced:code.append(line);continue
        if table and not line.startswith('|'):result.append('</tbody></table></div>');table=False
        if line.startswith('|'):
            close_paragraph();close_list();cells=[c.strip() for c in line.strip('|').split('|')]
            if all(re.fullmatch(r':?-+:?',c) for c in cells):continue
            if not table:result.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in cells)+'</tr></thead><tbody>');table=True
            else:result.append('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in cells)+'</tr>')
            continue
        m=re.match(r'^(#{1,6}) (.*)',line)
        if m:
            close_paragraph();close_list();level=len(m[1]);heading+=1
            identity=('step-'+m[2][:2]) if source==MANUAL and level==2 else 'heading-'+str(heading)
            result.append(f'<h{level} id="{identity}">{inline(m[2])}</h{level}>');continue
        m=re.match(r'^(?:- |\d+\. )(.*)',line)
        if m:
            close_paragraph();kind='ul' if line.startswith('- ') else 'ol'
            if listing!=kind:close_list();result.append('<'+kind+'>');listing=kind
            result.append('<li>'+inline(m[1])+'</li>');continue
        close_list()
        if line.strip():paragraph.append(line.strip())
        else:close_paragraph()
    close_paragraph();close_list()
    if table:result.append('</tbody></table></div>')
    if fenced:raise ValueError('Unclosed Markdown fence: '+source)
    return '\n'.join(result)

STYLE='''
:root{color-scheme:light;--ink:#152b2b;--muted:#536a6a;--paper:#f8f7f2;--line:#d9e1da;--green:#1b6557;--soft:#e8f0e9}*{box-sizing:border-box}html{scroll-padding-top:30px;scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.85 system-ui,-apple-system,"Segoe UI",sans-serif}a{color:#145f62;text-underline-offset:4px}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #c87939;outline-offset:4px}.mast{padding:52px max(28px,calc((100vw - 1360px)/2));border-bottom:1px solid var(--line);background:#eff3ec}.eyebrow{font-size:12px;letter-spacing:.2em;font-weight:750;color:var(--green)}.mast h1{font-size:clamp(32px,5vw,62px);line-height:1.18;letter-spacing:-.045em;max-width:980px;margin:20px 0}.lead{max-width:850px;color:var(--muted);font-size:19px}.actions{display:flex;flex-wrap:wrap;gap:10px;margin:24px 0}.actions a,.actions button{padding:10px 17px;border:1px solid #b9cbc2;border-radius:9px;background:white;text-decoration:none;color:var(--ink);font:inherit}.actions a.primary{background:var(--green);color:white;border-color:var(--green)}.flow{display:flex;gap:9px;flex-wrap:wrap;margin-top:28px}.flow span{background:white;padding:7px 12px;border:1px solid var(--line);border-radius:8px;font-size:14px}.shell{display:grid;grid-template-columns:260px minmax(0,1fr);gap:52px;max-width:1360px;margin:auto;padding:40px 28px}aside{position:sticky;top:16px;align-self:start;max-height:calc(100vh - 32px);overflow:auto;font-size:13px;line-height:1.65}aside a{display:block;padding:7px 6px;text-decoration:none;border-left:2px solid transparent}aside a:hover{background:var(--soft);border-color:var(--green)}aside input{width:100%;padding:11px;border:1px solid #adbbb5;border-radius:8px;background:white;font:inherit}aside p{font-size:12px;color:var(--muted)}article{min-width:0;max-width:1000px}article h1{font-size:30px;line-height:1.4}h2{font-size:27px;line-height:1.45;letter-spacing:-.025em;margin:64px 0 22px;padding-top:22px;border-top:2px solid #bfcfc5}h3{font-size:21px;margin-top:34px}p{margin:14px 0 20px}li{margin:8px 0}pre{overflow:auto;position:relative;padding:22px;background:#182c2b;color:#e9f0e9;border-radius:11px;font-size:13px;line-height:1.75;tab-size:2}code{font-family:ui-monospace,Consolas,monospace}p code,li code,td code{font-size:.86em;background:#e9eeea;border-radius:4px;padding:2px 5px;overflow-wrap:anywhere}pre button{display:block;position:sticky;left:100%;margin-bottom:12px;background:#e9f0e9;color:#15382e;border:0;border-radius:5px;padding:5px 10px;cursor:pointer}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.75;background:white}td,th{border:1px solid var(--line);padding:12px;text-align:left;vertical-align:top;min-width:120px}th{background:var(--soft)}.notice{border-left:4px solid var(--green);padding:14px 20px;background:white;max-width:950px;font-size:14px}.library{margin-top:70px}.library details{padding:12px 0;border-bottom:1px solid var(--line)}summary{cursor:pointer;font-weight:650}.file-list a{display:inline-block;margin:5px 18px 5px 0;font-size:14px}footer{padding:30px;max-width:1360px;margin:auto;border-top:1px solid var(--line);font-size:14px;color:var(--muted)}.skip{position:absolute;left:-9999px}.skip:focus{left:15px;top:15px;background:white;padding:10px;z-index:9}.ref-main{max-width:1060px;margin:auto;padding:30px}.back{font-size:14px}@media(max-width:900px){.shell{grid-template-columns:1fr;gap:20px;padding:24px 18px}aside{position:static;max-height:none}aside nav{display:none}aside.expanded nav{display:block}.mast{padding:32px 20px}.mast h1{font-size:38px}body{font-size:16px}h2{font-size:24px;margin-top:42px}.lead{font-size:17px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}@media print{aside,.actions,pre button{display:none}.shell{display:block}body{background:white;color:black}pre{white-space:pre-wrap;color:black;background:#eee}h2{break-after:avoid}a{color:black}}
'''
CLIENT='''
document.querySelectorAll('pre').forEach(pre=>{const b=document.createElement('button');b.type='button';b.textContent='코드 복사';b.addEventListener('click',async()=>{const text=pre.querySelector('code').textContent;try{await navigator.clipboard.writeText(text);b.textContent='복사 완료';setTimeout(()=>b.textContent='코드 복사',1800)}catch{const t=document.createElement('textarea');t.value=text;t.setAttribute('aria-label','수동 복사할 코드');pre.after(t);t.focus();t.select();b.textContent='아래에서 수동 복사'}});pre.prepend(b)});
const search=document.querySelector('#toc-search');search?.addEventListener('input',()=>{const q=search.value.trim().toLocaleLowerCase();document.querySelectorAll('#toc a').forEach(a=>a.hidden=!a.textContent.toLocaleLowerCase().includes(q));document.querySelector('#toc-count').textContent=[...document.querySelectorAll('#toc a')].filter(a=>!a.hidden).length+'개 항목';if(q)document.querySelector('aside').classList.add('expanded')});document.querySelector('#toc-toggle')?.addEventListener('click',e=>{const expanded=document.querySelector('aside').classList.toggle('expanded');e.target.setAttribute('aria-expanded',String(expanded))});
'''
DOCUMENTS={}
def main():
    global DOCUMENTS
    OUT.mkdir(exist_ok=True); files=source_files()
    DOCUMENTS={p.relative_to(ROOT).as_posix():p for p in files if p.suffix=='.md'}
    # Remove only generated subdirectories after checking their exact resolved paths.
    for name in ('sources','reference'):
        path=OUT/name
        if path.exists():
            if path.parent.resolve()!=OUT.resolve():raise ValueError('Invalid generated target')
            shutil.rmtree(path)
        path.mkdir()
    entries=[]
    for p in files:
        name=p.relative_to(ROOT).as_posix();raw=p.read_bytes();dest=OUT/'sources'/name
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        entries.append(dict(path=name,url='sources/'+name,bytes=len(raw),sha256=sha(raw)))
    # Self-contained archive validation, without a hash cycle through docs/ZIP.
    source_manifest=(json.dumps({'files':{e['path']:e['sha256'] for e in entries}},ensure_ascii=False,indent=2)+'\n').encode('utf8')
    (OUT/'sources/CONTENT_MANIFEST.json').write_bytes(source_manifest)
    entries.append(dict(path='CONTENT_MANIFEST.json',url='sources/CONTENT_MANIFEST.json',bytes=len(source_manifest),sha256=sha(source_manifest)))
    adjusted_style=STYLE+'\n#toc-toggle{display:none}@media(max-width:900px){.mast h1{font-size:32px}#toc-toggle{display:inline-block}}\n'
    (OUT/'style.css').write_text(adjusted_style,'utf8');(OUT/'site.js').write_text(CLIENT,'utf8')
    manual=(ROOT/MANUAL).read_text('utf8');(OUT/'manual.md').write_bytes((ROOT/MANUAL).read_bytes())
    for name,p in DOCUMENTS.items():
        body=render(p.read_text('utf8'),name)
        page='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(p.stem)+' · 오디오북 제작 자료</title><link rel="stylesheet" href="../style.css"><main class="ref-main"><a class="back" href="../">← 전체 제작 매뉴얼</a><p><a href="../sources/'+name+'">원문 Markdown</a></p><article>'+body+'</article></main><script src="../site.js" defer></script></html>'
        (OUT/'reference'/ref_name(name)).write_text(page,'utf8')
    headings=re.findall(r'^## (\d\d)\. (.+)',manual,re.M)
    toc=''.join(f'<a href="#step-{n}">{n} · {html.escape(label)}</a>' for n,label in headings)
    groups={}
    for entry in entries:groups.setdefault(entry['path'].split('/')[0],[]).append(entry)
    library=[]
    for group,items in groups.items():
        links=[]
        for entry in items:
            name=entry['path'];address='reference/'+ref_name(name) if name in DOCUMENTS else entry['url']
            links.append(f'<a href="{address}">{html.escape(name)}</a>')
        library.append(f'<details><summary>{html.escape(group)} · {len(items)}개 파일</summary><div class="file-list">'+''.join(links)+'</div></details>')
    body=render(manual,MANUAL)
    page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="TTS HTML 제작, 장별 MP3 ZIP 검증, 화자 음량 보정, Whisper 단어 타이밍과 읽기 사이트 배포를 소스까지 재현하는 AI 참고 매뉴얼."><title>TTS HTML → 오디오북 읽기 사이트 · 재현 매뉴얼</title><link rel="canonical" href="'''+URL+'''"><link rel="stylesheet" href="style.css"><link rel="alternate" type="text/markdown" href="manual.md" title="AI용 전체 매뉴얼"><script src="site.js" defer></script></head><body><a class="skip" href="#manual">본문 바로가기</a><header class="mast"><div class="eyebrow">AUDIOBOOK PRODUCTION / REPRODUCIBLE PLAYBOOK</div><h1>TTS HTML에서<br>듣고 읽는 웹사이트까지.</h1><p class="lead">문장별 연기 설계와 Canvas 실행, MP3 ZIP 입고부터 음량 보정·Whisper 하이라이트·오프라인 배포까지. 작업을 이어받는 AI가 실제 소스와 함께 재현할 수 있는 제작 매뉴얼입니다.</p><div class="actions"><a class="primary" href="#manual">제작 절차 읽기</a><a href="manual.md" download>전체 Markdown</a><a href="reproduction-source.zip" download>전체 재현 소스 ZIP</a><a href="llms.txt">AI 시작 문서</a><a href="https://github.com/kingspledu/audiobook-reader-skill">GitHub</a></div><div class="flow"><span>01 읽기 HTML</span><span>02 문장별 TTS HTML</span><span>03 개별 MP3 ZIP</span><span>04 음량·Whisper</span><span>05 읽기 사이트·검증·배포</span></div><p class="notice">2026-12-06 기준. 실제 제작 소스·문서 전문을 포함합니다. 기존 사이트 추가와 새 프로젝트 제작을 구분하며, 자동 검사·실제 Canvas 생성·청취·실기기 검증 결과도 따로 기록합니다. <a href="verification.json">이번 검증 결과</a> · <a href="ai-manifest.json">파일 해시 색인</a></p></header><main class="shell"><aside><label for="toc-search">제작 목차 검색</label><input id="toc-search" type="search" placeholder="Whisper, ZIP, 가로모드…"><p id="toc-count">'''+str(len(headings))+'''개 항목</p><button id="toc-toggle" type="button" aria-expanded="false" aria-controls="toc">목차 펼치기 / 접기</button><nav id="toc" aria-label="제작 매뉴얼 목차">'''+toc+'''<a href="#source-library">문서 전문·실행 소스 자료실</a></nav></aside><article id="manual">'''+body+'''<section class="library" id="source-library"><h2>문서 전문·실행 소스 자료실</h2><p>모든 링크는 현재 포함된 파일입니다. Markdown 문서는 전문 읽기 페이지와 원문을, 코드는 UTF-8 원본을 제공합니다. 소스 ZIP과 AI 색인에서 각 파일의 바이트 수·SHA-256을 확인할 수 있습니다.</p>'''+''.join(library)+'''</section></article></main><footer>기준 소스: kingspledu/audiobook-reader-skill · <a href="manual.md">Markdown</a> · <a href="ai-manifest.json">AI 색인</a> · <a href="verification.json">검증 범위</a><br>이 페이지에서 음성을 생성하지 않습니다. 원문·음성·키·개인 다운로드 경로는 제작자가 별도로 준비합니다.</footer></body></html>'''
    (OUT/'index.html').write_text(page,'utf8');(OUT/'.nojekyll').touch()
    archive=OUT/'reproduction-source.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info=zipfile.ZipInfo(p.relative_to(ROOT).as_posix(),date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,p.read_bytes())
        info=zipfile.ZipInfo('CONTENT_MANIFEST.json',date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,source_manifest)
    report=ROOT/'verification/PLAYBOOK_VERIFICATION.json'
    verification=json.loads(report.read_text('utf8')) if report.exists() else {'status':'NOT_RUN','actual_canvas_generation':False,'actual_listening':False,'physical_devices':False}
    supplements={}
    for name in ('PLAYBOOK_KARAOKE.json','PLAYBOOK_FULLSCREEN.json','PLAYBOOK_READER_FEATURES.json','PLAYBOOK_PIPELINE.json','PLAYBOOK_CANVAS_ZIP.json'):
        path=ROOT/'verification'/name
        if path.exists():supplements[name]=json.loads(path.read_text('utf8'))
    verification['additional_current_checks']=supplements
    (OUT/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n','utf8')
    manifest=dict(schema='audiobook-playbook-1',date='2026-12-06',canonical_url=URL,
        start_here='llms.txt',manual='manual.md',verification='verification.json',
        scope=dict(language='English alignment profile; TTS can use input language',fresh_reader='chapters 1..29, 3 volumes',incremental='explicit existing HTML chapters 1..99'),
        source_archive=dict(url=archive.name,bytes=archive.stat().st_size,sha256=sha(archive.read_bytes())),
        manual_sha256=sha((OUT/'manual.md').read_bytes()),documents=[dict(source=n,url='reference/'+ref_name(n)) for n in DOCUMENTS],files=entries)
    (OUT/'ai-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
    (OUT/'llms.txt').write_text('# Audiobook production playbook\n\nCanonical: '+URL+'\n\nRead these without executing browser JavaScript:\n- '+URL+'manual.md — complete Korean reproducible workflow\n- '+URL+'ai-manifest.json — schemas, file inventory, SHA-256 and source ZIP\n- '+URL+'verification.json — exact automatic and unperformed human/device checks\n- '+URL+'reproduction-source.zip — TTS renderer, templates, reader runtime, incremental importer, tests and docs\n\nPreserve source text and stable IDs. Use a new staging workspace. Canvas host only, no key input. Keep MP3s separate; browser-only paragraph cuts. Do not invent word times or claim forced alignment validates speech. Inspect profile limits before execution. Do not claim actual Canvas generation, listening or physical-device checks from mocks.\n','utf8')
    print(json.dumps(dict(status='BUILT',sources=len(entries),documents=len(DOCUMENTS),sections=len(headings),archive_bytes=archive.stat().st_size,html_bytes=len(page.encode('utf8')))))
if __name__=='__main__':main()
