#!/usr/bin/python3
"""Emerald / Dunst notification history for Zanaty dwm. Preview without arguments."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, html, textwrap
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/config.h","dwm/emeraldbar.h","scripts/emerald-bar.py","scripts/emerald-notifications.py","dwm/dwm"]
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def ctl(*args):
    p=sp.run(["dunstctl",*args],capture_output=True,timeout=4,encoding="utf8",errors="replace")
    check(p.returncode==0,p.stderr.strip() or "Dunst command failed: "+args[0])
    return p.stdout.strip()
def paused():
    state=ctl("is-paused").lower()
    check(state in ("true","false"),"Cannot read Dunst status")
    return state=="true"
def menu(title,rows,pos=0):
    style=('window { location: northeast; anchor: northeast; x-offset: -12px; y-offset: 40px; width: 580px; } '
           'listview { columns: 1; lines: '+str(min(len(rows),11))+'; fixed-height: false; } '
           'entry { placeholder: "Search notifications…"; }')
    p=sp.run(["rofi","-dmenu","-no-markup-rows","-no-custom","-no-auto-select","-i","-format","i",
              "-selected-row",str(pos),"-theme",THEME,"-theme-str",style,"-p",title],
             input="\n".join(rows)+"\n",stdout=sp.PIPE,encoding="utf8")
    if p.returncode==1:return None
    check(p.returncode==0 and p.stdout.strip().isdigit(),"Unable to open Rofi")
    n=int(p.stdout)
    check(n<len(rows),"Invalid row")
    return n
def clean(s):
    s=html.unescape(re.sub(r'</?(?:b|i|u|a|img|span|br)\b[^>]*>'," ",str(s),flags=re.I))
    return " ".join("".join(c if c.isprintable() else " " for c in s).split())
def unwrap(v):
    while isinstance(v,dict) and "data" in v:v=v["data"]
    return v
def history():
    data=unwrap(json.loads(ctl("history")))
    while isinstance(data,list) and len(data)==1 and isinstance(data[0],list):data=data[0]
    check(isinstance(data,list),"Unknown Dunst history format")
    out=[]
    for row in data:
        if not isinstance(row,dict):continue
        item={k:unwrap(v) for k,v in row.items()}
        nid=str(item.get("id",""))
        app=clean(item.get("appname") or item.get("app_name") or "Notification")
        title=clean(item.get("summary",""))
        body=clean(item.get("body",""))
        out.append((nid,app,title,body))
    return out
def confirm(question):
    return menu("Z  /  CONFIRM",["     Cancel","     "+question])==1
def detail(item):
    nid,app,title,body=item
    lines=["     Back"]
    if nid.isdecimal():lines+=["     Show again","     Delete this notification"]
    first=len(lines)
    for block in (app,title,body):
        lines+=["  "+s for s in textwrap.wrap(block,46)]
    pick=menu("  Details",lines)
    if not pick or pick>=first:return
    if pick==2 and not confirm("Delete this notification?"):return
    check(item in history(),"History changed. Open the center again.")
    ctl("history-pop" if pick==1 else "history-rm",nid)
def center():
    while True:
        items=history()
        quiet=paused()
        waiting=ctl("count","waiting")
        status="On" if quiet else "Off"
        rows=[f"  {'' if quiet else ''}   Do Not Disturb   ·   {status}     {waiting} queued",
              "     Refresh"]
        if items:rows.append("     Clear history")
        start=len(rows)
        for nid,app,title,body in items:
            rows.append("     "+app[:20]+"   ·   "+(title or body or "Notification")[:120]+("   —   "+body[:100] if title and body else ""))
        if not items:rows.append("     No closed notifications yet")
        pick=menu("  History  "+str(len(items)),rows,start if items else 1)
        if pick is None:return
        if pick==0:ctl("set-paused","toggle")
        elif pick==1:continue
        elif not items:return
        elif pick==2:
            if confirm("Clear all saved notifications?"):
                check(history()==items,"History changed. Please try again.")
                ctl("history-clear")
        else:detail(items[pick-start])

BELL='''
def emerald_bell():
    pause=run("dunstctl","is-paused").lower()
    if pause not in ("true","false"):return "8 ?"
    quiet=pause=="true"
    v=run("dunstctl","count","waiting" if quiet else "history")
    n=int(v) if v.isdecimal() else 0
    return ("5" if quiet else ("0" if n else "8"))+(" "+str(n) if 0<n<100 else " 99+" if n else "")
'''
def replace(text,old,new,n=1):
    check(text.count(old)==n,"Unexpected Emerald version near "+old+"; no changes applied")
    return text.replace(old,new)
def patch(cfg,hdr,bar):
    key='    { MODKEY|ShiftMask, XK_n, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-notifications.py") },'
    if key in cfg:
        check('"bell","clock"' in hdr and 'def emerald_bell()' in bar,"Incomplete installation")
        return cfg,hdr,bar
    check(not re.search(r'\{\s*(?:(?:MODKEY|Mod4Mask)\s*\|\s*ShiftMask|ShiftMask\s*\|\s*(?:MODKEY|Mod4Mask))\s*,\s*XK_n\s*,',cfg),"Super+Shift+N is in use")
    check(re.search(r'(?m)^#define\s+MODKEY\s+Mod4Mask\b',cfg),"Expected Super as MODKEY")
    marker="static const Key keys[] = {"
    cfg=replace(cfg,marker,marker+"\n"+key)
    hdr=replace(hdr,'[11]','[12]',3)
    for a,b in [('n < 11','n < 12'),('n != 11','n != 12'),('i=10; i>=0','i=11; i>=0'),('i<11;','i<12;'),('"keys","clock"','"keys","bell","clock"')]:
        hdr=replace(hdr,a,b)
    bar=replace(bar,"def status():",BELL+"\ndef status():")
    bar=replace(bar,'        text="ZB1|"','        if tick%2==0: bell=emerald_bell()\n        blocks.insert(9,bell)\n        text="ZB1|"')
    bar=replace(bar,"def action(key,n):",'''def action(key,n):
    if key=="bell":
        if n==1:launch(sys.executable,D/"emerald-notifications.py")
        if n==3:launch("dunstctl","set-paused","toggle")
        return''')
    return cfg,hdr,bar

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
        return restore(Path((STATE/"notifications-last").read_text().strip()))
    check(sys.argv[1:] in ([],["--check"]),"Use no options, --check or --restore")
    for f in FILES:
        check(not (ROOT/f).is_symlink(),"Symlink found: "+f)
    for f in FILES[:3]+["dwm/dwm","dwm/dwm.c"]:
        check((ROOT/f).is_file(),"Missing "+f)
    for name in ("make",):
        check(shutil.which(name),"Missing command "+name)
    current={f:digest(ROOT/f) for f in FILES}
    with tempfile.TemporaryDirectory(prefix="emerald-check-") as tmp:
        stage=Path(tmp)
        shutil.copytree(ROOT/"dwm",stage/"dwm",ignore=shutil.ignore_patterns(".git","*.o","*.tar.gz"))
        (stage/"dwm/dwm").unlink()
        cfg=stage/"dwm/config.h"
        (stage/"scripts").mkdir()
        files=[stage/f for f in FILES[:3]]
        texts=patch(*( (ROOT/f).read_text() for f in FILES[:3]))
        for file,text in zip(files,texts):file.write_text(text)
        new_cfg=texts[0]
        compile(texts[2],"emerald-bar.py","exec")
        files[2].chmod(0o755)
        dest=stage/"scripts/emerald-notifications.py"
        shutil.copyfile(SELF,dest)
        dest.chmod(0o755)
        sp.run(["make","-C",stage/"dwm","dwm"],check=True)
        check(all(b in (stage/"dwm/dwm").read_bytes() for b in (b"emerald-notifications.py",b"bell")),"Missing bell in build")
        check(cfg.read_text()==new_cfg,"Build changed config.h")
        print("Test build OK. Current dwm and config.h are untouched.")
        if sys.argv[1:]==["--check"]:return
        if all(current[f]==digest(stage/f) for f in FILES[:-1]):
            print("Already installed.");return
        if input("Install Emerald notifications on Super+Shift+N? [y/N] ").strip().lower() not in ("y","yes"):return
        check(all(digest(ROOT/f)==v for f,v in current.items()),"Files changed during build. Retry.")
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix="pre-notifications-",dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if current[f]!=None:shutil.copy2(ROOT/f,backup/f)
        (backup/"manifest").write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print("Backup:",backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/"notifications-last").write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
    print("Installed. Save your work, log out and back in to dwm.")
if __name__=="__main__":
    try:
        if sys.argv[1:]==["--restore"]:install()
        else:
            for cmd in ("rofi","dunstctl"):
                check(shutil.which(cmd),"Missing "+cmd)
            check(THEME.is_file(),"Missing Emerald theme")
            if sys.argv[1:]==["--install"]:
                history()
                paused()
                sys.argv.pop()
                install()
            elif len(sys.argv)==1:center()
            else:sys.exit("Use no arguments, --install or --restore")
    except (OSError,ValueError,RuntimeError,sp.SubprocessError) as e:
        print(e,file=sys.stderr)
        if shutil.which("rofi"):sp.run(["rofi","-e",html.escape(str(e)),"-theme",THEME])
        sys.exit(1)
