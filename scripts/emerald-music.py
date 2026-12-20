#!/usr/bin/python3
"""Emerald · music for Zanaty dwm. Run with --preview, --install or --restore."""
import sys, os, shutil, subprocess as sp, tempfile, json, hashlib, time, re
from pathlib import Path
from urllib.parse import urlsplit,unquote
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/emeraldbar.h","scripts/emerald-bar.py","scripts/emerald-music.py","dwm/dwm"]
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
PIN=STATE/'music-player'
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def ctl(*args,strict=False):
    p=sp.run(['playerctl',*args],capture_output=True,text=True,errors='replace',timeout=2,env=dict(os.environ,LC_NUMERIC='C'))
    if strict:check(p.returncode==0,p.stderr.strip() or 'This player does not support that action.')
    return p.stdout.strip() if p.returncode==0 else ''
def players():
    raw=ctl('-a','-f','{{playerInstance}} {{status}}','status')
    pairs={}
    for line in raw.splitlines():
        k,_,s=line.partition(' ')
        if s in ('Playing','Paused','Stopped') and re.fullmatch('[a-zA-Z0-9_.-]+',k):pairs[k]=s
    if not pairs:
        for k in ctl('-l').splitlines():
            if re.fullmatch('[a-zA-Z0-9_.-]+',k):pairs[k]=ctl('-p',k,'status') or 'Stopped'
    return pairs
def select(pairs):
    pin=PIN.read_text().strip() if PIN.is_file() else ''
    if pin in pairs:return pin
    return next((p for p in pairs if pairs[p]=='Playing'),next(iter(pairs),''))
def clean(s,n=42):
    t=' '.join(''.join(x if x.isprintable() else ' ' for x in s).split())
    return t[:n-1]+'…' if len(t)>n else t
def stamp(n):return '%d:%02d'%divmod(max(0,int(n)),60)
def number(s):
    try:return max(0,min(float(s),1e15))
    except ValueError:return 0
def menu(title,rows,cover='',idx=0):
    style=('window { location: northeast; anchor: northeast; x-offset: -12px; y-offset: 40px; width: 490px; } '
           'listview { columns: 1; lines: '+str(min(len(rows),9))+'; fixed-height: false; } '
           'entry { placeholder: "Search…"; } element-text { vertical-align: 0.5; } element-icon { size: 32px; }')
    items=list(rows)
    if cover:items[0]+='\0icon\x1f'+cover
    p=sp.run(['rofi','-dmenu','-i','-no-custom','-no-auto-select','-no-markup-rows','-show-icons','-format','i','-selected-row',str(idx),'-p',title,'-theme',THEME,'-theme-str',style],input='\n'.join(items)+'\n',text=True,stdout=sp.PIPE)
    if p.returncode==1:return None
    check(p.returncode==0 and p.stdout.strip().isdigit(),'Could not open Rofi')
    i=int(p.stdout)
    return i if i<len(items) else None
def artwork(url):
    try:
        u=urlsplit(url)
        if u.scheme!='file' or u.netloc not in ('','localhost'):return ''
        p=Path(unquote(u.path))
        if p.is_absolute() and str(p).isprintable() and p.suffix.lower() in ('.jpg','.png','.jpeg','.webp') and p.is_file() and p.stat().st_size<12000000:return str(p)
    except (ValueError,OSError):pass
    return ''
def center(button=1,demo=False):
    idx=3
    while True:
        ps={'Emerald • Preview':'Playing'} if demo else players()
        k=select(ps)
        if not k:
            if button==1 and menu('  Music',['   Refresh players','   Start playback in Firefox or a music app'])==0:continue
            return
        if button!=1:
            if button in (3,4,5):ctl('-p',k,{3:'play-pause',4:'previous',5:'next'}[button],strict=True)
            return
        def meta(field):return ctl('-p',k,'metadata',field)
        if demo:title,artist,pos,total,cover='Emerald Midnight','Zanaty',94,228,''
        else:
            title=clean(meta('xesam:title')) or clean(k)
            artist=clean(meta('xesam:artist')) or clean(k)
            pos=number(ctl('-p',k,'position'))
            total=number(meta('mpris:length'))/1e6
            cover=artwork(meta('mpris:artUrl'))
        filled=round(16*min(1,pos/total)) if total else 0
        line=stamp(pos)+'   '+('━'*filled+'─'*(16-filled)+'   '+stamp(total) if total else '•  '+ps[k])
        rows=['   '+title,'   '+artist,'    '+line,'   Pause' if ps[k]=='Playing' else '   Play','   Previous','   Next','   Back 10 seconds','   Forward 10 seconds','   Player  ·  '+clean(k,27)]
        i=menu('  Now playing',rows,cover,idx)
        if i is None or demo:return
        if i==8:
            names=list(ps)
            pick=menu('  Players',['Auto  ·  Prefer playing']+[clean(name)+'  ·  '+ps[name] for name in names])
            if pick is not None:
                STATE.mkdir(parents=True,exist_ok=True)
                if pick:PIN.write_text(names[pick-1])
                else:PIN.unlink(missing_ok=True)
            idx=3
        elif i>=3:
            cmd=[('play-pause',),('previous',),('next',),('position','10-'),('position','10+')][i-3]
            ctl('-p',k,*cmd,strict=True)
            idx=i;time.sleep(.14)
BAR='''def emerald_music_block():
    try:
        states=run("playerctl","-a","-f","{{playerInstance}} {{status}}","status")
        pairs=dict(row.rsplit(" ",1) for row in states.splitlines() if " " in row)
        pin=read(Path.home()/".local/state/zanaty-dwm/music-player")
        active=pairs.get(pin) or ("Playing" if "Playing" in pairs.values() else next(iter(pairs.values()),""))
        if active=="Playing":return "0"
        if active=="Paused":return "5"
    except Exception:pass
    return "8"

'''
def swap(s,a,b,n=1):
    check(s.count(a)==n,'Unexpected bar version near '+a+'. No changes.')
    return s.replace(a,b)
def patch(h,b):
    check('"music"' not in h and 'emerald_music_block' not in b,'Music already present. No changes.')
    for a,z in [('[12]','[13]'),('n < 12','n < 13'),('n != 12','n != 13'),('i=11; i>=0','i=12; i>=0'),('i<12;','i<13;'),('"keys","bell","clock"','"keys","music","bell","clock"')]:
        h=swap(h,a,z,3 if a=='[12]' else 1)
    b=swap(b,'def status():',BAR+'def status():')
    b=swap(b,'        blocks.insert(9,bell)','        blocks.insert(9,bell)\n        if tick%2==0: music=emerald_music_block()\n        blocks.insert(9,music)')
    b=swap(b,'def action(key,n):','''def action(key,n):
    if key=="music":
        launch(sys.executable,D/"emerald-music.py","--button",str(n))
        return''')
    compile(b,'emerald-bar.py','exec')
    return h,b
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
def put(src,dst):
    fd,tmp=tempfile.mkstemp(dir=dst.parent)
    os.close(fd)
    try:
        shutil.copy2(src,tmp)
        os.replace(tmp,dst)
    finally:Path(tmp).unlink(missing_ok=True)
def restore(folder,force=False):
    check(folder.is_dir() and (folder/"manifest").is_file(),"Backup not found")
    data=json.loads((folder/"manifest").read_text())
    if not force:
        for f in FILES:
            check(digest(ROOT/f)==data[f],"Changed since install: "+f+"; automatic restore stopped. Backup: "+str(folder))
    for f in FILES:
        if (folder/f).exists():put(folder/f,ROOT/f)
        else:(ROOT/f).unlink(missing_ok=True)
    print("Restored. Log out and back in.")
def install(test=False):
    check(os.geteuid()!=0,'Run without sudo')
    for name in FILES+['dwm/dwm.c','dwm/config.h']:
        p=ROOT/name
        check(not p.is_symlink(),'Symlink: '+name)
        if name!=FILES[2]:check(p.is_file(),'Missing '+name)
    check(not (ROOT/FILES[2]).exists(),'Music script already exists. No changes.')
    old={f:digest(ROOT/f) for f in FILES}
    h,b=patch(*[(ROOT/f).read_text() for f in FILES[:2]])
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        shutil.copytree(ROOT/'dwm',stage/'dwm',ignore=shutil.ignore_patterns('.git','*.o','*.tar.gz'))
        (stage/'dwm/dwm').unlink()
        (stage/'scripts').mkdir()
        (stage/FILES[0]).write_text(h)
        (stage/FILES[1]).write_text(b)
        shutil.copyfile(SELF,stage/FILES[2])
        for f in FILES[1:3]:(stage/f).chmod(0o755)
        sp.run(['make','-C',stage/'dwm','dwm'],check=True)
        check(b'music' in (stage/'dwm/dwm').read_bytes(),'Music missing from build')
        check(digest(stage/'dwm/config.h')==digest(ROOT/'dwm/config.h'),'Build changed config.h. Stopped.')
        print('Test build OK. config.h unchanged.')
        if test or input('Install music next to the bell? [y/N] ').lower().strip() not in ('y','yes'):return
        check(all(digest(ROOT/f)==v for f,v in old.items()),'Files changed. Retry.')
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix='pre-music-',dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if old[f]:shutil.copy2(ROOT/f,backup/f)
        (backup/'manifest').write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print('Backup:',backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/'music-last').write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
        print('Installed. Save work, log out and back in to dwm.')
if __name__=='__main__':
    a=sys.argv[1:]
    try:
        if a==['--restore']:restore(Path((STATE/'music-last').read_text().strip()))
        else:
            check(THEME.is_file() and shutil.which('rofi'),'Missing Emerald theme or rofi')
            if a==['--preview']:center(demo=True)
            else:
                check(shutil.which('playerctl'),'Missing playerctl. Run sudo xbps-install -S playerctl')
                if a in (['--check'],['--install']):install(a==['--check'])
                elif not a:center()
                elif a[:1]==['--button'] and len(a)==2:center(int(a[1]))
                else:sys.exit('Use --preview, --check, --install, --restore or no options')
    except (RuntimeError,ValueError,OSError,sp.SubprocessError) as e:
        print(e,file=sys.stderr)
        if (not a or a[0]=='--button') and shutil.which('notify-send'):sp.run(['notify-send','Emerald Music',str(e)[:160]])
        sys.exit(1)
