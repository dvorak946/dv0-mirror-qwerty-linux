#!/usr/bin/python3
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import sys

import gi
gi.require_version('Gtk','3.0')
gi.require_version('AyatanaAppIndicator3','0.1')
from gi.repository import Gtk, GLib, AyatanaAppIndicator3 as Indicator

SOCKET = '/run/dv0-mirror-qwerty/control.sock'
AUTOSTART = Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'autostart/dv0-mirror-qwerty.desktop'
DESKTOP = '''[Desktop Entry]
Type=Application
Name=Mirror QWERTY
Exec=/usr/bin/dv0-mirror-qwerty
Icon=dv0-mirror-qwerty-active
Terminal=false
X-GNOME-Autostart-enabled=true
'''

def request(cmd):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
            client.settimeout(4)
            client.connect(SOCKET)
            client.sendall((cmd+'\n').encode())
            data = b''
            while b'\n' not in data and len(data)<16384:
                chunk=client.recv(4096)
                if not chunk: break
                data+=chunk
            return json.loads(data)
    except (OSError,ValueError):
        return {'ok':False,'state':'error','error':'Layanan tidak tersedia. Coba sudo systemctl restart dv0-mirror-qwerty.service.'}

def dialog(text, error=True):
    d = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO,
                          buttons=Gtk.ButtonsType.OK,text=text)
    d.run()
    d.destroy()

class Tray:
    def __init__(self):
        self.state='stopped'
        self.ind=Indicator.Indicator.new('dv0-mirror-qwerty','dv0-mirror-qwerty-stopped',Indicator.IndicatorCategory.APPLICATION_STATUS)
        self.ind.set_icon_theme_path('/usr/share/icons/hicolor/scalable/apps')
        self.ind.set_status(Indicator.IndicatorStatus.ACTIVE)
        self.menu=Gtk.Menu()
        self.status=self.item('Mirror QWERTY • Starting',None)
        self.status.set_sensitive(False)
        self.menu.append(Gtk.SeparatorMenuItem())
        self.toggle=self.item('Start',self.toggle_mode)
        self.stop_item=self.item('Stop remapping',lambda *_:self.run('stop'))
        self.menu.append(Gtk.SeparatorMenuItem())
        self.auto=Gtk.CheckMenuItem(label='Start on login')
        self.auto.set_active(AUTOSTART.exists())
        self.auto.connect('toggled',self.autostart)
        self.menu.append(self.auto)
        self.item('Help / Emergency stop',lambda *_:dialog('Ctrl+Space: suspend / resume\nLeft/Right Shift + Caps Lock: toggle Caps Lock\nLeft Shift + Right Shift + Esc: stop all remapping.\nStop: release keyboard, tray stays.\nQuit: stop engine and close tray.\nRecovery: sudo systemctl stop dv0-mirror-qwerty.service',False))
        self.menu.append(Gtk.SeparatorMenuItem())
        self.item('Quit',self.quit)
        self.menu.show_all()
        self.ind.set_menu(self.menu)
        self.run('start')
        GLib.timeout_add_seconds(2,self.poll)

    def item(self,label,callback):
        item=Gtk.MenuItem(label=label)
        if callback: item.connect('activate',callback)
        self.menu.append(item)
        return item

    def refresh(self,result):
        self.state=result.get('state','error') if result.get('ok') else 'error'
        labels={'active':'Active','suspended':'Suspended','stopped':'Stopped','waiting':'Waiting for keyboard','error':'Service error'}
        label=labels.get(self.state,'Unknown')
        count=result.get('keyboards',0)
        self.status.set_label('Mirror QWERTY · '+label+(f' ({count})' if count else ''))
        ico=self.state if self.state in ('active','suspended','stopped') else 'error'
        self.ind.set_icon_full('dv0-mirror-qwerty-'+ico,label)
        self.toggle.set_label({'active':'Suspend (Ctrl+Space)','suspended':'Resume (Ctrl+Space)'}.get(self.state,'Start / Retry'))
        self.stop_item.set_sensitive(self.state in ('active','suspended','waiting'))

    def poll(self):
        self.refresh(request('heartbeat'))
        return True

    def run(self,cmd):
        r=request(cmd)
        self.refresh(r)
        if not r.get('ok'):
            dialog(r.get('error','Unknown service error'))
        return r

    def toggle_mode(self,*_):
        self.run('suspend' if self.state=='active' else 'resume')

    def autostart(self,*_):
        try:
            if self.auto.get_active():
                AUTOSTART.parent.mkdir(parents=True,exist_ok=True)
                AUTOSTART.write_text(DESKTOP,encoding='utf-8')
            else:
                AUTOSTART.unlink(missing_ok=True)
        except OSError as ex:
            dialog(str(ex))

    def quit(self,*_):
        r=request('stop')
        if not r.get('ok'):
            dialog(r.get('error','Stop failed')+'\nTray akan ditutup. Jika remapping masih aktif, gunakan emergency stop atau sudo systemctl stop dv0-mirror-qwerty.service.')
        self.ind.set_status(Indicator.IndicatorStatus.PASSIVE)
        Gtk.main_quit()

if __name__=='__main__':
    runtime=Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))
    try:
        lock=open(runtime/'dv0-mirror-qwerty.lock','a')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:
        sys.exit(0)
    tray=Tray()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda: (request('stop'),Gtk.main_quit(),False)[2])
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGINT,lambda: (request('stop'),Gtk.main_quit(),False)[2])
    Gtk.main()
