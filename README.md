# 成都工业学院（CDTU）三维校园漫游

**[宜宾校区](https://emoera.github.io/cdtu-3d/web/?view=4)** · **[郫都校区](https://emoera.github.io/cdtu-3d/web/?campus=pidu)** · **[宜宾大学城](https://emoera.github.io/cdtu-3d/web/?campus=yibin&scope=town)** · [校园影像与图册入口](https://emoera.github.io/cdtu-3d/)

双校区和大学城可在本地审阅版体验。公开图集沿用先前的宜宾版本，双校区入口随新版站点发布后生效。

这是一个依据公开资料独立制作的三维校园项目。你可以在浏览器里沿宜宾校区的博翠湖散步，走进图书馆中庭，也可以到郫都校区看九洲湖和长虹会堂。两校区均有部分建筑内景。切换到「宜宾大学城」，还能从空中看大学路沿线的高校和三江科创城。

进入双校区漫游后，点「看室内」进入楼内，点「下一处」轮换。底部菜单可以直接选地点。拖动画面转向，用 WASD 或屏幕方向键移动。手机和电脑均需支持 WebGL 2。[查看操作和离线使用说明](web/README.md)

[![大学路正轴，宜宾校区三维场景渲染](docs/yibin/iterations/axis.jpg)](https://emoera.github.io/cdtu-3d/)

## 一起把校园建起来

**[投一张校园照片](https://github.com/emoera/cdtu-3d/issues/new?template=campus-photo.yml)** · **[看建模教程和提示词](docs/contribute.md)** · **[加入 QQ 群](https://qm.qq.com/q/Zzxkl1IiwC)**

欢迎宜宾、郫都两校区的同学、老师和校友参与共创，还可以参加**瓜分 1000 亿 Token** 活动。

- **有照片就能参与。** 把自己拍摄的、获准公开的非涉密区域照片发到 [项目 Issue](https://github.com/emoera/cdtu-3d/issues/new?template=campus-photo.yml)，注明校区、地点和镜头朝向。随手拍到的教学楼背面、连廊转角和湖边台阶，都能帮助我们核对模型。
- **想自己动手建模？** 用自己的照片和[可直接复制的提示词](docs/contribute.md#想亲手做模型)，让大模型协助编写 Blender 脚本。从一个公告栏或一张长椅开始，核对不同角度后[提交 Pull Request](https://github.com/emoera/cdtu-3d/compare)。

Issue 对所有人公开。上传前请遮挡人脸、车牌、证件和二维码等信息，移除照片定位，并注明允许的使用范围。请勿上传涉密、限制拍摄区域或私人空间的影像。

**[CDTU 郫都/宜宾 建模 · QQ 群 1137720431](https://qm.qq.com/q/Zzxkl1IiwC)**　扫码或点击群名，交流建模方法和活动详情。

<a href="https://qm.qq.com/q/Zzxkl1IiwC"><img src="docs/community/qq-group.png" alt="扫码加入 CDTU 郫都/宜宾 建模 QQ 群 1137720431" width="192" height="192"></a>

## 宜宾校区

**[宜宾校区图集](https://emoera.github.io/cdtu-3d/)** · [直接步行](https://emoera.github.io/cdtu-3d/web/?view=4) · [走进图书馆](https://emoera.github.io/cdtu-3d/web/?view=11) · [模型对照](https://emoera.github.io/cdtu-3d/compare/) · [建筑图册](https://emoera.github.io/cdtu-3d/atlas.html) · [下载宜宾首版工程](https://github.com/emoera/cdtu-3d/releases/tag/yibin-v0.1.0) · [成片抽帧](docs/yibin/delivery.md) · [八个机位的前后对比](docs/yibin/iterations.md) · [建模和渲染步骤](docs/yibin/production.md)

[西南实训楼漫游](https://emoera.github.io/cdtu-3d/web/?view=12) · [按图纸重建前后](https://emoera.github.io/cdtu-3d/compare/#training) · [公开图纸与校准方法](docs/yibin/training.md) · [采购资料如何区分校区](docs/yibin/fitout-sources.md)

[走进学生活动中心大礼堂](https://emoera.github.io/cdtu-3d/web/?view=13) · [礼堂内景与座位量算](docs/yibin/theatre.md) · [博翠湖北岸木台](docs/yibin/north-terrace.md)

[体育馆漫游](https://emoera.github.io/cdtu-3d/web/?view=14) · [两次影像中的球网位置](https://emoera.github.io/cdtu-3d/compare/#court) · [实训台架尺寸样件](docs/yibin/auto-bench.md) · [工程公告与设计图纸](docs/yibin/public-works.md)

大学路三段 9 号。场景由同一套三维几何贯通校门、校徽广场、图书馆、博翠湖、实验实训区、生活区和运动区。可从空中移动到地面，绕到建筑背后，从任意角度观察。全景及镜头使用 Blender 渲染。实时版减少了几何细节、树木实例和材质运算。

- **在线查看**　[图集与三维漫游](docs/yibin/pages.md)可在桌面或手机浏览器打开。按 1–8 切换机位，点「漫游宜宾校区」开始。
- **离线漫游**　解压 Web 包，运行 `python3 start.py`。在浏览器中按数字键选择机位，拖动鼠标转向，WASD 移动。[按键、手机操作及离线使用](web/README.md)
- **编辑**　用 Blender 5.2 LTS 打开工程。按小键盘 0 切换相机。时间线 1–1440 帧对应八个镜头。首版附件已打包贴图、中文字形和楼组资料。[工程接口](docs/integration.md) · [相机与轨迹](docs/yibin/camera.md)
- **查证**　[北向地图](data/yibin/survey/index.svg) · [楼组与分翼清单](data/yibin/inventory.csv) · [空间配准](docs/yibin/survey.md) · [实景考证](docs/yibin/research.md) · [航拍投影误差](docs/yibin/registration.md) · [来源索引](references/yibin.csv) · [复核报告](docs/yibin/review.md)
- **宜宾室内研究**　[报告厅四个机位与座位推算](docs/yibin/forum.md) · [体育馆侧窗](https://emoera.github.io/cdtu-3d/compare/#ribs) · [翠竹苑售餐口](https://emoera.github.io/cdtu-3d/compare/#hatch)
- **新增参考**　[公开工程公告及设计图](docs/yibin/public-works.md) · [室内采购与实景核对](docs/yibin/fitout-sources.md) · [校园视频时间码](docs/yibin/video-research.md)
- **室内机位**　除了图书馆中庭、大礼堂和体育馆，还可从菜单查看二期食堂中庭（推测）、悦彬楼大堂、彭炳弧廊中庭、活动中心多功能厅和[二期食堂用餐区（布局推测）](https://emoera.github.io/cdtu-3d/web/?view=19)。[实景对照](docs/yibin/canteen-evidence.md)能确认宜宾二期食堂与相邻的宿舍楼，内部桌椅和梯位仍待核实。参见[宜宾室内图纸与实拍](docs/yibin/field-notes-1219.md)。

部分楼群轮廓、遮挡面、门窗、层高和室内布局依据影像推定。两校区分别配准，模型不能用于施工、现场导航或权属认定。[制作计划](docs/plan.md)列出验收依据。

- **校友实拍共建**　[仲弘楼广场](https://emoera.github.io/cdtu-3d/web/?view=29)可查看名墙、A/B 区门厅与穿廊。[建模依据](docs/yibin/facades.md) · [宜宾实拍时间码](docs/yibin/film-study.md)

## 郫都校区（中信大道二段 1 号）

纪念园展厅、院子和主轴广场的雕塑位置暂时留空。[查看依据和建模边界](docs/pidu/field-notes-1219.md)。

从[主轴喷泉与校训墙](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=3)出发，可以沿主轴看钟楼图书馆，再到陈毅纪念园和九洲湖。校区还包括教学楼、甲工楼与产教融合实训区、致远居学生宿舍、主田径场和气膜馆。

- **室内机位**　[图书馆中庭](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=9) · [长虹会堂大礼堂](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=10) · [东肆餐厅](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=11) · [陈毅纪念园展厅](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=12) · [气膜羽毛球馆](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=13) · [阅览区](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=14) · [舞台回望](https://emoera.github.io/cdtu-3d/web/?campus=pidu&view=15)
- **资料与架构**　[空间配准与实景核对](docs/pidu/survey.md) · [生产管线与交付验证](docs/pidu/production.md) · [楼组与分翼清单](data/pidu/inventory.csv) · [图书馆入口](docs/pidu/exterior-1219.md) · [室内实拍与模型对照](docs/pidu/field-notes-1219.md) · [实景考证](docs/pidu/research.md) · [室内建模](docs/pidu/interiors.md) · [来源索引](references/pidu.csv) · [两校区研究记录](docs/research.md)

- **长虹会堂**　[两侧入口与标高](docs/pidu/changhong-survey.md) · [舞台、池座与楼座](docs/pidu/changhong-room.md) · [郫都实拍时间码](docs/pidu/film-study.md)

## 宜宾大学城与科创城（6 km × 6 km）

[大学城航拍](https://emoera.github.io/cdtu-3d/web/?campus=yibin&scope=town)与成都工业学院宜宾校区共用一个模型。9 个航拍机位包括大学城全景、大学路科创走廊、三江科创城，以及以下 6 处校园和研究院。

- 宜宾学院临港校区、成都理工大学宜宾校区、成都外国语学院宜宾校区
- 西华大学宜宾校区、四川轻化工大学宜宾校区、西南大学宜宾研究院

周边院校作为外景背景呈现，细节随资料和模型版本而异。浏览器版主要展示建筑轮廓、校门、运动场和路网，部分建筑的位置及高度为推定。周边院校没有室内漫游机位。[大学城建模依据](docs/yibin/university-town.md) · [校外街区、滨水与远山](docs/yibin/outskirts.md)

## 构建与离线漫游

郫都校区使用共享的 `--campus pidu` 入口。以下命令依次导出网页模型、打包郫都离线查看器和保存 Blender 工程。

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- --campus pidu --quality web --glb --out outputs/pidu
python3 tools/package_web.py --campus pidu outputs/pidu/CDTU-Pidu.glb outputs/pidu/CDTU-Pidu-Web.zip
blender -b --factory-startup --python-exit-code 1 -P tools/build.py -- --campus pidu --quality final --save --out outputs/pidu
```

准备好[宜宾网页模型](docs/yibin/web.md)、郫都网页模型和[宜宾图集的八张静帧](docs/yibin/pages.md)后，可用以下命令生成双校区静态站点。省略 `--pidu-glb` 时只打包宜宾校区，已有图集的站点可用 `--viewer-only` 代替 `--stills` 只更新查看器和模型。

```sh
python3 tools/package_pages.py build/www/cdtu-3d --glb outputs/yibin/CDTU-Yibin.glb --pidu-glb outputs/pidu/CDTU-Pidu.glb --stills outputs/stills
```

## 写实度复核

[双校区本轮改动、证据和未确认区域](docs/dual-campus-review.md)

[独立审片、室内对比与迭代记录](docs/yibin/realism.md) · [教室与窗后空间](docs/yibin/facades.md) · [屋面](docs/yibin/roofs.md) · [校外山林与路网](docs/yibin/outskirts.md)

图集、影片和宜宾 v0.1.0 发布附件保留首版。实时漫游中的建筑和机位随模型更新，旧版附件不含后续扩展。

## 数据与权利

[材质与全景天光](assets/realism/sources.json)来自 Poly Haven，按 CC0 提供，原作者和校验值随清单保存。林地分类依据 [ESA WorldCover 2021 v200](https://doi.org/10.5281/zenodo.7254221) 的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 数据。

Derived from ESA WorldCover 2021 v200 © ESA WorldCover project / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

地图及其派生数据库含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.

[字体许可](assets/fonts/OFL.txt)随源代码提供。查看器使用 Three.js，离线包内含 MIT 许可。第三方照片、宣传片和底图只用于研究比对，未作为贴图分发。[校徽图源](https://www.cdtu.edu.cn/images/logo.png)来自成都工业学院官网，用于辨识复建对象。本项目为独立制作。
