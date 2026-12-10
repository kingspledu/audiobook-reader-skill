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
                elif name and (ROOT/name).is_dir():address='https://github.com/kingspledu/audiobook-reader-skill/tree/main/'+name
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
document.querySelectorAll('pre').forEach(pre=>{if(!pre.querySelector('code'))return;const b=document.createElement('button');b.type='button';b.textContent='코드 복사';b.addEventListener('click',async()=>{const text=pre.querySelector('code').textContent;try{await navigator.clipboard.writeText(text);b.textContent='복사 완료';setTimeout(()=>b.textContent='코드 복사',1800)}catch{let t=pre.nextElementSibling;if(!t?.classList.contains('copy-fallback')){t=document.createElement('textarea');t.className='copy-fallback';t.setAttribute('aria-label','수동 복사할 코드');pre.after(t)}t.value=text;t.focus();t.select();b.textContent='아래에서 수동 복사'}});pre.prepend(b)});
const search=document.querySelector('#toc-search'),links=[...document.querySelectorAll('#toc a')],aside=document.querySelector('aside'),toggle=document.querySelector('#toc-toggle');
const index=links.map(a=>{let node=document.querySelector(a.getAttribute('href')),text=a.textContent;if(node){text+=' '+node.textContent;if(node.tagName==='H2')while((node=node.nextElementSibling)&&node.tagName!=='H2')text+=' '+node.textContent}return {a,text:text.toLocaleLowerCase()}});
function expand(value){aside?.classList.toggle('expanded',value);toggle?.setAttribute('aria-expanded',String(value))}
function filter(){const q=search.value.trim().toLocaleLowerCase();let count=0;index.forEach(item=>{item.a.hidden=q&&!item.text.includes(q);if(!item.a.hidden)count++});document.querySelector('#toc-count').textContent=count+'개 항목'+(q?' · 본문 포함 검색':'');document.querySelector('#toc-empty').hidden=count!==0;if(q)expand(true)}
search?.addEventListener('input',filter);document.querySelector('#clear-search')?.addEventListener('click',()=>{search.value='';filter();search.focus()});toggle?.addEventListener('click',()=>expand(!aside.classList.contains('expanded')));
links.forEach(a=>a.addEventListener('click',()=>{if(matchMedia('(max-width:900px)').matches)expand(false)}));
const progress=document.querySelector('#doc-progress');if(progress){addEventListener('scroll',()=>{const height=document.documentElement.scrollHeight-innerHeight;progress.style.width=(height>0?Math.min(100,Math.max(0,scrollY/height*100)):0)+'%'},{passive:true})}
document.querySelector('#copy-ai-url')?.addEventListener('click',async e=>{const address=new URL('llms.txt',location.href).href;try{await navigator.clipboard.writeText(address);e.target.textContent='AI 주소 복사 완료'}catch{document.querySelector('#ai-address').hidden=false}});
if('IntersectionObserver'in window&&links.length){const observer=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting){links.forEach(a=>{if(a.hash==='#'+entry.target.id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')})}},{rootMargin:'0px 0px -70% 0px'});document.querySelectorAll('#manual h2[id]').forEach(h=>observer.observe(h))}
'''
DOCUMENTS={}
def main():
    global DOCUMENTS
    from verify_pronunciation_canvas import verify_public_templates
    verify_public_templates()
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
    adjusted_style=STYLE+'\n#toc-toggle{display:none}a{overflow-wrap:anywhere}[hidden]{display:none!important}.copy-fallback{width:100%;min-height:180px;font:13px/1.5 ui-monospace,monospace}#doc-progress{position:fixed;top:0;left:0;height:3px;background:#1b6557;z-index:20;width:0}#clear-search,#toc-toggle{padding:7px 10px;border:1px solid #adbbb5;border-radius:7px;background:white;cursor:pointer}#toc a[aria-current]{border-color:var(--green);background:var(--soft);font-weight:700}#toc-empty{color:#8d3522}.route-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0}.route-cards a{padding:17px;background:white;border:1px solid var(--line);border-radius:10px;text-decoration:none}.route-cards strong{display:block}.route-cards small{color:var(--muted)}@media(max-width:900px){.mast h1{font-size:32px}#toc-toggle{display:inline-block}.route-cards{grid-template-columns:1fr}}\n'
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
    page=page.replace('<body>','<body><div id="doc-progress" aria-hidden="true"></div>',1)
    page=page.replace('제작 목차 검색','제작 내용 검색').replace('placeholder="Whisper, ZIP, 가로모드…"','placeholder="억양, 검수 대본, Whisper…"')
    page=page.replace('<p id="toc-count">','<button id="clear-search" type="button">검색 지우기</button><p id="toc-empty" hidden role="status">일치하는 내용이 없습니다. 다른 검색어를 입력하세요.</p><p id="toc-count" role="status" aria-live="polite">')
    cards='<div class="route-cards"><a href="#step-07"><strong>새 TTS 제작</strong><small>검수 대본 → 검수 기록 → Canvas HTML</small></a><a href="#step-11"><strong>기존 사이트에 ZIP 추가</strong><small>본문 보존 → 음량·Whisper → 추가 배포</small></a><a href="review-example/"><strong>검수 대본 예제 보기</strong><small>별도 원문·연기 지시·배역 프로필 확인</small></a></div>'
    page=page.replace('<div class="flow">',cards+'<div class="flow">',1)
    page=page.replace('<a href="manual.md" download>전체 Markdown</a>', '<a href="reference/references-PRONUNCIATION_CANVAS_CONTRACT.html">발음 제작 필수 규격</a><a href="manual.md" download>전체 Markdown</a>',1)
    page=page.replace('<a href="manual.md" download>전체 Markdown</a>', '<a href="reference/references-MY_WEIRD_SCHOOL_PRONUNCIATION_RELEASE.html">My Weird School 재현 자료</a><a href="manual.md" download>전체 Markdown</a>',1)
    page=page.replace('<a href="llms.txt">AI 시작 문서</a>','<a href="llms.txt">AI 시작 문서</a><button id="copy-ai-url" type="button">AI 참조 주소 복사</button>')
    page=page.replace('<main class="shell">','<p id="ai-address" hidden class="ref-main"><a href="llms.txt">'+URL+'llms.txt</a></p><main class="shell">')
    page=page.replace('<a href="verification.json">이번 검증 결과</a>','<a href="verification.html">이번 검증 결과</a>')
    page=page.replace('<a href="llms.txt">AI 시작 문서</a>','<a href="production-kit/">전체 제작 리소스</a><a href="llms.txt">AI 시작 문서</a>',1)
    (OUT/'index.html').write_text(page,'utf8');(OUT/'.nojekyll').touch()
    example=ROOT/'assets/gemini-canvas-tts/assets/demo-drama/script-review'
    if example.exists():
        target=OUT/'review-example';target.mkdir(exist_ok=True)
        for name in ('DRAMA_SCRIPT.md','REVIEW_MANIFEST.json','REVIEW_RECEIPT.json'):(target/name).write_bytes((example/name).read_bytes())
        demo=(example/'DRAMA_SCRIPT.html').read_text('utf8').replace('<h1>','<nav><a href="../">← 전체 제작 매뉴얼</a> · <a href="DRAMA_SCRIPT.md">대본 Markdown</a></nav><h1>',1)
        (target/'index.html').write_text(demo,'utf8')
    archive=OUT/'reproduction-source.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info=zipfile.ZipInfo(p.relative_to(ROOT).as_posix(),date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,p.read_bytes())
        info=zipfile.ZipInfo('CONTENT_MANIFEST.json',date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,source_manifest)
    report=ROOT/'verification/PLAYBOOK_VERIFICATION.json'
    verification=json.loads(report.read_text('utf8')) if report.exists() else {'status':'NOT_RUN','actual_canvas_generation':False,'actual_listening':False,'physical_devices':False}
    supplements={}
    for name in ('PLAYBOOK_KARAOKE.json','PLAYBOOK_FULLSCREEN.json','PLAYBOOK_READER_FEATURES.json','PLAYBOOK_PIPELINE.json','PLAYBOOK_CANVAS_ZIP.json','DRAMA_WORKFLOW.json','PRODUCTION_KIT.json'):
        path=ROOT/'verification'/name
        if path.exists():supplements[name]=json.loads(path.read_text('utf8'))
    verification['additional_current_checks']=supplements
    (OUT/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n','utf8')
    status=html.escape(verification['status'])
    summary='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>제작 매뉴얼 검증 결과</title><link rel="stylesheet" href="style.css"></head><body><main class="ref-main"><a href="./">← 제작 매뉴얼</a><h1>검증 결과</h1><p>전체 자동 검증: <strong>'+status+'</strong></p><p>검증은 코드·메타데이터·실행 경로의 확인입니다. 실제 음성의 억양·연기 품질을 자동으로 증명하지 않습니다.</p><table><tr><th>구분</th><th>이번 실시 여부</th></tr><tr><td>새 폴더 재현·본문/ZIP 보존·브라우저 검사</td><td>'+status+'</td></tr><tr><td>실제 Gemini Canvas 음성 생성</td><td>미실시</td></tr><tr><td>실제 사람 청취·억양 검수</td><td>미실시</td></tr><tr><td>Android·iPhone 실기기 잠금 재생</td><td>미실시</td></tr></table><h2>세부 검사</h2><pre>'+html.escape(json.dumps(verification,ensure_ascii=False,indent=2))+'</pre><p><a href="verification.json">기계 판독용 JSON</a></p></main></body></html>'
    (OUT/'verification.html').write_text(summary,'utf8')
    from build_resource_hub import build as build_resources
    resource_count=build_resources()
    manifest=dict(schema='audiobook-playbook-1',manual_revision=3,date='2026-12-06',canonical_url=URL,
        start_here='llms.txt',manual='manual.md',verification='verification.json',review_example='review-example/',production_contract='dramatic-tts-2',
        pronunciation_contract=dict(reference='reference/references-PRONUNCIATION_CANVAS_CONTRACT.html',profile='sources/assets/pronunciation-canvas/profile.json',verifier='sources/scripts/verify_pronunciation_canvas.py'),
        my_weird_school_release=dict(reference='reference/references-MY_WEIRD_SCHOOL_PRONUNCIATION_RELEASE.html',receipt='sources/assets/pronunciation-canvas/my-weird-school/release-verification.json',verifier='sources/scripts/verify_mws_pronunciation_release.py'),
        supplementary_resources='production-kit/',supplementary_manifest='production-kit/resources.json',
        scope=dict(language='English alignment profile; TTS can use input language',fresh_reader='legacy profile chapters 1..29, 3 volumes; extended production_kit reader accepts explicit positive chapter/volume numbers',incremental='explicit existing HTML chapters 1..99'),
        source_archive=dict(url=archive.name,bytes=archive.stat().st_size,sha256=sha(archive.read_bytes())),
        manual_sha256=sha((OUT/'manual.md').read_bytes()),documents=[dict(source=n,url='reference/'+ref_name(n)) for n in DOCUMENTS],files=entries)
    (OUT/'ai-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
    (OUT/'llms.txt').write_text('# Audiobook production playbook\n\nCanonical: '+URL+'\n\nRead these without executing browser JavaScript:\n- '+URL+'manual.md — complete Korean reproducible workflow, revision 2\n- '+URL+'ai-manifest.json — schemas, file inventory, SHA-256 and source ZIP\n- '+URL+'sources/references/DRAMATIC_SCRIPT_REVIEW.md — new dramatic-tts-2 contract and exact commands\n- '+URL+'review-example/DRAMA_SCRIPT.md — authored demonstration of separate spoken text, direction and context\n- '+URL+'verification.json — exact automatic and unperformed human/device checks\n- '+URL+'reproduction-source.zip — TTS renderer, templates, reader runtime, incremental importer, tests and docs\n\nNew TTS: freeze body IDs; define cast voice/persona/speech_profile; prepare a separate review HTML/Markdown; review actual text, acting, cues and continuity; record an explicit reviewer attestation; build with the matching REVIEW_RECEIPT.json. Changed input invalidates the receipt. Profiles are natural-language directions, not new model API parameters. Legacy material remains a compatibility path and is never automatically promoted to reviewed v2.\n\nPreserve source text and stable IDs. Use a new staging workspace. Canvas host only, no key input. Keep MP3s separate; browser-only paragraph cuts. Do not invent word times or claim forced alignment validates speech. Inspect profile limits before execution. Do not claim actual Canvas generation, accent consistency, listening or physical-device checks from mocks.\n','utf8')
    llms=(OUT/'llms.txt').read_text('utf8').replace('revision 2','revision 3')+'\nSupplementary production knowledge:\n- '+URL+'production-kit/manual.md — art/character approval, PDF/OCR/source reconstruction, arbitrary chapter/volume reader, all-chapter Canvas, contextual vocabulary, print/PDF, capacity/timing experiment\n- '+URL+'production-kit/resources.json — exact supplementary demo file inventory\nUse scripts/production_kit.py for the extended reader; do not silently broaden the legacy audio pipeline. Scan OCR needs a local Tesseract binary and language data. Capacity and model-quality results require actual manual experiments.\n'
    llms += '\nMandatory workflow for workbook and My Weird School pronunciation:\n- '+URL+'reference/references-PRONUNCIATION_CANVAS_CONTRACT.html — official whole-unit HTML and continuation template\n- '+URL+'sources/assets/pronunciation-canvas/profile.json — Gacrux, 20 items per unit, maximum 1,000 items per HTML\nUse the self-contained sequential Gemini Canvas queue. Generate one MP3 per source item and one ZIP per unit with JSON and CSV indexes. Verify Canvas HTML during the build and validate each ZIP before updating the listening page.\n'
    llms += '\nMy Weird School release and reproducibility: '+URL+'reference/references-MY_WEIRD_SCHOOL_PRONUNCIATION_RELEASE.html\nIncludes the approved two-button C25 fallback, Canvas examples, ordered item indexes, inspected ZIP input and MP3 hashes.\n'
    (OUT/'llms.txt').write_text(llms,'utf8')
    print(json.dumps(dict(status='BUILT',sources=len(entries),documents=len(DOCUMENTS),sections=len(headings),archive_bytes=archive.stat().st_size,html_bytes=len(page.encode('utf8')))))
if __name__=='__main__':main()
