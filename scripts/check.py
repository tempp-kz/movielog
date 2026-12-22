"""Validate generated Pages output before uploading the same directory."""
from pathlib import Path
import hashlib,json,importlib.util,sys,subprocess
def require(test,reason):
 if not test:raise ValueError(reason)
def verify_inputs(repo,changed,parent):
    paths={x.decode() for x in changed.split(b'\0') if x}
    require(paths,'empty commit')
    if all(x.startswith(('scripts/','web/','tests/','.github/workflows/')) or x=='requirements.txt' for x in paths):
        return {'outcomes':[],'mode':'site-only'}
    logs=[x for x in paths if x.startswith('migration/metadata-trial-next30-') and x.endswith('.json')]
    require(len(logs)==1,'one batch required')
    record=json.loads((repo/logs[0]).read_bytes())
    require(record['base_commit']==parent and 'migration/metadata-trial-'+record['dataset_id'].removeprefix('movielog-')+'.json'==logs[0],'record mismatch')
    rows=record['outcomes']
    files={row['file'] for row in rows}
    require(len(files)==len(rows)==record['confirmed_count']==record['target_count']==30,'not regular 30')
    assets={row['file'] for row in record.get('image_assets',[])}
    require(paths<=files|assets|{logs[0],'migration/metadata-sources.json'},'unexpected change')
    for asset in record.get('image_assets',[]):
        f=asset['file']
        require(f.startswith('assets/review-images/') and '..' not in Path(f).parts and hashlib.sha256((repo/f).read_bytes()).hexdigest()==asset['sha256'],'image mismatch')
    for row in rows:
        f=row['file']
        require(f.startswith('content/reviews/') and f.endswith('.md') and '..' not in Path(f).parts,'invalid article')
        require(row['human_confirmed'] and row['all_unapproved_bytes_unchanged'],'approval missing')
        before=subprocess.check_output(['git','-C',str(repo),'show',parent+':'+f])
        for data,when in [(before,'before'),((repo/f).read_bytes(),'after')]:
            lf=data.replace(b'\r\n',b'\n')
            require(row['article_sha256_'+when] in {hashlib.sha256(x).hexdigest() for x in [data,lf,lf.replace(b'\n',b'\r\n')]},'article mismatch '+when)
    return record
def load(repo):
 spec=importlib.util.spec_from_file_location('site_builder',repo/'scripts/build-site.py')
 b=importlib.util.module_from_spec(spec);sys.modules[spec.name]=b;spec.loader.exec_module(b);return b
def verify_built_site(builder, repo, output, record):
    """保存済みverify-site.pyの対象ページ・時刻・点数・導入順・リンク確認。"""
    from lxml import html
    from urllib.parse import unquote, urlsplit
    articles = builder.load_articles(repo)
    by_file = {a.path.relative_to(repo).as_posix(): a for a in articles}
    site = builder.Site(repo, output, articles)
    for row in record['outcomes']:
        article = by_file[row['file']]
        raw = (output / article.route).read_text(encoding='utf-8')
        document = html.fromstring(raw)
        synopsis = article.data.get('synopsis')
        if synopsis and synopsis.strip():
            require(document.xpath('//p[@class="article-synopsis"]')[0].text == synopsis, 'Rendered synopsis differs')
            require(document.xpath('//p[@class="review-byline"]/time')[0].get('datetime') == article.posted.isoformat(), 'Rendered review timestamp differs')
            expected = (['article-short'] if article.data.get('short_review') is not None else []) + ['review-byline', 'article-synopsis', 'review-divider', 'article-body']
            require([node.get('class') for node in document.iter() if node.get('class') in expected] == expected, 'Rendered intro order differs')
            if article.data.get('short_review') is not None:
                require(document.xpath('//p[@class="article-short"]/strong')[0].text == article.data['short_review'], 'Rendered short review differs')
            score = document.xpath('//p[@class="review-byline"]/strong')
            require((score[0].text if score else None) == article.data.get('rating_display'), 'Rendered rating differs')
        require('<div class="article-body">' + site.render_body(article) + '</div>' in raw, 'Rendered review body differs')
        if 'image' in row['confirmed_updates']:
            require(document.xpath('//img[@class="article-image"]')[0].get('src') == builder.href(article.route, site.image_path(article)), 'Rendered thumbnail differs')
    import verify_people
    docs=verify_people.verify(articles,output)
    references = 0
    for path in output.rglob('*.html'):
        document = html.fromstring(path.read_text(encoding="utf8"))
        route=path.relative_to(output).as_posix()
        if route in docs: verify_people.check_article(document,docs.pop(route))
        for link in document.xpath('//@href | //@src'):
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            route = unquote(url.path)
            if route.startswith('/movielog/'):
                target = output / route[len('/movielog/'):]
            elif route.startswith('/'):
                continue
            else:
                target = path.parent / route
            if route.endswith('/'):
                target = target / 'index.html'
            references += 1
            require(target.exists(), 'Missing local link: ' + str(path.relative_to(output)) + ' -> ' + link)
    require(not docs,"missing article pages")
    if not record['outcomes']:
        return dict(mode='site-only',people_verified=True,article_count=len(articles),local_links_checked=references,missing_local_links=0)
    return {'people_verified': True,'article_count': len(articles), 'verified_updated_article_pages': len(record['outcomes']), 'html_pages': len(list(output.rglob('*.html'))), 'local_links_checked': references, 'missing_local_links': 0, 'protected_article_fields_and_body_byte_identical': all(row.get('body_bytes_unchanged', True) for row in record['outcomes']), 'all_unapproved_article_bytes_unchanged': True, 'approved_body_edits_verified': sum('body' in row['confirmed_updates'] for row in record['outcomes']), 'intro_order_review_timestamp_rating_synopsis_verified': True}

def inputs(repo):
 def git(*args):return subprocess.check_output(['git','-C',str(repo),*args])
 parent=git('rev-parse','HEAD^').decode().strip()
 return git('diff','--no-renames','--name-only','-z',parent,'HEAD'),parent
if __name__=='__main__':
 root=Path.cwd()
 record=verify_inputs(root,*inputs(root))
 print(json.dumps(verify_built_site(load(root),root,root/'_site',record)))
