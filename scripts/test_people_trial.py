"""Run only against the isolated trial build. Mutations stay in memory."""
from pathlib import Path
from lxml import html
from unittest.mock import patch
from check import load
import verify_people as v
from hashlib import sha256
import json
repo=Path.cwd()
out=repo/'_site'
articles=load(repo).load_articles(repo)
docs=v.verify(articles,out)
def reject(label,fn):
    try: fn()
    except (ValueError,FileNotFoundError,KeyError) as e:
        print('BLOCKED',label,type(e).__name__)
        return
    raise RuntimeError(label)
route=next(k for k,t in docs.items() if len(t)>=2 and t[0][0]=='監督' and t[1][0]=='出演者')
tree=html.fromstring((out/route).read_text())
node=tree.xpath('//dt[text()="監督"]/following-sibling::dd[1]/a')[0]
url=node.get('href')
for label,bad in [('role',url.replace('directors','cast')),('wrong person',url[:-20]+'f'*20),('malformed',url+'&id=0')]:
    node.set('href',bad)
    reject(label,lambda:v.check_article(tree,docs[route]))
node.set('href',url)
node.getparent().remove(node)
reject('missing link',lambda:v.check_article(tree,docs[route]))
page=out/'people/view/index.html'
doc=html.fromstring(page.read_text())
manifest=json.loads(doc.get_element_by_id('people').get('data-parts'))
key=next(iter(manifest))
part=out/'assets'/manifest[key]
read=Path.read_bytes
text=Path.read_text
def trial(sub):
    with patch.object(Path,'read_bytes',lambda p:sub[p] if p in sub else read(p)),patch.object(Path,'read_text',lambda p,**kw:sub[p].decode() if p in sub else text(p,**kw)):
        v.verify(articles,out)
reject('old data file',lambda:trial({part:b'old'}))
site=page.parent/"../../assets"/next((out/'assets').glob('site-*.js')).name
reject('old site script',lambda:trial({site:b'old'}))
items=json.loads(read(part)[len(b'window.peoplePart='):-1])
k=next(iter(items))
for label in ('dropped person','wrong work','wrong count'):
    obj=items.copy()
    name,frag=obj.pop(k)
    if label=='wrong work': obj[k]=[name,frag.replace('articles/','wrong/')]
    if label=='wrong count': obj[k]=[name,frag.replace('index-summary">','index-summary">9999')]
    raw=b'window.peoplePart='+json.dumps(obj).encode()+b';'
    new=part.with_name('people-'+key+'-'+v.digest(raw)+'.js')
    reject(label,lambda:trial({new:raw,page:read(page).replace(part.name.encode(),new.name.encode())}))
