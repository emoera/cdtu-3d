# 学生活动中心大礼堂

## 先确定照片拍的是哪间厅

[五冶集团 2021 年 5 月 25 日的声光电安装公告 §1.3](http://www.mcc5.com.cn/show/5343.html)点名师生活动中心礼堂。设计院的 [007 观众席](https://oss.gooood.cn/uploads/2025/07/007-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)能看清连续红色翻板椅、浅灰色阶梯、横缝木饰面、后墙观察窗与弧形白色吊顶。图 015 拍的是多功能厅，剖面 025 也没有穿过大礼堂座区。

沿项目名称检索到四川智诚永信电子工程有限公司的[案例目录](https://www.wicte.com/5)和[大礼堂项目照片 Y49](https://www.wicte.com/blog/c314cc736df?categoryId=3986)，目录日期 2022 年 4 月 13 日。页面标题误写「成都工业大学」，台口红色横屏能辨出「院宜宾校区第二届校园歌手大赛」。与 007 对照，白色吊顶的波形、黑色弯槽、木墙横缝、台口侧屏、侧门与墙上黑色音箱位置均相符。两张照片从不同方向互证。公司页面没有提供合同或竣工证明，不能据此确认该公司是该标段的中标单位。

[案例原图](https://user-assets.sxlcdn.com/images/158959/Furk48_53LjmbA0W7J7y0yTCJovP.png)为 976 × 551，SHA-256 为 `75b9a16cf4c29ba8879856c214bae9e570001ba95f430e6f481790b1767d7507`。台唇返听、演出灯色和舞台烟雾可能随活动变化。只引用照片辨认空间，工程不包含现场影像。

## 从平面图量算

[002 二层平面](https://oss.gooood.cn/uploads/2025/07/002-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)的原图为 1,446 × 925 像素。取图面宽 664 像素对应建筑长边 66.3 米。以图像左上角为原点，向右、向下分别为 u、v。换算后建筑局部 x = (381 − v) × 66.3 / 664，y = (885 − u) × 66.3 / 664 − 21，观众面向正 x。建筑放置和标高见[临湖校准](lake-photo.md)。

[识别程序](../../tools/measure_yibin_theatre.py)在各座位符号内找四连通白色区域，再根据拟合的圆弧半径和两条纵向过道分排分块。灰度阈值 200、210、220、230 的逐块计数相同。图上拟合中心在建筑局部 (29.654, 4.614) 米，沿弧椅心距约 0.548 米。将[量算参数](../../data/yibin/theatre.json)回投到同一张图，椅心的均方根误差 0.264 像素，最大 1.017 像素。这个误差只反映量图一致性。没有现场复测的绝对坐标。

| 图 002 中的范围 | 每排普通座位符号 | 小计 |
| --- | --- | ---: |
| 横过道前 6 排 | 29、30、33、36、37、38 | 203 |
| 横过道后 17 排 | 32、33，随后 44 和 43 交替，末排 44 | 718 |

合计 23 排、921 个普通椅符号。另有四个带特殊标记的方框，未计入。对照[001 一层平面](https://oss.gooood.cn/uploads/2025/07/001-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)上所画的 11 排，401 个符号中有 399 个向上平移 115 像素后与 002 的座位相距不足一像素。差异落在第二排两端，001 各多画一个。现按 002 的完整排列建模。**不能从图纸计数确定建成后的实际容量。**

将两张原图按原分辨率存为 002.jpg 和 001.jpg，用 Python、Pillow 和 NumPy 复核。

```sh
python tools/measure_yibin_theatre.py 002.jpg --first 001.jpg
python tools/measure_yibin_theatre.py 002.jpg --write /tmp/theatre.json
cmp /tmp/theatre.json data/yibin/theatre.json
```

## 舞台与高度的证据边界

- 台口柱内缘的图面净宽约 18.47 米，内衬后约 16.08 米。台唇从 x ≈ 8.10 米处向两侧弯回。台后背景线宽约 15.1 米，台侧的门按图 001 定位。灯具、侧幕和设备以案例照决定种类，型号和数量为估计。
- 地坪由横道向前六排轻微降低，向后升到二层门厅附近。横道暂取局部 z = 1.70 米，第一排 0.95 米，最后一排 6.35 米。依据是远侧椅背的投影、木饰面间距和前厅层高。过道坡度、台口高度、吊顶曲面和后排控制窗均待补剖面。
