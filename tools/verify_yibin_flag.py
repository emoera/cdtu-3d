"""Check the printed five-star field and its moving silhouette in Blender."""
from pathlib import Path
import sys
from math import degrees, sin, radians

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import campuskit
import yibin_camera
import yibin_flag
import yibin_landscape


def projection(frame,world,coords):
    """UHD pixel offsets from the lens centre (positive Y up)."""
    pos,rotation,lens=yibin_camera.pose(frame)
    camera=Matrix.Translation(pos) @ Euler(rotation).to_matrix().to_4x4()
    view=np.asarray(camera.inverted() @ world)
    p=coords @ view[:3,:3].T+view[:3,3]
    return p[:,:2]*(-3840*lens/36/p[:,2:])


def lower_span(outline):
    """Intersect the UHD silhouette with a scanline 25 px above its low point."""
    x,y=outline.T
    scan=y.min()+25.
    crossing=(y[:-1]>scan)!=(y[1:]>scan)
    t=(scan-y[:-1][crossing])/np.diff(y)[crossing]
    return np.ptp(x[:-1][crossing]+t*np.diff(x)[crossing])


def fold_bend(panel):
    """RMS deviation from 27 cm chords across and along the rolling folds."""
    centre=panel[1:-1,1:-1]
    roll=.5*(panel[2:,:-2]+panel[:-2,2:])-centre
    flutter=.5*(panel[2:,2:]+panel[:-2,:-2])-centre
    return np.sqrt(np.mean(np.sum(np.square([roll,flutter]),axis=-1),axis=(1,2)))


def check_screen_motion(dimensions,relative):
    """Check every one-second window, not just the middle of each take.

    Remove framing drift by tracking each point on the free edge relative
    to the top of the mast. Do not count movement across a camera cut.
    """
    stride=yibin_camera.STRIDE
    one_second=yibin_camera.FPS
    windows=np.lib.stride_tricks.sliding_window_view
    for start,shot in enumerate((3,4,5)):
        block=slice(start*stride,(start+1)*stride)
        size=np.asarray(dimensions[block])
        track=np.asarray(relative[block])
        ranges=np.ptp(windows(track,one_second,axis=0),axis=-1)
        sweep=np.linalg.norm(ranges,axis=-1).mean(axis=-1)
        # The flag occupies about 40 px in the distant take. Even in a
        # lull the fly should move by at least 6% of its apparent width.
        reference=np.median(size[:,0])
        assert sweep.min()>.06*reference,(shot,sweep.min(),reference)
        mid=(stride-one_second)//2
        width,height=np.ptp(size[mid:mid+one_second],axis=0)
        print(f'  Shot {shot}, central second: width range {width:.2f} px, '
              f'height range {height:.2f} px, fly sweep {sweep[mid]:.2f} px. '
              f'Minimum one-second fly sweep {sweep.min():.2f} px')


def check_motion(sc,flag,points,faces,tags,star_area):
    """Check full shots three to five, including wind-cycle wraps and cuts."""
    uv=np.asarray(points)

    def edge(axis,value):
        ids=np.flatnonzero(uv[:,axis]==value)
        return ids[np.argsort(uv[ids,1-axis])]

    pole,fly=edge(0,0),edge(0,30)
    top,bottom=edge(1,0),edge(1,20)
    border=np.r_[pole[:0:-1],top[:-1],fly[:-1],bottom[::-1]]
    # Both animated meshes share the 9.6 cm construction grid. Sample the
    # open field clear of the hanging folds, star seams and loose edges.
    woven=np.all(uv==np.rint(uv),axis=1)
    grid=np.full((31,21),-1)
    grid[tuple(uv[woven].astype(int).T)]=np.flatnonzero(woven)
    panel=grid[17:30,1:20]
    assert panel.min()>=0
    folds=[]
    i,j,k=np.asarray(faces).T
    yellow=np.array([bool(t) for t in tags])
    pinned=np.column_stack((np.full(len(pole),.1),np.full(len(pole),-46.),
                            18.55-uv[pole,1]*.096))
    coords=np.empty((len(points),3),'f')
    motion,spans,areas=[],[],[]
    dimensions,relative=[],[]
    for frame in range(361,901):
        sc.frame_set(frame)
        obj=flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
        obj.data.vertices.foreach_get('co',coords.ravel())
        assert np.max(np.abs(coords[pole]-pinned))<1.e-5,frame
        # Test actual deformed lengths and areas, including the star seams.
        for indices,rest in ((top,2.88),(bottom,2.88),(fly,1.92)):
            length=np.linalg.norm(np.diff(coords[indices],axis=0),axis=1).sum()
            assert abs(length/rest-1)<.025,(frame,length)
        normals=np.cross(coords[j]-coords[i],coords[k]-coords[i])
        area=np.linalg.norm(normals,axis=1)*.5
        assert area.min()>1e-11 and abs(area.sum()/(2.88*1.92)-1)<.01,frame
        assert abs(area[yellow].sum()/star_area-1)<.015,frame
        areas.append(area.sum())
        xy=projection(frame,obj.matrix_world,coords)
        dimensions.append(np.ptp(xy,axis=0))
        relative.append(xy[fly]-xy[pole[0]])
        if frame>=721:
            spans.append(lower_span(xy[border]))
            # Comparable bending along both diagonals creates a quilted
            # surface. Keep the transverse RMS below 20% of the main roll.
            roll,flutter=fold_bend(coords[panel])
            assert flutter<.2*roll,(frame,roll,flutter)
            folds.append((roll,flutter))
        motion.append(coords[fly])
    check_screen_motion(dimensions,relative)
    roll,flutter=np.mean(folds,axis=0)*1000
    print(f'  Shot 5 mean roll {roll:.2f} mm, transverse bend {flutter:.2f} mm')
    assert min(spans)>15.,min(spans)
    # Check that the fly bends locally throughout the shot. Sample every
    # 9.6 cm and measure deviation from the midpoint of the adjoining chord.
    samples=np.asarray(motion)[:,::(len(fly)-1)//20]
    bend=.5*np.linalg.norm(np.diff(samples,n=2,axis=1),axis=2)
    assert bend.max(axis=1).min()>.005
    # Require a moving fly without single-frame jumps.
    speed=np.linalg.norm(np.diff(motion,axis=0),axis=2)
    accel=np.linalg.norm(np.diff(motion,n=2,axis=0),axis=2)
    assert speed[-179:].mean()>.01  # Original shot-five check
    assert speed.mean()>.01 and speed.max()<.16 and accel.max()<.05
    assert all(f.driver.is_valid and f.driver.is_simple_expression
               for f in flag.data.shape_keys.animation_data.drivers)
    print(f'  540 frames, area {min(areas):.3f}–{max(areas):.3f} m², '
          f'shot 5 lower span min {min(spans):.2f} px, frame 805 {spans[805-721]:.2f} px, '
          f'peak fly step {speed.max():.3f} m, min bend {bend.max(axis=1).min()*1000:.1f} mm')


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campuskit.base_palette()
    campuskit.material('slate','#787d7e')
    sc = bpy.context.scene
    kit = campuskit.Kit("旗杆", lod=level)
    yibin_flag.mast(kit)
    post = kit.flush()
    assert not post.data.validate()
    support = bmesh.new()
    support.from_mesh(post.data)
    assert all(e.is_manifold and e.is_contiguous for e in support.edges)
    assert all(f.calc_area() > 1.e-11 for f in support.faces)
    assert abs(max(v.co.z for v in support.verts) - 18.81) < .0001
    assert min(v.co.z for v in support.verts) < .558
    support.free()
    points, faces, tags = yibin_flag._pattern(level)
    area = [0.]*5
    for face, tag in zip(faces,tags):
        a,b,c = (points[i] for i in face)
        if tag:
            assert len(tag)==1
            area[tag[0]] += abs((b-a).cross(c-a))*.5
    unit = 5*sin(radians(36))*sin(radians(18))/sin(radians(54))
    for v,k in zip(area,(9,1,1,1,1)):
        assert abs(v-k*unit)<.002, (v,k*unit)
    plan=dict(origin=yibin_camera.ORIGIN[:2],yaw=degrees(yibin_camera.YAW))
    yibin_flag.build(plan,sc.collection,level)
    yibin_landscape._drape_flag()
    flag=sc.objects['升旗台 · 旗面']
    assert len(flag.data.polygons) == len(tags)
    bm=bmesh.new()
    bm.from_mesh(flag.data)
    assert len(bm.verts)-len(bm.edges)+len(bm.faces)==1
    assert all(e.is_manifold or e.is_boundary for e in bm.edges)
    assert all(len(e.link_faces)==2 for e in bm.edges
               if any(f.material_index for f in e.link_faces))
    assert all(len(v.link_faces)>0 for v in bm.verts)
    bm.free()
    for frame in ((1,) if level==2 else (1,799,805,811,817,822,1440)):
        sc.frame_set(frame)
        ob=flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=ob.data
        assert all(f.area>1e-11 for f in m.polygons)
        hoist=[v.co for v in m.vertices if abs(v.co.x-.1)<1e-5]
        assert len(hoist)>=21 and max(abs(p.y+46.) for p in hoist)<1e-5
    if level!=2:
        check_motion(sc,flag,points,faces,tags,sum(area)*.096**2)
    print('Flag', level, len(tags), 'triangles, printed areas', [round(v,3) for v in area])


for lod in (2,1,0):
    check(lod)
