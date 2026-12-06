"""Measure new chapters; retain a prior target and every established speaker gain.

Run after incremental_audio prepare and measure_new_clips.py. This invokes the
template's per-file encoder, never its legacy chapter-master function.
"""
from pathlib import Path
from collections import defaultdict
from statistics import median
import argparse, json, sys

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,required=True)
    p.add_argument('--baseline',type=Path,help='Previous normalization-report.json; omit only for a new book')
    args=p.parse_args(); root=args.project.resolve(); work=root/'production/audiobook'
    sys.path.insert(0,str(root/'production'));from normalize_clips import process
    levels=json.loads((work/'clip-levels.json').read_text('utf8'));groups=defaultdict(list);chapters=[]
    for path in sorted(work.glob('ch??.json')):
        data=json.loads(path.read_text('utf8')); chapters.append(data)
        for s in data['segments']:
            level=levels[s['filename']]
            if level['trim_end']-level['trim_start']>24000*.8: groups[s['speaker']].append(level['rms_db'])
    speakers={s['speaker'] for d in chapters for s in d['segments']}
    old=json.loads(args.baseline.read_text('utf8')) if args.baseline else None
    medians={s:median(values) for s,values in groups.items()}
    target=float(old['target_speech_rms_db']) if old else min(-20.0,min(medians.values())-.1)
    gains=dict(old['speaker_gain_db']) if old else {}
    for speaker in speakers-gains.keys():
        if speaker not in medians: raise ValueError('Insufficient >0.8s speech samples for new speaker: '+speaker)
        gains[speaker]=round(min(0,target-medians[speaker]),5)
    if any(gains[s]>0 for s in speakers): raise ValueError('Only attenuation is permitted')
    destination=work/'normalization-report.json'
    if destination.exists(): raise ValueError('Normalization already exists: use a fresh staging project')
    files=[]
    for d in chapters:
        folder=root/f"story-reader/volume-{d['volume']}/audio/ch{d['chapter']:02}"
        (folder/'clips').mkdir(exist_ok=True)
        for s in d['segments']:
            source=folder/s['filename'];out=folder/'clips'/s['filename']
            if out.exists(): raise ValueError('Untracked normalized file exists; use fresh staging')
            process((source,out,gains[s['speaker']]))
            files.append({'chapter':d['chapter'],'filename':s['filename'],'speaker':s['speaker'],'gain_db':gains[s['speaker']]})
    report=dict(method='constant speaker gain, attenuation only; no trimming or merging',
                target_speech_rms_db=target,speaker_gain_db=gains,speaker_rms_baseline=medians,
                previous_gains_preserved=old is not None,files=files,actual_listening=False)
    destination.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':'PASS','clips':len(files),'target_speech_rms_db':target}))
if __name__=='__main__':main()
