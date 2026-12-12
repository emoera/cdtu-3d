# 宜宾校区网页预览

入口为 [emoera.github.io/cdtu-3d](https://emoera.github.io/cdtu-3d/)。点击缩略图、左右切换或键盘数字 1–8 选机位。选择「进入三维漫游」后才下载压缩模型。图集使用 Cycles 静帧，实时漫游在设备上用 WebGL 2 渲染，光照、植物和玻璃有区别。图集取镜头中段，漫游从相应镜头起点进入，可以自己调位置。

- [校门题字](https://emoera.github.io/cdtu-3d/?view=3) · [校徽广场地面](https://emoera.github.io/cdtu-3d/web/?view=4) · [博翠湖拱桥](https://emoera.github.io/cdtu-3d/web/?view=9)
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
