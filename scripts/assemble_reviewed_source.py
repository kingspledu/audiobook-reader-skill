"""Assemble editorially corrected pages with explicit joins; never infer OCR truth.

Input: extraction folder and a reviewed source plan. Each paragraph has pages,
sentences [{id,text}], review_evidence; chapters have explicit number/volume/title.
Corrected page files remain separate. Text differences must be explained, not
silently normalized. Existing chapter tail joins are specified by paragraph IDs.
"""
from pathlib import Path
import argparse,json,sys,re
from production_kit import load,save,need,local,source,digest
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--extraction',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    extraction=load(a.extraction/'EXTRACTION.json');plan=load(a.plan);need(plan.get('reviewed') is True,'Source plan not reviewed');need(not a.out.exists(),'Refusing overwrite')
    available={r['physical_page']:r for r in extraction['pages']};used=set();diffs=[]
    for c in plan['book']['chapters']:
        for paragraph in c['paragraphs']:
            need(paragraph.get('pages') and paragraph.get('review_evidence'),'Paragraph page provenance and review evidence required')
            need(all(n in available for n in paragraph['pages']),'Unknown physical page')
            used.update(paragraph['pages'])
    need(used==set(available),'Some included extracted pages are not assigned to the reviewed source')
    # Compare complete included pages with complete reviewed text, preserving all
    # raw evidence. OCR corrections/header removal need a deliberate explanation.
    raw=''.join(local(a.extraction,r['text_file']).read_text('utf8') for r in extraction['pages'])
    body=''.join(s['text'] for c in plan['book']['chapters'] for p in c['paragraphs'] for s in p['sentences'])
    need(re.sub(r'\s+','',raw)==re.sub(r'\s+','',body) or plan.get('correction_evidence'),'Raw/reviewed text differs: record OCR/header/folio correction evidence')
    ids,paras=source(plan['book'])
    for join in plan.get('joins',[]):
        need(join['previous_paragraph_id'] in paras and join['next_paragraph_id'] in paras and join.get('review_evidence'),'Explicit join anchors/evidence required')
        order=list(paras);need(order.index(join['next_paragraph_id'])==order.index(join['previous_paragraph_id'])+1,'Join paragraphs are not adjacent in source order')
    save(a.out,plan['book']);save(a.out.with_suffix('.review.json'),dict(schema='source-assembly-review-1',input_pdf_sha256=extraction['pdf_sha256'],reviewed_book_sha256=digest(a.out.read_bytes()),raw_sha256=digest(raw.encode('utf8')),pages_used=sorted(used),joins=plan.get('joins',[]),correction_evidence=plan.get('correction_evidence'),full_character_proofread=plan.get('full_character_proofread') is True,review_attestation_only=True))
    print(json.dumps({'status':'ASSEMBLED_REVIEWED_INPUT','sentences':len(ids),'independent_ocr_truth_verified':False}))
if __name__=='__main__':main()
