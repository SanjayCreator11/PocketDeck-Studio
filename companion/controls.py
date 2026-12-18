import ctypes
import os
from pathlib import Path
import subprocess
import sys
import webbrowser
from urllib.parse import urlencode

MAC = sys.platform == "darwin"
MAIL = [os.environ.get("POCKETDECK_MAIL_1", "0"), os.environ.get("POCKETDECK_MAIL_2", "1")]
BROWSERS = {"chrome": ("Google Chrome", "chrome.exe"),
            "edge": ("Microsoft Edge", "msedge.exe")}
selected = None

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=12).stdout.strip()

def windows_browser(exe):
    import winreg
    for hive in [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]:
        try:
            with winreg.OpenKey(hive, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}") as key:
                path = winreg.QueryValue(key, None).strip('"')
                if Path(path).is_file():
                    return path
        except OSError:
            pass
    for root in ["LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"]:
        folder = "Google/Chrome/Application" if exe == "chrome.exe" else "Microsoft/Edge/Application"
        path = Path(os.environ.get(root, ".")) / folder / exe
        if path.is_file():
            return str(path)
    raise ValueError("Install the selected browser on your laptop.")

def browser(name, new_tab=False, url=None):
    app, exe = BROWSERS[name]
    if MAC:
        if new_tab:
            run("osascript", "-e", f'tell application "{app}"', "-e", "activate",
                "-e", "if (count of windows) = 0 then", "-e", "make new window",
                "-e", "else", "-e", "tell front window to make new tab", "-e", "end if", "-e", "end tell")
        else:
            run("open", "-a", app, *([url] if url else []))
    else:
        subprocess.Popen([windows_browser(exe)] + ([url] if url else ["chrome://newtab/"] if new_tab else []))

MAC_KEYS = {
    "present": "key code 36 using {command down, shift down}",
    "end": "key code 53", "prevSlide": "key code 123", "nextSlide": "key code 124",
    "black": 'keystroke "b"', "desktop": "key code 103",
    "tasks": "key code 126 using control down", "search": "key code 49 using command down"
}

def mac_action(action):
    if action in MAC_KEYS:
        run("osascript", "-e", 'tell application "System Events" to '+MAC_KEYS[action])
    elif action in ("quieter","louder","mute"):
        command = {"quieter": "set volume output volume ((output volume of (get volume settings)) - 6)",
                   "louder": "set volume output volume ((output volume of (get volume settings)) + 6)",
                   "mute": "set volume output muted (not (output muted of (get volume settings)))"}[action]
        run("osascript", "-e", command)
    elif action in ("play","back","next"):
        key = {"play":16,"next":17,"back":18}[action]
        run("osascript","-l","JavaScript","-e", f"""
ObjC.import('AppKit'); ObjC.import('CoreGraphics');
for (const state of [10,11]) {{
 const ev = $.NSEvent.otherEventWithTypeLocationModifierFlagsTimestampWindowNumberContextSubtypeData1Data2(
  14, $.NSMakePoint(0,0), state << 8, 0, 0, null, 8, ({key} << 16) | (state << 8), -1);
 $.CGEventPost(0,ev.CGEvent);
}}""")
    else:
        raise ValueError("This control requires Windows.")

def dispatch(action, win_keys, press):
    global selected
    if action == "powerpoint":
        if MAC:
            run("open", "-a", "Microsoft PowerPoint")
        else:
            os.startfile("powerpnt.exe")
    elif action in BROWSERS:
        browser(action)
        selected = action
    elif action.startswith("mail"):
        url = "https://mail.google.com/mail/?" + urlencode({"authuser":MAIL[int(action[-1])]})
        if selected:
            browser(selected, url=url)
        elif not webbrowser.open_new_tab(url):
            raise ValueError("Set a default browser on your laptop.")
    elif action == "newTab":
        if selected:
            browser(selected, new_tab=True)
        elif not webbrowser.open_new_tab("about:blank"):
            raise ValueError("Select Chrome or Edge first.")
    elif action == "explorer":
        if MAC:
            run("open", str(Path.home()))
        else:
            subprocess.Popen(["explorer.exe"])
    elif MAC:
        mac_action(action)
    else:
        press(win_keys[action])
