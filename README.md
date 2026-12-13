# 成都工业学院 · 三维校园

[![大学路正轴，宜宾校区三维场景渲染](docs/yibin/iterations/axis.jpg)](https://emoera.github.io/cdtu-3d/)

**[进入宜宾校区](https://emoera.github.io/cdtu-3d/)** · [直接步行](https://emoera.github.io/cdtu-3d/web/?view=4) · [走进图书馆](https://emoera.github.io/cdtu-3d/web/?view=11) · [模型对照](https://emoera.github.io/cdtu-3d/compare/) · [建筑图册](https://emoera.github.io/cdtu-3d/atlas.html) · [下载工程](https://github.com/emoera/cdtu-3d/releases/tag/yibin-v0.1.0) · [成片抽帧](docs/yibin/delivery.md) · [八个机位的前后对比](docs/yibin/iterations.md) · [建模和渲染步骤](docs/yibin/production.md)

[西南实训楼漫游](https://emoera.github.io/cdtu-3d/web/?view=12) · [按图纸重建前后](https://emoera.github.io/cdtu-3d/compare/#training) · [公开图纸与校准方法](docs/yibin/training.md) · [采购资料如何区分校区](docs/yibin/fitout-sources.md)

[走进学生活动中心大礼堂](https://emoera.github.io/cdtu-3d/web/?view=13) · [礼堂内景与座位量算](docs/yibin/theatre.md) · [博翠湖北岸木台](docs/yibin/north-terrace.md)

[体育馆漫游](https://emoera.github.io/cdtu-3d/web/?view=14) · [两次影像中的球网位置](https://emoera.github.io/cdtu-3d/compare/#court) · [实训台架尺寸样件](docs/yibin/auto-bench.md) · [工程公告与设计图纸](docs/yibin/public-works.md)

## 一起把校园建起来

**[投一张校园照片](https://github.com/emoera/cdtu-3d/issues/new?template=campus-photo.yml)** · **[看建模教程和提示词](docs/contribute.md)** · **[加入 QQ 群](https://qm.qq.com/q/Zzxkl1IiwC)**

欢迎宜宾、郫都两校区的同学、老师和校友参与共创，还可以参加**瓜分 1000 亿 Token** 活动。

- **有照片就能参与。** 把自己拍摄的、获准公开的非涉密区域照片发到 [项目 Issue](https://github.com/emoera/cdtu-3d/issues/new?template=campus-photo.yml)，注明校区、地点和镜头朝向。随手拍到的教学楼背面、连廊转角和湖边台阶，都能帮助我们核对模型。
- **想自己动手建模？** 用自己的照片和[可直接复制的提示词](docs/contribute.md#想亲手做模型)，让大模型协助编写 Blender 脚本。从一个公告栏或一张长椅开始，核对不同角度后[提交 Pull Request](https://github.com/emoera/cdtu-3d/compare)。

Issue 对所有人公开。上传前请遮挡人脸、车牌、证件和二维码等信息，移除照片定位，并注明允许的使用范围。请勿上传涉密、限制拍摄区域或私人空间的影像。

**[CDTU 郫都/宜宾 建模 · QQ 群 1137720431](https://qm.qq.com/q/Zzxkl1IiwC)**　扫码或点击群名，交流建模方法和活动详情。

<a href="https://qm.qq.com/q/Zzxkl1IiwC"><img src="docs/community/qq-group.png" alt="扫码加入 CDTU 郫都/宜宾 建模 QQ 群 1137720431" width="192" height="192"></a>

## 宜宾校区

大学路三段 9 号。场景由同一套三维几何贯通校门、校徽广场、图书馆、博翠湖、实验实训区、生活区和运动区。可从空中移动到地面，绕到建筑背后，从任意角度观察。全景及镜头使用 Blender 渲染。实时版减少了几何细节、树木实例和材质运算。

- **在线查看**　[图集与三维漫游](docs/yibin/pages.md)可在桌面或手机浏览器打开。按 1–8 切换机位，点「进入三维漫游」开始。
- **离线漫游**　解压 Web 包，运行 `python3 start.py`。在浏览器中按数字键选择机位，拖动鼠标转向，WASD 移动。[按键、手机操作及离线使用](web/README.md)
- **编辑**　用 Blender 5.2 LTS 打开工程。按小键盘 0 切换相机。时间线 1–1440 帧对应八个镜头。首版附件已打包贴图、中文字形和楼组资料。[工程接口](docs/integration.md) · [相机与轨迹](docs/yibin/camera.md)
- **查证**　[北向地图](data/yibin/survey/index.svg) · [楼组与分翼清单](data/yibin/inventory.csv) · [空间配准](docs/yibin/survey.md) · [实景考证](docs/yibin/research.md) · [航拍投影误差](docs/yibin/registration.md) · [来源索引](references/yibin.csv) · [复核报告](docs/yibin/review.md)
- **宜宾室内研究**　[报告厅四个机位与座位推算](docs/yibin/forum.md) · [体育馆侧窗](https://emoera.github.io/cdtu-3d/compare/#ribs) · [翠竹苑售餐口](https://emoera.github.io/cdtu-3d/compare/#hatch)
- **新增参考**　[公开工程公告及设计图](docs/yibin/public-works.md) · [室内采购与实景核对](docs/yibin/fitout-sources.md) · [校园视频时间码](docs/yibin/video-research.md)

这是公开资料复建的外景模型。底图和实景可以核对若干主楼、主轴与湖岸的关系。部分楼群属于估测轮廓，遮挡面、门窗、层高、植被和车辆位置有推断成分。未按房间还原室内，也未完整建模校外街区。不能用于施工、导航或权属认定。每个校区的空间原点和资料独立管理，[制作计划](docs/plan.md)列出验收依据。

## 写实度复核

[独立审片、室内对比与迭代记录](docs/yibin/realism.md) · [教室与窗后空间](docs/yibin/facades.md) · [屋面](docs/yibin/roofs.md) · [校外山林与路网](docs/yibin/outskirts.md)

开发分支正在做新一轮复核。网页和发布附件仍对应首版。

## 数据与权利

[材质与全景天光](assets/realism/sources.json)来自 Poly Haven，按 CC0 提供，原作者和校验值随清单保存。林地分类依据 [ESA WorldCover 2021 v200](https://doi.org/10.5281/zenodo.7254221) 的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 数据。

Derived from ESA WorldCover 2021 v200 © ESA WorldCover project / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

地图及其派生数据库含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.

[字体许可](assets/fonts/OFL.txt)随源代码提供。查看器使用 Three.js，离线包内含 MIT 许可。第三方照片、宣传片和底图只用于研究比对，未作为贴图分发。[校徽图源](https://www.cdtu.edu.cn/images/logo.png)来自成都工业学院官网，用于辨识复建对象。本项目为独立制作。
