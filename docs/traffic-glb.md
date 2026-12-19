# 离线车辆动画 GLB

`CDTU-Pidu-Traffic.glb` 与 `CDTU-Yibin-Traffic.glb` 各有一段 60 秒的标准 glTF 2.0 动画。用 Blender 或支持动画的 glTF 播放器打开文件即可查看。车辆沿模型中已有的道路行驶，按路线时刻表转向、减速、停车和起步。每个车轮单独滚动，两轮车转弯时骑手、车身和车轮一起倾斜。

**建议单次播放，结束时停在最后一帧。** 各条路线绕行一圈所需时间不同，60 秒时通常还未回到开头。强制循环整个片段会把车辆送回起点。需要长时间连续运行或让行交互时，请使用[校园网页查看器](../web/README.md)和原网页模型。

## 生成独立文件

在项目根目录运行。输入为 [build.py](../tools/build.py) 使用 `--quality web --glb --traffic live` 导出的模型。[烘焙工具](../tools/bake_traffic_glb.py)需要 Python 和 NumPy，编译过程直接读取文件中的车道表及车辆规格。

```sh
python tools/bake_traffic_glb.py outputs/pidu/CDTU-Pidu.glb
python tools/bake_traffic_glb.py outputs/yibin/CDTU-Yibin.glb
```

默认在原文件旁生成名称以 `-Traffic.glb` 结尾的副本。可以在输入路径后写一个单独的输出路径。原模型中的网格、材质、图片、实例引用和场景 `extras.cdtuTraffic` 保留。车辆节点的初始变换与动画首帧对齐。

工具支持第 1 版时刻表的 8 列和 9 列两种布局。第 9 列为道路纵坡角，旧表按零坡度读取。早期模型把两轮车的倾角放在车身节点上，烘焙时会清除旧角度并把倾斜应用到整车。缺少 `cdtuTraffic` 的旧静态模型需先重新构建。已经包含动画的副本不能再次作为输入。

## 播放

### Blender

先将场景帧率设为 24 fps，然后从“文件 → 导入 → glTF 2.0”打开动画副本。时间轴以第 0 帧为起点，结束采样位于第 1440 帧。按 24 fps 导出 60 秒视频用第 0 至 1439 帧。需要检查终点姿态时可单独跳到第 1440 帧。

### Three.js

glTF 将时间记录为秒。播放次数由播放器决定。动画 `extras` 中记录了 `fps: 24`、`loop: false` 和 `clampWhenFinished: true` 供播放器读取。以下代码可接在 `GLTFLoader` 加载成功之后，假设 `scene` 是当前场景，`gltf` 是返回的资源。

```js
import { AnimationMixer, LoopOnce } from 'three';

scene.add(gltf.scene);
const mixer = new AnimationMixer(gltf.scene);
const action = mixer.clipAction(gltf.animations[0]);
action.setLoop(LoopOnce, 1);
action.clampWhenFinished = true;
action.play();

// 在渲染循环中传入自上一帧以来的秒数。
function updateTraffic(deltaSeconds) {
  mixer.update(deltaSeconds);
}
```

每个场景只需一个运动控制器。使用上面的标准动画时保留原始车辆节点，避免同时运行网页查看器的实时交通模块。

## 采样与验证

[运动规划器](../src/mobility.py)按 24 fps 计算 0 至 60 秒的 1,441 个姿态，含左右端点。车道首尾相接时里程与偏航角保持连续。车轮绕自身轮轴滚动，前轮同时转向，内外轮按各自经过的弧长积分。根节点使用 Blender 的 `YXZ` 欧拉顺序。在 glTF 坐标中，相应的旋转为 `Ry(偏航) × Rx(纵坡) × Rz(−倾角)`。车身俯仰只影响汽车外壳。

全部动画使用浮点位置、单位四元数和标准 `LINEAR` 插值。直行段按逐帧误差删减中间键，车轮最多隔一帧保留一个键，且只有中间姿态与短弧插值吻合时才删键。同一辆车的车轮共享时间轴。这样可以减少文件体积并保留完整的旋转圈数。

[独立播放测试](../tools/check_traffic_glb.mjs)使用 Node.js 22 或更高版本和 `three@0.180.0`。`--validate` 还需安装 `gltf-validator`。可一次检查多个动画文件，也可以通过 `--source` 对照单份输入，核对原始场景、网格、材质和二进制内容。

```sh
node tools/check_traffic_glb.mjs --validate --source outputs/pidu/CDTU-Pidu.glb outputs/pidu/CDTU-Pidu-Traffic.glb
node tools/check_traffic_glb.mjs --validate --source outputs/yibin/CDTU-Yibin.glb outputs/yibin/CDTU-Yibin-Traffic.glb
```

测试由 `GLTFLoader` 加载模型，使用 `AnimationMixer` 单次播放，并独立解析车道表。逐帧核对车辆位置、比例、朝向、轮毂位置、转向、滚动和左右倾斜，检查跨圈、偏航角跨越 ±π、停车与片段结束时的状态。测试无需 GPU，纹理解码使用占位图。

下列命令调用 Blender 的 glTF 导入器，将实际导入的 F 曲线与 [Blender 原生车辆运动](../src/mobility_blender.py)中的 `_trip` 逐帧比较。位置误差须小于 0.3 毫米，旋转误差须小于 0.0002 弧度。此检查在后台空白场景中运行，不保存工程。

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/bake_traffic_glb.py -- --check-blender outputs/pidu/CDTU-Pidu-Traffic.glb
blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/bake_traffic_glb.py -- --check-blender outputs/yibin/CDTU-Yibin-Traffic.glb
```

## 双校区回读结果

下表记录 24 fps 下的逐帧测试。宜宾包含大学城三条路线，最大纵坡角为 0.008 弧度。误差均相对于同一份车道时刻表，不能据此推断底图的测量精度。

| 校区 | 车辆数 | 动画通道数 | 路线首尾通过次数 | Three.js 最大位置误差 | Blender 4.3.2 最大位置误差 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 郫都 | 21 | 114 | 5 | 0.0255 毫米 | 0.0384 毫米 |
| 宜宾及大学城 | 58 | 367 | 12 | 0.0702 毫米 | 0.1213 毫米 |

两份副本在 Khronos glTF Validator 中均为 0 错误、0 警告。两种播放器上测得的最大角度误差为 0.0000685 弧度。
