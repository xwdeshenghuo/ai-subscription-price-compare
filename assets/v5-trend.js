'use strict';
(() => {
  const chart=document.querySelector('#trend-plot'), caption=document.querySelector('#history-caption');
  const group=document.querySelector('#trend-group'), stats=document.querySelector('.point-data');
  const source=JSON.parse(document.querySelector('#market-series').textContent);
  const periods=[...document.querySelectorAll('[data-days]')];
  const stamp=q=>Date.parse(q.date)/86400000;
  const price=n=>n==null?'—':'¥'+Number(n.toFixed(2));
  let days=7, series=[], current=0, x, y;
  const svg=(tag,attrs={},text='')=>{
    const obj=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const k in attrs)obj.setAttribute(k,attrs[k]);
    if(text)obj.textContent=text;
    return obj;
  };
  function inspect(index){
    current=index;
    const q=series[current];
    if(!q)return;
    const indicator=chart.querySelector('.vertical');
    indicator.setAttribute('x1',x(q));indicator.setAttribute('x2',x(q));
    const dot=chart.querySelector('.marker');
    dot.setAttribute('cx',x(q));dot.setAttribute('cy',y(q));
    stats.replaceChildren();
    for(const [label,value] of [['采集日期',q.date],['中位价',price(q.median)],['最低价',price(q.min)],['最高价',price(q.max)],['样本量',q.count+' 条']]){
      const item=document.createElement('div'), num=document.createElement('b');
      num.textContent=value;item.textContent=label;item.append(num);stats.append(item);
    }
  }
  function draw(){
    if(!source.length)return;
    const range=source.filter(q=>stamp(source.at(-1))-stamp(q)<days);
    series=range.map(q=>group.selectedIndex?{date:q.date,...q.groups[group.value]}:q).filter(q=>q.median!=null);
    chart.replaceChildren();stats.replaceChildren();
    caption.textContent='近 '+days+' 天有 '+series.length+' 个采样日 · 仅展示实际中位价';
    if(!series.length){
      chart.textContent='这一时段暂无同类报价，请切换交付类型或日期范围。';
      return;
    }
    const w=chart.clientWidth,h=chart.clientHeight;
    const values=series.map(q=>q.median);
    const lower=Math.min(...values),upper=Math.max(...values),pad=Math.max((upper-lower)*.15,.5);
    const baseline=h-32, left=58, right=w-12, first=stamp(range[0]),last=stamp(range.at(-1));
    x=q=>first===last?(left+right)/2:left+(stamp(q)-first)*(right-left)/(last-first);
    const height=baseline-16,total=upper-lower+2*pad;
    y=q=>baseline-(q.median-lower+pad)/total*height;
    const plot=svg('svg',{viewBox:'0 0 '+w+' '+h,'aria-hidden':'true'});
    const fill=svg('linearGradient',{id:'wash-blue',x2:0,y2:1});
    fill.append(svg('stop',{'stop-color':'#3776fc','stop-opacity':'.16'}),svg('stop',{offset:1,'stop-color':'#3776fc','stop-opacity':'.01'}));
    const defs=svg('defs');defs.append(fill);plot.append(defs);
    for(let i=0;i<=4;i++){
      const top=baseline-height*i/4;
      plot.append(svg('path',{d:'M'+left+' '+top+'H'+right,stroke:'#dce3ee','stroke-dasharray':'4 4'}),
      svg('text',{x:left-9,y:top+4,'text-anchor':'end'},price(lower-pad+total*i/4)));
    }
    const steps=Math.max(1,Math.min(range.length-1,Math.floor((right-left)/75)));
    const dates=new Set(Array.from({length:steps+1},(_,i)=>range[Math.round(i*(range.length-1)/steps)]));
    for(const d of dates){
      if(d!==range[0] && d!==range.at(-1) && (x(d)-left<64 || right-x(d)<64))continue;
      plot.append(svg('text',{x:x(d),y:h-6,'text-anchor':d===range.at(-1)?'end':d===range[0]?'start':'middle'},d.date.slice(5).replace('-','/')));
    }
    const chunks=[];
    for(const q of series){
      if(!chunks.length||stamp(q)-stamp(chunks.at(-1).at(-1))!==1)chunks.push([]);
      chunks.at(-1).push(q);
    }
    chunks.forEach((run,i)=>{
      const line='M'+run.map(q=>x(q)+' '+y(q)).join('L');
      if(run.length>1)plot.append(svg('path',{d:line+'V'+baseline+'H'+x(run[0])+'Z',fill:'url(#wash-blue)'}));
      plot.append(svg('path',{d:line,stroke:'#2063ee','stroke-linecap':'round','stroke-linejoin':'round','stroke-width':2.6,fill:'none'}));
      if(i){
        const prev=chunks[i-1].at(-1);
        plot.append(svg('path',{d:'M'+x(prev)+' '+y(prev)+'L'+x(run[0])+' '+y(run[0]),stroke:'#2063ee','stroke-dasharray':'3 4','stroke-width':2,fill:'none',opacity:.55}));
      }
      for(const q of run)plot.append(svg('circle',{cx:x(q),cy:y(q),r:series.length>25?2:4,fill:'#2063ee',stroke:'white','stroke-width':1.5}));
    });
    plot.append(svg('line',{class:'vertical',y1:8,y2:baseline,stroke:'#749bf4','stroke-dasharray':'4 4'}),
      svg('circle',{class:'marker',r:6,fill:'#2063ee',stroke:'white','stroke-width':2}));
    chart.append(plot);inspect(series.length-1);
  }
  function update(){
    draw();
    window.shukaTrack?.('compare_filter',{product:'chatgpt-plus',channel:'compare',category:'trend'});
  }
  for(const button of periods)button.onclick=()=>{
    days=+button.dataset.days;
    for(const b of periods)b.setAttribute('aria-pressed',String(b===button));update();
  };
  group.onchange=update;
  function pointer(e){
    const pos=e.clientX-chart.getBoundingClientRect().left;
    if(series.length)inspect(series.reduce((j,q,i)=>Math.abs(x(q)-pos)<Math.abs(x(series[j])-pos)?i:j,0));
  }
  chart.onpointermove=chart.onpointerdown=pointer;
  chart.onpointerleave=e=>{if(e.pointerType==='mouse')inspect(series.length-1)};
  chart.onkeydown=e=>{
    if(!['ArrowRight','ArrowLeft'].includes(e.key)||!series.length)return;
    e.preventDefault();inspect(Math.max(0,Math.min(series.length-1,current+(e.key==='ArrowRight'?1:-1))));
  };
  new ResizeObserver(draw).observe(chart);draw();
})();
