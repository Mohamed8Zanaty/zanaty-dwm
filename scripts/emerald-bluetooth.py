#!/usr/bin/python3
"""Zanaty dwm / Emerald Bluetooth. Run normally to preview, --install to bind Super+Shift+B."""
import re, sys, shutil, subprocess as sp, tempfile, time
from pathlib import Path
from html import escape

ROOT = Path.home() / "Projects/zanaty-dwm"
THEME = ROOT / "config/rofi/emerald.rasi"
SELF = Path(__file__).resolve()
def notify(msg):
    print(msg, flush=True)
    if shutil.which("notify-send"):
        sp.run(["notify-send","-a","Emerald","Bluetooth",escape(msg)])

def menu(prompt, rows):
    p = sp.run(["rofi","-dmenu","-i","-no-custom","-no-markup-rows","-format","i",
                "-p",prompt,"-theme",str(THEME),"-theme-str",
                "listview { columns: 1; lines: 9; fixed-height: false; }"],
               input="\n".join(rows)+"\n",stdout=sp.PIPE,encoding="utf8")
    if p.returncode == 1:
        return None
    if p.returncode or not p.stdout.strip().isdigit():
        raise RuntimeError("Rofi failed. Check emerald.rasi")
    return int(p.stdout)

from gi.repository import Gio, GLib
V = GLib.Variant
BLUE = "org.bluez"
DEV = BLUE+".Device1"
AD = BLUE+".Adapter1"
MGR = BLUE+".AgentManager1"
AGENT = "/org/zanaty/EmeraldAgent"
PROPS = "org.freedesktop.DBus.Properties"
def call(path, iface, method, args=None):
    return bus.call_sync(BLUE,path,iface,method,args,None,Gio.DBusCallFlags.NONE,35000,None).unpack()

def objects():
    return call("/","org.freedesktop.DBus.ObjectManager","GetManagedObjects")[0]

def setprop(path,iface,name,value):
    call(path,PROPS,"Set",V("(ssv)",(iface,name,V("b",value))))

def clean(name):
    return "".join(c if c.isprintable() else " " for c in name)[:44]

def confirm(label):
    return menu("  Confirm",["     Cancel","     "+label]) == 1

def pin(number):
    p=sp.run(["rofi","-dmenu","-password","-p","Passkey" if number else "PIN",
              "-theme",str(THEME)],input="",stdout=sp.PIPE,text=True)
    code=p.stdout.rstrip("\n")
    if p.returncode or not 1<=len(code)<=16: return None
    if number:
        if not re.fullmatch("[0-9]{1,6}",code): return None
        return V("(u)",(int(code),))
    return V("(s)",(code,))

def agent_xml():
    methods={"Release":"","Cancel":"","RequestConfirmation":"ou","RequestAuthorization":"o",
             "RequestPinCode":"o","RequestPasskey":"o","DisplayPasskey":"ouq",
             "DisplayPinCode":"os","AuthorizeService":"os"}
    out={"RequestPinCode":"s","RequestPasskey":"u"}
    xml='<node><interface name="org.bluez.Agent1">'
    for name,params in methods.items():
        xml+='<method name="'+name+'">'
        xml+=''.join('<arg type="'+t+'" direction="in"/>' for t in params)
        if name in out: xml+='<arg type="'+out[name]+'" direction="out"/>'
        xml+='</method>'
    return Gio.DBusNodeInfo.new_for_xml(xml+'</interface></node>')

def pair(path,addr):
    owner=bus.call_sync("org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus",
                        "GetNameOwner",V("(s)",(BLUE,)),None,Gio.DBusCallFlags.NONE,5000,None).unpack()[0]
    def handle(conn,sender,obj,iface,method,params,inv):
        data=params.unpack()
        answer=None
        try:
            if sender!=owner or (data and data[0]!=path):
                raise ValueError("Invalid request")
            if method in ("Cancel","Release"):
                answer=V("()",())
            elif method in ("RequestPinCode","RequestPasskey"):
                answer=pin(method=="RequestPasskey")
            elif method.startswith("Display"):
                code=str(data[1]).zfill(6) if method=="DisplayPasskey" else data[1]
                notify("Enter on the other device: "+code)
                answer=V("()",())
            elif method=="RequestConfirmation":
                if confirm(f"Codes match   {data[1]:06d}   ·   {addr}"): answer=V("()",())
            elif method in ("RequestAuthorization","AuthorizeService"):
                if confirm("Allow "+addr+("  "+data[1] if len(data)>1 else "")): answer=V("()",())
        except Exception as e:
            print(e,file=sys.stderr)
        if answer is None: inv.return_dbus_error("org.bluez.Error.Rejected","Cancelled")
        else: inv.return_value(answer)

    node=agent_xml()
    rid=bus.register_object(AGENT,node.interfaces[0],handle,None,None)
    loop=GLib.MainLoop()
    errors=[]
    def done(conn,res,*unused):
        try: conn.call_finish(res)
        except GLib.Error as e: errors.append(e)
        finally: loop.quit()
    try:
        call("/org/bluez",MGR,"RegisterAgent",V("(os)",(AGENT,"KeyboardDisplay")))
        try:
            notify("Pairing with "+addr)
            bus.call(BLUE,path,DEV,"Pair",None,None,Gio.DBusCallFlags.NONE,90000,None,done,None)
            loop.run()
            if errors: raise errors[0]
        finally:
            call("/org/bluez",MGR,"UnregisterAgent",V("(o)",(AGENT,)))
    finally:
        bus.unregister_object(rid)

def devices(data,adapter,nearby):
    result=[]
    for path,props in data.items():
        d=props.get(DEV,{})
        if d.get("Adapter")!=adapter: continue
        connected=d.get("Connected",False)
        paired=d.get("Paired",False)
        if not (nearby or connected or paired or d.get("Trusted")): continue
        name=clean(d.get("Alias") or d.get("Name") or d["Address"])
        icon={"audio-headset":"","audio-headphones":"","audio-card":"",
              "input-keyboard":"","input-mouse":"","phone":""}.get(d.get("Icon"),"")
        state="Connected" if connected else "Paired" if paired else "Available"
        battery=props.get(BLUE+".Battery1",{}).get("Percentage")
        charge=f"  ·  {battery}%" if battery is not None else ""
        label=f"  {icon}   {name}   ·   {state}{charge}   {d['Address'][-5:]}"
        result.append((not connected,not paired,name.casefold(),path,label))
    return [(x[3],x[4]) for x in sorted(result)]

def manage(adapter,path):
    d=objects().get(path,{}).get(DEV)
    if not d: raise RuntimeError("Device unavailable. Scan again.")
    addr=d["Address"]
    name=clean(d.get("Alias") or addr)
    opts=[]
    if d.get("Connected"): opts.append(("Disconnect","Disconnect"))
    if not d.get("Paired"): opts.append(("Pair & connect","Pair"))
    elif not d.get("Connected"): opts.append(("Connect","Connect"))
    if d.get("Paired") or d.get("Trusted"):
        opts.append(("Remove trust" if d.get("Trusted") else "Trust device","Trust"))
        opts.append(("Forget device","Forget"))
    labels=["     Back"]+["     "+s+"   ·   "+name+"   "+addr for s,_ in opts]
    n=menu("  Device",labels)
    if not n: return
    action=opts[n-1][1]
    if action=="Forget":
        if confirm("Forget "+name+"  "+addr):
            call(adapter,AD,"RemoveDevice",V("(o)",(path,)))
            notify("Removed "+name)
    elif action=="Trust":
        if confirm(opts[n-1][0]+"  "+addr):
            setprop(path,DEV,"Trusted",not d.get("Trusted",False))
    elif action=="Disconnect":
        call(path,DEV,action)
        notify("Disconnected "+name)
    else:
        if action=="Pair":
            pair(path,addr)
            time.sleep(.5)
        if not objects().get(path,{}).get(DEV,{}).get("Connected"):
            call(path,DEV,"Connect")
        notify("Connected "+name)

def main():
    global bus
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    scanning=False
    data=objects()
    adapters=[p for p in data if AD in data[p]]
    if not adapters: raise RuntimeError("No Bluetooth adapter found. Check rfkill.")
    adapter=next((p for p in adapters if data[p][AD]["Powered"]),adapters[0])
    def stop():
        nonlocal scanning
        if scanning:
            scanning=False
            call(adapter,AD,"StopDiscovery")
    try:
        while True:
            data=objects()
            if adapter not in data: raise RuntimeError("Adapter unavailable")
            if not data[adapter][AD]["Powered"]:
                if menu("  Bluetooth",["     Turn Bluetooth on","     Close"])!=0: return
                setprop(adapter,AD,"Powered",True)
                time.sleep(.5)
                continue
            rows=devices(data,adapter,scanning)
            labels=[s for _,s in rows]+["     Scan for devices" if not scanning else "     Refresh nearby devices"]
            if scanning: labels.append("     Stop scan")
            labels.append("     Turn Bluetooth off")
            n=menu("  Bluetooth",labels)
            if n is None: return
            if n<len(rows):
                try: manage(adapter,rows[n][0])
                except GLib.Error as e: notify(e.message)
                stop()
            elif n==len(rows):
                if not scanning:
                    call(adapter,AD,"StartDiscovery")
                    scanning=True
                    notify("Scanning… Results in 6 seconds")
                    time.sleep(6)
            elif n==len(labels)-1:
                if confirm("Turn Bluetooth off"):
                    stop()
                    setprop(adapter,AD,"Powered",False)
                    return
            else: stop()
    finally: stop()

def install():
    folder=ROOT/"dwm"
    config=folder/"config.h"
    target=ROOT/"scripts"/SELF.name
    old=config.read_text()
    key='    { MODKEY|ShiftMask, XK_b, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/emerald-bluetooth.py") },'
    marker="static const Key keys[] = {"
    if key not in old and re.search(r'\{\s*(?:MODKEY\s*\|\s*ShiftMask|ShiftMask\s*\|\s*MODKEY)\s*,\s*XK_b\s*,',old):
        raise RuntimeError("Super+Shift+B is already bound. No changes made.")
    if marker not in old or "#define MODKEY Mod4Mask" not in old:
        raise RuntimeError("Unexpected dwm config. No changes made.")
    if not (folder/"dwm").is_file(): raise RuntimeError("Missing dwm binary")
    state=Path.home()/".local/state/zanaty-dwm"
    state.mkdir(parents=True,exist_ok=True)
    backup=Path(tempfile.mkdtemp(prefix="before-bluetooth-",dir=state))
    paths=[config,folder/"dwm",target]
    for path in paths:
        if path.is_file(): shutil.copy2(path,backup/path.name)
    print("Backup:",backup)
    try:
        if target.resolve()!=SELF: shutil.copyfile(SELF,target)
        target.chmod(0o755)
        if key not in old: config.write_text(old.replace(marker,marker+"\n"+key,1))
        sp.run(["make","-W","config.h","dwm"],cwd=folder,check=True)
        if b"scripts/emerald-bluetooth.py" not in (folder/"dwm").read_bytes():
            raise RuntimeError("Shortcut missing from build")
    except BaseException:
        for path in paths:
            saved=backup/path.name
            if saved.exists(): shutil.copy2(saved,path)
            elif path==target: path.unlink(missing_ok=True)
        raise
    print("Installed Super+Shift+B. Log out of dwm and back in.")

if __name__=="__main__":
    try:
        for program in ["rofi"]:
            if not shutil.which(program): raise RuntimeError("Missing "+program)
        if not THEME.is_file(): raise RuntimeError("Missing "+str(THEME))
        if sys.argv[1:]==["--install"]: install()
        elif len(sys.argv)==1: main()
        else: sys.exit("Usage: emerald-bluetooth.py [--install]")
    except (GLib.Error,OSError,RuntimeError,sp.SubprocessError) as exc:
        notify(str(exc))
        sys.exit(1)
