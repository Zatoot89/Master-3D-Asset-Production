#!/usr/bin/env python3
"""Render a GLB locally using VTK's importer, for geometry inspection only.
Requires VTK with usable offscreen OpenGL/EGL or OSMesa; not a target engine test.
"""
import argparse
import math
from pathlib import Path
import vtk


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('glb',type=Path); p.add_argument('output',type=Path)
    p.add_argument('--width',type=int,default=960); p.add_argument('--height',type=int,default=720)
    p.add_argument('--view',choices=['hero','front','side','back'],default='hero')
    p.add_argument('--up',choices=['y','z'],default='y')
    a=p.parse_args()
    if not a.glb.is_file() or min(a.width,a.height)<64 or a.output.suffix.lower()!='.png':
        p.error('Require an existing GLB, dimensions >=64 and PNG output')
    import os
    rw=vtk.vtkRenderWindow()
    if rw.GetClassName() == 'vtkXOpenGLRenderWindow' and not os.environ.get('DISPLAY'):
        raise RuntimeError('VTK needs an X display here. Use a working offscreen build or Blender.')
    rw.SetOffScreenRendering(1); rw.SetSize(a.width,a.height); rw.SetMultiSamples(4)
    imp=vtk.vtkGLTFImporter(); imp.SetFileName(str(a.glb)); imp.SetRenderWindow(rw)
    if imp.Update() is False: raise RuntimeError('VTK glTF import failed')
    ren=imp.GetRenderer(); ren.SetBackground(.065,.085,.12); ren.SetBackground2(.18,.22,.28); ren.GradientBackgroundOn()
    bounds=ren.ComputeVisiblePropBounds()
    if not all(math.isfinite(v) for v in bounds) or any(bounds[i]>bounds[i+1] for i in (0,2,4)):
        raise RuntimeError('No finite visible bounds')
    center=[(bounds[i]+bounds[i+1])/2 for i in (0,2,4)]
    radius=max(math.sqrt(sum((bounds[i+1]-bounds[i])**2 for i in (0,2,4)))/2,1e-4)
    direction={'hero':(.85,.42,1.45),'front':(0,0,1),'side':(1,0,0),'back':(0,0,-1)}[a.view]
    up=(0,1,0)
    if a.up=='z': direction=(direction[0],-direction[2],direction[1]); up=(0,0,1)
    cam=vtk.vtkCamera(); cam.SetFocalPoint(*center); cam.SetViewUp(*up)
    norm=math.sqrt(sum(v*v for v in direction)); cam.SetPosition(*(center[i]+direction[i]*radius*4/norm for i in range(3)))
    cam.ParallelProjectionOn(); cam.SetParallelScale(radius*1.15*max(1,a.height/a.width)); ren.SetActiveCamera(cam)
    # Deliberately use an inspection lighting setup, not the asset's native production lights.
    ren.RemoveAllLights(); ren.AutomaticLightCreationOff()
    for pos,color,strength in [((-2,3,4),(1,.96,.91),1.2),((3,2,2),(.85,.92,1),.85),((0,4,-3),(.8,.88,1),.9)]:
        if a.up=='z': pos=(pos[0],-pos[2],pos[1])
        light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(*(center[i]+pos[i]*radius for i in range(3))); light.SetFocalPoint(*center); light.SetColor(*color); light.SetIntensity(strength); light.SetPositional(False); ren.AddLight(light)
    ren.ResetCameraClippingRange(); rw.Render()
    w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.ReadFrontBufferOff(); w.Update()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(a.output)); writer.SetInputConnection(w.GetOutputPort()); writer.Write(); rw.Finalize()
    if not a.output.is_file() or not a.output.stat().st_size: raise RuntimeError('PNG output missing')
    print(a.output)

if __name__=='__main__': main()
