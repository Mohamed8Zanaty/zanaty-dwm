#!/usr/bin/python3
"""Emerald Quick Settings for the Zanaty dwm session."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, runpy
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/config.h","scripts/emerald-quick.py","dwm/dwm"]
D=ROOT/"scripts"
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def patch(cfg):
    key='    { MODKEY, XK_a, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-quick.py") },'
    if key in cfg:return cfg
    check(not re.search(r'\{\s*(?:MODKEY|Mod4Mask)\s*,\s*XK_a\s*,',cfg),"Super+A already assigned. No changes made.")
    check(re.search(r'(?m)^#define\s+MODKEY\s+Mod4Mask\b',cfg),"Expected Super as MODKEY")
    marker='static const Key keys[] = {'
    check(cfg.count(marker)==1,"Unknown keys table")
    return cfg.replace(marker,marker+'\n'+key,1)

def panel(title,rows,selected=0):
    style=('window { location: northeast; anchor: northeast; x-offset: -12px; y-offset: 40px; width: 495px; } '
           'listview { columns: 1; lines: '+str(len(rows))+'; fixed-height: false; } '
           'entry { placeholder: "Search…"; } element-text { vertical-align: 0.5; }')
    p=sp.run(["rofi","-dmenu","-i","-no-custom","-no-auto-select","-no-markup-rows",
              "-format","i","-selected-row",str(selected),"-p",title,"-theme",THEME,
              "-theme-str",style],input="\n".join(rows)+"\n",text=True,stdout=sp.PIPE)
    if p.returncode==1:return None
    check(p.returncode==0 and p.stdout.strip().isdigit(),"Could not open Rofi")
    return int(p.stdout)

def audio(bar,source=False):
    s=bar["run"]("wpctl","get-volume","@DEFAULT_AUDIO_SOURCE@" if source else "@DEFAULT_AUDIO_SINK@")
    if "MUTED" in s:return "Muted"
    m=re.search(r"Volume:\s*([0-9.]+)",s)
    if not m:return "Unavailable"
    return "On" if source else round(100*float(m[1]))

def meter(n):
    if not isinstance(n,int):return n
    if n<0:return "Unavailable"
    k=min(10,round(n/10))
    return "━"*k+"·"*(10-k)+f"  {n}%"

def main():
    bar=runpy.run_path(str(D/"emerald-bar.py"))
    pos=0
    while True:
        ssid=bar["wifi"]()
        if not ssid:
            radio=bar["run"]("nmcli","radio","wifi")
            ssid={"enabled":"Disconnected","disabled":"Off"}.get(radio,"Unavailable")
        bt=bar["bluetooth"]()
        b,state=bar["supply"]()
        vol=audio(bar)
        items=[
          ("wifi","","Wi-Fi",ssid),
          ("bt","","Bluetooth","Connected" if "•" in bt else "On" if bt.startswith("4") else "Off / unavailable"),
          ("volume","","Volume",meter(vol)),
          ("light","","Brightness",meter(bar["light"]())),
          ("mic","","Microphone",audio(bar,True)),
          ("keys","","Keyboard",bar["keyboard"]()+"  ⇄"),
          ("battery","","Battery",f"{b}%  ·  {state}" if b>=0 else state),
          ("lock","","Lock screen","Super + Shift + L"),
          ("power","","Power menu","Super + X")]
        rows=[f"  {icon}   {label:<15} {value}" for _,icon,label,value in items]
        pos=panel("Z  /  QUICK",rows,pos)
        if pos is None:return
        action=items[pos][0]
        if action in ("lock","power"):
            sp.run(["bash",D/"power.sh",action if action=="lock" else "menu"],check=True)
            return
        if action=="mic":
            sp.run(["bash",D/"media.sh","mic"],check=True)
        elif action=="keys":
            bar["keyboard"](True)
        elif action=="battery":
            bar["action"]("battery",1)
            return
        elif action in ("volume","light"):
            isvol=action=="volume"
            steps=[10,20,30,40,50,60,70,80,90,100]
            options=["     Back"]+(["     Mute / Unmute"] if isvol else [])
            target=panel("  Volume" if isvol else "  Brightness",
                         options+["      "+meter(n) for n in steps])
            if not target:continue
            if target<len(options):
                sp.run(["bash",D/"media.sh","mute"],check=True)
            else:
                val=str(steps[target-len(options)])+"%"
                if isvol:
                    sp.run(["wpctl","set-volume","@DEFAULT_AUDIO_SINK@",val],check=True)
                    if vol=="Muted":sp.run(["wpctl","set-mute","@DEFAULT_AUDIO_SINK@","0"],check=True)
                else:sp.run(["brightnessctl","-d","intel_backlight","set",val],check=True)
        else:
            path=D/("emerald-network.py" if action=="wifi" else "emerald-bluetooth.py")
            sp.run(["/usr/bin/python3",path],check=True)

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
        return restore(Path((STATE/"quick-last").read_text().strip()))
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
        dest=stage/"scripts/emerald-quick.py"
        shutil.copyfile(SELF,dest)
        dest.chmod(0o755)
        sp.run(["make","-C",stage/"dwm","dwm"],check=True)
        check(b'emerald-quick.py' in (stage/"dwm/dwm").read_bytes(),"Missing quick settings command")
        check(cfg.read_text()==new_cfg,"Build changed config.h")
        print("Test build OK. Current dwm and config.h are untouched.")
        if sys.argv[1:]==["--check"]:return
        if all(current[f]==digest(stage/f) for f in FILES[:-1]):
            print("Already installed.");return
        if input("Install Emerald Quick Settings on Super+A? [y/N] ").strip().lower() not in ("y","yes"):return
        check(all(digest(ROOT/f)==v for f,v in current.items()),"Files changed during build. Retry.")
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix="pre-quick-",dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if current[f]!=None:shutil.copy2(ROOT/f,backup/f)
        (backup/"manifest").write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print("Backup:",backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/"quick-last").write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
    print("Installed. Save your work, log out and back in to dwm.")
if __name__=="__main__":
    try:
        if sys.argv[1:]==["--restore"]: install()
        else:
            for f in [THEME,D/"media.sh",D/"power.sh",D/"emerald-bar.py",D/"emerald-network.py",D/"emerald-bluetooth.py"]:
                check(f.is_file(),"Missing "+str(f))
            if sys.argv[1:]==["--install"]:
                sys.argv.pop()
                install()
            elif len(sys.argv)==1: main()
            else: sys.exit("Run with no arguments, --install or --restore")
    except (OSError,RuntimeError,sp.CalledProcessError) as e:
        print(e,file=sys.stderr)
        if shutil.which("notify-send"):sp.run(["notify-send","Emerald Quick Settings",str(e)])
        sys.exit(1)
