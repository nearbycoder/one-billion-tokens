"""Rebuild with uv run --with pillow --with numpy python art/generated/process.py."""
from pathlib import Path
import math
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, PngImagePlugin

ART = Path(__file__).resolve().parent
DEST = ART.parents[1] / 'game/Assets/Art/Textures'
N = 1024
y, x = np.indices((N, N))
rng = np.random.default_rng(8419)
outputs = []
tiles = []
FONTS = Path('/System/Library/Fonts/Supplemental')
def font(size, name='Arial Black.ttf'):
    return ImageFont.truetype(str(FONTS/name),size)
def rgb(a):
    return Image.fromarray(np.uint8(np.clip(a,0,255)))
def save(name, im, color=True):
    path = DEST/(name+'.png')
    backup = ART/'old'/path.name
    if path.exists() and not backup.exists() and name in ORIGINAL:
        shutil.copy2(path,backup)
    info = PngImagePlugin.PngInfo()
    if color:
        info.add(b'sRGB', b'\0')
    im.save(path,pnginfo=info)
    outputs.append(name)

ORIGINAL = {'ArcadeCarpet','ArcadePoster','ArcadeScreen','ArcadeScreen2','CabinetArt','ConcreteFloor','MarqueeExchange','PosterStarBlaster','WallBrick','WoodPanel'}
def noise(sx,sy=None):
    """Interpolated random lattice on a torus, including wraparound neighbors."""
    sy = sy or sx
    a = rng.normal(size=(sy,sx))
    xx,yy=x*sx/N,y*sy/N
    ix,iy=xx.astype(int),yy.astype(int)
    u,v=xx%1,yy%1
    u,v=u*u*(3-2*u),v*v*(3-2*v)
    return ((1-v)*((1-u)*a[iy,ix]+u*a[iy,(ix+1)%sx])+
            v*((1-u)*a[(iy+1)%sy,ix]+u*a[(iy+1)%sy,(ix+1)%sx]))
def surface(name,im,height=None):
    if name != 'HazardStripes':
        # Overlap both ends of the sample; the final boundary lies inside
        # the same continuous source patch on each axis.
        overlap=128
        sample=Image.open(ART/f'raw_{name}.png').convert('L').resize((N+overlap,N+overlap),Image.Resampling.LANCZOS)
        field=np.asarray(sample,dtype=float)
        for axis in (0,1):
            field=np.swapaxes(field,0,axis)
            blend=(.5-.5*np.cos(np.linspace(0,math.pi,overlap)))[:,None]
            field[:overlap]=field[N:]*(1-blend)+field[:overlap]*blend
            field=np.swapaxes(field[:N],0,axis)
        strength={'ArcadeCarpet':3,'ConcreteFloor':5,'WallBrick':4,'WoodPanel':8,'CeilingTile':8,'TreadPlate':4}[name]
        detail=np.clip((field-field.mean())/max(1,field.std()),-4,4)
        im=rgb(np.asarray(im)+detail[:,:,None]*strength)
        if height is not None:
            height=height+.10*detail
    save(name,im)
    tiles.append(name)
    thumb=im.resize((384,384),Image.Resampling.LANCZOS)
    rgb(np.tile(np.asarray(thumb),(3,3,1))).save(ART/('preview_'+name+'_3x3.png'))
    if height is not None:
        dx=(np.roll(height,1,1)-np.roll(height,-1,1))/2
        dy=(np.roll(height,-1,0)-np.roll(height,1,0))/2
        n=np.stack((dx,dy,np.ones_like(dx)),axis=-1)
        n=n/np.linalg.norm(n,axis=-1,keepdims=True)
        save(name+'Normal',rgb(np.rint((n+1)*127.5)),False)
def tint(base, value, scale=(1,1,1)):
    return rgb(np.array(base)+value[:,:,None]*np.array(scale))
def ridge(coordinate,period,width):
    dist=abs((coordinate+period/2)%period-period/2)
    return np.maximum(0,1-dist/width)
def star(cx,cy,r,inner=.44,n=5,angle=-math.pi/2):
    return [(cx+math.cos(angle+i*math.pi/n)*r*(inner if i%2 else 1),
             cy+math.sin(angle+i*math.pi/n)*r*(inner if i%2 else 1)) for i in range(2*n)]
grain=noise(254)
fine=noise(480)
cloud=noise(12)
# Confetti is stamped on all touching copies of the torus.
carpet=tint((15,17,37),3*cloud+2*grain+2*np.cos((x+y)*math.pi/2))
draw=ImageDraw.Draw(carpet)
colors=['#eb458d','#37bfc7','#d7b34d','#96bf62','#e8864b','#7667c5']
for row in range(11):
    for col in range(11):
        cx,cy=(np.array([col,row])+rng.uniform(.05,.95,2))*N/11
        r=rng.uniform(8,24)
        kind=rng.integers(7)
        a=rng.uniform(0,2*math.pi)
        c=rng.choice(colors)
        for ox in (-N,0,N):
            for oy in (-N,0,N):
                xx,yy=cx+ox,cy+oy
                def pt(u,v):
                    return (xx+r*(u*math.cos(a)-v*math.sin(a)),yy+r*(u*math.sin(a)+v*math.cos(a)))
                if kind==0:
                    draw.polygon(star(xx,yy,r,.3,4,a),fill=c)
                elif kind in (1,2):
                    coords=[pt(-1,.65),pt(.15,-1),pt(1,.65),pt(-1,.65)]
                    draw.line(coords,fill=c,width=4,joint='curve')
                elif kind==3:
                    draw.ellipse((xx-r*.6,yy-r*.6,xx+r*.6,yy+r*.6),outline=c,width=4)
                    draw.line([pt(-1,.24),pt(1,-.24)],fill=c,width=3)
                elif kind==4:
                    draw.line([pt(t,.30*math.sin(t*7)) for t in np.linspace(-1,1,36)],fill=c,width=4)
                elif kind==5:
                    draw.line([pt(-.65,.3),pt(.65,-.3)],fill=c,width=5)
                else:
                    draw.ellipse((xx-3,yy-3,xx+3,yy+3),fill=c)
surface('ArcadeCarpet',rgb(np.asarray(carpet)+grain[:,:,None]*1.3))
course=y//64
shift=x+(course%2)*64
joint=np.maximum(ridge(y,64,3.6),ridge(shift,128,3.7))
blocks=rng.normal(0,2.2,(16,8))[course,(shift//128)%8]
pits=np.maximum(-grain-.75,0)
surface('WallBrick',tint((46,57,70),blocks+cloud*2+grain*1.8-pits*4-joint*19),1.15*(1-joint)+.08*grain-.19*pits)
joint=ridge(x-485,N,2.8)
stain=np.maximum(0,noise(6)-.65)
surface('ConcreteFloor',tint((136,131,122),cloud*3+noise(35)*2+grain*1.5-6*stain-19*joint),.10*grain-1.1*joint)
board=np.floor(x*6/N).astype(int)
groove=ridge(x,N/6,3.5)
flow=2*np.pi*x*24/N+noise(10,3)*3+noise(32,6)*.9
veins=(.5+.5*np.cos(flow))**7
grain_lines=noise(110,5)
wood=grain_lines*4+noise(250,12)*2+noise(24,3)*3-veins*9-groove*23
surface('WoodPanel',tint((84,50,33),wood+np.array([2,-1,4,0,-4,2])[board],(1,.75,.53)),.08*grain_lines-1.6*groove-.10*veins)
grid=np.maximum(ridge(x,256,4.5),ridge(y,256,4.5))
fiss=np.maximum(noise(176,340)-.88,0)
surface('CeilingTile',tint((205,198,177),cloud*2.1+grain*2.8-23*fiss-115*np.minimum(1,grid*1.8)),.08*grain-.40*fiss-1.45*grid)
row=y//32
u=(x+(row%2)*32+32)%64-32
v=y%32-16
sign=np.where((row+(x+(row%2)*32+32)//64)%2,1,-1)
rot=(u+sign*v)*.707
cross=(v-sign*u)*.707
lug=np.maximum(0,1-abs(rot)/19-abs(cross)/5.6)
surface('TreadPlate',tint((55,62,67),3*cloud+2*grain+44*np.sqrt(lug)+noise(110,8)*1.5),.06*grain+2.2*lug)
stripe=((x+y)//64)%2
surface('HazardStripes',rgb(np.where(stripe[:,:,None],(216,166,44),(33,35,36))+ (cloud*3+grain*2+np.maximum(noise(190,60)-1.4,0)*12)[:,:,None]).resize((512,512),Image.Resampling.LANCZOS))

# Game graphics are drawn at the native raster before CRT treatment.
glyph_rows = {
'A':'0e11111f111111','B':'1e11111e11111e','C':'0f10101010100f','D':'1e11111111111e','E':'1f10101e10101f',
'F':'1f10101e101010','G':'0f10101711110f','H':'1111111f111111','I':'1f04040404041f','J':'0702020212120c',
'K':'11121418141211','L':'1010101010101f','M':'111b1515111111','N':'11191915131311','O':'0e11111111110e',
'P':'1e11111e101010','Q':'0e11111115120d','R':'1e11111e141211','S':'0f10100e01011e','T':'1f040404040404',
'U':'1111111111110e','V':'111111110a0a04','W':'1111111515150a','X':'11110a040a1111','Y':'11110a04040404',
'Z':'1f01020408101f','0':'0e11131519110e','1':'040c040404040e','2':'0e11010204081f','3':'1e01010e01011e',
'4':'02060a121f0202','5':'1f10101e01011e','6':'0e10101e11110e','7':'1f010202040808','8':'0e11110e11110e',
'9':'0e11110f01010e','/':'01020204080810','-':'0000001f000000','.':'00000000000c0c',' ':'00000000000000'}
def pixeltext(d,xy,s,c,scale=1):
    xx,yy=xy
    for ch in s:
        for j,mask in enumerate(bytes.fromhex(glyph_rows[ch])):
            for i in range(5):
                if mask & (16>>i):
                    px,py=xx+i*scale,yy+j*scale
                    d.rectangle((px,py,px+scale-1,py+scale-1),fill=c)
        xx+=6*scale
def crt(name,im):
    image=np.asarray(im.resize((1024,768),Image.Resampling.NEAREST),dtype=float)
    yy,xx=np.indices(image.shape[:2])
    gain=1-.043*((xx-512)/512)**2-.042*((yy-384)/384)**2-.047*(yy%4==3)
    save(name,rgb(image*gain[:,:,None]))
def sprite(d,cx,cy,pattern,colors,scale=1):
    for j,line in enumerate(pattern):
        for i,ch in enumerate(line):
            if ch!='.':
                xx=cx+(i-len(line)//2)*scale
                yy=cy+(j-len(pattern)//2)*scale
                d.rectangle((xx,yy,xx+scale-1,yy+scale-1),fill=colors[int(ch)])
bug=['.1...1.','..111..','.02220.','0111110','0111110','.10001.','1.1.1.1']
maze=Image.new('RGB',(256,192),'#090d20')
d=ImageDraw.Draw(maze)
pixeltext(d,(7,6),'1UP 004250  HI 1000000','#ffe8ac')
# Recursive backtracker. Open extra loops to provide multiple routes.
w,h=15,9
walls=set()
for j in range(h):
    for i in range(w):
        if i+1<w: walls.add((i,j,i+1,j))
        if j+1<h: walls.add((i,j,i,j+1))
visited={(0,0)}
stack=[(0,0)]
while stack:
    i,j=stack[-1]
    options=[(a,b) for a,b in [(i-1,j),(i+1,j),(i,j-1),(i,j+1)] if 0<=a<w and 0<=b<h and (a,b) not in visited]
    if not options:
        stack.pop()
        continue
    nxt=options[rng.integers(len(options))]
    a,b=sorted(((i,j),nxt))
    walls.discard((*a,*b))
    visited.add(nxt)
    stack.append(nxt)
for edge in sorted(walls):
    if rng.random()<.22: walls.remove(edge)
def rail(box):
    d.line(box,fill='#324b97',width=4)
    d.line(box,fill='#46c8e0',width=1)
for i,j,ii,jj in sorted(walls):
    xx,yy=8+i*16,21+j*17
    rail((xx+16,yy,xx+16,yy+17) if ii>i else (xx,yy+17,xx+16,yy+17))
d.rectangle((7,20,249,175),outline='#58cfdb',width=2)
for j in range(h):
    for i in range(w):
        xx,yy=16+i*16,29+j*17
        if (i,j) in [(3,2),(11,5),(5,7),(7,4)]:
            sprite(d,xx,yy,bug,('#ba4878','#ff85ae','#ffefbd') if i!=7 else ('#216360','#4de7ac','#ffefbd'))
        elif (i+j)%9==0: d.polygon(star(xx,yy,4,.5,4),fill='#ffe088')
        else: d.rectangle((xx,yy,xx+1,yy+1),fill='#eeb565')
pixeltext(d,(8,181),'NEON NIBBLER','#eeb4d3')
pixeltext(d,(195,181),'MAZE 03','#7cdac1')
crt('ArcadeScreen',maze)
shooter=Image.new('RGB',(256,192),'#090c22')
d=ImageDraw.Draw(shooter)
for i in range(155):
    xx,yy=rng.integers(0,256),rng.integers(18,180)
    d.line((xx,yy,xx,yy+rng.integers(1,4)),fill=rng.choice(['#384779','#866397','#6a9cb4']))
ship=['.....1.....','....121....','....121....','.1.12221.1.','.101232101.','11012321011','10022322001','...40404...','....4.4....']
enemy=['1.......1','.10...01.','.1122211.','001222100','..10101..','.1.....1.']
for row in range(3):
    for col in range(5-row):
        sprite(d,43+col*40+row*16,36+row*20+int(4*math.sin(col)),enemy,('#673a78','#f36589','#ffcd77'),2)
sprite(d,124,153,ship,('#294e8a','#77a6ca','#edf8dd','#49d9ca','#ff9651'),2)
for xx,yy in [(119,129),(128,129),(119,106),(128,106)]:
    d.rectangle((xx,yy,xx+1,yy+5),fill='#6dfde5')
for xx,yy in [(71,113),(157,95),(181,123)]:
    d.polygon(star(xx,yy,3,.5,4),fill='#ffac72')
pixeltext(d,(8,6),'1UP 008640  HI 1000000','#e3f7d9')
pixeltext(d,(8,181),'STAR BLASTER','#79cbd4')
pixeltext(d,(191,181),'WAVE 04','#eda578')
crt('ArcadeScreen2',shooter)
shop=Image.new('RGB',(256,192),'#101e1b')
d=ImageDraw.Draw(shop)
pixeltext(d,(12,9),'VAULT TERMINAL / 04','#80af83')
pixeltext(d,(12,25),'UPGRADES','#ffce77',3)
d.line((12,54,244,54),fill='#618066')
pixeltext(d,(15,62),'MODULE','#9ab38a')
pixeltext(d,(198,62),'TOKENS','#9ab38a')
for i,(label,price) in enumerate([('PICKUP RANGE','250'),('TOKEN MAGNET','500'),('VAULT CAPACITY','750'),('SPRINT BOOST','900'),('LUCK MULTIPLIER','1200')]):
    yy=76+i*18
    fg='#24392e' if i==1 else '#b7dca4'
    if i==1:d.rectangle((10,yy-3,245,yy+11),fill='#e5bb68')
    d.ellipse((16,yy-1,24,yy+7),outline=fg,width=2)
    d.line((20,yy+1,20,yy+5),fill=fg)
    pixeltext(d,(32,yy),label,fg)
    pixeltext(d,(237-6*len(price),yy),price,fg)
d.line((12,169,244,169),fill='#618066')
pixeltext(d,(13,177),'CREDIT 001450','#ffc974')
pixeltext(d,(174,177),'SELECT / BUY','#98c099')
crt('KioskScreen',shop)

# Original illustrated prints retain their entire composition and hand lettering.
for name,dims in [('ArcadePoster',(768,1024)),('PosterStarBlaster',(768,1024)),
                  ('PosterCoinComet',(768,1024)),('PosterNeonNibbler',(768,1024)),
                  ('CabinetArt',(768,1024)),('PinballBackglass',(1024,768)),('SodaFront',(512,1024))]:
    raw=Image.open(ART/f'raw_{name}.png').convert('RGB')
    save(name,raw.resize(dims,Image.Resampling.LANCZOS))

def marquee(name,title):
    yy,xx=np.indices((256,1024))
    t=xx/1024
    halo=np.sin(np.pi*yy/256)
    panel=rgb(np.stack((70-38*t+24*halo,14+3*t+2*halo,43+25*t+6*halo),axis=-1))
    d=ImageDraw.Draw(panel)
    for i in range(100):
        px,py=rng.integers(0,1024),rng.integers(0,256)
        d.polygon(star(px,py,rng.uniform(1,6),.21,4),fill=rng.choice(['#bf8c8a','#e4b593','#ab709a']))
    # Sweep stripes sit behind the type on both matching signs.
    for i in range(3):
        d.line((-35,205+11*i,1060,90+11*i),fill=['#a43a61','#d65868','#f0986b'][i],width=3)
    face=font(155,'Arial Black.ttf')
    box=face.getbbox(title)
    mask=Image.new('L',(box[2]-box[0]+8,box[3]-box[1]+8))
    ImageDraw.Draw(mask).text((4-box[0],4-box[1]),title,font=face,fill=255)
    width=864 if len(title)>10 else 704
    mask=mask.resize((width,117),Image.Resampling.LANCZOS)
    ox,oy=(1024-width)//2,62
    expanded=Image.new('L',panel.size)
    expanded.paste(mask,(ox,oy))
    outline=expanded.filter(ImageFilter.MaxFilter(11))
    for offset in range(12,0,-1):
        panel.paste('#401b34',(offset,offset),outline)
    panel.paste('#efb86f',(0,0),outline)
    panel.paste('#6f3a3c',(0,0),expanded.filter(ImageFilter.MaxFilter(5)))
    stops=[(0,(255,251,210)),(.28,(255,223,146)),(.49,(238,177,76)),(.50,(136,69,43)),(.61,(191,106,48)),(1,(255,222,132))]
    f=(yy-oy)/117
    chrome=rgb(np.stack([np.interp(f,[s for s,c in stops],[c[k] for s,c in stops]) for k in range(3)],axis=-1))
    panel.paste(chrome,(0,0),expanded)
    save(name,panel)
marquee('MarqueeExchange','TOKEN EXCHANGE')
marquee('MarqueeUpgrades','UPGRADES')

# Exact discrete die heights, centered on the half-pixel axis.
emblem=Image.new('L',(N,N))
d=ImageDraw.Draw(emblem)
for r,val in [(500,255),(455,102),(393,220),(387,102)]:
    d.ellipse((512-r,512-r,511+r,511+r),fill=val)
d.polygon(star(511.5,519,318,.46),fill=210)
d.text((512,516),'1B',font=font(110),fill=250,anchor='mm')
def arc_type(text,angles,radius,reverse=False):
    face=font(46,'Arial Bold.ttf')
    for ch,angle in zip(text,np.linspace(*angles,len(text))):
        if ch==' ': continue
        rad=math.radians(angle)
        stamp=Image.new('L',(80,80))
        pen=ImageDraw.Draw(stamp)
        if ch=='★': pen.polygon(star(40,40,19),fill=255)
        else: pen.text((40,40),ch,font=face,fill=255,anchor='mm')
        rotation=-angle+90 if reverse else -angle-90
        stamp=stamp.rotate(rotation,Image.Resampling.BICUBIC).point(lambda v:255 if v>=128 else 0)
        emblem.paste(228,(round(511.5+radius*math.cos(rad))-40,round(511.5+radius*math.sin(rad))-40),stamp)
arc_type('ONE BILLION TOKENS',(-175,-5),425)
arc_type('★ ARCADE VAULT ★',(167,13),425,True)
save('TokenEmblem',emblem,False)

def contact(names,path,tiles_only=False):
    cols=4 if tiles_only else 5
    cw,ch=304,243
    out=Image.new('RGB',(cols*cw,math.ceil(len(names)/cols)*ch),'#191c23')
    pen=ImageDraw.Draw(out)
    for i,name in enumerate(names):
        px,py=i%cols*cw,i//cols*ch
        src=ART/f'preview_{name}_3x3.png' if tiles_only else DEST/f'{name}.png'
        thumb=Image.open(src).convert('RGB')
        thumb.thumbnail((cw-12,ch-32),Image.Resampling.LANCZOS)
        out.paste(thumb,(px+(cw-thumb.width)//2,py+(ch-30-thumb.height)//2))
        pen.text((px+cw//2,py+ch-23),name,anchor='mt',font=font(15,'Arial Bold.ttf'),fill='#ebe3ce')
    out.save(path)
contact(outputs,ART/'contact_sheet.png')
contact(tiles,ART/'tiling_review.png',True)
