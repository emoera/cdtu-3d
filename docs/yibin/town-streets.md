# 宜宾大学城的路缘、标线和行道树

[街景生成器](../../src/town_streets.py)只覆盖大学路南段和[三条行驶路线](../../data/yibin/town-mobility.json)经过的支路。在[原有外景](outskirts.md)、[大学城建筑和站点](university-town.md)、植被原型装配完成后调用 `build(scene, plan, col, lod)`。它在宜宾的校外集合中新增实例和网格，沿用场景光照。路面、建筑、地形和成都工业学院校内的模型均保持原位。

## 资料与取舍

- [大学路两幅道路](https://www.openstreetmap.org/way/723631024)及[对向车道](https://www.openstreetmap.org/way/860266822)的走向和连接点来自 OpenStreetMap。[外景数据](../../data/yibin/survey/outskirts.json)和[路口修正](../../data/yibin/survey/junctions.json)给出本场景的车行道及人行道边界。路缘只接在两者相邻处，交叉口内部保持通行。道路数据 © OpenStreetMap contributors，按 [ODbL 1.0](https://www.openstreetmap.org/copyright) 署名。
- [大学城数据](../../data/yibin/survey/university_town.json)给出邻校楼体、站台、校门及已有路口设施的位置。邻校建筑的参考资料见[公开资料表](../../references/yibin.csv)中的 Y67、Y68 和 Y73。道路宽度、斑马线位置、停止线、路灯样式、树种及间距均为场景推定，未经现场逐项测量。未添加校名牌、地标或交通信号灯。
- 路侧设施按路线附近约 34 米的范围筛选，候选点须在局部坐标 `Y < −635 m`。路面基准沿 Y 方向按 0.8% 起坡。沥青、人行道分别高出基准 74 和 134 毫米，标线再高出沥青 9 至 10 毫米。植被根部由[地形三角网](../../data/yibin/site.json)插值得到高程，路灯基座贴人行道。灯头使用原有材质，不添加光源。
- 通过抵消路面三角形的公共边提取路缘，保留分隔带端头，补齐人行道外侧与草地间的立面。Web 档按[原外景脚本](../../src/yibin_outskirts.py)中相同的节距和相位补白色车道虚线。影片和精细档保留已有虚线、行道树和支路灯，避让其位置。树木和绿篱复用[原有植被](../../src/botany.py)的网格、法线与贴图。

## 导出后的检查

在仓库根目录使用 Blender 4.3.2 生成 Web 档，验收脚本使用项目已有的 NumPy 和 Shapely。

```bash
blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/build.py -- \
  --campus yibin --quality web --traffic live --glb
python tools/verify_town_streets.py --glb outputs/yibin/CDTU-Yibin.glb
python tools/plan_town_mobility.py --check --step .125 --glb outputs/yibin/CDTU-Yibin.glb
```

本版 Web 档生成 10,948 米路缘、142 盏路灯、488 株行道树及 1,006 个绿篱和灌丛实例。路缘与附属设施、标线、两种灯具共用 4 个新网格，合计 12,010 个独立三角面。6 个植被网格复用已有原型。灯柱中心距沥青最近 0.519 米，树干最近 4.292 米，绿篱中心最近 2.717 米。

[街景检查](../../tools/verify_town_streets.py)读取实际导出的世界坐标。新增标线投影面积约 866.56 平方米，未越出沥青，也未与原标线或彼此重合。9 次让行逐一对应 9 条停止线，车辆保守包围盒的前缘距线 0.226 至 0.790 米。4 个街景机位在开场 8 至 12 秒中，每半秒检查目标车辆中心及八角，共 981 条视线均未被新增设施挡住。此项抽样仅检查新增街景和指定车辆。

[路线检查](../../tools/plan_town_mobility.py)在水平投影中以至多 0.125 米的步长，连接相邻姿态的车身四角形成连续扫掠区域，含转弯和首尾接缝。小汽车保留 4.8 × 2.2 米，两轮车含骑手倾斜保留 2.1 × 1.24 米。对坡面校正后的三角面在基准以上 0.09 至 2.60 米截取障碍物，另行检查轮胎支撑。

| 路线 | 扫掠区域数量 | 与路侧障碍物的最小水平间距 |
|---|---:|---:|
| 大学路与成都理工大学北门对侧街区 | 13,249 | 0.488 米 |
| 大学路与宜宾学院临港校区 | 10,331 | 0.485 米 |
| 成都理工大学宜宾校区支路 | 5,968 | 0.423 米 |
