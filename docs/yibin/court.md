# 学生活动中心西翼与古树庭院

从体育训练中心往博翠湖走，沿活动中心斜翼的西南短边，可以看到保留的黄桷树。树旁挡墙的西北端有一道钢梯，沿墙下行，经过中间平台到达碎石庭院。踏石通往多功能厅下方的木平台。

**9 米量在下层建筑立面和挡墙内侧之间。** [同济设计说明 Y03](https://www.gooood.cn/student-activity-center-in-yibin-campus-of-chengdu-technological-university-by-tjad.htm)第 05 节给出这个间距。上层石墙悬挑到庭院上方，竹丛和钢梯占用部分地面。9 米不能用作露天宽度、可通行宽度、下沉深度或树干到建筑的距离。

## 方位和量距依据

Y03 第 01 节写古树位于场地西南角，第 05 节有「东南侧古树」的表述。采用西南方位有三项图像依据。

| 资料 | 可复核的标志 |
|---|---|
| [005 局部总图](https://oss.gooood.cn/uploads/2025/07/005-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg) | 指北针朝上，湖在活动中心右方。斜翼向左下伸出，端部有横向采光带、平行的楼梯和树池，体育训练中心在这个端面的西北方 |
| [001 一层](https://oss.gooood.cn/uploads/2025/07/001-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)、[002 二层](https://oss.gooood.cn/uploads/2025/07/002-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)、[003 三层](https://oss.gooood.cn/uploads/2025/07/003-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg) | 001 的 20 号室外庭院紧邻 17 号舞蹈练习室和 4 号休息区，22 号音乐广场在另一侧。002 的 20 号为保留树，正对 8 号多功能厅。003 的斜翼端墙仍与内墙分开 |
| [031 从廊下望向庭院](https://oss.gooood.cn/uploads/2025/07/031-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)、[032 从草坪望向端墙](https://oss.gooood.cn/uploads/2025/07/032-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)、[033 沿挡墙望向钢梯](https://oss.gooood.cn/uploads/2025/07/033-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg) | 031 中钢梯向画面右侧上行，树冠高于栏杆。032 的树在英文金属字左侧。033 可见挡墙在左、建筑在右，钢梯上端朝向体育训练中心一侧。三张照片相互印证 |

按原图左上角起算像素，向右为 u，向下为 v。001 的下层斜墙经过约 (149, 779) 与 (365, 995)，挡墙经过约 (73, 855) 与 (294, 1075)。两条近似平行线的 v − u 相差约 151 像素，垂直间距约 107 像素。按礼堂北墙对齐两幅平面，给 002 的 v 加约 115 像素，二层外墙端点 (118, 697) 落在这两条线之间。用 9 米换算，得到约 3.8 米的悬挑量。图纸未标注此尺寸，模型取 3.70 米。

[总图配准](public-works.md#复算图-005-的楼栋对应)用活动中心七个转角拟合时，残差均方根约 1.55 米。005 的挡墙两端手读约 (559, 957)、(646, 1044)，树池中心约 (562, 1000)。转入现有西翼局部坐标，依次约为 (−25.53, 10.30)、(−24.67, −12.25)、(−30.48, 4.14) 米。加入对岸五个控制点后，树池中心变为 (−29.63, 6.37)。这些点能用于辨认位置，精度不足以确定树干轴线或根系范围。

## 模型与场地衔接

[庭院程序](../../src/yibin_court.py)沿用编号 1280204340 的西翼，原点在场景东、北坐标 (−164.301, 97.487) 米，绕竖轴转 44.4°。局部 +X 朝楼内，+Y 朝体育训练中心。上层步道取局部 Z = 0，对应全校场景 Z = 0.134 米。

| 部位 | 局部坐标或尺度 |
|---|---|
| 挡墙内侧、上层端面基线、下层门窗平面 | X 依次为 −25.80、−20.50、−16.80 米。两端侧墙在 Y = ±12.20 米 |
| 钢梯和铺地 | 两跑各 13 级，每级升高 0.16 米，踏步进深 0.32 米。下层木平台 Z = −4.16 米。中间平台、踏步数与高差均按照片估计 |
| 黄桷树 | 取 (−31.25, 4.85) 米。树干落在上层草地的圆形树池，树冠和板根为程序造型。树形、树高与池径均为近似值 |
| 草地和步道 | [场地程序](../../tools/plan_yibin.py)在两层地表同时挖出开口，切口收进墙厚。步道沿挡墙外侧绕行并接回两端。开口距现有车行路面至少约 19.5 米，距湖面平面范围约 32 米 |

这一处只恢复庭院一侧的高差。西翼长边、屋面和上层楼高仍沿用原有简化模型，下层门窗后没有还原舞蹈室和休息区。资料不足以将庭院的估计标高延伸到整层、湖面或周边道路。模型没有改动湖岸和车行路线。

## 检查方法

从仓库根目录运行。修改开挖轮廓后，依次执行 `python tools/plan_yibin.py` 和 `python tools/prepare_yibin_junctions.py`，让校外路口的步道面索引与新剖分对应。只核查现有成果时使用以下命令。

```sh
python tools/prepare_yibin_junctions.py --check
blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_court.py
```

[庭院检查](../../tools/verify_yibin_court.py)在已拼接的场地网格上取 3,589 个样点核查开口，检测上层步道两端的接续。在三档西翼模型上分别量取五个横断面的间距，沿梯段两侧和中线逐级检查踏面、平台及 2.10 米头顶净空，并检查 16 丛竹子的着地位置和古树基部。检查针对三维几何，未模拟行人碰撞或自动上下楼。

## 旧黄桷树的分叉与露根

[设计方图 006](https://oss.gooood.cn/uploads/2025/07/006-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg) 的图注区分了黄桷树与旁边的香樟。[施工回访](https://sc.cri.cn/n/20210407/cbc7b73f-c19c-4caf-506d-16f6a911bb23.html) 还记录了为保树调整连桥的经过。对照图 032、033 与 [035 的根颈近景](https://oss.gooood.cn/uploads/2025/07/035-Student-Activity-Center-in-Yibin-Campus-of-Chengdu-Technological-University.jpg)，第一处分叉约在可见树高的 16% 至 19%。以模型约 12.8 米的树高估算，旧版两枝距草面 3.44 和 3.84 米，偏高约 1.4 米。

R40 在三档几何中把这两处降至 2.10 和 2.41 米，重做五枝转向、十二条根脊与树皮连接。保留树池、冠缘、叶片和整树外包框。影片档从 5,694 面增至 7,293 面。枝根数量、树高及邻树位置仍待测量，不能从照片推知准确树龄。运行 `tools/verify_yibin_court.py` 可检查三档几何。

![同机位树根和主枝，左为旧版，右为 R40，背景为临时对照墙](realism/fig-40.jpg)
