# 宜宾报告厅后墙立体字

[宜宾融媒 2026 年 4 月报道](https://pc.yibinrm.cn/cms/a/131017363/content)中的 Y66b、Y66c 是文字和排列的依据，原图索引见 [yibin-interior-frames.csv](../../references/yibin-interior-frames.csv)。字号、字距、红白配色与两级厚度由照片估算。字形采用相近的宋体，未核实现场制作所用的字体。模型不含报道照片。

[建模模块](../../src/yibin_forum_sign.py) 从 `letters.json` 读取 27 个字的平面轮廓和三角面。每字的 `base` 与 `ink` 依次记录白衬、红字的各个闭环，坐标以 0.1 毫米为单位，横向向右、纵向向上。将各环的顶点顺序串联后，从 0 开始编号。`back`、`rim`、`front` 分别索引背板、外露白边和红色正面。模型将白衬挤出 15 毫米，再将红字挤出 7 毫米，两级共用连接边。

Blender 构建时无需安装字体或第三方几何库。重算轮廓时，在仓库根目录执行以下命令，可按需将末尾路径替换为本机字体集合路径。

```sh
python tools/build_forum_sign.py /usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc
```

生成版本为 fontTools 4.61.1、Shapely 2.2.0、GEOS 3.14.1，使用字体集合中的索引 2。重算脚本读取 [LINES](../../src/yibin_forum_sign.py)，按安装字形的宽高比例缩放、略加粗笔画，向外偏移形成白衬，再作约束德洛内三角剖分。

[Noto Serif CJK SC Bold 2.003](https://github.com/notofonts/noto-cjk) © 2017–2024 Adobe (http://www.adobe.com/)，按 [SIL Open Font License 1.1](../fonts/OFL.txt) 授权。源字体文件 SHA-256 为 `1505ee3b9c0890fae6302ee0e9c6fd74d690f4a55a6ace1d9944f3f6352d622d`。此目录仅保存标语几何数据和说明。
