#!/usr/bin/python3
"""Emerald Displays for the Zanaty dwm session."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, runpy
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/config.h","scripts/emerald-displays.py","dwm/dwm"]
D=ROOT/"scripts"
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
import fcntl,select,signal
def patch(cfg):
    key='    { MODKEY, XK_p, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-displays.py") },'
    check(re.search(r'(?m)^#define\s+MODKEY\s+Mod4Mask\b',cfg),'Expected Super as MODKEY')
    hits=re.findall(r'\{\s*\(?(?:MODKEY|Mod4Mask)\)?\s*,\s*XK_p\s*,',cfg)
    if key in cfg and len(hits)==1:return cfg
    check(not hits,'Super+P already in use. Nothing changed.')
    cfg,n=re.subn(r'(?m)^static\s+const\s+Key\s+keys\[\]\s*=\s*\{',lambda m:m[0]+'\n'+key,cfg)
    check(n==1,'Unknown config.h format')
    return cfg
def note(msg):
    print(msg,flush=True)
    if shutil.which('notify-send'):
        try:sp.run(['notify-send','Emerald Displays',msg],timeout=2)
        except (OSError,sp.SubprocessError):pass
def xr(args):
    r=sp.run(['xrandr',*args],env=dict(os.environ,LC_ALL='C'),capture_output=True,text=True,timeout=5)
    check(r.returncode==0,r.stderr.strip()[:350] or 'XRandR failed')
    return r.stdout
def parse(text):
    devices={}
    item=None
    for line in text.splitlines():
        if not line:continue
        if not line[0].isspace():
            item=None
            m=re.match(r'([\w.-]+) connected\b(.*)',line)
            if not m:continue
            name,info=m.groups()
            info=info.split('(')[0].strip()
            geo=re.search(r'(\d+)x(\d+)\+(-?\d+)\+(-?\d+)',info)
            item=devices[name]=dict(primary='primary' in info.split(),active=bool(geo),pos=None,current=None,preferred=None,modes={})
            if geo:
                check(not info[geo.end():].strip() or info[geo.end():].strip()=='normal','Rotated/reflected displays require manual setup')
                item['pos']=tuple(map(int,geo.groups()[2:]))
                item['size']=tuple(map(int,geo.groups()[:2]))
            continue
        if item is None:continue
        m=re.match(r'\s+(\d+x\d+)\s+(.+)',line)
        if not m:continue
        for bit in m[2].split():
            rate=bit.rstrip('*+')
            if not re.fullmatch(r'\d+(?:\.\d+)?',rate) or float(rate)<=0:continue
            modes=item['modes'].setdefault(m[1],[])
            if rate not in modes:modes.append(rate)
            if '*' in bit:item['current']=(m[1],rate)
            if '+' in bit and not item['preferred']:item['preferred']=(m[1],rate)
    check(devices and any(d['active'] for d in devices.values()),'No active X11 display detected')
    for name,d in devices.items():
        if d['active']:
            check(d['current'] and size(d['current'][0])==d['size'],'Unsupported current mode on '+name)
    return devices
def size(m):return tuple(map(int,m.split('x')))
def snapshot(dev):
    return {k: (*d['current'],*d['pos']) for k,d in dev.items() if d['active']}
def primary(dev):return next((k for k,d in dev.items() if d['primary']),None)
def cmd(dev,plan,main):
    check(plan and (main is None or main in plan),'Invalid primary or empty layout')
    args=[] if main else ['--noprimary']
    for k,d in dev.items():
        if k not in plan:
            args+=['--output',k,'--off']
            continue
        mode,rate,x,y=plan[k]
        check(rate in d['modes'].get(mode,[]),'Unsupported mode on '+k)
        args+=['--output',k,'--mode',mode,'--rate',rate,'--pos',f'{x}x{y}']
        if k==main:args+=['--primary']
    return args
def best(d,mode=None):
    if mode is None:
        opt=d['preferred'] or d['current']
        if opt:return opt
        mode=next(iter(d['modes']),None)
    check(mode in d['modes'],'Display did not report a usable resolution')
    for opt in [d['current'],d['preferred']]:
        if opt and opt[0]==mode:return opt
    return mode,d['modes'][mode][0]
def pair(dev,a,b,layout):
    if layout=='Mirror':
        common=set(dev[a]['modes']) & set(dev[b]['modes'])
        check(common,'No common resolution for mirroring')
        mode=max(common,key=lambda m:size(m)[0]*size(m)[1])
        return {k:(*best(dev[k],mode),0,0) for k in (a,b)}
    ma=dev[a]['current'] or best(dev[a])
    mb=dev[b]['current'] or best(dev[b])
    wa,ha=size(ma[0]);wb,hb=size(mb[0])
    return {a:(*ma,wb if layout=='Left' else 0,hb if layout=='Above' else 0),
            b:(*mb,wa if layout=='Right' else 0,ha if layout=='Below' else 0)}
def resize(dev,k,mode,rate):
    old=snapshot(dev)
    _,_,x,y=old[k]
    w,h=size(mode);ow,oh=dev[k]['size']
    for other,(m,r,u,v) in list(old.items()):
        if k==other:continue
        if (x,y)==(u,v) and m!=mode:
            old[other]=(*best(dev[other],mode),u,v)
        else:old[other]=(m,r,u+(w-ow if u>=x+ow else 0),v+(h-oh if v>=y+oh else 0))
    old[k]=(mode,rate,x,y)
    return old
def menu(title,items,timeout=None):
    style='window { width: 610px; location: center; anchor: center; } listview { columns: 1; lines: 9; fixed-height: false; } entry { placeholder: "Search…"; }'
    try:
        p=sp.run(['rofi','-dmenu','-i','-no-custom','-no-auto-select','-no-markup-rows','-format','i','-theme',THEME,'-theme-str',style,'-p',title],input='\n'.join('  '+label for label,value in items)+'\n',text=True,stdout=sp.PIPE,timeout=timeout)
    except sp.TimeoutExpired:return None
    if p.returncode==1:return None
    check(p.returncode==0 and p.stdout.strip().isdigit(),'Rofi failed')
    return items[int(p.stdout)][1]
def fresh():return parse(xr(['--query']))
def rollback(args):
    try:xr(args);note('Previous display layout restored.')
    except (RuntimeError,OSError,sp.SubprocessError):
        try:
            names=re.findall(r'(?m)^([\w.-]+) connected\b',xr(['--query']))
            k=next((n for n in names if internal(n)),next(iter(names),None))
            check(k,'No display connected')
            xr(['--output',k,'--auto','--primary'])
            note('Could not restore exact layout. Enabled '+k)
        except Exception as e:note('Restore failed: '+str(e))
def guard(fd,old):
    signal.signal(signal.SIGHUP,signal.SIG_IGN)
    if select.select([fd],[],[],22)[0] and os.read(fd,1)==b'Y':return
    rollback(old)
def apply(dev,plan,main,preview):
    args=cmd(dev,plan,main)
    old=cmd(dev,snapshot(dev),primary(dev))
    check(fresh()==dev,'Displays changed. Reopen the menu.')
    if preview:
        print('Preview only: xrandr',' '.join(args))
        menu('Preview only',[(f'{k}   {v[0]}   {v[1]} Hz   +{v[2]} +{v[3]}',None) for k,v in plan.items()]+[('Close without applying',None)])
        return
    if old==args:note('Already using this layout.');return
    xr(['--dryrun',*args])
    rd,wr=os.pipe()
    try:
        watcher=sp.Popen([sys.executable,str(SELF),'--watch',str(rd),json.dumps(old)],pass_fds=(rd,),start_new_session=True)
    except BaseException:
        os.close(wr);raise
    finally:os.close(rd)
    try:
        xr(args)
        ok=menu('Keep changes?  15s',[('↶   Restore previous layout',False),('✓   Keep changes',True)],15)
        if ok and watcher.poll() is None:os.write(wr,b'Y')
    finally:
        os.close(wr)
        watcher.wait()
def internal(k):return k.lower().startswith(('edp','lvds','dsi'))
def panel(preview):
    while True:
        dev=fresh()
        active=snapshot(dev)
        main=primary(dev)
        items=[]
        for k,d in dev.items():
            text='   '.join(d['current'])+' Hz' if k in active else 'Off'
            label=('Laptop  ·  ' if internal(k) else '')+k
            items.append((('★  ' if k==main else '  ')+label+'    '+text,k))
        pick=menu('Displays' if not preview else 'Preview',items+[('↻  Refresh outputs','')])
        if pick is None:return
        if not pick:continue
        options=[]
        if pick in active:
            options+=[('Resolution & refresh rate','mode'),('Make primary','primary')]
        if len(dev)>1:
            options.append(('Use only '+pick,'only'))
            if len(dev)==2:
                other=next(k for k in dev if k!=pick)
                options+=[(pick+'   '+op.lower()+' of   '+other,op) for op in ['Right','Left']]+[(pick+'   '+op.lower()+'   '+other,op) for op in ['Above','Below']]+[('Mirror both displays','Mirror')]
        options.append(('Use preferred mode','preferred'))
        option=menu(pick,options+[('Back',None)])
        if not option:continue
        if option=='primary':plan=active;main=pick
        elif option=='only':plan={pick:(*best(dev[pick]),0,0)};main=pick
        elif option in ('mode','preferred'):
            if option=='mode':
                mode=menu('Resolution',[(('✓  ' if dev[pick]['current'][0]==m else '')+m,m) for m in dev[pick]['modes']])
                if not mode:continue
                rate=menu('Refresh',[(('✓  ' if dev[pick]['current']==(mode,r) else '')+r+' Hz',r) for r in dev[pick]['modes'][mode]])
                if not rate:continue
            else:mode,rate=best(dev[pick])
            if pick in active:plan=resize(dev,pick,mode,rate)
            else:
                plan=active.copy()
                plan[pick]=(mode,rate,max(v[2]+size(v[0])[0] for v in active.values()),0)
        else:
            plan=pair(dev,other,pick,option)
            if main not in plan:main=other
        apply(dev,plan,main,preview)
        return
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
def install():
    check(os.geteuid()!=0,"Run without sudo")
    if sys.argv[1:]==["--restore"]:
        return restore(Path((STATE/"displays-last").read_text().strip()))
    check(sys.argv[1:] in ([],["--check"]),"Use no options, --check or --restore")
    for f in FILES:
        check(not (ROOT/f).is_symlink(),"Symlink found: "+f)
    for f in ["dwm/config.h","dwm/dwm","dwm/dwm.c"]:
        check((ROOT/f).is_file(),"Missing "+f)
    for name in ("make",):
        check(shutil.which(name),"Missing command "+name)
    current={f:digest(ROOT/f) for f in FILES}
    with tempfile.TemporaryDirectory(prefix="emerald-check-") as tmp:
        stage=Path(tmp)
        shutil.copytree(ROOT/"dwm",stage/"dwm",ignore=shutil.ignore_patterns(".git","*.o","*.tar.gz"))
        (stage/"dwm/dwm").unlink()
        cfg=stage/"dwm/config.h"
        new_cfg=patch(cfg.read_text())
        cfg.write_text(new_cfg)
        (stage/"scripts").mkdir()
        dest=stage/"scripts/emerald-displays.py"
        shutil.copyfile(SELF,dest)
        dest.chmod(0o755)
        sp.run(["make","-C",stage/"dwm","dwm"],check=True)
        check(b'emerald-displays.py' in (stage/"dwm/dwm").read_bytes(),"Missing display manager command")
        check(cfg.read_text()==new_cfg,"Build changed config.h")
        print("Test build OK. Current dwm and config.h are untouched.")
        if sys.argv[1:]==["--check"]:return
        if all(current[f]==digest(stage/f) for f in FILES[:-1]):
            print("Already installed.");return
        if input("Install Emerald Displays on Super+P? [y/N] ").strip().lower() not in ("y","yes"):return
        check(all(digest(ROOT/f)==v for f,v in current.items()),"Files changed during build. Retry.")
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix="pre-displays-",dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if current[f]!=None:shutil.copy2(ROOT/f,backup/f)
        (backup/"manifest").write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print("Backup:",backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/"displays-last").write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
    print("Installed. Save your work, log out and back in to dwm.")
if __name__=="__main__":
    try:
        args=sys.argv[1:]
        if len(args)==3 and args[0]=='--watch':guard(int(args[1]),json.loads(args[2]))
        elif args==['--restore']:install()
        else:
            check(os.environ.get('XDG_SESSION_TYPE')=='x11' and os.getenv('XDG_CURRENT_DESKTOP')=='dwm','Open from dwm X11')
            check(THEME.is_file() and shutil.which('xrandr') and shutil.which('rofi'),'Missing Emerald theme, xrandr or rofi')
            if args==['--install']:
                sys.argv.pop()
                check(not (ROOT/FILES[1]).exists() or digest(ROOT/FILES[1])==digest(SELF),'Existing script left untouched')
                install()
            elif args==['--check']:install()
            elif args in ([],['--preview']):
                with (Path(os.environ['XDG_RUNTIME_DIR'])/'emerald-displays.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    panel(bool(args))
            else:sys.exit('Use --preview, --install, --check or --restore')
    except (OSError,RuntimeError,sp.SubprocessError,KeyError) as exc:
        note(str(exc));sys.exit(1)
