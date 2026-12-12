# spec: MENU-1
"""Run: python -I test_input_sense_home_touch.py  (no Thor): Home held while the screen is touched (MENU-1: Home tapped,
then its menu touched) must not reach a keyboard. ROCKNIX's input_sense toggled wvkbd on Fn+touch, and a Thor showed it
over a game (2026-12-12). The real input_sense runs on a copy with /etc/profile, udevadm and evtest faked; a stand-in
wvkbd-mobintl records any signal. Home + d-pad up still runs its action, so the events do reach the script."""
import os
import signal
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SENSE = os.path.join(HERE, "../../sysutils/system-utils/sources/scripts/input_sense")


def tool(d, name, body):
    p = f"{d}/bin/{name}"
    open(p, "w").write("#!/bin/bash\n" + body)
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)


def ev(code, value):
    return f"Event: time 1.0, type 1 (EV_KEY), code 0 ({code}), value {value}"


with tempfile.TemporaryDirectory() as d:
    os.makedirs(f"{d}/bin")
    os.makedirs(f"{d}/dev")
    for n in ("event0", "event1"):
        open(f"{d}/dev/{n}", "w").close()
    settings = {"key.function.a": "BTN_MODE", "key.hotkey.a": "BTN_MODE", "key.touchscreen.events": "1",
                "key.dpad.events": "1"}
    open(f"{d}/profile", "w").write(
        "get_setting() { case $1 in " + " ".join(f'{k}) echo {v} ;;' for k, v in settings.items()) + " esac; }\n"
        "set_setting() { :; }\nlog() { :; }\n")
    # The keyboard stand-in: writes down every signal it gets.
    kbd = subprocess.Popen([sys.executable, "-I", "-c",
                            "import signal,sys,time\n"
                            "def got(n,f): open(sys.argv[1],'a').write(f'{n}\\n')\n"
                            "for s in (signal.SIGUSR1,signal.SIGUSR2,signal.SIGRTMIN): signal.signal(s,got)\n"
                            "time.sleep(60)", f"{d}/kbd-signals"])
    tool(d, "pidof", f'[ "$1" = wvkbd-mobintl ] && echo {kbd.pid}\n')
    tool(d, "udevadm", 'case $2 in *event0) echo "E: ID_INPUT_KEY=1";; *) echo "E: ID_INPUT_JOYSTICK=1";; esac\n'
                       'echo "E: DEVNAME=$2"\n')
    lines = [ev("BTN_MODE", 1), ev("BTN_TOUCH", 1), ev("BTN_TOUCH", 0), ev("BTN_MODE", 0),   # Home, then a touch
             ev("BTN_MODE", 1), ev("BTN_DPAD_UP", 1), ev("BTN_DPAD_UP", 0), ev("BTN_MODE", 0)]  # the control
    tool(d, "evtest", 'case $1 in *event0) printf "%s\\n" ' + " ".join(f"'{l}'" for l in lines) + ";; esac\nexec sleep 60\n")
    tool(d, "volume", f'echo "volume $*" >> {d}/actions\n')
    for t in ("mkcontroller", "brightness"):
        tool(d, t, "exit 0\n")
    text = open(SENSE).read()
    assert text.count(". /etc/profile") == 1 and text.count("/dev/input/ev*") == 1
    open(f"{d}/input_sense", "w").write(text.replace(". /etc/profile", f". {d}/profile")
                                        .replace("/dev/input/ev*", f"{d}/dev/ev*"))
    env = {**os.environ, "PATH": f"{d}/bin:{os.environ['PATH']}"}
    sense = subprocess.Popen(["bash", f"{d}/input_sense"], env=env, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if os.path.exists(f"{d}/actions"):
                break
            time.sleep(0.1)
        time.sleep(0.5)   # anything the touch would have done has happened by now
    finally:
        os.killpg(sense.pid, signal.SIGKILL)
        sense.wait()
        kbd.kill()
        kbd.wait()
    assert os.path.exists(f"{d}/actions") and "volume up" in open(f"{d}/actions").read(), \
        "Home + d-pad up ran nothing: the fake events never reached input_sense"
    got = open(f"{d}/kbd-signals").read().split() if os.path.exists(f"{d}/kbd-signals") else []
    assert not got, f"Home + touch signalled the keyboard: {got}"
print("ok")
