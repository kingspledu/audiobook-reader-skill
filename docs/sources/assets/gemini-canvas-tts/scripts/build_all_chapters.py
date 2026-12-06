"""Embed every reviewed chapter in one Canvas HTML; request one ZIP per chapter.

Uses the canonical chapter renderer/runtime. No iframe, window opening, external
chapter fetch, API key, or claim to observe operating-system download completion.
"""
from pathlib import Path
import argparse,html,json,re
from copy_site import extract_episode,render_episode
from drama_contract import validate_episode
RUNTIME=r'''
const allStart=document.createElement('button');allStart.id='all-chapters-start';allStart.textContent='전체 장 순차 생성 · 장별 MP3 ZIP 다운로드';allStart.style.cssText='padding:16px;background:#145d45;color:white;border:0;border-radius:10px;font:600 17px system-ui';
const allStop=document.createElement('button');allStop.textContent='현재 장 후 중지';const allState=document.createElement('p');allState.id='all-chapters-status';allState.setAttribute('role','status');const allLinks=document.createElement('div');allLinks.id='all-chapters-zips';let allRunning=false,stopAfterChapter=false,doneChapters=new Set();
const allPanel=document.createElement('section');allPanel.style.cssText='padding:24px;background:#eef6ed;color:#17382b';allPanel.append(allStart,allStop,allState,allLinks);document.body.prepend(allPanel);
allPanel.id='all-chapters-panel';const allStyle=document.createElement('style');allStyle.textContent='#all-chapters-panel button,#all-chapters-panel a{display:inline-block!important}#all-chapters-panel a{margin:8px;color:#145d45}#generatePackMp3Zip{display:none!important}#all-chapters-panel{overflow-wrap:anywhere}';document.head.append(allStyle);
allStyle.textContent+='#errorModal,.hidden{display:none!important}';showMessage=msg=>{allState.textContent='문제: '+String(msg)+' · 현재 장을 확인한 후 다시 시작할 수 있습니다.'};
const allHelp=document.createElement('p');allHelp.textContent='각 장 생성과 ZIP 다운로드 요청이 끝난 뒤 다음 장으로 이동합니다. 브라우저의 다중 다운로드 허용이 필요할 수 있습니다. 운영체제 저장 완료는 확인할 수 없습니다. 실패한 장에서 멈추며 다시 누르면 성공 음성을 재사용합니다. 탭 새로고침 뒤 자동 복원은 지원하지 않습니다.';allPanel.append(allHelp);
allStop.onclick=()=>{stopAfterChapter=true;allState.textContent='현재 장 처리가 끝나면 중지합니다.'};
const chapterFullText=document.createElement('details');chapterFullText.innerHTML='<summary>전체 장 낭독 본문 확인</summary>';for(const episode of allEpisodes){const section=document.createElement('section'),h=document.createElement('h3');h.textContent=episode.title;section.append(h);for(const scene of episode.scenes)for(const turn of scene.segments){const p=document.createElement('p');p.textContent=turn.text;section.append(p)}chapterFullText.append(section)}allPanel.append(chapterFullText);
allStart.onclick=async()=>{
 if(allRunning||batchRunning||activeRequests||zipBusy)return;
 allRunning=true;stopAfterChapter=false;allStart.disabled=true;const started=performance.now();let finished=0;
 try{
  for(let i=0;i<allEpisodes.length;i++){
   const ep=allEpisodes[i];if(doneChapters.has(ep.chapter))continue;
   if(originalEpisode.chapter!==ep.chapter){
    releaseUrls.forEach(u=>URL.revokeObjectURL(u));releaseUrls=[];
    originalEpisode=ep;turns=parseTurns(JSON.stringify(ep));promptInput.value=JSON.stringify(ep,null,2);renderLines();
   }
   const eta=finished?((performance.now()-started)/finished)*(allEpisodes.length-i)/1000:null;
   allState.textContent=`${i+1}/${allEpisodes.length} · ${ep.title} 생성 중`+(eta?` · 대략 ${Math.ceil(eta/60)}분 남음`:' · 예상 시간 계산 중');
   const result=await generateThenPackage();
   if(!result||!result.complete)throw Error(`${ep.title}: 미생성 또는 ZIP 오류가 남았습니다. 현재 장을 확인하고 다시 시작하세요.`);
   const link=document.createElement('a');link.href=zipResultUrl;link.download=result.filename;link.textContent=result.filename+' 다시 다운로드';link.style.display='block';allLinks.append(link);
   // Retain this chapter ZIP URL while releasing its individual WAV URLs later.
   zipResultUrl=null;doneChapters.add(ep.chapter);finished++;
   allState.textContent=`${ep.title} ZIP 다운로드 요청 완료. 실제 저장은 다운로드 목록에서 확인하세요.`;
   if(stopAfterChapter)break;
   await new Promise(r=>setTimeout(r,250));
  }
  if(doneChapters.size===allEpisodes.length)allState.textContent=`전체 ${allEpisodes.length}장 ZIP 다운로드 요청 완료. 아래 링크에서 장별로 다시 받을 수 있습니다.`;
 }catch(e){allState.textContent='중단: '+e.message;}
 finally{allRunning=false;allStart.disabled=false;}
};
'''
def build(directory,out):
    paths=sorted(Path(directory).glob('*_GEMINI_CANVAS_TTS.html'));episodes=[]
    for path in paths:
        page=path.read_text('utf8');ep=extract_episode(page);validate_episode(ep)
        if ep.get('production_contract')!='dramatic-tts-2':raise ValueError('All-chapter output requires reviewed dramatic-tts-2 episodes')
        title=html.unescape(re.search(r'<title>(.*?)</title>',page,re.S)[1]);stem=path.name.removesuffix('_GEMINI_CANVAS_TTS.html')
        if render_episode(ep,stem,title)!=page:raise ValueError('Noncanonical chapter HTML')
        episodes.append(ep)
    if not episodes:raise ValueError('No chapters')
    episodes.sort(key=lambda x:x['chapter'])
    if len({x['chapter'] for x in episodes})!=len(episodes):raise ValueError('Duplicate chapters')
    if len({x['cast_sha256'] for x in episodes})!=1 or len({x['reviewed_book_sha256'] for x in episodes})!=1:raise ValueError('Mixed cast/book reviews')
    first=paths[next(i for i,p in enumerate(paths) if extract_episode(p.read_text('utf8'))['chapter']==episodes[0]['chapter'])]
    page=first.read_text('utf8').replace('const originalEpisode = ','let originalEpisode = ',1)
    # The runtime is otherwise identical; expose explicit success/failure to the queue.
    old="zipProgress.textContent=`MP3 ${rows.length}개를 ZIP 하나로 묶었습니다."
    if old not in page:raise ValueError('Unsupported package runtime')
    marker=" }catch(e){zipProgress.textContent='ZIP 실패: '"
    if marker not in page:raise ValueError('Unsupported ZIP error boundary')
    page=page.replace(marker," return {complete:manifest.complete,filename:link.download};\n"+marker,1)
    page=page.replace('try { await packageMp3Zip(); } finally','try { return await packageMp3Zip(); } finally',1)
    encoded=json.dumps(episodes,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    page=page.replace('</script>\n</body>','\nconst allEpisodes = '+encoded+';\n'+RUNTIME+'</script>\n</body>',1)
    if 'const allEpisodes = ' not in page:raise ValueError('Unsupported template script ending')
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError(out)
    out.write_text(page,'utf8')
    return dict(schema='all-chapter-canvas-1',chapters=[e['chapter'] for e in episodes],external_chapter_fetch=False,os_download_completion_observable=False,actual_canvas_generation=False)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chapters',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(build(a.chapters,a.out)))
if __name__=='__main__':main()
