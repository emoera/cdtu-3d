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
    source:'https://polyhaven.com/a/concrete_tiles_02',record:'realism.md#r23-校门外广场'},
  training:{images:['training-before','training-after'],place:'西南实训区',view:12,
    headline:'按柱网重排主楼、连廊和车间',
    note:'2025 年实验室改建项目的公开图纸标出首层柱网、门窗和卷帘范围。顺着轴线重建了前排横翼、右侧主楼、两者之间的连接体和后方三跨车间。拖动分隔线，可以对照楼间空隙、左端室外梯和车间屋脊。',
    limit:'两图使用同一校区坐标、相机和光照，单独显示建筑。上层层高与屋面仍有推定，影像定位残差约 7 米。',
    source:'https://ggzy.yibin.gov.cn/xegc-web/JyWeb/ZJJGXQ/XuanQuGongGaoView?guid=7bec73a3-f1e5-442e-9af9-49ea2921befd',record:'training.md'},
  roof:{images:['roof-before','roof-after'],place:'学生活动中心',view:7,
    headline:'辨认礼堂上方的透空屏架',
    note:'从湖面看，中央屋顶比两侧高出一截。设计院的斜拍照片中，可以透过最高处的金属框架看到天空。将实体屋面和顶层屏架分开后，屋面、斜接段与百叶各有自己的轮廓。',
    limit:'对照画面使用整校工程和同一水面机位。平台标高、屏架高度及百叶排列仍需实测。远处林缘和岸边也在两版间有变化。',
    source:tjad,record:'lake-photo.md#礼堂屋顶和金属屏架'},
  gym:{images:['hall-original','hall-revised'],place:'体育馆',view:14,
    headline:'从看台后的门窗看见室外',
    note:'招生办短片约 32.5 秒处，镜头贴近场地，浅色座椅上方能透过门窗看到树冠。早期模型把临街端墙复制到了看台后面，玻璃门后只剩两条窄缝。修订后将门楣下方打开，保留上方的成对竖窗。',
    limit:'这是单馆渲染，窗外只有天空。前后机位相同，室内灯光、地胶、球网和配重也同时调整过。西北外墙构造仍待核实。',
    source:'https://www.bilibili.com/video/BV1wF411V7ZE/?t=32',record:'gym.md'},
  court:{images:['hall-revised','hall-study'],place:'体育馆',view:14,labels:['四排布置','两场复核'],
    headline:'同一座体育馆，两次影像中的网柱',
    note:'左侧按 2026 年活动照片估算四排场地，网架用于示意日常使用。右侧只复建 2022 年发布的视频中能定位的两块地垫。看右下方的网柱，再看中间两根柱子之间的木色过道。',
    limit:'两图共用同一相机、外壳与灯光。视频内三根柱子的六个手读点参与了拟合，不能据此确定其他球场的位置、总数或变更时间。整校漫游展示左侧方案。',
    source:'https://www.bilibili.com/video/BV1wF411V7ZE/?t=32',record:'gym.md#两组影像中的球网位置'},
  bench:{images:['bench-first','bench-revised'],place:'汽车实训设备',
    headline:'按招标尺寸复建一台线控实训台',
    note:'采购文件写明台架长 1300、宽 800、高 1200 毫米。屏幕、方向盘、踏板和插座分别建模。拖动分隔线，查看台面走线、鼠标轮廓与柜门漆面的修订。',
    limit:'两图均为独立样件。文件没有给出房号、面板布局或交付实物照片，台架尚未放进具体教室。采购清单中的底盘实训车另计。',
    source:'https://www.ggzy.gov.cn/his/information/deal/html/b/510000/0202/20241127/0051aa584745753b400790c45e77e8076d4c.html',record:'auto-bench.md'}
};
const slider=$('input');
let labels;
function split(value) {
  slider.value=value;
  $('.frame').style.setProperty('--cut',slider.value+'%');
  slider.setAttribute('aria-valuetext',labels[0]+' '+slider.value+'%，'+labels[1]+' '+(100-slider.value)+'%');
}
function display(){
  const name=Object.hasOwn(samples,location.hash.slice(1)) ? location.hash.slice(1) : 'lake';
  const item=samples[name];
  document.querySelectorAll('.samples a').forEach(a=>{
    if(a.hash==='#'+name) a.setAttribute('aria-current','true');
    else a.removeAttribute('aria-current');
  });
  labels=item.labels || ['修订前','修订后'];
  $('button[data-show="100"]').textContent='← '+labels[0];
  $('button[data-show="0"]').textContent=labels[1]+' →';
  slider.setAttribute('aria-label','调整左侧'+labels[0]+'所占比例');
  const title=$('.samples [aria-current]').textContent;
  for(const [index,id] of ['before','after'].entries()){
    const image=$('#'+id);
    image.alt=item.place+' · '+title+' · '+labels[index];
    image.src=item.images[index]+'.webp';
  }
  const keys=Object.keys(samples);
  const number=n=>String(n).padStart(2,'0');
  $('#station').textContent=number(keys.indexOf(name)+1)+' / '+number(keys.length)+'　'+item.place;
  const jump=$('#jump');
  jump.hidden=!item.view;
  if(item.view) jump.href='../web/?view='+item.view;
  else jump.removeAttribute('href');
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
