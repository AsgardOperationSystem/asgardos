#!/bin/bash
# Runs a PC app Home starts (its .desktop Exec line) in a scope of its own in games.slice, as runemu.sh's game_scope does
# for emulators (GAME-12). There systemd-oomd kills it when memory runs out (games.slice: ManagedOOMMemoryPressure=kill),
# and the rest of the Thor (Home, sway, the network) keeps running. Outside it, a game that filled the memory froze the
# whole Thor: Longshot's GPU-shared memory can't be swapped out, so Linux evicted everything else's pages instead, and
# nothing was killed because memory never quite ran out (2026-12-15, a hard reset). Sleep freezes the slice with the game.
# Usage: asgard-game-scope.sh <description> <shell command>. Exit code: the command's; 250 if it was killed for memory.
# SYSTEMD_DIR and CGROUP_DIR override /run/systemd/system and /sys/fs/cgroup, for the test.
desc=$1 cmd=$2
[ -d "${SYSTEMD_DIR:-/run/systemd/system}" ] || exec /bin/sh -c "${cmd}"   # no systemd: as before, in Home's own cgroup
unit="game-$$"
kills() {
    local k
    k=$(awk '$1 == "oom_kill" {print $2}' "${CGROUP_DIR:-/sys/fs/cgroup}/games.slice/memory.events" 2>/dev/null)
    echo "${k:-0}"
}
systemctl reset-failed "${unit}.scope" 2>/dev/null
systemctl thaw games.slice 2>/dev/null
before=$(kills)
start=$(date +%s)
(
    echo 500 >/proc/self/oom_score_adj 2>/dev/null   # the kernel's own OOM killer, too, takes the game before Home
    exec systemd-run --scope --quiet --expand-environment=no --slice=games.slice --unit="${unit}" \
        --description="PC: ${desc}" -p StopPropagatedFrom=essway.service \
        -p TimeoutStopSec=5s -p TasksMax=infinity -p OOMPolicy=continue -- /bin/sh -c "${cmd}"
)
rc=$?
systemctl stop "${unit}.scope" 2>/dev/null   # helpers the app left behind
# SIGKILL is Home's Quit, or a memory kill: the kernel's in the slice (its oom_kill count), or systemd-oomd's. oomd says so
# under its own tag ("Marked /games.slice/game-N.scope for killing due to ...", its swap rule on a Thor, 2026-12-15);
# some versions also have systemd log "game-N.scope: systemd-oomd killed ..." (what runemu.sh looks for).
if [ "${rc}" = 137 ]; then
    if [ "$(kills)" != "${before}" ] ||
        journalctl -q -o cat -t systemd-oomd -t systemd --since "@${start}" 2>/dev/null |
        grep -qF -e "/games.slice/${unit}.scope for killing" -e "${unit}.scope: systemd-oomd killed"; then
        echo "asgard-game-scope: ${desc} was closed because the Thor ran out of memory" >&2
        rc=250
    fi
fi
systemctl reset-failed "${unit}.scope" 2>/dev/null
exit "${rc}"
