const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path');
const read=p=>fs.readFileSync(path.join(process.argv[2],p),'utf8');
const page=read('people/view/index.html');
const parts=page.match(/data-parts="([^"]+)"/)[1].replaceAll('&quot;','"');
const js=new vm.Script(read('assets/'+page.match(/people-view-[a-f0-9]+\.js/)[0]));
const {groupIndexEntries}=require(path.resolve(process.argv[2],'assets',page.match(/site-[a-f0-9]+\.js/)[0]));
let n=0, sorts=0;
function sortCheck(html){
 const rows=[...html.matchAll(/data-index-entry="([^"]+)"/g)].map((m,i)=>({...JSON.parse(m[1].replaceAll('&quot;','"').replaceAll('&#x27;',"'").replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&')),i}));
 assert.ok(rows.length);
 for(const mode of ['name','year','genre']){
  const groups=groupIndexEntries(rows,mode);
  const result=groups.flatMap(g=>g.entries.map(x=>[x.i,g.label]));
  const expected=rows.flatMap(x=>(mode==='year'?[x.year?x.year+'年':'年未登録']:mode==='name'?[x.reading_label]:x.genres.length?[...new Set(x.genres)]:['ジャンル未登録']).map(k=>[x.i,k]));
  assert.deepEqual(result.sort(),expected.sort());sorts++;
 }
}
const nodes={}, view={querySelector:k=>nodes[k]??={}};
const root={dataset:{parts},querySelector:view.querySelector,replaceChildren:v=>assert.equal(v,view)};
let init,requested;
const ctx=vm.createContext({URLSearchParams,location:{},document:{
  getElementById:id=>id==='people'?root:{content:{cloneNode:()=>view}},
  createElement:()=>({}),head:{append:s=>requested=s}
},window:{initPeopleIndex:()=>init=true}});
function visit(query){
 init=false;requested=null;root.textContent='';ctx.location.search=query;js.runInContext(ctx);
}
for(const [k,file] of Object.entries(JSON.parse(parts))){
 vm.runInContext(read('assets/'+file),ctx);
 for(const [key,[name,html]] of Object.entries(ctx.window.peoplePart)){
  const [role,id]=key.split('-');
  visit('?role='+role+'&id='+id);
  assert.equal(requested.src,'../../assets/'+file);
  requested.onload();
  assert.equal(nodes.h1.textContent,name);
  assert.equal(nodes['.eyebrow a'].href,'../../'+role+'/index.html');
  assert.equal(nodes['.index-groups'].innerHTML,html);
  assert.ok(init); sortCheck(html); n++;
 }
}
for(const q of ['','?role=cast&id=xx','?role=other&id='+'0'.repeat(20),'?role=cast&id='+'0'.repeat(20),'?role=directors&id='+'1'.repeat(20)]){
 visit(q);if(requested) q.includes('directors')?requested.onerror():requested.onload();
 assert.match(root.textContent,/表示できません/);assert.ok(!init);
}
ctx.window.initPeopleIndex=undefined;
root.prepend=notice=>root.notice=notice.textContent;
const valid=Object.keys(ctx.window.peoplePart)[0].split('-');
visit('?role='+valid[0]+'&id='+valid[1]);requested.onload();
assert.match(root.notice,/並べ替え/);assert.equal(nodes.h1.textContent,ctx.window.peoplePart[valid.join('-')][0]);
console.log({rendered:n,errorsHandled:5,sortMemberships:sorts,oldScriptFallback:true});
