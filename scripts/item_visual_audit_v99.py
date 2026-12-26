"""Compare native ADMIN render exports with captured item groups and reference art."""
from pathlib import Path
import collections,csv,json,hashlib,sys,re,math
from PIL import Image,ImageChops,ImageStat,ImageDraw
import numpy as np
from offline_catalog import catalog,EQUIPMENT
D=Path('data');O=D/'item_catalog_audit_v99';O.mkdir(exist_ok=True)
native=Path(sys.argv[1] if len(sys.argv)>1 else '../android-lab/catalog-icons-v99')
rows,ids,admin=catalog();by={r['itemID']:r for r in rows};maxs=[by[i] for i in sorted(admin)]
def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
def rgba(p):
 im=Image.open(p).convert('RGBA');bb=im.getbbox()
 if not bb:raise ValueError('empty image')
 return im.crop(bb)
def canvas(im,size=96):
 im=im.copy();im.thumbnail((size-8,size-8),Image.Resampling.LANCZOS)
 # enlarge small native exports to same long edge for comparison
 k=min((size-8)/im.width,(size-8)/im.height)
 im=im.resize((max(1,round(im.width*k)),max(1,round(im.height*k))),Image.Resampling.LANCZOS)
 c=Image.new('RGBA',(size,size));c.alpha_composite(im,((size-im.width)//2,(size-im.height)//2));return c
valid={};missing=[]
for r in maxs:
 p=native/f"{r['itemID']}.png"
 try:
  im=rgba(p);valid[r['itemID']]=(p,im,hashlib.sha256(p.read_bytes()).hexdigest())
 except (OSError,ValueError):missing.append(r['itemID'])
shared=collections.defaultdict(list)
for r in maxs:shared[r['type'],r['specialStatus'],r['_grp']].append(r)
same=[]
for k,v in shared.items():
 if len({a['damageType'] for a in v})>1:
  hashes=[valid.get(a['itemID'],(None,None,None))[2] for a in v]
  same.append({'group':k[2],'tier':k[1],'names':[a['fullName'] for a in v],'ids':[a['itemID'] for a in v],'pixel_identical':None not in hashes and len(set(hashes))==1})
refs={norm(p.stem):p for p in (D/'item_images').glob('*.png')}
alias={'fructuredbasaltannihilator':'fracturedbasaltannihilator','fructuredbasaltdissolver':'fracturedbasaltdissolver','flamebatteryarmor':'flamingbatteryarmor','energyfortress':'electricfortress'}
top={}
for r in maxs:
 n=r['fullName']
 if n not in top or r['specialStatus']>top[n]['specialStatus']:top[n]=r
matches=[];unref=[]
for name,r in sorted(top.items()):
 i=r['itemID'];p=refs.get(alias.get(norm(name),norm(name)))
 if not p or i not in valid:unref.append(name);continue
 try:
  a=canvas(valid[i][1]);b=canvas(rgba(p))
  aa=np.asarray(a)[:,:,3]>64;bb=np.asarray(b)[:,:,3]>64
  iou=float(np.logical_and(aa,bb).sum()/max(1,np.logical_or(aa,bb).sum()))
  over=np.logical_and(aa,bb)
  col=float(np.abs(np.asarray(a)[:,:,:3].astype(float)-np.asarray(b)[:,:,:3].astype(float))[over].mean()/255) if over.any() else 1
  aspect=abs(math.log((valid[i][1].width/valid[i][1].height)/(rgba(p).width/rgba(p).height)))
  matches.append({'name':name,'id':i,'original_group':r['_grp'],'reference':p.name,'silhouette_iou':round(iou,4),'overlap_rgb_delta':round(col,4),'aspect_log_delta':round(aspect,4)})
 except (OSError,ValueError):unref.append(name)
fields=['name','id','original_group','reference','silhouette_iou','overlap_rgb_delta','aspect_log_delta']
with open(O/'visual_reference_comparison.csv','w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(matches)
summary={'native_variants_expected':len(maxs),'native_icons_valid':len(valid),'missing_ids':missing,'family_count':len(top),'community_icon_comparisons':len(matches),'without_independent_image':len(unref),'shared_element_art':same,'community_visual_metric_caveat':'Community art may be old, differently cropped, recolored, or design-edited. Low similarity is a review flag, not proof original renderer wrong.'}
(O/'visual_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
# Flag most different community shapes for manual visual review, not changes.
bad=sorted(matches,key=lambda r:r['silhouette_iou'])[:28]
out=Image.new('RGB',(800,112*7),'#102238');draw=ImageDraw.Draw(out)
for idx,z in enumerate(bad):
 x=(idx%4)*200;y=(idx//4)*112;n=top[z['name']]
 a=canvas(valid[n['itemID']][1],75);p=refs[norm(z['reference'].removesuffix('.png'))];b=canvas(rgba(p),75)
 out.paste(a,(x+15,y+17),a);out.paste(b,(x+105,y+17),b)
 draw.text((x+4,y+2),z['name'][:27],fill='#FFFFFF');draw.text((x+12,y+92),'native',fill='#A7E5BC');draw.text((x+106,y+92),'ref '+str(z['silhouette_iou']),fill='#FFC972')
out.save(O/'comparison_review.png')
print(json.dumps(summary,indent=2))
