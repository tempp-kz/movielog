"""Cross-check people against structured Markdown fields, without rebuilding the old site."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import json,re
from lxml import html

def check(ok,msg):
    if not ok: raise ValueError('people: '+msg)

def digest(b):
    return sha256(b).hexdigest()[:20]

def verify(articles,out):
    expected=defaultdict(set)
    docs={}
    roles={'directors':'監督','cast':'出演者'}
    for a in articles:
        docs[a.route]=[]
        for f in a.films:
            for role in roles:
                names=f.data[role]
                for name in names:
                    expected[role,name].add(a.route)
                if role=='cast' and len(names)>3:
                    names=names[:3]+names
                if names: docs[a.route].append((roles[role],[(role,n) for n in names]))
    page=out/'people/view/index.html'
    tree=html.fromstring(page.read_text(encoding='utf8'))
    manifest=json.loads(tree.get_element_by_id('people').get('data-parts'))
    for prefix in ('site-','people-view-'):
        src,=tree.xpath('//script[starts-with(@src,"../../assets/'+prefix+'")]/@src')
        data=(page.parent/src).read_bytes()
        check(src=='../../assets/'+prefix+digest(data)+'.js','script version')
    found=set()
    for shard,path in manifest.items():
        check(re.fullmatch('[0-9a-f]{2}',shard) and re.fullmatch('people-'+shard+'-[0-9a-f]{20}.js',path),'shard path')
        raw=(out/'assets'/path).read_bytes()
        check(path.endswith('-'+digest(raw)+'.js') and raw.startswith(b'window.peoplePart=') and raw.endswith(b';'),'shard version')
        for key,(name,fragment) in json.loads(raw[len(b'window.peoplePart='):-1]).items():
            role,code=key.split('-')
            pair=role,name
            check(code==digest(name.encode()) and code[:2]==shard and pair in expected and pair not in found,'key')
            found.add(pair)
            view=html.fragment_fromstring(fragment,create_parent=True)
            urls=[a.get('href') for a in view.xpath('.//a')]
            targets=expected[pair]
            check(Counter(urls)==Counter('../../'+x for x in targets),'article membership')
            check(view.findtext('.//p[@class="index-summary"]').startswith(f'{len(targets):,}件（'),'count')
    check(found==set(expected),'missing person')
    for role in roles:
        tree=html.fromstring((out/role/'index.html').read_text(encoding='utf8'))
        links=tree.xpath('//ul[@class="term-list"]/li/a')
        check([a.text for a in links]==sorted(n for r,n in expected if r==role),'directory names')
        for a in links:
            check(a.get('href')=='../people/view/index.html?role='+role+'&id='+digest(a.text.encode()),'directory URL')
            check(a.findtext('span')==f'{len(expected[role,a.text]):,}件','directory count')
    return docs

def check_article(tree,wanted):
    actual=[]
    for dt in tree.xpath('//dl[@class="film-metadata"]/dt'):
        if dt.text not in ('監督','出演者'): continue
        actual.append((dt.text,[(a.get('href'),a.text) for a in dt.getnext().xpath('.//a')]))
    check(actual==[(label,[('../../people/view/index.html?role='+r+'&id='+digest(n.encode()),n) for r,n in rows]) for label,rows in wanted],'article role or link')
