# The Bunleap Chronicle: how to use and edit

1. Copy `README.md` and the `assets/` folder into your `Bunleapp/Bunleapp` repository and push.
   GitHub picks the light or dark edition from each viewer's theme.
2. To change a headline or story, edit the `LEFT`, `CENTER`, `RIGHT` or `ADS` text in `generate.py`, then run (it rewrites `assets/news-page-light.svg` and `news-page-dark.svg`; you can ignore the other SVGs it makes):

   pip install fonttools brotli numpy pillow
   python3 generate.py . path/to/japchayy-bl-badge-icon.png

   It downloads nothing; it needs the four fonts in `fonts/` (UnifrakturMaguntia and Old Standard TT, both SIL Open Font License).
