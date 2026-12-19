# 郫都校区三维生产管线与交付验证

本管线通过 `tools/build.py --campus pidu` 无缝接入项目共享构建接口，支持从公开 OSM 矢量到 Blender 工程（`.blend`）、便携 Web 三维模型（`.glb`）及 4K 漫游序列的完整复现。

## 1. 模块架构

| 层级 | 文件 | 职责 |
|---|---|---|
| 数据编译 | `tools/plan_pidu.py` | 投影 `data/pidu/survey/pidu_osm.json`，生成 `campus_m.geojson`、`data/pidu/site.json` 与 `data/pidu/inventory.csv` |
| 景观布景 | `tools/dress_pidu.py` | 生成与 `site.json` SHA-256 锁定的 `data/pidu/dressing.json`（2,229 件蓉城植被与生活构件、138 组标线） |
| 预渲染审核 | `tools/review_pidu.py` | 校验建筑越界/重叠/压水/压场、退化三角面、SHA-256 同步及 1,440 帧镜头碰撞 |
| 植物资产 | `src/pidu_botany.py` | 成都平原校园植物（香樟、银杏、桂花、法桐、垂柳、翠竹、红梅、荷花、芦苇、绿篱、花境），共享 `Botany.sprigs`/`Botany.bark` 图集 |
| 场地与城市 | `src/pidu_environment.py` | 校园分层地表、交通标线、九洲湖玉带桥与湖心亭、558 栋郫都城市背景体块、主轴喷泉水槽与旗台 |
| 校园地标 | `src/pidu_landmarks.py` | 中信大道主校门、11 层钟楼图书馆（背面弧形外凸）、陈毅纪念园合院、校训石墙（人物留空） |
| 建筑立面 | `src/pidu_facades.py` | 13 类建筑模板（含 `curved_teaching`、`teaching`、`lab`、`office`、`activity`、`canteen`、`dorm`、`apartment`、`training`、`bridge`、`rotunda`、`gym`、`service`），全 3 档 LOD |
| 运动场馆 | `src/pidu_sports.py` | 主田径场与膜顶看台、50m 游泳池、西区足球场、西/南区篮排球场及白色斜拉索气膜馆 |
| 电影镜头 | `src/pidu_camera.py` | 8 组平滑运镜（1–1440 帧，24 fps，每段 180 帧，代表帧 91/271/451/631/811/991/1171/1351） |
| 光照与材质 | `src/pidu_look.py` | 郫都区（北纬 30.79°、东经 103.88°）真实太阳方位、成都盆地晴空、水面动态波纹及米制 PBR 节点 |

## 2. 完整复现命令

```powershell
# 1. 编译场地总图、建筑清单与植被布景
python tools/plan_pidu.py
python tools/dress_pidu.py
python tools/review_pidu.py --strict

# 2. 导出并独立校验 Web GLB (LOD 2)
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- --campus pidu --quality web --glb --out outputs/pidu
python tools/check_glb.py outputs/pidu/CDTU-Pidu.glb --expect-botany

# 3. 生成全精度打包工程 (LOD 0) 并独立打开验证
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- --campus pidu --quality final --save --out outputs/pidu
blender -b --factory-startup --python-exit-code 1 -P tools/verify_blend.py -- outputs/pidu/CDTU-Pidu.blend
```

## 3. Blender 5.2.6 LTS 实测验证结果

- **Web GLB (`outputs/pidu/CDTU-Pidu.glb`)**
  - 构建耗时：`5.3 s`；文件大小：`26,658,020` 字节（约 `25.4 MB`）
  - 节点与复用：`2,471` 节点、`2,388` 网格节点、`233` 唯一网格（`66` 组实例化复用，最大复用 `287` 次）
  - 三角面数：`433,648` 唯一三角面 / `1,336,600` 场景总三角面
  - 贴图校验：嵌入 `sprigs`（2048×2048 RGBA，MASK 双面）与 `bark`（512×512 RGB，无误用 normalTexture），通过 `tools/check_glb.py --expect-botany` 全部检查。
- **全精度工程 (`outputs/pidu/CDTU-Pidu.blend`)**
  - 构建耗时：`5.3 s`；对象统计：`2,388` MESH、`83` EMPTY、`28` FONT、`1` CAMERA、`1` LIGHT
  - 集合结构：10 个标准集合完整无缺；字体 `CDTU CJK` 与贴图 `bark.png`/`sprigs.png` 全部打包，缺失外部文件 `0`
  - 相机采样校验：24 个抽检帧最大位置误差 `2.37e-5 m`（< `0.002 m` 阈值），通过 `tools/verify_blend.py` 全部断言。
