# 宜宾校区浏览器漫游

使用 Three.js **0.180.0**、GLTFLoader 和 WebGL 2。页面是静态文件，运行时从 jsDelivr 获取固定版本的 JavaScript 模块。需要支持 ES 模块和 import maps 的现代浏览器。模型和纹理在本机解码，不上传所选文件。

## 打开

在仓库根目录运行仅监听本机的 HTTP 服务。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

访问 [http://127.0.0.1:8080/web/](http://127.0.0.1:8080/web/)。页面自动读取 `../outputs/yibin/CDTU-Yibin.glb`。尚未生成模型时，参考[导出步骤](../docs/yibin/web.md)，或点「打开 GLB」选择下载的校园模型。若本地还没有模型，可将导出步骤的 `--out` 改为 `outputs/yibin`。请使用 HTTP 地址，浏览器会限制直接双击 HTML 时的模块加载。

## 操作示例

- 按 4 到校徽广场，按住 W 前进，按 A 或 D 横移，S 后退。鼠标或手指拖动改变视线，滚轮前后移动。按住 Shift 加速。
- 在校外远处切换步行将返回校徽广场。切换「航拍」后按 E 上升、Q 下降。点「步行」沿地表移动，眼高约 1.65 米。每次进入步行模式默认开启防穿越。角度按正北顺时针计，标高相对场景原点。
- 按 1 至 9 或使用底部菜单切换机位。↻ 恢复当前机位。触摸设备可按住画面两侧按钮移动。点右上角问号查看来源及运行时批次统计。
- 在包含中庭的新模型中，从下方机位菜单选择「图书馆中庭」。朝向发光齿轮字母时，左侧是通往二层的弧梯。经过二层环廊到另一侧，可沿折返梯上楼。二层以上的楼梯位置是推定值，不能用来现场导航。旧模型没有这个机位。
- 菜单里的「大礼堂」在学生活动中心内。按 W 走下后排的阶梯，到横道后可转向，再沿前六排间的斜过道走到台唇。按 S 回退，也可从菜单切换到其他地点。旧模型没有这个机位。两侧门后的走廊尚未打通，地坪高差依据照片估算。
- 按 9 到博翠湖拱桥，按住 W 顺着桥面走到对岸，S 可退回。画面会提示「桥面」「桥栏」「湖岸」或「建筑边界」。
- 步行时点击右上方「防穿越」可关闭限制，便于查看遮挡区域。再次开启或从湖上切换到步行时，若当前位置受限，会移到附近可行走的地面。航拍和固定机位不受限制。
- 通过 Ctrl+C 停止本地 HTTP 服务。

## 性能和限制

防穿越使用本项目 GLB 中的楼体基座、部分门廊、湖面和拱桥几何。楼体内部和部分中庭按整块基座处理，树木、车辆、长椅、看台等未做逐物碰撞。此功能供观察校园，不能代替实地通行或无障碍导航。若旧模型缺少相应名称，查看器保留自由观察，隐藏无法识别的开关和桥头机位。

模型使用 glTF 的标准共享网格。浏览器加载时将静态不透明图元按几何、材质及 240 米分区合并为 InstancedMesh，透明材质保留独立绘制顺序。启用对数深度缓冲，桌面端只在模型载入后生成一次太阳阴影，触控主设备停用阴影。渲染分辨率限制为约 260 万像素，画面不变时停止重复绘制，移动或操作时上限为每秒 30 帧。实际性能取决于浏览器和 GPU。玻璃、天空、阴影和水面采用实时近似。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。高程数据 Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.

## 离线 ZIP

拿到 `CDTU-Yibin-Web.zip` 时，先完整解压，在解压目录执行 `python3 start.py`。Windows 可用 `py -3 start.py`。启动器打开浏览器并随机分配本机端口，按 Ctrl+C 停止。离线包已内置模型、Three.js 模块和 MIT 许可，查看时无需联网。只需打印本地地址时可用 `--no-browser`。

在仓库根目录制作相同结构的离线包，可执行以下命令。

```sh
python3 tools/package_web.py outputs/yibin/CDTU-Yibin.glb outputs/yibin/CDTU-Yibin-Web.zip
```

脚本先检查 GLB，再从 npm 官方仓库读取 Three.js 0.180.0 的发行包，核对 SHA-512 后仅选取运行所需的模块和 MIT 许可。若已保存原始 npm 压缩包，追加 `--three-tgz /path/to/three-0.180.0.tgz` 即可完全离线打包。打包不运行 npm 安装脚本，仓库内不需要保留第三方代码。

## 在线版

[打开校园图集](https://emoera.github.io/cdtu-3d/)后选择机位，或从[博翠湖拱桥](https://emoera.github.io/cdtu-3d/web/?view=9)开始。公开站点自带引擎和压缩模型，支持[复制自选机位和本地复现](../docs/yibin/pages.md)。线上保留 8 个与影像对应的机位，第 9 个是桥头，第 10 个是田径场。还可以直达[图书馆中庭](https://emoera.github.io/cdtu-3d/web/?view=11)、[西南实训楼](https://emoera.github.io/cdtu-3d/web/?view=12)、[大礼堂](https://emoera.github.io/cdtu-3d/web/?view=13)和[体育馆](https://emoera.github.io/cdtu-3d/web/?view=14)。在室内按 W 或拖动虚拟摇杆向前走。球网和座位挡住去路时，可沿过道绕行。去其他建筑请切换机位。使用旧模型时，不含对应室内空间的链接会返回外景。
