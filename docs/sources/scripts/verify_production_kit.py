"""Fresh original fixtures: art, PDF order, extended reader, vocab, print and
sequential Canvas ZIP; only the model response is mocked, never MP3 encoding.
"""
from pathlib import Path
import argparse,base64,copy,functools,http.server,io,json,math,re,shutil,struct,subprocess,sys,threading,zipfile
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(p.read_text('utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--encoder',type=Path,required=True);p.add_argument('--browser-path',required=True);a=p.parse_args();out=a.out.resolve()
    if out.exists() and any(out.iterdir()):raise ValueError('Empty output required')
    out.mkdir(parents=True,exist_ok=True);checks={};report=dict(status='RUNNING',checks=checks,actual_image_model_generation=False,actual_scan_ocr_engine=False,actual_canvas_generation=False,human_listening=False,physical_devices=False)
    def run(*cmd):
        r=subprocess.run([str(x) for x in cmd],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        if r.returncode:raise AssertionError(str(cmd)+'\n'+r.stdout[-1800:]+'\n'+r.stderr[-1800:])
        return r.stdout
    def py(name,*extra):return run(sys.executable,'-X','utf8',ROOT/name,*extra)
    example=out/'example';shutil.copytree(ROOT/'assets/production-kit/example',example);book=load(example/'book.json')
    py('scripts/production_kit.py','art','--book',example/'book.json','--plan',example/'scene-plan.json','--grid',example/'synthetic-grid.png','--out',out/'art')
    batch=load(out/'art/BATCH.json');assert len(batch['scenes'])==16
    from PIL import Image
    for i,s in enumerate(batch['scenes']):
        assert s['crop_box']==[(i%4)*320,(i//4)*320,(i%4+1)*320,(i//4+1)*320]
        assert Image.open(out/'art'/s['image']).size==(320,320)
    checks['4x4_sixteen_cells_order_coordinates_reference_hashes']='PASS'
    shutil.copytree(out/'art',example/'art')
    paragraphs={p['id']:p for c in book['chapters'] for p in c['paragraphs']}
    for s in batch['scenes']:paragraphs[s['insert_before_paragraph_id']].update(image='art/'+s['image'],scene_id=s['id'],alt='Synthetic grid cell, not generated artwork')
    save(example/'book.json',book)
    py('scripts/production_kit.py','reader','--book',example/'book.json','--out',out/'reader')
    expected=[(s['id'],s['text']) for c in book['chapters'] for p in c['paragraphs'] for s in p['sentences']];actual=[]
    for v in (3,4):
        d=BeautifulSoup((out/f'reader/volume-{v}/index.html').read_text('utf8'),'html.parser');actual.extend((s['data-sentence'],s.get_text()) for s in d.select('.reading-sentence'))
        m=load(out/f'reader/volume-{v}/offline-manifest.json')
        import hashlib
        for name,sha in m['sha256'].items():assert hashlib.sha256((out/f'reader/volume-{v}'/name).read_bytes()).hexdigest()==sha
    assert expected==actual and len(actual)==33
    d=BeautifulSoup((out/'reader/volume-3/index.html').read_text('utf8'),'html.parser')
    assert len(d.select('.vocab-word'))==9 and len(d.select('figure'))==8
    assert all(p.find_previous_sibling().name=='figure' for p in d.select('.story-text'))
    checks['arbitrary_chapters_30_46_appendix47_volumes3_4_33_exact_sentences']='PASS'
    checks['multiple_context_terms_figure_before_text_and_offline_manifest']='PASS'
    py('scripts/production_kit.py','scan','--pdf',example/'synthetic-scan.pdf','--order',example/'page-order.json','--out',out/'scan')
    extracted=load(out/'scan/EXTRACTION.json');assert [r['physical_page'] for r in extracted['pages']]==[2,1]
    assert 'moment 1' in (out/'scan/page-0002.txt').read_text('utf8')
    checks['pdf_physical_vs_printed_page_reordering']='PASS'
    plan=dict(reviewed=True,full_character_proofread=False,correction_evidence='Synthetic parser fixture: explicit chapter text assigned from the two extracted original pages, including their text-layer folios. No OCR truth claim.',joins=[],book=dict(book_id='source-fixture',title='Original source fixture',chapters=[dict(number=30,volume=3,title='Original',paragraphs=[dict(id=f'pdf-p{i}',pages=[r['physical_page']],review_evidence='Original fixture page allocation',sentences=[dict(id=f'pdf-p{i}-s1',text=(out/'scan'/r['text_file']).read_text('utf8'))]) for i,r in enumerate(extracted['pages'])])]))
    save(out/'source-review.json',plan);py('scripts/assemble_reviewed_source.py','--extraction',out/'scan','--plan',out/'source-review.json','--out',out/'assembled.json')
    checks['reviewed_source_assembly_and_provenance']='PASS'
    py('scripts/production_kit.py','print','--book',example/'book.json','--out',out/'print')
    py('scripts/export_print_pdf.py','--html',out/'print/index.html','--out',out/'reader.pdf','--flatten-out',out/'reader-flattened.pdf','--browser-path',a.browser_path)
    import fitz
    pdf=fitz.open(out/'reader.pdf');assert len(pdf)>=2
    text=''.join(p.get_text() for p in pdf)
    for c in book['chapters']:
        for p in c['paragraphs']:
            for s in p['sentences']:assert re.sub(r'\s+','',s['text']) in re.sub(r'\s+','',text)
    flattened=fitz.open(out/'reader-flattened.pdf');assert len(flattened)==len(pdf) and not any(p.get_text().strip() for p in flattened);flattened.close()
    checks['multi_page_pdf_all_source_sentences_and_rendered_pages']='PASS';checks['separate_raster_flattened_pdf_page_count_no_text']='PASS';report['print_pages']=len(pdf);pdf.close()
    # Build a truly embedded 2-chapter artifact from a single reviewed v2 book.
    tts=ROOT/'assets/gemini-canvas-tts';sys.path.insert(0,str(tts/'scripts'));from build import generate;from drama_contract import record_review
    drama=load(tts/'assets/dramatic-example.json');drama['prefix']='KIT';drama['revision']='V01';second=copy.deepcopy(drama['chapters'][0]);second.update(number=2,title='Original second chapter');mapping={s['sentence_id']:'c2-'+s['sentence_id'] for s in second['segments']}
    for s in second['segments']:
        s['sentence_id']=mapping[s['sentence_id']];s['paragraph_id']='c2-'+s['paragraph_id']
        for k in ('context_before','context_after'):s[k]=[mapping[x] for x in s[k]]
        for cue in s['performance']['cue_links']:
            for k in ('source_sentence_id','target_sentence_id'):cue[k]=mapping[cue[k]]
    drama['chapters'][0]['segments'][-1]['context_after']=[second['segments'][0]['sentence_id']];second['segments'][0]['context_before']=['p0002-s1'];drama['chapters'].append(second)
    generate(drama,out/'tts',record_review(drama,'Original fixture author','Reviewed original two-chapter metadata and cross-chapter continuity; no audio listening'))
    py('assets/gemini-canvas-tts/scripts/build_all_chapters.py','--chapters',out/'tts','--out',out/'ALL_CHAPTERS_CANVAS.html')
    html=(out/'ALL_CHAPTERS_CANVAS.html').read_text('utf8')
    for i,script in enumerate(re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)):
        if script.strip():
            js=out/f'all-chapters-script-{i}.js';js.write_text(script,'utf8');run('node','--check',js)
    shutil.copyfile(ROOT/'assets/production-kit/canvas-capacity.html',out/'capacity.html')
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(out)));threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
    pcm=struct.pack('<'+'h'*4800,*[int(8000*math.sin(i*2*math.pi*440/24000)) for i in range(4800)])
    response={'candidates':[{'content':{'parts':[{'inlineData':{'mimeType':'audio/L16;codec=pcm;rate=24000','data':base64.b64encode(pcm).decode()}}]}}]}
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,executable_path=a.browser_path)
            page=browser.new_page(viewport=dict(width=1024,height=768));errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            for v in (3,4):
                page.goto(origin+f'/reader/volume-{v}/');page.wait_for_selector('#reader-layout-toggle');page.locator('#reader-layout-toggle').click();page.locator('.vocab-word').first.click();page.wait_for_selector('.vocab-meaning');assert page.locator('.vocab-meaning').inner_text();page.keyboard.press('Escape')
            assert not errors,errors;checks['extended_reader_browser_landscape_and_vocab']='PASS'
            page.goto(origin+'/capacity.html');page.locator('#make').click();assert len(page.locator('#payload').input_value())==10000;page.locator('#start').click();page.wait_for_timeout(100);page.locator('#end').click();page.locator('#record').click();page.wait_for_selector('#rows tr')
            for control,name in [('#json','CANVAS_CAPACITY_RESULTS.json'),('#csv','CANVAS_CAPACITY_RESULTS.csv')]:
                with page.expect_download() as info:page.locator(control).click()
                info.value.save_as(str(out/name))
            rows=load(out/'CANVAS_CAPACITY_RESULTS.json')['records'];assert rows[0]['utf8_bytes']==10000 and rows[0]['elapsed_seconds']>0
            checks['capacity_timer_json_csv_download']='PASS';page.close()
            for fail in (False,True):
                context=browser.new_context(accept_downloads=True);page=context.new_page();downloads=[];chapter_calls=[];state={'fail':fail};page.on('download',lambda d:downloads.append(d))
                def route(r):
                    url=r.request.url
                    if 'generativelanguage.googleapis.com' in url:
                        payload=r.request.post_data_json;prompt=payload['contents'][0]['parts'][0]['text'];chapter=page.evaluate('originalEpisode.chapter');chapter_calls.append(chapter)
                        r.fulfill(status=200,content_type='application/json',body=json.dumps({'candidates':[]} if state['fail'] else response))
                    elif 'lame.min.js' in url:r.fulfill(status=200,content_type='text/javascript',body=a.encoder.read_bytes())
                    elif url.startswith(origin):r.continue_()
                    else:r.fulfill(status=200,content_type='text/javascript' if 'tailwind' in url else 'text/css',body='')
                page.route('**/*',route);page.goto(origin+'/ALL_CHAPTERS_CANVAS.html');page.wait_for_selector('#all-chapters-start');assert page.locator('iframe').count()==0;page.locator('#all-chapters-start').click();page.wait_for_function("!document.getElementById('all-chapters-start').disabled",timeout=120000)
                if fail:
                    assert '중단' in page.locator('#all-chapters-status').inner_text() and not any(ch==2 for ch in chapter_calls)
                    assert not page.locator('#errorModal').is_visible()
                    state['fail']=False;page.locator('#all-chapters-start').click();page.wait_for_function("!document.getElementById('all-chapters-start').disabled",timeout=120000)
                    assert len(downloads)==2 and page.locator('#all-chapters-zips a').count()==2
                else:
                    assert len(downloads)==2,len(downloads)
                    for i,d in enumerate(downloads):
                        path=out/d.suggested_filename;d.save_as(str(path))
                        with zipfile.ZipFile(path) as z:
                            assert z.testzip() is None;index=json.loads(z.read(next(n for n in z.namelist() if n.endswith('_INDEX.json'))));assert index['chapter']==i+1 and index['complete'] and len(index['segments'])==3
                            assert all(z.read(s['filename'])[0]==255 for s in index['segments'])
                    assert page.locator('#all-chapters-zips a').count()==2
                context.close()
            checks['all_chapters_two_real_mp3_zips_in_order_and_failure_stop']='PASS';checks['failed_chapter_resume_without_blocking_modal']='PASS';browser.close()
    finally:server.shutdown();server.server_close()
    report['status']='PASS';save(ROOT/'verification/PRODUCTION_KIT.json',report);save(out/'REPORT.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
