#!/usr/bin/env python3
"""Zanaty dwm / Emerald Wi-Fi. Run normally to preview, --install to bind Super+N."""
import os, re, sys, shutil, subprocess as sp, tempfile, time
from pathlib import Path
from html import escape

ROOT = Path.home() / "Projects/zanaty-dwm"
THEME = ROOT / "config/rofi/emerald.rasi"
SELF = Path(__file__).resolve()
ENV = dict(os.environ, LC_ALL="C.UTF-8", LANGUAGE="C")
def nm(*args):
    p = sp.run(["nmcli","-c","no","-t","-e","yes",*args], env=ENV,
               capture_output=True, encoding="utf8", errors="replace", timeout=35)
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or "NetworkManager failed")
    return p.stdout.rstrip("\n")

def notify(msg):
    print(msg, flush=True)
    if shutil.which("notify-send"):
        sp.run(["notify-send","-a","Emerald","Wi-Fi",escape(msg)])

def menu(prompt, rows):
    p = sp.run(["rofi","-dmenu","-i","-no-custom","-no-markup-rows","-format","i",
                "-p",prompt,"-theme",str(THEME),"-theme-str",
                "listview { columns: 1; lines: 9; fixed-height: false; }"],
               input="\n".join(rows)+"\n",stdout=sp.PIPE,encoding="utf8")
    if p.returncode == 1:
        raise SystemExit(0)
    if p.returncode or not p.stdout.strip().isdigit():
        raise RuntimeError("Rofi failed. Check emerald.rasi")
    return int(p.stdout)

def networks(raw):
    best = {}
    for line in raw.splitlines():
        parts = line.split(":",4)
        if len(parts)!=5: continue
        active,signal,freq,security,rest = parts
        # nmcli escapes colons in the BSSID. SSID is the last field.
        match = re.fullmatch(r'((?:[0-9a-f]{2}\\:){5}[0-9a-f]{2}):(.*)',rest,re.I)
        if not match or not signal.isdigit(): continue
        mac = match[1].replace("\\:",":")
        name = re.sub(r'\\([:\\])',r'\1',match[2])
        if not name or name=="--": continue
        name = "".join(c if c.isprintable() else "?" for c in name)
        mhz = int(freq.split()[0]) if freq.split() and freq.split()[0].isdigit() else 0
        band = "6GHz" if mhz>=5925 else "5GHz" if mhz>=4900 else "2.4GHz" if mhz else ""
        key = (name,security,band)
        item = (active=="*",int(signal),name,security,band,mac)
        best[key] = max(item,best.get(key,item))
    return sorted(best.values(),reverse=True)

def connect(dev,mac):
    # Credentials go directly to nmcli on the terminal, never through shell arguments.
    rc = sp.call(["nmcli","--ask","--wait","60","device","wifi","connect",mac,"ifname",dev])
    if rc:
        input("Connection failed. Press Enter to close.")
    else:
        notify("Connected")

def main():
    refresh = "auto"
    while True:
        if nm("radio","wifi")!="enabled":
            if menu("  Wi-Fi",["     Turn Wi-Fi on","     Close"])!=0: return
            nm("radio","wifi","on")
            time.sleep(1)
            refresh = "yes"
            continue
        devices = [x.split(":")[0] for x in nm("-f","DEVICE,TYPE","device","status").splitlines() if x.endswith(":wifi")]
        if not devices: raise RuntimeError("No Wi-Fi adapter found")
        dev = "wlp4s0" if "wlp4s0" in devices else devices[0]
        aps = networks(nm("-f","IN-USE,SIGNAL,FREQ,SECURITY,BSSID,SSID","device","wifi","list","ifname",dev,"--rescan",refresh))
        refresh = "auto"
        rows,actions = [],[]
        def add(label,action):
            rows.append(label)
            actions.append(action)
        for active,signal,name,security,band,mac in aps:
            icon = "" if active else "" if security not in ("","--") else ""
            add(f"  {icon}   {signal:3}%   {band:6}   {name}   {security}", "info" if active else mac)
        add("     Refresh networks","refresh")
        if any(x[0] for x in aps): add("     Disconnect","disconnect")
        add("     Turn Wi-Fi off","off")
        action = actions[menu("  Wi-Fi",rows)]
        if action=="refresh":
            refresh="yes"
        elif action=="info":
            data=nm("-f","IP4.ADDRESS,IP4.GATEWAY,IP4.DNS","device","show",dev)
            menu("  "+dev,["     Back"]+["  "+s for s in data.splitlines()])
        elif action in ("disconnect","off"):
            if menu("Wi-Fi",["     Cancel","     "+("Disconnect" if action=="disconnect" else "Turn Wi-Fi off")])==1:
                if action=="off": nm("radio","wifi","off")
                else: nm("device","disconnect",dev)
                notify("Wi-Fi off" if action=="off" else "Disconnected")
                return
        else:
            cmd=["alacritty","--title","Emerald Wi-Fi"]
            cfg=ROOT/"config/alacritty/alacritty.toml"
            if cfg.is_file(): cmd+=["--config-file",str(cfg)]
            sp.run(cmd+["-e",sys.executable,str(SELF),"--connect",dev,action],check=True)
            return

def install():
    folder=ROOT/"dwm"
    config=folder/"config.h"
    target=ROOT/"scripts"/SELF.name
    old=config.read_text()
    key='    { MODKEY, XK_n, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/emerald-network.py") },'
    marker="static const Key keys[] = {"
    if key not in old and re.search(r'\{\s*MODKEY\s*,\s*XK_n\s*,',old):
        raise RuntimeError("Super+N is already bound. No changes made.")
    if marker not in old or "#define MODKEY Mod4Mask" not in old:
        raise RuntimeError("Unexpected dwm config. No changes made.")
    if not (folder/"dwm").is_file(): raise RuntimeError("Missing dwm binary")
    state=Path.home()/".local/state/zanaty-dwm"
    state.mkdir(parents=True,exist_ok=True)
    backup=Path(tempfile.mkdtemp(prefix="before-network-",dir=state))
    paths=[config,folder/"dwm",target]
    for path in paths:
        if path.is_file(): shutil.copy2(path,backup/path.name)
    print("Backup:",backup)
    try:
        if target.resolve()!=SELF: shutil.copyfile(SELF,target)
        target.chmod(0o755)
        if key not in old: config.write_text(old.replace(marker,marker+"\n"+key,1))
        sp.run(["make","-W","config.h","dwm"],cwd=folder,check=True)
        if b"scripts/emerald-network.py" not in (folder/"dwm").read_bytes():
            raise RuntimeError("Shortcut missing from build")
    except BaseException:
        for path in paths:
            saved=backup/path.name
            if saved.exists(): shutil.copy2(saved,path)
            elif path==target: path.unlink(missing_ok=True)
        raise
    print("Installed Super+N. Log out of dwm and back in.")

if __name__=="__main__":
    try:
        for program in ["nmcli","rofi","alacritty"]:
            if not shutil.which(program): raise RuntimeError("Missing "+program)
        if not THEME.is_file(): raise RuntimeError("Missing "+str(THEME))
        if sys.argv[1:]==["--install"]: install()
        elif len(sys.argv)==4 and sys.argv[1]=="--connect": connect(*sys.argv[2:])
        elif len(sys.argv)==1: main()
        else: sys.exit("Usage: emerald-network.py [--install]")
    except (OSError,RuntimeError,sp.SubprocessError) as exc:
        notify(str(exc))
        sys.exit(1)
