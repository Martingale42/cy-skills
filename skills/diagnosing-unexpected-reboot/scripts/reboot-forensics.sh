#!/usr/bin/env bash
#
# reboot-forensics.sh — read-only evidence sweep for an unexplained reboot.
#
# Usage:
#   ./reboot-forensics.sh              # investigate the boot before the current one
#   ./reboot-forensics.sh -2           # investigate an older boot
#   ./reboot-forensics.sh -1 30        # widen the "near death" window to 30 min
#
# Read-only, and works without root. Sections needing privileges say so and are
# skipped rather than failing.
#
# Every probe is anchored to the death time. A hit far from that moment is not
# evidence — it is background noise from days earlier, and is reported as such.
#
# Exit status is always 0: this gathers evidence, it does not judge.

set -uo pipefail

BOOT="${1:--1}"
[[ "$BOOT" =~ ^-?[0-9]+$ ]] || BOOT="-1"
WINDOW="${2:-15}"

have() { command -v "$1" >/dev/null 2>&1; }
hr()   { printf '\n\033[1m== %s\033[0m\n' "$*"; }
note() { printf '   %s\n' "$*"; }
jb()   { journalctl -b "$BOOT" "$@" --no-pager 2>/dev/null; }

# --- anchors ---------------------------------------------------------------
DEATH=$(jb -o short-iso | tail -1 | awk '{print $1}')
[ -z "$DEATH" ] && { echo "boot $BOOT has no journal; nothing to investigate" >&2; exit 0; }
DEATH_S=$(date -d "$DEATH" '+%Y-%m-%d %H:%M:%S' 2>/dev/null)
WSTART=$(date -d "$DEATH -${WINDOW} min" '+%Y-%m-%d %H:%M:%S' 2>/dev/null)
NEXT=$((BOOT + 1))
NEXTBOOT=$(journalctl -b "$NEXT" -o short-iso --no-pager 2>/dev/null | head -1 | awk '{print $1}')
UNTIL_UTC=$(date -u -d "${NEXTBOOT:-$DEATH}" '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null)

note "investigating boot $BOOT"
note "journald last entry : $DEATH_S   <-- LOWER BOUND, see section 1"
note "next boot started   : ${NEXTBOOT:-<none>}"
note "near-death window   : $WSTART .. $DEATH_S"

# ---------------------------------------------------------------------------
hr "0. BOOT TABLE — which boots ended cleanly"
# A clean shutdown always writes a shutdown sequence. Baseline EVERY boot:
# "only this one lacks it" is far stronger than "this one lacks it".
CLEAN_RE='systemd-shutdown|Reached target (Power-Off|Reboot)|System is (powering down|rebooting)|Powering off'
CUR=$(journalctl --list-boots --no-pager 2>/dev/null | tail -1 | awk '{print $1}')
printf '   %-5s %-22s %-22s %s\n' BOOT START END VERDICT
journalctl --list-boots --no-pager 2>/dev/null | awk '{print $1}' | tail -20 | while read -r b; do
  s=$(journalctl -b "$b" -o short-iso --no-pager 2>/dev/null | head -1 | awk '{print $1}')
  e=$(journalctl -b "$b" -o short-iso --no-pager 2>/dev/null | tail -1 | awk '{print $1}')
  if [ "$b" = "$CUR" ]; then v="(still running)"
  elif journalctl -b "$b" --no-pager 2>/dev/null | tail -80 | grep -qE "$CLEAN_RE"; then v="clean"
  else v="UNCLEAN  <-- no shutdown sequence"; fi
  printf '   %-5s %-22s %-22s %s\n' "$b" "${s:0:19}" "${e:0:19}" "$v"
done

# ---------------------------------------------------------------------------
hr "1. TIME OF DEATH — journald under-reports it"
# systemd-journald defaults to SyncIntervalSec=5m; on a hard stop the last
# entries never reach disk. Cross-check sources on other flush paths and take
# the LATEST timestamp across all of them.
note "journald            : $DEATH_S   (lower bound)"
for f in /var/log/syslog /var/log/kern.log; do
  if [ ! -r "$f" ]; then note "rsyslog $f : unreadable (need group 'adm')"; continue; fi
  # The boundary line is padded with NUL bytes: the inode size was committed but
  # the data pages never reached disk. That line IS the fingerprint of a hard
  # stop, and the line before it is the last thing rsyslog actually flushed.
  nl=$(grep -aPn '\x00' "$f" 2>/dev/null | head -1 | cut -d: -f1)
  if [ -n "$nl" ] && [ "$nl" -gt 1 ]; then
    note "rsyslog $(basename "$f") : $(sed -n "$((nl-1))p" "$f" | tr -d '\0' | cut -c1-15)"
    note "     ^ NUL padding at line $nl -> unflushed page cache -> hard stop"
  else
    note "rsyslog $(basename "$f") : no NUL boundary found (log may have rotated)"
  fi
done
if have docker && docker ps -q >/dev/null 2>&1 && [ -n "$UNTIL_UTC" ]; then
  for c in $(docker ps --format '{{.Names}}' 2>/dev/null | head -10); do
    # NOTE: --tail cannot be combined with --until (docker returns nothing).
    t=$(docker logs -t --until "$UNTIL_UTC" "$c" 2>/dev/null | tail -1 \
        | grep -oE '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]+')
    [ -n "$t" ] && note "docker $c : $t UTC ($(date -d "${t}Z" '+%H:%M:%S' 2>/dev/null) local)"
  done
fi
note "-> Death time = the LATEST of the above. Quote that, never the journald line."

# ---------------------------------------------------------------------------
hr "2. WAS IT UNCLEAN — filesystem evidence"
journalctl -b "$NEXT" -k --no-pager 2>/dev/null \
  | grep -iE "Starting recovery|recovering journal|orphan cleanup|needs journal recovery" \
  | head -5 | sed 's/^/   /'
note "(any line above = the filesystem was never unmounted -> hard stop confirmed)"

# ---------------------------------------------------------------------------
hr "3. ELIMINATE SOFTWARE CAUSES  (window: last ${WINDOW} min before death)"
# A hit outside the window is background noise, not a cause. Both are shown,
# clearly separated, so an old OOM never gets mistaken for the trigger.
probe() {
  local label="$1" re="$2" near old
  near=$(jb --since "$WSTART" | grep -iE "$re" | tail -3)
  old=$(jb | grep -iE "$re" | wc -l)
  if [ -n "$near" ]; then
    printf '   [HIT IN WINDOW] %s\n' "$label"; sed 's/^/        /' <<<"$near"
  elif [ "$old" -gt 0 ]; then
    printf '   [none in window] %-20s (%s older hit(s) this boot — noise, not cause)\n' "$label" "$old"
  else
    printf '   [none]           %s\n' "$label"
  fi
}
probe "kernel panic/oops"  "Kernel panic|Oops:|BUG: unable to handle|general protection fault.*kernel"
probe "machine check/MCE"  "mce: \[Hardware Error\]|Machine check events logged|EDAC.*(CE|UE) err"
probe "thermal trip"       "critical temp|thermal.*shutdown|Package temp above|temperature above threshold"
probe "OOM kill"           "Out of memory: Kill|oom-kill:"
probe "commanded reboot"   "systemd-shutdown|System is rebooting|System is powering down"
probe "sudo/su/pkexec"     "sudo\[|su\[[0-9]|pkexec"

note ""
note "watchdog       : $( [ -e /dev/watchdog ] && echo 'device present' || echo 'no /dev/watchdog' ) / $(grep -rhE '^ *RuntimeWatchdogSec' /etc/systemd/system.conf /etc/systemd/system.conf.d/ 2>/dev/null | head -1 || echo 'RuntimeWatchdogSec unset')"
sched=$(ls -A /run/systemd/shutdown/ 2>/dev/null | head -1)
note "scheduled off  : ${sched:-none}"
cronhits=$(grep -rlsE '\b(reboot|shutdown|poweroff|halt)\b' /etc/cron.d /etc/crontab /etc/cron.daily /etc/cron.hourly 2>/dev/null | tr '\n' ' ')
note "cron/timer     : ${cronhits:-none}"
note "apt auto-reboot: $(grep -rhE '^\s*Unattended-Upgrade::Automatic-Reboot\s' /etc/apt/apt.conf.d/ 2>/dev/null | head -1 || echo 'not enabled')"
note ""
note "running kernel : $(uname -r)"
for k in /boot/vmlinuz-*; do
  [ -e "$k" ] && note "  installed    : $(basename "$k")  $(stat -c %y "$k" 2>/dev/null | cut -c1-16)"
done
note "  ^ a newer installed kernel only means a reboot was PENDING. Compare its"
note "    install date to the death time before blaming an upgrade."

# ---------------------------------------------------------------------------
hr "4. COULD ANY DAEMON EVEN DO IT — privilege audit"
# An unprivileged agent/daemon cannot reboot the box. Check before suspecting one.
sudoers=$(grep -rhE 'NOPASSWD' /etc/sudoers /etc/sudoers.d/ 2>/dev/null | grep -v '^#')
note "passwordless sudo: ${sudoers:-none readable (needs root, or none configured)}"
note "evidence a user must type a password:"
journalctl --no-pager 2>/dev/null | grep -a "a password is required" | tail -2 | sed 's/^/     /'

# ---------------------------------------------------------------------------
hr "5. CONSOLE vs REMOTE — the PAM discriminator"
# pam_unix stamps three fields that separate a local console attempt from SSH:
#   service : gdm-password / login   vs  sshd
#   tty=    : /dev/ttyN              vs  ssh
#   rhost=  : empty                  vs  the client IP
# Exclude remote-desktop paths FIRST, or gdm-password does not imply local.
note "remote desktop packages:"
if have dpkg; then
  dpkg -l 2>/dev/null | awk '/^ii/{print $2}' \
    | grep -iE '^(xrdp|x2goserver|tigervnc.*server|tightvncserver|vino|gnome-remote-desktop)$' \
    | while read -r p; do
        en=$(systemctl is-enabled "$p" 2>/dev/null | head -1); ac=$(systemctl is-active "$p" 2>/dev/null | head -1)
        note "     $p  enabled=${en:-n/a}  active=${ac:-n/a}"
      done
  [ -z "$(dpkg -l 2>/dev/null | awk '/^ii/{print $2}' | grep -iE '^(xrdp|x2goserver|tigervnc.*server|tightvncserver|vino|gnome-remote-desktop)$')" ] \
    && note "     (none installed)"
fi
note "XDMCP: $(grep -isA3 '\[xdmcp\]' /etc/gdm3/custom.conf 2>/dev/null | grep -ci 'Enable=true' | sed 's/^0$/not enabled/;s/^[1-9].*/ENABLED/')"
note ""
note "auth failures during this boot (read service / tty= / rhost=):"
jb | grep -aE "pam_unix\((gdm-password|login|sshd|xrdp-sesman):auth\): authentication failure" \
   | tail -6 | sed 's/^/     /'

# ---------------------------------------------------------------------------
hr "6. PHYSICAL PRESENCE"
# USB: count enumerations across the WHOLE boot. Once, never disconnected =
# someone plugged it in. Repeated = KVM switch or a flaky cable/dongle.
note "USB enumerations this boot (count  device):"
jb -k | grep -a "New USB device found" \
  | grep -oE 'idVendor=[0-9a-f]+, idProduct=[0-9a-f]+' | sort | uniq -c \
  | sed -e 's/idVendor=1d6b.*/& [root hub - ignore]/' -e 's/^/  /'
note "USB disconnects this boot: $(jb -k | grep -ac 'USB disconnect')"
note "  ^ 1 enumeration + 0 disconnects = plugged in and left. Repeated = KVM/flaky."
note ""
note "SysRq: kernel.sysrq = $(cat /proc/sys/kernel/sysrq 2>/dev/null)"
python3 - <<'PY' 2>/dev/null || true
v=int(open('/proc/sys/kernel/sysrq').read().strip())
bits={2:'console loglevel',4:'keyboard control',8:'process dump',16:'sync',
      32:'remount read-only',64:'signal processes',128:'REBOOT/POWEROFF',256:'nice RT'}
for b in sorted(bits):
    if v & b:
        print(f'        {b:4d}  {bits[b]}' + ('   <-- keyboard can hard-reset, no password' if b==128 else ''))
PY
note ""
note "logind power-key events (a SHORT press logs; a 4-second hold does not):"
jb | grep -aiE "Power key|Powering Off.*button" | tail -3 | sed 's/^/     /'

# ---------------------------------------------------------------------------
hr "7. EXTERNAL POWER — did the network gear stay up"
# Network hardware re-authenticating within seconds of link-up never lost power.
# That rules out a SUSTAINED outage. It does NOT rule out a brief sag: a 5 W ONT
# rides through what a loaded PSU may not.
journalctl -b "$NEXT" --no-pager -o short-precise 2>/dev/null \
  | grep -aiE "Link is Up|PAP authentication|CHAP authentication|DHCPACK|Login ok" \
  | head -5 | sed 's/^/     /'
note "UPS monitoring packages: $(dpkg -l 2>/dev/null | grep -cE '^ii +(apcupsd|nut-server|nut-client|powerpanel)')"

# ---------------------------------------------------------------------------
hr "8. WORKLOAD AT THE MOMENT OF DEATH"
note "App logs often outlive the journal — read them around the death time."
have nvidia-smi && nvidia-smi --query-gpu=index,name,power.draw,power.limit,utilization.gpu \
  --format=csv 2>/dev/null | sed 's/^/     /'
note "(A flat CPU graph does NOT exonerate power: GPU transients are invisible to it.)"

# ---------------------------------------------------------------------------
hr "WHAT THIS SWEEP CANNOT TELL YOU"
cat <<'EOF'
   A power cut, a reset button, a 4-second power-button hold and Alt+SysRq+B
   all produce an IDENTICAL log signature: last line mid-sentence, NUL padding,
   filesystem recovery, no shutdown sequence.

   Logs establish THAT the machine lost power or was reset.
   They cannot establish WHY. Cable, socket, breaker, PSU, or someone's knee
   are indistinguishable from inside the box.

   Grade every claim before reporting:
     verified / strong inference / consistent-but-not-evidence
   Then ask a human who was near the machine. That is the last step, not a
   fallback — for the external causes it is the ONLY step that can succeed.
EOF
exit 0
