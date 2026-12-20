#!/usr/bin/python3
"""Emerald Keybindings for the Zanaty dwm session."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, runpy
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["dwm/config.h","scripts/emerald-keys.py","dwm/dwm"]
D=ROOT/"scripts"
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
from collections import Counter
from html import escape
BIND='    { MODKEY, XK_F1, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-keys.py") },'
def clean(src):
    return re.sub(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*',lambda m:m[0] if m[0].startswith('"') else ' ',src,flags=re.S)
def entries(cfg):
    m=re.search(r'\bKey\s+keys\s*\[\s*\]\s*=\s*\{(.*?)^\s*\};',clean(cfg),re.M|re.S)
    check(m,'Cannot find dwm keys[]')
    body=m[1]
    pattern=r'\{\s*([^,{}]+),\s*((?:XF86)?XK_\w+)\s*,\s*(\w+)\s*,\s*((?:"(?:\\.|[^"\\])*"|\{[^{}]*\}|[^{}"])+)\}'
    for mod,key,func,arg in re.findall(pattern,body):
        yield chord(mod,key),func,arg.strip()
    for key,index in re.findall(r'TAGKEYS\(\s*(XK_\w+)\s*,\s*(\d+)\s*\)',body):
        for mask,fn in [('MODKEY','view'),('MODKEY|ShiftMask','tag'),('MODKEY|ControlMask','toggleview'),('MODKEY|ControlMask|ShiftMask','toggletag')]:
            yield chord(mask,key),fn,str(int(index)+1)
def chord(mod,key):
    labels={'MODKEY':'Super','Mod4Mask':'Super','ControlMask':'Ctrl','ShiftMask':'Shift','Mod1Mask':'Alt','ALTKEY':'Alt'}
    mods={labels.get(k,k) for k in re.findall(r'\w+',mod) if k!='0'}
    order=['Super','Ctrl','Alt','Shift']
    name=key.split('_',1)[1]
    name={'Return':'Enter','space':'Space','comma':',','period':'.','Print':'Print','AudioRaiseVolume':'Volume Up','AudioLowerVolume':'Volume Down','AudioMute':'Mute','AudioMicMute':'Mic Mute','MonBrightnessDown':'Brightness Down','MonBrightnessUp':'Brightness Up','AudioPlay':'Play/Pause','AudioNext':'Next Track','AudioPrev':'Previous Track'}.get(name,name.upper() if len(name)==1 else name)
    return '+'.join([k for k in order if k in mods]+sorted(mods-set(order))+[name])
def patch(cfg):
    check(re.search(r'(?m)^#define\s+MODKEY\s+Mod4Mask\b',clean(cfg)),'Expected Super modifier')
    keys=list(entries(cfg))
    f1=[a for k,f,a in keys if k=='Super+F1']
    if f1:check(len(f1)==1 and BIND in cfg,'Super+F1 is in use. No changes.')
    else:
        cfg,n=re.subn(r'(?m)^static\s+const\s+Key\s+keys\[\]\s*=\s*\{',lambda m:m[0]+'\n'+BIND,cfg)
        check(n==1,'Unexpected key table')
    clipboard=[a for k,f,a in keys if k=='Super+Shift+V' and f=='spawn']
    if len(clipboard)==2 and any('/scripts/clipboard.sh' in a for a in clipboard) and 'SHCMD("copyq menu")' in clipboard:
        check((ROOT/'scripts/clipboard.sh').is_file(),'Missing clipboard.sh')
        cfg,n=re.subn(r'(?m)^[ \t]*\{\s*MODKEY\s*\|\s*ShiftMask\s*,\s*XK_v\s*,\s*spawn\s*,\s*SHCMD\("copyq menu"\)\s*\},[ \t]*\n','',cfg)
        check(n==1,'Unexpected clipboard shortcut')
        print('Preview: remove duplicate copyq menu binding and keep clipboard.sh')
    check(len(list(entries(cfg)))==len(keys)+int(not f1)-int(len(clipboard)==2 and 'SHCMD("copyq menu")' in clipboard and any('/scripts/clipboard.sh' in a for a in clipboard)),'Key count changed unexpectedly')
    return cfg
COMMANDS={
'emerald-keys.py':'Keybindings center','emerald-notifications.py':'Notification center','emerald-quick.py':'Quick settings',
'emerald-bluetooth.py':'Bluetooth','emerald-network.py':'Wi-Fi networks','clipboard.sh':'Emerald clipboard','copyq menu':'CopyQ menu',
'power.sh lock':'Lock screen','power.sh':'Power menu','flameshot gui':'Screenshot selection','flameshot full':'Save full screenshot',
'rofi -show drun':'Application launcher','rofi -show run':'Run command','termcmd':'Alacritty terminal',
'vol-up':'Raise volume','vol-down':'Lower volume','media.sh mute':'Mute speakers','media.sh mic':'Mute microphone',
'bright-up':'Increase brightness','bright-down':'Decrease brightness','playerctl play-pause':'Play or pause','playerctl next':'Next track','playerctl previous':'Previous track'}
def describe(f,a):
    fixed={'emerald_dolphin':('Apps','Dolphin files'),'emerald_firefox':('Apps','Firefox browser'),'emerald_codium':('Apps','VSCodium editor'),'emeraldswitch':('Windows','Window switcher'),'emeraldtoggle':('Windows','Toggle scratchpad'),'togglebar':('Desktop','Toggle status bar'),'killclient':('Windows','Close window'),'zoom':('Windows','Swap with master'),'togglefloating':('Layout','Toggle floating window'),'quit':('Desktop','Log out of dwm')}
    if f in fixed:return fixed[f]
    if f in ('tag','view','toggleview','toggletag'):
        if a.isdigit():return 'Tags',{'view':'View tag','tag':'Move window to tag','toggleview':'Toggle visibility of tag','toggletag':'Toggle window on tag'}[f]+' '+a
        if '~0' in a:return 'Tags','Show all tags' if f=='view' else 'Show window on all tags'
        if f=='view' and a=='{0}':return 'Tags','Previous tag set'
    if f=='setlayout':
        j=re.search(r'layouts\[(\d+)\]',a)
        return 'Layout',({'0':'Tiled','1':'Floating','2':'Monocle'}.get(j[1],'Layout '+j[1]) if j else 'Toggle layout')
    pair={'focusstack':('Windows','Focus previous','Focus next'),'incnmaster':('Layout','Fewer masters','More masters'),'setmfact':('Layout','Shrink master area','Expand master area'),'focusmon':('Screens','Focus previous monitor','Focus next monitor'),'tagmon':('Screens','Move to previous monitor','Move to next monitor')}
    if f in pair:
        x,y,z=pair[f];return x,y if '-' in a else z
    if f=='spawn':
        for part,name in COMMANDS.items():
            if part in a:
                return ('Media' if 'media.sh' in a or 'playerctl' in a else 'Apps' if part.startswith(('term','rofi')) else 'Desktop'),name
        cmd=re.search(r'SHCMD\("([^"]+)',a)
        return 'Custom',(cmd[1].split() or ['spawn'])[0].split('/')[-1] if cmd else a[:42]
    return 'Custom',f+' '+a[:28]
def rows(cfg):
    binds=list(entries(cfg))
    counts=Counter(k for k,_,_ in binds)
    result=[]
    for k,f,a in binds:
        group,label=describe(f,a)
        result.append(('Conflict' if counts[k]>1 else group,k,label))
    if (ROOT/'dwm/emeraldtouch.h').exists():
        for i,label in enumerate(['Previous tag','Next tag','Window switcher','Scratchpad','Clipboard','Notifications','App launcher','Quick settings']):
            result.append(('Gestures',str(3+i//4)+' fingers '+['Left','Right','Up','Down'][i%4],label))
    order=['Conflict','Desktop','Apps','Windows','Layout','Screens','Media','Gestures','Custom','Tags']
    return sorted(result,key=lambda v:order.index(v[0]))
def main():
    data=rows((ROOT/'dwm/config.h').read_text())
    if sys.argv[1:]==['--list']:
        for row in data:print('  '.join(row))
        return
    groups=['All']+list(dict.fromkeys(x[0] for x in data))
    def choose(title,lines):
        style='window { location: center; anchor: center; width: 850px; } listview { columns: 1; lines: 11; fixed-height: false; } entry { placeholder: "Search shortcuts…"; } element-text { font: "JetBrainsMono Nerd Font 11"; }'
        p=sp.run(['rofi','-dmenu','-i','-no-custom','-no-auto-select','-markup-rows','-format','i','-p',title,'-theme',THEME,'-theme-str',style],input='\n'.join(lines)+'\n',text=True,stdout=sp.PIPE)
        if p.returncode==1:return None
        check(p.returncode==0 and p.stdout.strip().isdigit(),'Rofi error')
        return int(p.stdout)
    group='All'
    while True:
        items=[x for x in data if group=='All' or x[0]==group]
        lines=['  <b>≡   Filter by category</b>']
        for cat,key,label in items:
            color='#FF647F' if cat=='Conflict' else '#00DFA2'
            lines.append(f'  <span foreground="{color}"><b>{escape(key.ljust(23))}</b></span>  {escape(label.ljust(28))}  <span foreground="#90BBAF">{cat}</span>')
        idx=choose('   '+group.upper(),lines)
        if idx!=0:return
        sel=choose('Categories',[f'  {c}   ·   {sum(c=="All" or r[0]==c for r in data)}' for c in groups])
        if sel is not None:group=groups[sel]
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
        return restore(Path((STATE/"keys-last").read_text().strip()))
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
        dest=stage/"scripts/emerald-keys.py"
        shutil.copyfile(SELF,dest)
        dest.chmod(0o755)
        sp.run(["make","-C",stage/"dwm","dwm"],check=True)
        check(b'emerald-keys.py' in (stage/"dwm/dwm").read_bytes(),"Missing keys command")
        check(cfg.read_text()==new_cfg,"Build changed config.h")
        print("Test build OK. Current dwm and config.h are untouched.")
        if sys.argv[1:]==["--check"]:return
        if all(current[f]==digest(stage/f) for f in FILES[:-1]):
            print("Already installed.");return
        if input("Install Emerald Keys on Super+F1? [y/N] ").strip().lower() not in ("y","yes"):return
        check(all(digest(ROOT/f)==v for f,v in current.items()),"Files changed during build. Retry.")
        STATE.mkdir(exist_ok=True,parents=True)
        backup=Path(tempfile.mkdtemp(prefix="pre-keys-",dir=STATE))
        for f in FILES:
            (backup/f).parent.mkdir(exist_ok=True)
            if current[f]!=None:shutil.copy2(ROOT/f,backup/f)
        (backup/"manifest").write_text(json.dumps({f:digest(stage/f) for f in FILES}))
        print("Backup:",backup)
        try:
            for f in FILES:put(stage/f,ROOT/f)
            (STATE/"keys-last").write_text(str(backup))
        except BaseException:
            restore(backup,True)
            raise
    print("Installed. Save your work, log out and back in to dwm.")
if __name__=="__main__":
    try:
        if sys.argv[1:]==['--install']:
            check(THEME.is_file() and shutil.which('rofi'),'Missing Rofi or Emerald theme')
            sys.argv.pop()
            install()
        elif sys.argv[1:] in (['--check'],['--restore']):install()
        elif sys.argv[1:] in ([],['--list']):main()
        else:sys.exit('Try --list, --check, --install or --restore')
    except (RuntimeError,OSError,sp.SubprocessError) as e:sys.exit(str(e))
