"use strict";
const $=id=>document.getElementById(id);
const pages=[...document.querySelectorAll("article")];
const links=[...$("toc").querySelectorAll("a")];
function menu(open){
  $("rail").classList.toggle("open",open);
  $("menu").setAttribute("aria-expanded",String(open));
}
$("menu").onclick=()=>menu(!$("rail").classList.contains("open"));
$("print").onclick=()=>window.print();
function show(){
  let id;
  try{id=decodeURIComponent(location.hash.slice(1))}catch{ id="" }
  let target=$(id);
  const page=target?.closest("article")||pages[0];
  const i=pages.indexOf(page);
  pages.forEach((p,n)=>{
    p.classList.toggle("active",n===i);
    if(n===i) links[n].setAttribute("aria-current","page");
    else links[n].removeAttribute("aria-current");
  });
  for(const [name,n] of [["prev",i-1],["next",i+1]]){
    $(name).hidden=!pages[n];
    if(pages[n]) $(name).href="#"+pages[n].id;
  }
  menu(false);
  document.documentElement.classList.add("ready");
  if(target&&page.contains(target)&&target!==page)target.scrollIntoView();
  else window.scrollTo(0,0);
  const rail=$("rail");
  if(!rail.clientHeight||$("toc").hidden)return;
  const top=links[i].offsetTop;
  if(top<rail.scrollTop||top>rail.scrollTop+rail.clientHeight-60)rail.scrollTop=top-80;
}
window.addEventListener("hashchange",show);
$("rail").onclick=e=>{if(e.target.closest("a"))menu(false)};
document.onkeydown=e=>{if(e.key==="Escape")menu(false)};
let passages=[];
pages.forEach((page,n)=>{
  page.querySelectorAll("h1,h2,h3,h4,p,li,tr,pre").forEach((el,i)=>{
    if(el.closest("form"))return;
    if(!el.id)el.id=page.id+"-p"+i;
    passages.push([n,el.id,el.textContent]);
  });
});
$("query").oninput=()=>{
  const q=$("query").value.trim().toLowerCase();
  const out=$("results");
  out.replaceChildren();
  out.hidden=!q;
  $("toc").hidden=!!q;
  if(!q)return;
  const label=document.createElement("p");
  out.append(label);
  let count=0;
  for(const [n,id,value] of passages){
    const k=value.toLowerCase().indexOf(q);
    if(k<0)continue;
    count++;
    const a=document.createElement("a"), small=document.createElement("small");
    a.href="#"+id;
    small.textContent=links[n].textContent;
    const start=Math.max(0,k-18);
    a.append(small,(start?"…":"")+value.slice(start,k+q.length+28));
    out.append(a);
  }
  label.textContent=count?"找到 "+count+" 处匹配":"未找到相关内容，请换一个关键词。";
};
const money=x=>(x/100).toFixed(2)+" 元";
function stock([p,q,r,w,b]){
  const start=100*p+10000;
  const net=1100*q+(100-q)*r-start;
  const cap=net+100*p-8*w;
  const line=n=>{
    const k=Math.max(0,Math.ceil((start+n-100*r)/(1100-r)));
    return k>100?"全部售出仍不足":k+" 件";
  };
  return ["先付 "+money(start)+(b<start?"，还缺 "+money(start-b):"，启动现金足够"),
    "现金余款 "+money(net)+"，扣除时间价值后剩 "+money(net-8*w),
    "现金保本需 "+line(0)+"，达到目标工钱需 "+line(8*w),
    cap<0?"进价为零也达不到目标工钱":"每件进价上限 "+money(Math.floor(cap/100))].join("\n");
}
function fund([s,g,i,e,y]){
  const annual=(i-e)*12-y;
  return "月结余 "+money(annual/12)+" · "+(s>=g?"已达到目标":annual>0?
    Math.ceil((g-s)*12/annual)+" 个月达标":"目前没有结余，先补缺口");
}
function shop([p,c,f,t,u,w,h,n]){
  const amount=(p-c)*n-f, hours=t*n+u, max=Math.floor((h-u)/t);
  const need=(v,z)=>v>0?Math.ceil(z/v)+" 单":v===0&&z===0?"任意单量持平":"正单量无法覆盖";
  return ["覆盖固定费需 "+need(p-c,f)+"，含本人计薪需 "+need((p-c)*100-t*w,f*100+u*w),
    max<0?"连额外工时都不足":"最多可做 "+max+" 单"+(n>max?"，预计单量超出可用时间":""),
    "余款 "+money(amount)+"，耗时 "+hours/100+" 小时，折合 "+(hours?money(amount*100/hours):"—")+"/小时",
    "扣除本人时间价值后剩 "+money(amount-hours*w/100)].join("\n");
}
for(const [id,fn] of Object.entries({stock,fund,shop})){
  const form=$(id);
  if(!form)continue;
  const inputs=[...form.querySelectorAll("input")], result=form.querySelector("output");
  function run(){
    const bad=inputs.find(x=>!x.validity.valid);
    result.textContent=bad?bad.parentElement.textContent+" · "+bad.validationMessage:
      fn(inputs.map(x=>Math.round(x.valueAsNumber*(x.step==="1"?1:100))));
  }
  form.oninput=run;
  form.onreset=()=>setTimeout(run,0);
  form.onsubmit=e=>e.preventDefault();
  run();
}
show();
