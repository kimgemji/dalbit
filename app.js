(function(){
"use strict";
var DAYS=["일요일","월요일","화요일","수요일","목요일","금요일","토요일"];
function kstNow(){
  var p={};new Intl.DateTimeFormat("en-US",{timeZone:"Asia/Seoul",year:"numeric",month:"numeric",day:"numeric",weekday:"short",hour:"numeric",minute:"numeric",hourCycle:"h23"})
   .formatToParts(new Date()).forEach(function(x){p[x.type]=x.value;});
  var wd={Sun:0,Mon:1,Tue:2,Wed:3,Thu:4,Fri:5,Sat:6}[p.weekday];
  return {wd:wd,day:+p.day,min:(+p.hour)*60+(+p.minute)};
}
function todayInfo(hours){
  if(!hours||!hours.length) return null;
  var n=kstNow(),name=DAYS[n.wd],e=null;
  for(var i=0;i<hours.length;i++) if(hours[i].day===name) e=hours[i];
  if(!e) return {label:name.charAt(0)+" 진료 없음",open:false};
  if(e.weeks&&e.weeks.length&&e.weeks.indexOf(Math.ceil(n.day/7))<0) return {label:"오늘("+name.charAt(0)+") 진료 없는 주",open:false};
  var m=/(\d{1,2}):(\d{2})\s*~\s*(\d{1,2}):(\d{2})/.exec(e.time||"");
  if(!m) return {label:"오늘("+name.charAt(0)+") 등록된 진료시간 없음",open:null,na:true};
  var s=(+m[1])*60+(+m[2]),t=(+m[3])*60+(+m[4]);if(t<=s)t+=1440;
  return {label:"오늘 "+m[0].replace(/\s/g,""),open:n.min>=s&&n.min<t,soon:n.min>=s&&t-n.min<=60&&n.min<t};
}
function badge(i){
  if(!i) return "";
  if(i.na) return '<span class="b na">정보 없음</span>';
  if(i.open===null) return "";
  if(i.open) return i.soon?'<span class="b soon">곧 마감</span>':'<span class="b on">진료중</span>';
  return '<span class="b off">진료 외 시간</span>';
}
function decorate(root){
  (root||document).querySelectorAll(".card[data-hours]").forEach(function(c){
    var i=todayInfo(JSON.parse(c.getAttribute("data-hours")||"[]"));
    var st=c.querySelector(".st"),td=c.querySelector(".today");
    if(st)st.innerHTML=badge(i); if(td)td.textContent=i?i.label:"";
  });
  var s=document.querySelector(".status[data-hours]");
  if(s){var i=todayInfo(JSON.parse(s.getAttribute("data-hours")||"[]"));
    s.innerHTML=i?badge(i)+' <b>'+i.label+'</b> <small>(한국 시간 기준, 공휴일엔 공휴일 시간 적용)</small>':"";
    var n=kstNow();document.querySelectorAll('.hours tr[data-day="'+DAYS[n.wd]+'"]').forEach(function(r){r.className="now";});}
}
decorate();
var q=document.getElementById("q"); if(!q) return;
var res=document.getElementById("res"),msg=document.getElementById("msg"),oo=document.getElementById("openonly"),nb=document.getElementById("near");
var D=null,me=null;
function load(cb){ if(D) return cb(); fetch("search.json").then(function(r){return r.json();}).then(function(j){D=j;cb();}).catch(function(){msg.textContent="목록을 불러오지 못했습니다. 지역 선택을 이용하세요.";}); }
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function dist(a,b,c,d){var R=6371,r=Math.PI/180,x=Math.sin((c-a)*r/2),y=Math.sin((d-b)*r/2);return 2*R*Math.asin(Math.sqrt(x*x+Math.cos(a*r)*Math.cos(c*r)*y*y));}
function render(){
  load(function(){
    var v=q.value.trim().toLowerCase(),toks=v.split(/\s+/).filter(Boolean),out=D;
    if(toks.length) out=out.filter(function(d){var h=(d.n+" "+d.a+" "+d.s).toLowerCase().replace(/\s/g,"");return toks.every(function(t){return h.indexOf(t)>=0;});});
    else if(!me&&!oo.checked){res.innerHTML="";msg.textContent="";return;}
    if(oo.checked) out=out.filter(function(d){var i=todayInfo(d.h);return i&&i.open;});
    if(me){out=out.filter(function(d){return d.la;}).map(function(d){d.km=dist(me[0],me[1],d.la,d.lo);return d;}).sort(function(a,b){return a.km-b.km;});}
    msg.textContent=out.length?(me?"가까운 순 ":"")+out.length+"곳"+(out.length>30?" 중 30곳 표시":""):"검색 결과가 없습니다. 시·군·구 이름으로 검색해 보세요.";
    res.innerHTML=out.slice(0,30).map(function(d){var i=todayInfo(d.h);
      return '<li class="card"><a class="name" href="h/'+esc(d.c)+'.html">'+esc(d.n)+'</a> '+badge(i)+(d.km!=null&&me?' <span class="km">'+d.km.toFixed(1)+'km</span>':'')+
      '<div>'+esc(d.a)+'</div><div class="today">'+esc(i?i.label:"")+'</div><a class="tel" href="tel:'+esc(d.t)+'">📞 '+esc(d.t)+'</a></li>';}).join("");
  });
}
q.addEventListener("input",render); oo.addEventListener("change",render);
nb.addEventListener("click",function(){
  if(!navigator.geolocation){msg.textContent="이 브라우저는 위치 기능을 지원하지 않습니다.";return;}
  msg.textContent="위치 확인 중…";
  navigator.geolocation.getCurrentPosition(function(p){me=[p.coords.latitude,p.coords.longitude];render();},
    function(){msg.textContent="위치를 가져오지 못했습니다. 동네 이름으로 검색해 주세요.";},{timeout:10000,maximumAge:300000});
});
})();
