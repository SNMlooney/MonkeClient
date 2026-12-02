#!/usr/bin/env python3
"""Disposable KDE/Wayland window QA. Controls only the launcher PID started here.

Requires the existing KDE session, dbus-python, PyGObject and Spectacle.
No compositor settings, shortcuts, drivers or user game data are modified.
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

ROOT = Path(__file__).resolve().parent.parent
DBusGMainLoop(set_as_default=True)


class Reports(dbus.service.Object):
    def __init__(self, bus, name):
        self.records = []
        self.owner = dbus.service.BusName(name, bus=bus)
        super().__init__(bus, "/Smoke")

    @dbus.service.method("com.monkeclient.Smoke", in_signature="s", out_signature="")
    def Report(self, value):
        self.records.append(json.loads(str(value)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', action='store_true', help='Test the optimized native binary')
    parser.add_argument('--scenario', choices=['existing', 'first-run', 'invalid-settings'], default='existing')
    args = parser.parse_args()
    binary = ROOT / f"target/{'release' if args.release else 'debug'}/oneclient_app"
    if not binary.is_file():
        raise SystemExit("Build the selected launcher profile before native QA.")
    scratch = Path(tempfile.mkdtemp(prefix="monkeclient-native-", dir="/tmp"))
    artifacts = ROOT / "target/native-smoke" / scratch.name
    artifacts.mkdir(parents=True)
    config = scratch / ('data/MonkeClient/MonkeClient' if args.release else 'data/MonkeClient/MonkeClient-dev')
    config.mkdir(parents=True)
    settings = dict(seen_onboarding=True, declined_tos=True, skip_microsoft_java=True,
                    microsoft_java_migrated=True, crash_reporting=False,
                    discord_enabled=False, dynamic_background_enabled=False,
                    animations_enabled=False, show_tray_icon=False, theme="dark")
    if args.scenario != 'first-run':
        content = '{ invalid settings JSON' if args.scenario == 'invalid-settings' else json.dumps(settings)
        (config / "settings.json").write_text(content)
        (config / "settings.json").chmod(0o600)
    env = os.environ.copy()
    env.update(XDG_CONFIG_HOME=str(scratch / "config"), XDG_DATA_HOME=str(scratch / "data"),
               XDG_CACHE_HOME=str(scratch / "cache"))
    bus = dbus.SessionBus()
    service = f"com.monkeclient.Smoke.p{os.getpid()}"
    reports = Reports(bus, service)
    compositor = dbus.Interface(bus.get_object("org.kde.KWin", "/Scripting"), "org.kde.kwin.Scripting")
    context = GLib.MainContext.default()
    sequence = 0
    loaded = []
    process = None
    summary = {"artifacts": str(artifacts), "scratch": str(scratch), "binary": str(binary),
               "scenario": args.scenario, "windows": [], "captures": []}

    def action(body=""):
        nonlocal sequence
        sequence += 1
        name = f"monkeclient-smoke-{os.getpid()}-{sequence}"
        js = scratch / f"window-{sequence}.js"
        js.write_text("""
var windows = workspace.windowList();
var found = null;
for (var i = 0; i < windows.length; i++) {
    if (Number(windows[i].pid) === %d) { found = windows[i]; break; }
}
var report = {found: false};
if (found && String(found.caption).indexOf('MonkeClient') === 0) {
    var w = found;
    %s
    var g = w.frameGeometry;
    report = {found: true, pid: Number(w.pid), caption: String(w.caption),
        active: workspace.activeWindow === w, width: g.width, height: g.height};
}
callDBus('%s', '/Smoke', 'com.monkeclient.Smoke', 'Report', JSON.stringify(report));
""" % (process.pid, body, service))
        # KWin exposes default-argument overloads; dbus-python otherwise
        # chooses the one-argument signature even when a script name is supplied.
        identifier = int(bus.call_blocking("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", (str(js), name)))
        loaded.append(name)
        called = False
        for path in [f"/Scripting/Script{identifier}", f"/{identifier}"]:
            obj = bus.get_object("org.kde.KWin", path)
            try:
                xml = dbus.Interface(obj, "org.freedesktop.DBus.Introspectable").Introspect()
                interface = next(i for i in ET.fromstring(str(xml)).findall('interface') if str(i.attrib['name']).endswith('.Script'))
            except (dbus.DBusException, StopIteration):
                continue
            methods = {m.attrib['name'] for m in interface.findall('method')}
            method = 'run' if 'run' in methods else 'start'
            getattr(dbus.Interface(obj, interface.attrib['name']), method)()
            called = True
            break
        if not called:
            raise RuntimeError("KWin did not expose a runnable temporary script")
        before = len(reports.records)
        deadline = time.monotonic() + 4
        while len(reports.records) == before and time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            time.sleep(0.02)
        compositor.unloadScript(name)
        loaded.remove(name)
        if len(reports.records) == before:
            raise RuntimeError("KWin window measurement timed out")
        return reports.records[-1]

    try:
        with (artifacts / "launcher.log").open('w') as output:
            process = subprocess.Popen([str(binary)], env=env, stdout=output, stderr=subprocess.STDOUT)
            summary['pid'] = process.pid
            deadline = time.monotonic() + 20
            while True:
                if process.poll() is not None:
                    raise RuntimeError(f"Launcher exited before a window was ready: {process.returncode}")
                measured = action()
                if measured['found']:
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError("No MonkeClient window was created")
                time.sleep(0.3)
            # Wait for actual startup metadata/readiness rather than capturing a loading frame.
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                contents = (artifacts / 'launcher.log').read_text(errors='replace')
                if 'release migration waitlist' in contents or 'startup failure' in contents:
                    break
                time.sleep(0.2)
            for width, height in [(1280, 720), (1366, 768), (1920, 1080)]:
                action(f"w.setMaximize(false, false); w.frameGeometry = {{x: 0, y: 0, width: {width}, height: {height}}}; workspace.activeWindow = w;")
                time.sleep(0.5)  # allow the native configure/render cycle to finish
                measured = action()
                measured['requested'] = [width, height]
                summary['windows'].append(measured)
                if not measured.get('active'):
                    raise RuntimeError("MonkeClient did not own focus; refusing an unrelated-window capture")
                if [measured['width'], measured['height']] != [width, height]:
                    raise RuntimeError("Native window did not reach the requested dimensions")
                image = artifacts / f"native-{width}x{height}.png"
                subprocess.run(['spectacle', '--activewindow', '--background', '--nonotify', '--output', str(image)],
                               env=env, check=True, timeout=15, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                summary['captures'].append(str(image))
            action("w.closeWindow();")
            try:
                summary['exit_code'] = process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                summary['graceful_close'] = False
                process.terminate()
                summary['exit_code'] = process.wait(timeout=10)
            else:
                summary['graceful_close'] = summary['exit_code'] == 0
            if not summary['graceful_close']:
                raise RuntimeError("Launcher did not close normally with exit code zero")
            if args.scenario == 'invalid-settings':
                # Recovery happens before tracing starts; verify the preserved
                # original instead of depending on a startup log subscriber.
                damaged = config / 'settings.json.corrupt'
                summary['recovered_settings'] = damaged.is_file() and damaged.read_text() == '{ invalid settings JSON'
                if not summary['recovered_settings']:
                    raise RuntimeError("Malformed settings recovery was not observed")
    finally:
        for name in loaded:
            try:
                compositor.unloadScript(name)
            except dbus.DBusException:
                pass
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        (artifacts / 'summary.json').write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
