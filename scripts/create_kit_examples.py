"""Create original, synthetic reproducibility resources; no book content."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));from production_kit import save
def main():
    from PIL import Image,ImageDraw
    out=ROOT/'assets/production-kit/example';out.mkdir(parents=True,exist_ok=True)
    chapters=[];scenes=[];vocabulary=[]
    actions=['opens the gate','examines a leaf','crosses the bridge','holds a lantern','studies the map','ties a ribbon','opens a notebook','watches a cloud','finds a smooth stone','kneels beside a stream','counts the windows','turns toward the hill','closes the umbrella','looks through the doorway','sets down the basket','waves to a friend']
    cameras=['wide establishing view','hands close-up','side medium view','face close-up']
    for ci,n in enumerate((30,46)):
        paras=[]
        for j in range(8):
            i=ci*8+j;pid=f'c{n}-p{j+1:03}';text=f'The traveler {actions[i]}.'
            para=dict(id=pid,sentences=[dict(id=pid+'-s1',text=text+' '),dict(id=pid+'-s2',text='A quiet moment follows.')])
            paras.append(para);vocabulary.append(dict(id=f'v{i+1:03}',sentence_id=pid+'-s2',term='quiet',meaning='조용한',sentenceMeaning='조용한 순간이 이어진다.'))
            scenes.append(dict(id=f'scene-{i+1:03}',sentence_id=pid+'-s1',insert_before_paragraph_id=pid,characters=['traveler'],action=actions[i],camera=cameras[i%4],location='Original fictional garden',continuity='Same green coat and short dark hair; maintain the prior action state.',source_quote=actions[i]))
        chapters.append(dict(number=n,volume=3 if ci==0 else 4,title=f'Original chapter {n}',paragraphs=paras))
    chapters.append(dict(number=47,volume=4,kind='appendix',label='Author note',title='Original example note',paragraphs=[dict(id='note-p001',sentences=[dict(id='note-p001-s1',text='This is an original demonstration, not an excerpt from a book.')])]))
    # A second term in a sentence demonstrates multiple contextual entries.
    vocabulary.append(dict(id='v999',sentence_id='c30-p001-s2',term='moment',meaning='순간'))
    sheet=Image.new('RGB',(400,260),'#eaf0dd');d=ImageDraw.Draw(sheet);d.ellipse((160,25,240,105),fill='#795841');d.rectangle((135,100,265,230),fill='#417047');d.text((15,240),'SYNTHETIC TEST REFERENCE',fill='black');sheet.save(out/'synthetic-character.png')
    book=dict(book_id='production-kit-demo',title='Original production toolkit example',language='en',chapters=chapters,vocabulary=vocabulary,characters=[dict(name='Traveler',description='Original fictional example; no source novel.',visual_notes='Synthetic test reference, not approved model art.',sheets=['synthetic-character.png'])])
    save(out/'book.json',book)
    plan=dict(batch_id='example-001',grid=[4,4],style='Original fictional illustration; this package fixture is synthetic, not generated art.',
              characters=dict(traveler=dict(source_facts='Original fixture traveler; no borrowed novel facts.',design_choices='Short dark hair and green coat selected only for this fixture.',approved=True,approval_evidence='Fixture author approved the synthetic diagram only to test file wiring, not real visual quality.',references=['synthetic-character.png'])),
              scenes=scenes,grid_reviewed=True,grid_review_evidence='Synthetic numbered colors visually distinguish all 16 cells; not a generated-art quality claim.')
    save(out/'scene-plan.json',plan)
    grid=Image.new('RGB',(1280,1280),'white');d=ImageDraw.Draw(grid)
    for i in range(16):
        x=i%4*320;y=i//4*320;d.rectangle((x+3,y+3,x+316,y+316),fill=(60+i*9,110+i*5,160-i*5));d.text((x+18,y+18),f'SYNTHETIC CELL {i+1}',fill='white');d.ellipse((x+80,y+80,x+160+i*4,y+170),outline='white',width=5)
    grid.save(out/'synthetic-grid.png')
    # An explicitly reviewed order swaps the physical pages back to source order.
    import fitz
    pdf=fitz.open()
    for physical,printed in enumerate((2,1),1):
        page=pdf.new_page();page.insert_text((72,72),f'Original printed page {printed}');page.insert_text((72,115),f'The traveler records moment {printed}.');page.insert_text((290,800),str(printed))
    pdf.save(str(out/'synthetic-scan.pdf'));pdf.close()
    import hashlib
    save(out/'page-order.json',dict(pdf_sha256=hashlib.sha256((out/'synthetic-scan.pdf').read_bytes()).hexdigest(),approved=True,pages=[dict(physical_page=n,printed_page=i+1,rotate=0,deskew_degrees=0,chapter=30,include=True,reviewed=True) for i,n in enumerate((2,1))]))
    # The input for the downloadable two-chapter Canvas demonstration is retained.
    import copy
    tts=ROOT/'assets/gemini-canvas-tts';sys.path.insert(0,str(tts/'scripts'))
    from build import generate
    from drama_contract import record_review
    from build_all_chapters import build as all_html
    drama=json.loads((tts/'assets/dramatic-example.json').read_text('utf8'));drama.update(prefix='KIT',revision='V01')
    second=copy.deepcopy(drama['chapters'][0]);second.update(number=2,title='Original second chapter');mapping={s['sentence_id']:'c2-'+s['sentence_id'] for s in second['segments']}
    for s in second['segments']:
        s['sentence_id']=mapping[s['sentence_id']];s['paragraph_id']='c2-'+s['paragraph_id']
        for k in ('context_before','context_after'):s[k]=[mapping[x] for x in s[k]]
        for cue in s['performance']['cue_links']:
            for k in ('source_sentence_id','target_sentence_id'):cue[k]=mapping[cue[k]]
    drama['chapters'][0]['segments'][-1]['context_after']=[second['segments'][0]['sentence_id']];second['segments'][0]['context_before']=['p0002-s1'];drama['chapters'].append(second)
    save(out/'all-chapters-book.json',drama)
    receipt=record_review(drama,'Original fixture author','Authored two-chapter example text and context reviewed for reproducibility. No actual Canvas generation or listening.')
    save(out/'all-chapters-review.json',receipt)
    generated=ROOT/'assets/production-kit/example-tts';generate(drama,generated,receipt)
    target=generated/'ALL_CHAPTERS_CANVAS.html'
    # Rebuild only this exact generated demonstration after canonical validation.
    if target.exists():
        need_path=generated.resolve()/target.name
        if target.resolve()!=need_path:raise ValueError('Unexpected demo path')
        target.unlink()
    all_html(generated,target)
    print('Created original toolkit examples: 3 sections, 33 sentences, 17 contextual terms, 16 synthetic panels, 2 PDF pages')
if __name__=='__main__':main()
