"""페이지 글. 스크립트 없이도 해변마다 물 높이 차, 권한 답, 기준항을 읽을 수 있게 첫 HTML 에 적는다."""
import json
from html import escape as h
from urllib.parse import quote
from .genrank import CATEGORY, SITE
from .join import neap, spring

NAME = '바다가 있는 시간'
MAN = 170
q_url = lambda s: f'{SITE}/q/{s}'
e_url = lambda s: f'{SITE}/e/{quote(s)}'
c_url = f'{SITE}/c/{CATEGORY}'
SHORT = {'travel-beaches-best-general': '국내 해변 추천', 'travel-beaches-best-general-2': '한적한 해변', 'beaches-families-ko': '아이와 가는 해변'}


def day(w): return f'{int(w[5:7])}월 {int(w[8:])}일 주'

def has(w, a, b):
    c = ord(w[-1]); return w + (a if 0xAC00 <= c <= 0xD7A3 and (c - 0xAC00) % 28 else b)

def height(cm): return f'{cm}cm' if cm < 100 else f'{cm / 100:.1f}m'

def like(cm):
    if cm < 50: return '무릎에도 닿지 않습니다'
    if cm < MAN: return '어른 키보다 낮습니다'
    k = cm / MAN
    return '어른 키와 비슷합니다' if k < 1.25 else f'어른 키의 {k:.1f}배입니다'

def tone(b):
    s = spring(b['tide'])
    if s < 50: return f'{b["name"]}에서는 물때를 따지지 않아도 됩니다. 물이 가장 크게 드나드는 사리에도 높이 차가 {s}cm입니다.'
    return f'{b["name"]}의 바닷물은 사리에 {height(s)}, 조금에 {height(neap(b["tide"]))}를 오르내립니다. 사리의 차이는 {like(s)}.'


def page(*, title, desc, path, og, up, site, body, data=None, js=False, cls=''):
    blob = f'<script type="application/json" id="d">{json.dumps(data, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>' if data else ''
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)}</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{site}{path}">
<meta property="og:type" content="website"><meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}">
<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{site}og/{og}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0A4552">
<link rel="icon" href="{up}icon.svg" type="image/svg+xml"><link rel="preload" href="{up}hahmlet.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{up}sea.css"></head>
<body class="{cls}">{body}{blob}{f'<script type="module" src="{up}app.js"></script>' if js else ''}</body></html>'''


def bar(up, qs):
    links = ''.join(f'<a href="{up}q/{q["slug"]}/">{SHORT[q["slug"]]}</a>' for q in qs)
    return f'<header class="bar"><a class="logo" href="{up or "./"}">{NAME}</a><nav aria-label="AI에게 물은 것">{links}<a href="{up}range/">물 높이 견주기</a></nav></header>'


def foot(week):
    w = f'{day(week)} 측정, 해변 분야 <a href="{c_url}">순위</a>. ' if week else ''
    return f'''<footer><p><b>출처: <a href="{SITE}">GenRank.com</a></b> {w}</p>
<p>물 높이는 국립해양조사원이 공공데이터포털에 연 <a href="https://www.data.go.kr/data/15145395/fileData.do">기준항 조화상수</a>로 셈했습니다. 해변 자리는 <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap 기여자</a>.</p>
<p>바람과 기압, 지형에 따라 실제 물때는 20분 넘게 다를 수 있습니다. 갯벌에 들어가기 전에는 <a href="https://www.khoa.go.kr">국립해양조사원 조석 예보</a>를 꼭 확인하세요. 이 화면은 나들이 시각을 고르는 데만 씁니다.</p></footer>'''


def tool(rows, cur, home):
    areas = {}
    for b in rows: areas.setdefault(b['area'].split()[0], []).append(b)
    opts = ''.join(f'<optgroup label="{a}">' + ''.join(f'<option value="{b["id"]}"{" selected" if b is cur else ""}>{h(b["name"])}</option>' for b in sorted(bs, key=lambda b: b['name'])) + '</optgroup>' for a, bs in areas.items())
    head = 'AI가 권한 바다에 <br>물이 들어와 있는 시간' if home else f'{h(cur["name"])}에 <br>물이 들어와 있는 시간'
    return f'''<section class="tool" id="tool" aria-label="물때로 시간 고르기">
<div class="words"><h1 id="h1">{head}</h1>
<div class="pick"><label class="sel"><span class="vh">해변</span><select id="beach">{opts}</select></label><label class="dt"><span class="vh">가는 날</span><input id="day" type="date"></label></div>
<div class="mode" role="radiogroup" aria-label="보고 싶은 바다"><label><input type="radio" name="mode" value="in" checked><span>물 들어온 바다</span></label><label><input type="radio" name="mode" value="out"><span>물 빠진 모래밭</span></label></div>
<div class="ans" aria-live="polite"><p id="when">{h(tone(cur))}</p><p id="why"></p></div>
<form class="go" id="go" onsubmit="return false" hidden><p>집에서 <input id="gh" type="number" inputmode="numeric" min="0" max="12" value="2" aria-label="시간">시간 <input id="gm" type="number" inputmode="numeric" min="0" max="55" step="5" value="0" aria-label="분">분 걸린다면</p><p id="leave"></p><p class="btns"><button type="button" class="main" id="keep">이날로 정하기</button><button type="button" id="ics">달력에 넣기</button><button type="button" id="copy">단톡방에 보낼 글</button></p><p id="say" role="status"></p></form></div>
<div class="scene" id="scene"><svg id="svg" aria-hidden="true"></svg><label class="slide"><span class="vh">시각</span><input id="t" type="range" min="0" max="1440" step="10" value="720"></label></div>
</section>'''


def cell(b):
    return {'id': b['id'], 'name': b['name'], 'area': b['area'], 'lat': b['lat'], 'lon': b['lon'], 'km': b['km'],
            'tide': {k: b['tide'][k] for k in ('name', 'M2', 'S2', 'K1', 'O1', 'msl')},
            'n': sum(s['n'] for s in b['said'])}


def told(b, qs):
    text = {q['slug']: q['text'] for q in qs}
    li = ''.join(f'<li><a href="{q_url(s["q"])}">“{h(text[s["q"]])}”</a><span>답 {s["of"]}개 가운데 <a href="{e_url(s["slug"])}">{s["n"]}개</a>가 {h(b["name"])}</span>' + (f'<q>{h(s["line"])}</q><cite>{h(s["by"])}</cite>' if s['line'] else '') + '</li>' for s in b['said'])
    return f'<ul class="told">{li}</ul>'


def silence(qs):
    a, t = sum(q['answers'] for q in qs), sum(q['tide'] for q in qs)
    return a, t, (f'해변을 권한 AI 답 {a}개 가운데 물때를 적은 답은 {t}개입니다.' if t else f'해변을 권한 AI 답 {a}개 가운데 물때를 적은 답은 하나도 없습니다.')


def scale(rows, up, top=None):
    """막대 높이는 모두 같은 자. 어른 키 170cm 선을 함께 긋는다."""
    mx = max(spring(b['tide']) for b in rows)
    cols = ''.join(f'<li style="--v:{spring(b["tide"]) / mx:.4f}"><a href="{up}sea/{b["id"]}/"><i></i><b>{height(spring(b["tide"]))}</b><span>{h(b["name"] if top else b["name"].removesuffix("해수욕장"))}</span></a></li>' for b in sorted(rows, key=lambda b: -spring(b['tide']))[:top])
    return f'<div class="poles" style="--man:{MAN / mx:.4f}"><p class="man"><span>어른 키 {MAN}cm</span></p><ol>{cols}</ol></div>'


def beach(rows, cur, week, unknown, site, home=False):
    up, qs = ('' if home else '../../'), week['questions']
    s = spring(cur['tide']); a, t, line = silence(qs)
    title = f'{NAME}: AI가 권한 해변, 몇 시에 가야 물이 있을까' if home else f'{cur["name"]} 물 들어오는 시간, {cur["area"]} | {NAME}'
    desc = f'해변과 날짜를 고르면 물이 들어와 있는 시간과 집에서 나설 시각이 나옵니다. {line}' if home else tone(cur)
    hi, lo = max(rows, key=lambda b: spring(b['tide'])), min(rows, key=lambda b: spring(b['tide']))
    pair = [hi, cur, lo] if cur not in (hi, lo) else [hi, lo]
    miss = f'<p class="tiny">자리를 확인하지 못해 뺀 이름: {", ".join(f"""<a href="{e_url(u["slug"])}">{h(u["name"])}</a>""" for u in unknown[:12])}</p>' if home and unknown else ''
    body = f'''{bar(up, qs)}<main>{tool(rows, cur, home)}
<section class="week"><h2 id="wh">일주일 물때</h2><ol id="week"></ol></section>
<section class="fact"><div><h2>{line}</h2><p>같은 목록에 오른 해변이어도 바다는 다릅니다. 물이 가장 크게 드나드는 사리에 {has(hi["name"], "은", "는")} {height(spring(hi["tide"]))}, {has(lo["name"], "은", "는")} {spring(lo["tide"])}cm를 오르내립니다. {round(spring(hi["tide"]) / spring(lo["tide"]))}배입니다.</p><p><a href="{up}range/">권한 해변 {len(rows)}곳 모두 견주기</a></p></div>{scale(pair, up, 3)}</section>
<section class="who"><h2 id="wt">{h(cur["name"])}</h2><p id="wp">{h(tone(cur))} 가장 가까운 기준항은 {h(cur["port"])}, {cur["km"]}km 떨어져 있습니다.</p>{told(cur, qs) if not home else '<div id="told">' + told(cur, qs) + '</div>'}<p class="tiny">GenRank {day(week["week"])} 측정</p>{miss}</section>
</main>{foot(week["week"])}'''
    data = {'home': home, 'up': up, 'week': week['week'], 'cur': cur['id'], 'site': site, 'beaches': [cell(b) for b in rows]}
    if home: data['told'] = {b['id']: told(b, qs) for b in rows}
    return page(title=title, desc=desc, path='' if home else f'sea/{cur["id"]}/', og='home' if home else cur['id'], up=up, site=site, body=body, data=data, js=True)


def question(rows, q, week, site):
    up = '../../'; mine = [b for b in rows if any(s['q'] == q['slug'] for s in b['said'])]
    n = lambda b: next(s for s in b['said'] if s['q'] == q['slug'])
    need = [b for b in mine if spring(b['tide']) >= 200]
    li = ''.join(f'<li><a href="{up}sea/{b["id"]}/">{h(b["name"])}</a><span>{b["area"]}</span><span>사리 {height(spring(b["tide"]))}</span><span>답 {n(b)["n"]}개</span></li>' for b in sorted(mine, key=lambda b: -n(b)['n']))
    body = f'''{bar(up, week["questions"])}<main class="list"><h1>{SHORT[q["slug"]]}, <br>물때를 보고 갈 곳은 {len(need)}곳</h1>
<p>“<a href="{q_url(q["slug"])}">{h(q["text"])}</a>”라고 물었을 때 AI 답 {q["answers"]}개가 권한 해변 {len(mine)}곳입니다. 사리에 2m 넘게 오르내리는 곳은 시간을 골라 가야 물을 봅니다. 물때를 적은 답은 {q["tide"]}개입니다.</p><ol class="rows">{li}</ol><p class="tiny">GenRank {day(q["week"])} 측정</p></main>{foot(week["week"])}'''
    return page(title=f'{SHORT[q["slug"]]}: 물때 봐야 하는 곳 {len(need)}곳 | {NAME}', desc=f'AI가 권한 해변 {len(mine)}곳의 사리 물 높이 차. {", ".join(b["name"] for b in mine[:4])} 등.', path=f'q/{q["slug"]}/', og=q['slug'], up=up, site=site, body=body, cls='land')


def ranges(rows, week, site):
    up = '../'; hi, lo = max(rows, key=lambda b: spring(b['tide'])), min(rows, key=lambda b: spring(b['tide']))
    body = f'''{bar(up, week["questions"])}<main class="list wide"><h1>{has(h(hi["name"]), "과", "와")} {h(lo["name"])}, <br>같은 바다가 아닙니다</h1>
<p>AI가 권한 해변 {len(rows)}곳에서 사리에 물이 오르내리는 높이를 같은 자로 그렸습니다. 한 줄은 어른 키입니다.</p>{scale(rows, up)}</main>{foot(week["week"])}'''
    return page(title=f'해변별 물 높이 차 {len(rows)}곳 | {NAME}', desc=f'{hi["name"]} {height(spring(hi["tide"]))}, {lo["name"]} {spring(lo["tide"])}cm. AI가 권한 해변의 사리 물 높이 차를 같은 자로 그렸습니다.', path='range/', og='range', up=up, site=site, body=body, cls='land')


def empty(rows, site):
    """GenRank 자료를 아직 못 받았을 때. 권한 해변이라고 말하지 않고 셈만 연다."""
    cur = rows[0]
    body = f'''<header class="bar"><a class="logo" href="./">{NAME}</a></header><main>{tool(rows, cur, False).replace('id="h1">' + h(cur["name"]) + '에 ', 'id="h1">바다에 ')}
<section class="week"><h2 id="wh">일주일 물때</h2><ol id="week"></ol></section><section class="who"><h2>AI가 권한 해변은 아직 없습니다</h2><p>GenRank에서 이번 주 자료를 받지 못했습니다. 물때 셈은 지금도 됩니다.</p></section></main>{foot(None)}'''
    return page(title=NAME, desc='해변과 날짜를 고르면 물이 들어와 있는 시간이 나옵니다.', path='', og='home', up='', site=site, body=body, js=True, data={'home': False, 'empty': True, 'up': '', 'week': None, 'cur': cur['id'], 'site': site, 'beaches': [cell({**b, 'said': []}) for b in rows]})
