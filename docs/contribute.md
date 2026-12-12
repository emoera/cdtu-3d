# 用自己的照片共建三维校园

有一张照片就能参与。登录 GitHub，打开[校园照片投稿 Issue](https://github.com/emoera/cdtu-3d/issues/new?template=campus-photo.yml)，按提示填好信息，拖入照片并提交。全程用浏览器就行。参与共创还可以参加「瓜分 1000 亿 Token」活动。[加入 QQ 群 1137720431](https://qm.qq.com/q/Zzxkl1IiwC) 交流拍摄和建模方法。

## 怎么拍才有用

只拍自己获准拍摄和公开的非涉密区域。Issue 是公开的，发图或交给大模型前，请先遮掉人脸、车牌、姓名、电话和二维码，移除照片里的定位信息。请用自己拍的照片，注明允许项目怎样使用和署名。

宜宾、郫都两校区请分开投稿。写清地标、镜头朝向和大致拍摄时间。拍公告栏时，正面能看清立柱间距，斜侧面能看出雨棚伸出多远。方便的话，再拍一张带周围建筑的远景，标出一处已知尺寸。没有量过就写「未知」。

| 先看立柱和板框 | 再看雨棚和版面 |
| --- | --- |
| ![宜宾校区公告栏早期渲染](yibin/street/1-02-news.jpg) | ![加上版面细节后的公告栏渲染](yibin/street/3-02-news.jpg) |

两张图都是项目渲染。右图用色块和短线表示通知，远看就有纸张的层次，也用不着抄下真实内容。

## 想亲手做模型

先 [Fork 仓库](https://github.com/emoera/cdtu-3d/fork)，把自己的副本克隆到本地，新建分支。将处理过的照片、[工程接口](integration.md)和 [`src/props.py`](../src/props.py) 一起发给能看图的大模型。下面这段可以直接复制，按实际情况换掉校区、物件和尺寸。

```text
请用 Blender Python 建模照片里的宜宾校区公告栏。暂时没有实测尺寸，所有推算值都要标明依据。
先按图号列出能看清的结构，再列出估算尺寸、估算依据和被遮挡的部分。
以米为单位，地面中心为原点，X 为宽，Y 为深，Z 向上，正面朝 -Y。
参考 src/props.py 的 _notice，用 campuskit.Kit 的 b.box 和 b.cylinder
写 _yibin_notice(b, seed)，在 KINDS 和 build 的 generators 中注册 yibin_notice。
保留原来的 notice。先做立柱、板框和雨棚，b.lod < 2 时再加纸张细节。
只用内置材质和示意色块，不贴原图，不还原文字。不要清空场景、调用
b.flush()、联网或读写文件。给出 src/props.py 的最小补丁，注释标明推断。
```

先读懂补丁再应用。可以先预览原有的 `notice`，再换成新注册的 `yibin_notice`。安装 Blender 后，在仓库根目录用 Bash 运行以下命令。它会打开一个新的 Blender 窗口，只生成这一件物品。

```bash
blender --factory-startup --python-expr '
from pathlib import Path
import sys, bpy
sys.path.insert(0, str(Path.cwd() / "src"))
import campuskit, props
bpy.ops.wm.read_factory_settings(use_empty=True)
kind = "notice"
b = campuskit.Kit(kind, lod=1)
props.build(b, kind)
b.flush()
'
```

鼠标放在三维视图上，按 `Home` 看全貌，小键盘 `1` 看正面、`3` 看侧面。对照照片检查立柱是否落地、雨棚深度是否合适。把 `lod=1` 改成 `lod=2` 再看一遍远景轮廓。

## 提交 Pull Request

把修改过的源码提交并推送到自己的分支，在 GitHub 点 **Compare & pull request**，目标选 `emoera/cdtu-3d` 的 `main`。附上正面和侧面截图、校区和建议摆放位置，说明哪些尺寸量过、哪些靠推断。有照片 Issue 就贴上链接。注册新物件后还需要在场景中布点，单件模型也可以先提 PR。原始照片、`.blend` 和 `.glb` 不用提交到仓库。
