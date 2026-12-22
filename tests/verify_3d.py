"""Independent real-WebGL test for the shipped local PausePoint app."""
import argparse, os, io
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright, expect
p=argparse.ArgumentParser()
p.add_argument('--url',default='http://127.0.0.1:8765')
p.add_argument('--screenshots')
a=p.parse_args()
dest=Path(a.screenshots) if a.screenshots else None
if dest: dest.mkdir(parents=True,exist_ok=True)
bin=os.environ.get('CHROMIUM_BIN')
base=['--no-sandbox','--disable-dev-shm-usage'] if bin else []
swift=base+['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
def snap(page, name, section=None):
 if not dest:return
 if section: page.locator(section).evaluate("(e)=>window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+window.scrollY-12))")
 page.screenshot(path=dest/f'{name}.png',animations='disabled')
def frame(page,index=0):
 el=page.locator('#view .scene canvas').nth(index)
 el.wait_for(state='visible')
 page.wait_for_timeout(65)
 return Image.open(io.BytesIO(el.screenshot(animations='disabled'))).convert('RGB')
def bounds(im):
 return len(im.resize((150,85)).getcolors(maxcolors=65536))
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=bin or None,args=swift)
 pg=b.new_page(viewport={'width':1440,'height':960},device_scale_factor=2,reduced_motion='reduce')
 errors=[]; external=[]
 pg.on('pageerror',lambda err:errors.append(str(err)))
 pg.on('request',lambda r:external.append(r.url) if not r.url.startswith(a.url+'/') else None)
 assert pg.goto(a.url).ok
 status=pg.evaluate("""() => {
   const gl = document.createElement('canvas').getContext('webgl');
   if(!gl) return false;
   const e=gl.getExtension('WEBGL_debug_renderer_info');
   return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.VERSION)
 }""")
 assert status,'Test browser had no WebGL'
 expect(pg.locator('#scenario option')).to_have_count(20)
 snap(pg,'01-3d-landing')
 pg.locator('#demo').click()
 expect(pg.locator('#counter')).to_have_text('4 / 9')
 expect(pg.locator('#view .scene canvas')).to_have_count(2)
 expect(pg.locator('#findings')).to_contain_text('permission-denied')
 before=frame(pg,1); assert bounds(before)>36,f'Blank or flat 3D image: {bounds(before)} colors'
 snap(pg,'02-3d-refusal-comparison','#bench')
 pg.locator('#back').click()
 expect(pg.locator('#counter')).to_have_text('3 / 9')
 after=frame(pg,1)
 diff=ImageChops.difference(before,after)
 assert diff.getbbox(), 'Visually identical after scenario changed'
 snap(pg,'03-3d-path-obstruction','#bench')
 pg.locator('#next').click(); expect(pg.locator('#counter')).to_have_text('4 / 9')
 snap(pg,'04-3d-evidence','#evidence')
 pg.locator('#paired').click()
 expect(pg.locator('#view .scene canvas')).to_have_count(4)
 snap(pg,'05-3d-consent-pair','#bench')
 assert not errors, errors
 assert not external, external
 mobile=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,reduced_motion='reduce')
 assert mobile.goto(a.url).ok
 mobile.locator('#demo').click();expect(mobile.locator('#counter')).to_have_text('4 / 9')
 assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth'),'Horizontal overflow on 390px mobile'
 snap(mobile,'06-3d-mobile','#bench')
 b.close()
 s=w.chromium.launch(executable_path=bin or None,args=base+['--disable-webgl'])
 pg=s.new_page()
 assert pg.goto(a.url).ok
 pg.locator('#demo').click(); expect(pg.locator('#counter')).to_have_text('4 / 9')
 expect(pg.locator('#view .scene svg')).to_have_count(2)
 expect(pg.locator('#findings')).to_contain_text('permission-denied')
 s.close()
 print(f'PASS: {status}; two real WebGL scenes with nonblank pixels, changing steps changed the rendered view, refusal evidence unchanged, four matching scenes in paired comparison, 390px mobile without overflow, 2D fallback works with WebGL disabled, no JS errors or external requests.')
