import subprocess, os, json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from noor_paths import find_ffmpeg as _find_ff
FF=_find_ff()
from noor_paths import ROOT as NOOR_ROOT, ASSETS, DATA_JS, FONTS as _NF
ROOT=ASSETS
with open(DATA_JS,'r',encoding='utf-8') as _f: _raw=_f.read()
data=json.loads(_raw.split('window.QURAN_DATA = ',1)[1].rstrip().rstrip(';'))
FONTS=_NF
W,H=1280,720
GOLD=(212,175,95); CREAM=(248,238,214); DIM=(206,192,160)

def ar(n): return str(n).translate(str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩'))

def gradient(w,h,top_a,bot_a,mid=None):
    img=Image.new('RGBA',(w,h),(0,0,0,0))
    d=ImageDraw.Draw(img)
    for y in range(h):
        t=y/(h-1)
        if mid: a = top_a + (mid-top_a)*min(1,t/0.5) if t<0.5 else mid + (bot_a-mid)*((t-0.5)/0.5)
        else: a = top_a+(bot_a-top_a)*t
        d.line([(0,y),(w,y)],fill=(4,7,10,int(a)))
    return img

def wrap(draw, text, font, maxw):
    words=text.split(); lines=[]; cur=''
    for w_ in words:
        t=(cur+' '+w_).strip()
        if draw.textlength(t,font=font)<=maxw or not cur: cur=t
        else: lines.append(cur); cur=w_
    if cur: lines.append(cur)
    return lines

def fit_text(draw, text, path, maxw, maxh, start=46, minimum=24, spacing=18):
    size=start
    while size>minimum:
        f=ImageFont.truetype(path,size)
        lines=wrap(draw,text,f,maxw)
        lh=f.getbbox('الم')  # rough
        line_h = size*1.62
        if line_h*len(lines) <= maxh: return f,lines,line_h
        size-=2
    f=ImageFont.truetype(path,minimum); return f, wrap(draw,text,f,maxw), minimum*1.6

def overlay_for(s, a, reciter_label='تلاوة محمد صديق المنشاوي'):  # يطابق الصوت المدمج فعلًا
    ov=Image.new('RGBA',(W,H),(0,0,0,0))
    ov.alpha_composite(gradient(W,150,150,0), (0,0))
    ov.alpha_composite(gradient(W,240,0,225), (0,H-240))
    d=ImageDraw.Draw(ov)
    # gold hairline top
    d.rectangle([0,0,W,3],fill=(212,175,95,200))
    # --- ayah text ---
    path=os.path.join(FONTS,'Amiri-Regular.ttf')
    text=a['t'].replace('\ufeff','')
    L=len(text)
    start = 62 if L<=38 else (52 if L<=90 else 46)
    f,lines,lh=fit_text(d,text,path,W-300, 200, start, 26, 16)
    total=len(lines)*lh + (56 if a['i']==1 and s['n']!=1 else 0)
    y0=H-100-total
    if a['i']==1 and s['n']!=1:
        fb=ImageFont.truetype(os.path.join(FONTS,'ArefRuqaa-Regular.ttf'),27)
        bt='بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ'
        d.text(((W-d.textlength(bt,font=fb))/2, y0-4), bt, font=fb, fill=(226,205,158,255), stroke_width=2, stroke_fill=(5,8,11,170))
        y0+=56
    # ornamental separator
    sepy=int(y0-26)
    d.line([(W/2-90,sepy),(W/2-18,sepy)],fill=GOLD+(120,),width=1)
    d.line([(W/2+18,sepy),(W/2+90,sepy)],fill=GOLD+(120,),width=1)
    d.ellipse([W/2-4,sepy-4,W/2+4,sepy+4],outline=GOLD+(170,),width=1)
    cx=W/2
    # soft shadow / glow
    for lx in lines:
        pass
    for i,l in enumerate(lines):
        tw=d.textlength(l,font=f)
        x=cx-tw/2
        y=y0+i*lh
        d.text((x,y),l,font=f,fill=(255,252,242,255),stroke_width=3,stroke_fill=(6,9,12,190))
    # --- top right: surah name + meta ---
    f2=ImageFont.truetype(os.path.join(FONTS,'Amiri-Bold.ttf'),40)
    f3=ImageFont.truetype(os.path.join(FONTS,'Amiri-Regular.ttf'),21)
    name=f"سُورَةُ {s['name']}"
    tw=d.textlength(name,font=f2); x=W-44-tw
    d.text((x,26),name,font=f2,fill=CREAM+(255,),stroke_width=3,stroke_fill=(4,7,10,180))
    meta=f"{s['type']} • {ar(s['count'])} آية"
    tw2=d.textlength(meta,font=f3); d.text((W-44-tw2,78),meta,font=f3,fill=DIM+(235,))
    # --- badge: ayah number in ornate ring (top-left) ---
    cx0,cy0,R=78,66,34
    d.ellipse([cx0-R,cy0-R,cx0+R,cy0+R],fill=(8,14,12,205),outline=GOLD+(240,),width=3)
    d.ellipse([cx0-R+7,cy0-R+7,cx0+R-7,cy0+R-7],outline=GOLD+(110,),width=1)
    fn=ImageFont.truetype(os.path.join(FONTS,'Amiri-Bold.ttf'),26)
    t=ar(a['i']); bb=d.textbbox((0,0),t,font=fn)
    d.text((cx0-(bb[2]-bb[0])/2-bb[0], cy0-(bb[3]-bb[1])/2-bb[1]-3),t,font=fn,fill=(244,232,200,255))
    # --- bottom left: reciter / brand ---
    f4=ImageFont.truetype(os.path.join(FONTS,'Amiri-Regular.ttf'),20)
    d.text((46,H-70),reciter_label,font=f4,fill=DIM+(225,),stroke_width=2,stroke_fill=(4,7,10,150))
    f5=ImageFont.truetype(os.path.join(FONTS,'Amiri-Regular.ttf'),17)
    d.text((46,H-42),'المصحف المرئي • نُور',font=f5,fill=(178,164,136,190))
    # --- progress dots (bottom right) ---
    total_dots=s['count']; idx=a['i']
    step=min(14, int(300/max(total_dots,1)))
    if total_dots<=40:
        x=W-46-total_dots*step
        for k in range(total_dots):
            col=GOLD+(235,) if k==idx-1 else (200,190,170,70)
            r=3 if k!=idx-1 else 4
            d.ellipse([x+k*step-r,H-56-r,x+k*step+r,H-56+r],fill=col)
    return ov

def build(num):
    s=[x for x in data if x['n']==num][0]
    folder=s['img']
    outdir=os.path.join(ROOT,'videos',str(num)); os.makedirs(outdir,exist_ok=True)
    _p3=next((q for q in (os.path.join(ROOT,'posters_suar','16x9',f'{num:03d}.jpg'),
                          os.path.join(ROOT,'posters3d',f'{num:03d}.jpg'))
              if os.path.isfile(q)),None)
    first=Image.open(_p3 or os.path.join(ROOT,'images',folder,'1.jpg')).convert('RGB').resize((W,H),Image.LANCZOS)
    first.save(os.path.join(outdir,'poster.jpg'),quality=88)
    segs=[]
    bounds=s['bounds']          # حدود العرض: التبديل داخل الوقفة بين الآيتين
    for idx,a in enumerate(s['ayahs']):
        img=os.path.join(ROOT,'images',folder,f"{a['i']}.jpg")
        if not os.path.exists(img): continue
        st,en=bounds[idx],bounds[idx+1]
        dur=max(1.2,round(en-st,2))   # المدة = حدّ العرض التالي − حدّ العرض الحالي (تزامن تام)
        ovp=os.path.join(outdir,f'_o{a["i"]}.png'); overlay_for(s,a).save(ovp)
        seg=os.path.join(outdir,f'_s{a["i"]}.mp4')
        vf=(f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:in_range=full:out_range=tv,crop={W}:{H},setsar=1,"
            f"eq=brightness=-0.05:contrast=1.06:saturation=1.03,format=yuv420p[bg];"
            f"[1:v]format=rgba[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]")
        # الصوت: نأخذ من التلاوة الشريحة نفسها بالضبط (يضمن تزامن الصورة مع ما يُسمع)
        a0,a1=bounds[idx],bounds[idx+1]
        subprocess.run([FF,'-y','-hide_banner','-loglevel','error',
             '-loop','1','-i',img,'-loop','1','-i',ovp,
             '-ss',f'{a0:.3f}','-t',f'{dur:.3f}','-i',os.path.join(ROOT,'audio',f'{num:03d}.mp3'),
             '-filter_complex',vf,'-map','[v]','-map','2:a','-t',f'{dur:.3f}','-r','25',
             '-c:v','libx264','-preset','veryfast','-crf','27','-pix_fmt','yuv420p',
             '-c:a','aac','-b:a','128k','-ar','44100',seg],check=True)
        os.remove(ovp); segs.append(seg)
    lst=os.path.join(outdir,'_l.txt')
    open(lst,'w').write(''.join(f"file '{p}'\n" for p in segs))
    final=os.path.join(outdir,'surah.mp4')
    subprocess.run([FF,'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',lst,
        '-c:v','libx264','-preset','veryfast','-crf','27','-pix_fmt','yuv420p','-color_range','tv',
        '-fps_mode','cfr','-r','25','-af','aresample=async=1:min_hard_comp=0.02',
        '-c:a','aac','-b:a','128k','-movflags','+faststart',final],check=True)
    for p in segs+[lst]:
        try: os.remove(p)
        except OSError: pass
    print('FINAL',num,round(os.path.getsize(final)/1e6,2),'MB',flush=True)

if __name__ == '__main__':
    for n in [int(x) for x in sys.argv[1:]]:
        build(n)
