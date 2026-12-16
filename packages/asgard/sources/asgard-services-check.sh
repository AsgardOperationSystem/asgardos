#!/bin/sh
# Service reports (LOG-7): asgard-services.timer runs this every minute the Thor is awake. A system service that hangs
# writes nothing to the journal, so neither events.log nor a core dump records it: PipeWire's PulseAudio server once
# stopped answering, Bluetooth headphones connected and the sound stayed on the speaker, and a reboot erased the why.
# Each service below is asked something it answers at once. One that's running but doesn't answer within WAIT seconds,
# or that systemd gave up restarting, gets a report in /storage/.config/thor/services/ (the newest 10): its status, its
# threads' kernel stacks and wait points, its journal and the journal's last lines, while it's still stuck. Its warning
# goes to the journal, so events.log has it too (LOG-1). One report per episode: a line when it answers again.
# REPORTS, STATE, PROC and WAIT override the paths and the wait (the test).
REPORTS="${REPORTS:-/storage/.config/thor/services}"
STATE="${STATE:-/run/asgard-services}"
PROC="${PROC:-/proc}"
WAIT="${WAIT:-8}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/var/run/0-runtime-dir}"   # pactl and pw-cli find the servers there

# unit|what it must answer
CHECKS="pipewire.service|pw-cli info 0
pipewire-pulse.service|pactl info
bluetooth.service|busctl call org.bluez / org.freedesktop.DBus.ObjectManager GetManagedObjects
NetworkManager.service|nmcli -t -f RUNNING general"

report() {   # unit problem
  mkdir -p "${REPORTS}"
  out="${REPORTS}/$(date +%Y%m%d-%H%M%S)-${1%.service}.log"
  {
    echo "${1}: ${2}"
    echo "At $(date '+%Y-%m-%d %H:%M:%S'), boot $(cat /proc/sys/kernel/random/boot_id 2>/dev/null), up $(cut -d' ' -f1 /proc/uptime 2>/dev/null) s."
    [ -s /run/thor-playing.txt ] && echo "Playing: $(cat /run/thor-playing.txt)"
    echo; echo "== systemctl status"
    systemctl status --no-pager -n 0 "${1}" 2>&1
    pid=$(systemctl show -p MainPID --value "${1}" 2>/dev/null)
    if [ -n "${pid}" ] && [ "${pid}" != 0 ] && [ -d "${PROC}/${pid}" ]; then
      echo; echo "== process ${pid}"
      grep -E '^(Name|State|Threads|VmRSS|voluntary_ctxt_switches|nonvoluntary_ctxt_switches):' "${PROC}/${pid}/status"
      echo "Open files: $(ls "${PROC}/${pid}/fd" 2>/dev/null | wc -l)"
      for t in "${PROC}/${pid}"/task/*; do
        echo "-- thread ${t##*/} $(cat "${t}/comm" 2>/dev/null): $(sed -n 's/^State:[[:space:]]*//p' "${t}/status" 2>/dev/null), waiting in $(cat "${t}/wchan" 2>/dev/null)"
        cat "${t}/stack" 2>/dev/null
      done
    fi
    case "${1}" in
      pipewire*) echo; echo "== what PipeWire shows"; timeout -k 2 "${WAIT}" wpctl status 2>&1 ;;
    esac
    echo; echo "== its journal, this boot"
    journalctl -b -u "${1}" -n 300 -o short-iso --no-pager 2>&1
    echo; echo "== the journal's last 200 lines"
    journalctl -b -n 200 -o short-iso --no-pager 2>&1
  } >"${out}" 2>&1
  sync -f "${out}" 2>/dev/null
  ls -1t "${REPORTS}"/*.log | tail -n +11 | while read -r f; do rm -f "${f}"; done
  logger -t asgard-services -p daemon.warning "${1}: ${2}; report: ${out}"
}

mkdir -p "${STATE}"
echo "${CHECKS}" | while IFS='|' read -r unit ask; do
  problem=""
  case "$(systemctl is-active "${unit}" 2>/dev/null)" in
    active)
      timeout -k 2 "${WAIT}" ${ask} >/dev/null 2>&1
      [ $? = 124 ] && problem="running, but '${ask}' got no answer in ${WAIT} s"
      ;;
    failed)
      problem="failed, and systemd stopped restarting it"
      ;;
  esac   # not running (a socket-started server not needed yet, Bluetooth off): nothing to ask
  if [ -n "${problem}" ] && [ ! -e "${STATE}/${unit}" ]; then
    : >"${STATE}/${unit}"
    report "${unit}" "${problem}"
  elif [ -z "${problem}" ] && [ -e "${STATE}/${unit}" ]; then
    rm -f "${STATE}/${unit}"
    logger -t asgard-services -p daemon.notice "${unit}: answers again"
  fi
done
exit 0
