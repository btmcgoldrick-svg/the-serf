# Site builder (the-serf)

This branch holds the program that generates the published site on `main`, plus everything it reads:
the page data exported from Readymag (`serverdata.json`, `widgets.json`), the original full-size images and
media, and the page template, styles and script. GitHub Pages publishes `main` only, so nothing here is served.

## Rebuild the site

```sh
pip install pillow numpy
npm install @fontsource/source-code-pro          # self-hosted web fonts, read from node_modules/@fontsource
git clone -b main https://github.com/btmcgoldrick-svg/the-serf site
OUT=$PWD/site FONTSOURCE=$PWD/node_modules/@fontsource python3 build.py
cd site && git add -A && git commit -m "Rebuild" && git push
```

All layout changes (positions, sizes, flowers, menus) are made in `build.py`, `site.css`, `site.js` and
`template.html`, then rebuilt; edit those rather than the generated pages on `main`.

`make_caps.py` re-renders the About page's ASCII drop caps to images (needs Playwright and Chrome, and the
site served at localhost:8822); `img/ascii-frame.png` is the Issue 1 frame rendered the same way.
