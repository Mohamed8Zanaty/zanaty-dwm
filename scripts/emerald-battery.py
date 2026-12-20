#!/usr/bin/python3
"""Emerald Battery for Zanaty dwm. --install, --restore, --info or open the panel."""
import os, re, sys, shutil, subprocess as sp, tempfile, json, hashlib, html, textwrap
from pathlib import Path
ROOT=Path.home()/"Projects/zanaty-dwm"
STATE=Path.home()/".local/state/zanaty-dwm"
FILES=["scripts/emerald-battery.py","scripts/emerald-bar.py"]
THEME=ROOT/"config/rofi/emerald.rasi"
SELF=Path(__file__).resolve()
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
PS=Path('/sys/class/power_supply')
MODES={'power-saver':('','Power Saver'),'balanced':('','Balanced'),'performance':('','Performance')}
def read(p):
    try:return p.read_text().strip()
    except OSError:return ''
def val(p):
    try:return int(read(p))
    except ValueError:return -1
def sample():
    p=next((i for i in sorted(PS.glob('BAT*')) if val(i/'present')!=0 and val(i/'capacity') in range(101)),None)
    if not p:return -1,'No battery','','',''
    b=val(p/'capacity')
    st=read(p/'status') or 'Unknown'
    eta=health=''
    watts=val(p/'power_now')
    if watts<=0:
        v=val(p/'voltage_now')
        a=val(p/'current_now')
        if v>0 and a>0:watts=v*a/1000000
    for unit,rate in [('energy',watts),('charge',val(p/'current_now'))]:
        full=val(p/(unit+'_full'))
        design=val(p/(unit+'_full_design'))
        now=val(p/(unit+'_now'))
        if full>0 and design>0 and not health:health=f'{full*100/design:.0f}%'
        if st not in ('Discharging','Charging') or eta:continue
        draining=st=='Discharging'
        sec=val(p/('time_to_empty_now' if draining else 'time_to_full_now'))
        if sec<=0 and rate>0 and now>=0 and (draining or full>0):
            sec=3600*(now if draining else full-now)/rate
        if 0<sec<3600*100:
            mins=max(1,round(sec/60))
            eta=f'{mins//60}h {mins%60:02d}m'
    return b,st,eta,health,(f'{watts/1e6:.1f} W' if watts>0 and st in ('Charging','Discharging') else '')
def notify(title,msg,level='normal'):
    try:
        sp.run(['notify-send','-a','Emerald','-u',level,title,html.escape(msg)],timeout=2,check=True)
        return True
    except (OSError,sp.SubprocessError):return False

import threading, time
AUTO_OFF=STATE/'ac-switch.disabled'
def source_ac():
    states=[read(p/'online') for p in PS.glob('*') if read(p/'type')=='Mains']
    if '1' in states:return True
    if states and all(v=='0' for v in states):return False
    status=sample()[1]
    return {'Charging':True,'Discharging':False}.get(status)
class AutoPower:
    def __init__(self):
        self.last=self.candidate=None
        self.retries=0
        self.until=0
    def step(self):
        if AUTO_OFF.exists():
            self.last=self.candidate=None
            return
        ac=source_ac()
        if ac!=self.candidate:
            self.candidate=ac
            self.retries=self.until=0
            return
        if ac is None or ac==self.last or time.monotonic()<self.until:return
        target='balanced' if ac else 'power-saver'
        try:
            if ctl('get')!=target:
                if AUTO_OFF.exists() or source_ac()!=ac:return
                ctl('set',target)
                check(ctl('get')==target,'Profile held by another application')
                notify('Charger connected' if ac else 'On battery',MODES[target][1])
            self.last=ac
        except (OSError,RuntimeError,sp.SubprocessError) as exc:
            self.retries+=1
            self.until=time.monotonic()+5
            if self.retries>=3:
                self.last=ac
                notify('Automatic profile failed',str(exc)[:160])
    def run(self):
        while True:
            try:self.step()
            except Exception as exc:print(exc,file=sys.stderr)
            time.sleep(1)

class Monitor:
    def __init__(self):
        self.sent=set()
        if os.getenv("XDG_CURRENT_DESKTOP","").lower()=="dwm":
            threading.Thread(target=AutoPower().run,daemon=True).start()
    def block(self):
        b,st,eta,health,w=sample()
        if b<0:return '8 AC'
        if st in ('Charging','Full'):
            self.sent={t for t in self.sent if b<t+3}
        if st=='Discharging' and b<=20:
            t=10 if b<=10 else 20
            if t not in self.sent and notify(f'Battery  ·  {b}%',('Plug in now' if t==10 else 'Battery running low')+('  ·  ~'+eta+' left' if eta else ''),'critical' if t==10 else 'normal'):
                self.sent.update(i for i in (10,20) if i>=t)
        color='0' if st=='Charging' or b>20 else '7' if b<=10 else '5'
        icon='' if st=='Charging' else '' if b>=80 else '' if b>=55 else '' if b>=30 else '' if b>10 else ''
        return f'{color}{icon} {b}%'+(' ~'+eta if eta else '')
def via_bus(*args):
    name='org.freedesktop.UPower.PowerProfiles'
    path='/org/freedesktop/UPower/PowerProfiles'
    try:
        from gi.repository import Gio,GLib
        bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
        def call(method,params):
            return bus.call_sync(name,path,'org.freedesktop.DBus.Properties',method,params,None,Gio.DBusCallFlags.NONE,3500,None).unpack()
        if args[0]=='set':
            check(args[1] in MODES,'Unknown mode')
            call('Set',GLib.Variant('(ssv)',(name,'ActiveProfile',GLib.Variant('s',args[1]))))
            return ''
        prop='Profiles' if args[0]=='list' else 'ActiveProfile'
        data=call('Get',GLib.Variant('(ss)',(name,prop)))[0]
        if prop=='Profiles':return '\n'.join(row['Profile']+':' for row in data)
        return data
    except Exception as e:
        raise RuntimeError('powerprofilesctl missing; D-Bus: '+str(e)[:200]) from e
def ctl(*args):
    if not shutil.which('powerprofilesctl'):return via_bus(*args)
    r=sp.run(['powerprofilesctl',*args],env=dict(os.environ,LC_ALL='C',NO_COLOR='1'),capture_output=True,text=True,timeout=6)
    check(r.returncode==0,(r.stderr or r.stdout or 'Power profiles unavailable').strip()[:250])
    return r.stdout.strip()
def profiles():
    cur=ctl('get')
    text=re.sub(r'\x1b\[[0-9;]*m','',ctl('list'))
    modes=re.findall(r'(?m)^[ \t*]*(power-saver|balanced|performance)[ \t]*:',text)
    check(cur in modes,'Check powerprofilesctl list')
    return cur,modes
def panel():
    b,st,eta,health,w=sample()
    title='  '+(str(b)+'%' if b>=0 else 'Power')
    summary=st+('   ·   '+w if w else '')
    if eta:summary+='   ·   ~'+eta+(' to full' if st=='Charging' else ' left')
    rows=[summary,'Battery health    '+(health or '—')]
    choices=[]
    try:
        cur,modes=profiles()
        for k,(icon,name) in MODES.items():
            if k in modes:
                choices.append(k)
                rows.append(f'{icon}    {name}'+('     ✓' if cur==k else ''))
    except (OSError,RuntimeError,sp.SubprocessError) as exc:
        print(exc,file=sys.stderr)
        rows.append('Profiles unavailable   ·   Run --info')
    rows.append("  Auto switch    "+("Off" if AUTO_OFF.exists() else "On")+"    ·    AC / Battery")
    style=('window { location: northeast; anchor: northeast; x-offset: -12px; y-offset: 40px; width: 530px; } '
           'listview { columns: 1; lines: 6; fixed-height: false; } entry { placeholder: "Power profile"; }')
    pos=2+choices.index(cur) if choices else 0
    r=sp.run(['rofi','-dmenu','-i','-no-custom','-no-auto-select','-no-markup-rows','-format','i','-selected-row',str(pos),'-p',title,'-theme',THEME,'-theme-str',style],input='\n'.join('  '+row for row in rows)+'\n',text=True,stdout=sp.PIPE)
    if r.returncode==1:return
    check(r.returncode==0 and r.stdout.strip().isdigit(),'Rofi failed')
    if int(r.stdout)==len(rows)-1:
        STATE.mkdir(parents=True,exist_ok=True)
        if AUTO_OFF.exists():
            AUTO_OFF.unlink()
            notify("Auto switch","On · Balanced / Power Saver")
        else:
            AUTO_OFF.touch()
            notify("Auto switch","Off · Current profile retained")
        return
    i=int(r.stdout)-2
    if 0<=i<len(choices):
        mode=choices[i]
        if mode!=cur:
            ctl('set',mode)
            check(ctl('get')==mode,'Requested profile is not active. Check powerprofilesctl list-holds.')
            notify('Power profile',MODES[mode][1])
def patch(s):
    check('emerald-battery.py' not in s,'Already patched')
    for marker in ['def status():','        text="ZB1|"','    if key=="battery":','        b,st=supply()']:
        check(marker in s,'Unexpected bar version near '+marker)
    check('volume(),' in s and '"5"+keyboard()' in s and '("8 AC"' in s,'Unknown block order')
    s=s.replace('def status():','''def status():
    import runpy
    try: battery_monitor=runpy.run_path(str(D/"emerald-battery.py"))["Monitor"]()
    except Exception as err:
        print(err,file=sys.stderr)
        battery_monitor=None
    battery_label=""''',1)
    s=s.replace('        text="ZB1|"','''        if battery_monitor and tick%10==0:
            try:battery_label=battery_monitor.block()
            except Exception as err:
                print(err,file=sys.stderr)
                battery_label=""
        if battery_label:blocks[7]=battery_label
        text="ZB1|"''',1)
    return s.replace('    if key=="battery":','''    if key=="battery" and n==1:
        launch(sys.executable,D/"emerald-battery.py")
    if key=="battery":''',1)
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
    dest,bar=[ROOT/f for f in FILES]
    check(bar.is_file() and not bar.is_symlink() and not dest.is_symlink(),'Expected regular Emerald bar')
    if dest.exists():
        check(digest(dest)==digest(SELF) and 'emerald-battery.py' in bar.read_text(),'Existing battery script found. No change.')
        print('Already installed');return
    before=digest(bar)
    code=patch(bar.read_text())
    compile(code,str(bar),'exec')
    STATE.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='pre-battery-',dir=STATE))
    (folder/'scripts').mkdir()
    shutil.copy2(bar,folder/FILES[1])
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/'bar.py'
        tmp.write_text(code)
        shutil.copymode(bar,tmp)
        (folder/'manifest').write_text(json.dumps({FILES[0]:digest(SELF),FILES[1]:digest(tmp)}))
        check(digest(bar)==before and not dest.exists(),'Local files changed. Retry.')
        try:
            put(SELF,dest)
            dest.chmod(0o755)
            put(tmp,bar)
            (STATE/'battery-last').write_text(str(folder))
        except BaseException:
            restore(folder,True)
            raise
    print('Installed. Click the battery now. Log back into dwm for alerts and time estimates. Backup:',folder)
if __name__=='__main__':
    try:
        args=sys.argv[1:]
        check(os.geteuid()!=0,'Run without sudo')
        if args==['--restore']:restore(Path((STATE/'battery-last').read_text().strip()))
        elif args==['--info']:
            print('Battery, status, estimate, health, power:',sample())
            print('CLI:',shutil.which('powerprofilesctl'))
            print('Profiles:',profiles())
        else:
            check(THEME.is_file() and shutil.which('rofi'),'Missing Emerald theme or Rofi')
            if args==['--install']:
                check(shutil.which('notify-send'),'Missing notify-send')
                try:print('Profiles:',profiles())
                except (RuntimeError,OSError,sp.SubprocessError) as e:
                    print('Battery only. Profiles will appear when available.', e)
                install()
            elif not args:panel()
            else:raise RuntimeError('Use --install, --info or --restore')
    except (OSError,RuntimeError,ValueError,sp.SubprocessError,SyntaxError) as exc:
        if not sys.argv[1:]:notify('Emerald Battery',str(exc))
        sys.exit(str(exc))
