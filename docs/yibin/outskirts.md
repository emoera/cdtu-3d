# 宜宾校区的街区、滨水与远山

[校外场景数据](../../data/yibin/survey/outskirts.json)沿用[校区米制坐标](survey.md)。资料窗口为 104.676° 至 104.706° E、28.820° 至 28.845° N。OSM 接口会返回跨出窗口的整条线，外景据此裁至 X −1,525 至 1,540 米、Y −1,650 至 1,450 米。边缘覆盖不连续。校外建筑只适合作为校园镜头背景。

## 资料能支持哪些判断

| 对象 | 可核对的依据 | 造型中的估计 |
|---|---|---|
| 邻校及体育场 | [宜宾学院临港校区](https://www.openstreetmap.org/way/849081798)、[成都理工大学宜宾校区](https://www.openstreetmap.org/way/849081800)及周边，共使用 61 个建筑面和 8 个运动设施面 | 建筑层数、逐开间窗洞、外墙、设备、跑道外缘按体量推断。重叠的 1280201974 标记为 layer=1，按架空构件在相邻墙面截断 |
| 大学路对面 | [西南大学宜宾研究院](https://www.openstreetmap.org/way/1237724624)只有用地边界。北侧街对面另有楼群 | 地块内 5 个楼体，北街以北 3 个，另设 7 栋临路低屋。依道路方向和可用面积安排，未核实各栋轮廓、层高或使用单位 |
| 山间散户 | [ESA WorldCover 2021 v200](https://doi.org/10.5281/zenodo.7254221) 的 10 米建设用地分类 | 排除校园、邻校、路网、陡坡及水域，在余下候选区模拟 70 栋坡顶低屋。分类像元不能识别具体住户、建筑数量或单体尺寸 |
| 大学路与站点 | OSM 723631024、860266822 为大学路双向中心线。[成都工业学院站](https://www.openstreetmap.org/node/12407592405)的点位为 (383.56, −206.77) 米，距两条路中心分别约 9.48 和 9.66 米 | 根据中间带宽设置站台与雨棚。路灯、树位、标线、车辆为场景布置。1237725571、1237725573 仍标施工，按延长路基表示，不能据此推定已通车 |
| 水体和坡道 | 685190062、1231076672、1280162906 为水面，1231620461 为溪流中心线 | 中断区域用约 8.5 米宽的水道衔接，经过道路处收口。水位、岸线宽度、跨水处的暗渠及护坡结构未经实测 |
| 山间杆塔 | [川观新闻正轴航拍 Y21](https://sichuan.scol.com.cn/xwtg/202304/58880417.html) 可见山腰杆塔，参照[相机解算](registration.md) | 原图 1,700 × 944，选择近似塔顶 (718,366)、(985,368)、(1276,358) 像素。沿对应视线搜索高于地形约 30 米的点，放置 3 座简化塔。单张照片不能确定塔位、塔高或实际线路连接 |

建筑数据中的正编号对应 OSM way，负编号为推定对象。相邻关系和开敞空间也用 [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9) 做了目视核对，影像日期待核。没有将第三方实拍或卫星图作为贴图或随包资源。

## 地形衔接与检查

[生成脚本](../../tools/yibin_outskirts.py)将 104 段路网中心线按道路类型扩宽，扣除原有五段市政道路及人行道。五处续接点用薄坡衔接旧端部路缘。山坡另有两条窄路，在建模时读取地形三角面的高程。[装配脚本](../../src/yibin_outskirts.py)需先调用 `prepare(plan)`，再创建远山，最后执行 `build(plan, col, lod)`。植被可通过 `exclude(x, y)` 查询预留范围，按 1 米行距检索，建筑与路缘外通常预留约 2 米。较低细节档略去外侧树列、支路小径及部分街景。

旧地表模型上有树林、山体和未平整用地。为了让路面和建筑连续，构建时在内存中改写 4,317 个室外格点。将城镇地块及交通廊道的基准面设为相对 0 米，向南自 Y = −600 米起取 0.8% 纵坡。离城市地块 45 至 141 米逐步回到原有高程。远端峥嵘路一带最大改变量接近 56 米，施工前后实地高差未知。场景不宜作现状高程、道路坡度和土方量分析。校界内格点及原始 DSM 文件保持原样。

`python tools/check_yibin_outskirts.py` 核对几何。146 个建筑面彼此无超过 0.05 平方米的重叠。新增建筑、路面、人行道和水体均未占用校内用地。128 棵街树的树干位置避开校界、既有铺装和楼体。四类外部平面共 12,327 个三角形，基准高程与地形插值的顶点最大偏差小于 1 毫米。这项检查只验证构造衔接。Blender 5.2 的三种细节档均通过网格检查，影片档另用 601 × 601 地形验证了道路和农宅贴地取样。

## 邻校院落与街巷复核（R11）

第 91 帧左上方的楼群投回地图后落在[宜宾学院临港校区](https://www.openstreetmap.org/way/849081798)，距本项目校区约一公里。旧模型把它们画成相同的窗带和空屋面，背后的山坡与建筑底部之间缺少过渡。[院落构造](../../src/yibin_precinct.py)按 OSM 外边界建模，并用 [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9) 目视核对屋顶明暗、院落开口、水渠走向及林带。没有把邻校建筑归入成都工业学院的楼栋清单。

- 1280201968、1280201969、1280201970、1280201976、1280201978、1280201980的深色屋顶呈放射状分布，中间留有环形院落。六处屋脊高度取 3.19 米，环廊中心近似为 (−556, −862) 米。廊柱、层高和院内绿化属推定。1280201957 至 1959 及 1280201981 的大轮廓内留出敞口天井，1280201960 采用浅色屋面。
- 第 1、8 镜的背景楼体按公寓、教学、采光连廊等不同形式设置阳台、竖向窗组、檐口、入口雨棚、突出楼梯间及机房设备。屋面设备的样式、用途和具体数量未经核实。坡屋面、栏板和院路均为立体场景几何。
- 15 段估计院路、6 组停车位、临港校区渠岸及地面步道独立于原有 104 条中心线。院路与已有基础道路在不同高程的铺装层上衔接。未测得的水位随周边道路纵坡近似。穿过校外绿地的窄渠只反映远景位置和外观。
- 校外道路 1237724621 和 1237724622 在节点 12407592409 折返。[路侧场景](../../src/yibin_roadside.py)另按 1574360284 表示约 72 米未铺装支路。大学路前场铺装修订后重新筛选街树，避免树位与铺装重合。

院路以每侧 4.675 米缓冲，校外 15 段均避开原有建筑平面。新增院路、水渠和环廊地面与成都工业学院校界最小间距约 80.9 米。额外的 340 个院落树位复用行道树网格，省去单独的高面数树模。Blender 5.2 的建筑和院落两组网格合计 53,491 个三角面（网页档）、107,517 个（影片档）及 108,441 个（精细档），均通过网格验证。上述复核只覆盖模型内部几何关系，周边环境仍属远景推定。

## 复算及署名

直接用包内的派生数据可离线建模。更新底图需要先备份已有 JSON，在项目根执行以下命令。实时下载内容可能与当前数据不同。原始 XML 的 SHA-256 为 `f154d62d3dce6696b47941b60e545d8624b39b8c2c91b634b8b859daf0f44bd5`。

```bash
python -m pip install -r requirements.txt
curl -fsSL 'https://api.openstreetmap.org/api/0.6/map?bbox=104.676,28.820,104.706,28.845' -o /tmp/cdtu-region.osm
python tools/yibin_outskirts.py /tmp/cdtu-region.osm
python tools/check_yibin_outskirts.py
```

- 地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。OSM 衍生空间数据库使用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
- Derived from ESA WorldCover 2021 v200 © ESA WorldCover project / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
- Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. [Copernicus DEM 许可](https://spacedata.copernicus.eu/en/web/guest/collections/copernicus-digital-elevation-model/#Licencing)。
