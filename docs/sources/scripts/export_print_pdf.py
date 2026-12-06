"""Print reviewed local HTML via Chromium, then render each PDF page for QA.

Serve the print folder over localhost, await every image/font and reject missing
assets. This never uses canvas.toDataURL or remote image fetching.
"""
from pathlib import Path
import argparse,functools,http.server,json,threading
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--html',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--browser-path',required=True);p.add_argument('--flatten-out',type=Path);p.add_argument('--raster-dpi',type=int,default=150);a=p.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    if a.flatten_out and (a.flatten_out.exists() or a.flatten_out.resolve()==a.out.resolve()):raise ValueError('Separate new flattened PDF path required')
    if not 72<=a.raster_dpi<=600:raise ValueError('Raster DPI must be 72..600')
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(a.html.resolve().parent)))
    threading.Thread(target=server.serve_forever,daemon=True).start();a.out.parent.mkdir(parents=True,exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,executable_path=a.browser_path);page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/'+a.html.name);page.evaluate('document.fonts.ready')
            page.wait_for_function('[...document.images].every(i=>i.complete&&i.naturalWidth>0)')
            if errors:raise ValueError(errors)
            page.pdf(path=str(a.out),prefer_css_page_size=True,print_background=True);browser.close()
    finally:server.shutdown();server.server_close()
    import fitz
    pdf=fitz.open(a.out);qa=a.out.parent/(a.out.stem+'-pages');qa.mkdir(exist_ok=True)
    for i,page in enumerate(pdf):page.get_pixmap(matrix=fitz.Matrix(1,1)).save(str(qa/f'page-{i+1:03}.png'))
    if a.flatten_out:
        flattened=fitz.open()
        for page in pdf:
            pix=page.get_pixmap(matrix=fitz.Matrix(a.raster_dpi/72,a.raster_dpi/72),alpha=False)
            target=flattened.new_page(width=page.rect.width,height=page.rect.height);target.insert_image(target.rect,stream=pix.tobytes('png'))
        a.flatten_out.parent.mkdir(parents=True,exist_ok=True);flattened.save(str(a.flatten_out),deflate=True);flattened.close()
    report=dict(status='EXPORTED_VISUAL_REVIEW_REQUIRED',pages=len(pdf),image_and_font_load='PASS',canvas_export_used=False,human_visual_pagination_checked=False,flattened_created=a.flatten_out is not None,flattened_text_selectable=False if a.flatten_out else None)
    a.out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(report))
if __name__=='__main__':main()
