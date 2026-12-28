"""크랑이툰 조립기: 대사 없는 그림 + episode.json -> 1080x1350 완성본.
사용: python3 assets/toon_template.py toon/ep01
art/01.jpg.. 을 읽어 01.png.. 과 contact.jpg(전체 미리보기)를 만든다.
글자가 화면이나 말풍선을 넘으면 경고를 내고 종료 코드 1로 끝난다.
"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps
W, H = 1080, 1350
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'
C = dict(ink=(58,42,18), red=(224,84,40), yellow=(247,190,60), navy=(35,40,73),
         white=(255,255,255), soft=(120,100,68), handle=(150,130,95))
warn = []
def font(w, s): return ImageFont.truetype(FONT % w, s, index=1)
def text(d, x, y, s, size=56, weight='Black', color='ink'):
    f = font(weight, size); b = d.textbbox((x, y), s, font=f, anchor='mm')
    if b[0] < 24 or b[2] > W-24 or b[1] < 16 or b[3] > H-8: warn.append(f'화면 밖: {s}')
    d.text((x, y), s, font=f, fill=C[color], anchor='mm')
def caption(d, s, x=60, y=80):
    w = d.textlength(s, font=font('Bold', 36))
    d.rounded_rectangle([x, y-34, x+w+56, y+34], 14, fill=C['navy'])
    text(d, x+28+w/2, y, s, 36, 'Bold', 'white')
def pill(d, x, y, w, s, size=44, color='white'):
    h = size*.95
    d.rounded_rectangle([x-w/2, y-h, x+w/2, y+h], h, fill=C['navy'])
    text(d, x, y-1, s, size, 'Bold', color)
def bubble(im, box, tail, lines, size=56):
    S, lw = 3, 6; x0, y0, x1, y1 = box; bx, tx, ty = tail
    L = Image.new('RGBA', (W*S, H*S), (0,0,0,0)); d = ImageDraw.Draw(L)
    r = min(60, (y1-y0)//2); ink = C['ink']+(255,); wh = (255,255,255,255)
    P = lambda *p: [(a*S, b*S) for a, b in p]
    d.rounded_rectangle([v*S for v in box], r*S, fill=ink)
    d.polygon(P((bx-30, y1-lw), (bx+30, y1-lw), (tx, ty)), fill=ink)
    d.rounded_rectangle([(x0+lw)*S, (y0+lw)*S, (x1-lw)*S, (y1-lw)*S], (r-lw)*S, fill=wh)
    d.polygon(P((bx-20, y1-lw-3), (bx+20, y1-lw-3), (tx+(bx-tx)*.16, ty-(ty-y1)*.3)), fill=wh)
    L = L.resize((W, H), Image.LANCZOS); im.paste(L, (0, 0), L)
    d = ImageDraw.Draw(im); step = size*1.3; cy = (y0+y1)/2 - step*(len(lines)-1)/2 - 3
    for n, s in enumerate(lines):
        col = 'red' if s.startswith('*') else 'ink'; s = s.lstrip('*')   # *로 시작하면 빨간 강조
        if d.textlength(s, font=font('Black', size)) > x1-x0-40: warn.append(f'말풍선 넘침: {s}')
        text(d, (x0+x1)/2, cy+n*step, s, size, 'Black', col)
def build(folder):
    ep = json.load(open(f'{folder}/episode.json', encoding='utf-8')); out = []
    for i, cut in enumerate(ep['cuts'], 1):
        im = ImageOps.fit(Image.open(f'{folder}/art/{i:02d}.jpg').convert('RGB'), (W, H), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for e in cut['items']:
            e = dict(e); k = e.pop('type')
            if k == 'bubble': bubble(im, **e)
            elif k == 'arrow':
                x, y = e['x'], e['y']; d.polygon([(x-20,y-12),(x+20,y-12),(x,y+14)], fill=C['yellow'])
            else: dict(text=text, caption=caption, pill=pill)[k](d, **e)
        if cut.get('handle', True):
            d.text((1050, 1325), '@krang_news', font=font('Regular', 24), fill=C['handle'], anchor='rm')
        im.save(f'{folder}/{i:02d}.png'); out.append(im)
    rows = -(-len(out)//4); S = Image.new('RGB', (2160, 675*rows), 'white')
    for i, im in enumerate(out): S.paste(im.resize((540, 675), Image.LANCZOS), (i%4*540, i//4*675))
    S.save(f'{folder}/contact.jpg', quality=88)
    print(f'{len(out)}컷 완성'); [print('경고', w) for w in warn]
    return 1 if warn else 0
if __name__ == '__main__': sys.exit(build(sys.argv[1].rstrip('/')))
