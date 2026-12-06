"""Prepare and publish explicit chapters without regenerating the existing reader.

Run --help. Uses the extracted template's analysis/alignment code. No network,
credentials, chapter merge, or implicit replacement of an existing audio chapter.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, re, shutil, sys, zipfile
from bs4 import BeautifulSoup

TOKEN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*")
def tokens(text):
    return [m.group().lower().replace('’', "'") for m in TOKEN.finditer(text)]
def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(path): return json.loads(Path(path).read_text('utf-8-sig'))
def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', 'utf8')
def require(test, message):
    if not test: raise ValueError(message)
def within(root, name):
    require(isinstance(name, str) and name and '\\' not in name, 'Invalid relative path')
    require(not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts, 'Unsafe path')
    result=(root/name).resolve()
    require(result.is_relative_to(root.resolve()), 'Path escapes root')
    return result

def prepare(args):
    root=args.project.resolve(); site=args.site.resolve()
    require(1 <= args.chapter <= 99 and args.volume > 0, 'Chapter must be 1..99; volume positive')
    work=root/'production/audiobook'; target=work/f'ch{args.chapter:02}.json'
    require(not target.exists(), 'Chapter already staged: use a new staging project')
    html=site/f'volume-{args.volume}/index.html'; raw_html=html.read_bytes()
    doc=BeautifulSoup(raw_html.decode('utf8'), 'html.parser')
    section=doc.select_one(f'#chapter-{args.chapter:03}')
    require(section is not None, 'Requested chapter missing from reading HTML')
    web=[]; refs=[]; paragraph_by_sentence={}; full_sentences=[]
    for node in section.select('.reading-sentence[data-sentence]'):
        sid=node['data-sentence']; parent=node.find_parent(attrs={'data-paragraph':'true'})
        require(parent is not None and parent.get('id'), 'Missing paragraph ID')
        require(sid not in paragraph_by_sentence, 'Duplicate sentence ID')
        paragraph_by_sentence[sid]=parent['id']; full_sentences.append((sid,node.get_text()))
        for i, word in enumerate(tokens(node.get_text())): web.append(word); refs.append([sid,i])
    require(web, 'No English body tokens; this adapter does not implement other languages')
    with zipfile.ZipFile(args.zip) as archive:
        names=archive.namelist()
        require(len(names)==len(set(n.casefold() for n in names)), 'Duplicate ZIP members')
        require(sum(i.file_size for i in archive.infolist()) <= args.max_bytes, 'Uncompressed ZIP exceeds limit')
        for name in names:
            within(root, name)
        require(archive.testzip() is None, 'ZIP CRC failed')
        indexes=[n for n in names if n.endswith('_INDEX.json')]
        require(len(indexes)==1, 'Exactly one MP3 _INDEX.json required')
        index=json.loads(archive.read(indexes[0]).decode('utf-8-sig'))
        require(index.get('chapter')==args.chapter, 'Chapter mismatch')
        require(index.get('complete') is True and index.get('missing')==[], 'Partial ZIP is not publishable')
        segments=sorted(index['segments'], key=lambda s:s['order'])
        require(segments and [s['order'] for s in segments]==list(range(len(segments))), 'Orders must be contiguous from zero')
        filenames=[s['filename'] for s in segments]
        require(len(filenames)==len(set(n.casefold() for n in filenames)), 'Duplicate segment filenames')
        require({n for n in names if n.lower().endswith('.mp3')}==set(filenames), 'Unindexed or missing MP3')
        expected=None
        if args.script:
            script=load(args.script)
            require(script['chapter']==args.chapter, 'Script chapter mismatch')
            expected=[s for sc in script['scenes'] for s in sc['segments']]
            require(len(expected)==len(segments), 'Script segment count mismatch')
        spoken=[]; owners=[]; audio={}
        for i,s in enumerate(segments):
            name=s['filename']
            require(PurePosixPath(name).name==name and name.endswith('.mp3'), 'MP3 must be a root member')
            require(isinstance(s.get('text'),str) and s['text'].strip(), 'Missing spoken text')
            require(s.get('speaker') and s.get('voice'), 'Speaker and voice required')
            require(s.get('text_sha256')==sha(s['text'].encode('utf8')), 'Text SHA-256 mismatch')
            if expected is not None:
                e=expected[i]
                require(all(s[k]==e[k] for k in ('text','speaker','voice','kind')), 'Reviewed script mismatch')
                require(name==Path(e['filename']).with_suffix('.mp3').name, 'Script filename mismatch')
            audio[name]=archive.read(name)
            require(len(audio[name])>100, 'Empty MP3')
            s['sha256']=sha(audio[name]); s['word_map']=[None]*len(tokens(s['text']))
            for j,t in enumerate(tokens(s['text'])): spoken.append(t); owners.append((i,j))
        # A punctuation-only/empty token clip cannot be silently assigned to a neighbour.
        require(all(s['word_map'] for s in segments), 'Tokenless segment requires editorial handling')
        require(spoken==web, 'Spoken/body tokens differ: review text, chapter, duplication and order first')
        for position,(i,j) in enumerate(owners): segments[i]['word_map'][j]=refs[position]
    # Validate everything before writing any chapter material.
    folder=root/f'story-reader/volume-{args.volume}/audio/ch{args.chapter:02}'
    folder.mkdir(parents=True, exist_ok=True)
    for name,raw in audio.items():
        destination=folder/name
        require(not destination.exists(), 'Refusing to replace original MP3')
        destination.write_bytes(raw)
    staged_html=folder.parent.parent/'index.html'
    require(not staged_html.exists() or staged_html.read_bytes()==raw_html, 'Staging reader snapshot changed')
    staged_html.write_bytes(raw_html)
    save(target, {'chapter':args.chapter,'volume':args.volume,'segments':segments,
                  'complete':True,'missing':[],'unmatched':[], 'web_word_count':len(web),
                  'spoken_word_count':len(spoken),'reader_sha256':sha(raw_html),
                  'reader_sentences':full_sentences,'paragraph_by_sentence':paragraph_by_sentence,
                  'input_zip_sha256':sha(args.zip.read_bytes()),'reviewed_script_checked':expected is not None})
    if not (work/'clip-levels.json').exists(): save(work/'clip-levels.json',{})
    print(json.dumps({'status':'PASS','chapter':args.chapter,'clips':len(segments),
                      'exact_body_tokens':True,'script_checked':expected is not None,'audio_decode_checked':False}))

def publish(args):
    root=args.project.resolve(); site=args.site.resolve(); work=root/'production/audiobook'
    sys.path.insert(0,str(root/'production'))
    from paragraph_cuts import plan
    import av
    data=load(work/f'ch{args.chapter:02}.json'); v=site/f"volume-{data['volume']}"
    require(sha((v/'index.html').read_bytes())==data['reader_sha256'], 'Reader changed since preparation')
    require(not data['unmatched'] and data['complete'] and not data['missing'], 'Incomplete source mapping')
    catalog=load(v/'audio/catalog.json'); old_chapters=catalog['chapters']
    require(not any(c['chapter']==args.chapter for c in old_chapters), 'Chapter already public: explicit reviewed replacement required')
    aligned=load(work/f'aligned-ch{args.chapter:02}.json'); levels=load(work/'clip-levels.json')
    require(set(aligned)=={s['filename'] for s in data['segments']}, 'Alignment count/names mismatch')
    planned=[]; segments=[]; offset=0; matched=expected=0
    for i,s in enumerate(data['segments']):
        a=aligned[s['filename']]
        require(a['sha256']==s['sha256'], 'Stale alignment SHA')
        require(len(a['word_times'])==len(s['word_map']), 'Word timing count mismatch')
        # Use actual DOM paragraph IDs, independent of sentence-ID spelling.
        paragraph_ids=list(dict.fromkeys(data['paragraph_by_sentence'].values()))
        mapped=[dict(x,word_map=[['p'+str(paragraph_ids.index(data['paragraph_by_sentence'][r[0]]))+'-s1',r[1]] for r in x['word_map']]) for x in data['segments']]
        start,end=plan(mapped,i,levels[s['filename']],a['duration'])
        words=[]
        for ref,t in zip(s['word_map'],a['word_times']):
            require(t is None or 0<=t[0]<t[1]<=a['duration']+.003,'Out-of-bounds word time')
            words.append(dict(sentence=ref[0],word=ref[1],start=t[0] if t else None,end=t[1] if t else None))
        path=root/f"story-reader/volume-{data['volume']}/audio/ch{args.chapter:02}/clips"/s['filename']
        with av.open(str(path)) as container:
            frames=list(container.decode(audio=0)); require(frames,'Undecodable normalized MP3')
            length=sum(f.samples/f.sample_rate for f in frames)
            require(abs(length-a['duration'])<.08,'Normalization changed audio length')
        raw=path.read_bytes(); name=path.stem+'_'+sha(raw)[:12]+'.mp3'
        relative=f'audio/ch{args.chapter:02}/clips/{name}'
        planned.append((v/relative,raw))
        count=sum(w['start'] is not None for w in words); matched+=count; expected+=len(words)
        item=dict(src=relative,order=s['order'],speaker=s['speaker'],sentences=list(dict.fromkeys(w['sentence'] for w in words)),
                  words=words,original_duration=a['duration'],trim_start=start,trim_end=end,duration=end-start,
                  offset=offset,timing_coverage=round(count/len(words),4))
        if a.get('review_required'): item['review_required']=a['review_required']
        segments.append(item); offset+=end-start
    require(not any(s.get('review_required') for s in segments), 'Source audio requires review before publication')
    track=dict(chapter=args.chapter,duration=offset,engine='faster-whisper/base/int8',
               method='Whisper alignment; separate speaker-leveled MP3s; browser-only cuts',
               timing_coverage=round(matched/max(1,expected),4),segments=segments)
    for path,raw in planned:
        path.parent.mkdir(parents=True, exist_ok=True)
        require(not path.exists() or path.read_bytes()==raw,'Content-addressed file collision')
        path.write_bytes(raw)
    timing=v/f'audio/ch{args.chapter:02}/timing.json';save(timing,track)
    catalog['chapters']=sorted(old_chapters+[dict(chapter=args.chapter,segments=len(segments),duration=offset,
                          word_timing_coverage=track['timing_coverage'],source_issues=[])],key=lambda c:c['chapter'])
    catalog['missing_chapters']=[n for n in catalog.get('missing_chapters',[]) if n!=args.chapter]
    save(v/'audio/catalog.json',catalog)
    # Preserve all old offline entries; refresh every hash, including index + SW.
    manifest_path=v/'offline-manifest.json'; manifest=load(manifest_path)
    files=set(manifest['files'])|{'audio/catalog.json',timing.relative_to(v).as_posix()}|{p.relative_to(v).as_posix() for p,_ in planned}
    hashes={}; sizes={}
    for name in sorted(files):
        path=v/'index.html' if name in ('./','index.html') else within(v,name.split('?')[0])
        raw=path.read_bytes(); hashes[name]=sha(raw); sizes[name]=len(raw)
    manifest.update(files=sorted(files),bytes=sum(sizes.values()),sha256=hashes)
    save(manifest_path,manifest)
    changed=[p.relative_to(site).as_posix() for p,_ in planned]+[p.relative_to(site).as_posix() for p in [timing,v/'audio/catalog.json',manifest_path]]
    save(work/f'release-ch{args.chapter:02}.json',dict(status='PASS',chapter=args.chapter,files=changed,
        separate_clips=len(planned),word_timing_coverage=track['timing_coverage'],
        actual_listening=False,physical_device_tested=False,publication_performed=False))
    (work/f'stage-ch{args.chapter:02}.txt').write_text('\n'.join(changed)+'\n','utf8')
    print(json.dumps({'status':'PASS','files':len(changed),'new_clips':len(planned),'old_catalog_entries_preserved':True,'network_publication':False}))

def main():
    parser=argparse.ArgumentParser(description=__doc__); subs=parser.add_subparsers(dest='command',required=True)
    for name in ('prepare','publish'):
        p=subs.add_parser(name); p.add_argument('--project',type=Path,required=True);p.add_argument('--site',type=Path,required=True);p.add_argument('--chapter',type=int,required=True)
        if name=='prepare':
            p.add_argument('--zip',type=Path,required=True);p.add_argument('--volume',type=int,required=True);p.add_argument('--script',type=Path);p.add_argument('--max-bytes',type=int,default=2_000_000_000)
    args=parser.parse_args(); (prepare if args.command=='prepare' else publish)(args)
if __name__=='__main__': main()
