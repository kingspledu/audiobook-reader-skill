"""Write the review script first; record an explicit review before generating TTS.

prepare never approves or modifies the source. approve records the named
reviewer's attestation only when the source's existing review fields pass.
"""
from pathlib import Path
import argparse,html,json,hashlib
from drama_contract import validate_book,digest_book,record_review

def prepare(book,out):
    registry=validate_book(book,reviewed=False);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    e=lambda value:html.escape(str(value),quote=True)
    parts=['<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>음성 생성 전 대본 검수</title><style>body{font:17px/1.8 system-ui;max-width:1050px;margin:auto;padding:25px;background:#f7f7f0;color:#18332b}article,section{padding:22px;margin:20px 0;background:white;border:1px solid #cad5cc;border-radius:12px}.spoken{padding:18px;background:#eef6ef;border-left:4px solid #28634e;font-size:21px;white-space:pre-wrap}.notes{color:#4c5263;white-space:pre-wrap}pre{white-space:pre-wrap;overflow-wrap:anywhere}.pending{color:#a03120}h2,h3{line-height:1.4}dl{margin:0}dt{font-weight:700}dd{margin:3px 0 16px}a{color:#145f62}</style></head><body><h1>음성 생성 전 대본 검수</h1><p>본문은 초록색, 검수 메타데이터와 연기 지시는 별도 영역입니다. 이 페이지는 음성을 생성하지 않습니다.</p><p>입력 지문: <code>'+digest_book(book)+'</code></p>']
    md=['# 음성 생성 전 대본 검수','',book['title'],'','입력 지문: `'+digest_book(book)+'`','']
    for cid,actor in book['cast'].items():
        text=json.dumps(actor,ensure_ascii=False,indent=2)
        parts.append('<details class="cast-profile"><summary>배역 '+e(cid)+' · '+e(actor.get('name',cid))+' · '+e(actor['voice'])+' — 말투·억양 보기</summary><pre>'+e(text)+'</pre></details>')
        md.extend(['## 배역 '+cid,'','```json',text,'```',''])
    for chapter in book['chapters']:
        parts.append('<h2>'+e(chapter['title'])+'</h2>');md.extend(['## '+chapter['title'],''])
        for s in chapter['segments']:
            sid=s['sentence_id'];actor=book['cast'][s['cast_id']];review=s.get('review',{})
            ready=all(review.get(k)=='confirmed' for k in ('attribution','classification','performance','speaker_pass','cue_pass','continuity_pass'))
            parts.append('<article id="'+e(sid)+'"><h3>'+e(sid)+' · '+e(actor.get('name',s['cast_id']))+' · '+e(s['kind'])+'</h3><p>'+('검토 기록 있음' if ready else '<strong class="pending">미검토 항목 있음 · 생성 차단</strong>')+'</p><div class="spoken">'+e(s['text'])+'</div><dl>')
            md.extend(['### '+sid+' · '+actor.get('name',s['cast_id'])+' · '+s['kind'],'','검토 기록 있음' if ready else '미검토 항목 있음 · 생성 차단','','낭독 본문:','',s['text'],'','연기 지시 — 낭독하지 않음:',''])
            for key,value in s.get('performance',{}).get('design',{}).items():
                parts.append('<dt>'+e(key)+'</dt><dd class="notes">'+e(value)+'</dd>');md.extend(['- '+key+': '+value])
            context={k:[registry[x] for x in s[k]] for k in ('context_before','context_after')}
            for label,data in [('문맥',context),('행동 묘사 연결',s.get('performance',{}).get('cue_links',[])),('검토 근거',review)]:
                text=json.dumps(data,ensure_ascii=False,indent=2)
                parts.append('<dt>'+e(label)+'</dt><dd><pre>'+e(text)+'</pre></dd>');md.extend(['','#### '+label,'','```json',text,'```'])
            parts.append('</dl></article>');md.append('')
    parts.append('<style>*{box-sizing:border-box}body,code{overflow-wrap:anywhere}dd{margin-left:0}h1{font-size:clamp(26px,7.2vw,34px);line-height:1.35;word-break:keep-all}.cast-profile{padding:14px 20px;margin:12px 0;background:white;border:1px solid #cad5cc;border-radius:10px}.cast-profile summary{cursor:pointer;font-weight:650}</style></body></html>')
    (out/'DRAMA_SCRIPT.html').write_text('\n'.join(parts),'utf8');(out/'DRAMA_SCRIPT.md').write_text('\n'.join(md)+'\n','utf8')
    manifest=dict(schema='drama-review-draft-1',book_sha256=digest_book(book),sentences=len(registry),approved=False,
                  files={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ('DRAMA_SCRIPT.html','DRAMA_SCRIPT.md')})
    (out/'REVIEW_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n','utf8')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','approve']);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--reviewer');p.add_argument('--note');a=p.parse_args()
    book=json.loads(a.source.read_text('utf-8-sig'))
    if a.action=='prepare':result=prepare(book,a.out)
    else:
        manifest=json.loads((a.out/'REVIEW_MANIFEST.json').read_text('utf8'))
        if manifest['book_sha256']!=digest_book(book):raise ValueError('Review draft is stale; prepare again')
        if any(hashlib.sha256((a.out/name).read_bytes()).hexdigest()!=value for name,value in manifest['files'].items()):raise ValueError('Review display changed; prepare again')
        result=record_review(book,a.reviewer,a.note)
        (a.out/'REVIEW_RECEIPT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({'status':'PASS','action':a.action,'book_sha256':digest_book(book)},ensure_ascii=False))
if __name__=='__main__':main()
