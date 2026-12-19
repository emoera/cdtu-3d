# 郫都校区周边六公里地理底图

地图沿用 [郫都校园规划](../../tools/plan_pidu.py) 的 WGS84 方位等距投影，中心在东经 103.8842376°、北纬 30.7902409°。X 向东，Y 向北，单位为米。范围是 X、Y 各 −3,000 至 +3,000 米的正方形，约 36 平方公里。载入时无需再旋转 148.737°，该角度只用于主入口轴线的局部坐标。

## 校外实际分布

按轮廓质心统计，正北端 2 × 1 公里带有 899 个可绘制轮廓，其中 43 个来自 OSM、856 个来自 CMAB。正南端同样大小的范围只有 55 个轮廓。西南侧农田、草地较多，东侧和北侧建成区更密。2021 年的地表覆盖与后建项目存在时间差。建成地类包含道路等硬化地面，不能等同于屋面或作为逐栋布楼依据。

| 区域 | OSM 轮廓 | CMAB 轮廓 | 建成地 | 树木 | 耕地 | 草地 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 东北 | 664 | 1,243 | 67.1% | 18.4% | 8.0% | 1.7% |
| 西北 | 619 | 1,019 | 44.3% | 28.9% | 15.2% | 5.5% |
| 西南 | 147 | 507 | 37.3% | 17.2% | 28.1% | 12.6% |
| 东南 | 121 | 533 | 61.6% | 20.7% | 9.8% | 4.5% |
| 正北端，X ±1,000，Y 2,000 至 3,000 | 43 | 856 | 82.9% | 13.9% | 2.2% | 0.4% |
| 正南端，X ±1,000，Y −3,000 至 −2,000 | 23 | 32 | 24.9% | 26.7% | 28.2% | 14.5% |

四象限覆盖率统计使用全格网，含校园，余项为裸地和水面。轮廓只计校外、未按渲染细节等级裁减。一个建筑群可以有多座塔楼或多片屋面，不能据此声称现场有 4,853 栋独立房屋。

从校园向外核对，北侧可对照 [郫都区图书馆三层轮廓](https://www.openstreetmap.org/way/1413606230)（−297, 445）和[四层轮廓](https://www.openstreetmap.org/way/1413606231)（−306, 454）。两者均为校外区图书馆。东北侧的 [6 幢](https://www.openstreetmap.org/way/1303396858)（87, 346）与 [7 幢](https://www.openstreetmap.org/way/1303396864)（33, 416）均标为 30 层，按住宅层高估算约 93.5 米。东侧可对照[嘉祥讲堂](https://www.openstreetmap.org/way/1308612633)（642, 5），南侧可沿[蓉昌高速](https://www.openstreetmap.org/way/131992930)与[清马路](https://www.openstreetmap.org/way/1463042119)检查弧线和周边绿带。括号为轮廓质心取整至米，名称和层数取自 OSM。

## 数据分层与署名

[OSM 层](../../data/pidu/survey/urban-context.json.gz) 约 182 KiB，含 OSM 派生几何及公开的绘制索引，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。**© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)**。来源为 [Geofabrik 四川](https://download.geofabrik.de/asia/china/sichuan/) 的 [2026-12-18 PBF](https://download.geofabrik.de/asia/china/sichuan/sichuan-261218.osm.pbf)，数据时间为 21:21:19 UTC。变换包括 AEQD 投影、空间裁切、折线简化、宽高估计、水系缓冲合并和可见性选择。保留要素编号，未导出编辑者资料。

[独立 CC 层](../../data/pidu/survey/urban-context.cc.json.gz) 约 319 KiB，以下三项均按 [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) 提供。转换保留原作者、来源和修改说明。

- **Zhang, Yecheng, Zhao, Huimin & Long, Ying (2025)**. [CMAB – The World's First National-Scale Multi-Attribute Building Dataset, v2](https://doi.org/10.6084/m9.figshare.27992417.v2)。[DataCite 授权登记](https://api.datacite.org/dois/10.6084/m9.figshare.27992417.v2) 的 `rightsList` 为 CC BY 4.0。[镜像固定版本](https://huggingface.co/datasets/DannHiroaki/China-Building-Footprints-CMAB-Mirror/tree/54a422e56d7a41fad2b9028710b58d717bead9cd/sichuan) 取 `processed_chengdu20230308_all`。方法见 [Scientific Data 12, 430 (2025)](https://doi.org/10.1038/s41597-025-04730-5)。转换包括 EPSG:3857 转本地米制、整体配准、外圈简化、区域裁切、用途归类和高度取整至分米。
- **Wu, Wanben (2023)**. [CNBH-10 m: A first Chinese building height at 10 m resolution](https://doi.org/10.5281/zenodo.7923866)。用 2020 年模型的 `X103Y31` 栅格辅助校正屋面位置，输出只保留区域配准量及计数。未把栅格高度替代逐栋高度。
- **© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium**. [授权与引用说明](https://esa-worldcover.org/en/data-access)。Zanaga, D., Van De Kerchove, R., Daems, D., De Keersmaecker, W., Brockmann, C., Kirches, G., Wevers, J., Cartus, O., Santoro, M., Fritz, S., Lesiv, M., Herold, M., Tsendbazar, N.E., Xu, P., Ramoino, F., Arino, O. (2022). [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221)。由 N30E102 图幅按本地格心最近邻取样，类别码除以 10 存为数字字符。

CMAB 的独立文件含本区全部符合门槛的轮廓，不写入 OSM 属性或校界距离。相交排除和校界距离只存入公开 ODbL 绘制索引。索引、转换脚本和独立图层一并提供，CC BY 署名和下游使用权保持有效。分发场景时同时附两组署名、许可链接和本页所述修改，保留 ODbL 派生数据的获取方式，勿给 CC BY 内容加数字版权限制。此处没有向 OSM 回传 CMAB 数据的授权。参见 OSMF 的[混合图层说明](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Horizontal_Map_Layers_-_Guideline)与 [CC BY 数据说明](https://blog.openstreetmap.org/2017/03/17/use-of-cc-by-data/)。

## 几何与置信度

- 共有 1,551 个 OSM 轮廓，其中 1,311 个标了层数，1 个另有 `height=34`。其余 239 个参照[旧背景脚本](../../tools/pidu_context.py)按类型估算。面积不超过 120 平方米、标为安保办公室、遮蔽处、厕所或名称以「亭」结尾的小设施按单层 4.2 米估计，本批次共 14 个，列表见 `small_annex_ids`。其中两处校外门卫房 [1308612634](https://www.openstreetmap.org/way/1308612634) 和 [1312222661](https://www.openstreetmap.org/way/1312222661) 均标作学校类型，各约 56 平方米。优先用明确高度，层高假设为工业 5.4 米、学校和零售商业 3.75 米、其他 3.08 米，另加 1.1 米。多座塔楼共用低裙房的轮廓允许嵌套。
- CMAB 有 4,902 个独立图层轮廓。以 5 米为步长在两个方向各搜索 ±40 米，比较 CMAB 屋面和 CNBH 正值像元。保留同一片内部窗口，最佳整体平移为向东 5 米、向南 5 米。198,781 个屋面样本中有 154,165 个获支持，配准后为 157,429 个。邻近解向东 5 米、向南 10 米只少 26 个样本，配准未精确到单栋。CMAB 的 `Function` 和 `Height` 均为模型判断，不能当作场所身份或实测高度。
- 使用 [site.json](../../data/pidu/site.json) 校界。校园车道及路缘最大外伸约 36.2 米，外部 OSM 建筑至少退让 37 米。道路中心线额外退让半个带宽。CMAB 退让 70 米，避开校园 65 米草面外沿。与 OSM 楼体外扩 3 米、车道或轨道外扩 0.5 米、水系相交的 CMAB 轮廓不绘制，剩余 3,302 个。以此避免重复塔楼和堵路，代价是少数贴路屋面被整体舍弃。
- 道路 815 段约 376 公里，步道和自行车道等 535 段，地面或高架轨道 39 段。分离车道分别统计，路宽由道路类型和车道数估计。高架按平面记录，未推测桥跨高度。OSM 校外有 21 对路带与楼体投影相交，主要在高架或棚下车道，含 [941476085](https://www.openstreetmap.org/way/941476085)、[605620012](https://www.openstreetmap.org/way/605620012) 及 [郫县站](https://www.openstreetmap.org/way/542926714)。水面 74 片，含 OSM 水域及开放河道、溪流、沟渠中心线按 12、3.4、1.5 米假设宽度生成的补充带。隧道和涵管不显示。长水系切块以便三角化。
- 建筑按逆时针单外圈记录，不含内庭孔洞。CMAB 在半径 1,500 米内按 1.4 米容差简化，外围按 2.2 米，取至 0.1 米。小于等于 36 平方米的 CMAB 片段及 16 平方米的 OSM 片段不绘制。远景适合核对街区疏密、方向和天际线，不能作为导航、权属或工程依据。

## 读取与复算

两个 gzip 文件解压后均为 UTF-8 JSON。OSM 的 `buildings` 记录为 `[正编号, 用途, 已知层数或0, 高度米, 距校界米, 外圈]`。CC 的对应记录使用 `-merged_id`，层数为 0，距离为空。多片轮廓可能复用同一编号，索引按数组位置读取。OSM 的 `roads`、`paths`、`rail` 记录为 `[way编号, 宽度米, 类型, 折线]`。`water` 是面外圈列表。`building_min_levels` 和 `building_layers` 按字符串形式的 OSM 编号保存架空层数及相对层序。相对层序不能直接换算成米。另有 `bridge_ids` 整数列表标明带桥梁标签的道路线段或轨道。不要再叠加旧 `context.json` 的建筑和路网。

```python
from pathlib import Path
import gzip
import json

survey = Path("data/pidu/survey")
with gzip.open(survey / "urban-context.json.gz", "rt", encoding="utf-8") as f:
    osm = json.load(f)
with gzip.open(survey / "urban-context.cc.json.gz", "rt", encoding="utf-8") as f:
    cc = json.load(f)
draw = list(osm["buildings"])
for i, distance in osm["cmab_draw"]:
    key, use, floors, height, _, ring = cc["buildings"][i]
    draw.append([key, use, floors, height, distance, ring])
```

`cc["cover"]["rows"][j][i]` 从西南角起，列向东、行向北。600 × 600 格，格心坐标为 `(-2995 + 10*i, -2995 + 10*j)`。本区仅有 `1` 树木、`3` 草地、`4` 耕地、`5` 建成地、`6` 裸地及 `8` 常水面。覆盖层完整保留校园区像元，渲染时应让校园实景和九洲湖优先。

[采集脚本](../../tools/collect_pidu_context.py) 在 Blender 外执行。下列版本在 Python 3.12 上复核过。离线校验只需前三项依赖，不发出网络请求。

```sh
python -m pip install numpy==2.5.5 pyproj==3.8.0 shapely==2.2.0
python tools/collect_pidu_context.py --verify

python -m pip install rasterio==1.5.2 pyshp==3.2.0 osmium==4.4.0
python tools/collect_pidu_context.py --cache /tmp/pidu-sources --output /tmp/pidu-rebuilt
```

完整复算下载约 619 MB，文件逐一核对 SHA-256。省级 PBF、市级 SHP 和原始栅格都留在缓存目录。Geofabrik 可能淘汰历史快照，届时可复用随仓库发布的 OSM 几何，重新推导 CC 层与排重索引。也可以用 `--osm-pbf` 指定本地新版四川 PBF，脚本会记录新时间和散列，统计数量将随之变化。

```sh
python tools/collect_pidu_context.py --cache /tmp/pidu-sources \
  --osm-layer data/pidu/survey/urban-context.json.gz --output /tmp/pidu-rebuilt
python tools/collect_pidu_context.py --verify --output /tmp/pidu-rebuilt
```

校验会比对两个文件的引用散列、投影和边界，重算 CMAB 绘制索引，检查可见轮廓方向、有效性、距校界数值和道路净距。按校界、校门与各楼平面矩形、车道、路缘和铺装三角面构成的 3,789 个保护图形再次做相交测试，6,316 个校外面均未侵入。最近的校外建筑投影相距 18.55 米。本批次 4,853 个可绘制建筑轮廓和 74 片水面另用场景的耳切函数核对，共 33,732 个三角形，未发现面积偏差超过 0.015 平方米的轮廓。
