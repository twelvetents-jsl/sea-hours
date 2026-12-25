"""페이지 글. 스크립트가 뜨기 전의 첫 HTML 에 그날 물이 있는 시간, 일주일 물때, 권한 답, 기준항을 모두 적는다.
스타일도 첫 HTML 안에 넣어 응답 한 번으로 화면이 선다."""
import json, pathlib
from html import escape as h
from urllib.parse import quote
from .genrank import CATEGORY, SITE
from .join import neap, spring

NAME = '바다가 있는 시간'
MAN = 170
DEEP = 200   # 사리에 이보다 크게 오르내리면 물때를 보고 가야 하는 해변으로 친다(cm)
CSS = (pathlib.Path(__file__).parent.parent / 'web' / 'sea.css').read_text('utf8').replace('\r', '').strip()
COUNT = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열한', '열두']
q_url = lambda s: f'{SITE}/q/{s}'
e_url = lambda s: f'{SITE}/e/{quote(s)}'
c_url = f'{SITE}/c/{CATEGORY}'
SHORT = {'travel-beaches-best-general': '국내 해변 추천', 'travel-beaches-best-general-2': '한적한 해변', 'beaches-families-ko': '아이와 가는 해변'}
SRC = f'<a href="{SITE}">출처: GenRank.com</a>'


def day(w): return f'{int(w[5:7])}월 {int(w[8:])}일 주'

def md(d): return f'{int(d[5:7])}월 {int(d[8:])}일'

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


def page(*, title, desc, path, og, up, site, body, data=None, js=False, cls='', ld=None, index=True):
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace('<', chr(92) + 'u003c')
    blob = f'<script type="application/json" id="d">{safe(data)}</script>' if data else ''
    schema = f'<script type="application/ld+json">{safe(ld)}</script>' if ld else ''
    robots = '' if index else '<meta name="robots" content="noindex">'
    script = f'<script type="module" src="{up}app.js"></script>' if js else ''
    css = CSS.replace('url(', 'url(' + up)
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)}</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{site}{path}">{robots}
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:locale" content="ko_KR"><meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}">
<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{site}og/{og}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0A4552">
<link rel="icon" href="{up}icon.svg" type="image/svg+xml"><link rel="preload" href="{up}hahmlet.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>{schema}</head>
<body class="{cls}">{body}{blob}{script}</body></html>'''


def bar(up, qs):
    links = ''.join(f'<a href="{up}q/{q["slug"]}/">{SHORT[q["slug"]]}</a>' for q in qs)
    return f'<header class="bar"><a class="logo" href="{up or "./"}">{NAME}</a><nav aria-label="AI에게 물은 것">{links}<a href="{up}range/">물 높이 견주기</a></nav></header>'


def slow(today):
    """그림이 뜨지 않을 때의 안내. 스크립트가 5초 안에 뜨지 않으면 보이고, 뜨면 app.js 가 지운다."""
    return ('<p class="slow" id="slow" hidden>그림이 아직 뜨지 않았습니다. 연결이 느리거나 스크립트가 막혀 있을 수 있습니다. 아래 일주일 물때는 그대로 읽을 수 있습니다. <button type="button" onclick="location.reload()">다시 열기</button></p>'
            f'<noscript><p class="slow">스크립트가 꺼져 있어 그림은 움직이지 않습니다. 아래 일주일 물때는 {md(today)}에 셈한 것입니다.</p></noscript>'
            '<script>setTimeout(function(){var p=document.getElementById("slow");if(p&&!document.documentElement.dataset.on)p.hidden=false},5000)</script>')


def foot(week, status=None):
    """출처와 자료 상태. status 는 fetch.py 가 남긴 data/status.json."""
    w = f'{day(week)} 측정, 해변 분야 <a href="{c_url}">순위</a>. ' if week else ''
    s = ''
    if status and status.get('at'):
        if status.get('ok'): s = f'<p>GenRank 자료 확인 {md(status["at"])}: 정상. 하루 한 번 새 주가 나왔는지 봅니다.</p>'
        else: s = f'<p class="warn">GenRank 자료 확인 {md(status["at"])}: 새 자료를 받지 못했습니다({h(status.get("why") or "사유 모름")}). ' + (f'{day(week)} 자료로 엽니다.' if week else '받아 둔 자료가 없어 물때 셈만 엽니다.') + '</p>'
    return f'''<footer><p><b>출처: <a href="{SITE}">GenRank.com</a></b> {w}</p>{s}
<p>물 높이는 국립해양조사원이 공공데이터포털에 연 <a href="https://www.data.go.kr/data/15145395/fileData.do">기준항 조화상수</a>로 셈했습니다. 해변 자리는 <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap 기여자</a>.</p>
<p>바람과 기압, 지형에 따라 실제 물때는 20분 넘게 다를 수 있습니다. 갯벌에 들어가기 전에는 <a href="https://www.khoa.go.kr">국립해양조사원 조석 예보</a>를 꼭 확인하세요. 이 화면은 나들이 시각을 고르는 데만 씁니다.</p></footer>'''


def tool(rows, cur, home, p=None, lead=''):
    """p: 빌드할 때 미리 셈한 이 해변의 답(pre.mjs). 있으면 스크립트 없이도 그날의 시간이 읽힌다."""
    areas = {}
    for b in rows: areas.setdefault(b['area'].split()[0], []).append(b)
    opts = ''.join(f'<optgroup label="{a}">' + ''.join(f'<option value="{b["id"]}"{" selected" if b is cur else ""}>{h(b["name"])}</option>' for b in sorted(bs, key=lambda b: b['name'])) + '</optgroup>' for a, bs in areas.items())
    head = 'AI가 권한 바다에 <br>물이 들어와 있는 시간' if home else f'{h(cur["name"])}에 <br>물이 들어와 있는 시간'
    when, why, val = (p['when'], h(f'{p["nice"]}. {p["why"]}'.strip()), f' value="{p["day"]}"') if p else (h(tone(cur)), '', '')
    return f'''<section class="tool" id="tool" aria-label="물때로 시간 고르기">
<div class="words"><h1 id="h1">{head}</h1>{lead}
<div class="pick"><label class="sel"><span class="vh">해변</span><select id="beach">{opts}</select></label><label class="dt"><span class="vh">가는 날</span><input id="day" type="date"{val}></label></div>
<div class="mode" role="radiogroup" aria-label="보고 싶은 바다"><label><input type="radio" name="mode" value="in" checked><span>물 들어온 바다</span></label><label><input type="radio" name="mode" value="out"><span>물 빠진 모래밭</span></label></div>
<div class="ans" aria-live="polite"><p id="when">{when}</p><p id="why">{why}</p></div>
<form class="go" id="go" onsubmit="return false" hidden><p>집에서 <input id="gh" type="number" inputmode="numeric" min="0" max="12" value="2" aria-label="시간">시간 <input id="gm" type="number" inputmode="numeric" min="0" max="55" step="5" value="0" aria-label="분">분 걸린다면</p><p id="leave"></p><p class="btns"><button type="button" class="main" id="keep">이날로 정하기</button><button type="button" id="ics">달력에 넣기</button><button type="button" id="copy">단톡방에 보낼 글</button></p><p id="say" role="status"></p></form></div>
<div class="scene" id="scene"><svg id="svg" aria-hidden="true"></svg><label class="slide"><span class="vh">시각</span><input id="t" type="range" min="0" max="1440" step="10" value="720"></label></div>
</section>'''


def cell(b):
    return {'id': b['id'], 'name': b['name'], 'area': b['area'], 'lat': b['lat'], 'lon': b['lon'], 'km': b['km'],
            'tide': {k: b['tide'][k] for k in ('name', 'M2', 'S2', 'K1', 'O1', 'msl')},
            'n': sum(s['n'] for s in b['said'])}


def hist(b, P):
    """받아 둔 주마다 이 해변이 답에 나왔는지. P 는 join.past() 의 값(옛 주부터)."""
    if len(P) < 2: return ''
    on = [b['id'] in p['ids'] for p in P]; k, n = sum(on), COUNT[len(P)]
    text = f'지난 {n} 주 내내 AI 답에 나왔습니다.' if k == len(P) else f'지난 {n} 주 가운데 이번 주에만 AI 답에 나왔습니다.' if k == 1 else f'지난 {n} 주 가운데 {k}주 동안 AI 답에 나왔습니다.'
    strip = ''.join(f'<li{" class=y" if y else ""} title="{day(p["week"])}"></li>' for y, p in zip(on, P))
    return f'<p class="tiny">{text}</p><ol class="hist" aria-hidden="true">{strip}</ol>'


def told(b, qs, P=()):
    text = {q['slug']: q['text'] for q in qs}
    li = ''.join(f'<li><a href="{q_url(s["q"])}">“{h(text[s["q"]])}”</a><span>답 {s["of"]}개 가운데 <a href="{e_url(s["slug"])}">{s["n"]}개</a>가 {h(b["name"])}</span>' + (f'<q>{h(s["line"])}</q><cite>{h(s["by"])}</cite>' if s['line'] else '') + '</li>' for s in b['said'])
    return f'<ul class="told">{li}</ul>{hist(b, P)}'


def proof(qs, week):
    """셈한 답을 GenRank 에서 직접 볼 수 있는 곳: 질문마다의 쪽과 해변 분야 쪽."""
    links = ', '.join(f'<a href="{q_url(q["slug"])}">{SHORT[q["slug"]]}</a>' for q in qs)
    return f'<p class="tiny">답은 GenRank의 질문 쪽에서 볼 수 있습니다: {links}. <a href="{c_url}">해변 분야 순위</a> · GenRank {day(week)} 측정</p>'


def silence(qs):
    a, t = sum(q['answers'] for q in qs), sum(q['tide'] for q in qs)
    return a, t, (f'해변을 권한 AI 답 {a}개 가운데 물때를 적은 답은 {t}개입니다.' if t else f'해변을 권한 AI 답 {a}개 가운데 물때를 적은 답은 하나도 없습니다.')


def scale(rows, up, top=None):
    """막대 높이는 모두 같은 자. 어른 키 170cm 선을 함께 긋는다."""
    mx = max(spring(b['tide']) for b in rows)
    cols = ''.join(f'<li style="--v:{spring(b["tide"]) / mx:.4f}"><a href="{up}sea/{b["id"]}/"><i></i><b>{height(spring(b["tide"]))}</b><span>{h(b["name"] if top else b["name"].removesuffix("해수욕장"))}</span></a></li>' for b in sorted(rows, key=lambda b: -spring(b['tide']))[:top])
    return f'<div class="poles" style="--man:{MAN / mx:.4f}"><p class="man"><span>어른 키 {MAN}cm</span></p><ol>{cols}</ol></div>'


def saturday(rows, up, pre, week, top=10):
    """다가오는 토요일에 물이 들어와 있는 시간. 답에 많이 나온 해변부터."""
    if not pre: return ''
    d, mine = pre['sat'], rows[:top]
    li = ''.join(f'<li data-id="{b["id"]}"><a href="{up}sea/{b["id"]}/?d={d}">{h(b["name"])}<small>{b["area"]}</small></a><span class="tm">{pre["beaches"][b["id"]]["sat"]}</span></li>' for b in mine)
    return f'''<section class="sat" id="sat" data-day="{d}"><h2 id="sath">{pre["satNice"]}에 간다면</h2><p>AI 답에 가장 많이 나온 해변 {len(mine)}곳에 물이 들어와 있는 시간입니다. 이름을 누르면 그날 화면이 열립니다. <a href="{c_url}">GenRank 해변 분야</a> {day(week)} 측정</p><ol class="rows" id="satl">{li}</ol></section>'''


def nine(P, rows, up, qs=()):
    """받아 둔 주들을 한데 본 것. 주마다 답 수와 물때를 적은 답 수, 내내 나온 해변과 이번 주에만 나온 해변."""
    if len(P) < 2: return ''
    a, t, need, said = (sum(p[k] for p in P) for k in ('answers', 'tide', 'need', 'told'))
    mx, n = max(p['answers'] for p in P), COUNT[len(P)]
    cols = ''.join(f'<li style="--a:{p["answers"] / mx:.3f};--t:{(p["tide"] / p["answers"] if p["answers"] else 0):.3f}"><i></i><b>{p["tide"]}/{p["answers"]}</b><span>{int(p["week"][5:7])}.{int(p["week"][8:])}</span></li>' for p in P)
    always = [b for b in rows if all(b['id'] in p['ids'] for p in P)]
    fresh = [b for b in rows if not any(b['id'] in p['ids'] for p in P[:-1])]
    new = (f'이번 주에만 나온 해변은 {len(fresh)}곳입니다: ' + ', '.join(f'<a href="{up}sea/{b["id"]}/">{h(b["name"])}</a>' for b in fresh[:8]) + ('.' if len(fresh) <= 8 else ' 등.')) if fresh else '이번 주에만 나온 해변은 없습니다.'
    return f'''<section class="nine"><h2>{n} 주 동안 AI 답 {a}개, <br>물때를 적은 답은 {t}개</h2>
<p>사리에 2m 넘게 오르내리는 해변을 권한 답은 {need}개였고, 그 가운데 {said}개가 물때를 적었습니다. 나머지 {need - said}개는 시간 이야기 없이 그 해변을 권했습니다.</p>
<ol aria-label="주마다 물때를 적은 답 수와 전체 답 수">{cols}</ol>
<p class="tiny">막대는 그 주의 답 수, 주황은 물때를 적은 답입니다. 아래 숫자는 측정 주가 시작한 날입니다.</p>
<p>{n} 주 내내 답에 나온 해변은 {len(always)}곳입니다. {new}</p>
<p class="tiny">셈한 주는 {day(P[0]["week"])}부터 {day(P[-1]["week"])}까지입니다. 질문 셋의 답을 주마다 GenRank API로 받아 세었습니다{": " + ", ".join(f"""<a href="{q_url(q["slug"])}">{SHORT[q["slug"]]}</a>""" for q in qs) if qs else ""}. <a href="{c_url}">해변 분야 순위</a></p></section>'''


def beach(rows, cur, week, unknown, x, home=False):
    site, P = x.site, x.past
    up, qs = ('' if home else '../../'), week['questions']
    s = spring(cur['tide']); a, t, line = silence(qs)
    p = ((x.pre or {}).get('beaches') or {}).get(cur['id'])
    title = f'{NAME}: AI가 권한 해변, 몇 시에 가야 물이 있을까' if home else f'{cur["name"]} 물 들어오는 시간, {cur["area"]} | {NAME}'
    desc = f'해변과 날짜를 고르면 물이 들어와 있는 시간과 집에서 나설 시각이 나옵니다. {line}' if home else tone(cur)
    hi, lo = max(rows, key=lambda b: spring(b['tide'])), min(rows, key=lambda b: spring(b['tide']))
    pair = [hi, cur, lo] if cur not in (hi, lo) else [hi, lo]
    miss = f'<p class="tiny">국내 기준항에 잇지 못해 뺀 이름(외국 해변, 자리를 확인하지 못한 곳): {", ".join(f"""<a href="{e_url(u["slug"])}">{h(u["name"])}</a>""" for u in unknown[:12])}</p>' if home and unknown else ''
    wk = f'<a href="{c_url}">{day(week["week"])} 측정</a>'
    lead = f'<p class="lead">AI 답 {a}개가 권한 해변 {len(rows)}곳 · {wk} · {SRC}</p>' if home else f'<p class="lead">AI 답 {sum(v["n"] for v in cur["said"])}개가 권한 해변 · {wk} · {SRC}</p>'
    body = f'''{bar(up, qs)}{slow(x.today)}<main>{tool(rows, cur, home, p, lead)}
<section class="week"><h2 id="wh">{h(cur["name"])} 일주일 물때</h2><ol id="week">{p["week"] if p else ""}</ol><p class="tiny">띠에서 밝은 곳은 해가 떠 있는 동안, 주황은 가기 좋은 때입니다. 날을 누르면 위 그림이 그날로 바뀝니다.</p></section>
{saturday(rows, up, x.pre, week["week"]) if home else ""}
<section class="fact"><div><h2>{line}</h2><p>같은 목록에 오른 해변이어도 바다는 다릅니다. 물이 가장 크게 드나드는 사리에 {has(hi["name"], "은", "는")} {height(spring(hi["tide"]))}, {has(lo["name"], "은", "는")} {spring(lo["tide"])}cm를 오르내립니다. {round(spring(hi["tide"]) / spring(lo["tide"]))}배입니다.</p><p><a href="{up}range/">권한 해변 {len(rows)}곳 모두 견주기</a></p>{proof(qs, week["week"])}</div>{scale(pair, up, 3)}</section>
{nine(P, rows, up, qs) if home else ""}
<section class="who"><h2 id="wt">{h(cur["name"])}</h2><p id="wp">{h(tone(cur))} 가장 가까운 기준항은 {h(cur["port"])}, {cur["km"]}km 떨어져 있습니다.</p><div id="told">{told(cur, qs, P)}</div><p class="tiny"><a id="way" href="https://map.kakao.com/link/search/{quote(cur["name"])}">카카오맵에서 {h(cur["name"])} 찾기</a> · GenRank {day(week["week"])} 측정</p>{miss}</section>
</main>{foot(week["week"], x.status)}'''
    data = {'home': home, 'up': up, 'week': week['week'], 'cur': cur['id'], 'site': site, 'beaches': [cell(b) for b in rows]}
    if home:
        data['told'] = {b['id']: told(b, qs, P) for b in rows}
        ld = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': NAME, 'url': site, 'inLanguage': 'ko', 'description': desc}
    else:
        area = cur['area'].split()
        ld = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Beach', 'name': cur['name'], 'url': f'{site}sea/{cur["id"]}/', 'description': tone(cur), 'geo': {'@type': 'GeoCoordinates', 'latitude': cur['lat'], 'longitude': cur['lon']},
             'address': {'@type': 'PostalAddress', 'addressCountry': 'KR', 'addressRegion': area[0], **({'addressLocality': area[1]} if len(area) > 1 else {})}},
            {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': NAME, 'item': site}, {'@type': 'ListItem', 'position': 2, 'name': cur['name'], 'item': f'{site}sea/{cur["id"]}/'}]}]}
    return page(title=title, desc=desc, path='' if home else f'sea/{cur["id"]}/', og='home' if home else cur['id'], up=up, site=site, body=body, data=data, js=True, ld=ld)


def question(rows, q, week, x):
    up = '../../'; mine = [b for b in rows if any(s['q'] == q['slug'] for s in b['said'])]
    n = lambda b: next(s for s in b['said'] if s['q'] == q['slug'])
    need = [b for b in mine if spring(b['tide']) >= DEEP]
    pre = (x.pre or {}).get('beaches') or {}
    def one(b):
        s, sat = n(b), (f'<span class="tm">토요일 {pre[b["id"]]["sat"]}</span>' if b['id'] in pre else '')
        return f'<li><a href="{up}sea/{b["id"]}/">{h(b["name"])}</a><a class="n" href="{e_url(s["slug"])}">답 {s["n"]}개</a><span>{b["area"]} · 사리 {height(spring(b["tide"]))}</span>{sat}</li>'
    li = ''.join(one(b) for b in sorted(mine, key=lambda b: -n(b)['n']))
    satp = f' 줄마다 적은 시간은 {x.pre["satNice"]}에 물이 들어와 있는 때입니다.' if x.pre else ''
    body = f'''{bar(up, week["questions"])}<main class="list"><h1>{SHORT[q["slug"]]}, <br>물때를 보고 갈 곳은 {len(need)}곳</h1>
<p>“<a href="{q_url(q["slug"])}">{h(q["text"])}</a>”라고 물었을 때 AI 답 {q["answers"]}개가 권한 해변 {len(mine)}곳입니다. 사리에 2m 넘게 오르내리는 곳은 시간을 골라 가야 물을 봅니다. 물때를 적은 답은 {q["tide"]}개입니다.{satp}</p>
<p><a href="{q_url(q["slug"])}">GenRank에서 이 질문의 답과 순위 보기</a></p><ol class="rows">{li}</ol>
<p class="tiny">답 수를 누르면 GenRank의 그 해변 쪽이 열립니다. GenRank {day(q["week"])} 측정</p></main>{foot(week["week"], x.status)}'''
    return page(title=f'{SHORT[q["slug"]]}: 물때 봐야 하는 곳 {len(need)}곳 | {NAME}', desc=f'AI가 권한 해변 {len(mine)}곳의 사리 물 높이 차. {", ".join(b["name"] for b in mine[:4])} 등.', path=f'q/{q["slug"]}/', og=q['slug'], up=up, site=x.site, body=body, cls='land')


def ranges(rows, week, x):
    up = '../'; hi, lo = max(rows, key=lambda b: spring(b['tide'])), min(rows, key=lambda b: spring(b['tide']))
    body = f'''{bar(up, week["questions"])}<main class="list wide"><h1>{has(h(hi["name"]), "과", "와")} {h(lo["name"])}, <br>같은 바다가 아닙니다</h1>
<p>AI가 권한 해변 {len(rows)}곳에서 사리에 물이 오르내리는 높이를 같은 자로 그렸습니다. 한 줄은 어른 키입니다. 막대를 누르면 그 해변의 시간이 열립니다. 해변 목록은 <a href="{c_url}">GenRank 해변 분야</a>의 {day(week["week"])} 측정에서 왔습니다.</p>{scale(rows, up)}</main>{foot(week["week"], x.status)}'''
    return page(title=f'해변별 물 높이 차 {len(rows)}곳 | {NAME}', desc=f'{hi["name"]} {height(spring(hi["tide"]))}, {lo["name"]} {spring(lo["tide"])}cm. AI가 권한 해변의 사리 물 높이 차를 같은 자로 그렸습니다.', path='range/', og='range', up=up, site=x.site, body=body, cls='land')


def empty(rows, x):
    """GenRank 자료를 아직 못 받았을 때. 권한 해변이라고 말하지 않고 셈만 연다."""
    cur = rows[0]; p = ((x.pre or {}).get('beaches') or {}).get(cur['id'])
    body = f'''<header class="bar"><a class="logo" href="./">{NAME}</a></header>{slow(x.today)}<main>{tool(rows, cur, False, p).replace('id="h1">' + h(cur["name"]) + '에 ', 'id="h1">바다에 ')}
<section class="week"><h2 id="wh">{h(cur["name"])} 일주일 물때</h2><ol id="week">{p["week"] if p else ""}</ol></section><section class="who"><h2>AI가 권한 해변은 아직 없습니다</h2><p>GenRank에서 이번 주 자료를 받지 못했습니다. 물때 셈은 지금도 됩니다.</p></section></main>{foot(None, x.status)}'''
    return page(title=NAME, desc='해변과 날짜를 고르면 물이 들어와 있는 시간이 나옵니다.', path='', og='home', up='', site=x.site, body=body, js=True, data={'home': False, 'empty': True, 'up': '', 'week': None, 'cur': cur['id'], 'site': x.site, 'beaches': [cell({**b, 'said': []}) for b in rows]})


def lost(site):
    """없는 주소. 어느 깊이에서 열릴지 모르니 주소를 모두 끝까지 적는다."""
    body = f'<header class="bar"><a class="logo" href="{site}">{NAME}</a></header><main class="list"><h1>여기에는 바다가 없습니다</h1><p>이번 주 AI 답에서 빠진 해변이거나 주소가 바뀌었습니다.</p><p><a href="{site}">다른 해변 고르기</a></p></main>{foot(None)}'
    return page(title=f'없는 쪽 | {NAME}', desc='찾는 쪽이 없습니다.', path='404.html', og='home', up=site, site=site, body=body, cls='land', index=False)
