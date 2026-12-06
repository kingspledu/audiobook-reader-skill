"""Create the authored v2 fixture and its explicitly reviewed demonstration.

This is a package-maintenance fixture, never an automatic approval tool for books.
"""
from pathlib import Path
import copy,json,sys
ROOT=Path(__file__).resolve().parents[1];TTS=ROOT/'assets/gemini-canvas-tts'
sys.path.insert(0,str(TTS/'scripts'))
from review_script import prepare
from drama_contract import record_review
from build import generate

def main():
    book=copy.deepcopy(json.loads((ROOT/'examples/reviewed-tts-book.json').read_text('utf8')))
    book.update(production_contract='dramatic-tts-2',prefix='DRAMA',revision='V02')
    for cid,actor in book['cast'].items():
        actor['speech_profile']=dict(language='en-US',accent='Use the same General American English accent throughout this original example.',
            intonation='Measured, restrained phrases; preserve this identity while allowing context-specific stress.',
            pace_baseline='Conversational, with clear consonants; do not read the directions.',
            pronunciation=[],avoid=['Unplanned accent or dialect switches.','Whispering, breathy ASMR or invented nonverbal events.'])
    last=book['chapters'][0]['segments'][2]
    last['context_before']=['p0001-s1','p0001-s2']
    last['performance']['cue_links']=[dict(source_sentence_id='p0001-s1',target_sentence_id='p0002-s1',applies_to_cast_id='narrator',
        cue_text='stop by the window',instruction='Retain the physical stillness of the earlier stop while deciding to stay; add no sigh.')]
    path=TTS/'assets/dramatic-example.json';path.write_text(json.dumps(book,ensure_ascii=False,indent=2)+'\n','utf8')
    out=TTS/'assets/demo-drama';prepare(book,out/'script-review')
    receipt=record_review(book,'Package example author — text review only','Original three-sentence fixture: checked source preservation, two fixed actors, private thought identity, literal action cue and paragraph continuity. No audio was generated or listened to.')
    (out/'script-review/REVIEW_RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n','utf8')
    generate(book,out,receipt)
    print('Built authored v2 demonstration with separate script review')
if __name__=='__main__':main()
