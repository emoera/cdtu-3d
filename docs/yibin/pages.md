# 宜宾校区网页预览

入口为 [emoera.github.io/cdtu-3d](https://emoera.github.io/cdtu-3d/)。点击缩略图、左右切换或键盘数字 1–8 选机位。选择「进入三维漫游」后才下载压缩模型。图集使用 Cycles 静帧，实时漫游在设备上用 WebGL 2 渲染，光照、植物和玻璃有区别。图集取镜头中段，漫游从相应镜头起点进入，可以自己调位置。

- [校门题字](https://emoera.github.io/cdtu-3d/?view=3) · [校徽广场地面](https://emoera.github.io/cdtu-3d/web/?view=4) · [博翠湖拱桥](https://emoera.github.io/cdtu-3d/web/?view=9)
- [图书馆中庭](https://emoera.github.io/cdtu-3d/web/?view=11)可由齿轮前方走上左侧弧梯。二层以上交通位置为推定，详见[空间依据](atrium.md)。图集、影片与 v0.1.0 附件保留首版。
- [西南实训楼](https://emoera.github.io/cdtu-3d/web/?view=12)可以转到横翼背面，看见三跨车间。四翼平面参考[宜宾公开改建资料](training.md)，首层室内仍在核对。选择「返回图集」回到山谷全景。
- [大礼堂](https://emoera.github.io/cdtu-3d/web/?view=13)从中后排过道进入，可以走到横道和台口。点「返回图集」回到学生活动中心外景。旧版模型没有礼堂时，直达链接会回退到活动中心。详见[礼堂平面图、现场照片与座位复核](theatre.md)。
- [体育馆](https://emoera.github.io/cdtu-3d/web/?view=14)可以在场地步行。对比[两种球网布置](https://emoera.github.io/cdtu-3d/compare/#court)，或查阅[机位与场地资料](gym.md)了解不同年份的区别。
- [建筑图册](https://emoera.github.io/cdtu-3d/atlas.html)显示校园平面、分翼编号、参考链接及估计值。
- 当视点与实景不一致，可以在「反馈偏差」中附实际楼名、拍摄时间、朝向和公开参考。此按钮只打开 GitHub 表单，不自动提交内容。公开问题中请勿附带个人信息。

## 构建静态站点

需要 Python 3、FFmpeg、已导出的 GLB 和 8 张静帧。查看器只请求同目录网站的文件，不调用在线地图或外部 JS 服务。和[离线查看器](../../web/README.md)共用已核对 SHA-512 的 Three.js 0.180.0 模块及 MIT 许可。缓存 npm 原包后可用 `--three-tgz` 离线构建。

```sh
python3 tools/package_pages.py build/www/cdtu-3d \
  --glb outputs/yibin/CDTU-Yibin.glb --stills outputs/stills
python3 -m http.server 8080 --directory build/www --bind 127.0.0.1
```

访问 http://127.0.0.1:8080/cdtu-3d/ 。每次选择新的空目录。若已有本地预览影片，可追加 `--film outputs/preview.mp4`，文件应为兼容浏览器播放的 H.264，体积控制在 90 MB 内。正式发布包可下载时添加 `--release`。站点根目录与源代码分开，GitHub Pages 仅使用 gh-pages 分支根目录中的生成物。网页不需要也不包含服务器端密钥。

生成过程将 GLB 用 gzip 压缩，并解压核对每个字节。若浏览器已按响应头解压，加载器识别 glTF 文件头直接解析，否则使用 DecompressionStream。旧版浏览器可访问图集和建筑清单，或使用[本地漫游包](https://github.com/emoera/cdtu-3d/releases)查看。

### 只更新三维漫游

已有图集和影片时，可把新的压缩模型及配套查看器打到独立目录。

```sh
python3 tools/package_pages.py build/next --viewer-only --glb outputs/yibin/CDTU-Yibin.glb
```

将产物 `build/next/web/` 和 `build/next/outputs/` 一起更新到站点。源码目录中的 `web/index.html` 用于本地开发，直接发布会请求未压缩的 GLB。打包程序给 HTML 加入 `data-pages="yibin"`，加载站内校徽、Three.js 和 `CDTU-Yibin.glb.gz`。

站点打包时为模型和查看器计算一枚共同的内容版本号。只要压缩模型或查看器脚本发生变化，浏览器就会请求新的网址。下载到本地的 ZIP 仍然可以离线使用。

### 实时阴影

在支持浮点颜色附件和多重采样的桌面设备上，漫游页用当前画面的深度计算座椅底部、窗框和树根周围的遮蔽。触屏设备、已知内存不足 6 GB 的设备和软件渲染环境默认沿用单次绘制。检测到不兼容的帧缓冲时自动回退。屏幕外的物体无法贡献这部分阴影，快速平移时轮廓附近可能有细微变化。

对比礼堂的[默认单遍绘制](https://emoera.github.io/cdtu-3d/web/?view=13&ao=0)和[尝试开启遮蔽](https://emoera.github.io/cdtu-3d/web/?view=13&ao=1)。两种模式的几何和步行碰撞面一致。

## 复核自选机位

进入三维漫游，调好位置和方向，点「复制机位」。手机端使用链环图标。链接保留三维位置、视线俯仰、水平朝向、步行或航拍模式及防穿越选项。可以把它粘贴到偏差记录里，帮助他人找到同一处。若当前浏览器不允许访问剪贴板，可直接复制地址栏或弹窗中的链接。

链接形如 `web/?view=4#p=w,340.050,1.760,85.250,0.14410,1.06433`。片段内依次是方式、glTF 米制坐标 X/Y/Z、俯仰角与绕 Y 轴的朝向角（弧度）。w 为普通步行，f 为不限制穿越的步行，a 为航拍。片段仅在浏览器解析，复制操作不会创建 GitHub 议题。手机与宽屏设备视野会随窗口宽高比变化。

## 回归检查

另装 Python 的 playwright 和 Chromium 后可选用以下脚本。它核对 8 个图集入口、三维查看器 14 个机位、9 组修订对照、同一位置复制和重新载入、拱桥返回图集、图册打开及资源错误。存在夜景和短片时也会检查图片和视频能否解码。

```sh
python3 tools/check_pages.py http://127.0.0.1:8080/cdtu-3d/ --touch
```

在无显卡的测试环境中可加 `--swiftshader`。软件渲染耗时不能代表实际手机性能。网页图集可追加 `--dusk outputs/CDTU-Yibin-Dusk.png` 以在 4 号机位切换日景和蓝调时刻。它改变相片选择，进入三维仍为日间漫游。

网页播放器使用电影的 1080p H.264 预览，保留帧数和色彩标记。视频仅在点击播放后加载。原生 3840 × 2160 母版从 Release 单独下载。

```sh
python3 tools/movie_preview.py outputs/film/CDTU-Yibin-4K.mp4 outputs/preview.mp4
```
