"""Measure new chapters; retain a prior target and every established speaker gain.

Run after incremental_audio prepare and measure_new_clips.py. This invokes the
template's per-file encoder, never its legacy chapter-master function.
"""
from pathlib import Path
from collections import defaultdict
from statistics import median
import argparse, json, sys,math
import numpy as np

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,required=True)
    p.add_argument('--baseline',type=Path,help='Previous normalization-report.json; omit only for a new book')
    p.add_argument('--outlier-db',type=float,default=6,help='Review flag threshold, never per-clip auto leveling')
    args=p.parse_args(); root=args.project.resolve(); work=root/'production/audiobook'
    sys.path.insert(0,str(root/'production'));from normalize_clips import process
    from render_audiobook import decode
    if not math.isfinite(args.outlier_db) or args.outlier_db<=0:raise ValueError('Positive finite outlier threshold required')
    levels=json.loads((work/'clip-levels.json').read_text('utf8'));groups=defaultdict(list);chapters=[]
    for path in sorted(work.glob('ch??.json')):
        data=json.loads(path.read_text('utf8')); chapters.append(data)
        for s in data['segments']:
            level=levels[s['filename']]
            if not math.isfinite(level['rms_db']) or level['rms_db'] < -80 or not 0<=level['trim_start']<level['trim_end']<=level['samples']:
                raise ValueError('Silent, near-silent or invalid source measurements: '+s['filename'])
            if level['trim_end']-level['trim_start']>24000*.8: groups[s['speaker']].append(level['rms_db'])
    speakers={s['speaker'] for d in chapters for s in d['segments']}
    old=json.loads(args.baseline.read_text('utf8')) if args.baseline else None
    medians={s:median(values) for s,values in groups.items()}
    if not old and not medians:raise ValueError('Insufficient speech samples to establish a first baseline')
    target=float(old['target_speech_rms_db']) if old else min(-20.0,min(medians.values())-.1)
    gains=dict(old['speaker_gain_db']) if old else {}
    for speaker in speakers-gains.keys():
        if speaker not in medians: raise ValueError('Insufficient >0.8s speech samples for new speaker: '+speaker)
        gains[speaker]=round(min(0,target-medians[speaker]),5)
    if any(gains[s]>0 for s in speakers): raise ValueError('Only attenuation is permitted')
    destination=work/'normalization-report.json'
    if destination.exists(): raise ValueError('Normalization already exists: use a fresh staging project')
    files=[];review_flags=[]
    for d in chapters:
        folder=root/f"story-reader/volume-{d['volume']}/audio/ch{d['chapter']:02}"
        (folder/'clips').mkdir(exist_ok=True)
        for s in d['segments']:
            source=folder/s['filename'];out=folder/'clips'/s['filename']
            if out.exists(): raise ValueError('Untracked normalized file exists; use fresh staging')
            process((source,out,gains[s['speaker']]))
            y=decode(out);level=levels[s['filename']]
            if abs(len(y)-level['samples'])>72:raise ValueError('Normalization changed audio length: '+s['filename'])
            peak=float(np.max(np.abs(y)))
            if not math.isfinite(peak) or not 1e-5<peak<=1.001:raise ValueError('Silent or invalid encoded peak: '+s['filename'])
            speech=y[level['trim_start']:min(len(y),level['trim_end'])]
            rms_db=20*math.log10(max(1e-8,float(np.sqrt(np.mean(speech**2)))))
            expected=level['rms_db']+gains[s['speaker']];error=rms_db-expected
            if not math.isfinite(error) or abs(error)>.5:raise ValueError('Encoded gain differs from planned speaker gain: '+s['filename'])
            residual=level['rms_db']-medians[s['speaker']] if s['speaker'] in medians else None
            if residual is not None and abs(residual)>=args.outlier_db:
                review_flags.append(dict(filename=s['filename'],speaker=s['speaker'],deviation_from_speaker_median_db=round(residual,3),reason='Listen: distinguish intended dynamics from generation failure; no automatic per-clip correction'))
            files.append({'chapter':d['chapter'],'filename':s['filename'],'speaker':s['speaker'],'gain_db':gains[s['speaker']],
                          'output_peak':round(peak,6),'output_speech_rms_db':round(rms_db,4),'gain_error_db':round(error,4),'decoded_samples':len(y)})
    report=dict(method='constant speaker gain, attenuation only; no trimming or merging',
                target_speech_rms_db=target,speaker_gain_db=gains,speaker_rms_baseline=medians,
                previous_gains_preserved=old is not None,files=files,clip_review_flags=review_flags,
                review_threshold_db=args.outlier_db,all_output_files_decoded=True,actual_listening=False)
    destination.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':'PASS','clips':len(files),'target_speech_rms_db':target}))
if __name__=='__main__':main()
