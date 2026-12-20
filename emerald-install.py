#!/usr/bin/env python3
"""Install a trusted Zanaty Emerald checkout on Void Linux. Run as the desktop user."""
import argparse, hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile
from pathlib import Path
H=Path.home().resolve()
R=H/'Projects/zanaty-dwm'
S=H/'.local/state/zanaty-dwm/installer'
X=Path('/usr/share/xsessions/zanaty-dwm.desktop')
F=Path(os.environ.get('XDG_CONFIG_HOME') or H/'.config')/'fastfetch/config.jsonc'
D=R/'dwm'
B=D/'dwm'
A=R/'scripts/start-dwm.sh'
required='dwm/config.h dwm/dwm.c dwm/config.mk dwm/Makefile scripts/start-dwm.sh scripts/status.sh scripts/emerald-bar.py config/rofi/emerald.rasi config/picom/picom.conf config/alacritty/alacritty.toml'.split()
headers={'X11/Xlib.h':'libX11-devel','X11/Xft/Xft.h':'libXft-devel','X11/extensions/Xinerama.h':'libXinerama-devel','X11/extensions/XInput2.h':'libXi-devel','X11/extensions/Xrender.h':'libXrender-devel','X11/extensions/shape.h':'libXext-devel','fontconfig/fontconfig.h':'fontconfig-devel','freetype2/ft2build.h':'freetype-devel'}
core={'cc':'gcc','make':'make','Xorg':'xorg-server','dbus-run-session':'dbus','alacritty':'alacritty','rofi':'rofi','xsetroot':'xsetroot','setxkbmap':'setxkbmap','picom':'picom','dunst':'dunst','feh':'feh','xss-lock':'xss-lock','xset':'xset','loginctl':'elogind','flock':'util-linux'}
extra={'xinput':'xinput','wpctl':'wireplumber','pipewire':'pipewire','nmcli':'NetworkManager','bluetoothctl':'bluez','brightnessctl':'brightnessctl','playerctl':'playerctl','copyq':'copyq','flameshot':'flameshot','sensors':'lm_sensors','fastfetch':'fastfetch','notify-send':'libnotify','powerprofilesctl':'power-profiles-daemon','xrandr':'xrandr','xprop':'xprop','xclip':'xclip','xdotool':'xdotool','btop':'btop'}
def check(ok,msg):
    if not ok:raise ValueError(msg)
def run(*args,**kw):return sp.run(args,check=True,**kw)
def digest(data):return hashlib.sha256(data).hexdigest()
def write(p,data,mode):
    check(not p.is_symlink() and (not p.exists() or p.is_file()),'Unexpected target '+str(p))
    p.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=p.parent) as t:
        f=Path(t)/'new';f.write_bytes(data);f.chmod(mode);os.replace(f,p)
def missing():
    m={pkg for f,pkg in headers.items() if not (Path('/usr/include')/f).exists()}
    m.update(pkg for cmd,pkg in core.items() if not shutil.which(cmd))
    if not shutil.which('i3lock-color') and not shutil.which('i3lock'):m.add('i3lock-color')
    return m,{pkg for cmd,pkg in extra.items() if not shutil.which(cmd)}
def inspect():
    check(shutil.which('xbps-query') and shutil.which('xbps-install'),'Void Linux with XBPS required.')
    check(re.fullmatch(r'/[a-zA-Z0-9_./-]+',str(H)),'Unsupported home path for SDDM')
    check(R.resolve()==R,'Use a real checkout at '+str(R))
    absent=[n for n in required if not (R/n).is_file()]
    check(not absent,'Missing project files: '+', '.join(absent))
    check(A.read_bytes().startswith(b'#!'),'Missing startup shebang')
    cfg=(D/'config.h').read_text()
    check(re.search(r'#define\s+MODKEY\s+Mod4Mask',cfg) and 'alacritty' in cfg,'Unexpected config.h. Refusing to build vanilla dwm.')
    for name in re.findall(r'^\s*#include\s+"([^"]+)"',(D/'dwm.c').read_text(),re.M):
        check((D/name).is_file(),'Missing dwm/'+name)
    for p in (R/'scripts').glob('*'):
        if p.suffix=='.sh':run('bash','-n',p)
        if p.suffix=='.py':compile(p.read_bytes(),str(p),'exec')
    run('sh','-n',A)
    print('Project OK:',R)
    print('Session:',X if X.exists() else 'will create X11 session entry')
    if X.exists():check(str(A) in X.read_text(),'Different existing session entry. Review '+str(X))
    for cmd in ['sddm','firefox','dolphin','codium','qt6ct','elogind-inhibit']:
        if not shutil.which(cmd):print('Check separately:',cmd)
    for service in ['dbus','NetworkManager','sddm','bluetoothd','power-profiles-daemon']:
        if not (Path('/var/service')/service).exists():print('Service not enabled:',service)
    if shutil.which('fc-list') and 'JetBrainsMono Nerd' not in sp.check_output(['fc-list',':','family'],text=True):
        print('Font missing: JetBrainsMono Nerd Font. Icons may not render.')
    if not (R/'config/fastfetch/config.jsonc').exists():print('No project Fastfetch config, skipping.')
    for directory in (D,R/'scripts'):
        for p in directory.iterdir():
            if p.suffix in ('.py','.sh','.c','.h','.mk') and b'/home/' in p.read_bytes():
                print('Check absolute home paths in',p.name)
def build():
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)/'dwm'
        shutil.copytree(D,d,ignore=shutil.ignore_patterns('*.o','.git','*.bak'))
        (d/'dwm').unlink(missing_ok=True)
        run('make','-B','dwm',cwd=d)
        check((d/'config.h').read_bytes()==(D/'config.h').read_bytes(),'Build replaced config.h')
        out=(d/'dwm').read_bytes()
        check(out.startswith(b'\x7fELF'),'No executable built')
        print('Build OK')
        return out
def changes(binary):
    todo=[(B,binary,0o755)]
    installer=R/'emerald-install.py'
    if not installer.exists():todo.append((installer,Path(__file__).read_bytes(),0o755))
    for p in (R/'scripts').iterdir():
        if p.suffix in ('.py','.sh') and p.is_file() and not os.access(p,os.X_OK) and p.read_bytes().startswith(b'#!'):
            todo.append((p,p.read_bytes(),(p.stat().st_mode&0o777)|0o100))
    f=R/'config/fastfetch/config.jsonc'
    if f.is_file():
        if F.exists() and F.read_bytes()!=f.read_bytes():print('Keeping custom Fastfetch settings:',F)
        else:todo.append((F,f.read_bytes(),0o600))
    if not X.exists():
        todo.append((X,('[Desktop Entry]\nName=Zanaty Emerald (dwm)\nType=Application\nExec='+str(A)+'\nTryExec='+str(A)+'\nDesktopNames=dwm;\n').encode(),0o644))
    result=[]
    for p,data,mode in todo:
        check(not p.is_symlink() and (not p.exists() or p.is_file()),'Unexpected target '+str(p))
        if not p.exists() or p.read_bytes()!=data or not os.access(p,os.X_OK) and mode&0o100:
            result.append((p,data,mode))
    return result
def undo(folder,rows):
    for r in rows:
        p=Path(r['path'])
        check(p in (X,B,F,R/'emerald-install.py') or (p.parent==R/'scripts' and p.suffix in ('.sh','.py')),'Unexpected path')
        check(not p.is_symlink() and p.is_file() and digest(p.read_bytes())==r['new'],'Changed since install: '+str(p))
        if r['mode'] is not None:check(digest((folder/r['file']).read_bytes())==r['old'],'Bad backup')
    for r in reversed(rows):
        p=Path(r['path'])
        if p==X:run('sudo','rm','--',str(X))
        elif r['mode'] is None:p.unlink()
        else:write(p,(folder/r['file']).read_bytes(),r['mode'])
def apply(todo):
    if not todo:return print('Already up to date.')
    for p,_,_ in todo:print('Apply:',p)
    if input('Install these changes? [y/N] ').strip().lower() not in ('y','yes'):return
    S.mkdir(mode=0o700,parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=S,prefix='snapshot-'))
    rows=[]
    for i,(p,data,mode) in enumerate(todo):
        exists=p.exists()
        if exists:shutil.copyfile(p,folder/str(i))
        rows.append(dict(path=str(p),mode=(p.stat().st_mode&0o777) if exists else None,file=str(i),old=digest((folder/str(i)).read_bytes()) if exists else None,new=digest(data)))
    write(folder/'manifest.json',json.dumps(rows).encode(),0o600)
    print('Backup:',folder)
    done=[]
    try:
        for row,(p,data,mode) in zip(rows,todo):
            if p==X:
                check(not X.exists() and not X.is_symlink(),'Session already exists')
                entry=folder/'zanaty-dwm.desktop'
                write(entry,data,0o600)
                run('sudo','install','-D','-m','0644',str(entry),str(X))
            else:write(p,data,mode)
            done.append(row)
        write(S/'last',folder.name.encode(),0o600)
    except BaseException:
        undo(folder,done)
        raise
    print('Installed. Existing session continues. Select Zanaty dwm at the next login.')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    g=parser.add_mutually_exclusive_group()
    for flag in ('check','install','restore'):g.add_argument('--'+flag,action='store_true')
    args=parser.parse_args()
    check(os.geteuid()!=0,'Run as your normal user, without sudo.')
    if args.restore:
        folder=S/(S/'last').read_text()
        check(folder.parent==S and folder.name.startswith('snapshot-'),'Invalid snapshot')
        rows=json.loads((folder/'manifest.json').read_text())
        print('Restoring files from',folder)
        if input('Restore? Packages remain installed. [y/N] ').strip().lower() in ('y','yes'):
            undo(folder,rows);(S/'last').unlink();print('Restored.')
        return
    inspect()
    m,e=missing()
    print('Required packages:',*sorted(m or {'none'}))
    print('Optional packages:',*sorted(e or {'none'}))
    if args.install and (m or e):
        packages=[]
        for pkg in sorted(m|e):
            if sp.run(['xbps-query','-R','-p','pkgver',pkg],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0:packages.append(pkg)
            else:print('Unavailable in current repository index:',pkg)
        if packages:run('sudo','xbps-install',*packages)
        m,e=missing()
    check(not m,'Missing required packages: '+' '.join(sorted(m))+'. Run --install or refresh XBPS indexes.')
    locker=shutil.which('i3lock-color') or shutil.which('i3lock')
    if (R/'scripts/emerald-lock.sh').exists():
        helptext=sp.run([locker,'--help'],stdout=sp.PIPE,stderr=sp.STDOUT,text=True).stdout
        check('--clock' in helptext or b'greeter-text' in Path(locker).read_bytes(),'Emerald lock requires i3lock-color. Check the installed i3lock version.')
    if e:print('Optional features may be unavailable:',*sorted(e))
    todo=changes(build())
    if args.install:apply(todo)
    else:print('Preflight OK. No installation. Planned changes:',len(todo))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,sp.CalledProcessError,SyntaxError,EOFError,KeyboardInterrupt) as ex:sys.exit('Stopped: '+str(ex))
