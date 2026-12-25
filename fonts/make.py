"""원본(OFL)에서 KS X 1001 한글 2,350자와 라틴만 남긴다. pip install fonttools brotli"""
import pathlib, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
d = pathlib.Path(__file__).parent
text = ''.join(bytes([a, b]).decode('euc-kr') for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF)) + ''.join(map(chr, range(32, 127))) + '·…‘’“”~×©'
f = instantiateVariableFont(TTFont(d / 'Hahmlet.ttf'), {'wght': 700}); f.save(d / '_h.ttf')
for a, b in (('_h.ttf', 'hahmlet'), ('NanumGothic-Regular.ttf', 'nanum-r'), ('NanumGothic-Bold.ttf', 'nanum-b')):
    subset.main([str(d / a), f'--text={text}', '--flavor=woff2', '--name-IDs=', '--no-hinting', f'--output-file={d / (b + ".woff2")}']); print(b, (d / f'{b}.woff2').stat().st_size)
(d / '_h.ttf').unlink()
