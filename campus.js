const shots = [
  ['山谷中的校园','山谷全景','高空俯瞰',50],
  ['大学路中轴','大学路中轴','低空航拍',74],
  ['大学路校门','校门题字','校门近景',65],
  ['校徽广场','校徽广场','广场步行',62],
  ['图书馆','图书馆','建筑近景',48],
  ['博翠湖畔','博翠湖畔','水岸漫游',54],
  ['学生活动中心','学生活动中心','临湖立面',54],
  ['从湖区回望','湖区回望','高空俯瞰',58],
];
const $=s=>document.querySelector(s);
const galleryTitle=document.title;
const full=$('dialog'), film=$('video'), rail=$('.rail'), photo=$('#photo');
const fmt=i=>String(i+1).padStart(2,'0');
let current=-1;
for(const [i,shot] of shots.entries()){
  const thumb=document.createElement('button');
  thumb.className='shot';
  thumb.innerHTML='<img alt="" src="media/t'+(i+1)+'.jpg"><div><small>'+fmt(i)+'</small>'+shot[1]+'</div>';
  thumb.addEventListener('click',()=>select(i));
  rail.append(thumb);
}
function select(i, blue=false) {
  const n=(i+shots.length)%shots.length;
  const option=n===3&&document.documentElement.dataset.dusk==='true';
  blue=option&&blue;
  $('.dusk').hidden=!option;
  $('.dusk').setAttribute('aria-pressed',String(blue));
  $('.dusk').textContent=blue?'查看日景':'查看夜景';
  const [title,,kind,anchor]=blue?['校徽广场','','蓝调时刻',57]:shots[n];
  const changed=current!==n;
  current=n;
  const id=String(n+1);
  const url=new URL(location.href);
  url.searchParams.set('view',id);
  if(blue)url.searchParams.set('light','dusk');
  else url.searchParams.delete('light');
  if (location.search||n!==0) history.replaceState(null,'',url);
  $('#title').textContent=title;
  document.title=n===0?galleryTitle:title+' · 成都工业学院宜宾校区';
  $('#category').textContent=kind;
  $('#num').textContent=fmt(n);
  $('#enter').href='web/?view='+id;
  $('#issue').href='https://github.com/emoera/cdtu-3d/issues/new?'+new URLSearchParams({title:'宜宾校区 · '+title+' · ',body:'审查机位 '+fmt(n)+'  '+url.href+'\n\n实景依据及建议\n'});
  $('.failure').hidden=true;
  photo.onerror=()=>{$('.failure').hidden=false};
  photo.style.setProperty('--anchor',anchor+'%');
  photo.alt='成都工业学院宜宾校区 · '+title+'三维渲染';
  const src='media/'+(blue?'dusk':id)+'.jpg';
  if (photo.getAttribute('src')!==src)photo.src=src;
  for (const [k,b] of [...rail.children].entries()) b.setAttribute('aria-current',k===n?'true':'false');
  if (changed && rail.scrollWidth>rail.clientWidth) {
    const b=rail.children[n];
    rail.scrollLeft=b.offsetLeft-rail.clientWidth/2+b.offsetWidth/2;
  }
  if(full.open&&film.hidden) $('dialog img').src=photo.src;
}
function show(movie=false) {
  const img=$('dialog img');
  img.hidden=movie;
  film.hidden=!movie;
  if(!movie){img.src=photo.src;img.alt=photo.alt}
  full.showModal();
  if(movie){film.src='media/campus.mp4';film.play().catch(()=>{})}
}
$('.expand').onclick=()=>show();
$('.dusk').onclick=()=>select(3,$('.dusk').getAttribute('aria-pressed')!=='true');
$('.film').onclick=()=>show(true);
$('.close').onclick=()=>full.close();
full.onclose=()=>{film.pause();film.removeAttribute('src');film.load()};
$('.prev').onclick=()=>select(current-1);
$('.next').onclick=()=>select(current+1);
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||(full.open&&!film.hidden))return;
  if(e.key==='ArrowRight')select(current+1);
  if(e.key==='ArrowLeft')select(current-1);
  if(/^[1-8]$/.test(e.key))select(Number(e.key)-1);
});
let start;
const stage=$('.stage');
stage.addEventListener('touchstart',e=>{start=e.touches.length===1?e.touches[0]:null},{passive:true});
stage.addEventListener('touchend',e=>{
  if(!start)return;
  const end=e.changedTouches[0],dx=end.clientX-start.clientX;
  if(Math.abs(dx)>50&&Math.abs(dx)>1.6*Math.abs(end.clientY-start.clientY))select(current+(dx<0?1:-1));
  start=null;
},{passive:true});
const view=new URLSearchParams(location.search).get('view');
select(/^[1-8]$/.test(view)?Number(view)-1:0,new URLSearchParams(location.search).get('light')==='dusk');
