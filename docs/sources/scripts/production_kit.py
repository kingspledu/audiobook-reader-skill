"""Reproducible art, scan, vocabulary, reader and print tools. See --help.

No model calls, approval inference or publication side effects. Work in an empty
output directory; images, rights-cleared book text and editorial reviews are inputs.
"""
from pathlib import Path
from string import Template
import argparse,ast,hashlib,html,json,re,shutil,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
PIPE=ROOT/'assets/reader-pipeline/production'
def load(p):return json.loads(Path(p).read_text('utf-8-sig'))
def save(p,data):p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def need(test,message):
    if not test:raise ValueError(message)
def local(root,name):
    p=(root/name).resolve();need(p.is_relative_to(root.resolve()) and p.is_file(),'Missing/outside resource: '+str(name));return p
def fresh(p):
    p=Path(p);need(not p.exists() or not any(p.iterdir()),'Use an empty output directory');p.mkdir(parents=True,exist_ok=True);return p
def source(book):
    ids={};paragraphs={};numbers=[]
    for c in book['chapters']:
        n=c['number'];need(type(n)is int and n>0 and n not in numbers,'Unique positive chapter numbers required');numbers.append(n)
        need(type(c.get('volume'))is int and c['volume']>0,'Explicit chapter volume required')
        for p in c['paragraphs']:
            pid=p['id'];need(pid not in paragraphs,'Duplicate paragraph ID');paragraphs[pid]=p
            for s in p['sentences']:
                need(s['id'] not in ids and isinstance(s['text'],str) and s['text'].strip(),'Duplicate/empty sentence')
                ids[s['id']]=dict(s,chapter=n,paragraph_id=pid)
    need(numbers==sorted(numbers),'Keep original ascending chapter order')
    return ids,paragraphs

def art(args):
    plan=load(args.plan);book=load(args.book);ids,paragraphs=source(book);assets=args.plan.parent
    need(plan['grid']==[4,4] and len(plan['scenes'])==16,'Exactly 4x4 / 16 scenes required')
    seen=set();positions={sid:i for i,sid in enumerate(ids)};last=-1;references={}
    for cid,c in plan['characters'].items():
        need(c.get('source_facts') and c.get('design_choices') and c.get('approval_evidence'),'Separate source facts/design/review required')
        need(c.get('approved') is True,'Character reference not approved: '+cid)
        for name in c['references']:references[name]=digest(local(assets,name).read_bytes())
    anchors=[]
    for s in plan['scenes']:
        need(s['id'] not in seen,'Duplicate scene');seen.add(s['id'])
        need(s['sentence_id'] in ids and s['insert_before_paragraph_id'] in paragraphs,'Missing art anchor')
        need(ids[s['sentence_id']]['paragraph_id']==s['insert_before_paragraph_id'],'Art sentence/paragraph mismatch')
        need(positions[s['sentence_id']]>=last,'Scenes out of narrative order');last=positions[s['sentence_id']]
        need(s['characters'] and all(cid in plan['characters'] for cid in s['characters']),'Unknown/empty scene cast')
        for k in ('action','camera','location','continuity','source_quote'):need(s.get(k),'Missing '+k)
        need(s['source_quote'] in ids[s['sentence_id']]['text'],'Scene quotation absent from source')
        anchors.append(last)
    prompts=['Generate one 4x4 contact sheet of 16 distinct story scenes in row-major order. No captions, letters, panel numbers or speech balloons. Keep equal cells, consistent characters and the supplied approved visual references. This prompt does not replace attaching the actual references.','STYLE: '+plan['style']]
    prompts.extend(f"CELL {i+1}: {s['id']} | {s['characters']} | {s['action']} | camera {s['camera']} | {s['location']} | continuity {s['continuity']}" for i,s in enumerate(plan['scenes']))
    out=fresh(args.out);(out/'PROMPT.txt').write_text('\n'.join(prompts)+'\n','utf8')
    report=dict(schema='scene-production-1',batch_id=plan['batch_id'],reference_sha256=references,
        scenes=plan['scenes'],review_required=['face/age/hair/clothes','correct actor relationship','action matches source','distinct composition','chronological continuity','cell borders and text artifacts'],
        sentence_gaps=[b-a for a,b in zip(anchors,anchors[1:])],actual_model_generated=False)
    save(out/'BATCH.json',report)
    if args.grid:
        from PIL import Image,ImageOps,ImageDraw
        need(plan.get('grid_reviewed') is True and plan.get('grid_review_evidence'),'Grid must be visually reviewed before integration')
        im=ImageOps.exif_transpose(Image.open(args.grid)).convert('RGB');w,h=im.size
        need(w>=400 and h>=400 and 0<=args.inset<min(w,h)//8,'Grid too small or inset invalid')
        thumbs=[]
        for i,s in enumerate(plan['scenes']):
            x=i%4;y=i//4;a=x*w//4+args.inset;b=y*h//4+args.inset;c=(x+1)*w//4-args.inset;d=(y+1)*h//4-args.inset
            cell=im.crop((a,b,c,d));name=s['id']+'.webp';need(re.fullmatch(r'[A-Za-z0-9_-]+',s['id']),'Unsafe scene ID')
            cell.save(out/name,'WEBP',quality=92);s['image']=name;s['image_sha256']=digest((out/name).read_bytes());s['crop_box']=[a,b,c,d];s['pixel_size']=list(cell.size)
            thumb=cell.copy();thumb.thumbnail((200,160));thumbs.append(thumb)
        contact=Image.new('RGB',(800,720),'white');draw=ImageDraw.Draw(contact)
        for i,t in enumerate(thumbs):x=(i%4)*200;y=(i//4)*180;contact.paste(t,(x,y));draw.text((x+4,y+160),str(i+1)+' '+plan['scenes'][i]['id'],fill='black')
        contact.save(out/'CONTACT.png');report['grid_sha256']=digest(args.grid.read_bytes());report['grid_review_evidence']=plan['grid_review_evidence'];save(out/'BATCH.json',report)
    print(json.dumps({'status':'PASS','scenes':16,'out':str(out)}))

def scan(args):
    import fitz
    out=fresh(args.out);pdf=fitz.open(args.pdf)
    if not args.order:
        rows=[];thumbs=[]
        for i,page in enumerate(pdf):
            pix=page.get_pixmap(matrix=fitz.Matrix(args.dpi/72,args.dpi/72));name=f'physical-{i+1:04}.png';pix.save(str(out/name))
            rows.append(dict(physical_page=i+1,printed_page=None,rotate=0,deskew_degrees=0,image=name,chapter=None,include=True,reviewed=False))
        save(out/'PAGE_ORDER_DRAFT.json',dict(pdf_sha256=digest(args.pdf.read_bytes()),pages=rows,approved=False))
        from PIL import Image,ImageDraw
        contact=Image.new('RGB',(800,230*((len(rows)+3)//4)),'white');d=ImageDraw.Draw(contact)
        for i,row in enumerate(rows):
            im=Image.open(out/row['image']);im.thumbnail((190,200));x=i%4*200;y=i//4*230;contact.paste(im,(x,y));d.text((x+4,y+205),str(row['physical_page']),fill='black')
        contact.save(out/'CONTACT.png');print('Draft only: visually record printed folios, chapter ranges, rotations and order before extraction');return
    plan=load(args.order);need(plan['pdf_sha256']==digest(args.pdf.read_bytes()) and plan.get('approved') is True,'PDF hash/order approval mismatch')
    rows=plan['pages'];need(sorted(p['physical_page'] for p in rows)==list(range(1,len(pdf)+1)),'List every physical page once, including excluded blanks')
    need(all(p.get('reviewed') is True for p in rows),'Page order not reviewed')
    report=[]
    for row in rows:
        if not row['include']:continue
        page=pdf[row['physical_page']-1];text=page.get_text(sort=True)
        if args.ocr:
            from PIL import Image
            import pytesseract
            pix=page.get_pixmap(matrix=fitz.Matrix(args.dpi/72,args.dpi/72));im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
            im=im.rotate(float(row.get('rotate',0))+float(row.get('deskew_degrees',0)),expand=True,fillcolor='white')
            im.save(out/f"page-{row['physical_page']:04}.png")
            if args.tesseract:pytesseract.pytesseract.tesseract_cmd=str(args.tesseract)
            text=pytesseract.image_to_string(im,lang=args.language,config='--psm 6')
            details=pytesseract.image_to_data(im,lang=args.language,config='--psm 6',output_type=pytesseract.Output.DICT)
            save(out/f"page-{row['physical_page']:04}-ocr.json",details)
        else:need(not row.get('rotate') and not row.get('deskew_degrees'),'Rotated pages require OCR or separately reviewed extracted text')
        name=f"page-{row['physical_page']:04}.txt";(out/name).write_text(text,'utf8')
        report.append(dict(row,text_file=name,text_sha256=digest(text.encode('utf8')),raw_extraction=True))
    save(out/'EXTRACTION.json',dict(pages=report,pdf_sha256=plan['pdf_sha256'],ocr=args.ocr,full_character_proofread=False))
    print(json.dumps({'status':'EXTRACTED_REVIEW_REQUIRED','pages':len(report),'ocr':args.ocr}))

def vocab(args):
    book=load(args.book);ids,_=source(book);counts={c['number']:0 for c in book['chapters']};seen=set();rows=[]
    for item in book.get('vocabulary',[]):
        need(item['id'] not in seen,'Duplicate vocabulary ID');seen.add(item['id'])
        need(item['sentence_id'] in ids and item.get('meaning') and item.get('term'),'Incomplete contextual vocabulary')
        s=ids[item['sentence_id']];start=item.get('start',s['text'].find(item['term']));end=start+len(item['term'])
        need(start>=0 and s['text'][start:end]==item['term'],'Term not at specified source position')
        counts[s['chapter']]+=1;rows.append(dict(item,start=start,end=end,chapter=s['chapter']))
    occupied={}
    for r in rows:
        spans=occupied.setdefault(r['sentence_id'],[]);need(all(r['end']<=a or r['start']>=b for a,b in spans),'Overlapping vocabulary terms');spans.append((r['start'],r['end']))
    report=dict(schema='context-vocabulary-1',items=rows,chapter_counts=counts,chapters_without_vocabulary=[n for n,count in counts.items() if not count],
                sentences_without_vocabulary=[sid for sid in ids if sid not in occupied],semantic_meanings_reviewed=False)
    if args.out:save(args.out,report)
    return report

def reader(args):
    book=load(args.book);ids,paragraphs=source(book);need(re.fullmatch('[a-z0-9-]+',book['book_id']),'Unique lowercase book_id required')
    report=vocab(argparse.Namespace(book=args.book,out=None));out=fresh(args.out);assets=args.book.resolve().parent
    sys.path.insert(0,str(PIPE));from build_reading_html import make_icon
    groups={}
    for c in book['chapters']:groups.setdefault(c['volume'],[]).append(c)
    vocabulary={x['id']:dict(word=x['term'],meaning=x['meaning'],sentenceMeaning=x.get('sentenceMeaning','')) for x in report['items']}
    for volume,chapters in groups.items():
        folder=out/f'volume-{volume}';(folder/'assets').mkdir(parents=True)
        for name in ('style.css','app.js','pwa.js'):shutil.copyfile(PIPE/'reader-template'/name,folder/name)
        body=[];toc=[]
        for c in chapters:
            label=c.get('label',f"Chapter {c['number']}");toc.append(f'<a href="#chapter-{c["number"]:03}">{html.escape(label)}</a>')
            body.append(f'<section class="chapter" id="chapter-{c["number"]:03}"><header class="chapter-head"><span>{html.escape(label)}</span><h3>{html.escape(c["title"])}</h3></header>')
            for p in c['paragraphs']:
                if p.get('image'):
                    image=local(assets,p['image']);name=digest(image.read_bytes())[:16]+image.suffix.lower();shutil.copyfile(image,folder/'assets'/name)
                    body.append(f'<figure data-scene="{html.escape(p.get("scene_id",p["id"]),quote=True)}"><img src="assets/{name}" alt="{html.escape(p.get("alt","Scene illustration"),quote=True)}" loading="lazy"></figure>')
                body.append(f'<div class="story-text" id="{html.escape(p["id"],quote=True)}" data-paragraph="true">')
                for s in p['sentences']:
                    matches=sorted([r for r in report['items'] if r['sentence_id']==s['id']],key=lambda r:r['start']);pos=0;parts=[]
                    for r in matches:
                        parts.append(html.escape(s['text'][pos:r['start']]))
                        parts.append(f'<button class="vocab-word" data-vocab="{html.escape(r["id"],quote=True)}" type="button" aria-expanded="false">{html.escape(s["text"][r["start"]:r["end"]])}</button>');pos=r['end']
                    parts.append(html.escape(s['text'][pos:]));body.append(f'<span class="reading-sentence" data-sentence="{html.escape(s["id"],quote=True)}">'+''.join(parts)+'</span>')
                body.append('</div>')
            body.append('</section>')
        links=' '.join(f'<a href="../volume-{v}/">Volume {v}</a>' for v in groups)
        if book.get('characters'):links+=' <a href="../characters/">Characters</a>'
        page=Template((PIPE/'reader-template/index.html').read_text('utf8')).substitute(story_id=book['book_id']+f'-volume-{volume}',title=html.escape(book['title']),description=f'Volume {volume}',toc=''.join(toc),volumes=links,chapters=''.join(body),vocabulary=json.dumps(vocabulary,ensure_ascii=False).replace('<','\\u003c'))
        for size in (192,512):make_icon(folder/f'assets/app-icon-{size}.png',size)
        save(folder/'manifest.webmanifest',dict(id=book['book_id']+f'-{volume}',name=book['title'],short_name=book['title'][:20],start_url='./',scope='./',display='standalone',icons=[dict(src=f'assets/app-icon-{n}.png',sizes=f'{n}x{n}',type='image/png') for n in (192,512)]))
        for name in ('clip-player.js','media-player.js','audiobook.js','audiobook.css','landscape-reader.js','landscape-reader.css'):shutil.copyfile(PIPE/name,folder/name)
        shutil.copyfile(PIPE/'offline-v2.js',folder/'offline.js')
        page=page.replace('</head>','<link rel="stylesheet" href="audiobook.css"><link rel="stylesheet" href="landscape-reader.css"></head>')
        page=page.replace('</body>',''.join(f'<script src="{n}" defer></script>' for n in ['clip-player.js','media-player.js','audiobook.js','offline.js','landscape-reader.js'])+'</body>')
        (folder/'index.html').write_text(page,'utf8')
        save(folder/'audio/catalog.json',dict(chapters=[],missing_chapters=[c['number'] for c in chapters]))
        # Reuse the inspected source SW and retain the offline.js cache-name contract.
        tree=ast.parse((PIPE/'install_offline_v2.py').read_text('utf8'))
        loop=next(n for n in tree.body if isinstance(n,ast.For));assignment=next(n for n in loop.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='sw' for t in n.targets))
        sw=assignment.value.func.value.value.replace('VOLUME',str(volume))
        sw=sw.replace("PREFIX='story-reader-tiger-volume-",f"PREFIX='{book['book_id']}-volume-")
        sw=sw.replace("'./offline.js']","'./offline.js','./landscape-reader.js','./landscape-reader.css']")
        sw=sw.replace("catch{return await saved()||await caches.match(request,{ignoreSearch:true})||Response.error();}","catch{const core=await caches.open(CORE);return await core.match(request,{ignoreSearch:true})||await saved()||Response.error();}")
        (folder/'sw.js').write_text(sw,'utf8')
        files=sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file())
        save(folder/'offline-manifest.json',dict(files=files,bytes=sum((folder/n).stat().st_size for n in files),sha256={n:digest((folder/n).read_bytes()) for n in files}))
    if book.get('characters'):
        from build_character_sheets import build
        build(book,assets,out/'characters')
    (out/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>'+html.escape(book['title'])+'</title>'+''.join(f'<p><a href="volume-{v}/">Volume {v}</a></p>' for v in groups),'utf8');(out/'.nojekyll').touch()
    save(out/'PROFILE.json',dict(schema='extended-reader-1',book_id=book['book_id'],volumes=list(groups),chapters=[dict(number=c['number'],volume=c['volume'],kind=c.get('kind','chapter'),label=c.get('label')) for c in book['chapters']],sentences=len(ids),language=book.get('language','en'),audio_alignment_language='English only',vocabulary=report))
    print(json.dumps({'status':'PASS','chapters':len(book['chapters']),'volumes':len(groups),'sentences':len(ids)}))

def printing(args):
    book=load(args.book);source(book);report=vocab(argparse.Namespace(book=args.book,out=None));out=fresh(args.out)
    parts=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(book['title'])+'</title><style>@page{size:B5;margin:14mm}body{font:16px/1.8 system-ui;color:#18332b;margin:auto;max-width:900px;padding:20px}h1{font-size:28px}h2{break-after:avoid}.sentence-row{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:18px;break-inside:avoid;align-items:start;margin:10px 0}.words{font-size:12px;line-height:1.55;align-self:start}.paragraph{margin:22px 0}.spoken{white-space:pre-wrap}img{width:66.666%;display:block;float:left;margin:10px 18px 12px 0}.paragraph:nth-of-type(even) img{float:right;margin-left:18px;margin-right:0}.paragraph:after{content:"";display:block;clear:both}@media print{body{padding:0;max-width:none}.print-button{display:none}}@media(max-width:600px){.sentence-row{gap:10px}}</style></head><body><button class="print-button" onclick="print()">인쇄 / PDF 저장</button><h1>'+html.escape(book['title'])+'</h1>']
    for c in book['chapters']:
        parts.append('<h2>'+html.escape(c['title'])+'</h2>')
        for p in c['paragraphs']:
            parts.append('<div class="paragraph">')
            if p.get('image'):
                im=local(args.book.parent,p['image']);name=digest(im.read_bytes())[:16]+im.suffix.lower();shutil.copyfile(im,out/name);parts.append('<img src="'+name+'" alt="'+html.escape(p.get('alt','Scene'),quote=True)+'">')
            for s in p['sentences']:
                words=[r for r in report['items'] if r['sentence_id']==s['id']]
                parts.append('<div class="sentence-row" data-sentence="'+html.escape(s['id'],quote=True)+'"><div class="spoken">'+html.escape(s['text'])+'</div><aside class="words">'+'<br>'.join(html.escape(r['term']+' — '+r['meaning']) for r in words)+'</aside></div>')
            parts.append('</div>')
    # The illustration width is relative to the normal text column (2/3 of
    # the page), not to the entire page including the vocabulary column.
    parts.append('<style>.paragraph{break-inside:avoid}img{width:44.444%;max-height:65mm;object-fit:contain}</style></body></html>');(out/'index.html').write_text('\n'.join(parts),'utf8')
    print('Print HTML ready; use serve/Chromium print, not canvas.toDataURL. Long rows need a visual pagination check.')

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    for name in ('reader','print','vocab'):
        a=sub.add_parser(name);a.add_argument('--book',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('art');a.add_argument('--book',type=Path,required=True);a.add_argument('--plan',type=Path,required=True);a.add_argument('--grid',type=Path);a.add_argument('--inset',type=int,default=0);a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('scan');a.add_argument('--pdf',type=Path,required=True);a.add_argument('--order',type=Path);a.add_argument('--out',type=Path,required=True);a.add_argument('--ocr',action='store_true');a.add_argument('--dpi',type=int,default=180);a.add_argument('--language',default='eng');a.add_argument('--tesseract',type=Path)
    args=p.parse_args();{'reader':reader,'print':printing,'vocab':vocab,'art':art,'scan':scan}[args.command](args)
if __name__=='__main__':main()
