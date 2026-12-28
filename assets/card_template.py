"""크랑이뉴스 카드 템플릿 (1080x1350, 인스타 4:5).

    from card_template import cover_card, article_card
    cover_card("10월 9일 (목)", ["헤드라인1", ...]).save("01.png")
    article_card(1, "경제", "제목", "본문 두세 문장", "생활 영향 한 줄",
                 krangi_says="크랑이 한마디", expr="happy").save("02.png")
expr: basic, happy, surprised, worried, wink

art=그림 파일 경로(또는 PIL 이미지)를 넣으면 코드 크랑이 대신 아래쪽에
가로 그림(힉스필드 생성, 16:9 권장)을 넣고 크랑이 한마디는 그림 위 말풍선으로 올린다.
    article_card(..., krangi_says="...", art="art/02.png")
    cover_card("11월 13일 (금)", [...], art="art/01.png")

질문형 표지(2026-12-28 주간 리포트 개선안 승인): question·answer 를 넣으면
고정 제목 "아침 경제 브리핑" 대신 그날의 질문(캡션 첫 줄과 같은 문장)을 크게,
그 아래 숫자 답 한 줄을 노란 띠로 넣는다. expr 로 크랑이 표정을 바꾼다.
    cover_card("12월 29일 (화)", [...], question="전셋값, 이제 좀 덜 오르나요?",
               answer="서울 전셋값 상승률 0.06%→0.03%, 반으로", expr="surprised",
               krangi_says="넘겨 보면 내 지갑 얘기까지 있어요!")
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from krangi import render_krangi, INK, GOLD, GOLD_DARK  # noqa: E402

W, H = 1080, 1350
BG = (255, 249, 236)
NAVY = (34, 40, 74)
ECON = (232, 120, 40)
POLI = (58, 104, 196)
LIFE_BG = (255, 233, 176)
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def f(size, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_R, size, index=1)


def wrap(d, text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        t = cur + ch
        if d.textlength(t, font=font) <= max_w:
            cur = t
        else:
            # 단어 중간에서 끊기지 않게 마지막 공백 기준으로 넘김
            sp = cur.rfind(" ")
            if sp > 0 and len(cur) - sp < 8:
                lines.append(cur[:sp])
                cur = cur[sp + 1:] + ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, lines, font, x, y, fill, gap=1.45):
    lh = int(font.size * gap)
    for ln in lines:
        d.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y


def bubble(img, box, text, font, tail_to):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=36, fill=(255, 255, 255), outline=INK, width=5)
    tx, ty = tail_to
    if tx < x0:  # 왼쪽 꼬리
        by = min(max(ty, y0 + 50), y1 - 50)
        d.polygon([(x0 + 3, by - 24), (x0 + 3, by + 24), (tx, ty)], fill=(255, 255, 255))
        d.line([(x0, by - 24), (tx, ty), (x0, by + 24)], fill=INK, width=5, joint="curve")
    else:  # 아래 꼬리
        bx = min(max(tx, x0 + 60), x1 - 60)
        d.polygon([(bx - 28, y1 - 3), (bx + 28, y1 - 3), (tx, ty)], fill=(255, 255, 255))
        d.line([(bx - 28, y1), (tx, ty), (bx + 28, y1)], fill=INK, width=5, joint="curve")
    lines = wrap(d, text, font, x1 - x0 - 70)
    lh = int(font.size * 1.4)
    yy = y0 + (y1 - y0 - lh * len(lines)) // 2 + 2
    for ln in lines:
        d.text(((x0 + x1) // 2, yy), ln, font=font, fill=INK, anchor="ma")
        yy += lh


def _load_art(art):
    if art is None:
        return None
    im = art if isinstance(art, Image.Image) else Image.open(art)
    return im.convert("RGB")


def paste_art(img, art, box, says=None):
    """그림을 box(x0,y0,x1,y1)에 가운데 맞춰 채우고 둥근 모서리로 붙인 뒤 말풍선을 올린다."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    a = art
    sc = max(bw / a.width, bh / a.height)
    a = a.resize((int(a.width * sc + 0.5), int(a.height * sc + 0.5)), Image.LANCZOS)
    left, top = (a.width - bw) // 2, (a.height - bh) // 2
    a = a.crop((left, top, left + bw, top + bh))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=36, fill=255)
    img.paste(a, (x0, y0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=36, outline=INK, width=5)
    if says:
        bf = f(32)
        maxw = int(bw * 0.42)
        tw = min(int(d.textlength(says, font=bf)) + 80, maxw)
        lines = wrap(d, says, bf, tw - 70)
        th = int(bf.size * 1.4) * len(lines) + 48
        bx0, by0 = x0 + 26, y0 + 26
        bubble(img, (bx0, by0, bx0 + tw, by0 + th), says, bf, (bx0 + tw + 30, by0 + th + 45))


def _no_emoji(t):
    """글꼴에 없는 이모지(🏠 등)는 네모로 깨지므로 지운다. 화살표(→)는 남긴다."""
    out = "".join(ch for ch in t if not (ord(ch) >= 0x1F000 or 0x2600 <= ord(ch) <= 0x27BF
                                          or ord(ch) in (0xFE0F, 0x200D)))
    return " ".join(out.split())


def header(d, right_text):
    d.rectangle([0, 0, W, 110], fill=NAVY)
    d.text((60, 55), "크랑이뉴스", font=f(44), fill=GOLD, anchor="lm")
    d.text((W - 60, 55), right_text, font=f(32, False), fill=(220, 224, 240), anchor="rm")


def footer(d):
    d.text((W // 2, H - 48), "출처: 한국경제 · @krang_news", font=f(26, False), fill=(150, 130, 100), anchor="mm")


def _life_band(d, band_y, band_h, life_lines, lf):
    d.rounded_rectangle([60, band_y, W - 60, band_y + band_h], radius=28, fill=LIFE_BG)
    d.ellipse([95, band_y + 30, 133, band_y + 68], fill=GOLD, outline=GOLD_DARK, width=3)
    d.text((114, band_y + 49), "!", font=f(28), fill=INK, anchor="mm")
    d.text((148, band_y + 49), "내 생활엔?", font=f(32), fill=GOLD_DARK, anchor="lm")
    draw_lines(d, life_lines, lf, 95, band_y + 76, INK, gap=1.4)


def cover_card(date_label, headlines, krangi_says=None, art=None,
               question=None, answer=None, expr="happy"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    header(d, date_label)
    if question:
        question = _no_emoji(question)
        answer = _no_emoji(answer) if answer else answer
        if krangi_says is None:
            krangi_says = "넘겨 보면 내 지갑 얘기까지 있어요!"
        d.text((62, 150), "아침 경제 브리핑 · 오늘의 질문", font=f(32, False), fill=GOLD_DARK)
        qf = f(68)
        y = draw_lines(d, wrap(d, question, qf, W - 120)[:2], qf, 60, 200, INK, gap=1.28)
        if answer:
            af = f(38)
            alines = wrap(d, answer, af, W - 190)[:2]
            ah = 44 + len(alines) * 54
            d.rounded_rectangle([60, y + 14, W - 60, y + 14 + ah], radius=26, fill=LIFE_BG)
            draw_lines(d, alines, af, 95, y + 34, INK, gap=1.42)
            y += 14 + ah
        y += 34
        nf, step, gap_after = f(33), 70, 22
        kr_size = 280
        max_lines = 1  # 질문형 표지는 공간이 좁아 제목 한 줄(25자 이내)
    else:
        if krangi_says is None:
            krangi_says = "오늘 아침 주머니 사정, 크랑이가 챙겨왔어요!"
        d.text((60, 175), "아침 경제 브리핑", font=f(76), fill=INK)
        d.text((62, 285), "오늘 꼭 알아야 할 뉴스 5", font=f(40, False), fill=GOLD_DARK)
        y = 380
        nf, step, gap_after = f(36), 80, 28
        kr_size = 330
        max_lines = 2

    for i, h in enumerate(headlines[:5], 1):
        r = int(nf.size * 0.78)
        d.ellipse([60, y, 60 + 2 * r, y + 2 * r], fill=GOLD)
        d.text((60 + r, y + r), str(i), font=f(int(nf.size * 0.88)), fill=INK, anchor="mm")
        lines = wrap(d, h, nf, W - 200)[:max_lines]
        y2 = draw_lines(d, lines, nf, 140, y + 2, INK, gap=1.3)
        y = max(y + step, y2 + gap_after)

    art = _load_art(art)
    if art is not None:
        paste_art(img, art, (60, max(y + 20, 800), W - 60, H - 95), krangi_says)
        footer(d)
        return img

    k = render_krangi(kr_size, expr)
    kx, ky = W - k.width - 40, H - k.height - 80
    img.paste(k, (kx, ky), k)
    bh = 170 if kr_size >= 330 else 150
    bubble(img, (60, ky + 40, kx + 10, ky + 40 + bh), krangi_says, f(34), (kx + 40, ky + 40 + bh + 40))
    footer(d)
    return img


def article_card(idx, category, title, body, life, krangi_says=None, expr="basic", art=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    header(d, f"{idx} / 5")
    col = ECON if category == "경제" else POLI
    d.rounded_rectangle([60, 150, 60 + 40 + d.textlength(category, font=f(32)), 206], radius=28, fill=col)
    d.text((80, 178), category, font=f(32), fill=(255, 255, 255), anchor="lm")

    y = draw_lines(d, wrap(d, title, f(58), W - 120)[:3], f(58), 60, 235, INK, gap=1.3)
    y += 25
    d.line([(60, y), (W - 60, y)], fill=(230, 214, 180), width=4)
    y += 35
    y = draw_lines(d, wrap(d, body, f(38, False), W - 120)[:6], f(38, False), 60, y, (60, 52, 40), gap=1.55)

    # 생활 영향 띠
    lf = f(38)
    life_lines = wrap(d, life, lf, W - 200)[:2]
    band_h = 90 + len(life_lines) * 54
    art = _load_art(art)
    if art is not None:
        band_y = y + 30
        _life_band(d, band_y, band_h, life_lines, lf)
        paste_art(img, art, (60, band_y + band_h + 35, W - 60, H - 95), krangi_says)
        footer(d)
        return img
    k = render_krangi(300, expr)
    band_y = H - 110 - k.height - band_h - 20
    band_y = max(band_y, y + 30)
    _life_band(d, band_y, band_h, life_lines, lf)

    # 크랑이 + 말풍선
    kx, ky = 50, H - k.height - 70
    img.paste(k, (kx, ky), k)
    if krangi_says:
        bubble(img, (kx + k.width + 30, ky + 60, W - 60, ky + 230), krangi_says, f(36), (kx + k.width - 15, ky + 175))
    footer(d)
    return img


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    cover_card("샘플 · 10월 9일", [
        "[샘플] 기준금리 동결, 연말 인하 가능성 열어둬",
        "[샘플] 반도체 수출 석 달 연속 증가",
        "[샘플] 전세대출 한도 축소 검토",
        "[샘플] 국회, 내년도 예산안 심사 착수",
        "[샘플] 청년 월세 지원 신청 기간 연장",
    ]).save(os.path.join(out, "sample_01_cover.png"))
    article_card(
        1, "경제",
        "[샘플] 기준금리 동결… 연말 인하 가능성은 열어둬",
        "이 카드는 디자인 확인용 예시 문장이에요. 실제 기사 내용이 아니에요. "
        "실제 카드에서는 이 자리에 기사 핵심을 두세 문장으로 직접 요약해서 넣어요.",
        "변동금리 대출이라면 당장 이자는 그대로, 연말 인하 여부를 지켜보세요",
        krangi_says="대출 이자 당장은 그대로예요! 연말을 노려봐요",
        expr="wink",
    ).save(os.path.join(out, "sample_02_article.png"))
    print("done")
