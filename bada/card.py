"""미리보기 그림 1200x630. 물 높이는 해변마다 실제 비율로 다르게 찬다. (pip install pillow)"""
import pathlib
from PIL import Image, ImageDraw, ImageFont
FONTS = pathlib.Path(__file__).parent.parent / 'fonts'

def draw(items, out):
    big = ImageFont.truetype(str(FONTS / 'Hahmlet.ttf'), 84); big.set_variation_by_axes([700])
    small = ImageFont.truetype(str(FONTS / 'NanumGothic-Bold.ttf'), 30)
    for name, title, cm in items:
        im = Image.new('RGB', (1200, 630), '#BFDFE3'); d = ImageDraw.Draw(im); px = 0.35   # 1cm = 0.35px
        low = 575; high = low - cm * px
        d.polygon([(620, 630), (1200, 130), (1200, 630)], fill='#DDBB7C')
        for y, c in ((high, '#5FA9AE'), (low - 4, '#0E6672')):
            x = 620 + (630 - y) / 500 * 580; d.polygon([(0, y), (x, y), (620, 630), (0, 630)], fill=c)
        d.line((0, high, 620 + (630 - high) / 500 * 580, high), fill='#FFFFFF', width=5)
        f = big; lines = title.split('\n')
        while max(d.textlength(l.strip(), font=f) for l in lines) > 1000: f = ImageFont.truetype(str(FONTS / 'Hahmlet.ttf'), f.size - 6); f.set_variation_by_axes([700])
        for i, l in enumerate(lines): d.text((64, 44 + i * f.size * 1.3), l.strip(), font=f, fill='#08323C')
        d.text((64, 578), '바다가 있는 시간   출처: GenRank.com', font=small, fill='#FFFFFF')
        im.save(out / f'{name}.png', optimize=True)
