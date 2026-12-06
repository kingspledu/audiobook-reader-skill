"""Unpack the public documentation's source bundle and reproduce its CLI paths.

Synthetic sine-wave audio tests codecs and plumbing, never speech or listening.
Whisper runs separately in smoke_template.py; these known-uncertain words are null.
"""
from pathlib import Path
import argparse, functools, hashlib, http.server, importlib.util, json, math, shutil, subprocess, sys, tempfile, threading, zipfile,re
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(path.read_text('utf8'))
def save(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--browser-path',required=True);args=parser.parse_args()
    report=dict(status='RUNNING',actual_canvas_generation=False,actual_listening=False,physical_devices=False,
                fixture_audio='synthetic sine wave; not speech',checks={})
    checks=report['checks'];manifest=load(ROOT/'docs/ai-manifest.json');archive=ROOT/'docs/reproduction-source.zip'
    assert sha(archive.read_bytes())==manifest['source_archive']['sha256']
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['files']:
            assert len(z.read(item['path']))==item['bytes']
            assert sha(z.read(item['path']))==item['sha256']
            assert z.read(item['path'])==(ROOT/'docs'/item['url']).read_bytes()
    checks['source_bundle_crc_and_every_file_sha']=len(manifest['files'])
    assert sha((ROOT/'docs/manual.md').read_bytes())==manifest['manual_sha256']
    checks['manual_markdown_exact_source']=(ROOT/'docs/manual.md').read_bytes()==(ROOT/'references/PRODUCTION_PLAYBOOK_KO.md').read_bytes()
    # Verify all local href/src targets, including fragment IDs.
    broken=[];pages=list((ROOT/'docs').rglob('*.html'))
    for path in pages:
        if 'sources' in path.relative_to(ROOT/'docs').parts:continue
        doc=BeautifulSoup(path.read_text('utf8'),'html.parser')
        assert '\ufffd' not in str(doc)
        for node in doc.select('[href],[src]'):
            address=node.get('href') or node.get('src')
            if address.startswith('https://kingspledu.github.io/audiobook-reader-skill/'):
                address='/'+address.split('https://kingspledu.github.io/audiobook-reader-skill/',1)[1]
            elif address.startswith(('http:','https:','mailto:','data:')):continue
            name,sep,frag=address.partition('#');target=(path.parent/name).resolve() if name else path
            if name.startswith('/'):target=(ROOT/'docs'/name.lstrip('/')).resolve()
            if target.is_dir():target=target/'index.html'
            if not target.exists():broken.append([path.name,address])
            elif frag and target.suffix=='.html' and not BeautifulSoup(target.read_text('utf8'),'html.parser').find(id=frag):broken.append([path.name,address])
    assert not broken,broken[:10]; checks['generated_page_links_and_anchors']='PASS'
    with tempfile.TemporaryDirectory(prefix='audiobook-playbook-') as tmp:
        base=Path(tmp);skill=base/'skill';skill.mkdir()
        with zipfile.ZipFile(archive) as z:z.extractall(skill)
        project=base/'project';reader=base/'reader'
        def run(*command,cwd=None):
            p=subprocess.run([str(c) for c in command],cwd=cwd or skill,capture_output=True,text=True,encoding='utf8',errors='replace')
            if p.returncode:raise AssertionError('Command failed: '+str(command)+'\n'+p.stdout[-1600:]+'\n'+p.stderr[-1600:])
            return p.stdout
        def py(name,*extra,cwd=None):return run(sys.executable,'-X','utf8',skill/name,*extra,cwd=cwd)
        py('scripts/validate_package.py')
        checks['unpacked_bundle_own_content_manifest']='PASS'
        py('scripts/init_workspace.py','--out',project)
        shutil.copyfile(skill/'examples/reviewed-tts-book.json',project/'tts-book.json')
        run(sys.executable,'-X','utf8',project/'tts/scripts/build.py',project/'tts-book.json','--out',project/'output')
        run('node',project/'tts/scripts/verify.cjs',project/'output')
        run('node',project/'tts/scripts/verify_site_episodes.cjs',project/'output/code-copy')
        checks['fresh_unpacked_tts_generation_and_canonical_rerender']='PASS'
        # Current example and its negative cases exercise the actual renderer contract.
        sys.path.insert(0,str(project/'tts/scripts'));from build import generate
        import copy
        for label,edit in [
            ('missing_voice',lambda b:b['cast']['narrator'].pop('voice')),
            ('unresolved_speaker',lambda b:b['chapters'][0]['segments'][0]['review'].update(attribution='user_review_required')),
            ('multiple_sentences',lambda b:b['chapters'][0]['segments'][0].update(text='One sentence. Another sentence.')),
            ('missing_design',lambda b:b['chapters'][0]['segments'][0]['performance']['design'].pop('pivot'))]:
            book=copy.deepcopy(load(project/'tts-book.json'));edit(book)
            try:generate(book,base/label)
            except (ValueError,KeyError):pass
            else:raise AssertionError('Invalid TTS input accepted: '+label)
        checks['tts_rejects_unreviewed_or_incomplete_sentence']='PASS'
        # Existing reader: three sentences, two paragraphs, two voices.
        sample=load(project/'tts-book.json');segs=sample['chapters'][0]['segments'];text=[s['text'] for s in segs]
        book=dict(book_id='manual-fixture',title='Original fixture',language='en',chapters=[dict(number=21,paragraphs=[dict(sentences=text[:2]),dict(sentences=text[2:])])],vocabulary=[dict(term='quiet',meaning='조용한')])
        save(base/'book.json',book)
        run(sys.executable,project/'production/build_reading_html.py','--input',base/'book.json','--output',reader)
        volume=reader/'volume-3';html=(volume/'index.html').read_text('utf8').replace('chapter-021','chapter-030');(volume/'index.html').write_text(html,'utf8')
        save(volume/'audio/catalog.json',dict(chapters=[dict(chapter=21,segments=1,duration=1)],missing_chapters=[30,31]))
        files=['./','index.html','style.css','sw.js','audio/catalog.json']
        save(volume/'offline-manifest.json',dict(files=files,bytes=0,sha256={}))
        before=(volume/'index.html').read_bytes()
        # Actual MP3 encoder; no generated speech is represented here.
        import av, numpy as np
        tone=base/'tone.mp3';rate=44100;signal=np.zeros(rate*2,dtype='float32');signal[13230:-13230]=.12*np.sin(np.arange(len(signal)-26460)*2*np.pi*440/rate)
        with av.open(str(tone),'w',format='mp3') as out:
            stream=out.add_stream('libmp3lame',rate=rate);stream.bit_rate=192000;stream.layout='mono'
            f=av.AudioFrame.from_ndarray(signal.reshape(1,-1),format='fltp',layout='mono');f.sample_rate=rate
            for packet in stream.encode(f):out.mux(packet)
            for packet in stream.encode(None):out.mux(packet)
        entries=[]
        for i,s in enumerate(segs):
            entries.append(dict(order=i,filename=f'MYBOOK_C30_V01_{i:04}_C30_P001_TEST.mp3',speaker='Narrator' if i!=1 else 'Friend',voice='Charon' if i!=1 else 'Kore',kind=s['kind'],text=s['text'],text_sha256=sha(s['text'].encode('utf8'))))
        script=load(project/'output/MYBOOK_C01_V01_SCRIPT.json');script['chapter']=30
        for s,e in zip(script['scenes'][0]['segments'],entries):s.update(filename=e['filename'].replace('.mp3','.wav'))
        save(base/'script.json',script)
        index=dict(schema='mp3-zip-index-1',chapter=30,complete=True,missing=[],segments=entries)
        def make_zip(path,data,extra=None):
            with zipfile.ZipFile(path,'w') as z:
                for e in entries:z.writestr(e['filename'],tone.read_bytes())
                z.writestr('MYBOOK_C30_V01_MP3_INDEX.json',json.dumps(data))
                if extra:z.writestr(extra,b'not allowed')
        archive_audio=base/'input.zip';make_zip(archive_audio,index)
        for label,edit,extra in [
            ('partial',lambda d:d.update(complete=False,missing=[3]),None),
            ('bad_hash',lambda d:d['segments'][0].update(text_sha256='bad'),None),
            ('wrong_text',lambda d:d['segments'][0].update(text='Different words.',text_sha256=sha(b'Different words.')),None),
            ('unsafe_member',lambda d:None,'../escape.txt'),
            ('duplicate_order',lambda d:d['segments'][1].update(order=0),None)]:
            bad=copy.deepcopy(index);edit(bad);path=base/(label+'.zip');make_zip(path,bad,extra)
            p=subprocess.run([sys.executable,str(skill/'scripts/incremental_audio.py'),'prepare','--project',str(project),'--site',str(reader),'--chapter','30','--volume','3','--zip',str(path)],capture_output=True)
            assert p.returncode!=0,label
            assert not (project/'production/audiobook/ch30.json').exists(),label
        checks['zip_rejects_partial_hash_mismatch_text_mismatch_path_escape_duplicate_order']='PASS'
        py('scripts/incremental_audio.py','prepare','--project',project,'--site',reader,'--chapter','30','--volume','3','--zip',archive_audio,'--script',base/'script.json')
        run(sys.executable,project/'production/measure_new_clips.py',cwd=project)
        baseline=dict(target_speech_rms_db=-20,speaker_gain_db={'Narrator':-2})
        save(base/'baseline.json',baseline)
        py('scripts/level_incremental.py','--project',project,'--baseline',base/'baseline.json')
        gain=load(project/'production/audiobook/normalization-report.json')
        assert gain['speaker_gain_db']['Narrator']==-2 and gain['speaker_gain_db']['Friend']<=0
        assert gain['all_output_files_decoded'] and len(gain['files'])==3
        assert all(abs(f['gain_error_db'])<=.5 and f['output_peak']<=1.001 for f in gain['files'])
        checks['all_normalized_outputs_decoded_peak_and_gain_checked']='PASS'
        data=load(project/'production/audiobook/ch30.json');aligned={}
        for s in data['segments']:
            with av.open(str(project/'story-reader/volume-3/audio/ch30'/s['filename'])) as c:duration=sum(f.samples/f.sample_rate for f in c.decode(audio=0))
            aligned[s['filename']]=dict(sha256=s['sha256'],duration=duration,word_times=[None]*len(s['word_map']),expected=len(s['word_map']),matched=0)
        save(project/'production/audiobook/aligned-ch30.json',aligned)
        py('scripts/incremental_audio.py','publish','--project',project,'--site',reader,'--chapter','30')
        assert (volume/'index.html').read_bytes()==before
        assert [c['chapter'] for c in load(volume/'audio/catalog.json')['chapters']]==[21,30]
        track=load(volume/'audio/ch30/timing.json');parts=track['segments']
        assert parts[0]['trim_start']==0 and parts[0]['trim_end']<parts[0]['original_duration']
        assert parts[1]['trim_start']>0 and parts[1]['trim_end']==parts[1]['original_duration']
        assert parts[2]['trim_start']==0 and parts[2]['trim_end']==parts[2]['original_duration']
        assert len(list((volume/'audio/ch30/clips').glob('*.mp3')))==3
        assert all(len(Path(s['src']).stem.split('_')[-1])==12 for s in parts)
        offline=load(volume/'offline-manifest.json')
        assert set(files).issubset(offline['files'])
        for name,digest in offline['sha256'].items():assert sha((volume/('index.html' if name=='./' else name)).read_bytes())==digest
        checks['incremental_mp3_decode_normalization_fixed_gain_and_hash_paths']='PASS'
        checks['original_reader_and_prior_catalog_preserved']='PASS'
        checks['same_paragraph_cut_and_different_paragraph_pause']='PASS'
        checks['offline_existing_entries_and_all_new_hashes']='PASS'
        checks['alignment_for_this_fixture']='explicit null timing for synthetic tones; no invented word times'
        # Browser: inspect the actual static public page and exact clipboard content.
        from playwright.sync_api import sync_playwright
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'docs')))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path=args.browser_path)
                for width in (1440,390):
                    page=browser.new_page(viewport=dict(width=width,height=844));errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                    page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{window.copied=text}}})")
                    page.goto(f'http://127.0.0.1:{server.server_port}/')
                    section_count=len(re.findall(r'^## \d\d\.',(ROOT/'docs/manual.md').read_text('utf8'),re.M))+1
                    assert page.locator('#manual h2').count()==section_count
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                    page.locator('#toc-search').fill('Whisper');assert page.locator('#toc a:visible').count()>0
                    page.locator('#toc-search').fill('억양');assert page.locator('#toc a[href="#step-05"]').is_visible()
                    page.locator('#toc-search').fill('unfindable-search-term-xyz');assert page.locator('#toc-empty').is_visible()
                    assert page.locator('#toc a:visible').count()==0
                    page.locator('#clear-search').click();assert page.locator('#toc a:visible').count()==section_count
                    page.locator('#copy-ai-url').click();assert page.evaluate('window.copied')==f'http://127.0.0.1:{server.server_port}/llms.txt'
                    page.locator('pre button').first.click()
                    assert page.evaluate('window.copied')==page.locator('pre code').first.inner_text()
                    if width==1440:
                        with page.expect_download() as download:
                            page.locator('a[href="reproduction-source.zip"]').first.click()
                        assert sha(Path(download.value.path()).read_bytes())==manifest['source_archive']['sha256']
                        with page.expect_download() as download:
                            page.locator('a[href="manual.md"][download]').click()
                        assert sha(Path(download.value.path()).read_bytes())==manifest['manual_sha256']
                    assert not errors,errors;page.close()
                page=browser.new_page(viewport=dict(width=390,height=844))
                page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw new Error('denied')}}})")
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                for _ in range(2):page.locator('pre button').first.click()
                assert page.locator('.copy-fallback').count()==1
                assert page.locator('.copy-fallback').input_value()==page.locator('pre code').first.inner_text()
                page.locator('#copy-ai-url').click();assert page.locator('#ai-address').is_visible()
                page.close()
                browser.close()
            checks['browser_desktop_mobile_toc_clipboard_no_horizontal_overflow']='PASS'
            checks['body_search_empty_reset_ai_url_copy_and_denied_fallback']='PASS'
            checks['browser_download_markdown_and_source_zip_hashes']='PASS'
        finally:server.shutdown();server.server_close()
    report['status']='PASS'
    save(ROOT/'verification/PLAYBOOK_VERIFICATION.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
