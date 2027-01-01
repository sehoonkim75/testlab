'use strict';
(function(){
const E=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const GN=['양호','주의','검토'],GC=['#16b88a','#ffb020','#d92c52'],KEY='#3b6cf6',INK='#1b2340',TGT='#c43d1f';
const pc=(v,d=1)=>v==null?'–':(v*100).toFixed(d)+'%';
const nf=(v,d=2)=>v==null?'–':v.toFixed(d).replace(/^-(0\.?0*)$/,'$1');
const sg=(v,d=1)=>(v>0?'+':'')+nf(v,d);
const n0=v=>v.toLocaleString('ko-KR');
function shape(g,x,y,r,extra=''){
  if(g===0)return`<circle cx="${x}" cy="${y}" r="${r}" fill="${GC[0]}" ${extra}/>`;
  if(g===1)return`<path d="M${x} ${y-r*.95}L${x+r*1.02} ${y+r*.8}H${x-r*1.02}Z" fill="${GC[1]}" stroke="${GC[1]}" stroke-width="${r*.4}" stroke-linejoin="round" ${extra}/>`;
  return`<rect x="${x-r}" y="${y-r}" width="${2*r}" height="${2*r}" rx="${r*.4}" fill="${GC[2]}" ${extra}/>`;}
// 글자 폭 추정(한글은 전각)과 알약 모양 라벨. 항상 x0–x1 안에 머문다.
const tw=(t,f)=>[...String(t)].reduce((a,c)=>a+(c.charCodeAt(0)>0x2e80?f*.98:f*.6),0);
function pill(x,y,t,c,x0,x1,f=12.5){const w=tw(t,f)+20,a=Math.max(x0,Math.min(x1-w,x-w/2));
  return`<rect x="${a}" y="${y-11}" width="${w}" height="22" rx="11" fill="${c}"/><text x="${a+w/2}" y="${y+4.5}" font-size="${f}" text-anchor="middle" style="fill:#fff;font-weight:700">${t}</text>`;}
const IC={target:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2" fill="#fff"/>',bars:'<rect x="4" y="12" width="4" height="8" rx="1.5"/><rect x="10" y="4" width="4" height="16" rx="1.5"/><rect x="16" y="8" width="4" height="12" rx="1.5"/>',layers:'<path d="M12 3 21 8l-9 5-9-5Z"/><path d="m3 13 9 5 9-5v3l-9 5-9-5Z"/>',check:'<rect x="3" y="3" width="18" height="18" rx="5"/><path d="m8 12.3 3 3 5.3-6" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',dots:'<circle cx="6" cy="17" r="2.8"/><circle cx="12" cy="10" r="2.8"/><circle cx="18" cy="6" r="2.8"/><circle cx="18" cy="16" r="2.8"/>',user:'<circle cx="12" cy="8" r="4.2"/><path d="M4 20c0-4.4 3.6-7 8-7s8 2.6 8 7Z"/>',card:'<rect x="3" y="4" width="18" height="7" rx="2.5"/><rect x="3" y="13" width="11" height="7" rx="2.5"/>',table:'<rect x="3" y="4" width="18" height="4.5" rx="1.8"/><rect x="3" y="10.2" width="18" height="4" rx="1.6"/><rect x="3" y="16" width="18" height="4" rx="1.6"/>',info:'<circle cx="12" cy="12" r="9"/><rect x="10.8" y="10.5" width="2.4" height="6.5" rx="1.2" fill="#fff"/><circle cx="12" cy="7.6" r="1.4" fill="#fff"/>'};
// 절 제목. 누르면 접히고, 접은 절은 인쇄하지 않는다. c: j는 인쇄할 때 앞 절과 같은 쪽에 이어 붙임, off는 처음에 접어 둠
const CH='<svg class="ch" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.2 6 7.8l3.5-3.6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const h2=(i,t,c='')=>`<h2 class="${c}"><button type="button" class="tg"><span class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">${IC[i]}</svg></span><span class="tt">${t}</span>${CH}</button></h2>`;
const h3=(k,t)=>`<h3 data-g="${E(k)}"><button type="button" class="tg">${t}${CH}</button></h3>`;
const mk=g=>`<svg class="mk" viewBox="0 0 12 12" style="width:11px;height:11px;display:inline-block">${shape(g,6,6,4.6)}</svg>`;
const tag=g=>`<span class="tag g${g}">${GN[g]}</span>`;
const label=i=>/^\d+$/.test(i.name)?i.name+'번':i.name;
const cls={p:(v,T)=>v<T.p_low?'hi2':v<T.p_warn||v>T.p_high?'hi1':'',r:(v,T)=>v==null?'':v<T.r_low?'hi2':v<T.r_warn?'hi1':v>=T.r_good?'hi0':''};

function scatter(D){
  const W=900,H=360,L=46,R=26,Tp=14,B=44,T=D.T,rs=D.items.map(i=>i.r).filter(v=>v!=null);
  const y0=Math.min(0,Math.floor((Math.min(...rs)-.02)*10)/10),y1=Math.max(.4,Math.ceil((Math.max(...rs)+.02)*10)/10);
  const X=v=>L+v*(W-L-R),Y=v=>Tp+(y1-v)/(y1-y0)*(H-Tp-B);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="정답률과 변별도에 따른 문항 분포">`;
  const gx=X(T.p_warn),gw=X(T.p_high)-gx;
  s+=`<rect x="${gx}" y="${Tp}" width="${Math.max(0,gw)}" height="${Math.max(0,Y(T.r_warn)-Tp)}" rx="12" fill="#e4f7f0"/><text x="${gx+14}" y="${Tp+20}" font-size="12.5" style="fill:#0a6b50;font-weight:700">양호 구간</text>`;
  for(let v=y0;v<=y1+1e-9;v+=.1)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${Math.abs(v)<1e-9?'#b4bdd3':'#e6e9f3'}"/><text x="${L-8}" y="${Y(v)+4}" font-size="12" text-anchor="end">${nf(v,1)}</text>`;
  for(let v=0;v<=1.001;v+=.2)s+=`<text x="${X(v)}" y="${H-B+18}" font-size="12" text-anchor="middle">${Math.round(v*100)}%</text>`;
  if(D.summary.target!=null){const tx=X(D.summary.target/100);s+=`<line x1="${tx}" x2="${tx}" y1="${Tp}" y2="${H-B}" stroke="${TGT}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/><text x="${tx-8}" y="${Tp+20}" font-size="12.5" text-anchor="end" style="fill:${TGT};font-weight:700">목표 ${nf(D.summary.target,0)}%</text>`;}
  s+=`<line x1="${L}" x2="${W-R}" y1="${Y(T.r_low)}" y2="${Y(T.r_low)}" stroke="#d92c52" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/><text x="${L+6}" y="${Y(T.r_low)-6}" font-size="12.5" style="fill:#a81c3f;font-weight:700">변별도 ${nf(T.r_low)}</text>`;
  s+=`<text x="${(L+W-R)/2}" y="${H-6}" font-size="12.5" text-anchor="middle">정답률 (왼쪽일수록 어려움)</text><text transform="translate(15 ${(Tp+H-B)/2}) rotate(-90)" font-size="12.5" text-anchor="middle">변별도</text>`;
  const used=[];
  [...D.items].filter(i=>i.r!=null).sort((a,b)=>a.grade-b.grade).forEach(i=>{const x=X(i.p),y=Y(i.r);
    s+=shape(i.grade,+x.toFixed(1),+y.toFixed(1),6)+`<circle class="hit" data-i="${i.no}" cx="${x}" cy="${y}" r="11" fill="transparent" style="cursor:pointer"/>`;});
  [...D.items].filter(i=>i.r!=null&&i.grade).sort((a,b)=>b.grade-a.grade||a.r-b.r).forEach(i=>{const x=X(i.p),y=Y(i.r),w=8*String(i.name).length;
    for(const [dx,dy,a] of [[10,4,'start'],[-10,4,'end'],[0,-11,'middle'],[0,20,'middle']]){const lx=x+dx-(a==='end'?w:a==='middle'?w/2:0),ly=y+dy;
      if(lx<L||lx+w>W-R||used.some(u=>Math.abs(u[1]-ly)<12&&lx<u[0]+u[2]+3&&u[0]<lx+w+3)||D.items.some(o=>o!==i&&o.r!=null&&X(o.p)>lx-5&&X(o.p)<lx+w+5&&Math.abs(Y(o.r)-(ly-4))<9))continue;
      used.push([lx,ly,w]);s+=`<text x="${x+dx}" y="${y+dy}" font-size="12" text-anchor="${a}" style="fill:#1b2340;font-weight:${i.grade===2?700:400};pointer-events:none">${E(i.name)}</text>`;break;}});
  return s+'</svg>';}

// 목표·평균 표시: 두 줄로 나눈 알약 라벨이라 두 값이 가까워도 겹치지 않는다.
function refs(D,X,x0,x1,top,bot){const S=D.summary;let s='';
  [[S.target,'목표 평균',TGT,0],[S.m100,'실제 평균',INK,1]].forEach(([v,t,c,k])=>{if(v==null)return;const x=X(v),y=top+k*27;
    s+=`<line x1="${x}" x2="${x}" y1="${y}" y2="${bot}" stroke="${c}" stroke-width="2" ${k?'':'stroke-dasharray="2 5"'} stroke-linecap="round"/>`+pill(x,y,`${t} ${nf(v,1)}`,c,x0,x1);});
  return s;}
function histo(D){
  const S=D.summary,K=S.K,c=100/K,bw=Math.max(1,Math.round(5/c)),lo=Math.max(0,Math.floor((Math.min(S.min100,S.target==null?100:S.target)-3)/10)*10);
  const W=900,H=318,L=12,R=12,Tp=88,B=46,X=v=>L+(v-lo)/(100-lo)*(W-L-R),bins=[];
  // '이상~미만' 구간. 목표 점수에서 구간이 갈리게 맞추고, 만점은 마지막 구간에 넣는다
  const tr=S.target==null?0:Math.ceil(S.target/c-1e-9)%bw;
  for(let a=tr-bw;a<K;a+=bw){const b=Math.max(0,a),z=a+bw>=K?K:a+bw-1;if(z<b||z<S.min)continue;let n=0;for(let q=b;q<=z;q++)n+=D.hist[q]||0;bins.push([b,z,n]);}
  const mx=Math.max(...bins.map(b=>b[2])),Y=n=>H-B-n/mx*(H-Tp-B);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="100점 환산 총점 분포">`,lab='';
  bins.forEach(b=>{const a=Math.max(L,X(b[0]*c)),z=X(Math.min(K,b[1]+1)*c),w=z-a-6,t=b[2]?Math.min(Y(b[2]),H-B-3):H-B,q=Math.min(8,H-B-t,w/2),hit=S.target==null||b[0]*c>=S.target-1e-9;if(w<=0)return;
    if(b[2])s+=`<path d="M${a+3} ${H-B}V${t+q}q0 ${-q} ${q} ${-q}H${a+3+w-q}q${q} 0 ${q} ${q}V${H-B}Z" fill="${hit?KEY:'#b9c8f7'}"/>`;
    s+=`<rect class="bn" data-t="${nf(b[0]*c,1)}–${nf(b[1]*c,1)}점 (원점수 ${b[0]}–${b[1]})&lt;br&gt;${n0(b[2])}명 (${pc(b[2]/S.N)})" x="${a}" y="${Tp}" width="${w+6}" height="${H-Tp-B}" fill="transparent"/>`;
    if(b[2])lab+=`<text x="${a+3+w/2}" y="${t-7}" font-size="13" text-anchor="middle" style="fill:${INK};font-weight:700;pointer-events:none;paint-order:stroke;stroke:#f6f7fc;stroke-width:4px">${n0(b[2])}</text>`;});
  s+=`<line x1="${L}" x2="${W-R}" y1="${H-B}" y2="${H-B}" stroke="#d5dbea" stroke-width="2" stroke-linecap="round"/>`;
  for(let v=lo;v<=100;v+=10)s+=`<text x="${X(v)}" y="${H-B+20}" font-size="12.5" text-anchor="${v===100?'end':v===lo?'start':'middle'}">${v}</text>`;
  return s+refs(D,X,L,W-R,14,H-B)+lab+`<text x="${(L+W-R)/2}" y="${H-5}" font-size="12.5" text-anchor="middle">총점 (100점 환산)</text></svg>`;}

const FEW=60;   // 이 인원까지는 한 명씩 점으로, 넘으면 순위 곡선으로 그린다
function people(D){return D.scores.length<=FEW?dots(D):ranks(D);}
function dots(D){
  const S=D.summary,A=D.scores,N=A.length,c=100/S.K,lab=!!D.ids,W=900,L=40,R=12,Tp=34,B=lab?Math.min(96,24+7.2*Math.max(...D.ids.map(i=>String(i).length)))+16:44,H=250+B;
  const lo=Math.max(0,Math.floor((Math.min(S.min100,S.target==null?100:S.target)-3)/10)*10),step=(W-L-R)/N,X=k=>L+(k+.5)*step,Y=v=>Tp+(100-v)/(100-lo)*(H-Tp-B),rr=Math.max(3.4,Math.min(8,step*.34));
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="응시자별 총점">`;
  const sp=100-lo>50?20:10;for(let v=Math.ceil(lo/sp)*sp;v<=100;v+=sp)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e9f3"/><text x="${L-10}" y="${Y(v)+4}" font-size="12.5" text-anchor="end">${v}</text>`;
  if(S.target!=null)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(S.target)}" y2="${Y(S.target)}" stroke="${TGT}" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>`;
  A.forEach((v,k)=>{const y=v*c,hit=S.target==null||y>=S.target-1e-9;
    s+=`<circle cx="${X(k).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="${rr}" fill="${hit?KEY:'#9db1ee'}"/><rect class="bn" data-t="${E((D.ids?E(D.ids[k]):(k+1)+'번째')+'<br>'+nf(y,1)+'점 (원점수 '+v+')')}" x="${X(k)-step/2}" y="${Tp}" width="${step}" height="${H-Tp-B}" fill="transparent"/>`;
    if(lab)s+=`<text transform="translate(${X(k)+4} ${H-B+10}) rotate(-90)" font-size="11.5" text-anchor="end">${E(D.ids[k])}</text>`;});
  if(S.target!=null)s+=pill(W-R,Y(S.target)+(S.min100<S.target?-17:17),`목표 평균 ${nf(S.target,1)}`,TGT,L,W-R);
  if(!lab){const q=[1,2,5,10].find(z=>N/z<=12);for(let k=q;k<=N;k+=q)s+=`<text x="${X(k-1)}" y="${H-B+20}" font-size="12.5" text-anchor="middle">${k}</text>`;}
  return s+`<text x="${(L+W-R)/2}" y="${H-5}" font-size="12.5" text-anchor="middle">응시자 (점수가 높은 순)</text></svg>`;}
// 인원이 많을 때: 가로축을 '상위 몇 %'로 바꾸면 100명이든 1만 명이든 같은 모양으로 읽힌다
function ranks(D){
  const S=D.summary,A=D.scores,N=A.length,c=100/S.K,W=900,L=40,R=16,Tp=34,B=46,H=330,lo=Math.max(0,Math.floor((Math.min(S.min100,S.target==null?100:S.target)-3)/10)*10);
  const X=p=>L+p*(W-L-R),Y=v=>Tp+(100-v)/(100-lo)*(H-Tp-B),at=p=>A[Math.min(N-1,Math.max(0,Math.ceil(p*N)-1))]*c,bot=H-B;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="응시자 순위별 총점 곡선">`;
  const sp=100-lo>50?20:10;for(let v=Math.ceil(lo/sp)*sp;v<=100;v+=sp)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e9f3"/><text x="${L-10}" y="${Y(v)+4}" font-size="12.5" text-anchor="end">${v}</text>`;
  const cut=S.target==null?N:S.nge,line=(a,b)=>{let d='',p=null;for(let k=a;k<b;k++){if(A[k]!==p){d+=(d?'V':`M${X(k/N).toFixed(1)} `)+Y(A[k]*c).toFixed(1);p=A[k];}if(k===b-1||A[k+1]!==p)d+='H'+X((k+1)/N).toFixed(1);}return d;};
  [[0,cut,KEY,'#dfe7fe'],[cut,N,'#9db1ee','#edf0fa']].forEach(([a,b,f,g])=>{if(b<=a)return;const d=line(a,b);s+=`<path d="${d}V${bot}H${X(a/N).toFixed(1)}Z" fill="${g}"/><path d="${d}" fill="none" stroke="${f}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>`;});
  if(S.target!=null)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(S.target)}" y2="${Y(S.target)}" stroke="${TGT}" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>`;
  for(let k=0;k<50;k++)s+=`<rect class="bn" data-t="상위 ${k*2+2}%&lt;br&gt;${nf(at((k+1)/50),1)}점 (${n0(Math.ceil((k+1)/50*N))}번째)" x="${X(k/50)}" y="${Tp}" width="${(W-L-R)/50}" height="${bot-Tp}" fill="transparent"/>`;
  [.1,.25,.5,.75,.9].forEach(p=>{const x=X(p),y=Y(at(p));s+=`<circle cx="${x}" cy="${y}" r="7" fill="#fff" stroke="${INK}" stroke-width="3" style="pointer-events:none"/><text x="${x}" y="${S.target!=null&&Math.abs(y+22-Y(S.target))<13?y-15:y+27}" font-size="15" text-anchor="middle" style="fill:${INK};font-weight:700;pointer-events:none;paint-order:stroke;stroke:#f6f7fc;stroke-width:3px">${nf(at(p),1)}</text>`;});
  if(S.target!=null)s+=pill(W-R,Y(S.target)+(S.min100<S.target?-17:17),`목표 평균 ${nf(S.target,1)}`,TGT,L,W-R);
  [0,.1,.25,.5,.75,.9,1].forEach(p=>s+=`<text x="${X(p)}" y="${bot+20}" font-size="12.5" text-anchor="${p===1?'end':p?'middle':'start'}">${p===0?'1등':p===1?n0(N)+'등':'상위 '+p*100+'%'}</text>`);
  return s+`<text x="${(L+W-R)/2}" y="${H-5}" font-size="12.5" text-anchor="middle">응시자 순위 (점수가 높은 순)</text></svg>`;}

function domchart(D){
  const S=D.summary,A=[...D.domains,{name:'전체',m100:S.m100,sd100:S.sd100,all:1}],W=900,L=170,R=26,Tp=38,rh=50,B=32,H=Tp+A.length*rh+B;
  const lo=Math.max(0,Math.floor((Math.min(...A.map(d=>d.m100-d.sd100),S.target==null?100:S.target)-3)/10)*10),X=v=>L+(Math.min(100,Math.max(lo,v))-lo)/(100-lo)*(W-L-R);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="영역별 평균과 표준편차">`,e='';
  for(let v=lo;v<=100;v+=10)s+=`<text x="${X(v)}" y="${H-B+22}" font-size="12.5" text-anchor="middle">${v}</text>`;
  A.forEach((d,k)=>{const y=Tp+(k+.5)*rh,c=d.all?INK:KEY,g=d.all?'#c9cede':'#c5d3fb',nm=d.name.length>11?d.name.slice(0,10)+'…':d.name,a=X(d.m100-d.sd100),z=X(d.m100+d.sd100);
    s+=`<text x="${L-16}" y="${y+5}" font-size="14.5" text-anchor="end" style="fill:${INK};font-weight:${d.all?700:500}">${E(nm)}</text><rect x="${L}" y="${y-11}" width="${W-L-R}" height="22" rx="11" fill="#eceff8"/><rect x="${a}" y="${y-11}" width="${Math.max(22,z-a)}" height="22" rx="11" fill="${g}"/>`;
    e+=pill(X(d.m100),y,nf(d.m100,1),c,L,W-R,13);});
  if(S.target!=null){const x=X(S.target);s+=`<line x1="${x}" x2="${x}" y1="14" y2="${H-B}" stroke="${TGT}" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>`+pill(x,14,`목표 평균 ${nf(S.target,1)}`,TGT,L,W-R);}
  return s+e+'</svg>';}

function donut(g,K){const r=58,C=2*Math.PI*r;let o=0,s='<svg viewBox="0 0 160 160" role="img" aria-label="문항 판정 구성">';const m=g.filter(n=>n).length>1?5:0;
  g.forEach((n,k)=>{if(!n)return;const l=n/K*C;s+=`<circle cx="80" cy="80" r="${r}" fill="none" stroke="${GC[k]}" stroke-width="24" stroke-dasharray="${Math.max(1,l-m)} ${C}" stroke-dashoffset="${-o-m/2}" transform="rotate(-90 80 80)"/>`;o+=l;});
  return s+`<text x="80" y="79" font-size="30" text-anchor="middle" style="fill:${INK};font-weight:800">${Math.round(g[0]/K*100)}%</text><text x="80" y="99" font-size="13" text-anchor="middle">양호</text></svg>`;}

// 선지 색: 정답은 항상 파랑, 오답은 선지 순서대로 고정. 표의 막대와 그래프 선이 같은 색을 쓴다.
const OC=['#f2683c','#12a594','#b14fc9','#d99a00','#e0457b','#64748b','#7c9a1e','#a0552d','#3aa0c4','#374151'];
function ocol(i,o){if(o.key)return[KEY,''];const k=i.opts.filter(q=>!q.key).indexOf(o);return[OC[k%OC.length],''];}
function curve(i){
  const W=230,H=136,L=34,R=12,Tp=8,B=22,X=g=>L+8+g*(W-L-R-16)/3,Y=v=>Tp+(1-v)*(H-Tp-B);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="점수 집단별 선지 선택률">`;
  [0,.5,1].forEach(v=>s+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e9f3"/><text x="${L-5}" y="${Y(v)+4}" font-size="10.5" text-anchor="end">${v*100}%</text>`);
  ['하','중하','중상','상'].forEach((t,g)=>s+=`<text x="${X(g)}" y="${H-6}" font-size="11" text-anchor="middle">${t}</text>`);
  const A=[...i.opts].filter(o=>o.key||o.p>0).sort((a,b)=>a.key-b.key);
  A.forEach(o=>{const p=o.g.map((v,g)=>v==null?null:[X(g),Y(v)]).filter(Boolean),[c,d]=ocol(i,o);if(!p.length)return;
    s+=`<polyline points="${p.map(q=>q.map(z=>z.toFixed(1)).join(',')).join(' ')}" fill="none" stroke="${c}" stroke-width="${o.key?3.6:2.2}" stroke-linecap="round" stroke-linejoin="round"/>`;
    if(o.key)p.forEach(q=>s+=`<circle cx="${q[0]}" cy="${q[1]}" r="4" fill="#fff" stroke="${c}" stroke-width="2.6"/>`);});
  return `<div class="clg cg">${i.opts.filter(o=>A.includes(o)).map(o=>{const[c,d]=ocol(i,o);return`<span><svg viewBox="0 0 18 8"><line x1="3" x2="15" y1="4" y2="4" stroke="${c}" stroke-width="${o.key?6:4}" stroke-linecap="round"/></svg>${E(o.o)}번${o.key?' 정답':''}</span>`;}).join('')}</div>`+s+'</svg>';}

function card(i,D){
  return`<article class="card" id="it${i.no}"><header><b>${E(label(i))}</b>${tag(i.grade)}<span class="s">정답 ${E(i.key)} · 정답률 ${pc(i.p)} · 변별도 ${nf(i.r,3)}</span></header>
  ${i.flags.length?'<ul>'+i.flags.map(f=>`<li><b>${E(f[1])}</b> ${E(f[2])}</li>`).join('')+'</ul>':''}
  <div class="in${D.irt&&D.irt.on?' w':''}"><table><thead><tr><th class="m">선지</th><th class="l" style="width:32%">선택률</th><th></th><th>상위</th><th>하위</th><th>상관</th></tr></thead><tbody>
  ${i.opts.map(o=>`<tr><td class="m ${o.key?'k':''}">${E(o.o)}</td><td class="l" style="min-width:0"><i class="bar" style="width:${(o.p*100).toFixed(1)}%;background:${ocol(i,o)[0]}"></i></td><td>${pc(o.p)}</td><td>${pc(o.hi,0)}</td><td>${pc(o.lo,0)}</td><td>${nf(o.r)}</td></tr>`).join('')}
  </tbody></table>${duo(i,D)}</div></article>`;}
// 문항이 들어 있는 대표 척도에서 IRT 결과를 찾는다. 전체 척도를 쓰기 어려우면 영역 척도를 쓴다
function irtOf(D,no){const Q=D.irt;if(!Q||!Q.on)return null;let ex='';for(const s of (Q.first?Q.scales.slice(1):Q.scales.slice(0,1))){if(s.ok)for(const i of s.items)if(i.no===no)return{s,i};const x=s.excluded.find(q=>q[0]===no);if(x)ex=x[1];else if(!s.ok&&D.items[no-1].domain===s.name)ex='척도 분석 불가';}return{ex};}
function duo(i,D){const q=irtOf(D,i.no);if(!q)return`<div>${curve(i)}</div>`;const nm=E(label(i));
  return`<div class="duo"><div><h4>점수 집단별 선택률 <small>CTT</small></h4>${curve(i)}</div><div><h4>문항반응곡선 <small>IRT</small></h4>${q.i?`<div class="clg"><span>난이도(b) ${nf(q.i.b)}</span>${D.irt.model==='2PL'?`<span>변별도(a) ${nf(q.i.a)}</span>`:''}<span class="${q.i.mis?'bad':q.i.over?'ovr':''}">${E(q.i.notes.join(', ')||'모형과 잘 맞음')}</span></div>${icc(q.s,q.i,nm,230,136,10.5)}`:`<p class="cap">IRT 계산에서 뺀 문항입니다${q.ex?`(${E(q.ex)})`:''}.</p>`}</div></div>`;}

// ---- 문항반응이론(IRT)
const IL=['가정에 맞음','참고용','사용 주의'];
function wright(s){const W=440,H=290,L=8,R=8,T=26,B=42,n=s.hist,m=Array(16).fill(0),X=v=>L+(v+4)/8*(W-L-R);s.items.forEach(i=>m[Math.min(15,Math.max(0,Math.floor((i.b+4)/.5)))]++);
  const z=T+(H-T-B-32)*.55,f1=(z-T-4)/Math.max(...n),f2=(H-B-30-z)/Math.max(...m),u=(W-L-R)/16;let o=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="응시자 능력과 문항 난이도의 분포">`;
  for(let k=0;k<16;k++){const x=X(k/2-4),t=`${nf(k/2-4,1)} ~ ${nf(k/2-3.5,1)}`;
    if(n[k])o+=`<rect class="bn" data-t="능력 ${t}&lt;br&gt;응시자 ${n0(n[k])}명" x="${x+1.5}" y="${z-n[k]*f1}" width="${u-3}" height="${n[k]*f1}" rx="3" fill="${KEY}"/>`+(n[k]*f1>0?`<text x="${x+u/2}" y="${z-n[k]*f1-4}" font-size="10" text-anchor="middle">${n0(n[k])}</text>`:'');
    if(m[k])o+=`<rect class="bn" data-t="난이도 ${t}&lt;br&gt;${m[k]}문항" x="${x+1.5}" y="${z}" width="${u-3}" height="${m[k]*f2}" rx="3" fill="#f2683c"/><text x="${x+u/2}" y="${z+m[k]*f2+11}" font-size="10" text-anchor="middle">${m[k]}</text>`;}
  for(let v=-4;v<=4;v+=2)o+=`<text x="${X(v)}" y="${H-B+18}" font-size="11.5" text-anchor="${v===-4?'start':v===4?'end':'middle'}">${v}</text>`;
  return o+`<line x1="${L}" x2="${W-R}" y1="${z}" y2="${z}" stroke="#b4bdd3"/><text x="${L}" y="14" font-size="12" style="fill:${KEY};font-weight:700">응시자(명)</text><text x="${L}" y="${H-B-2}" font-size="12" style="fill:#b8431c;font-weight:700">문항(개)</text><text x="${W/2}" y="${H-5}" font-size="11.5" text-anchor="middle">능력(θ)과 난이도(b). 양 끝 칸은 그 밖의 값을 포함합니다</text></svg>`;}
function infoc(D,s){const W=440,H=290,L=34,R=8,T=14,B=42,mx=Math.max(...s.info),st=[.2,.5,1,2,5,10,20,50,100].find(q=>mx/q<=5)||1000,top=st*Math.max(1,Math.ceil(mx/st)),X=v=>L+(v+4)/8*(W-L-R),Y=v=>T+(1-v/top)*(H-T-B),p=D.irt.grid.map((g,k)=>X(g).toFixed(1)+' '+Y(s.info[k]).toFixed(1)).join('L');
  let o=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="검사정보함수">`;for(let k=0;k*st<=top+1e-9;k++)o+=`<line x1="${L}" x2="${W-R}" y1="${Y(k*st)}" y2="${Y(k*st)}" stroke="${k?'#e6e9f3':'#b4bdd3'}"/><text x="${L-6}" y="${Y(k*st)+4}" font-size="11.5" text-anchor="end">${+(k*st).toFixed(1)}</text>`;
  o+=`<path d="M${p}L${X(4)} ${Y(0)}L${X(-4)} ${Y(0)}Z" fill="#dfe7fe"/><path d="M${p}" fill="none" stroke="${KEY}" stroke-width="3.5" stroke-linecap="round"/>`;
  for(let v=-4;v<=4;v+=2)o+=`<text x="${X(v)}" y="${H-B+18}" font-size="11.5" text-anchor="${v===4?'end':'middle'}">${v}</text>`;
  const u=(W-L-R)/40;D.irt.grid.forEach((g,k)=>o+=`<rect class="bn" data-t="능력 ${nf(g,1)}&lt;br&gt;정보량 ${nf(s.info[k])}, 표준오차 ${nf(1/Math.sqrt(s.info[k]+1))}" x="${X(g)-u/2}" y="${T}" width="${u}" height="${H-T-B}" fill="transparent"/>`);
  return o+`<text x="${(L+W-R)/2}" y="${H-5}" font-size="11.5" text-anchor="middle">능력(θ)</text></svg>`;}
// 능력과 백분위: 곡선에서 능력(θ)에 해당하는 백분위를 읽는다
function pctc(D,s){const W=440,H=250,L=34,R=10,T=14,B=42,X=v=>L+(Math.min(4,Math.max(-4,v))+4)/8*(W-L-R),Y=v=>T+(1-v/100)*(H-T-B),g=D.irt.grid;
  let o=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="능력에 따른 백분위">`;[0,25,50,75,100].forEach(v=>o+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v?'#e6e9f3':'#b4bdd3'}"/><text x="${L-6}" y="${Y(v)+4}" font-size="11.5" text-anchor="end">${v}</text>`);
  o+=`<path d="M${g.map((v,k)=>X(v).toFixed(1)+' '+Y(s.cdf[k]).toFixed(1)).join('L')}" fill="none" stroke="${KEY}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>`;
  s.pct.filter(p=>[10,25,50,75,90].includes(p[0])).forEach(p=>o+=`<circle class="bn" data-t="백분위 ${p[0]}&lt;br&gt;능력 ${nf(p[1])}" cx="${X(p[1])}" cy="${Y(p[0])}" r="6" fill="#fff" stroke="${INK}" stroke-width="2.6"/><text x="${X(p[1])+11}" y="${Y(p[0])+13}" font-size="12.5" style="fill:${INK};font-weight:700">${nf(p[1])}</text>`);
  for(let v=-4;v<=4;v+=2)o+=`<text x="${X(v)}" y="${H-B+18}" font-size="11.5" text-anchor="${v===4?'end':'middle'}">${v}</text>`;
  return o+`<text x="${(L+W-R)/2}" y="${H-5}" font-size="11.5" text-anchor="middle">능력(θ)</text></svg>`;}
function pctt(s){const e=t=>s.items.reduce((a,i)=>a+1/(1+Math.exp(-i.a*(t-i.b))),0)/s.items.length;
  return`<table><thead><tr><th>백분위</th><th class="l">뜻</th><th>능력(θ)</th><th>예상 정답률</th></tr></thead><tbody>${[...s.pct].reverse().map(p=>`<tr><td><b>${p[0]}</b></td><td class="l">${p[0]===50?'가운데':p[0]>50?`상위 ${100-p[0]}%`:`하위 ${p[0]}%`}</td><td>${nf(p[1])}</td><td>${pc(e(p[1]))}</td></tr>`).join('')}</tbody></table>`;}
// 응시자별 능력수준. 보고서에 이름을 넣도록 설정했을 때만 나온다
function whoSec(D){if(!D.ids)return'';const N=D.scores.length,c=100/D.summary.K,Q=D.irt&&D.irt.on?D.irt:null,ks=Q&&Q.who?(Q.first?Object.keys(Q.who).filter(k=>k!=='0'):['0']):[],cut=!!Q&&ks.some(k=>Q.scales[k].excluded.length),raw=!Q||Q.first||Q.model==='2PL'||cut;
  const m={};D.scores.forEach(v=>m[v]=(m[v]||0)+1);const pr={};D.scores.forEach((v,k)=>{if(pr[v]==null)pr[v]=(N-k-m[v]/2)/N*100;});
  const bar=v=>`<td class="pb2"><i style="width:${v}%"></i></td><td><b>${nf(v,1)}</b></td>`;
  return h2('user','응시자별 능력수준',N>FEW?'off':'')+`<p class="lead">백분위는 이 시험 응시자 가운데 자기보다 낮은 사람의 비율입니다. 백분위 90이면 응시자의 90%보다 높다는 뜻입니다. 점수가 같은 사람은 절반만 낮은 것으로 셉니다.${cut?' IRT 계산에서 뺀 문항이 있어 총점이 같아도 능력은 다를 수 있습니다.':''}</p>
  <div class="tw"><table><thead><tr><th class="m">응시자</th><th>총점(100점)</th>${raw?'<th colspan="2">총점 백분위</th>':''}${ks.map(k=>{const n=Q.scales.length>1?E(Q.scales[k].name)+' ':'';return`<th>${n}능력(θ)</th><th colspan="2">${n}백분위</th>`;}).join('')}</tr></thead><tbody>${D.ids.map((d,r)=>`<tr><td class="m">${E(d)}</td><td>${nf(D.scores[r]*c,1)}</td>${raw?bar(pr[D.scores[r]]):''}${ks.map(k=>`<td>${nf(Q.who[k][r][0])}</td>${bar(Q.who[k][r][1])}`).join('')}</tr>`).join('')}</tbody></table></div>`;}
// 문항반응곡선: 선은 모형, 점은 능력 집단별 실제 정답률. 어긋난 문항은 둘 사이를 빨간 선으로 잇는다
function icc(s,i,nm,W=180,H=118,f=9){const L=f*2.7,R=6,T=6,B=f*2,X=v=>L+(Math.min(4,Math.max(-4,v))+4)/8*(W-L-R),Y=v=>T+(1-v)*(H-T-B),P=t=>1/(1+Math.exp(-i.a*(t-i.b)));let d='',o=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${nm} 문항반응곡선">`;
  [0,.5,1].forEach(v=>o+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#dfe3ef"/><text x="${L-4}" y="${Y(v)+3.5}" font-size="${f}" text-anchor="end">${v*100}</text>`);
  [-4,-2,0,2,4].forEach(v=>o+=`<text x="${X(v)}" y="${H-5}" font-size="${f}" text-anchor="middle">${v}</text>`);
  for(let k=0;k<=40;k++)d+=(k?'L':'M')+X(k/5-4).toFixed(1)+' '+Y(P(k/5-4)).toFixed(1);
  if(i.mis)s.group.forEach((g,k)=>o+=`<line x1="${X(g).toFixed(1)}" x2="${X(g).toFixed(1)}" y1="${Y(i.obs[k]).toFixed(1)}" y2="${Y(P(g)).toFixed(1)}" stroke="${GC[2]}" stroke-width="2"/>`);
  o+=`<path d="${d}" fill="none" stroke="${KEY}" stroke-width="2.4" stroke-linecap="round"/>`;
  s.group.forEach((g,k)=>o+=`<circle class="bn" data-t="능력 ${nf(g)} 집단&lt;br&gt;실제 ${pc(i.obs[k])}, 모형 ${pc(P(g))}" cx="${X(g).toFixed(1)}" cy="${Y(i.obs[k]).toFixed(1)}" r="3" fill="#fff" stroke="${i.mis?GC[2]:INK}" stroke-width="1.6"/>`);
  return o+'</svg>';}
function curves(D,s){const n=s.nmis,C=D.irt.crit,two=D.irt.model==='2PL',ov=s.nover;return`<h3 class="ph">문항반응곡선</h3><p class="lead">파란 선은 모형이 예상한 정답률, 점은 응시자를 능력 순으로 ${s.group.length}개 집단으로 나눈 실제 정답률입니다. 곡선이 가파를수록 능력을 잘 구분하고, 오른쪽에 있을수록 어렵습니다. ${n?`<b style="color:#a81c3f">붉은 칸 ${n}문항</b>은 실제 정답률이 모형과 어긋납니다. 붉은 선이 그 차이입니다.`:'모형과 뚜렷하게 어긋난 문항은 없습니다.'}${ov?` <b style="color:#2350c8">푸른 칸 ${ov}문항</b>은 모형보다 변별이 높은 문항으로, 문제로 보지 않습니다.`:''}</p>
  <div class="icw">${n?`<div class="flt"><div class="seg" role="group" aria-label="곡선 고르기"><button type="button" data-c="0" aria-pressed="true">전체 ${s.items.length}</button><button type="button" data-c="1" aria-pressed="false">어긋난 문항 ${n}</button></div></div>`:''}
  <div class="icc">${s.items.map(i=>{const nm=E(label(D.items[i.no-1]));return`<figure class="${i.mis?'mis':i.over?'ov':''}" data-i="${i.no}"><figcaption><b>${nm}</b><span>${two?`a ${nf(i.a)} · `:''}b ${nf(i.b)}</span></figcaption>${icc(s,i,nm)}</figure>`;}).join('')}</div></div>
  ${n?`<p class="cap" style="margin:8px 0 14px">어긋난 문항은 S-X² 적합도의 p값이 ${C.px} 미만이고 정답률 차이가 평균 ${nf(C.gap*100,0)}%p 이상인 문항입니다. ${two?'':'Rasch는 변별도를 모두 같다고 보므로, ‘변별 낮음’은 능력이 올라도 정답률이 덜 오르는 문항입니다. '}문항을 누르면 상세 분석으로 이동합니다.</p>`:''}`;}
function irtSec(D){const Q=D.irt;if(!Q||!Q.on)return'';const nm=n=>E(D.items[n-1].name),two=Q.model==='2PL',all=Q.scales,show=Q.first===0?[all[0]]:all.slice(1).filter(s=>s.ok),lv=s=>s.level==null?'–':`<span class="tag g${s.level}">${IL[s.level]}</span>`;
  const row=(s,i)=>`<tr><td class="m">${nm(i.no)}</td><td>${pc(i.p)}</td>${two?`<td>${nf(i.a)}</td><td>${nf(i.sa)}</td>`:''}<td>${nf(i.b)}</td><td>${nf(i.sb)}</td><td class="l">${E(i.notes.join(', '))}</td></tr>`;
  const one=s=>`<section class="dg">${h3('irt'+s.name,`${E(s.name)}<small>${s.k}문항</small>${lv(s)}`)}<div class="gb"><p class="lead">${s.msg.map(E).join(' ')}${two?'':` 모든 문항의 변별도(a)는 ${nf(s.items[0].a)}로 같습니다.`}${s.excluded.length?` 계산에서 뺀 문항은 ${s.excluded.map(x=>`${nm(x[0])}(${E(x[1])})`).join(', ')}입니다.`:''}${s.dep.length?` 의존이 의심되는 쌍: ${s.dep.slice(0,6).map(x=>`${nm(x[0])}–${nm(x[1])}`).join(', ')}${s.ndep>6?` 외 ${s.ndep-6}개`:''}.`:''}</p>
  <div class="irt2 nb"><div class="panel"><h3 class="ph">응시자 능력과 문항 난이도</h3>${wright(s)}</div><div class="panel"><h3 class="ph">검사정보함수</h3>${infoc(D,s)}</div></div>
  <div class="irt2 nb"><div class="panel"><h3 class="ph">능력과 백분위</h3>${pctc(D,s)}</div><div class="panel"><h3 class="ph">백분위별 능력수준</h3>${pctt(s)}<p class="cap" style="margin-top:8px">백분위는 이 시험 응시자 가운데 자기보다 낮은 사람의 비율입니다. 예상 정답률은 그 능력에서 이 척도의 문항을 맞힐 평균 확률입니다.</p></div></div>
  ${curves(D,s)}
  <div class="tw"><table><thead><tr><th class="m">문항</th><th>정답률</th>${two?'<th>변별도(a)</th><th>표준오차</th>':''}<th>난이도(b)</th><th>표준오차</th><th class="l">비고</th></tr></thead><tbody>${s.items.map(i=>row(s,i)).join('')}</tbody></table></div></div></section>`;
  return`${h2('layers','문항반응이론(IRT) 분석')}<p class="lead">${Q.label} 모형으로 응시자 능력과 문항 난이도를 같은 척도에 놓고 추정했습니다.${two?'':' 모든 문항의 변별도를 같다고 보므로, 계산에 넣은 문항에서 맞힌 개수가 같으면 능력도 같습니다.'} 능력은 평균 0, 표준편차 1을 기준으로 하며, 척도가 다르면 숫자를 서로 비교할 수 없습니다. 이 결과는 문항 양호도 판정에 쓰지 않았습니다.${Q.notes.length?' '+Q.notes.map(E).join(' '):''}</p>
  <div class="tw"><table><thead><tr><th class="l">척도</th><th>문항 수</th><th class="m">가정 점검</th><th>RMSEA</th><th>CFI</th><th>능력 추정 신뢰도</th><th>의존 의심 쌍</th><th>어긋난 문항</th></tr></thead><tbody>${all.map(s=>`<tr><td class="l">${E(s.name)}</td><td>${s.k}</td>${s.ok?`<td class="m">${lv(s)}</td><td>${nf(s.rmsea,3)}</td><td>${nf(s.cfi,3)}</td><td>${nf(s.rel,3)}</td><td>${s.ndep}</td><td>${s.nmis}</td>`:`<td class="l" colspan="6">${E(s.why)}</td>`}</tr>`).join('')}</tbody></table></div>
  <p class="cap" style="margin-top:8px">가정 점검은 문항들이 하나의 능력을 재는지 확인합니다. RMSEA ${nf(Q.crit.ok[0])} 이하이고 CFI ${nf(Q.crit.ok[1])} 이상이면 ‘가정에 맞음’, RMSEA ${nf(Q.crit.bad[0])} 초과이거나 CFI ${nf(Q.crit.bad[1])} 미만이면 ‘사용 주의’입니다.${show[0]!==all[0]?' 전체를 한 척도로 보기 어려워 아래에는 영역별 결과만 실었습니다.':''}</p>${show.map(one).join('')}`;}

// 절 접기와 목차. 제목(h2)부터 다음 제목 앞까지를 한 절로 묶는다
const aria=s=>s.querySelector('.tg').setAttribute('aria-expanded',String(!s.classList.contains('off')));
function fold(el){const nav=el.querySelector('.toc'),A=[];
  el.querySelectorAll(':scope>h2').forEach(h=>{const s=document.createElement('section'),b=document.createElement('div');s.className='sec '+h.className;h.className='';b.className='bd';h.before(s);let n=h.nextSibling;s.append(h,b);
    while(n&&!(n.nodeType===1&&(n.tagName==='H2'||n.classList.contains('tip')))){const x=n.nextSibling;b.append(n);n=x;}A.push(s);});
  nav.innerHTML=`<div class="th"><b>목차</b><span><button type="button" data-a="1">모두 펼치기</button><button type="button" data-a="0">모두 접기</button></span></div><ol>${A.map((s,k)=>`<li><button type="button" data-s="${k}">${s.querySelector('.tt').innerHTML}</button></li>`).join('')}</ol><p class="cap">제목을 누르면 접히고, 접은 절은 인쇄하지 않습니다. <label><input type="checkbox" checked> 인쇄할 때 절마다 새 쪽에서 시작</label></p>`;
  const L=[...nav.querySelectorAll('[data-s]')],set=(s,on)=>{s.classList.toggle('off',!on);aria(s);const l=L[A.indexOf(s)];l.classList.toggle('off',!on);l.title=on?'':'접혀 있음';let f=1;A.forEach(x=>{const o=x.classList.contains('off');x.classList.toggle('fst',!o&&!!f);if(!o)f=0;});};
  A.forEach(s=>{set(s,!s.classList.contains('off'));s.querySelector('.tg').onclick=()=>set(s,s.classList.contains('off'));});
  L.forEach((b,k)=>b.onclick=()=>{set(A[k],true);A[k].scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});});
  nav.querySelectorAll('[data-a]').forEach(b=>b.onclick=()=>{const on=b.dataset.a==='1';A.forEach(s=>set(s,on));if(on)el.querySelectorAll('.dg.off').forEach(g=>g.querySelector('.tg').click());});
  const c=nav.querySelector('input'),pg=()=>el.classList.toggle('pg',c.checked);c.onchange=pg;pg();
  el.querySelectorAll('.dg').forEach(aria);
  return{open:s=>set(s,true),item:A.find(s=>s.classList.contains('it'))};}

window.renderReport=function(el,D,opt={}){
  const S=D.summary,T=D.T,it=D.items,dom=D.domains.length>0,g=S.grades,bad=it.filter(i=>i.grade),key=it.filter(i=>i.flags.some(f=>f[1]==='정답 점검'));
  const av=S.alpha==null?'':S.alpha>=.9?'매우 높은 편':S.alpha>=.8?'높은 편':S.alpha>=.7?'무난한 수준':'낮은 편';
  const verdict=`${S.K}문항 중 ${g[0]}문항이 양호하고, ${g[2]?`${g[2]}문항은 내용 검토가 필요합니다.`:g[1]?`${g[1]}문항은 주의해서 볼 필요가 있습니다.`:'점검할 문항은 없습니다.'}`;
  const oth=it.some(i=>i.other>.0005),df=S.target==null?0:+(S.m100-S.target).toFixed(1);
  const head=S.target==null?`평균은 100점 만점에 ${nf(S.m100,1)}점입니다.`:`실제 평균은 ${nf(S.m100,1)}점으로, 목표 ${nf(S.target,1)}점${df?`보다 ${nf(Math.abs(df),1)}점 ${df>0?'높습니다':'낮습니다'}`:'과 같습니다'}.`;
  const inn=S.target!=null&&S.ci[0]<=S.target&&S.target<=S.ci[1];
  const note=S.target==null?'':inn?`평균의 95% 신뢰구간(${nf(S.ci[0],1)}–${nf(S.ci[1],1)}점)에 목표가 들어 있어, 목표한 난이도에서 벗어났다고 보기 어렵습니다.`:`평균의 95% 신뢰구간(${nf(S.ci[0],1)}–${nf(S.ci[1],1)}점)이 목표를 벗어나, 목표보다 ${df>0?'쉽게':'어렵게'} 출제된 것으로 보입니다.`;
  const ths=c=>c.map(x=>`<th class="${x[1]||''}">${x[0]}</th>`).join('');
  const crit=[['정답 점검',2,'오답 선지를 상위 27% 집단이 정답보다 많이 고르거나, 오답 선지의 총점 상관이 정답보다 높으면서 우연 수준('+nf(S.rsig,3)+')을 넘음'],['변별도 판단 보류',1,`오답자(또는 정답자)가 5명 미만이면서 변별도가 ${nf(T.r_warn)} 미만이거나 계산할 수 없음`],['변별도',2,`${nf(T.r_low)} 미만`],['변별도',1,`${nf(T.r_low)} 이상 ${nf(T.r_warn)} 미만`],['정답률',2,`${pc(T.p_low,0)} 미만`],['정답률',1,`${pc(T.p_low,0)} 이상 ${pc(T.p_warn,0)} 미만, 또는 ${pc(T.p_high,0)} 초과`],['신뢰도 저해',1,`문항 제거 시 신뢰도가 ${nf((S.alpha||0)+T.alpha_k/S.K,4)} 초과 (전체 신뢰도 + ${T.alpha_k}/문항 수)`],['무응답',1,`${pc(T.omit,0)} 초과`],['양호',0,'위 조건에 하나도 해당하지 않음']];
  const tiles=a=>a.map(i=>`<button type="button" class="g${i.grade}" data-i="${i.no}" aria-label="${E(label(i))} ${GN[i.grade]}, 변별도 ${nf(i.r,3)}"><b>${E(i.name)}</b><small>${nf(i.r,3)}</small></button>`).join('');
  el.innerHTML=`
  ${opt.standalone?'<button class="printbtn" type="button">인쇄 · PDF 저장</button>':''}
  <h1>${E(D.title)}</h1><p class="meta">응시자 ${n0(S.N)}명 · ${S.K}문항 · 선지 ${S.opts}개${S.excluded?` · 전체 무응답 ${n0(S.excluded)}명 제외`:''}${D.source?' · '+E(D.source):''}</p>
  <section class="verdict"><p class="big">${head}</p>${note?`<p class="note">${note}</p>`:''}
  ${S.target!=null?`<div class="cmp"><div class="trk"><i style="width:${S.m100}%"></i><u style="left:${S.target}%"></u></div><div class="cl"><span><i class="k1"></i>실제 평균 <b>${nf(S.m100,1)}점</b></span><span><i class="k2"></i>목표 평균 <b>${nf(S.target,1)}점</b></span><span class="chip">${df>0?'+':''}${nf(df,1)}점</span></div></div>`:''}</section>
  <div class="stats">
  <div><span>표준편차</span><b>${nf(S.sd100,1)}</b><em>원점수 ${nf(S.sd,1)}</em></div><div><span>최저–최고</span><b>${nf(S.min100,1)}–${nf(S.max100,1)}</b><em>원점수 ${S.min}–${S.max}</em></div>
  <div><span>중앙값</span><b>${nf(S.med100,1)}</b><em>원점수 ${nf(S.median,S.median%1?1:0)}</em></div>${S.target!=null?`<div><span>목표 이상 응시자</span><b>${n0(S.nge)}명</b><em>전체의 ${pc(S.nge/S.N)}</em></div>`:''}
  <div><span>신뢰도 (α)</span><b>${nf(S.alpha,3)}</b><em>${av}, 측정오차 ±${S.sem==null?'–':nf(S.sem*100/S.K,1)}점</em></div></div>
  <p class="cap" style="margin-top:12px">점수는 문항당 배점을 같게 보고 100점 만점으로 환산했습니다. 원점수 만점은 ${S.K}점입니다.</p>
  <nav class="toc" aria-label="목차"></nav>
  ${h2('bars','응시자 점수분포','j')}<p class="lead">막대 위 숫자는 인원수입니다.${S.target!=null?' 진한 막대는 목표 평균 이상, 옅은 막대는 미만입니다.':''}</p><div class="fit panel">${histo(D)}</div>
  <div class="nb"><h3 class="ph">${S.N<=FEW?'응시자별 점수':'응시자 순위별 점수'}</h3><p class="lead">${S.N<=FEW?'점 하나가 응시자 한 명입니다.'+(S.target!=null?' 진한 점은 목표 평균 이상, 옅은 점은 미만입니다.':''):'응시자를 점수가 높은 순으로 세웠을 때 상위 몇 %가 몇 점인지 보여줍니다.'+(S.target!=null?` 진한 구간이 목표 평균 이상으로, 상위 ${pc(S.nge/S.N)}입니다.`:'')}</p><div class="fit panel">${people(D)}</div></div>
  ${dom?`${h2('layers','영역별 평균과 표준편차')}<p class="lead">숫자는 영역 평균, 옅은 띠는 평균에서 표준편차 1배 범위입니다. 100점 만점으로 환산했습니다.</p><div class="panel">${domchart(D)}</div>
  <div class="tw" style="margin-top:14px"><table><thead><tr>${ths([['영역','l'],['문항 수'],['평균'],['표준편차'],...(S.target!=null?[['목표와의 차이']]:[]),['원점수 평균'],['원점수 표준편차'],['신뢰도']])}</tr></thead><tbody>${[...D.domains,{name:'전체',k:S.K,m100:S.m100,sd100:S.sd100,mean:S.mean,sd:S.sd,alpha:S.alpha,all:1}].map(d=>`<tr${d.all?' class="tot"':''}><td class="l">${E(d.name)}</td><td>${d.k}</td><td><b>${nf(d.m100,1)}</b></td><td><b>${nf(d.sd100,1)}</b></td>${S.target!=null?`<td>${sg(d.m100-S.target)}</td>`:''}<td>${nf(d.mean,1)}</td><td>${nf(d.sd,1)}</td><td>${nf(d.alpha,3)}</td></tr>`).join('')}</tbody></table></div>`:''}
  ${whoSec(D)}
  ${h2('check','문항 양호도')}<p class="lead">${verdict}</p>
  <div class="panel sum"><div class="dn">${donut(g,S.K)}</div><div><div class="lg">${g.map((n,k)=>`<span>${mk(k)}${GN[k]} <b>${n}문항</b> (${pc(n/S.K,0)})</span>`).join('')}</div>
  ${dom?`<div class="ds">${D.domains.map(d=>`<span>${E(d.name)}</span><div class="stack">${d.n.map((n,k)=>n?`<i style="flex:${n};background:${GC[k]}" title="${GN[k]} ${n}"></i>`:'').join('')}</div><b>${d.n[0]} / ${d.k}</b>`).join('')}</div><p class="cap">오른쪽 숫자는 양호 문항 수 / 전체 문항 수입니다.</p>`:`<div class="stack">${g.map((n,k)=>n?`<i style="flex:${n};background:${GC[k]}"></i>`:'').join('')}</div>`}</div></div>
  ${key.length?`<p><b>정답표를 먼저 확인할 문항:</b> ${key.map(i=>E(label(i))).join(', ')}</p>`:''}${S.N<100?`<p>응시자가 ${S.N}명이라 문항 지표가 불안정합니다. 100명 미만이면 판정을 참고용으로만 보세요.</p>`:''}
  <p class="lead" style="margin-top:14px">문항번호 아래 숫자는 변별도입니다. 문항을 누르면 상세 분석으로 이동합니다. 평균 변별도는 ${nf(S.r)}입니다.</p>
  <div class="map">${dom?D.domains.map(d=>`<h3>${E(d.name)} <span style="font-weight:400">양호 ${d.n[0]}, 주의 ${d.n[1]}, 검토 ${d.n[2]}</span></h3>`+tiles(it.filter(i=>i.domain===d.name))).join(''):tiles(it)}</div>
  ${h2('dots','난이도와 변별도','j')}<div class="nb"><p class="lead">오른쪽 위로 갈수록 쉽고 변별이 잘 되는 문항입니다. 점검 대상에는 문항번호를 표시했습니다.</p>
  <div class="panel">${scatter(D)}</div></div>
  ${h2('card','문항별 상세 분석','it')}<p class="lead">정답 선택률은 점수가 높은 집단으로 갈수록 올라가야 정상입니다. 오답이 함께 올라가면 정답과 선지를 확인하세요. ${D.irt&&D.irt.on?'왼쪽 그래프는 점수 집단별 선택률(CTT), 오른쪽은 문항반응곡선(IRT)입니다. 문항반응곡선의 점이 선에 가까울수록 모형에 맞습니다. ':'그래프는 점수 집단별 선택률입니다. '}선과 막대의 색이 같으면 같은 선지입니다. 상위·하위는 총점 상위 27%와 하위 27% 집단의 선택률, 상관은 총점과의 상관입니다.</p>
  <div class="flt"><div class="seg" role="group" aria-label="점검 여부"><button type="button" data-f="1" aria-pressed="true">점검 대상 ${bad.length}</button><button type="button" data-f="0" aria-pressed="false">전체 ${S.K}</button></div>
  ${dom?`<div class="chips" role="group" aria-label="영역">${[['','전체 영역'],...D.domains.map(d=>[d.name,d.name])].map((x,k)=>`<button type="button" data-d="${E(x[0])}" aria-pressed="${!k}">${E(x[1])}<em></em></button>`).join('')}</div>`:''}</div>
  <div class="dt"></div>
  ${h2('table','문항분석표')}<p class="lead">색은 판정 기준에 걸린 값입니다. 초록 칸은 변별도 ${nf(T.r_good)} 이상입니다.</p>
  <div class="tw"><table><thead><tr>${ths([['문항','m'],...(dom?[['영역','l']]:[]),['정답','m'],['판정','m'],['정답률'],['변별도'],['교정<br>변별도'],...(dom?[['영역<br>상관']]:[]),['상하위<br>차이'],['제거 시<br>신뢰도'],['무응답'],['점검 사유','l']])}</tr></thead><tbody>
  ${it.map(i=>`<tr class="go" data-i="${i.no}"><td class="m">${E(i.name)}</td>${dom?`<td class="l">${E(i.domain)}</td>`:''}<td class="m">${E(i.key)}</td><td class="m">${tag(i.grade)}</td><td class="${cls.p(i.p,T)}">${pc(i.p)}</td><td class="${i.flags.some(f=>f[1]==='변별도 판단 보류')?'hi1':cls.r(i.r,T)}">${nf(i.r,3)}</td><td>${nf(i.rc,3)}</td>${dom?`<td>${nf(i.rd)}</td>`:''}<td>${nf(i.D)}</td><td class="${i.aid!=null&&S.alpha!=null&&i.aid>S.alpha+T.alpha_k/S.K?'hi1':''}">${nf(i.aid,3)}</td><td class="${i.omit>T.omit?'hi1':''}">${pc(i.omit)}</td><td class="l">${E(i.flags.map(f=>f[1]).join(', '))}</td></tr>`).join('')}</tbody></table></div>
  ${h2('table','선지 반응분포')}<p class="lead">파란 칸이 정답입니다. 빨간 칸은 ‘정답 점검’에 걸린 오답입니다.</p>
  <div class="tw"><table><thead><tr><th class="m" rowspan="2">문항</th><th class="m" colspan="${D.options.length}">선택률</th><th class="m" colspan="${D.options.length}">총점 상관</th><th rowspan="2">중복<br>마킹</th><th rowspan="2">무응답</th>${oth?'<th rowspan="2">기타</th>':''}</tr><tr>${ths([...D.options,...D.options].map(o=>[E(o)+'번']))}</tr></thead><tbody>
  ${it.map((i,x)=>{const c=o=>o.key?'k':o.rev?'hi2':'';return`${dom&&(!x||it[x-1].domain!==i.domain)?`<tr class="gr"><td class="l" colspan="${D.options.length*2+3+(oth?1:0)}">${E(i.domain)}</td></tr>`:''}<tr class="go" data-i="${i.no}"><td class="m">${E(i.name)}</td>${i.opts.map(o=>`<td class="${c(o)}">${pc(o.p)}</td>`).join('')}${i.opts.map(o=>`<td class="${c(o)}">${nf(o.r)}</td>`).join('')}<td>${pc(i.multi)}</td><td>${pc(i.omit)}</td>${oth?`<td>${pc(i.other)}</td>`:''}</tr>`}).join('')}</tbody></table></div>
  ${irtSec(D)}
  ${h2('info','분석 절차')}<p class="lead">고전검사이론(CTT)에 따라 아래 순서로 계산했습니다.${D.irt&&D.irt.on?' IRT는 같은 채점 결과로 따로 추정했습니다.':''}</p>
  <ol class="steps">${[['자료 정리',`빈칸과 0은 무응답, 두 개 이상 표시한 답은 중복 마킹으로 처리했습니다.${S.excluded?` 전체 무응답 ${n0(S.excluded)}명은 제외했습니다.`:''}`],['채점','정답표와 비교해 맞으면 1, 틀리거나 무응답이면 0으로 채점하고 더해 총점을 구했습니다.'],['점수 요약','총점을 100점 만점으로 환산하고 평균, 표준편차(n−1), 평균의 95% 신뢰구간(t분포)을 구했습니다.'],['문항 지표','문항마다 정답률(난이도)과 문항-총점 상관(변별도), 상위 27%와 하위 27% 집단의 정답률 차이를 구했습니다.'],['신뢰도','크론바흐 알파(0/1 채점에서는 KR-20과 같음)와 문항을 하나씩 뺐을 때의 알파를 구했습니다.'],['선지 분석','선지마다 선택률, 총점과의 상관, 점수 집단별 선택률을 구해 오답 선지의 작동과 정답 오류 가능성을 살폈습니다.'],['판정','아래 기준에 따라 양호, 주의, 검토로 나누었습니다.']].map(x=>`<li><b>${x[0]}</b><span>${x[1]}</span></li>`).join('')}</ol>
  ${h2('target','판정 기준과 지표 설명','j')}<p class="lead">판정은 통계 신호에 따른 분류입니다. 최종 판단은 문항 내용 검토와 함께 하세요.</p>
  <div class="tw"><table><thead><tr>${ths([['항목','l'],['판정','m'],['기준','l']])}</tr></thead><tbody>${crit.map(c=>`<tr><td class="l">${c[0]}</td><td class="m">${tag(c[1])}</td><td class="l">${c[2]}</td></tr>`).join('')}</tbody></table></div>
  <div style="margin-top:18px;font-size:14px;color:var(--sub);display:grid;gap:5px">
  <p><b>정답률</b> 전체 응시자 중 정답자의 비율입니다. 무응답과 중복 마킹은 오답으로 셉니다.</p><p><b>변별도</b> 문항 점수와 총점의 상관(점이연상관)입니다. 교정 변별도는 총점에서 해당 문항을 빼고 계산한 값입니다.</p>
  <p><b>상하위 차이</b> 총점 상위 27%와 하위 27% 집단의 정답률 차이입니다. 경계 점수의 동점자를 모두 포함하여 상위 ${n0(S.nhi)}명, 하위 ${n0(S.nlo)}명으로 계산했습니다.</p>
  <p><b>점수 집단</b> 총점 사분위로 나눈 네 집단입니다(하 ${n0(S.ng[0])}명, 중하 ${n0(S.ng[1])}명, 중상 ${n0(S.ng[2])}명, 상 ${n0(S.ng[3])}명).</p></div>
  <div class="tip" role="status"></div>`;
  const box=el.querySelector('.dt'),segs=[...el.querySelectorAll('.seg button[data-f]')],chips=[...el.querySelectorAll('.chips button')],tip=el.querySelector('.tip');let F=bad.length?'1':'0',Q='';const shut=new Set();
  const secs=fold(el);
  const show=()=>{segs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.f===F)));const a=F==='1'?bad:it;
    chips.forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.d===Q));b.lastChild.textContent=a.filter(i=>!b.dataset.d||i.domain===b.dataset.d).length;});
    const grid=l=>`<div class="cards">${l.map(i=>card(i,D)).join('')}</div>`,none='<p class="cap">점검 대상 문항이 없습니다.</p>';
    box.innerHTML=!dom?(a.length?grid(a):none):D.domains.filter(d=>!Q||d.name===Q).map(d=>{const l=a.filter(i=>i.domain===d.name);return`<section class="dg${shut.has(d.name)?' off':''}">${h3(d.name,`${E(d.name)}<small>${mk(0)}양호 ${d.n[0]}</small><small>${mk(1)}주의 ${d.n[1]}</small><small>${mk(2)}검토 ${d.n[2]}</small><small>평균 ${nf(d.m100,1)}점</small>`)}<div class="gb">${l.length?grid(l):none}</div></section>`;}).join('');};
  show();segs.forEach(b=>b.onclick=()=>{F=b.dataset.f;show();});chips.forEach(b=>b.onclick=()=>{Q=b.dataset.d;show();});
  const go=n=>{const i=it[n-1];if(!el.querySelector('#it'+n)){if(!i.grade)F='0';if(Q&&Q!==i.domain)Q='';show();}secs.open(secs.item);const c=el.querySelector('#it'+n),g=c.closest('.dg');if(g){g.classList.remove('off');shut.delete(i.domain);aria(g);}el.querySelectorAll('.card.on').forEach(x=>x.classList.remove('on'));c.classList.add('on');c.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});};
  el.querySelectorAll('.icw').forEach(w=>{const b=[...w.querySelectorAll('.seg button')];b.forEach(x=>x.onclick=()=>{b.forEach(y=>y.setAttribute('aria-pressed',String(y===x)));w.classList.toggle('only',x.dataset.c==='1');});});
  el.onclick=e=>{const b=e.target.closest('.dg .tg');if(b){const g=b.closest('.dg'),k=b.parentNode.dataset.g;g.classList.toggle('off');aria(g);if(box.contains(g))shut[g.classList.contains('off')?'add':'delete'](k);return;}const t=e.target.closest('[data-i]');if(t)go(t.dataset.i);};
  const move=e=>{const t=e.target.closest('.hit,.bn,.map button');if(!t){tip.style.display='none';return;}
    if(t.dataset.t)tip.innerHTML=t.dataset.t;else{const i=it[t.dataset.i-1];tip.innerHTML=`<b>${E(label(i))} · ${GN[i.grade]}</b><br>정답률 ${pc(i.p)}, 변별도 ${nf(i.r,3)}${i.flags.length?'<br>'+E(i.flags.map(f=>f[1]).join(', ')):''}`;}
    tip.style.display='block';const r=tip.getBoundingClientRect();tip.style.left=Math.min(innerWidth-r.width-8,e.clientX+14)+'px';tip.style.top=(e.clientY+r.height+24>innerHeight?e.clientY-r.height-10:e.clientY+16)+'px';};
  el.onmousemove=move;el.onmouseleave=()=>tip.style.display='none';
  const pb=el.querySelector('.printbtn');if(pb)pb.onclick=()=>print();
};
})();
