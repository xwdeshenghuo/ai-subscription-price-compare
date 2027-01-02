'use strict';
(() => {
  const $ = (s,root=document) => root.querySelector(s);
  const $$ = (s,root=document) => Array.from(root.querySelectorAll(s));
  const track = (event,props) => window.shukaTrack?.(event,props);
  function tag(name,text,cls=''){
    const el=document.createElement(name);
    el.textContent=text; el.className=cls; return el;
  }
  const menu=$('.menu'), nav=$('#nav');
  function setMenu(open) {
    nav.classList.toggle('open',open);
    menu.setAttribute('aria-expanded',String(open));
  }
  menu.addEventListener('click',()=>setMenu(!nav.classList.contains('open')));
  document.addEventListener('click',e=>{
    if(!menu.contains(e.target))setMenu(false);
    if(!e.target.closest('.search') && $('#matches'))$('#matches').hidden=true;
  });
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'){setMenu(false); if($('#matches'))$('#matches').hidden=true}
    if(e.key==='/' && !e.target.closest('input,select,textarea') && $('.search') && !$('dialog[open]')){
      e.preventDefault();$('.search input').focus();
    }
  });
  if(location.pathname==='/'){
    function update(){
      const y=window.scrollY+108;
      const active=y>=$('#trends').offsetTop?'/#trends':y>=$('#quotes').offsetTop?'/#quotes':'/';
      $$('a',nav).forEach(a=>{if(a.getAttribute('href')===active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
    }
    window.addEventListener('scroll',update,{passive:true});update();
  }
  const form=$('.search');
  if(form){
    const list=$('#matches'),input=$('input',form);
    let index,loading=false;
    function show(){
      if(!index)return;
      const term=input.value.trim().toLowerCase();
      const matched=index.filter(item=>term.split(/\s+/).every(word=>item.join(' ').toLowerCase().includes(word))).slice(0,9);
      list.replaceChildren();
      matched.forEach(([label,url,type])=>{
        const a=tag('a',label);a.href=url;a.prepend(tag('small',type));
        a.addEventListener('click',()=>track('search_query',{channel:'search',category:type==='订阅'?'product':type==='工具'?'tool':'guide',product:url.split('/')[2]}));
        list.append(a);
      });
      if(!matched.length)list.append(tag('p','没有匹配结果，试试 Plus、续费或绑卡。'));
      list.hidden=false;
    }
    async function load(){
      if(loading)return;
      if(!index){
        loading=true;list.replaceChildren(tag('p','正在读取商品与指南…'));list.hidden=false;
        try{
          const res=await fetch('/assets/search-v5.json');
          if(!res.ok)throw Error();
          index=await res.json();
        }catch{
          list.replaceChildren(tag('p','索引暂不可用，请重新点击搜索框重试。'));
          return;
        }finally{loading=false}
      }
      if(document.activeElement===input||input.value.trim())show();
    }
    input.addEventListener('focus',load);
    input.addEventListener('input',load);
    input.addEventListener('keydown',e=>{
      if(e.isComposing)return;
      if(e.key==='Escape'){e.preventDefault();list.hidden=true;input.blur();return}
      if(e.key==='ArrowDown' && !list.hidden){e.preventDefault();$('a',list)?.focus()}
    });
    form.addEventListener('submit',e=>{e.preventDefault();show();$('a',list)?.click()});
    form.addEventListener('focusout',e=>{if(!form.contains(e.relatedTarget))list.hidden=true});
    const q=new URLSearchParams(location.search).get('q');
    if(q){input.value=q.slice(0,72);load();}
  }
  function activate(el){
    for(const other of el.parentElement.children)other.setAttribute('aria-pressed',String(other===el));
  }
  $$('[data-show]').forEach(el=>el.addEventListener('click',()=>{
    activate(el);
    const show=el.dataset.show;
    $$('.listing').forEach(item=>item.hidden=show!=='all' && (show==='credits')!==(item.id==='codex-credits'));
    track('compare_filter',{channel:'own',category:show==='credits'?'credits':'all'});
  }));
  const sheet=$('.sheet'), box=$('#sheet-content');
  $('[data-close]').onclick=()=>sheet.close();
  sheet.addEventListener('click',e=>{
    if(e.target===sheet){const r=sheet.getBoundingClientRect();if(e.clientX<r.x||e.clientX>r.right||e.clientY<r.y||e.clientY>r.bottom)sheet.close()}});
  const formula=$('[data-formula]');
  if(formula)formula.addEventListener('click',()=>{
    $('#sheet-title').textContent='中位价怎么算';
    box.replaceChildren($('#formula-body').content.cloneNode(true));
    sheet.showModal();
  });
  function offer(row){
    const q=JSON.parse(row.dataset.quote);
    $('#sheet-title').textContent=q.own?'自营报价':'报价详情';
    box.replaceChildren(tag('h3',q.own?'数卡星球自营 · ¥'+q.price:q.shop+' · ¥'+q.price),tag('p',q.title));
    const fields=tag('dl','');
    const facts=[['交付方式',q.delivery],['交付标签',q.delivery_label||'未知'],['赔付分级',q.compensation||'未知'],
      ['实付口径',q.fee_note||'实付口径未明，以下单页为准'],['商家标注质保',q.warranty],['库存',q.stock_text],
      ['记录来源',(q.own?'数卡星球自营':({cardnav:'CardNav',priceai:'PriceAI',independent:'独立站',shop_listing:'店铺清单'}[q.source]||'来源未明'))+' / '+(q.platform||'未注明')],['数据时间',(q.collected_at||'待核实').slice(0,16).replace('T',' ')],
      ['商品授权',q.authorization]];
    for (const [key,val] of facts){const d=tag('div','');d.append(tag('dt',key),tag('dd',val));fields.append(d)}
    const links=tag('div','','pair');
    // The merchant link is the dialog's primary action, so it comes first for every
    // seller alike (own and third-party); support/archive stay secondary.
    if(/^https:\/\//.test(q.url)){
      // The own shop may see that the buyer came from here; other sites stay unlisted.
      const source=tag('a',q.own?(q.offer?'立即购买':'16688 自营详情（状态待核实）'):'原始来源',q.own&&q.offer?'btn primary':'btn');
      source.href=q.url;source.target='_blank';source.rel=q.own?'noopener':'noopener noreferrer nofollow';
      Object.assign(source.dataset,{event:q.own?(q.offer?'own_product_click':'own_listing_click'):'merchant_click',channel:q.own?'16688':'merchant',product:q.product_id,category:row.dataset.kind});
      links.append(source);
    }
    const support=tag('a',q.own?'售后说明':'分类说明','btn'); support.href='/support/#'+(q.own?'terms':'method');links.append(support);
    if(q.merchant_id){
      const archive=tag('a','历史报价','btn'); archive.href='/merchants/#'+q.merchant_id;links.append(archive);
    }
    const correction=tag('a','反馈报价错误','text-link');
    correction.href='/submit/#quote-'+q.position;
    if(q.offer_notice) box.append(tag('p',q.offer_notice,'offer-status'));
    box.append(fields,tag('p',q.own?'自营订单由数卡星球按订单规则提供售后。':q.risk+'。请向原商家核实条款。','tip'),links,correction);
    sheet.showModal();
  }
  const comparison=$('.comparison');
  if(comparison){
    const rows=$$('#qBody tr'), stock=$('.available'), sort=$('.sorting'), type=$('.delivery'), paging=$('.pagination');
    const [back,next]=$$('button',paging);
    // The direct group is the page's main table and is short enough to show in full; the
    // wider groups keep a pager. One page means no "1 / 0".
    const limit=()=>mode==='direct'?rows.length:12;
    let mode='direct', page=0;
    const notes={
      direct:'本站自营行置顶并标注，其余第三方报价按真实价格排序，无第三方付费排名。充值到本人账号，商家明确写有质保。第三方售后承诺未经本站核验。',
      bare:'成品号需要换号，仅保首次登录的商品可能不保后续掉订。本组也含共享、资格受限或规格不明的报价。',
      all:'本站自营行置顶并标注，其余第三方报价按真实价格排序；低价可能需要换号或满足特定条件。'
    };
    function draw(){
      const pin=arr=>[...arr.filter(r=>r.classList.contains('is-own')),...arr.filter(r=>!r.classList.contains('is-own'))];
      let show=rows.filter(r=>(mode==='all'||mode===r.dataset.mode)&&(!stock.checked||r.dataset.stock==='1')&&(type.value==='all'||type.value===r.dataset.kind));
      if(sort.value==='desc')show.reverse();
      show=pin(show);
      const ordered=pin(sort.value==='asc'?rows.slice():rows.slice().reverse());
      // Own row pinned first and labelled; third-party rows keep price order.
      const size=limit();
      const part=new Set(show.slice(page*size,(page+1)*size));
      for(const r of ordered)r.hidden=!part.has(r);
      $('#qBody').replaceChildren(...ordered);
      $('.empty').hidden=show.length>0;
      $('.context-note span').textContent=notes[mode];
      $('span',paging).textContent='共 '+show.length+' 条报价';
      $('b',paging).textContent=(show.length?page+1:0)+' / '+Math.max(1,Math.ceil(show.length/size));
      back.disabled=page===0;next.disabled=(page+1)*size>=show.length;
    }
    function change(category){
      page=0; draw();track('compare_filter',{product:'chatgpt-plus',channel:'compare',category});
    }
    $$('[data-group]').forEach(el=>el.onclick=()=>{
      mode=el.dataset.group;activate(el);type.value='all';change(mode);
    });
    stock.onchange=()=>change('stock');type.onchange=()=>change(type.value);sort.onchange=()=>change('sort');
    $('[data-reset]').onclick=()=>{
      stock.checked=false;type.value='all';sort.value='asc';$('[data-group="all"]').click();
    };
    back.onclick=()=>{page--;draw();comparison.scrollIntoView()};
    next.onclick=()=>{page++;draw();comparison.scrollIntoView()};
    if($('.plan-switch'))$('.plan-switch').onchange=e=>{const u=e.target.value; e.target.selectedIndex=0;location.href=u};
    $('#qBody').onclick=e=>{if(e.target.closest('a'))return;const r=e.target.closest('tr');if(r)offer(r)};
    draw();
  }
})();
