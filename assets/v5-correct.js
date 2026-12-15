(() => {
  const $=id=>document.getElementById(id),rows=JSON.parse($('correction-data').textContent);
  const record=$('record'), url=$('public-url'), prepared=$('prepared'),msg=$('message'),result=$('result');
  rows.forEach(([shop,title,price],i)=>record.add(new Option(shop+' · ¥'+price+' · '+title,i)));
  function load(){
    const q=rows[record.value];
    $('merchant').value=q?(q[0]+' / '+q[1]).slice(0,160):'';
    url.value=q?q[3]:'';
    url.setCustomValidity('');
  }
  record.onchange=load;
  const key=location.hash.match(/^#quote-(\d+)$/)?.[1];
  if(key&&rows[key]){record.value=key;load()}
  $('correction').oninput=()=>{prepared.hidden=true;result.textContent='';url.setCustomValidity('')};
  $('correction').onsubmit=e=>{
    e.preventDefault();
    const link=new URL(url.value);
    if(link.protocol!=='https:'||link.username||link.password||!link.hostname.includes('.')){
      url.setCustomValidity('请填写不含账号和密码的公开 HTTPS 网址。');url.reportValidity();return;
    }
    const q=rows[record.value];
    msg.value=[$('issue').value,$('merchant').value.trim(),link.origin+link.pathname,
      q?'引用 '+q[4]+' · ¥'+q[2]:'',$('details').value.trim()].filter(Boolean).join('\n');
    prepared.hidden=false;result.textContent='文本已在本机生成，尚未提交。';msg.focus();
  };
  $('copy').onclick=async()=>{
    msg.select();
    try{await navigator.clipboard.writeText(msg.value);result.textContent='已复制。请核对后通过频道公布的联系方式提交。'}
    catch{result.textContent='浏览器未允许自动复制，请手动复制选中的文本。'}
  };
})();
