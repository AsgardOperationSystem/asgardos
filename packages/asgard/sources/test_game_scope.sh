#!/bin/sh
# spec: GAME-12
# asgard-game-scope.sh with fake systemd-run, systemctl and journalctl: the app runs in a games.slice scope of its own,
# its exit code comes back, a memory kill (the slice's oom_kill count, or systemd-oomd's journal line for this scope)
# turns 137 into 250 while Home's own Quit stays 137, its leftovers' scope is stopped, and with no systemd it just runs.
set -e
T=$(mktemp -d)
trap 'rm -rf "${T}"' EXIT
S="$(cd "$(dirname "$0")" && pwd)/asgard-game-scope.sh"
mkdir -p "${T}/bin" "${T}/systemd" "${T}/cg/games.slice"
export SYSTEMD_DIR="${T}/systemd" CGROUP_DIR="${T}/cg" LOG="${T}/calls" PATH="${T}/bin:${PATH}"
cat >"${T}/bin/systemd-run" <<'EOF'
#!/bin/sh
echo "systemd-run $*" >>"${LOG}"
for a; do case "$a" in --unit=*) echo "${a#--unit=}" >"${LOG}.unit" ;; esac; done
while [ "$1" != "--" ]; do shift; done
shift
exec "$@"
EOF
printf '#!/bin/sh\necho "systemctl $*" >>"${LOG}"\n' >"${T}/bin/systemctl"
# systemd-oomd's kill, for the scope just run (OOMD=own: oomd's own line, as on a Thor; OOMD=own-systemd: systemd's form)
# or for another scope (OOMD=other)
cat >"${T}/bin/journalctl" <<'EOF'
#!/bin/sh
u=$(cat "${LOG}.unit")
case "${OOMD}" in
own) printf '%s\n' "Considered 1 cgroups for killing, top candidates were:" "	Path: /games.slice/${u}.scope" \
    "Marked /games.slice/${u}.scope for killing due to memory used (11710836736) / total (12001333248) and swap used (5837025280) / total (6442446848) being more than 90.00%" ;;
own-systemd) echo "${u}.scope: systemd-oomd killed 3 process(es) in this unit." ;;
other) printf '%s\n' "	Path: /games.slice/${u}.scope" "Marked /games.slice/game-1.scope for killing due to memory pressure" \
    "game-1.scope: systemd-oomd killed 3 process(es) in this unit." ;;
esac
EOF
chmod +x "${T}/bin/"*
events() { printf 'low 0\nhigh 0\nmax 0\noom 0\noom_kill %s\noom_group_kill 0\n' "$1" >"${T}/cg/games.slice/memory.events"; }
fail() { echo "FAIL: $*"; cat "${LOG}" 2>/dev/null; exit 1; }
run() { rm -f "${LOG}"; rc=0; bash "${S}" "Longshot.desktop" "$1" 2>"${T}/err" || rc=$?; }

# the command runs (a shell line, as Exec= has it) in games.slice, and its code comes back
events 3
run 'echo "$GAME_VAR" >"'"${T}"'/out"; exit 7'
[ "${rc}" = 7 ] || fail "rc ${rc}, want 7"
grep -q -- "--slice=games.slice" "${LOG}" || fail "not in games.slice"
grep -q -- "--unit=game-[0-9]" "${LOG}" || fail "no game-<pid> unit"
grep -q -- "--scope" "${LOG}" && grep -q -- "StopPropagatedFrom=essway.service" "${LOG}" || fail "not a scope stopped with Home"
grep -q -- "--description=PC: Longshot.desktop" "${LOG}" || fail "no description"
grep -q "^systemctl stop game-[0-9]*.scope" "${LOG}" || fail "its leftovers not stopped"
GAME_VAR=kept bash "${S}" x 'echo "$GAME_VAR" >"'"${T}"'/out"'
[ "$(cat "${T}/out")" = kept ] || fail "environment not passed on"

# Home's Quit (SIGKILL, nothing killed for memory) stays a clean 137
events 3
run 'kill -9 $$'
[ "${rc}" = 137 ] || fail "quit: rc ${rc}, want 137"
! grep -q "out of memory" "${T}/err" || fail "quit reported as memory: $(cat "${T}/err")"

# killed by the kernel in the slice: oom_kill went up
events 3
run 'printf "oom_kill 4\n" >"'"${T}"'/cg/games.slice/memory.events"; kill -9 $$'
[ "${rc}" = 250 ] || fail "kernel OOM: rc ${rc}, want 250"
grep -q "ran out of memory" "${T}/err" || fail "no message for the log"

# killed by systemd-oomd: its line for this very scope counts, another scope's doesn't
events 3
OOMD=other run 'kill -9 $$'
[ "${rc}" = 137 ] || fail "another scope's oomd kill counted: rc ${rc}"
OOMD=own run 'kill -9 $$'
[ "${rc}" = 250 ] || fail "oomd kill: rc ${rc}, want 250"
OOMD=own-systemd run 'kill -9 $$'
[ "${rc}" = 250 ] || fail "oomd kill, systemd's line: rc ${rc}, want 250"

# no systemd (an image without it, a desktop): the command just runs, nothing asks systemd
rm -rf "${SYSTEMD_DIR}" "${LOG}"
rc=0; bash "${S}" x 'exit 5' || rc=$?
[ "${rc}" = 5 ] || fail "no systemd: rc ${rc}, want 5"
[ ! -e "${LOG}" ] || fail "asked systemd without it"
echo ok
