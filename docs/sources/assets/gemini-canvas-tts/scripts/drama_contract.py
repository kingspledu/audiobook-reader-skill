"""Reviewed dramatic scripts, immutable speaker profiles and resolved context.

These checks establish source/metadata consistency, not acting truth or accent
quality. Review records are explicit operator attestations, never model scores.
"""
import hashlib,json
from sentence_contract import validate_sentence

CONTRACT='dramatic-tts-2'
PROFILE_STRINGS=('language','accent','intonation','pace_baseline')
def digest_book(book):
    return hashlib.sha256(json.dumps(book,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')).hexdigest()
def require(test,message):
    if not test: raise ValueError(message)
def validate_profile(profile):
    require(isinstance(profile,dict),'Speech profile required')
    for key in PROFILE_STRINGS:require(isinstance(profile.get(key),str) and profile[key].strip(),'Speech profile missing '+key)
    require(isinstance(profile.get('avoid'),list) and all(isinstance(x,str) and x.strip() for x in profile['avoid']),'Explicit avoid list required')
    require(isinstance(profile.get('pronunciation'),list),'Explicit pronunciation list required')
    for item in profile['pronunciation']:
        require(isinstance(item,dict) and all(isinstance(item.get(k),str) and item[k].strip() for k in ('text','reading')),'Pronunciation text/reading required')

def validate_book(book,reviewed=True):
    require(book.get('production_contract')==CONTRACT,'Use production_contract '+CONTRACT)
    require(book.get('execution_mode','canvas-host')=='canvas-host','Canvas host only')
    if reviewed:
        require(book.get('editorial_status')=='reviewed','Editorial review required')
        require(book.get('detailed_performance_required') is True,'Detailed acting design required')
    cast=book['cast'];require(cast,'Cast required')
    for cid,actor in cast.items():
        require(all(isinstance(actor.get(k),str) and actor[k].strip() for k in ('voice','persona')),'Actor voice/persona required: '+cid)
        validate_profile(actor.get('speech_profile'))
    # Human-readable names are also runtime map keys; aliases must not collide.
    names=[a.get('name',cid) for cid,a in cast.items()]
    require(len(names)==len(set(names)),'Duplicate display names in cast')
    registry={};ordered=[];paragraph_chapter={};chapter_numbers=[]
    for chapter in book['chapters']:
        require(type(chapter.get('number')) is int and chapter['number']>0,'Positive chapter number required')
        chapter_numbers.append(chapter['number'])
        for s in chapter['segments']:
            if reviewed:validate_sentence(s)
            require(isinstance(s.get('text'),str) and s['text'].strip(),'Empty spoken text')
            require(s.get('cast_id') in cast,'Unknown cast ID')
            require(s.get('kind') in ('narration','dialogue','monologue'),'Unknown kind')
            sid=s.get('sentence_id');pid=s.get('paragraph_id')
            require(isinstance(sid,str) and sid.strip() and sid not in registry,'Missing or duplicate sentence ID')
            require(isinstance(pid,str) and pid.strip(),'Paragraph ID required')
            require(pid not in paragraph_chapter or paragraph_chapter[pid]==chapter['number'],'Paragraph ID reused across chapters')
            paragraph_chapter[pid]=chapter['number']
            actor=cast[s['cast_id']]
            registry[sid]=dict(sentence_id=sid,paragraph_id=pid,chapter=chapter['number'],speaker=actor.get('name',s['cast_id']),cast_id=s['cast_id'],kind=s['kind'],text=s['text'])
            ordered.append(s)
    require(chapter_numbers==sorted(set(chapter_numbers)),'Unique, ascending chapter numbers required')
    require(ordered,'No sentences')
    positions={s['sentence_id']:i for i,s in enumerate(ordered)}
    for s in ordered:
        sid=s['sentence_id'];i=positions[sid]
        for key,earlier in (('context_before',True),('context_after',False)):
            ids=s.get(key)
            require(isinstance(ids,list) and all(isinstance(x,str) for x in ids),'Context IDs must be strings')
            require(len(ids)==len(set(ids)) and all(x in registry for x in ids),'Missing or duplicate context reference')
            places=[positions[x] for x in ids]
            require(places==sorted(places) and all(p<i if earlier else p>i for p in places),'Context direction/order invalid')
        # Retain direct neighbours, including a chapter boundary, in the reviewable context.
        require(i==0 or ordered[i-1]['sentence_id'] in s['context_before'],'Previous sentence missing from context')
        require(i==len(ordered)-1 or ordered[i+1]['sentence_id'] in s['context_after'],'Next sentence missing from context')
        for cue in s.get('performance',{}).get('cue_links',[]):
            source=registry.get(cue.get('source_sentence_id'))
            require(source is not None,'Cue source sentence does not exist')
            require(cue.get('target_sentence_id')==sid,'Cue targets another sentence')
            require(cue.get('cue_text') and cue['cue_text'] in source['text'],'Cue quotation not found in source')
            require(cue.get('applies_to_cast_id')==s['cast_id'],'Cue actor does not match target actor')
            require(isinstance(cue.get('instruction'),str) and cue['instruction'].strip(),'Cue instruction required')
    return registry

def record_review(book,reviewer,note):
    validate_book(book)
    require(isinstance(reviewer,str) and reviewer.strip(),'Reviewer required')
    require(isinstance(note,str) and note.strip(),'Review evidence required')
    return dict(schema='drama-review-1',book_sha256=digest_book(book),reviewed_by=reviewer,review_evidence=note,
                checks=['source_preservation','speaker_and_profile','cue_links','sentence_acting','continuity'],
                semantic_review='operator attestation; not automatically proven',actual_audio_listening=False)
def validate_receipt(book,receipt):
    require(isinstance(receipt,dict) and receipt.get('schema')=='drama-review-1','Pre-generation script review receipt required')
    require(receipt.get('book_sha256')==digest_book(book),'Review is stale: source, acting or cast changed')
    require(receipt.get('reviewed_by') and receipt.get('review_evidence'),'Review attestation incomplete')
    require(receipt.get('checks')==['source_preservation','speaker_and_profile','cue_links','sentence_acting','continuity'],'Review checks incomplete')

def enrich(s,cast,registry):
    result={key:[registry[x] for x in s[key]] for key in ('context_before','context_after')}
    return dict(speech_profile=cast[s['cast_id']]['speech_profile'],
                context_before_resolved=result['context_before'],context_after_resolved=result['context_after'],
                cue_sources=[registry[c['source_sentence_id']] for c in s['performance']['cue_links']])

def validate_episode(episode):
    """Legacy payloads retain their former renderer; v2 must carry the full contract."""
    if not episode.get('production_contract'):return
    require(episode['production_contract']==CONTRACT,'Unknown production contract')
    receipt=episode.get('script_review',{})
    require(receipt.get('schema')=='drama-review-1' and receipt.get('book_sha256')==episode.get('reviewed_book_sha256') and receipt.get('reviewed_by') and receipt.get('review_evidence'),'Missing episode review receipt')
    cast=episode.get('cast_profiles',{})
    cast_hash=hashlib.sha256(json.dumps(cast,ensure_ascii=False,sort_keys=True).encode('utf8')).hexdigest()
    require(cast_hash==episode.get('cast_sha256'),'Cast profile hash changed')
    for scene in episode['scenes']:
        for s in scene['segments']:
            actor=cast.get(s['cast_id'],{})
            require(s.get('voice')==actor.get('voice') and s['performance']['character_persona']==actor.get('persona'),'Fixed identity changed')
            validate_profile(s.get('speech_profile'))
            require(s['speech_profile']==actor.get('speech_profile'),'Fixed speech profile changed')
            for key in ('context_before','context_after'):
                resolved=s.get(key+'_resolved')
                require(isinstance(resolved,list) and [x['sentence_id'] for x in resolved]==s[key],'Resolved context mismatch')
                require(all(x.get('speaker') and x.get('kind') and isinstance(x.get('text'),str) for x in resolved),'Incomplete resolved context')
            sources=s.get('cue_sources');cues=s['performance']['cue_links']
            require(isinstance(sources,list) and len(sources)==len(cues),'Resolved cue sources missing')
            for cue,source in zip(cues,sources):
                require(source['sentence_id']==cue['source_sentence_id'] and cue['cue_text'] in source['text'] and cue.get('applies_to_cast_id')==s['cast_id'],'Invalid embedded cue evidence')
