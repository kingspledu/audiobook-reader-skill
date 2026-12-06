"""Regression tests of actual review gates and references; no model calls."""
from pathlib import Path
import copy,json,tempfile,unittest,subprocess,sys
from drama_contract import validate_book,record_review,validate_receipt,validate_episode
from review_script import prepare
from build import generate
from copy_site import extract_episode
ROOT=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
    def setUp(self):
        self.book=json.loads((ROOT/'assets/dramatic-example.json').read_text('utf8'))
    def test_valid(self):self.assertEqual(len(validate_book(self.book)),3)
    def test_profiles_without_contract_are_not_ignored(self):
        del self.book['production_contract']
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):generate(self.book,Path(tmp)/'output')
    def test_missing_profile(self):
        del self.book['cast']['friend']['speech_profile']['accent']
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_duplicate_sentence(self):
        self.book['chapters'][0]['segments'][1]['sentence_id']='p0001-s1'
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_missing_context(self):
        self.book['chapters'][0]['segments'][1]['context_before']=['absent']
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_wrong_direction(self):
        self.book['chapters'][0]['segments'][0]['context_after']=['p0001-s1']
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_missing_neighbour(self):
        self.book['chapters'][0]['segments'][1]['context_before']=[]
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_wrong_cue_actor(self):
        self.book['chapters'][0]['segments'][2]['performance']['cue_links'][0]['applies_to_cast_id']='friend'
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_fabricated_cue_text(self):
        self.book['chapters'][0]['segments'][2]['performance']['cue_links'][0]['cue_text']='she screamed'
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_absent_cue_source(self):
        self.book['chapters'][0]['segments'][2]['performance']['cue_links'][0]['source_sentence_id']='missing'
        with self.assertRaises(ValueError):validate_book(self.book)
    def test_stale_review(self):
        receipt=record_review(self.book,'Fixture author','Explicit review of authored fixture')
        self.book['cast']['narrator']['speech_profile']['accent']='Changed accent'
        with self.assertRaises(ValueError):validate_receipt(self.book,receipt)
    def test_missing_review_blocks_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'generated'
            with self.assertRaises(ValueError):generate(self.book,path)
            self.assertFalse(path.exists())
    def test_review_draft_keeps_unconfirmed_state(self):
        self.book['chapters'][0]['segments'][0]['review']['attribution']='user_review_required'
        before=copy.deepcopy(self.book)
        with tempfile.TemporaryDirectory() as tmp:
            prepare(self.book,tmp)
            self.assertEqual(self.book,before)
            self.assertIn('생성 차단',(Path(tmp)/'DRAMA_SCRIPT.html').read_text('utf8'))
            self.assertFalse((Path(tmp)/'REVIEW_RECEIPT.json').exists())
        with self.assertRaises(ValueError):record_review(self.book,'Reviewer','Unresolved cannot pass')
    def test_generation_resolves_context_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt=record_review(self.book,'Fixture author','Explicit review of authored fixture')
            generate(self.book,tmp,receipt)
            page=next(Path(tmp).glob('*_GEMINI_CANVAS_TTS.html')).read_text('utf8');episode=extract_episode(page)
            validate_episode(episode)
            s=episode['scenes'][0]['segments'][2]
            self.assertEqual(s['context_before_resolved'][0]['speaker'],'Narrator')
            self.assertEqual(s['context_before_resolved'][1]['speaker'],'Friend')
            self.assertEqual(s['cue_sources'][0]['text'],'I stop by the window.')
            s['speech_profile']=dict(s['speech_profile'],accent='Changed')
            with self.assertRaises(ValueError):validate_episode(episode)
    def test_cross_chapter_context(self):
        second=copy.deepcopy(self.book['chapters'][0]);second.update(number=2,title='Chapter 2')
        mapping={s['sentence_id']:'c2-'+s['sentence_id'] for s in second['segments']}
        for s in second['segments']:
            s['sentence_id']=mapping[s['sentence_id']];s['paragraph_id']='c2-'+s['paragraph_id']
            for k in ('context_before','context_after'):s[k]=[mapping[x] for x in s[k]]
            for cue in s['performance']['cue_links']:
                for k in ('source_sentence_id','target_sentence_id'):cue[k]=mapping[cue[k]]
        self.book['chapters'][0]['segments'][-1]['context_after']=[second['segments'][0]['sentence_id']]
        second['segments'][0]['context_before']=['p0002-s1']
        self.book['chapters'].append(second)
        self.assertEqual(len(validate_book(self.book)),6)
    def test_cli_review_and_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);source=folder/'book.json';source.write_text(json.dumps(self.book),'utf8')
            def run(*args):return subprocess.run([sys.executable,*map(str,args)],capture_output=True)
            self.assertEqual(run(ROOT/'scripts/review_script.py','prepare',source,'--out',folder/'review').returncode,0)
            result=run(ROOT/'scripts/review_script.py','approve',source,'--out',folder/'review','--reviewer','Fixture author','--note','Reviewed the authored three-sentence fixture and profiles')
            self.assertEqual(result.returncode,0,result.stderr)
            result=run(ROOT/'scripts/build.py',source,'--review',folder/'review/REVIEW_RECEIPT.json','--out',folder/'generated')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(len(list((folder/'generated').glob('*_GEMINI_CANVAS_TTS.html'))),1)
    def test_changed_review_display_blocks_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);source=folder/'book.json';source.write_text(json.dumps(self.book),'utf8');prepare(self.book,folder/'review')
            (folder/'review/DRAMA_SCRIPT.html').write_text('Changed display','utf8')
            result=subprocess.run([sys.executable,str(ROOT/'scripts/review_script.py'),'approve',str(source),'--out',str(folder/'review'),'--reviewer','Fixture author','--note','Test changed display rejection'],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse((folder/'review/REVIEW_RECEIPT.json').exists())
if __name__=='__main__':unittest.main()
