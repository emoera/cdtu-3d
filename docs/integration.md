# CDTU 工程接口

Blender 5.2 LTS 为工程和渲染基准，4.3 可用于兼容性检查和导出 GLB。场景按米建模，+X 东、+Y 北、+Z 上。建筑局部坐标 X 表示面宽，Y 表示进深，主立面朝向 −Y，首层地面中心为原点。装配脚本控制父对象的旋转和平移。参数 b 是 [campuskit.Kit](../src/campuskit.py) 实例。

- b.box((x,y,z), (sx,sy,sz), mat, rot=0) 中心、三维完整尺寸、材质名字符串或 bpy.types.Material、绕 Z 旋转弧度。板材、窗框等建议合批，支持负坐标。
- b.cylinder((x,y,z),radius,depth,mat,n=12,r2=None) Z 竖直，中心点、半径、全高，可给顶面半径。
- b.rod(p0,p1,radius,mat,n=8,r2=None) 任意轴杆，r2 是终点半径。
- b.face([xyz1,xyz2,...],mat) 正面从外看逆时针。
- b.sphere((x,y,z), (rx,ry,rz),mat,n=12,rings=6) 半径向量。
- b.text(body,loc,size,mat,rot=0,depth=.015) 标签底板朝 -Y，绕 Z 旋转；loc 为文字中心，size 是字号（米），可用中文。
- b.define(name,hexcolor,rough=.62,metal=0) 定义额外材质，hexcolor 格式 '#aabbcc'，返回材质，可按名引用。b.mat(name) 返回材质。请不要修改共享材质。自定义材质名带模块前缀。
- b.mesh(verts,faces,mat) 任意顶点/面，索引从 0 起。b.flush() 返回该几何体对象（或 None），清空几何缓冲；通常由主工程统一调用，请勿在每个物件流程内反复调用。需要独立对象请 b.link(obj)。
- 通用材质名 plaster (暖白外墙)、concrete、stone (灰花岗岩)、brick (偏陶红砖)、darkbrick (棕灰砖)、tile (灰瓦)、glass (蓝灰玻璃)、glass_dark、glass_light、frame (深灰铝)、silver、steel、wood、black、white、red、gold、sign (深红)、light (暖色灯罩)、rubber、asphalt、paving、grass、soil、water。
- 生成函数均接收一个 b，输入已带位置/原点，不要移动根和创建新 scene。b.lod=0 细节近景，1 常规，2 远景。所有层级都要有玻璃和正确体块。
- [yibin_facades.py](../src/yibin_facades.py) 的 `build(b,kind,w,d,h,floors,seed=0,entrance=True,courtyard=None)` 处理普通建筑。复杂平面由多翼组合，按需在各翼取消入口与设置内院。
- [yibin_landmarks.py](../src/yibin_landmarks.py) 的 `gate(b,w,d,h)`、`library(b,w,d,h,floors)` 和 `emblem(b,w)` 分别生成校门、图书馆及倾斜校徽。
- src/props.py：build(b,kind,seed=0)，给出 KINDS 列表。物件正常放在地上，Z=0；车头向 -Y，长椅、告示等朝 -Y。
- src/botany.py：build(b,kind,seed=0)，给出 KINDS 列表与各自标准高度，可用于摆放时缩放。植物 Z=0。最终每种资产只做一份网格，再链接多份实例。
