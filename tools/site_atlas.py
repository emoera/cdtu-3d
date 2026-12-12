"""Build the standalone Yibin calibration atlas with only the Python stdlib."""
import csv
import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/yibin'
OUT = ROOT / 'docs/yibin/atlas.html'

# Each key is a navigational group, never a claimed count of physical buildings.
# The tuples contain the display name, label position in the east/north grid,
# evidence numbers, and a concise interpretation of the public references.
GROUPS = {
    'lib': ('图书馆', (111, -62), '19 20 21 22 23 30 32 33',
            '主楼和裙房共用基座。面向校门的一面有方印和两道横向凹口，湖侧是大面积玻璃。启用报道写地上 8 层、总高 42 米，现场导视只列至 7 楼。模型按导视重建，未建负一层书库。'),
    'gate': ('大学路校门', (397, -141), '05 11 21',
             '以两侧门岗和中间的独立校名石定位。尺寸为整组门区的建模范围，历年照片的石材颜色有变化。'),
    'badge': ('校徽广场', (315, -110), '19 21',
              '入口和图书馆之间的倾斜校徽。尺寸指校徽模型，不含广场和环形花坛。'),
    'zao': ('藻青楼', (247, -227), '12 14 21 46',
            '由校门向内看在左侧。具名图可辨 A、B、C 区，靠主轴一翼有四排窗带和局部架空层。连廊单列。教室为推定复原，2025 年家具清单没有逐室分配表。'),
    'peng': ('彭炳楼', (240, -14), '12 15 21',
             '由校门向内看在右侧。A 区现场导视牌列出一至四层。附院和弧廊的边界、功能仍待核实。'),
    'zhong': ('仲弘楼', (-40, 79), '03 12 20 22 31',
              '临水的专业实验楼。影像显示折转的四层体量、水平线脚和金褐色竖向遮阳。三个分翼合看。采用总图中专业实验楼的设计高度 17.7 米。'),
    'yue': ('悦彬楼', (-63, -109), '14 16 17 22',
            '暂按悦彬楼定位。临近仲弘楼的独立实验楼，简化了原始轮廓的切角。具体归属待校方核对。'),
    'activity': ('学生活动中心', (-106, 175), '03 04 12 31 41',
                 '设计资料给出三层平面和局部吊层，湖侧有通长玻璃和外梯。三层主檐约 15 米，设计图中 20.2 米的高度只用于礼堂高屋顶。'),
    'lake': ('博翠湖', (39, 111), '03 12 20 40',
             '手绘图和 OSM 的水域范围不完整。场景按公开影像补足第二水池。水面标高以校内模型基准为零，未实测水深。'),
    'cui': ('翠竹苑食堂', (232, 227), '09 14 21 44 45',
            '位于教学区、运动场地和第一批学生公寓之间。经营招标明确提到一期食堂二楼。03 号取餐口的实拍未指明楼栋和楼层，精细模型中的首层餐区为推定样段。'),
    'zhi': ('知行苑', (93, 309), '05 08 14 22 23 03 31 41 43',
            '一期学生公寓。地图轮廓有合并和漏绘，按可辨的方位分组。这里的长楼、端部和排位是索引描述，不作官方宿舍编号。临湖两楼按航拍取六层，后排两楼根据迎新报道中的窗列推定为六层。标高仍属估算。S16 与设计图所示 6 号宿舍最吻合，按六层、23.9 米建模。'),
    'second': ('二期宿舍', (-410, 72), '02 07 12 18 31 39',
               '田径场西侧的二期宿舍。两组均由南北翼和连廊组成。北组、南组仅描述相对位置。'),
    'canteen': ('二期食堂', (-302, -32), '02 07 12 18 45',
                '经营招标明确提到二期食堂二楼。临近宿舍的单体按影像补绘，楼栋对应关系、总层数与具体店面尚待现场确认。'),
    'jia': ('甲创楼', (-402, -118), '02 12 18 48',
            '2025 年实验楼改建装饰图显示五层，主翼有天井和采光顶。甲创楼名称来自实景，图纸没有分翼门牌。'),
    'workshop': ('实训中心', (-282, -269), '02 07 12 18 31 48',
                 '装饰图的厂房柱网为 88 × 67.5 米，航拍可见三跨五段屋面。两翼的连接体上部为屋面。屋架高度和室内陈设仍待核实。'),
    'apt': ('教工公寓', (40, -242), '07 14 21 22',
            '位于藻青楼外侧的高层组团。按航拍轮廓估算三栋塔楼，具体用途、编号和层数待核。此处按地理位置从西北排至东南，S 编号沿用清单。'),
    'gym': ('体育馆', (-262, 104), '03 08 12 16 31 47',
            '临路是带馆名的斜向白板，深色玻璃幕墙朝东北篮球场。总图中体育训练中心标为三层，高 22.6 米。面宽和进深仍为估计值。2025 年体测项目在馆内考察，设备点位待核。'),
    'shed': ('白色场棚', (-359, 191), '08 12 16',
             '西北球场附近的小场棚，按五列起伏屋面复建，未确认棚下设备和用途。宽深按体育模块中短边沿局部 X 的底板计算，清单按长边在前记作 40 × 35 米。'),
    'track': ('田径场', (-143, 375), '08 12 16 21',
              '原始轮廓对应内场附近。外圈按常用 400 米跑道拟合，尺寸含安全区，不含西侧看台。未逐段测量。'),
    'west': ('西北球场', (-290, 290), '08 12 16',
             '西北两组硬地球场。划线和球场数量采用体育模块的推断，地块框不包含相邻额外铺地。'),
    'east': ('东北球场', (336, 237), '08 16 21',
             '东北两片硬地。模型按篮球和羽毛球场布置，地块边界有底图依据，运动项目和场线待核。'),
    'soccer': ('足球场', (432, 117), '08 16 21',
               '位于东北球场一侧的独立球场。面宽和进深为地块外包尺寸，不能当作比赛边线长度。'),
}

# Source IDs are stable keys in inventory.csv. Repeat entries denote parts.
PARTS = {
    '1280204336': ('lib', '上部塔楼'),
    'G': ('gate', '门岗与校名石'), 'E': ('badge', '校徽圆盘'),
    '1280204338': ('zao', 'A 区', 'B 区', 'C 区', 'AB 连廊', 'AC 连廊'),
    '1280204337': ('peng', 'A 区', 'B 区', 'AB 连廊'),
    'S13': ('peng', '附院西'), 'S14': ('peng', '附院东'), 'S15': ('peng', '弧廊'),
    '1280204331': ('zhong', '湖侧', '南端', '北院'),
    '1280199191': ('yue', '主体 · 暂定'),
    '1280204340': ('activity', '主体', '西翼'),
    '1280199186': ('cui', '主体'),
    '1280199187': ('zhi', '东翼', '东端'), '1280199190': ('zhi', '西翼', '西端'),
    '1280199188': ('zhi', '北区北排'), '1280199189': ('zhi', '北区南排'),
    'S09': ('zhi', '西北上排', '上排端部'), 'S16': ('zhi', '西北下排', '下排端部'),
    'S03': ('second', '北组南翼', '北组北翼', '北组连廊'),
    'S04': ('second', '南组南翼', '南组北翼', '南组连廊'),
    'S05': ('canteen', '主体'), 'S06': ('jia', '主体'),
    'S07': ('workshop', '横翼'), 'S07C': ('workshop', '连接体'), 'S08': ('workshop', '大跨厂房'),
    'S10': ('apt', '西北座'), 'S11': ('apt', '中座'), 'S12': ('apt', '东南座'),
    'S01': ('gym', '体育馆外壳'), 'S02': ('shed', '场棚外壳'),
}

# East-CCW angles and estimates follow src/yibin_sports.py.
COURTS = {
    '1280204341': ('track', '跑道外圈', -8.468, 97, 181.39),
    '1280204329': ('west', '南组', -43.576, 63.16, 39.92),
    '1280204330': ('west', '北组', -43.679, None, None),
    '1280199184': ('east', '篮球场地', -20.03, 58.51, 65.87),
    '1280199185': ('east', '羽毛球场地', -19.303, 58.03, 15.53),
    '1280204334': ('soccer', '足球场地', -19.178, 52.16, 81.83),
}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def xy(origin, angle, u, v):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return (origin[0] + c*u - s*v, origin[1] + s*u + c*v)


def rect(center, angle, width, depth):
    return [xy(center, angle, i*width/2, j*depth/2)
            for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]


def circle(center, radius):
    return [xy(center, n*10, radius, 0) for n in range(36)]


def path(points, close=True):
    # The survey is north-positive. SVG uses positive Y toward the bottom.
    return 'M' + ' '.join(f'{x:.1f},{-y:.1f}' for x,y in points) + ('Z' if close else '')


def svg_layer(geometry, fill):
    return f'<path d="{geometry}" fill="{fill}" fill-rule="evenodd"/>'


def basemap(site):
    strokes = [svg_layer(path(site['outline']), '#d7e7d6')]
    for s in site['surfaces']:
        color = {'paving':'#faf9f0', 'stone':'#eee7d4', 'concrete':'#dadad0',
                 'asphalt':'#c0c9c3', 'sandstone':'#eee9d6', 'grass':'#b4cea2'}.get(s['mat'])
        if color and s['rings']:
            curves = ''.join(path([s['v'][i] for i in ring]) for ring in s['rings'])
            strokes.append(svg_layer(curves, color))
    # Use only individual campus trees. Background groves are outside the plot.
    foliage = []
    for kind,x,y,z,angle,scale,*_ in site['props']:
        if kind in {'camphor','willow','ginkgo','sapling','plum'} and abs(x)<510 and abs(y)<415:
            radius = (2 if kind=='sapling' else 3.6)*scale
            if z<1:
                foliage.append(f'<circle cx="{x:.1f}" cy="{-y:.1f}" r="{radius:.1f}"/>')
    strokes.append('<g fill="#79aa83" opacity=".48">'+''.join(foliage)+'</g>')
    strokes.append(f'<path d="{path(site["outline"])}" fill="none" stroke="#7d998b" stroke-width="1.4"/>')
    return ''.join(strokes)


def build_data(site, survey):
    groups = {k:dict(name=name, label=label, refs=refs.split(), note=note, parts=[])
              for k,(name,label,refs,note) in GROUPS.items()}
    shapes, seen = [], {}

    def add(group, title, source, center, dims, yaw, levels, evidence, geom, kind, **extra):
        parts = groups[group]['parts']
        idx = len(parts)
        parts.append(dict(title=title, source=source, xy=center, dims=dims,
                          angle=yaw, levels=levels, evidence=evidence, **extra))
        if source.isdigit():
            raw = survey[source]['properties']
            parts[-1]['osm'] = [raw['timestamp'][:10], raw['area_m2'], raw['version']]
        return (f'<path data-key="{group}" data-index="{idx}" class="part {kind}" '
                f'fill-rule="evenodd" d="{geom}"><title>'
                f'{escape(groups[group]["name"])} · {escape(title)}</title></path>')

    inventory = read_csv(DATA/'inventory.csv')
    for row in inventory:
        sid = row['来源 ID']
        group, *labels = PARTS[sid]
        count = seen.get(sid, 0)
        seen[sid] = count+1
        center = float(row['东 m']),float(row['北 m'])
        width,depth = float(row['面宽 m']),float(row['进深 m'])
        angle = float(row['绕 Z 度'])
        kind = row['生成模板']
        method = 'OSM 分翼' if sid.isdigit() else '影像补绘'
        if sid in ('E','G'):
            method = '实景推位'
        if kind == 'sport':
            height,angle = (float(row['檐高估计 m']),angle) if sid=='S01' else (10,-43.5)
            if sid=='S02':
                width,depth = 34.86,39.88
            court = False
        else:
            height = float(row['檐高估计 m'])
            item = next(b for b in site['buildings'] if b['id']==sid and
                        math.dist(b['pose'][:2],center)<.05)
            court = item['court']
            if math.dist(item['size'], (width,depth,height))>.05:
                raise ValueError('Regenerate inventory and site together: '+sid)
        shape = path(circle(center,width/2) if kind in ('rotunda','emblem')
                     else rect(center,angle,width,depth))
        if kind=='training':
            shape = path(item['outline'])
        if court:
            shape += path(rect(center,angle,*court))
        levels = row['层数'] if row['层数'] not in ('0','—') else None
        main = add(group, labels[count], sid, center, [width,depth,height], angle, levels,
                   row['立面依据'], shape, 'osm' if sid.isdigit() else ('inferred' if sid in ('E','G') else 'drawn'),
                   method=method, court=court)
        if kind=='library':
            # Base mass in yibin_landmarks.library. It is not a second building.
            c = xy(center,angle,-11.6,0)
            shapes.append(add('lib','下部裙房','1280204339',c,
                [width+23.2,depth,round(height*17.5/60.5,2)],angle,None,
                '按模型基座推算，不含外接坡道、附楼及栏板。',path(rect(c,angle,width+23.2,depth)),
                'podium',method='裙房推算'))
        shapes.append(main)
    if any(seen.get(sid)!=len(v)-1 for sid,v in PARTS.items()):
        raise ValueError('Inventory parts changed; update labels in PARTS')
    for sid, (group, label, angle, width, depth) in COURTS.items():
        feature = survey[sid]
        center = next((x,y) for code,x,y in site['sports'] if str(code)==sid)
        ring = feature['geometry']['coordinates'][0]
        if width is None:
            xx,yy = zip(*(xy((0,0),-angle,x,y) for x,y in ring))
            width,depth=max(xx)-min(xx),max(yy)-min(yy)
        if group=='track':
            x,y=center
            transform = f'translate({x:.1f} {-y:.1f}) rotate({-angle})'
            field = (f'<g transform="{transform}"><rect class="running" x="-48.5" y="-90.695" '
                     'width="97" height="181.39" rx="48.5"/><rect x="-36.5" y="-78.7" '
                     'width="73" height="157.4" rx="36.5" fill="#9cbe8d"/>'
                     '<rect x="-34" y="-52.5" width="68" height="105" class="field"/>'
                     '<path class="field" d="M-34,0H34"/><circle class="field" r="9.15"/></g>')
            shape = path([xy(center,angle,48.5*math.cos(t),48.5*math.sin(t)+sign*42.195)
                          for sign, start in ((1, 0), (-1, math.pi))
                          for t in (start + math.pi*i/36 for i in range(37))])
            shapes.append(field)
        else:
            shape=path(ring)
        shapes.append(add(group,label,sid,center,[width,depth,None],angle,None,
                          '按公开轮廓及体育模块布置，具体划线待核。',shape,
                          'pitch track' if group=='track' else 'pitch',method='OSM 场地'))
    z=next(s['z'] for s in site['surfaces'] if s['mat']=='water')
    shapes.insert(0,add('lake','双池水面','1280204342',None,[None,None,z],None,None,
                        '水岸由模型的两池连续边界绘制。',path(site['shore'][0]),'lake',
                        method='底图与补绘'))
    for bridge in site['bridges']:
        shapes.append(f'<path d="{path(bridge,False)}" class="bridge"/>')
    return groups, ''.join(shapes)

PAGE = '''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>宜宾校区建筑图册 · 成都工业学院</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5ef;color:#172f36;--green:#145e52;--edge:#dfe5df;--accent:#b04f28;font:14px/1.55 "PingFang SC","Microsoft Yahei","Noto Sans CJK SC",sans-serif}button,select{font:inherit;color:inherit;background:white;cursor:pointer;border:1px solid var(--edge);border-radius:7px;padding:6px 11px}button:hover,select:hover{border-color:#68a495}button:focus-visible,select:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid #d28c34;outline-offset:3px}svg{display:block}header,footer,.bar,.tools,.nav,.line,.refs a,.meta{display:flex;align-items:center}header{height:80px;padding:0 28px;gap:16px;background:#fff;border-bottom:1px solid var(--edge)}#em{width:46px;height:46px;flex:none}h1,h2,p{margin:0}h1{font-size:22px;font-weight:750;letter-spacing:1px}header p, .small{color:#677c77;font-size:12px}header aside{margin-left:auto;line-height:1.6;text-align:right;font:12px/1.85 ui-monospace,monospace;color:#466a61}main{display:grid;grid-template-columns:minmax(0,1fr) 360px;height:calc(100dvh - 122px);min-height:640px}
.map{position:relative;overflow:hidden;background:#edf2ec;display:flex;flex-direction:column}
.bar{padding:15px 18px 0;gap:9px;flex-wrap:wrap;z-index:2}.bar button{background:#ffffffde;font-size:13px;display:flex;align-items:center;gap:7px;border-color:#dbe1db}
.bar button[aria-pressed=true]{background:#e4eee5;border-color:#aac8bb;color:#185a50}.bar button:before{content:"";width:10px;height:10px;border:1px solid #889e96;border-radius:2px}.bar button[aria-pressed=true]:before{background:var(--green);border-color:var(--green);box-shadow:inset 0 0 0 2px #e4eee5}
.tools{margin-left:auto;gap:4px}.tools button{font-size:16px;padding:2px 10px;height:33px}.tools button:last-child{font-size:13px}.tools button:before{display:none}#scale{min-width:46px;text-align:center;font:12px monospace}
.paper{flex:1;position:relative;min-height:0}#map{height:100%;width:100%;position:absolute;inset:0;cursor:grab;touch-action:none;user-select:none}#map.drag{cursor:grabbing}
.north{position:absolute;left:20px;top:12px;text-align:center;color:#1d4e46;font:600 12px/1.3 monospace;pointer-events:none}.north svg{margin:auto}
.key{display:flex;flex-wrap:wrap;gap:7px 17px;align-items:center;padding:5px 20px 13px;color:#536c63;font-size:12px}.key span{display:flex;align-items:center;gap:6px}.key i{width:13px;height:10px;border-radius:2px}
#ruler{display:inline-flex;justify-content:center;font:12px monospace;margin-left:auto;border:solid #39564f;border-width:0 1px 2px;padding-bottom:2px;white-space:nowrap}
.info{overflow-y:auto;background:#fff;border-left:1px solid var(--edge);padding:20px 21px;scrollbar-width:thin}
.nav{gap:6px;margin-bottom:26px}.nav select{min-width:0;flex:1;padding:9px 11px;font-weight:600}.nav button{font-size:20px;line-height:24px;min-width:36px;padding:6px 7px}
.meta{justify-content:space-between;gap:6px}.meta small{color:#5d756e;font:600 12px/1.5 ui-monospace,monospace;letter-spacing:1px}.meta button{background:none;font-size:12px;color:var(--green);padding:4px 6px;border:none}
h2{font-size:26px;letter-spacing:1px;font-weight:720;line-height:1.4;margin:0 0 10px}
.parts{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:15px}.parts button{padding:4px 9px;font-size:12px}.parts button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}
.metrics{padding:15px 12px;background:#f1f5f1;display:grid;grid-template-columns:repeat(3,1fr);border-radius:9px;gap:3px}
.metrics div{display:flex;flex-direction:column;gap:6px;align-items:center}.metrics div+div{border-left:1px solid #d7e2da}.metrics strong{font:600 21px/1.2 ui-monospace,monospace;color:#163e39}.metrics small{font-size:12px;color:#58726b}
.kv{padding:11px 0;border-bottom:1px solid var(--edge)}.line{justify-content:space-between;gap:12px;font-size:13px;padding:4px 0;align-items:baseline}.line b{text-align:right}.line span{color:#5f7770;flex-shrink:0}.line b{font:550 13px/1.6 ui-monospace,monospace}
#kind{color:var(--green);border-bottom:1px dotted #6a968d;font:600 12px/1.75 sans-serif}#kind.weak{color:#995423;border-color:#c4824e}
h3{font-size:14px;letter-spacing:.4px;margin:17px 0 7px}#notes{font-size:13px;line-height:1.85;color:#425c55}
.refs a{color:#234941;text-decoration:none;gap:9px;font-size:12px;line-height:1.6;padding:7px 0;border-bottom:1px solid #edf1ec}
.refs a:after{content:"↗";margin-left:auto;color:#69958c}.refs a:hover{text-decoration:underline}.code{padding:1px 4px;color:#2a655b;background:#e8f1ec;font:11px/1.6 monospace;border-radius:3px}
details{color:#536e68;font-size:12px}summary{cursor:pointer;color:var(--green);font-weight:600;margin:17px 0 7px}details p{padding-bottom:9px}a{color:var(--green)}
footer{height:42px;background:#fff;border-top:1px solid var(--edge);padding:0 23px;justify-content:space-between;gap:12px;color:#637a72;font-size:11.5px}footer a{text-decoration:none}
.part{fill:#487e78;stroke:#285d58;stroke-width:1.25;cursor:pointer;transition:fill .1s}.part.drawn{fill:url(#hatch);stroke:#aa6d31}.part.inferred{fill:#916b9b;stroke:#64466b}.part.podium{fill:#abcfbb;stroke-dasharray:4 2}.part.pitch{fill:#92b9a1;stroke:white}.part.lake{fill:#83c8d5;stroke:#5599a7;stroke-width:1.6}
.part.track{fill:transparent;stroke:#fff}.part.sibling{stroke:#ad5426;stroke-width:2.5}.part.chosen{stroke:#973719;stroke-width:2.5;fill:#e47845}.part.chosen.track{fill:#de774246;stroke-width:3.5}.part.chosen.lake{fill:#5dabbc;stroke-width:3.5}.part.podium.chosen+.part.sibling{fill:#fff3;stroke:#65432b;stroke-dasharray:3 2}.part.inferred.chosen[data-key=badge]{stroke-width:3.8}.part:hover{stroke:#c75c32;stroke-width:3;filter:brightness(1.09)}
.bridge{fill:none;stroke:#fffdf5;stroke-width:6px;pointer-events:none}.linework{stroke:#533a72;stroke-dasharray:5 3;stroke-width:1.8;fill:none;pointer-events:none}
.field{fill:none;stroke:#fffc;stroke-width:1.4}.running{fill:#ce8062;stroke:#fffe;stroke-width:1.4}.mark{font-size:16px;font-weight:700;fill:#183e38;stroke:#f9fcf4;stroke-linejoin:round;stroke-width:5;paint-order:stroke;cursor:pointer;text-anchor:middle;dominant-baseline:middle}.mark.chosen,.mark:hover{fill:#a23c16}.mark.water:not(.chosen){fill:#185763;letter-spacing:2px;font-size:16px}.hide{display:none!important}
@media(max-width:1150px){main{grid-template-columns:minmax(0,1fr) 315px}.info{padding:16px}.key{gap:6px 11px;padding:5px 13px 11px}.bar{padding:12px 12px 0;gap:5px}}
@media(max-width:850px){header{height:68px;padding:0 16px;gap:11px}h1{font-size:19px}#em{width:38px;height:38px}header aside{display:none}main{display:block;height:auto;min-height:0}.map{height:clamp(438px,72dvh,690px)}.info{border-left:0;border-top:1px solid var(--edge);overflow:visible;padding:17px 20px}.nav{margin-bottom:14px}.bar button{font-size:12px;padding:5px 8px}.tools{gap:2px}.tools button{height:30px;font-size:15px;padding:0 8px}.tools button:last-child{font-size:12px}#scale{display:none}.key{font-size:11px}.north{top:10px;left:12px}footer{padding:12px 16px;flex-wrap:wrap;height:auto;gap:5px}}
@media(max-width:490px){.map{height:clamp(390px,55dvh,520px)}.bar{padding:10px 9px 0;gap:5px}.bar button{padding:5px 7px;gap:4px}.tools button{padding:0 8px}.key{gap:6px 10px}.north svg{height:26px}.info{padding:15px}h2{font-size:23px}}
@media print{main{min-height:0;display:grid;grid-template-columns:2fr 1fr;height:auto}.info{overflow:visible}.map{height:680px}.bar,.nav,.meta button{display:none}body{print-color-adjust:exact}}
</style>
<header>
<svg id="em" viewBox="0 0 48 48" aria-hidden="true">
<rect width="48" height="48" rx="9" fill="#145e52"/>
<path fill="#eef4e7" fill-rule="evenodd" d="M8 11H40V37H8Z M8 26H31V29H8Z M17 18H40V21H17Z"/>
<path stroke="#145e52" stroke-width="2.4" stroke-dasharray="3 2" d="M11 15H38M11 33H38"/>
<path fill="#da7548" d="M21 21h7v5h-7z"/></svg>
<div><h1>宜宾校区建筑图册</h1><p>成都工业学院　·　大学路三段 9 号</p></div>
<aside>CDTU　/　YIBIN<br>104.6910081° E　28.8321458° N</aside>
</header>
<main>
<section class="map" aria-label="建筑位置及轮廓">
<div class="bar"><button id="names" aria-pressed="true">楼名</button><button id="raw" aria-pressed="false">OSM 原轮廓</button>
<div class="tools"><button id="minus" aria-label="缩小">−</button><span id="scale">100%</span><button id="plus" aria-label="放大">+</button><button id="reset">全图</button></div></div>
<div class="paper">
<svg id="map" viewBox="-500 -421 1020 842" aria-label="宜宾校区总图，正北朝上。可在详情区切换楼组和部件。">
<defs>
<pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M100 0H0V100" fill="none" stroke="#bacfc4" stroke-width=".85"/></pattern>
<pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="8" height="8" fill="#e5ba79"/><path d="M1 0V8" stroke="#f7d896" stroke-width="2.6"/></pattern>
</defs>
<rect x="-1500" y="-1200" width="3000" height="2400" fill="url(#grid)"/>
@@BASE@@
<g id="buildings">@@SHAPES@@</g>
<g class="linework hide" id="lines"><path d="@@LINES@@"/></g>
<g id="labels">@@LABELS@@</g>
</svg>
<div class="north">N<svg width="30" height="39" viewBox="0 0 30 39"><path d="M15 3L5 34L15 26L25 34Z" fill="#fff" stroke="#1d4e46"/><path d="M15 3L5 34L15 26Z" fill="#1d4e46"/></svg></div>
</div>
<div class="key">
<span><i style="background:#487e78"></i>底图分翼</span>
<span><i style="background:repeating-linear-gradient(35deg,#e5ba79 0 4px,#f7d896 4px 6px)"></i>影像补绘</span>
<span><i style="background:#916b9b"></i>实景推位</span>
<span><i style="background:#e47845"></i>选中</span>
<span id="linekey" class="hide"><i style="height:0;border-top:2px dashed #533a72"></i>原线</span>
<span id="ruler"></span></div>
</section>
<section class="info" aria-label="建筑详情">
<div class="nav"><select id="groups" aria-label="选择楼组或场地"></select><button id="prev" aria-label="上一处">‹</button><button id="next" aria-label="下一处">›</button></div>
<div class="meta"><small id="counter"></small><button id="focus">◎　放大定位</button></div>
<h2 id="title" aria-live="polite"></h2>
<div class="parts" id="parts"></div>
<div class="metrics" id="metrics"></div>
<div class="kv" id="coords"></div>
<h3>校准依据</h3>
<div id="kind"></div><p id="notes"></p>
<div id="facts" class="kv"></div>
<h3>参考资料</h3>
<div class="refs" id="links"></div>
<details><summary>图层、坐标与精度说明</summary>
<p>图面朝北，米制格网间距 100 米。可滚轮缩放、拖动平移，也可用上方按钮及楼组目录切换。启用原轮廓后，紫色虚线显示 OSM 建筑、运动地块与水域。</p>
<p>使用 WGS84 局部等距方位投影，原点为 104.6910081° E、28.8321458° N。东、北为建模中心相对原点的偏移，旋转为局部 X 轴自正东逆时针的角度，不能当作正门朝向。</p>
<p>此处索引按楼组或场地组织。楼翼、连廊、上下层和附院分别显示，不代表独立楼栋数。天井按模型参数示意，树木为场景中的布置位置。高度、层数及指标均含推断。</p>
<p>依据场景清单、公开地图、设计资料及实景影像绘制。资料编号对应 references/yibin.csv，外部原文链接需联网打开。图册离线可用，不能用于施工、导航或权属认定。</p>
</details>
</section></main>
<footer><span>公开资料复建　·　建筑尺寸与层数为模型参数，未经现场测绘</span><span><a target="_blank" rel="noopener" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>　·　<a href="https://opendatacommons.org/licenses/odbl/1-0/" target="_blank" rel="noopener">ODbL 1.0</a></span></footer>
<script>
const data=@@DATA@@, refs=@@REFS@@, ids=Object.keys(data), $=id=>document.getElementById(id), map=$('map');
const fmt=n=>Number(n.toFixed(2)).toString(), pad=n=>String(n).padStart(2,'0');
let current='lib',part=0,z=1,cx=10,cy=0,drag=null,moved=false;
const small=new Set(['lib','gate','zao','peng','cui','zhi','activity','second','workshop','track','apt','lake']);
function redraw(){
  let w=1020/z,h=842/z;
  cx=Math.max(-500+w/2,Math.min(520-w/2,cx));
  cy=Math.max(-421+h/2,Math.min(421-h/2,cy));
  map.setAttribute('viewBox',[cx-w/2,cy-h/2,w,h].join(' '));
  $('scale').textContent=Math.round(z*100)+'%';
  let unit=map.getScreenCTM().a, metres=unit<.53?200:unit<1.1?100:unit<2.4?50:unit<4.5?20:10;
  $('ruler').style.width=(unit*metres)+'px';
  $('ruler').textContent=metres+' m';
  for (const t of $('labels').children){
    const selected=t.dataset.key===current;
    const dense=unit<.62 && !small.has(t.dataset.key);
    t.classList.toggle('hide',dense&&!selected);
    t.style.fontSize=(Math.min(30,Math.max(4,Math.max(12,Math.min(17,17*unit))/unit)))+'px';
  }
}
function point(event){
  const p=map.createSVGPoint();p.x=event.clientX;p.y=event.clientY;
  return p.matrixTransform(map.getScreenCTM().inverse());
}
function zoom(f,p){
  const nz=Math.min(7,Math.max(1,z*f));
  if(p){cx=p.x+(cx-p.x)*z/nz;cy=p.y+(cy-p.y)*z/nz}
  z=nz;redraw()
}
function focusPart(){
  const p=data[current].parts[part], c=p.xy||data[current].label;
  cx=c[0];cy=-c[1];
  z=p.xy?Math.min(5,Math.max(2.3,300/Math.max(p.dims[0],p.dims[1]))):1.8;
  redraw()
}
function metric(name,n){return '<div><small>'+name+'</small><strong>'+(n==null?'—':fmt(n))+'</strong></div>'}
function line(name,value){return '<div class="line"><span>'+name+'</span><b>'+value+'</b></div>'}
function text(t){const n=document.createElement('span');n.textContent=t;return n.innerHTML}
function select(key,i=0,recenter=false){
  current=key;part=i;
  const g=data[key],p=g.parts[i],lake=key==='lake';
  $('groups').value=key;
  $('counter').textContent=pad(ids.indexOf(key)+1)+' / '+pad(ids.length)+'　·　'+(g.parts.length>1?g.parts.length+' 个部件':'单项');
  $('title').textContent=g.name;
  $('parts').replaceChildren(...g.parts.map((item,j)=>{
    const button=document.createElement('button');button.textContent=item.title;
    button.setAttribute('aria-pressed',String(i===j));
    button.onclick=()=>{select(key,j,z>1.3);$('parts').children[j].focus({preventScroll:true})};
    return button;
  }));
  $('metrics').innerHTML=lake?metric('模型水面 · m',p.dims[2])+metric('水深',null)+metric('实测水位',null):
    metric('面宽 · m',p.dims[0])+metric('进深 · m',p.dims[1])+metric('估高 · m',p.dims[2]);
  $('coords').innerHTML=p.xy?line('东 / 北 · m',fmt(p.xy[0])+' / '+fmt(p.xy[1]))+
     line('旋转角',fmt((p.angle+360)%360)+'°')+(p.levels?line('模型层数',p.levels+' 层'):'')+
     (p.court?line('天井 · m',p.court.join(' × ')):''):line('范围','湖面和西侧延伸水域');
  $('kind').textContent=p.method;
  $('kind').className=/补绘|推/.test(p.method)?'weak':'';
  $('notes').textContent=g.note+(p.evidence.endsWith('。')?p.evidence:'');
  $('facts').innerHTML=(p.evidence.endsWith('。')?'':line('立面依据',text(p.evidence)))+
      line(p.osm?'OSM way':'场景标识',p.source);
  if(!$('lines').classList.contains('hide')){
    $('facts').innerHTML+=p.osm?
      line('原轮廓版本',p.osm[0]+' · v'+p.osm[2])+line('整幅原轮廓面积',fmt(p.osm[1])+' m²')+
      '<p class="small">原轮廓可能覆盖多个楼翼或部分场地。面积仅供核对底图。</p>':
      '<p class="small">此部件没有对应的 OSM 平面，位置与尺寸均含推断。</p>';
  }
  $('links').replaceChildren(...g.refs.map(code=>{
     const ref=refs[code],a=document.createElement('a');
     a.href=ref[1];a.target='_blank';a.rel='noopener';a.title=ref[2];
     a.innerHTML='<span class="code">Y'+code+'</span><span>'+text(ref[0])+'</span>';return a;
  }));
  for(const el of map.querySelectorAll('[data-key]')){
    const related=el.dataset.key===key, on=related&&(el.dataset.index==null||Number(el.dataset.index)===i);
    el.classList.toggle('chosen',on);el.classList.toggle('sibling',related&&!on);
  }
  if(recenter&&z>1.3) focusPart(); else redraw();
}
for(const key of ids) $('groups').add(new Option(data[key].name,key));
$('groups').onchange=e=>select(e.target.value,0,true);
$('prev').onclick=()=>select(ids[(ids.indexOf(current)+ids.length-1)%ids.length],0,true);
$('next').onclick=()=>select(ids[(ids.indexOf(current)+1)%ids.length],0,true);
$('focus').onclick=focusPart;
$('plus').onclick=()=>zoom(1.35);
$('minus').onclick=()=>zoom(1/1.35);
$('reset').onclick=()=>{cx=10;cy=0;z=1;redraw()};
function toggle(id,...layers){
  const active=$(id).getAttribute('aria-pressed')==='true';
  $(id).setAttribute('aria-pressed',String(!active));
  layers.forEach(name=>$(name).classList.toggle('hide',active))
}
$('names').onclick=()=>toggle('names','labels');
$('raw').onclick=()=>{toggle('raw','lines','linekey');select(current,part)};
map.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-Math.sign(e.deltaY)*.17),point(e))},{passive:false});
map.onpointerdown=e=>{
  if(e.button!==0||drag)return;
  drag={x:e.clientX,y:e.clientY,cx,cy,id:e.pointerId,target:e.target.closest('[data-key]')};
  moved=false;map.setPointerCapture(e.pointerId)
};
map.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(Math.hypot(dx,dy)>4)moved=true;
  if(!moved)return;
  map.classList.add('drag');
  const unit=map.getScreenCTM().a;cx=drag.cx-dx/unit;cy=drag.cy-dy/unit;redraw();
};
map.onpointerup=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const el=drag.target;
  if(!moved&&el)select(el.dataset.key,Number(el.dataset.index||0));
  drag=null;map.classList.remove('drag')
};
map.onpointercancel=()=>{drag=null;map.classList.remove('drag')};
window.addEventListener('resize',redraw);
select('lib');
</script></html>
'''


def main():
    site = json.loads((DATA/'site.json').read_text(encoding='utf-8'))
    features = json.loads((DATA/'survey/campus_m.geojson').read_text(encoding='utf-8'))['features']
    survey = {str(f['properties']['osm_id']):f for f in features}
    groups, shapes = build_data(site, survey)
    lines = ''.join(path(f['geometry']['coordinates'][0]) for f in features
                    if f['properties']['kind'] in ('building','sport','water'))
    labels = ''.join(f'<text data-key="{k}" x="{g["label"][0]}" y="{-g["label"][1]}" '
                     f'class="mark {"water" if k=="lake" else ""}">{escape(g["name"])}</text>'
                     for k,g in groups.items())
    refs = {r['id'][1:]:[r['title'].split(' / ')[0],r['url'],r['source']+' · '+r['evidence']]
            for r in read_csv(ROOT/'references/yibin.csv')}
    assert all(code in refs for g in groups.values() for code in g['refs'])
    def script(value):
        return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<', r'\u003c')
    html = (PAGE.replace('@@BASE@@',basemap(site)).replace('@@SHAPES@@',shapes)
            .replace('@@LINES@@',lines).replace('@@LABELS@@',labels)
            .replace('@@DATA@@',script(groups)).replace('@@REFS@@',script(refs)))
    if len(html.encode())>=1_000_000:
        raise ValueError('Atlas exceeds 1 MB')
    OUT.write_text(html,encoding='utf-8')
    print(f'{OUT.name}  {len(groups)} groups, {len(html.encode()):,} bytes')


if __name__ == '__main__':
    main()
