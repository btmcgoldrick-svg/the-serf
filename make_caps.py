"""One-off: render the About page's ASCII drop caps to transparent images (img/cap-<id>.png),
cropped to their ink, at 3x. Text-drawn caps shift between browsers; pictures don't."""
import asyncio, json, importlib.util, os
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('OUT', '/home/claude/the-serf')
from PIL import Image
spec = importlib.util.spec_from_file_location('b', os.path.join(HERE, 'build.py'))
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
from playwright.async_api import async_playwright
CAPS = {'2b74a7': False, '4366e7': False, 'd9280f': True, '91f5d7': True}
meta = {}


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await br.new_page(viewport={'width': 1200, 'height': 900}, device_scale_factor=3)
        for tail, phone in CAPS.items():
            c = b.Ctx('about', phone)
            w = b.merged(b._w('about', tail), phone)
            h = b.r_text(dict(w, _geo='left:0;top:0;width:%spx;height:%spx' % (w['w'], w['h'])), c)
            doc = ('<!doctype html><html><head><link rel="stylesheet" href="http://localhost:8822/assets/site.css">'
                   '<style>html,body{background:transparent!important;margin:0}.w{position:absolute}</style></head>'
                   f'<body><div id="box" style="position:relative;width:{w["w"] + 40}px;height:{w["h"] + 40}px">{h}</div></body></html>')
            open(f'{SITE}/_cap_{tail}.html', 'w').write(doc)
            await pg.goto(f'http://localhost:8822/_cap_{tail}.html')
            await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(400)
            out = f'{HERE}/img/cap-{tail}.png'
            await pg.locator('#box').screenshot(path=out, omit_background=True)
            im = Image.open(out); bb = im.split()[-1].point(lambda v: 255 if v > 30 else 0).getbbox()
            im.crop(bb).save(out)
            meta[tail] = {'w': (bb[2] - bb[0]) / 3, 'h': (bb[3] - bb[1]) / 3, 'dx': bb[0] / 3, 'dy': bb[1] / 3}
            print(tail, meta[tail])
        await br.close()
asyncio.run(main())
json.dump(meta, open(os.path.join(HERE, 'img/caps.json'), 'w'), indent=1)
import glob; [os.remove(f) for f in glob.glob(f'{SITE}/_cap_*.html')]
