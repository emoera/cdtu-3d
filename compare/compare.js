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
    source:'https://www.ggzy.gov.cn/his/information/deal/html/b/510000/0202/20241127/0051aa584745753b400790c45e77e8076d4c.html',record:'auto-bench.md'},
  skylight:{images:['skylight-before','skylight-after'],width:616,place:'图书馆',view:11,
    headline:'天窗第二圈有多少根辐条',
    note:'从圆心往外数，第一圈有 10 根辐条。探校视频第 28.5 秒的仰拍和一张中庭照片都显示，第二圈有 20 根，到第三圈才增至 40 根。旧模型从第二圈就画了 40 根。',
    limit:'两图在相同日照下从正下方仰拍。辐条数可以从画面核对，玻璃怎样分片、每圈的实际直径仍待查证。',
    source:'https://www.douyin.com/video/7376983534721830156',record:'atrium.md#r41-从中庭看采光顶'},
  dorm:{angles:{aisle:['dorm-aisle-before','dorm-aisle-after'],desk:['dorm-desk-before','dorm-desk-after'],wash:['dorm-wash-before','dorm-wash-after']},
    width:520,place:'宿舍独立样间',labels:['初次试拍','二次试拍'],
    headline:'四人间的床、书桌和洗漱台',
    note:'学生视频第 22.5 秒拍到了空房，约 30 秒时能看清两张书桌之间的抽屉梯。样间按视频字幕给出的 0.8 × 1.9 米床位试排。第二次试拍把木纹砖顺着过道铺开，挪动了吊扇，也调整了室内明暗。',
    limit:'楼号和房号尚未核实。房间尺寸、家具配色和灯具位置均为推定，样间未放入校园漫游。',
    source:'https://www.bilibili.com/video/BV116Kq6wED6/?t=22',record:'fitout-sources.md#y38-宿舍样间与-y55-同类照片'},
  door:{images:['door-before','door-after'],width:566,place:'体育馆',view:14,
    headline:'门外的树为什么模糊了',
    note:'看台后方的树原本糊成一片绿色。固定整校模型的相机和灯光，把门玻璃的表面粗糙度从 0.06 调到 0.013，门把手后面的枝叶就能分辨了。',
    limit:'两图截自同一机位的局部渲染。招生办短片能看到门外的树冠，玻璃粗糙度取自渲染试验，现场材质参数仍待实测。',
    source:'https://www.bilibili.com/video/BV1wF411V7ZE/?t=32',record:'gym.md#r41-从整校-4k-机位检查弧面与玻璃'},
  ribs:{images:['ribs-before','ribs-after'],width:896,place:'体育馆',view:14,
    headline:'右侧窗框往哪边斜',
    note:'从球网下望向看台，右侧深色窗框的顶端偏向身后的媒体墙。旧模型让整面玻璃向馆外倾斜。对照招生办短片和两组活动照片后，模型改用竖直玻璃，窗框每升高 1 米便向媒体墙偏移约 28 厘米。',
    limit:'两图都只渲染体育馆，沿用 2022 年视频中的两场布置。玻璃的实际倾角、窗框厚度和入口分格仍待图纸核实。',
    source:'https://www.bilibili.com/video/BV1wF411V7ZE/?t=32',record:'gym.md#rib-survey'},
  bays:{images:['bays-before','bays-after'],place:'知行苑',view:8,
    headline:'临湖这排窗少了一间',
    note:'川观新闻的航拍里，这一翼每排能数出 17 个开间。旧模型没能匹配 58.397 米和清单上四舍五入后的 58.40 米，套用了 16 开间的通用窗型。修正后，从左数第三、第五个开间能看到跨两层的竖格栅。',
    limit:'画面只截取临湖立面的一段。宿舍视频能看见室内侧帘，无法确认哪些窗外挂有织物，因此去掉了反复出现在窗框正中的布片。',
    source:'https://sichuan.scol.com.cn/xwtg/202304/58880417.html',record:'facades.md#lake-bays'},
  hatch:{images:['hatch-before','hatch-after'],width:746,place:'食堂取餐口样间',
    headline:'03 号牌下的横梁连起来了',
    note:'沿着蓝色号牌下方的横梁向左看。旧模型里，一根方柱截断了横梁。返校报道的近照里能看到两片并排的金属立柱，中间留着窄缝。修订后，立柱止于横梁，金属拉丝也顺着各自的长边排列。',
    limit:'照片没有标明食堂和楼层。样间暂放在翠竹苑食堂一层，未收入网页漫游。柱缝宽度和餐具数量均为推定。',
    source:'https://app.ybvv.com/wap/thread/view-thread/tid/1728282',record:'fitout-sources.md#hatch-posts'},
  forum:{images:['forum-before','forum-after'],place:'图书馆报告厅',
    headline:'站在讲台上，回头看最后一排',
    note:'4 月讲座的两张反向照片拍到了后墙。沿着两条过道往上看，后门原先离过道很远。按前排扶手和座脚重算机位后，调整门扇位置，补上两行立体字和灯槽百叶。',
    limit:'两个版本共用反推机位。门位受厅室进深影响。桌椅按 9 月活动布置。楼层和朝向还有待核对。',
    source:'https://pc.yibinrm.cn/cms/a/131017363/content',record:'forum.md#y66'},
  seats:{images:['seats-before','seats-after'],place:'图书馆报告厅',width:739,
    headline:'扶手端头和杯口有多高',
    note:'从最后几排斜看，旧版杯口偏低。用两处杯口中心定位后，把杯架贴近椅背，并按反向照片修订圆头、翻板和座脚。',
    limit:'两张局部图采用相同的材质和灯光。杯口参与了定位，铰链内部和翻板小孔尺寸仍是估计。',
    source:'https://pc.yibinrm.cn/cms/a/141874437/content',record:'forum.md#y66'},
  meadow:{images:['meadow-before','meadow-after'],place:'运动场南侧',
    headline:'草地上的横条从哪里来',
    note:'树下和空地上原来都有间距约 2.45 米的整齐条纹。对照航拍后，去掉固定周期，让路边、树下和开阔处的草色分别变化。',
    limit:'局部试片沿用航拍机位，简化周边场景。真实的草种、修剪日期和土壤湿度仍不清楚。',
    source:'https://imgcdn.scol.com.cn/NEWS_3C13DDDF01E15A82B65963393268A7E3.JPG',record:'realism.md#meadow'}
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
  $('.study').classList.toggle('compact',!!item.width);
  $('figure').style.maxWidth=item.width ? item.width+'px' : '';
  $('#angles').hidden=!item.angles;
  const angle=$('#angles [aria-pressed="true"]');
  const images=item.angles ? item.angles[angle.value] : item.images;
  const title=item.angles ? angle.textContent : $('.samples [aria-current]').textContent;
  for(const [index,id] of ['before','after'].entries()){
    const image=$('#'+id);
    image.alt=item.place+' · '+title+' · '+labels[index];
    image.src=images[index]+'.webp';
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
const angles=document.querySelectorAll('#angles button');
angles.forEach(button=>button.addEventListener('click',()=>{
  angles.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  display();
}));
document.querySelectorAll('button[data-show]').forEach(b=>b.addEventListener('click',()=>{
  split(slider.value===b.dataset.show?45:b.dataset.show);
}));
addEventListener('hashchange',display);
display();
