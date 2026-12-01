---
name: diagnosing-unexpected-reboot
description: Find out why a machine rebooted or died with no warning. Use when a box came back up on its own, uptime reset unexpectedly, logs stop mid-sentence, or a service restarted because the host did.
---

# Diagnosing an Unexpected Reboot

Run `scripts/reboot-forensics.sh -1` first. It is read-only, needs no root, and
gathers every section below in one pass. Then read this file to interpret it.

The whole skill is one discipline: **an unexplained reboot is a chain of
eliminations, and the last link is a human.** Logs can prove the machine lost
power or was reset. No log can say why. Plan for the investigation to end in a
question, not a verdict.

## Phase 0 — Fix the timeline before theorising

**journald under-reports the time of death.** `SyncIntervalSec` defaults to 5
minutes, so on a hard stop the final entries never reach disk. Its last line is
a *lower bound*, never the death time. Quoting it as the death time will point
you at the wrong workload.

Cross-check sources that flush on different paths and take the **latest**:

| Source | Why it differs |
|---|---|
| `journalctl -b -1 \| tail -1` | 5-minute sync — earliest, least trustworthy |
| `/var/log/syslog`, `kern.log` | rsyslog writes immediately (still page-cached) |
| `docker logs -t --until <next-boot>` | daemon writes json-file on its own schedule |
| app logs (`~/…/logs/*.log`) | whatever the app's flush policy is |

`docker logs --tail N` returns nothing when combined with `--until`. Pipe to
`tail -1` instead.

Worked case: journald stopped at 20:34:59; a container log had a line at
20:35:12 — and *that* line named the workload at the moment of death.

## Phase 1 — Was it unclean, and is it new?

A clean shutdown always writes `systemd-shutdown` / `Reached target Power-Off`.
Absence of that in the boot you are investigating is weak on its own.

**Baseline every boot in the journal, not just this one.** "Nineteen prior boots
ended cleanly and only this one did not" is a different class of evidence from
"this boot ended abruptly". It converts a symptom into an anomaly.

Two more confirmations, both free:

- **Filesystem recovery on the next boot** — `XFS … Starting recovery`,
  `EXT4-fs … recovering journal`. The volume was never unmounted.
- **NUL padding at the boot boundary** in `/var/log/syslog` — the inode's size
  was committed but the data pages never reached disk. Find it with
  `grep -aPn '\x00'`; the line before it is the last thing actually flushed.

## Phase 2 — Eliminate software, with direct checks

This is where the method matters most.

> **Never infer a cause from a side effect when a direct check exists.**

"No shutdown sequence, therefore nobody ran `reboot`" is invalid. `reboot -f`,
`systemctl reboot -ff`, and `Alt+SysRq+B` all skip the shutdown sequence and
produce a log signature *identical* to a power cut. Check the command directly:

| Suspect | Direct check | Reads as |
|---|---|---|
| Commanded reboot | `sudo`/`su`/`pkexec` entries in the window | sudo logs **before** executing, so even `sudo reboot -f` leaves a line |
| Root schedule | `/etc/cron.*`, `systemctl list-timers`, `/run/systemd/shutdown/` | empty = nothing scheduled |
| A daemon or agent | what user does it run as; does that user have `NOPASSWD`? | an unprivileged process **cannot** reboot the box — eliminate it before suspecting it |
| Package upgrade | kernel file mtime vs death time; `Unattended-Upgrade::Automatic-Reboot` | a newer installed kernel only means a reboot was *pending* |
| Panic / OOM / MCE / thermal | kernel log **inside the window** | see below |
| Watchdog | `/dev/watchdog`, `RuntimeWatchdogSec` | absent = it cannot have fired |

**Anchor every probe to the death time.** A hit from three days earlier is
background noise. An OOM log from Tuesday is not why the box died on Sunday —
the script reports in-window and out-of-window hits separately for exactly this
reason.

## Phase 3 — What the logs genuinely cannot separate

Once software is eliminated, four causes remain, and they are **identical from
inside the machine**: last line mid-sentence, NUL padding, filesystem recovery,
no shutdown sequence.

- Power actually cut (cable, socket, breaker, PSU, brownout)
- Reset button
- Power button held ≥4 s (a *short* press goes through logind and **is** logged)
- `Alt+SysRq+B`

Check `kernel.sysrq`: bit 128 enables reboot from the keyboard with no password.
Ubuntu ships `176` (= 16+32+128) by default, so it is usually on.

Do not rank these from the logs. Narrow by *access*, next phase.

## Phase 4 — Console or remote: the PAM discriminator

`pam_unix` stamps three fields that settle it. Compare against an SSH failure
from the same machine rather than from memory:

| Field | Local console | SSH |
|---|---|---|
| service | `gdm-password:auth`, `login:auth` | `sshd:auth` |
| `tty=` | `/dev/tty1` | `ssh` |
| `rhost=` | **empty** | the client IP |

**Prerequisite:** exclude remote-desktop paths first — `xrdp` (its PAM service
is `xrdp-sesman`, not `gdm-password`), VNC, `gnome-remote-desktop`, XDMCP. If
one is active, `gdm-password` no longer implies someone was physically there.

## Phase 5 — Physical presence

**Count USB enumerations across the whole boot; never read a single event.**
One enumeration with no matching disconnect = a device was plugged in and left.
*Repeated* enumerations mean a KVM switch or a flaky cable, which produce an
identical single event and will fool you. Ignore `idVendor=1d6b` (root hubs).

A monitor `connected` line is **not** evidence — a DPMS wake looks the same.
Do not stack it alongside real evidence.

## Phase 6 — Workload at the moment of death

Read app logs around the corrected death time. Note that a flat CPU graph
exonerates nothing: GPU and transient power draw are invisible to it.

Useful, but this phase produces *context*, not causes. Resist the pull to
convert "it was busy" into "being busy killed it".

## Phase 7 — Grade, then ask

Label every claim before reporting:

- **verified** — read directly from a log
- **strong inference** — several independent eliminations point one way
- **consistent, but not evidence** — fits the story, proves nothing

Then ask whoever was near the machine. For the external causes this is not a
fallback, it is the **only** step that can succeed.

Worked case: seventeen days of clean uptime, one unclean stop, someone at the
physical console an hour earlier. The forensics were sound and the conclusion
was still going to be wrong — the actual cause was someone working beside the
machine who knocked the power cable out. Nothing on disk could have said so.

## Anti-patterns

1. **Inferring from a side effect when a direct check exists** (Phase 2).
2. **Asserting a hardware cause from a parameter you never read** — "the PSU
   tripped" is not a finding if you never checked its rating. Read the number or
   drop the claim.
3. **Quoting journald's last line as the time of death** (Phase 0).
4. **Treating one ambiguous event as evidence** (monitor connect, single USB
   enumeration).
5. **Stacking evidence of different strength as if equal.** Grade it (Phase 7).
6. **Recommending a fix for the cause you assumed.** A mitigation aimed at a
   retracted hypothesis is worse than none.

## Running without root

The sweep is designed to work unprivileged, which matters when an agent runs it.
What you lose, and the substitute:

| Needs root | Substitute |
|---|---|
| `/sys/fs/pstore` (firmware-saved panic) | absence of panic in the journal |
| `dmidecode` BIOS event log | boot-table baseline (Phase 1) |
| full `/etc/sudoers.d` | journal lines proving a user was asked for a password |
| PSU / VRM telemetry | none — say so instead of inferring |
