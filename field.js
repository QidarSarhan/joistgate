/* Isometric coordinates are in the drawing plane. Each check has a unique seat. */
function fieldArt(bad=[3,9]){
 const hex=(w,h,c=7)=>[[-w+c,-c*.54],[-c,-h+c*.54],[c,-h+c*.54],[w-c,-c*.54],[w-c,c*.54],[c,h-c*.54],[-c,h-c*.54],[-w+c,c*.54]];
 const poly=(pts,fill,stroke='none',width=1)=>'<polygon points="'+pts.map(p=>p.join(',')).join(' ')+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+width+'" stroke-linejoin="round"/>';
 const line=(d,c,w=1,dash='')=>'<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round" '+(dash?'stroke-dasharray="'+dash+'"':'')+'/>';
 const group=(x,y,s,attr='')=>'<g transform="translate('+x+' '+y+')" '+attr+'>'+s+'</g>';
 const stops=(id,colors,vert=false)=>'<linearGradient id="'+id+'" x1="0" y1="0" x2="'+(vert?0:1)+'" y2="1">'+colors.map((c,i)=>'<stop offset="'+i/(colors.length-1)+'" stop-color="'+c+'"/>').join('')+'</linearGradient>';
 const fill=id=>'url(#'+id+')';
 let defs=stops('deck',['#164677','#141333','#32548c'])+stops('edge',['#40cfea','#104676','#161938'],true)+stops('inner',['#16132f','#20548b','#20204c']);
 const palettes=[
 ['#c3feff','#50ecff','#0daada','#0787c4','#104c85','#101e46','#b6ffff'],
 ['#8ff4ff','#13bde9','#0375b6','#115b9c','#112f66','#131939','#6befff'],
 ['#69caff','#2494da','#1550a0','#224f98','#162752','#141738','#7acfff'],
 ['#97fbff','#28dcff','#019bdb','#0472b1','#123e78','#161943','#8bfaff'],
 ['#fffce1','#ffe464','#ffb309','#ffad06','#ce5708','#74142e','#fffdd0'],
 ['#ffffff','#d1feff','#70f7ff','#23c8e9','#106398','#102654','#ffffff']];
 palettes.forEach(([hi,mid,lo,lit,side,dark,rim],i)=>{
   defs+=stops('top'+i,[hi,mid,lo])+stops('l'+i,[lit,side,dark],true)+stops('r'+i,[side,dark,'#110f29'],true)+stops('cut'+i,[lo,mid,hi]);
 });
 defs+='<radialGradient id="aura"><stop stop-color="#852454" stop-opacity=".27"/><stop offset="1" stop-color="#92012e" stop-opacity="0"/></radialGradient><radialGradient id="heat"><stop stop-color="#ffc400" stop-opacity=".95"/><stop offset="1" stop-color="#ff8000" stop-opacity="0"/></radialGradient>';
 const slab=(w,h,depth,bevel,top,left,right,rim)=>{
   const pts=hex(w,h,bevel);
   let s='';
   for(let j=3;j<8;j++){
    const a=pts[j],b=pts[(j+1)%8],down=([x,y])=>[x,y+depth];
    s+=poly([a,b,down(b),down(a)],j===4?right:j===6?left:j===5?left:right,'#15142e',.45);
   }
   return s+poly(pts,top,rim,1.2);
 };
 function tile(k,variant,live){
  const [hi,mid,lo,lit,side,dark,rim]=palettes[k];
  const hot=k===4;
  let s=group(0,31,slab(51,27.54,13,5,dark,side,dark,lit));
  s+=group(0,25,slab(49,26.46,9,5,lo,mid,lit,rim));
  s+=slab(51,27.54,29,5,fill('top'+k),fill('l'+k),fill('r'+k),rim);
  for(const dx of [-1,1]){
   const base=dx<0?'M-45 5L-6 26':'M45 5L6 26';
   s+=group(0,5,line(base,rim,.85),'opacity=".56"')+group(0,24,line(base,mid,1.2),'opacity=".58"');
   for(let n=0;n<3;n++){
    const x=dx*(10+n*4),y=33-n*2.16;
    s+=line('M'+x+' '+y+'v6',dx<0?rim:lo,1.4);
   }
  }
  s+=poly(hex(43,23.22,4),'none',lo,.85)+group(0,1,poly(hex(43,23.22,4),'none',rim,.75),'opacity=".68"');
  s+=poly([[-40,-1],[-2,-21],[2,-21],[22,-10],[-5,14],[-39,1]],'#ffffff12');
  if(live){
    s+=hot?'<g transform="matrix(1 .53 -1 .53 0 -1)">'+line('M0 -10V2M0 9v.2','#411423',5.2)+'</g>':'<g transform="matrix(1 .53 -1 .53 0 0)">'+line('M-10 0l7 7 13-15','#122149',4)+'</g>';
  }else{
    s+=poly(hex(12,6.48,2),fill('cut'+k),rim,.65)+poly(hex(7,3.78,1),lo);
    for(const sign of [-1,1])s+=line('M'+(sign*29)+' 0l'+(sign*3)+' -1.62',rim,1.6);
  }
  return s;
 }
 let grid='<ellipse cx="410" cy="325" rx="445" ry="320" fill="url(#aura)"/>';
 for(let i=-9;i<=9;i++){
   for(const sign of [-1,1])grid+=line('M-80 '+(310+i*57-sign*265)+'l980 '+(sign*530),'#ffb4ca35',.9,i%3?'3 6':'');
 }
 for(let i=-6;i<=6;i++)for(let j=-6;j<=6;j++)if((i+j)%3===0)grid+=group(410+(i-j)*53,320+(i+j)*28.5,line('M-4 0h8M0 -4v8','#ffbacd99',1));
 let base=group(410,364,'<ellipse rx="334" ry="154" fill="#36001c" opacity=".56"/>');
 for(const [y,d] of [[345,8],[330,8],[307,18]]){
  base+=group(410,y,slab(401,216.54,d,10,fill('deck'),fill('edge'),fill('inner'),y===330?'#54e7ff':'#566caa'));
 }
 for(let i=-1;i<=1;i+=2)for(let j=0;j<7;j++){
  base+=group(410+i*(35+j*53),516-j*28.62,line('M0 0l'+i*26+' -14','#7ae9ff',2));
 }
 const groups=[[],[],[],[]];
 for(let x=0;x<7;x++)for(let y=0;y<7;y++){
   let g=y>=4?(x<4?0:1):(x<4?3:2);
   if(x===3&&y===3)g=1;
   groups[g].push({x,y,g});
 }
 // Put the two editable checks on opposite edges of the requirements plate.
 const a=groups[0];
 for(const [idx,x,y] of [[8,0,5],[2,3,6]]){
   const old=a.findIndex(t=>t.x===x&&t.y===y);
   [a[idx],a[old]]=[a[old],a[idx]];
 }
 let cells='',labels='';
 const all=groups.flatMap((arr,g)=>arr.map((obj,i)=>({...obj,num:i+1,id:'G'+(g+1)+'-'+String(i+1).padStart(2,'0')}))).sort((a,b)=>a.x+a.y-b.x-b.y||a.x-b.x);
 for(const {x,y,g,num,id} of all){
   const live=!g&&(num===3||num===9),hot=live&&bad.includes(num);
   const cx=410+(x-y)*53+(x>=4?8:-8)-(y>=4?8:-8);
   const cy=91+(x+y)*28.62+(x>=4?6:0)+(y>=4?6:0)-[0,-1,14,22][g];
   const k=live?(hot?4:5):g;
   const lift=hot?62:0;
   const seat=group(0,47,poly(hex(52,28.08,4),'#170f29',hot?'#fff29c':'#3c6ca0'));
   let beams='';
   if(hot){
     beams='<ellipse cx="0" cy="8" rx="81" ry="69" fill="url(#heat)"/>';
     for(const dx of [-42,-8,8,42])beams+=line('M'+dx+' '+(48-Math.abs(dx)*.54)+'v-59','#ffe678',1.5,'4 4');
   }
   const drawing=seat+beams+group(0,-lift,tile(k,num,live),'class="module"');
   cells+=group(cx,cy,drawing,'data-check="'+id+'"');
   if(hot){
    const labelX=num===9?122:150,labelY=num===9?cy-lift-78:474;
    labels+=line(num===9?'M'+cx+' '+(cy-lift-11)+'v-46L'+labelX+' '+labelY:'M'+cx+' '+(cy-lift+48)+'V435L190 474H150','#fff39a',1.7);
    labels+=group(labelX,labelY,'<rect x="-54" y="-19" width="108" height="38" rx="6" fill="#ffe678"/><text y="7" font-family="Consolas,monospace" font-size="23" font-weight="bold" text-anchor="middle" fill="#411423">'+id+'</text>');
   }
 }
 return '<defs>'+defs+'<radialGradient id="fade"><stop offset=".72" stop-color="white"/><stop offset="1" stop-color="black"/></radialGradient><mask id="mesh"><ellipse cx="410" cy="300" rx="450" ry="320" fill="url(#fade)"/></mask></defs><g mask="url(#mesh)">'+grid+'</g>'+base+cells+labels;
}
if(typeof module!=='undefined')module.exports=fieldArt;
