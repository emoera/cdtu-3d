const archive='https://github.com/emoera/cdtu-3d/blob/main/docs/yibin/';
const tjad='https://www.gooood.cn/student-activity-center-in-yibin-campus-of-chengdu-technological-university-by-tjad.htm';
const $=q=>document.querySelector(q);
const samples={
  lake:{images:['lake-before','lake-registered'],place:'学生活动中心',
    headline:$('#heading').textContent,note:$('#finding').textContent,limit:$('#limit').textContent,
    source:tjad,record:'lake-photo.md'},
  glass:{images:['glass-before','glass-final'],place:'学生活动中心',
    headline:'玻璃上的白点从哪里来',
    note:'放大临湖斜拍照片，可以看见玻璃上有细密的白点。在幕墙上按米制坐标排布点釉，并调低玻璃的蓝色偏色后，檐口、楼板和窗后空间的明暗更接近照片。',
    limit:'点距约 100 毫米，来自图像估读。右侧楼内的墙面仍比照片暗。两图使用相同光照和机位，均未加载整校环境。',
    source:tjad,record:'lake-photo.md'},
  cogs:{images:['cogs-before','cogs-final'],place:'图书馆',
    headline:'把发光面嵌进木色齿轮',
    note:'2024 年探校视频的门厅镜头确认了四个独立底座。另一处同款展具的近景显示出箱体厚度。模型新增侧边、内嵌扩散板和独立背光，重新校准底座与地板的接触。',
    limit:'这组对照使用图书馆独栋模型。木纹、板厚、背光功率和底部构造没有实测值。',
    source:'https://www.douyin.com/video/7376983534721830156',record:'atrium.md'},
  plaza:{images:['plaza-previous','plaza-tested'],place:'校门广场',
    headline:'消除石板上多余的缝线',
    note:'原有纹理已经记录了错缝铺装，叠加的方格又画出另一套接缝。现在石板的颜色、粗糙度和法线共用同一套坐标，雨水和泥尘沿原来的细缝沉积。',
    limit:'画面只保留两种铺地。纹理来自公开材料库，现场石材的规格与铺法仍待实测。',
    source:'https://polyhaven.com/a/concrete_tiles_02',record:'realism.md#r23-校门外广场'}
};
const slider=$('input');
function split(value) {
  slider.value=value;
  $('.frame').style.setProperty('--cut',slider.value+'%');
  slider.setAttribute('aria-valuetext','修订前 '+slider.value+'%，修订后 '+(100-slider.value)+'%');
}
function display(){
  const name=Object.hasOwn(samples,location.hash.slice(1)) ? location.hash.slice(1) : 'lake';
  const item=samples[name];
  document.querySelectorAll('.samples a').forEach(a=>{
    if(a.hash==='#'+name) a.setAttribute('aria-current','true');
    else a.removeAttribute('aria-current');
  });
  const title=$('[aria-current]').textContent;
  for(const [index,id] of ['before','after'].entries()){
    const image=$('#'+id);
    image.alt=item.place+' · '+title+(index?'修订后':'修订前');
    image.src=item.images[index]+'.webp';
  }
  $('#station').textContent='0'+(Object.keys(samples).indexOf(name)+1)+' / 04　'+item.place;
  $('#heading').textContent=item.headline;
  $('#finding').textContent=item.note;
  $('#limit').textContent=item.limit;
  $('#reference').href=item.source;
  $('#method').href=archive+item.record;
  split(45);
}
slider.addEventListener('input',()=>split(slider.value));
document.querySelectorAll('button[data-show]').forEach(b=>b.addEventListener('click',()=>{
  split(slider.value===b.dataset.show?45:b.dataset.show);
}));
addEventListener('hashchange',display);
display();
