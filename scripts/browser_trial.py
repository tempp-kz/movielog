"""Browser test of an isolated build. No publication and no analytics requests."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from urllib.parse import urlsplit,unquote
import json,mimetypes
root=Path('_site').resolve()
prefix='http://127.0.0.1/movielog/'
def sample():
    rows={}
    for part in (root/'assets').glob('people-??-*.js'):
        for k,(name,html) in json.loads(part.read_text()[len('window.peoplePart='):-1]).items():
            role,code=k.split('-')
            rows.setdefault(code,{})[role]=(name,html.count('data-index-entry='))
    return max(((c,r) for c,r in rows.items() if len(r)==2 and r['cast'][1]!=r['directors'][1]),key=lambda x:sum(n for name,n in x[1].values()))
def run():
    code,roles=sample()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=__import__('shutil').which('google-chrome'))
        for width in (1280,390):
            page=browser.new_page(viewport={'width':width,'height':840})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            def serve(route):
                url=route.request.url
                if not url.startswith(prefix): return route.abort()
                path=(root/unquote(urlsplit(url).path[len('/movielog/'):])).resolve()
                if not path.is_relative_to(root) or not path.is_file(): return route.fulfill(status=404,body='missing')
                route.fulfill(path=path,content_type=mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
            page.route('**/*',serve)
            for role,(name,num) in roles.items():
                url=prefix+'people/view/index.html?role='+role+'&id='+code
                page.goto(url)
                expect(page.locator('#people h1')).to_have_text(name)
                expect(page.locator('#people .eyebrow a')).to_have_text('監督別' if role=='directors' else '出演者別')
                links=page.locator('#people .list-title')
                expect(links).to_have_count(num)
                before=set(links.evaluate_all('a=>a.map(x=>x.href)'))
                for mode in ('year','genre','name'):
                    page.locator('#people select').select_option(mode)
                    assert set(links.evaluate_all('a=>a.map(x=>x.href)'))==before
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                links.first.click()
                assert page.url in before
                page.go_back()
                expect(page.locator('#people h1')).to_have_text(name)
            assert not errors,errors
            page.route('**/assets/people-'+code[:2]+'-*.js',lambda r:r.abort())
            page.goto(url)
            expect(page.locator('#people')).to_contain_text('表示できません')
            page.unroute('**/assets/people-'+code[:2]+'-*.js')
            page.reload()
            expect(page.locator('#people h1')).to_have_text(name)
            print('PASS',width,name,roles)
            page.close()
        browser.close()
if __name__=='__main__':run()
