(()=>{
'use strict';
const $=id=>document.getElementById(id),cv=$('c'),g=cv.getContext('2d'),W=960,H=540;
const ar=document.documentElement.lang==='ar',t=(en,arabic)=>ar?arabic:en;
const GROUND_Y=460, PLAYER_X=120,PLAYER_W=40,PLAYER_H=80,PLAYER_DUCK_H=50,JUMP_SPEED=-465,GRAVITY=900,OBSTACLE_W=120;
const accent='#65efff',warning='#ffe678',openGate='#81ff54',GATES=[{valid:true},{valid:false}];
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let S,last=0,distance=0,running=false,paused=false,parts=[],pops=[],rings=[],banner=null,visible=true,raf=0;
const initial=$('cue').textContent;
function live(event){$('live').textContent=event+' · '+t('Score ','النقاط ')+S.score+' · '+t('Lives ','المحاولات ')+S.hp}
function burst(x,y,color,n){
 if(reduced.matches)return;
 for(let i=0;i<n;i++)parts.push({x,y,vx:Math.random()*350-230,vy:-Math.random()*240,color,life:.6});
}
function ring(color){if(!reduced.matches)rings.push({x:PLAYER_X,y:playerTop()+30,r:10,color,life:.45})}
function pop(x,y,text,color){if(!reduced.matches)pops.push({x:Math.max(80,x),y,text,color,life:.72})}
  function reset(){
    S = {
      score:0,
      combo:1,
      hp:3,
      wave:1,
      totalObstacles:0,
      passedObstacles:0,
      clearedObstacles:0,
      player:{y:GROUND_Y-PLAYER_H, vy:0, duck:false, height:PLAYER_H},
      obstacles:[],
      collectibles:[],
      spawnTimer:0,
      collectTimer:0
    };
    parts=[];pops=[];rings=[];banner=null;distance=0;
  }
  function hud(){
    document.getElementById('sc').textContent=S.score;
    document.getElementById('cb').textContent='x'+S.combo;
    document.getElementById('wv').textContent=S.wave;
    document.getElementById('hp').textContent=S.hp;
  }

  // ---------- spawning ----------
  function speed(){ return 200 + S.wave*30; }

  function barrierBounds(o){
    return o.type==='low' ? {y:GROUND_Y-40,h:40} : {y:GROUND_Y-150,h:80};
  }

  function playerTop(){ return S.player.y + PLAYER_H - S.player.height; }

  function spawnObstacle(x){
    const gate = GATES[(Math.random()*GATES.length)|0];
    const type = gate.valid ? 'open' :
                 (Math.random()<0.5 ? 'low' : 'high');
    S.obstacles.push({x,w:OBSTACLE_W,type,label:gate.label,info:gate.info||'',passed:false});
    S.totalObstacles++;
  }
  function spawnCollectible(){
    const x = W + Math.random()*200;
    const y = GROUND_Y - 120 - Math.random()*80;
    S.collectibles.push({x,y,collected:false});
  }

  // ---------- player actions ----------
  function playerJump(){
    if(S.player.y===GROUND_Y-PLAYER_H && S.player.vy===0 && !S.player.duck){
      S.player.vy = JUMP_SPEED;
      burst(120,460,accent,9);
    }
  }
  function playerDuck(start){
    if(start){
      if(S.player.y===GROUND_Y-PLAYER_H && S.player.vy===0){
        S.player.duck = true;
        S.player.height = PLAYER_DUCK_H;
        
      }
    }else{
      S.player.duck = false;
      S.player.height = PLAYER_H;
    }
  }
  function act(id){
    if(!running) return;
    if(id==='unduck'){ playerDuck(false); return; }
    if(paused) return;
    if(id==='jump') playerJump();
    else if(id==='duck') playerDuck(true);
  }


function hurt(){
 S.hp--;S.combo=1;hud();burst(120,420,warning,36);ring(warning);pop(120,365,'−1',warning);
 live(t('Hit','اصطدام'));
 if(!S.hp){running=false;$('start').textContent=t('Retry','أعد المحاولة');buttons();live(t('Game over','انتهى السباق'))}
}
function update(dt){
 distance+=speed()*dt;
       // player physics
      S.player.vy += GRAVITY*dt;
      S.player.y += S.player.vy*dt;
      if(S.player.y>GROUND_Y-PLAYER_H){
        S.player.y = GROUND_Y-PLAYER_H;
        S.player.vy = 0;
      }
      if(S.player.duck && S.player.y!==GROUND_Y-PLAYER_H){
        playerDuck(false);
      }

      // obstacle spawning
      S.spawnTimer -= dt;
      const previous = S.obstacles[S.obstacles.length-1];
      if(S.spawnTimer<=0 && (!previous || previous.x+previous.w+speed()*0.75<=W)){
        spawnObstacle(W);
        // spawn interval gets shorter with wave but never below 0.8s
        S.spawnTimer = Math.max(0.8, 2.0 - (S.wave-1)*0.12);
      }

      // collectible spawning
      S.collectTimer -= dt;
      if(S.collectTimer<=0){
        if(Math.random()<0.3) spawnCollectible();
        S.collectTimer = 3 + Math.random()*2;
      }

      // Resolve solid barriers on contact and award clears after the full overlap.
      const playerLeft = PLAYER_X-PLAYER_W/2;
      const playerRight = PLAYER_X+PLAYER_W/2;
      const top = playerTop();
      const bottom = top+S.player.height;
      const travel = speed()*dt;
      for(let i=S.obstacles.length-1;i>=0;i--){
        const o = S.obstacles[i];
        const oldX = o.x;
        o.x -= travel;
        const right = o.x+o.w;
        const overlap = o.x<playerRight && right>playerLeft;
        const crossed = oldX>=playerRight && right<=playerLeft;
        if(!o.passed && o.type!=='open' && (overlap || crossed)){
          const barrier = barrierBounds(o);
          if(top<barrier.y+barrier.h && bottom>barrier.y){
            o.passed = true;
            S.passedObstacles++;
            hurt();
            if(!running){ draw(dt); return; }
          }
        }
        if(!o.passed && right<=playerLeft){
          o.passed = true;
          S.passedObstacles++;
          const pts = (o.type==='open'?10:15)*S.combo;
          S.score += pts;
          S.clearedObstacles++;
          S.combo = Math.min(8,S.combo+1);
          pop(o.x+o.w/2,GROUND_Y-40,'+'+pts,'#65efff');
          ring('#65efff',false);


          // wave up
          if(S.score > S.wave*500){
            S.wave++;
            banner={t:t('Wave ','الموجة ')+S.wave,l:1.5};

          }
          hud();
          live(t('Cleared','اجتزت الحاجز'));
        }
        if(o.x+o.w < -50) S.obstacles.splice(i,1);
      }

      // move collectibles
      for(let i=S.collectibles.length-1;i>=0;i--){
        const c = S.collectibles[i];
        c.x -= travel;
        if(!c.collected && Math.hypot(c.x-PLAYER_X,c.y-(top+S.player.height/2))<30){
          c.collected=true;
          const pts = 20*S.combo;
          S.score += pts;
          S.combo = Math.min(8,S.combo+1);
          pop(c.x,c.y,'+'+pts,'#65efff');
          ring('#65efff',false);

          hud();
          live(t('Diamond collected','جمعت معيّنًا'));
        }
        if(c.x<-50) S.collectibles.splice(i,1);
      }

}
function buttons(){
 $('start').disabled=running;$('pause').disabled=!running;
 $('pause').textContent=paused?t('Resume','متابعة'):t('Pause','توقّف');
 $('pause').setAttribute('aria-pressed',String(paused));
}
function start(){
 if(running)return;
 reset();hud();running=true;paused=false;buttons();live(t('Run started','بدأ السباق'));last=0;schedule();
}
function togglePause(){
 if(!running)return;
 paused=!paused;act('unduck');buttons();last=0;draw(0);
 if(!paused)schedule();
}
function schedule(){if(!raf&&running&&!paused&&visible&&!document.hidden)raf=requestAnimationFrame(frame)}
function frame(ts){
 raf=0;if(!running||paused||!visible||document.hidden)return;
 const dt=last?Math.min(.05,(ts-last)/1000):0;last=ts;
 update(dt);draw(dt);schedule();
}
function polygon(pts,color,stroke){
 g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle=color;g.fill();
 if(stroke){g.strokeStyle=stroke;g.lineWidth=1.5;g.stroke()}
}
function box(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
function grad(y,h,...colors){let f=g.createLinearGradient(0,y,0,y+h);colors.forEach((c,i)=>f.addColorStop(i/(colors.length-1),c));return f}
function label(txt,x,y,c,size=22){g.fillStyle=c;g.font='bold '+size+'px Bricolage,Alexandria,sans-serif';g.textAlign='center';g.save();g.strokeStyle='#34061f';g.lineWidth=5;g.lineJoin='round';g.strokeText(txt,x,y);g.fillText(txt,x,y);g.restore()}
function gem(x,y,r,c){
 polygon([[x,y-r],[x+r,y],[x,y+r],[x-r,y]],c,'#edffff');
 polygon([[x,y-r*.52],[x+r*.48,y],[x,y+r*.52],[x-r*.48,y]],'#172659');
}
function scenery(){
 box(0,0,W,H,grad(0,H,'#400427','#9d0739','#ef4952','#550536'));
 const d=reduced.matches?0:distance;
 for(let i=0;i<83;i++)box((i*113-d*.04%990+990)%990,90+(i*313)%220,2,2,'#ffbcd683');
 g.save();g.translate(630,276);
 g.fillStyle='#ffd977';g.beginPath();g.arc(0,0,103,0,Math.PI*2);g.fill();
 for(let i=0;i<12;i++)box(-108,i*9-4,216,2+i*.5,'#b7153a');
 g.restore();
 for(let layer=0;layer<3;layer++){
  const step=132+layer*52,shift=d*(.08+layer*.11),a=Math.floor(shift/step);
  for(let i=a-1;i<a+10;i++){
   const x=i*step-shift,y=235+layer*68+Math.sin(i*31.51+layer*4)*55+Math.cos(i*3.21)*39;
   const cap=layer===0?'#ed5373':layer===1?'#c42b5e':'#90214d';
   polygon([[x-6,468],[x-6,y+52],[x+step*.6,y],[x+step+9,y+45],[x+step+9,468]],['#b6164c','#800b3c','#510834'][layer]);
   polygon([[x-6,y+52],[x+step*.6,y],[x+step*.6,468],[x-6,468]],cap);
   polygon([[x-6,y+52],[x+step*.6,y],[x+step*.6,y+4],[x-6,y+56]],'#ffa7b688');
   for(let z=0;z<4;z++)box(x+11+z*10,y+63,2,42,'#48062a77');
  }
 }
 box(0,460,960,80,'#260d27');
 for(let i=-1;i<12;i++){
  const x=i*96-d%96;
  polygon([[x,462],[x+90,462],[x+51,524],[x-39,524]],grad(462,62,'#70113b','#820029'),'#b84469');
  box(x+2,464,84,5,accent);box(x-30,515,74,2,'#d34c74');
 }
 box(0,456,960,4,'#ffe6eb');
}
function barrier(o){
 const x=o.x;
 if(o.type==='open'){
  box(x+8,297,104,159,grad(297,159,openGate+'53',openGate+'0f'));
  for(const u of [x,x+109]){box(u,289,11,168,'#143466');box(u+2,290,4,167,openGate)}
  box(x,283,120,14,'#161635');box(x,283,120,5,openGate);
  g.beginPath();g.moveTo(x+42,252);g.lineTo(x+56,266);g.lineTo(x+80,237);
  g.strokeStyle='#161635';g.lineWidth=11;g.stroke();
  g.strokeStyle=openGate;g.lineWidth=7;g.stroke();
  return;
 }
 const {y,h}=barrierBounds(o);
 box(x,y,120,h,'#4b1228');box(x,y,120,h-9,grad(y,h,'#fffacf','#ffc201','#b85b0b'));
 box(x+5,y+5,110,h-19,'#4b1228');
 for(let i=0;i<5;i++)polygon([[x+7+i*21,y+h-16],[x+16+i*21,y+6],[x+27+i*21,y+6],[x+18+i*21,y+h-16]],warning);
 box(x,y,120,3,'#fffbed');
 const dir=o.type==='low'?-1:1;
 for(let j=0;j<2;j++){
  const cy=y-28-j*21;
  polygon([[x+37,cy-dir*7],[x+60,cy+dir*8],[x+83,cy-dir*7],[x+83,cy+dir*4],[x+60,cy+dir*19],[x+37,cy+dir*4]],'#fff8cc');
 }
}
function runner(){
 const y=playerTop(),h=S.player.height;
 if(!reduced.matches)for(let i=0;i<7;i++)box(94-i*16,y+h*.5+(i%3-1)*9,14,4,'#65efffaa');
 g.save();g.translate(120,y+h/2);g.scale(1,h/80);
 polygon([[-20,-24],[0,-40],[20,-24],[20,27],[0,40],[-20,27]],'#0b1644','#c6ffff');
 polygon([[-20,-24],[0,-40],[20,-24],[0,-10]],'#f5ffff');
 polygon([[-20,-24],[0,-10],[0,36],[-20,25]],'#039dd8');
 polygon([[0,-10],[20,-24],[20,25],[0,36]],'#65efff');
 polygon([[-20,3],[0,14],[20,3],[20,12],[0,24],[-20,12]],'#112b5f');g.restore();
}
function draw(dt){
 scenery();
 const preview=!running&&S.hp>0;
 const obstacles=preview?[{type:'low',x:303},{type:'open',x:549},{type:'high',x:788}]:S.obstacles;
 for(const o of obstacles)barrier(o);
 if(preview){gem(355,312,14,accent);gem(456,338,14,accent)}
 for(const c of S.collectibles)if(!c.collected)gem(c.x,c.y,14,accent);
 runner();
 for(const p of parts){p.life-=dt;p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=510*dt;box(p.x,p.y,5,5,p.color)}
 for(const r of rings){r.life-=dt;r.r+=dt*160;g.globalAlpha=Math.max(0,r.life*2);g.strokeStyle=r.color;g.lineWidth=4;g.beginPath();g.arc(r.x,r.y,r.r,0,Math.PI*2);g.stroke();g.globalAlpha=1}
 for(const p of pops){p.life-=dt;p.y-=dt*90;label(p.text,p.x,p.y,'#ffffff',29)}
 parts=parts.filter(p=>p.life>0);rings=rings.filter(p=>p.life>0);pops=pops.filter(p=>p.life>0);
 if(banner){label(banner.t,480,160,accent,34);banner.l-=dt;if(banner.l<=0)banner=null}
 let cue=initial;
 if(paused||!S.hp){
  box(0,0,960,540,'#23051bd6');label(paused?t('Paused','توقّف مؤقت'):t('Game over','انتهى السباق'),480,280,'#fff9f7',58);
  cue=t('Score ','النقاط ')+S.score;
 }else if(running){
  const next=S.obstacles.find(o=>!o.passed);
  cue=!next?t('Clear','المسار مفتوح'):next.type==='open'?t('Open gate','بوابة مفتوحة'):next.type==='low'?t('Low barrier · Jump','حاجز منخفض · اقفز'):t('High barrier · Hold to duck','حاجز عالٍ · انحنِ');
 }
 if(cue!==$('cue').textContent){$('cue').textContent=cue;live(cue)}
}
$('start').onclick=start;$('pause').onclick=togglePause;
$('jump').onclick=()=>act('jump');
function press(e){e.currentTarget.setPointerCapture(e.pointerId);act('duck')}
$('duck').onpointerdown=press;
cv.onpointerdown=e=>{const r=cv.getBoundingClientRect();if(e.clientY-r.top>r.height/2)press(e);else act('jump')};
for(const el of [cv,$('duck')])el.onlostpointercapture=()=>act('unduck');
$('duck').onkeydown=e=>{if(e.key===' '||e.key==='Enter')act('duck')};
$('duck').onkeyup=()=>act('unduck');
addEventListener('keydown',e=>{
 if((e.key===' '||e.key==='Enter')&&e.target.closest('a,button')&&!e.target.disabled)return;
 if(e.key==='Enter'&&!running)start();
 else if(e.code==='KeyP'&&!e.repeat)togglePause();
 else if(running&&['ArrowUp',' ','ArrowDown'].includes(e.key)){act(e.key==='ArrowDown'?'duck':'jump');e.preventDefault()}
});
addEventListener('keyup',e=>{if(e.key==='ArrowDown')act('unduck')});
addEventListener('blur',()=>{act('unduck');if(running&&!paused)togglePause()});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running&&!paused)togglePause();else schedule()});
new IntersectionObserver(([e])=>{visible=e.isIntersecting;if(!visible&&running&&!paused)togglePause();else schedule()}).observe(cv);
reset();hud();buttons();draw(0);
window.__LW={act,start,state:()=>S};
})();
