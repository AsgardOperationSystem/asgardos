#!/bin/sh
# spec: LOG-7
# asgard-services-check.sh with systemctl, the services' clients, journalctl and logger stubbed: a running service that
# doesn't answer, and one systemd gave up on, each leave one report with its threads' stacks and journal, and a warning;
# one that answers, or isn't running, leaves none; the next run doesn't report the same hang again; one that answers
# again says so; only the newest 10 reports stay.
set -e
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
H=$(dirname "$(readlink -f "$0")")
mkdir -p "$T/bin" "$T/proc/4242/task/4242" "$T/proc/4242/task/4243" "$T/proc/4242/fd"
# systemctl: each unit's state from $T/state.<unit>; pipewire-pulse's main PID is 4242
cat > "$T/bin/systemctl" <<EOF
#!/bin/sh
case "\$1" in
  is-active) cat "$T/state.\$2" 2>/dev/null || echo inactive ;;
  show) [ "\$5" = pipewire-pulse.service ] && echo 4242 || echo 0 ;;
  status) echo "status of \$5" ;;
esac
EOF
# the clients: they hang while $T/hang.<client> exists, else answer
for c in pactl pw-cli busctl nmcli wpctl; do
  printf '#!/bin/sh\n[ -e "%s/hang.%s" ] && exec sleep 30\necho fine\n' "$T" "$c" > "$T/bin/$c"
done
printf '#!/bin/sh\necho "journal: $*"\n' > "$T/bin/journalctl"
printf '#!/bin/sh\necho "$*" >> %s/logger\n' "$T" > "$T/bin/logger"
chmod +x "$T/bin/"*
printf 'Name:\tpipewire-pulse\nState:\tS (sleeping)\nThreads:\t2\n' > "$T/proc/4242/status"
for t in 4242 4243; do
  echo pipewire-pulse > "$T/proc/4242/task/$t/comm"; printf 'State:\tS (sleeping)\n' > "$T/proc/4242/task/$t/status"
  echo futex_wait_queue > "$T/proc/4242/task/$t/wchan"; echo "[<0>] futex_wait+0x10/0x20 (thread $t)" > "$T/proc/4242/task/$t/stack"
done
: > "$T/proc/4242/fd/0"; : > "$T/proc/4242/fd/1"
PATH="$T/bin:$PATH"; export PATH
export REPORTS="$T/reports" STATE="$T/run" PROC="$T/proc" WAIT=1
check() { sh "$H/asgard-services-check.sh"; }
reports() { ls "$T/reports" 2>/dev/null | wc -l; }
fail() { echo "FAIL: $*"; exit 1; }

# Everything running and answering, Bluetooth off: nothing.
for u in pipewire pipewire-pulse NetworkManager; do echo active > "$T/state.$u.service"; done
check
[ "$(reports)" = 0 ] && [ ! -e "$T/logger" ] || fail "a report while every service answers"

# PipeWire's PulseAudio server hangs: one report, with its threads, journal and PipeWire's view, and a warning.
: > "$T/hang.pactl"
check
[ "$(reports)" = 1 ] || fail "$(reports) reports for a hung pipewire-pulse"
R=$(ls "$T/reports"/*-pipewire-pulse.log) || fail "the report isn't named for the service"
grep -q "pipewire-pulse.service: running, but 'pactl info' got no answer in 1 s" "$R" || fail "what hung"
grep -q "status of pipewire-pulse.service" "$R" || fail "no status"
grep -q "Open files: 2" "$R" && grep -q "thread 4243 pipewire-pulse: S (sleeping), waiting in futex_wait_queue" "$R" \
  || { cat "$R"; fail "no threads"; }
grep -q "futex_wait+0x10/0x20 (thread 4242)" "$R" || fail "no kernel stack"
grep -q "journal: -b -u pipewire-pulse.service" "$R" && grep -q "journal: -b -n 200" "$R" || fail "no journal"
grep -q "== what PipeWire shows" "$R" || fail "no wpctl status"
grep -q "daemon.warning pipewire-pulse.service: running, but" "$T/logger" || fail "no warning to the journal"

# Still hung a minute later: no second report.
check
[ "$(reports)" = 1 ] || fail "the same hang reported again"

# It answers again: a line says so, and a later hang is a new report.
rm "$T/hang.pactl"; check
grep -q "daemon.notice pipewire-pulse.service: answers again" "$T/logger" || fail "no line when it answers again"
: > "$T/hang.pactl"; sleep 1; check
[ "$(reports)" = 2 ] || fail "a new hang after recovering isn't reported"
rm "$T/hang.pactl"

# A client that fails at once isn't a hang; a service not running isn't asked; one systemd gave up on is reported.
printf '#!/bin/sh\nexit 1\n' > "$T/bin/nmcli"
: > "$T/hang.busctl"                       # Bluetooth is off (inactive): never asked, so its hang can't show
echo failed > "$T/state.pipewire.service"
check
[ "$(reports)" = 3 ] || fail "$(reports) reports: expected one more, for the failed pipewire"
ls "$T/reports" | grep -q -- "-pipewire.log" || fail "no report for the failed unit"
grep -q "pipewire.service: failed, and systemd stopped restarting it" "$T/reports"/*-pipewire.log || fail "failed text"
! ls "$T/reports" | grep -q -e NetworkManager -e bluetooth || fail "a report for a quick error or a stopped service"

# The newest 10 stay.
i=10; while [ $i -lt 22 ]; do : > "$T/reports/old$i.log"; touch -d "2026-01-$i 12:00" "$T/reports/old$i.log"; i=$((i + 1)); done
echo failed > "$T/state.NetworkManager.service"
check
[ "$(reports)" = 10 ] || fail "$(reports) reports kept"
[ ! -e "$T/reports/old10.log" ] && ls "$T/reports" | grep -q -- "-NetworkManager.log" || fail "not the newest kept"
echo ok
