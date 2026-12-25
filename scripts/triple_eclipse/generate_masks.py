"""Generate native damage decal masks from the actual approved artwork vector union.
Requires Inkscape only when regenerating the silhouette SVGs, not for game compilation.
"""
from pathlib import Path
import math,re,subprocess,tempfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent
NS="http://www.w3.org/2000/svg"
ET.register_namespace("",NS)

def ellipse(cx,cy,rx,ry):
    k=.55228475
    return (f'M {cx-rx} {cy} C {cx-rx} {cy-ry*k} {cx-rx*k} {cy-ry} {cx} {cy-ry} '
            f'C {cx+rx*k} {cy-ry} {cx+rx} {cy-ry*k} {cx+rx} {cy} '
            f'C {cx+rx} {cy+ry*k} {cx+rx*k} {cy+ry} {cx} {cy+ry} '
            f'C {cx-rx*k} {cy+ry} {cx-rx} {cy+ry*k} {cx-rx} {cy} Z')

def mask_paths(which):
    name='legendary' if which=='D' else 'mythical-divine'
    art=ET.parse(ROOT/f'triple-eclipse-{name}.svg')
    root=art.getroot()
    for e in list(root):
        if e.tag.endswith('defs') or (e.tag.endswith('path') and e.attrib['fill']=='none'):
            root.remove(e)
        elif e.tag.endswith('path'):
            e.set('fill','#993300'); e.set('stroke','none');e.set('stroke-width','0')
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'input.svg';dest=Path(d)/'union.svg'
        art.write(src,encoding='unicode')
        subprocess.run(['inkscape',str(src),'--batch-process','--actions',
                        f'select-all;path-union;export-type:svg;export-filename:{dest};export-do'],
                        check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        paths=[e for e in ET.parse(dest).getroot().iter() if e.tag.endswith('path')]
        assert len(paths)==1 and not paths[0].attrib.get('transform')
        outline=paths[0].attrib['d']
    # Preserve the three orange front emitter recesses and rear luminous vents
    # as genuine holes in the decal alpha stencil. No bounding box approximation.
    front=28 if which=='D' else 0
    holes=[ellipse(cx-front,cy,5.25,6.8) for cx,cy in [(176,25),(190,38.5),(176,52)]]
    for i in range(3):
        x=54+i*8
        holes.append(f'M {x+.7} 26 L {x+5.1} 26 L {x+7.7} 42.4 L {x+4.4} 45.2 L {x+2} 44.5 Z')
    if which=='E':
        for i in range(4):
            x=119+i*6.5
            holes.append(f'M {x} 27 L {x+4.1} 27 Q {x+2.3} 33 {x+3} 38 L {x-1} 38 Q {x-1.6} 32 {x} 27 Z')
        holes.append('M 114 10.8 L 126 11 L 140 14.2 L 142 15.5 L 125 12.4 L 113.8 12.1 Z')
    return outline+' '+' '.join(holes),root.attrib['viewBox']

def compile_path(d):
    tokens=re.findall(r'[MLCQZmlcqz]|[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?',d)
    cmd=[];data=[];i=0;point=None
    while i<len(tokens):
        op=tokens[i].upper();i+=1
        if op=='Z':
            cmd.append('2');data.extend(point);continue
        n={'M':2,'L':2,'Q':4,'C':6}[op]
        vals=tokens[i:i+n];i+=n
        cmd.append(str({'M':1,'L':2,'Q':3,'C':6}[op]))
        data.extend(vals)
        if op=='M':point=vals
    return ','.join(cmd),','.join(data)

def generate(which):
    d,viewbox=mask_paths(which)
    name='topTripleEclipse'+which+'_mask'
    (ROOT/(name+'.svg')).write_text(f'<svg xmlns="{NS}" viewBox="{viewbox}"><path fill="#993300" fill-rule="evenodd" d="{d}"/></svg>')
    commands,data=compile_path(d)
    source=f'''package com.supermechs.itemsLibrary2 {{
import flash.display.MovieClip;
import flash.display.GraphicsPathWinding;
public dynamic class {name} extends MovieClip {{
    public function {name}() {{
        super();
        graphics.beginFill(0x993300);
        graphics.drawPath(Vector.<int>([{commands}]),Vector.<Number>([{data}]),GraphicsPathWinding.EVEN_ODD);
        graphics.endFill();
    }}
}}
}}
'''
    (ROOT/(name+'.as')).write_text(source)

if __name__=='__main__':
    for which in 'DE':generate(which)
