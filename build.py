"""data/weeks 의 가장 새 주로 dist/ 를 만든다.  SITE_URL=https://…/ python build.py [--no-og]"""
import json, os, pathlib, shutil, sys
from bada import join, pages

ROOT = pathlib.Path(__file__).parent


def build(weeks=None, out=None, site=None, og=True):
    weeks, out = pathlib.Path(weeks or ROOT / 'data' / 'weeks'), pathlib.Path(out or ROOT / 'dist')
    site = (site or os.environ.get('SITE_URL') or 'http://localhost:8045/').rstrip('/') + '/'
    files = sorted(weeks.glob('????-??-??.json')) if weeks.is_dir() else []
    shutil.rmtree(out, ignore_errors=True); (out / 'og').mkdir(parents=True)
    made, art = {}, []
    if files:
        week = json.loads(files[-1].read_text('utf8')); rows, unknown = join.attach(week)
    else: week, rows, unknown = None, [], []
    if rows:
        first = next((b for b in rows if join.spring(b['tide']) >= 200), rows[0])   # 첫 화면은 물때가 뚜렷한 곳 가운데 가장 많이 권한 해변
        made[''] = pages.beach(rows, first, week, unknown, site, home=True)
        a, t, line = pages.silence(week['questions'])
        art.append(('home', 'AI가 권한 바다, \n몇 시에 가야 물이 있을까', join.spring(first['tide'])))
        for b in rows:
            made[f'sea/{b["id"]}/'] = pages.beach(rows, b, week, [], site); art.append((b['id'], f'{b["name"]}\n물 들어오는 시간', join.spring(b['tide'])))
        for q in week['questions']:
            made[f'q/{q["slug"]}/'] = pages.question(rows, q, week, site); art.append((q['slug'], f'{pages.SHORT[q["slug"]]}, \n물때 봐야 하는 곳', 560))
        made['range/'] = pages.ranges(rows, week, site); art.append(('range', '같은 목록, \n다른 바다', 751))
    else:
        ports = {p['name']: p for p in join.load('stations.json')}
        made[''] = pages.empty([{**b, 'tide': ports[b['port']]} for b in join.load('beaches.json')], site); art.append(('home', '바다가 있는 시간', 600))
    for path, html in made.items():
        d = out / path; d.mkdir(parents=True, exist_ok=True); (d / 'index.html').write_text(html, 'utf8')
    for f in [*(ROOT / 'web').iterdir(), *(ROOT / 'fonts').glob('*.woff2')]: shutil.copy(f, out)
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {site}sitemap.xml\n', 'utf8')
    last = f'<lastmod>{week["week"]}</lastmod>' if week else ''
    (out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{site}{p}</loc>{last}</url>' for p in made) + '</urlset>', 'utf8')
    (out / '404.html').write_text(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>없는 쪽 | {pages.NAME}</title><link rel="stylesheet" href="{site}sea.css"><body class="land"><main class="list"><h1>여기에는 바다가 없습니다</h1><p>이번 주 답에서 빠진 해변일 수 있습니다. <a href="{site}">다른 해변 고르기</a></p></main></body></html>', 'utf8')
    if og:
        from bada import card
        card.draw(art, out / 'og')
    print(f'{week["week"] + " 주" if week else "받은 자료 없음"}: 쪽 {len(made)}개, 해변 {len(rows)}곳' + (f', 자리 모르는 이름 {len(unknown)}개: ' + ', '.join(u['name'] for u in unknown[:40]) if unknown else ''))
    return made


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); build(og='--no-og' not in sys.argv)
