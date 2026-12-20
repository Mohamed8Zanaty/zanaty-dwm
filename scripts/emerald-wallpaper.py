#!/usr/bin/python3
"""Emerald Wallpaper Manager for the Zanaty dwm session."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, runpy
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/config.h","scripts/emerald-wallpaper.py","scripts/start-dwm.sh","dwm/dwm"]
D=ROOT/"scripts"
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
import random
WALL=ROOT/'wallpapers'
LAST=STATE/'wallpaper-name'
KEY='    { MODKEY|ShiftMask, XK_w, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-wallpaper.py") },'
def patch(cfg):
    if KEY in cfg:return cfg
    check(re.search(r'(?m)^#define\s+MODKEY\s+Mod4Mask\b',cfg),'Expected Super modifier')
    for mask in re.findall(r'\{\s*([\w| \t()]+),\s*XK_w\s*,',cfg):
        opts=set(re.findall(r'\w+',mask.replace('Mod4Mask','MODKEY')))
        check(opts!={'MODKEY','ShiftMask'},'Super+Shift+W already assigned')
    cfg,n=re.subn(r'(?m)^static\s+const\s+Key\s+keys\[\]\s*=\s*\{',lambda m:m[0]+'\n'+KEY,cfg)
    check(n==1,'Unexpected keys table')
    return cfg
def startup(s):
    command='"$ROOT/scripts/emerald-wallpaper.py" --apply'
    if command in s:return s
    old='feh --no-fehbg --bg-fill "$WALL"'
    check(s.count(old)==1,'Unexpected wallpaper setup in scripts/start-dwm.sh. No changes.')
    return s.replace(old,command+' || '+old)
def files():
    return sorted((x for x in WALL.iterdir() if x.is_file() and x.suffix.lower() in {'.jpg','.jpeg','.webp','.png'} and x.name.isprintable()),key=lambda x:x.name.casefold())
def current():
    try:return LAST.read_text()
    except FileNotFoundError:return ''
def apply(path,save=True):
    sp.run(['feh','--no-fehbg','--bg-fill',path],check=True,timeout=15)
    if save:
        STATE.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',dir=STATE,delete=False) as f:f.write(path.name)
        os.replace(f.name,LAST)
def menu():
    pics=files()
    last=current()
    def row(label,icon):return label+'\0icon\x1f'+str(icon)
    lines=[row(('✓  ' if p.name==last else '')+p.name,p) for p in pics]
    if len(pics)>1:lines.append(row('Random wallpaper','media-playlist-shuffle'))
    lines.append(row('Open wallpapers folder','folder-pictures'))
    style='''window { location: center; anchor: center; width: 740px; }
    listview { columns: 2; lines: 3; fixed-height: false; spacing: 8px; }
    element { children: [element-icon,element-text]; orientation: vertical; padding: 8px; spacing: 4px; }
    element-icon { size: 112px; horizontal-align: 0.5; }
    element-text { horizontal-align: 0.5; vertical-align: 0.5; }
    entry { placeholder: "Find a wallpaper…"; }'''
    opt=sp.run(['rofi','-dmenu','-show-icons','-i','-no-custom','-no-markup-rows','-no-auto-select','-format','i','-p','  WALLS','-theme',THEME,'-theme-str',style],input='\n'.join(lines)+'\n',text=True,capture_output=True)
    if opt.returncode==1:return
    check(opt.returncode==0 and opt.stdout.strip().isdigit(),opt.stderr or 'Rofi failed')
    i=int(opt.stdout)
    check(0<=i<len(lines),'Invalid selection')
    if i==len(lines)-1:
        sp.Popen(['dolphin',WALL],start_new_session=True)
        return
    path=pics[i] if i<len(pics) else random.choice([p for p in pics if p.name!=last])
    apply(path)
    print('Wallpaper:',path.name)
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
        return restore(Path((STATE/"wallpaper-last").read_text().strip()))
    check(sys.argv[1:] in ([],["--check"]),"Use no options, --check or --restore")
    for f in FILES:
        check(not (ROOT/f).is_symlink(),"Symlink found: "+f)
    for f in ["dwm/config.h","dwm/dwm","dwm/dwm.c","scripts/start-dwm.sh"]:
        check((ROOT/f).is_file(),"Missing "+f)
    for name in ("make",):
        check(shutil.which(name),"Missing command "+name)
    check(not (ROOT/FILES[1]).exists() or digest(ROOT/FILES[1])==digest(SELF),"Different wallpaper manager already exists")
    current={f:digest(ROOT/f) for f in FILES}
    with tempfile.TemporaryDirectory(prefix="emerald-check-") as tmp:
        stage=Path(tmp)
        shutil.copytree(ROOT/"dwm",stage/"dwm",ignore=shutil.ignore_patterns(".git","*.o","*.tar.gz"))
        (stage/"dwm/dwm").unlink()
        cfg=stage/"dwm/config.h"
        new_cfg=patch(cfg.read_text())
        cfg.write_text(new_cfg)
        (stage/"scripts").mkdir()
        start=stage/FILES[2]
        shutil.copy2(ROOT/FILES[2],start)
        start.write_text(startup(start.read_text()))
        sp.run(["sh","-n",start],check=True)
        dest=stage/"scripts/emerald-wallpaper.py"
        shutil.copyfile(SELF,dest)
        dest.chmod(0o755)
        sp.run(["make","-C",stage/"dwm","dwm"],check=True)
        check(b'emerald-wallpaper.py' in (stage/"dwm/dwm").read_bytes(),"Missing wallpaper settings command")
        check(cfg.read_text()==new_cfg,"Build changed config.h")
        print("Test build OK. Current dwm and config.h are untouched.")
        if sys.argv[1:]==["--check"]:return
        if all(current[f]==digest(stage/f) for f in FILES[:-1]):
            print("Already installed.");return
        if input("Install Emerald Wallpaper Manager on Super+Shift+W? [y/N] ").strip().lower() not in ("y","yes"):return
        check(all(digest(ROOT/f)==v for f,v in current.items()),"Files changed during build. Retry.")
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix="pre-wallpaper-",dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if current[f]!=None:shutil.copy2(ROOT/f,backup/f)
        (backup/"manifest").write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print("Backup:",backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/"wallpaper-last").write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
    print("Installed. Save your work, log out and back in to dwm.")
if __name__=='__main__':
    try:
        args=sys.argv[1:]
        check(os.geteuid()!=0,'Run without sudo')
        if args==['--restore']:install()
        else:
            check(WALL.is_dir() and THEME.is_file(),'Missing wallpapers directory or Emerald theme')
            check(shutil.which('feh') and shutil.which('rofi'),'Missing feh or rofi')
            if args==['--install']:
                sys.argv.pop()
                install()
            elif args==['--check']:install()
            else:
                check(os.getenv('XDG_CURRENT_DESKTOP','').lower()=='dwm' and os.getenv('XDG_SESSION_TYPE')=='x11','Run inside dwm X11')
                if args==['--apply']:
                    p=WALL/current()
                    if p not in files():sys.exit(1)
                    apply(p,False)
                elif not args:menu()
                else:sys.exit('Use --install, --check or --restore')
    except (RuntimeError,OSError,sp.SubprocessError) as exc:
        if not sys.argv[1:] and shutil.which('notify-send'):sp.run(['notify-send','Emerald Wallpaper',str(exc)[:160]])
        sys.exit(str(exc))
