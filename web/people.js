(() => {
  const root = document.getElementById('people');
  const q = new URLSearchParams(location.search);
  const role = q.get('role'), id = q.get('id');
  const fail = () => { root.textContent = '人物情報を表示できません。再読み込みするか、人物一覧から選び直してください。'; };
  if (!['cast','directors'].includes(role) || !/^[0-9a-f]{20}$/.test(id || '')) return fail();
  const part = JSON.parse(root.dataset.parts)[id.slice(0,2)];
  if (!part) return fail();
  const script = document.createElement('script');
  script.src = '../../assets/' + part;
  script.onerror = fail;
  script.onload = () => {
    const row = window.peoplePart?.[role + '-' + id];
    if (!row) return fail();
    const [name, html] = row;
    const view = document.getElementById('people-view').content.cloneNode(true);
    view.querySelector('h1').textContent = name;
    const link = view.querySelector('.eyebrow a');
    link.href = '../../' + role + '/index.html';
    link.textContent = role === 'cast' ? '出演者別' : '監督別';
    view.querySelector('.index-groups').innerHTML = html;
    root.replaceChildren(view);
    document.title = name + ' ｜ ' + link.textContent;
    if (typeof window.initPeopleIndex === 'function') {
      window.initPeopleIndex(root.querySelector('.sortable-index'));
    } else {
      const notice = document.createElement('p');
      notice.textContent = '並べ替えを読み込めません。再読み込みしてください。';
      root.prepend(notice);
    }
  };
  document.head.append(script);
})();
