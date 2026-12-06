"""Exercise the published v2 example with real browser DOM and copy renderer."""
from pathlib import Path
import argparse,copy,functools,http.server,json,subprocess,sys,threading
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];TTS=ROOT/'assets/gemini-canvas-tts'
def main():
    p=argparse.ArgumentParser();p.add_argument('--browser-path',required=True);a=p.parse_args()
    subprocess.run([sys.executable,'-X','utf8',str(TTS/'scripts/test_drama_contract.py')],check=True)
    for script,folder in [('verify.cjs',TTS/'assets/demo-drama'),('verify_site_episodes.cjs',TTS/'assets/demo-drama/code-copy')]:
        subprocess.run(['node',str(TTS/'scripts'/script),str(folder)],check=True)
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(TTS/'assets/demo-drama')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,executable_path=a.browser_path)
            page=browser.new_page(viewport={'width':390,'height':844});errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)))
            def route(r):
                if r.request.url.startswith('http://127.0.0.1:'):r.continue_()
                else:
                    requests.append(r.request.url);r.fulfill(status=200,content_type='text/javascript',body='')
            page.route('**/*',route)
            page.goto(f'http://127.0.0.1:{server.server_port}/script-review/DRAMA_SCRIPT.html')
            assert page.locator('.spoken').count()==3
            assert page.locator('.spoken').all_text_contents()==['I stop by the window.','The street is quiet.','I will wait here.']
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            page.goto(f'http://127.0.0.1:{server.server_port}/DRAMA_C01_V02_GEMINI_CANVAS_TTS.html')
            page.wait_for_function("document.querySelectorAll('.acting-guide').length===3")
            prompt=page.evaluate('makePrompt(2)')
            assert prompt.endswith('I will wait here.') and 'General American English' in prompt and 'Friend' in prompt and 'stop by the window' in prompt
            page.locator('.acting-guide').last.click();assert 'General American English' in page.locator('.acting-guide').last.inner_text()
            error=page.evaluate("(()=>{turns[2].speech_profile.accent='Unreviewed accent';try{makePrompt(2);return ''}catch(e){return e.message}})()")
            assert '프로필' in error
            page.reload();page.wait_for_function("document.querySelectorAll('.acting-guide').length===3")
            error=page.evaluate("(()=>{turns[2].text='Unreviewed words.';try{makePrompt(2);return ''}catch(e){return e.message}})()")
            assert '재검수' in error
            assert not errors,errors
            assert not any('generativelanguage.googleapis.com' in url for url in requests)
            browser.close()
    finally:server.shutdown();server.server_close()
    sys.path.insert(0,str(TTS/'scripts'));from verify_copy_site import verify
    copied=verify(TTS/'assets/demo-drama/code-copy',a.browser_path)
    report=dict(status='PASS',contract='dramatic-tts-2',contract_tests=17,review_script_html_and_markdown=True,
                profile_and_resolved_context_in_actual_prompt=True,unreviewed_runtime_text_or_profile_blocked=True,
                mobile_review_no_horizontal_overflow=True,canonical_copy_browser=copied,
                actual_canvas_generation=False,actual_audio_listened=False,physical_device_tested=False)
    (ROOT/'verification/DRAMA_WORKFLOW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
