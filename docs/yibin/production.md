# 宜宾校区制作说明

## 作品范围

本模型复建校园外部可见空间。可在同一空间内自由选取街道、庭院、屋顶、滨水平台、操场和空中视点。建筑包含外立面、开口、交通连接、部分架空层和屋顶设备，未逐间复原室内。立面并不等同于现场摄影或激光扫描。资料不足的遮挡面、门窗、建筑层高、设备、植物及车辆位置保留推断性质。校外保留过渡道路和山势，未复建完整的大学城和市政街区。

- [实景来源与校区核对](research.md)和[原始链接索引](../../references/yibin.csv)记录 22 条证据。
- [测绘方法](survey.md)、[地图编号](../../data/yibin/survey/index.svg)和[分翼清单](../../data/yibin/inventory.csv)把地理数据和体量近似分开记录。
- [图书馆和校门](landmarks.md)、[教学、实验和居住建筑](facades.md)、[体育设施](sports.md)、[生活设施](../props.md)、[植被](../botany.md)和[光照材质](lookdev.md)分别记录实景依据、建模取舍及部分修正图。
- [相机](camera.md)、[Y21 航拍投影复核](registration.md)、[独立审查与迭代](review.md)、[GLB 与浏览器检查](web.md)记录生成后复核。

## 打开

建议用 Blender 5.2 LTS 打开 `CDTU-Yibin.blend`。单位为米，X 朝东，Y 朝北，Z 朝上。时间线有八个标记，相机从第 1 帧运动到第 1440 帧。按数字小键盘 0 切换相机，使用「视图 → 导航 → 行走导航」或「飞行导航」从当前位置观察。摄影路径不会锁定自由视角。屋顶和门窗属于静态建筑部件，服务于外部观察。进入建筑内部可能看到空腔。

浏览器可使用[本地漫游包](../../web/README.md)。GLB 使用 Y 向上的 glTF 坐标，向量转换为 `(X, Z, -Y)`。在数字地图中使用时先选取相同的 AEQD 原点，再做投影转换。校园对象的原点和估计层数保存在 Blender 的楼组根对象及清单中。

## 重建场景

从仓库根目录运行。已有的数据文件可以直接生成工程。重算空间规划才需要在独立的 Python 环境安装第三方库。不要将系统 Python 的二进制扩展直接导入运行其他 Python 版本的 Blender。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/yibin_supplement.py
.venv/bin/python tools/register_yibin_training.py
.venv/bin/python tools/plan_yibin.py
.venv/bin/python tools/prepare_yibin_junctions.py
.venv/bin/python tools/review_yibin.py
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- \
  --quality final --save --samples 32 --denoise --out outputs/yibin
blender -b --factory-startup --python-exit-code 1 -P tools/verify_blend.py -- \
  outputs/yibin/CDTU-Yibin.blend
blender -b --factory-startup --python-exit-code 1 -P tools/verify_verges.py -- \
  outputs/yibin/CDTU-Yibin.blend
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- \
  --quality web --glb --out outputs/yibin
python3 tools/check_glb.py outputs/yibin/CDTU-Yibin.glb --expect-botany
python3 tools/package_web.py outputs/yibin/CDTU-Yibin.glb outputs/yibin/CDTU-Yibin-Web.zip
```

`--denoise` 需要带 OpenImageDenoise 的 Blender。通过 `--metal` 在受支持的 Apple 芯片上启用 Cycles GPU。脚本默认启动独立的空白场景，输出路径请与手动修改过的文件分开。纹理、公告栏字形和对应许可保存在 assets 目录。导出前会把资源打包，并把磁盘引用改为相对路径。

## 电影与静帧

动画基础版本为 `bce1727`，共八镜，每镜 7.5 秒，按完整三维场景逐帧计算。电影采用 Blender 5.2 的 EEVEE，开启屏幕空间追踪与环境光遮蔽，输出 3840 × 2160，24 fps。渲染序列用 JPEG 97 保存，最后以 FFmpeg 编码为 H.264、BT.709、4:2:0。未生成声音。静帧另用 Cycles 和降噪计算，反射、阴影细节和色彩可能与电影有差别。没有使用校方宣传片画面填补缺帧。

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- \
  --quality movie --engine BLENDER_EEVEE --save --out outputs/film
blender -b outputs/film/CDTU-Yibin-movie.blend --python-exit-code 1 -P tools/film.py -- \
  --out outputs/film --samples 6 --rays
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- \
  --quality final --width 3840 --denoise --samples 16 \
  --render 91,271,451,631,811,991,1171,1351 --out outputs/stills
python3 tools/still_archive.py outputs/stills outputs/CDTU-Yibin-Stills.zip
```

`tools/film.py` 需要 FFmpeg、ffprobe 和 Python 3。支持在相同场景版本、相同帧目录继续缺失帧。更换场景修订时使用新的输出目录，避免混用缓存。要单独重试编码，可运行 `python3 tools/encode.py outputs/film`，新输出目录内不能有同名成片或临时编码文件。

## 数据署名

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.

Noto Sans CJK SC 字体子集遵循 [SIL Open Font License](../../assets/fonts/OFL.txt)。离线查看器内含 Three.js 0.180.0 及其 MIT 许可。校名和校徽仅用于还原校区。第三方实景影像不随工程再分发。

## 街景、蓝调与校验

[蓝调时刻](dusk.md)单独复现校徽和图书馆的夜间照明。街景使用最终工程内的实际坐标，修改当前内存中的相机，输出后退出即可保留原工程动画。

```sh
blender -b outputs/yibin/CDTU-Yibin.blend --python-exit-code 1 -P tools/yibin_street.py -- \
  --out outputs/street --width 3840 --samples 18 \
  --views 01-bike,02-news,03-dorm,05-teaching,06-shore,07-stadium,10-road,12-lake
python3 tools/still_archive.py --street outputs/street outputs/CDTU-Yibin-Extras.zip
python3 tools/check_movie.py outputs/film/CDTU-Yibin-4K.mp4 --report outputs/film/CDTU-Yibin-4K.check.json
```

成片校验器使用 FFmpeg 6 或更新版本，将全部帧按原时序解码并缩小到 128 × 72 计算亮度差。重复整帧、纯色、异常大幅帧间变化和过弱切点进入人工复核列表。合格结果不能排除小物件的抖动、反射噪点或视觉上的不真实。

[成片抽帧、各版本差异及交付核对](delivery.md)
