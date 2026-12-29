#!/usr/bin/env bash
# Codex-only installer for codex-dev-skills.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_BASE="${XDG_STATE_HOME:-$HOME/.local/state}"
STATE_DIR="$STATE_BASE/codex-dev-skills"
STATE_FILE="$STATE_DIR/installed.jsonl"
MANAGED_BACKUP_ROOT="$STATE_DIR/backups/v1"
TRANSACTION_LOCK_DIR=""
TRANSACTION_DATA_DIR=""
TRANSACTION_LOCK_HELD=0
TRANSACTION_APPLY_ACTIVE=0
PROFILE_STATE_FILE=""
DEFAULT_CODEX_LEGACY_SKILLS_DIR="$HOME/.codex/skills"
DEFAULT_CODEX_AGENTS_SKILLS_DIR="$HOME/.agents/skills"
DEFAULT_CODEX_TEMPLATES_DIR="$HOME/.codex/templates"
DEFAULT_CODEX_CUSTOM_AGENTS_DIR="$HOME/.codex/agents"
CODEX_DEV_SKILLS_TARGET="${CODEX_DEV_SKILLS_TARGET:-agents}"
CODEX_TEMPLATES_DIR="${CODEX_TEMPLATES_DIR:-$DEFAULT_CODEX_TEMPLATES_DIR}"
CODEX_CUSTOM_AGENTS_DIR="${CODEX_CUSTOM_AGENTS_DIR:-$DEFAULT_CODEX_CUSTOM_AGENTS_DIR}"
VERSION="0.51.1"
SOURCE_DIR="$ROOT_DIR"
PREVIOUS_SOURCE_DIR=""
MANAGED_PLAN=""
MANAGED_GROUPS=""
MANAGED_RECEIPT=""
MANAGED_ACTION="update"

case "$CODEX_DEV_SKILLS_TARGET" in
  legacy) DEFAULT_CODEX_SKILLS_DIR="$DEFAULT_CODEX_LEGACY_SKILLS_DIR" ;;
  agents) DEFAULT_CODEX_SKILLS_DIR="$DEFAULT_CODEX_AGENTS_SKILLS_DIR" ;;
  *)
    printf '[ERROR] CODEX_DEV_SKILLS_TARGET must be '\''legacy'\'' or '\''agents'\'': %s\n' "$CODEX_DEV_SKILLS_TARGET" >&2
    exit 1
    ;;
esac

CODEX_SKILLS_DIR="${CODEX_SKILLS_DIR:-$DEFAULT_CODEX_SKILLS_DIR}"

usage() {
  cat <<'USAGE'
Usage:
  ./install.sh list
  ./install.sh install <group>
  ./install.sh install --native
  ./install.sh update --native
  ./install.sh diff --native
  ./install.sh install --orchestrated
  ./install.sh update --orchestrated
  ./install.sh diff --orchestrated
  ./install.sh install --all
  ./install.sh update <group>
  ./install.sh update --all
  ./install.sh update <group> --force
  ./install.sh update --all --source /trusted/fixed-checkout
  ./install.sh update --all --previous-source /trusted/previous-checkout
  ./install.sh status
  ./install.sh diff <group>
  ./install.sh diff --all
  ./install.sh uninstall <group> --yes
  ./install.sh uninstall --all --yes

--native selects shared review gates, review and delivery for CLI or Desktop.
It does not select session adapters, Desktop aliases or custom agent profiles.
--orchestrated selects review and Desktop delivery with their dependencies,
including CLI handoff and Desktop aliases. It grants no runtime permissions.
Neither selector installs new custom agent profiles or supports uninstall.
Existing managed groups remain installed. Do not combine selectors.

Groups:
  shared-review-gates
  codex-review-workflow
  codex-delivery-workflow
  codex-cli-session-handoff
  desktop-delivery-workflow
  codex-agent-profiles (explicit opt-in; excluded from --all)

Targets:
  Codex skills:    ~/.agents/skills/<skill>/ by default
                   ~/.codex/skills/<skill>/ when CODEX_DEV_SKILLS_TARGET=legacy
  Codex templates: ~/.codex/templates/...
  Custom agents:   ~/.codex/agents/<profile>.toml by default
                   Set CODEX_CUSTOM_AGENTS_DIR=<trusted-project>/.codex/agents with
                   CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES for project adoption.

This installer never overwrites ~/.codex/AGENTS.md.
Custom CODEX_SKILLS_DIR / CODEX_TEMPLATES_DIR / CODEX_CUSTOM_AGENTS_DIR values require CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES.
Existing installs are never moved or removed automatically.
If the same skill exists in both standard discovery paths, resolve the duplicate
or use CODEX_DEV_SKILLS_TARGET=legacy to maintain an existing legacy install.
Managed skill installation, update and removal require a readable
`codex plugin list --json` installed array for this profile. Local plugins
require verifiable sources and installed caches without skill conflicts.
Preserve conflicting sources for inspection.
Status reports direct directory matches only and cannot prove uniqueness.
The codex-agent-profiles group is never installed by --all or codex-dev-skills.
Install/update accept --source. Legacy metadata-only receipts cannot prove
target ownership; --previous-source stops with a migration limitation.
Only reviewed source catalogs and exact Git payloads are supported. No download
or old source code execution occurs. Updates include every already-managed group.
Custom, unknown, and unmanaged content is preserved even with --force.
See docs/installer-source-integrity.md for receipt, downgrade and recovery limits.
USAGE
}

info() { printf '[INFO] %s\n' "$*"; }
ok() { printf '[OK] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
die() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }

absolute_path() {
  local path="$1"
  case "$path" in
    /*) printf '%s\n' "$path" ;;
    *) printf '%s\n' "$PWD/$path" ;;
  esac
}

reject_suspicious_relpath() {
  local rel="$1"
  [[ -n "$rel" ]] || die "Empty target path"
  case "$rel" in
    /*|~*|*\$*|*'..'*) die "Unsafe target path: $rel" ;;
  esac
}

reject_symlink_components() {
  local path component current
  local -a parts=()
  path="$(absolute_path "$1")"
  path="${path%/}"
  current=""
  IFS='/' read -r -a parts <<< "$path"
  for component in "${parts[@]}"; do
    [[ -z "$component" ]] && continue
    current="$current/$component"
    [[ -L "$current" ]] && die "Refusing symlink target component: $current"
  done
  return 0
}

reject_unsafe_parent_components() {
  local path parent component current
  local -a parts=()
  path="$(absolute_path "$1")"
  parent="$(dirname "${path%/}")"
  current=""
  IFS='/' read -r -a parts <<< "$parent"
  for component in "${parts[@]}"; do
    [[ -z "$component" ]] && continue
    current="$current/$component"
    [[ ! -L "$current" ]] || die "Refusing symlink path component: $current"
    if [[ -e "$current" && ! -d "$current" ]]; then
      die "Refusing non-directory path component: $current"
    fi
  done
}

validate_root_without_create() {
  local raw="$1" default_raw="$2" label="$3" abs default_abs real_abs
  abs="$(absolute_path "$raw")"
  default_abs="$(absolute_path "$default_raw")"
  reject_symlink_components "$abs"
  real_abs="$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$abs")" || return 1
  default_abs="$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$default_abs")" || return 1
  if [[ "$real_abs" != "$default_abs" ]]; then
    if [[ "${CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS:-}" != "YES" ]]; then
      die "$label override requires CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS=YES: $raw"
    fi
    reject_suspicious_root_path "$raw" "$label"
    reject_custom_root "$real_abs" "$label"
  fi
  if [[ -e "$real_abs" && ! -d "$real_abs" ]]; then
    die "$label target root is not a directory: $real_abs"
  fi
  printf '%s\n' "$real_abs"
}

canonicalize_root() {
  local raw="$1" default_raw="$2" label="$3" real_abs
  real_abs="$(validate_root_without_create "$raw" "$default_raw" "$label")" || return 1
  ensure_owned_safe_directory "$real_abs" "$label target root" || return 1
  printf '%s\n' "$real_abs"
}

reject_custom_root() {
  local abs="$1" label="$2" expected_base home_abs home_parent home_codex home_agents
  home_abs="$(absolute_path "$HOME")"
  home_parent="$(dirname "$home_abs")"
  home_codex="$home_abs/.codex"
  home_agents="$home_abs/.agents"
  case "$label" in
    CODEX_SKILLS_DIR) expected_base="skills" ;;
    CODEX_TEMPLATES_DIR) expected_base="templates" ;;
    CODEX_CUSTOM_AGENTS_DIR) expected_base="agents" ;;
    *) expected_base="" ;;
  esac
  case "$abs" in
    /|"$home_abs"|"$home_parent"|"$home_codex"|"$home_agents")
      die "$label custom root is too broad: $abs"
      ;;
  esac
  if [[ -n "$expected_base" && "$(basename "$abs")" != "$expected_base" ]]; then
    die "$label custom root must end with '$expected_base': $abs"
  fi
}

reject_suspicious_root_path() {
  local raw="$1" label="$2"
  [[ -n "$raw" ]] || die "$label custom root is empty"
  case "$raw" in
    ~*|*\$*|*'..'*) die "$label custom root contains unsafe path syntax: $raw" ;;
  esac
}

init_targets() {
  CODEX_SKILLS_DIR="$(canonicalize_root "$CODEX_SKILLS_DIR" "$DEFAULT_CODEX_SKILLS_DIR" "CODEX_SKILLS_DIR")" || return 1
  CODEX_TEMPLATES_DIR="$(canonicalize_root "$CODEX_TEMPLATES_DIR" "$DEFAULT_CODEX_TEMPLATES_DIR" "CODEX_TEMPLATES_DIR")" || return 1
}

preflight_targets() {
  CODEX_SKILLS_DIR="$(validate_root_without_create "$CODEX_SKILLS_DIR" "$DEFAULT_CODEX_SKILLS_DIR" "CODEX_SKILLS_DIR")" || return 1
  CODEX_TEMPLATES_DIR="$(validate_root_without_create "$CODEX_TEMPLATES_DIR" "$DEFAULT_CODEX_TEMPLATES_DIR" "CODEX_TEMPLATES_DIR")" || return 1
}

init_agent_target() {
  CODEX_CUSTOM_AGENTS_DIR="$(canonicalize_root "$CODEX_CUSTOM_AGENTS_DIR" "$DEFAULT_CODEX_CUSTOM_AGENTS_DIR" "CODEX_CUSTOM_AGENTS_DIR")" || return 1
  PROFILE_STATE_FILE="$STATE_DIR/agent-profile-$(python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$CODEX_CUSTOM_AGENTS_DIR").tsv"
}

preflight_agent_target() {
  CODEX_CUSTOM_AGENTS_DIR="$(validate_root_without_create "$CODEX_CUSTOM_AGENTS_DIR" "$DEFAULT_CODEX_CUSTOM_AGENTS_DIR" "CODEX_CUSTOM_AGENTS_DIR")" || return 1
  PROFILE_STATE_FILE="$STATE_DIR/agent-profile-$(python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$CODEX_CUSTOM_AGENTS_DIR").tsv"
}

alternate_standard_skills_root() {
  case "$CODEX_SKILLS_DIR" in
    "$DEFAULT_CODEX_AGENTS_SKILLS_DIR") printf '%s\n' "$DEFAULT_CODEX_LEGACY_SKILLS_DIR" ;;
    "$DEFAULT_CODEX_LEGACY_SKILLS_DIR") printf '%s\n' "$DEFAULT_CODEX_AGENTS_SKILLS_DIR" ;;
    *) return 1 ;;
  esac
}

preflight_cross_root_skill_collisions() {
  local requested="$1" alternate group skill collision=0
  alternate="$(alternate_standard_skills_root)" || return 0
  for group in $(expand_groups "$requested"); do
    for skill in $(group_skills "$group"); do
      if [[ -e "$alternate/$skill" || -L "$alternate/$skill" ]]; then
        warn "skill '$skill' also exists in alternate discovery root: $alternate/$skill"
        collision=1
      fi
    done
  done
  if [[ "$collision" -eq 1 ]]; then
    die "Refusing to create duplicate skill discovery entries across ~/.agents/skills and ~/.codex/skills. Existing installs are not moved or removed automatically."
  fi
}

resolve_codex_cli() {
  local candidate="${CODEX_CLI:-}" resolved
  if [[ -z "$candidate" ]]; then
    candidate="$(command -v codex 2>/dev/null || true)"
  fi
  [[ -n "$candidate" ]] || return 1
  case "$candidate" in
    /*) ;;
    *) warn "Ignoring non-absolute CODEX_CLI path: $candidate"; return 1 ;;
  esac
  resolved="$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$candidate")" || return 1
  [[ "$resolved" == /* && -f "$resolved" && -x "$resolved" ]] || {
    warn "Ignoring unsafe or unavailable Codex CLI executable: $candidate"
    return 1
  }
  printf '%s\n' "$resolved"
}

preflight_plugin_distribution_collision() {
  local codex_cli snapshot
  codex_cli="$(resolve_codex_cli)" || {
    warn "Cannot verify plugin inventory. Select a supported Codex CLI with CODEX_CLI."
    return 1
  }
  if ! snapshot="$("$codex_cli" plugin list --json 2>/dev/null | python3 "$ROOT_DIR/scripts/installer-inventory.py" plugins)"; then
    warn "Cannot establish a unique skill distribution. Check the active Codex plugin list."
    return 1
  fi
  if [[ ! "$snapshot" =~ ^[0-9a-f]{64}$ || ( -n "$PLUGIN_SNAPSHOT" && "$PLUGIN_SNAPSHOT" != "$snapshot" ) ]]; then
    warn "Plugin skill inventory changed during transaction. Preserve sources and inspect."
    return 1
  fi
  PLUGIN_SNAPSHOT="$snapshot"
}

report_cross_root_skill_collisions() {
  local alternate group skill seen="" found=0
  alternate="$(alternate_standard_skills_root)" || {
    printf 'Cross-target skill collisions: not checked for custom skills target\n'
    return
  }
  for group in $(all_groups); do
    for skill in $(group_skills "$group"); do
      case " $seen " in *" $skill "*) continue ;; esac
      seen="$seen $skill"
      if [[ -e "$alternate/$skill" || -L "$alternate/$skill" ]]; then
        if [[ -e "$CODEX_SKILLS_DIR/$skill" || -L "$CODEX_SKILLS_DIR/$skill" ]]; then
          printf 'Cross-target skill collision: %s\n' "$skill"
        else
          printf 'Alternate-root managed skill detected: %s\n' "$skill"
        fi
        found=1
      fi
    done
  done
  [[ "$found" -eq 1 ]] || printf 'Alternate-root managed skills: none detected\n'
}

safe_path_under_root() {
  local root="$1" rel="$2" path
  reject_suspicious_relpath "$rel"
  path="$root/$rel"
  reject_symlink_components "$path"
  reject_unsafe_parent_components "$path"
  printf '%s\n' "$path"
}

path_is_within() {
  local path="${1%/}" root="${2%/}"
  [[ "$path" == "$root" || "$path" == "$root/"* ]]
}

sha256_text() {
  python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$1"
}

report_backup_collision() {
  warn "Backup collision for installed artifact: $1 (managed slot: $2)"
  warn "Preserve the existing backup and inspect both versions. See docs/troubleshooting.md (Managed backup collisions); --force does not overwrite backups."
}

safe_backup_path() {
  local target_root="$1" kind="$2" rel="$3" backup_root digest backup
  reject_suspicious_relpath "$rel"
  digest="$(sha256_text "$target_root")" || return 1
  [[ -n "$TRANSACTION_DATA_DIR" ]] || die "Missing transaction recovery directory"
  backup_root="$TRANSACTION_DATA_DIR/originals/$digest/$kind"
  backup="$backup_root/$rel.bak"
  reject_symlink_components "$backup"
  reject_unsafe_parent_components "$backup"
  path_is_within "$backup" "$backup_root" || die "Managed backup path escapes its artifact root: $backup"
  if [[ -e "$backup" || -L "$backup" ]]; then
    report_backup_collision "$target_root/$rel" "$backup"
    die "Refusing to overwrite existing managed backup path: $backup"
  fi
  printf '%s\n' "$backup"
}

# Check the directories needed for one operation in order. Do not reuse
# observations, even when a directory occurs twice in the same request.
validate_mutable_directory_chain() {
  python3 - "$@" <<'PY'
import os
import stat
import sys


def validate_chain(path, label):
    path = os.path.abspath(path)
    current = os.path.sep
    for component in path.split(os.path.sep):
        if not component:
            continue
        current = os.path.join(current, component)
        st = os.lstat(current)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            print(f"[ERROR] {label} has an unsafe intermediate component: {current}", file=sys.stderr)
            raise SystemExit(1)
        mode = stat.S_IMODE(st.st_mode)
        trusted_sticky_root = st.st_uid == 0 and bool(mode & stat.S_ISVTX)
        if st.st_uid not in (0, os.getuid()):
            print(f"[ERROR] {label} has an untrusted owner on intermediate component: {current}", file=sys.stderr)
            print(f"[INFO] Visible owner UID={st.st_uid}; current UID={os.getuid()}; mode={mode:04o}.", file=sys.stderr)
            if sys.platform.startswith("linux"):
                try:
                    with open("/proc/self/uid_map", encoding="ascii") as mapping_file:
                        mapping = mapping_file.read(4097)
                    if len(mapping) > 4096:
                        mapping = mapping[:4096]
                        mapping = mapping[:mapping.rfind("\n")] if "\n" in mapping else ""
                        print("[INFO] UID mapping diagnostic truncated to complete rows within 4096 bytes; run cat /proc/self/uid_map in this namespace for the full mapping.", file=sys.stderr)
                    print(f"[INFO] /proc/self/uid_map (inside outside length): {mapping.strip()!r}", file=sys.stderr)
                except (OSError, UnicodeError) as exc:
                    print(f"[INFO] UID mapping unavailable: {exc}", file=sys.stderr)
                try:
                    with open("/proc/sys/kernel/overflowuid", encoding="ascii") as overflow_file:
                        overflow_uid = int(overflow_file.read(32).strip())
                    print(f"[INFO] Kernel overflow UID={overflow_uid}.", file=sys.stderr)
                    if st.st_uid == overflow_uid:
                        print("[INFO] This UID may represent an unmapped owner; it does not prove the host owner or establish trust.", file=sys.stderr)
                except (OSError, UnicodeError, ValueError) as exc:
                    print(f"[INFO] Overflow UID unavailable: {exc}", file=sys.stderr)
                print("[INFO] Compare id -u, stat and /proc/self/uid_map in a trusted host shell and this namespace. Retry writes only through an authorized host context after verifying ownership; do not chmod/chown host ancestors to resolve UID mapping.", file=sys.stderr)
            raise SystemExit(1)
        if mode & 0o022 and not trusted_sticky_root:
            print(f"[ERROR] {label} has a group/world-writable intermediate component: {current}", file=sys.stderr)
            raise SystemExit(1)


def validate_owned(path, label):
    if not os.path.isdir(path) or os.path.islink(path):
        raise SystemExit(f"[ERROR] {label} is not a safe directory: {path}")
    st = os.stat(path, follow_symlinks=False)
    if st.st_uid != os.getuid():
        print(f"[ERROR] {label} is not owned by the current user: {path}", file=sys.stderr)
        raise SystemExit(1)
    if stat.S_IMODE(st.st_mode) & 0o022:
        print(f"[ERROR] {label} is group/world writable: {path}", file=sys.stderr)
        raise SystemExit(1)


def ensure(path, label):
    # Retain lexical ancestor checks before abspath can collapse components.
    components = [part for part in path.split("/") if part]
    current = ""
    for part in components:
        current += "/" + part
        if os.path.islink(current):
            raise SystemExit(f"[ERROR] Refusing symlink target component: {current}")
    current = ""
    for part in components[:-1]:
        current += "/" + part
        if os.path.islink(current):
            raise SystemExit(f"[ERROR] Refusing symlink path component: {current}")
        if os.path.exists(current) and not os.path.isdir(current):
            raise SystemExit(f"[ERROR] Refusing non-directory path component: {current}")
    missing = []
    ancestor = path
    while not os.path.exists(ancestor) and not os.path.islink(ancestor):
        parent, component = os.path.split(ancestor.rstrip("/"))
        if not component or not parent:
            raise SystemExit(f"[ERROR] {label} is not a safe directory: {ancestor}")
        if component != ".":
            missing.append(component)
        ancestor = parent
    validate_chain(ancestor, label + " existing ancestor")
    current = ancestor
    for part in reversed(missing):
        current += "/" + part
        # Retain mkdir diagnostics and the private creation mask in its child.
        mask = os.umask(0o077)
        try:
            if os.spawnvp(os.P_WAIT, "mkdir", ["mkdir", "-m", "700", current]):
                raise SystemExit(1)
        finally:
            os.umask(mask)
        validate_chain(current, label + " created path")
        validate_owned(current, label + " created directory")
    validate_chain(path, label)
    validate_owned(path, label)


if len(sys.argv) == 3 and sys.argv[1] != "--ensure":
    validate_chain(*sys.argv[1:])
elif sys.argv[1] == "--ensure" and len(sys.argv) >= 4 and len(sys.argv) % 2 == 0:
    for index in range(2, len(sys.argv), 2):
        ensure(sys.argv[index], sys.argv[index + 1])
else:
    raise SystemExit("Invalid directory validation request")
PY
}

checked_validator() {
  ( "$@" )
}

ensure_owned_safe_directory() {
  local path
  path="$(absolute_path "$1")" || return 1
  validate_mutable_directory_chain --ensure "$path" "$2"
}

validate_existing_artifact() {
  local path="$1" expected="$2" label="$3"
  [[ ! -L "$path" ]] || die "Refusing symlink $label target: $path"
  [[ -e "$path" ]] || return 0
  case "$expected" in
    directory) [[ -d "$path" ]] || die "$label target is not a directory: $path" ;;
    file) [[ -f "$path" ]] || die "$label target is not a regular file: $path" ;;
    *) die "Internal error: unsupported artifact type: $expected" ;;
  esac
  python3 - "$path" "$label" <<'PY'
import os
import stat
import sys

path, label = sys.argv[1:]
st = os.stat(path, follow_symlinks=False)
if st.st_uid != os.getuid():
    print(f"[ERROR] {label} target is not owned by the current user: {path}", file=sys.stderr)
    raise SystemExit(1)
if stat.S_IMODE(st.st_mode) & 0o022:
    print(f"[ERROR] {label} target is group/world writable: {path}", file=sys.stderr)
    raise SystemExit(1)
if stat.S_ISREG(st.st_mode) and st.st_nlink != 1:
    print(f"[ERROR] {label} target is a multiply-linked regular file: {path}", file=sys.stderr)
    raise SystemExit(1)
if stat.S_ISDIR(st.st_mode):
    for root, dirs, files in os.walk(path, followlinks=False):
        for name in dirs + files:
            child = os.path.join(root, name)
            child_st = os.lstat(child)
            if stat.S_ISLNK(child_st.st_mode):
                print(f"[ERROR] {label} target tree contains a symlink: {child}", file=sys.stderr)
                raise SystemExit(1)
            if not (stat.S_ISDIR(child_st.st_mode) or stat.S_ISREG(child_st.st_mode)):
                print(f"[ERROR] {label} target tree contains a special file: {child}", file=sys.stderr)
                raise SystemExit(1)
            if child_st.st_uid != os.getuid():
                print(f"[ERROR] {label} target tree contains an entry not owned by the current user: {child}", file=sys.stderr)
                raise SystemExit(1)
            if stat.S_IMODE(child_st.st_mode) & 0o022:
                print(f"[ERROR] {label} target tree contains a group/world-writable entry: {child}", file=sys.stderr)
                raise SystemExit(1)
            if stat.S_ISREG(child_st.st_mode) and child_st.st_nlink != 1:
                print(f"[ERROR] {label} target tree contains a multiply-linked regular file: {child}", file=sys.stderr)
                raise SystemExit(1)
PY
}

validate_receipt_writable() {
  local path="$1" label="$2"
  python3 - "$path" "$label" <<'PY'
import os
import stat
import sys

path, label = sys.argv[1:]
st = os.stat(path, follow_symlinks=False)
if not stat.S_ISREG(st.st_mode):
    print(f"[ERROR] {label} is not a regular file: {path}", file=sys.stderr)
    raise SystemExit(1)
if not stat.S_IMODE(st.st_mode) & stat.S_IWUSR:
    print(f"[ERROR] {label} is not writable by its owner: {path}", file=sys.stderr)
    raise SystemExit(1)
protected_flags = 0
for flag_name in ("UF_IMMUTABLE", "UF_APPEND", "SF_IMMUTABLE", "SF_APPEND"):
    protected_flags |= getattr(stat, flag_name, 0)
if getattr(st, "st_flags", 0) & protected_flags:
    print(f"[ERROR] {label} has immutable or append-only file flags: {path}", file=sys.stderr)
    raise SystemExit(1)
flags = os.O_WRONLY | os.O_APPEND
if hasattr(os, "O_NOFOLLOW"):
    flags |= os.O_NOFOLLOW
try:
    fd = os.open(path, flags)
except OSError as exc:
    print(f"[ERROR] {label} cannot be opened for append: {path}: {exc}", file=sys.stderr)
    raise SystemExit(1)
try:
    opened = os.fstat(fd)
    if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (st.st_dev, st.st_ino):
        print(f"[ERROR] {label} changed during writable preflight: {path}", file=sys.stderr)
        raise SystemExit(1)
    if sys.platform.startswith("linux"):
        import ctypes
        import fcntl
        import struct

        # Linux UAPI: FS_IOC_GETFLAGS is _IOR('f', 1, long), using the
        # asm-generic ioctl layout; the encoded size follows the process ABI.
        long_size = ctypes.sizeof(ctypes.c_long)
        getflags_request = (2 << 30) | (ord("f") << 8) | 1 | (long_size << 16)
        raw_flags = bytearray(long_size)
        try:
            fcntl.ioctl(fd, getflags_request, raw_flags, True)
        except OSError as exc:
            # Unsupported filesystems and a mismatched ioctl ABI are not
            # distinguishable here, so neither can safely fall back.
            print(f"[ERROR] {label} file flags cannot be inspected: {path}: {exc}", file=sys.stderr)
            raise SystemExit(1)
        else:
            # The ioctl request encodes sizeof(long), but Linux writes the
            # unsigned-int payload into the first four bytes of that buffer.
            linux_flags = struct.unpack_from("=I", raw_flags)[0]
            # Linux UAPI linux/fs.h inode flags.
            fs_immutable_fl = 0x00000010
            fs_append_fl = 0x00000020
            if linux_flags & (fs_immutable_fl | fs_append_fl):
                print(f"[ERROR] {label} has immutable or append-only inode flags: {path}", file=sys.stderr)
                raise SystemExit(1)
finally:
    os.close(fd)
PY
}

validate_receipt_parent_writable() {
  local path="$1" label="$2"
  python3 - "$path" "$label" <<'PY'
import os
import stat
import sys

path, label = sys.argv[1:]
st = os.stat(path, follow_symlinks=False)
mode = stat.S_IMODE(st.st_mode)
if not stat.S_ISDIR(st.st_mode):
    print(f"[ERROR] {label} is not a directory: {path}", file=sys.stderr)
    raise SystemExit(1)
if not mode & stat.S_IWUSR or not mode & stat.S_IXUSR:
    print(f"[ERROR] {label} is not writable and searchable by its owner: {path}", file=sys.stderr)
    raise SystemExit(1)
PY
}

preflight_nonforce_receipt() {
  local path="$1" label="$2"
  checked_validator reject_symlink_components "$path" || return 1
  checked_validator reject_unsafe_parent_components "$path" || return 1
  path_is_within "$path" "$STATE_DIR" || die "$label escapes the installer state directory: $path"
  if [[ -e "$path" || -L "$path" ]]; then
    checked_validator validate_existing_artifact "$path" file "$label" || return 1
    checked_validator validate_receipt_writable "$path" "$label" || return 1
  fi
}

preflight_nonforce_state() {
  local requested="$1" group probe="" renamed_probe="" has_profiles=0
  ensure_owned_safe_directory "$STATE_DIR" "Installer state directory" || return 1
  checked_validator validate_receipt_parent_writable "$STATE_DIR" "Installer state directory" || return 1
  preflight_nonforce_receipt "$STATE_FILE" "installer state receipt" || return 1
  for group in $(expand_groups "$requested"); do
    if [[ "$group" == "codex-agent-profiles" ]]; then
      has_profiles=1
      break
    fi
  done
  if [[ "$has_profiles" -eq 1 ]]; then
    [[ -n "$PROFILE_STATE_FILE" ]] || die "Internal error: agent profile state receipt path was not initialized"
    preflight_nonforce_receipt "$PROFILE_STATE_FILE" "agent profile state receipt" || return 1
  fi
  probe="$(umask 077; mktemp "$STATE_DIR/.codex-dev-skills.state-preflight.XXXXXX")" || return 1
  if ! checked_validator validate_existing_artifact "$probe" file "installer state write probe"; then
    rm -f "$probe" || true
    return 1
  fi
  renamed_probe="$probe.renamed"
  if [[ -e "$renamed_probe" || -L "$renamed_probe" ]]; then
    rm -f "$probe" || true
    warn "Refusing occupied installer state rename probe path: $renamed_probe"
    return 1
  fi
  if ! mv "$probe" "$renamed_probe"; then
    rm -f "$probe" "$renamed_probe" || true
    return 1
  fi
  if ! checked_validator validate_existing_artifact "$renamed_probe" file "installer state rename probe"; then
    rm -f "$renamed_probe" || true
    return 1
  fi
  rm -f "$renamed_probe" || return 1
}

validate_source_artifact() {
  local path="$1" expected="$2" label="$3"
  [[ ! -L "$path" ]] || die "Source is a symlink for $label: $path"
  case "$expected" in
    directory) [[ -d "$path" ]] || die "Missing or unsafe source for $label: $path" ;;
    file) [[ -f "$path" ]] || die "Missing or unsafe source for $label: $path" ;;
  esac
  python3 - "$path" "$expected" "$label" <<'PY'
import os
import stat
import sys

path, expected, label = sys.argv[1:]
paths = [path]
if expected == "directory":
    for root, dirs, files in os.walk(path, followlinks=False):
        paths.extend(os.path.join(root, name) for name in dirs + files)
for candidate in paths:
    candidate_st = os.lstat(candidate)
    mode = candidate_st.st_mode
    if stat.S_ISLNK(mode):
        print(f"[ERROR] Source tree for {label} contains a symlink: {candidate}", file=sys.stderr)
        raise SystemExit(1)
    if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
        print(f"[ERROR] Source tree for {label} contains a special file: {candidate}", file=sys.stderr)
        raise SystemExit(1)
    if stat.S_ISREG(mode) and candidate_st.st_nlink != 1:
        print(f"[ERROR] Source tree for {label} contains a multiply-linked regular file: {candidate}", file=sys.stderr)
        raise SystemExit(1)
PY
}

validate_managed_backup_root() {
  local raw_root
  raw_root="$(absolute_path "$MANAGED_BACKUP_ROOT")"
  checked_validator reject_symlink_components "$raw_root" || return 1
  checked_validator reject_unsafe_parent_components "$raw_root" || return 1
  python3 - "$raw_root" "$STATE_DIR" "$HOME" "$CODEX_SKILLS_DIR" "$CODEX_TEMPLATES_DIR" "$CODEX_CUSTOM_AGENTS_DIR" \
    "$DEFAULT_CODEX_AGENTS_SKILLS_DIR" "$DEFAULT_CODEX_LEGACY_SKILLS_DIR" "$ROOT_DIR" "$SOURCE_DIR" "$PWD" <<'PY' || return 1
import os
import sys
from pathlib import Path

raw, state, home, skills, templates, profiles, agents, legacy, *contexts = sys.argv[1:]
# Resolve each original boundary in order before the separate discovery scan.
boundaries = [os.path.realpath(p).rstrip("\n") for p in
              (contexts[0], skills, templates, profiles, agents, legacy)]
staging = os.path.realpath(raw).rstrip("\n")
suffixes = (".agents/skills", ".agents/commands", ".codex/skills", ".codex/agents", ".codex/plugins",
            ".grok/skills", ".grok/commands", ".grok/plugins", ".grok/bundled/skills",
            ".claude/skills", ".claude/commands", ".claude/plugins", ".cursor/skills")
anchors = {Path(home)}
for context in contexts:
    path = Path(os.path.realpath(context))
    anchors.update((path, *path.parents))
protected = [os.path.realpath(anchor / suffix) for anchor in anchors for suffix in suffixes]
protected.extend(os.path.realpath(path) for path in (skills, templates, profiles))
protected.append(os.path.realpath("/etc/codex/skills"))
import runpy
skill_roots = runpy.run_path(str(Path(contexts[0]) / "scripts/installer-inventory.py"))["skill_roots"]
protected.extend(os.path.realpath(root) for root in skill_roots(Path(skills).resolve()))
# Inspect only direct discovery entries, including aliases into state. This is
# bounded known-root coverage, not a scan of arbitrary configured search paths.
aliases = []
for root in set(protected):
    directory = Path(root)
    if directory.is_dir():
        entries = list(directory.iterdir())
        if len(entries) > 10000:
            raise SystemExit(f"[ERROR] Too many discovery entries to check safely: {root}")
        aliases.extend(os.path.realpath(entry) for entry in entries if entry.is_symlink())
protected.extend(aliases)
for candidate in (os.path.realpath(staging), os.path.realpath(state)):
    for root in protected:
        if os.path.commonpath((candidate, root)) in (candidate, root):
            raise SystemExit(f"[ERROR] Installer state/staging overlaps a known discovery root: {candidate} and {root}")

def within(path, root):
    path = path[:-1] if path.endswith("/") else path
    root = root[:-1] if root.endswith("/") else root
    return path == root or path.startswith(root + "/")


for boundary in boundaries:
    if within(staging, boundary) or within(boundary, staging):
        raise SystemExit(f"[ERROR] Managed backup root overlaps a protected repository or target boundary: {raw} and {boundary}")
PY
  if [[ -e "$raw_root" && ! -d "$raw_root" ]]; then
    die "Managed backup root is not a directory: $raw_root"
  fi
  printf '%s\n' "$raw_root"
}

init_managed_backup_root() {
  local root state_base state backups
  root="$(validate_managed_backup_root)" || return 1
  state_base="$(absolute_path "$STATE_BASE")"
  state="$(absolute_path "$STATE_DIR")"
  backups="$(dirname "$root")"
  validate_mutable_directory_chain --ensure \
    "$state_base" "State base directory" "$state" "Installer state directory" \
    "$backups" "Managed backups directory" "$root" "Managed backup root" || return 1
  MANAGED_BACKUP_ROOT="$root"
}

release_transaction_lock() {
  [[ "$TRANSACTION_LOCK_HELD" -eq 1 ]] || return 0
  if ! rm -f "$TRANSACTION_LOCK_DIR/owner" || ! rmdir "$TRANSACTION_LOCK_DIR"; then
    warn "Failed to release managed backup transaction lock: $TRANSACTION_LOCK_DIR"
    return 1
  fi
  TRANSACTION_LOCK_HELD=0
  return 0
}

handle_transaction_signal() {
  local status="$1"
  trap '' INT HUP TERM
  if [[ "$TRANSACTION_APPLY_ACTIVE" -eq 1 ]]; then
    if [[ "${#RX_STATUS[@]}" -gt 0 ]]; then
      rollback_force_update_receipts "$(( ${#RX_STATUS[@]} - 1 ))" || true
    fi
    if [[ "${#TX_STATUS[@]}" -gt 0 ]]; then
      rollback_force_update_transaction "$(( ${#TX_STATUS[@]} - 1 ))" || true
    fi
  fi
  cleanup_transaction_staging || true
  cleanup_receipt_staging || true
  release_transaction_lock || true
  exit "$status"
}

acquire_transaction_lock() {
  init_managed_backup_root || return 1
  TRANSACTION_LOCK_DIR="$MANAGED_BACKUP_ROOT/.transaction.lock"
  if ! mkdir -m 700 "$TRANSACTION_LOCK_DIR"; then
    warn "Managed backup transaction lock already exists; inspect and remove it manually only after confirming no installer is active: $TRANSACTION_LOCK_DIR"
    return 1
  fi
  TRANSACTION_LOCK_HELD=1
  trap 'release_transaction_lock' EXIT
  trap 'handle_transaction_signal 130' INT
  trap 'handle_transaction_signal 129' HUP
  trap 'handle_transaction_signal 143' TERM
  if ! (umask 077; printf 'pid=%s\nstarted_at=%s\n' "$$" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$TRANSACTION_LOCK_DIR/owner"); then
    warn "Failed to record managed backup transaction lock ownership: $TRANSACTION_LOCK_DIR"
    release_transaction_lock || true
    return 1
  fi
  TRANSACTION_DATA_DIR="$(mktemp -d "$MANAGED_BACKUP_ROOT/transaction.XXXXXX")" || {
    release_transaction_lock || true
    return 1
  }
}

preflight_core_destination() {
  local requested="$1" group
  for group in $(expand_groups "$requested"); do
    if [[ "$group" == "shared-review-gates" ]]; then
      PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT_DIR/scripts/validate-core-contract-snapshot.py" \
        --root "$CODEX_TEMPLATES_DIR" --layout filesystem --preflight-destination >/dev/null || return 1
      return 0
    fi
  done
}

verify_installed_core() {
  local requested="$1" group
  if [[ -n "$MANAGED_PLAN" && " $MANAGED_GROUPS " != *" shared-review-gates "* ]]; then return 0; fi
  if [[ -n "$MANAGED_PLAN" && "$MANAGED_CORE" == 0 ]]; then
    return 0
  fi
  for group in $(expand_groups "$requested"); do
    if [[ "$group" == "shared-review-gates" ]]; then
      PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT_DIR/scripts/validate-core-contract-snapshot.py" \
        --root "$CODEX_TEMPLATES_DIR" --layout filesystem --allow-reviewed-history >/dev/null || return 1
      return 0
    fi
  done
}

preflight_filesystem_sync() {
  local action="$1" requested="$2" force="$3"
  local group skill rel target_rel src dst collision=0 backup
  for group in $(expand_groups "$requested"); do
    for skill in $(group_skills "$group"); do
      src="$ROOT_DIR/skills/$skill"
      [[ -d "$src" && ! -L "$src" ]] || die "Missing or unsafe skill source: skills/$skill"
      dst="$(safe_path_under_root "$CODEX_SKILLS_DIR" "$skill")" || return 1
      validate_existing_artifact "$dst" directory "skill $skill"
      if [[ -e "$dst" || -L "$dst" ]]; then
        if [[ ! -d "$dst" || -L "$dst" ]] ||
           ! diff -rq -x '__pycache__' -x '*.pyc' -x '.DS_Store' "$src" "$dst" >/dev/null 2>&1; then
          warn "existing skill differs from repository source: $dst"
          collision=1
          if [[ "$action" == "update" && "$force" -eq 1 ]]; then
            backup="$(safe_backup_path "$CODEX_SKILLS_DIR" skills "$skill")" || return 1
            [[ ! -e "$backup" && ! -L "$backup" ]] || die "Refusing to overwrite existing backup path: $backup"
          fi
        fi
      fi
    done
    for rel in $(group_templates "$group"); do
      target_rel="$(template_target "$rel")"
      src="$ROOT_DIR/$rel"
      [[ -f "$src" && ! -L "$src" ]] || die "Missing or unsafe template source: $rel"
      dst="$(safe_path_under_root "$CODEX_TEMPLATES_DIR" "$target_rel")" || return 1
      validate_existing_artifact "$dst" file "template $target_rel"
      if [[ -e "$dst" || -L "$dst" ]]; then
        if [[ ! -f "$dst" || -L "$dst" ]] || ! diff -q "$src" "$dst" >/dev/null 2>&1; then
          warn "existing template differs from repository source: $dst"
          collision=1
          if [[ "$action" == "update" && "$force" -eq 1 ]]; then
            backup="$(safe_backup_path "$CODEX_TEMPLATES_DIR" templates "$target_rel")" || return 1
            [[ ! -e "$backup" && ! -L "$backup" ]] || die "Refusing to overwrite existing backup path: $backup"
          fi
        fi
      fi
    done
  done
  if [[ "$collision" -eq 1 ]]; then
    if [[ "$action" == "install" ]]; then
      die "Refusing to overwrite differing installed or imported artifacts. Review the source, then use update --force only for a managed filesystem installation."
    fi
    if [[ "$force" -ne 1 ]]; then
      die "Refusing a partial update while installed artifacts differ. Review the source, then use update --force only for a managed filesystem installation."
    fi
  fi
}

all_groups() {
  printf '%s\n' \
    shared-review-gates \
    codex-review-workflow \
    codex-delivery-workflow \
    codex-cli-session-handoff \
    desktop-delivery-workflow \
    codex-agent-profiles
}

default_groups() {
  printf '%s\n' \
    shared-review-gates \
    codex-review-workflow \
    codex-delivery-workflow \
    codex-cli-session-handoff \
    desktop-delivery-workflow
}

group_exists() {
  case "$1" in
    shared-review-gates|codex-review-workflow|codex-delivery-workflow|codex-cli-session-handoff|desktop-delivery-workflow|codex-agent-profiles) return 0 ;;
    codex-dev-skills) return 0 ;;
    *) return 1 ;;
  esac
}

group_description() {
  case "$1" in
    shared-review-gates) echo "Shared review gates with safe identity mismatch diagnostics, lightweight requirements traceability, closure triage, safety policies, and reusable orchestration templates." ;;
    codex-review-workflow) echo "Routine and deep code, docs, and merge review workflows." ;;
    codex-delivery-workflow) echo "Shared loop engineering, planning, bounded implementation, docs update, and delegated delivery workflows." ;;
    codex-cli-session-handoff) echo "Native TUI, exec, and public stdio App Server task handoffs plus manual CLI session controls over the shared delivery workflow." ;;
    desktop-delivery-workflow) echo "Three active Codex Desktop entry/control-plane adapters plus deprecated shared-gate compatibility aliases." ;;
    codex-agent-profiles) echo "Opt-in Loop Engineering V2a custom-agent runtime profiles." ;;
    codex-dev-skills) echo "Alias for all groups." ;;
  esac
}

group_deps() {
  case "$1" in
    shared-review-gates) : ;;
    codex-review-workflow) echo "shared-review-gates" ;;
    codex-delivery-workflow) echo "shared-review-gates" ;;
    codex-cli-session-handoff) echo "shared-review-gates codex-delivery-workflow" ;;
    desktop-delivery-workflow) echo "shared-review-gates codex-delivery-workflow codex-cli-session-handoff" ;;
    codex-agent-profiles) echo "shared-review-gates codex-delivery-workflow" ;;
    codex-dev-skills) default_groups ;;
  esac
}

group_skills() {
  case "$1" in
    shared-review-gates)
      printf '%s\n' closure-triage task-continuation code-review-gate docs-review-gate merge-readiness-gate review-artifact-cleanup ;;
    codex-review-workflow)
      printf '%s\n' code-review code-review-deep docs-review merge-review merge-review-deep ;;
    codex-delivery-workflow)
      printf '%s\n' loop-engineering memory-audit memory-maintenance dev-retro planning milestone-continuation project-delivery project-orchestrator implementation-slice docs-update ;;
    codex-cli-session-handoff)
      printf '%s\n' cli-session-handoff ;;
    desktop-delivery-workflow)
      printf '%s\n' desktop-project-delivery desktop-thread-delegation desktop-sidebar-organization desktop-spec-plan-gate desktop-implementation-gate desktop-pr-merge-gate ;;
    codex-agent-profiles) : ;;
  esac
}

group_agent_profiles() {
  case "$1" in
    codex-agent-profiles)
      printf '%s\n' \
        agent-profiles/loop_v2a_mechanical_reader.toml \
        agent-profiles/loop_v2a_fast_explorer.toml \
        agent-profiles/loop_v2a_balanced_worker.toml \
        agent-profiles/loop_v2a_senior_worker.toml \
        agent-profiles/loop_v2a_advanced_worker.toml \
        agent-profiles/loop_v2a_routine_reviewer.toml \
        agent-profiles/loop_v2a_deep_reviewer.toml \
        agent-profiles/loop_v2a_exceptional_researcher.toml \
        agent-profiles/loop_v2a_security_reviewer.toml \
        agent-profiles/loop_v2a_astra_advanced_worker.toml \
        agent-profiles/loop_v2a_astra_deep_reviewer.toml \
        agent-profiles/loop_v2a_astra_security_reviewer.toml ;;
  esac
}

group_templates() {
  case "$1" in
    shared-review-gates)
      printf '%s\n' \
        docs/native-runtime-capabilities.md \
        policies/core-contract-loading.md \
        scripts/validate-core-contract-snapshot.py \
        vendor/engineering-workflow-core.lock.json \
        vendor/engineering-workflow-core/CHANGELOG.md \
        vendor/engineering-workflow-core/LICENSE \
        vendor/engineering-workflow-core/README.md \
        vendor/engineering-workflow-core/contracts/authorization-and-stops.md \
        vendor/engineering-workflow-core/contracts/exact-head-and-evidence.md \
        vendor/engineering-workflow-core/contracts/review-and-security.md \
        vendor/engineering-workflow-core/contracts/workflow.md \
        vendor/engineering-workflow-core/docs/architecture/dependency-inventory.md \
        vendor/engineering-workflow-core/docs/architecture/migration-plan.md \
        vendor/engineering-workflow-core/docs/architecture/project-split.md \
        vendor/engineering-workflow-core/docs/provenance/source-map.md \
        vendor/engineering-workflow-core/docs/provenance/upstream-notices.md \
        vendor/engineering-workflow-core/docs/releases/v0.1.0.md \
        vendor/engineering-workflow-core/docs/releases/v0.1.1.md \
        vendor/engineering-workflow-core/docs/companion/core-reading-guide.md \
        vendor/engineering-workflow-core/docs/companion/decision-cards.md \
        vendor/engineering-workflow-core/docs/companion/review-decisions.md \
        vendor/engineering-workflow-core/docs/maintenance/2026-10-31-consumer-feedback.md \
        vendor/engineering-workflow-core/docs/maintenance/issue-24-26-candidate.md \
        vendor/engineering-workflow-core/docs/releases/v0.2.0.md \
        vendor/engineering-workflow-core/docs/companion/remaining-feedback-cases.md \
        vendor/engineering-workflow-core/docs/maintenance/2026-11-01-remaining-feedback.md \
        vendor/engineering-workflow-core/docs/releases/v0.3.0.md \
        vendor/engineering-workflow-core/docs/maintenance/2026-11-04-issue-22-23-followup.md \
        vendor/engineering-workflow-core/docs/maintenance/issue-22-23-upstream-candidate.md \
        vendor/engineering-workflow-core/docs/releases/v0.4.0.md \
        vendor/engineering-workflow-core/docs/companion/plain-writing-examples.md \
        vendor/engineering-workflow-core/docs/releases/v0.4.1.md \
        vendor/engineering-workflow-core/contracts/writing.md \
        vendor/engineering-workflow-core/docs/architecture/original-writing-design.md \
        vendor/engineering-workflow-core/docs/releases/v0.5.0.md \
        policies/agent-delegation-policy.md \
        policies/code-mode-tool-orchestration-policy.md \
        policies/context-continuity-policy.md \
        policies/delivery-drift-control-policy.md \
        policies/exact-head-merge-review-contract.md \
        policies/github-exact-head-enforcement-profile.md \
        policies/github-control-plane-policy.md \
        policies/human-gate-policy.md \
        policies/model-selection-policy.md \
        policies/multi-agent-integration-policy.md \
        policies/project-agent-knowledge-policy.md \
        policies/projectspec-alignment-policy.md \
        policies/release-state-contract.md \
        policies/engineering-workflow-contract.md \
        scripts/verify-engineering-workflow.py \
        policies/reusable-workflow-contract.md \
        policies/reusable-workflow-details.md \
        policies/review-artifact-policy.md \
        policies/runtime-compatibility-policy.md \
        policies/security-review-escalation-policy.md \
        agent-profiles/loop_v2a_routine_reviewer.toml \
        agent-profiles/loop_v2a_deep_reviewer.toml \
        agent-profiles/loop_v2a_security_reviewer.toml \
        scripts/review_execution.py \
        scripts/validate-exact-head-merge-review.py \
        scripts/collect-exact-head-merge-readiness.py \
        templates/orchestration/agent-task-brief.template.md \
        templates/orchestration/agent-routing-integration.template.yaml \
        templates/orchestration/closure-triage-overlay.template.yaml \
        templates/orchestration/current-task-summary.template.md \
        templates/orchestration/context-continuity.template.yaml \
        templates/orchestration/implementation-plan.template.md \
        templates/orchestration/integration-review-report.template.md \
        templates/orchestration/next-session-prompt.template.md \
        templates/orchestration/orchestrator-gate-report.template.md \
        templates/orchestration/project-spec.template.md \
        templates/orchestration/task-continuation-report.template.md \
        templates/orchestration/task-manifest.template.yaml ;;
    codex-review-workflow)
      printf '%s\n' \
        templates/review/code-review-report.template.md \
        templates/review/merge-review-report.template.md \
        templates/review/review-follow-up.template.md \
        workflows/review-workflow.md \
        workflows/merge-readiness-workflow.md ;;
    codex-delivery-workflow)
      printf '%s\n' \
        docs/agent-qualification-autoload.md \
        docs/guides/local-model-mapping.md \
        templates/orchestration/loop-engineering-spec.template.md \
        templates/orchestration/loop-decision-input.template.yaml \
        templates/orchestration/loop-event.template.yaml \
        templates/orchestration/loop-handoff-prompt.template.md \
        templates/orchestration/loop-iteration-report.template.md \
        templates/orchestration/loop-state-ledger.template.yaml \
        templates/orchestration/task-claim-lease.template.yaml \
        templates/hooks/gitnexus-v2c-b/hooks.json.template \
        templates/hooks/gitnexus-v2c-b/config.json.template \
        workflows/implementation-workflow.md \
        workflows/loop-engineering-workflow.md ;;
    desktop-delivery-workflow)
      printf '%s\n' workflows/desktop-delivery-workflow.md ;;
  esac
}

template_target() {
  local rel="$1"
  case "$rel" in
    vendor/engineering-workflow-core.lock.json) printf '%s\n' "orchestration/core.lock.json" ;;
    vendor/engineering-workflow-core/*) printf '%s\n' "orchestration/core/${rel#vendor/engineering-workflow-core/}" ;;
    policies/*) printf '%s\n' "orchestration/$rel" ;;
    templates/*) printf '%s\n' "${rel#templates/}" ;;
    workflows/*) printf '%s\n' "$rel" ;;
    *) printf '%s\n' "$rel" ;;
  esac
}

ensure_group() {
  group_exists "$1" || die "Unknown group: $1. Run ./install.sh list."
}

expand_groups() {
  local requested="$1" seen="" result="" group dep
  if [[ "$requested" == "--all" || "$requested" == "codex-dev-skills" ]]; then
    requested="$(default_groups | tr '\n' ' ')"
  elif [[ "$requested" == "--native" ]]; then
    requested="codex-review-workflow codex-delivery-workflow"
  elif [[ "$requested" == "--orchestrated" ]]; then
    requested="codex-review-workflow desktop-delivery-workflow"
  fi
  for group in $requested; do
    ensure_group "$group"
    for dep in $(group_deps "$group"); do
      case " $seen " in *" $dep "*) ;; *) seen="$seen $dep"; result="$result $dep" ;; esac
    done
    case " $seen " in *" $group "*) ;; *) seen="$seen $group"; result="$result $group" ;; esac
  done
  printf '%s\n' $result
}

selected_uninstall_groups() {
  local requested="$1"
  if [[ "$requested" == "--all" || "$requested" == "codex-dev-skills" ]]; then
    default_groups
    return
  fi
  ensure_group "$requested"
  printf '%s\n' "$requested"
}

group_has_installed_skill() {
  local root="$1" group="$2" skill
  for skill in $(group_skills "$group"); do
    if [[ -e "$root/$skill" || -L "$root/$skill" ]]; then
      return 0
    fi
  done
  return 1
}

agent_profile_state_exists() {
  local state
  [[ -d "$STATE_DIR" ]] || return 1
  for state in "$STATE_DIR"/agent-profile-*.tsv; do
    if [[ -f "$state" && -s "$state" ]]; then
      return 0
    fi
  done
  return 1
}

group_has_installed_artifact() {
  local group="$1" profile
  if group_has_installed_skill "$CODEX_SKILLS_DIR" "$group"; then
    return 0
  fi
  if [[ "$group" == "codex-agent-profiles" ]] &&
     agent_profile_state_exists; then
    return 0
  fi
  for profile in $(group_agent_profiles "$group"); do
    if [[ -e "$CODEX_CUSTOM_AGENTS_DIR/$(profile_target "$profile")" ]]; then
      return 0
    fi
  done
  return 1
}

group_depends_on() {
  local group="$1" dependency="$2" candidate
  [[ "$group" != "$dependency" ]] || return 0
  for candidate in $(group_deps "$group"); do
    [[ "$candidate" != "$dependency" ]] || return 0
  done
  return 1
}

preflight_uninstall_cross_root() {
  local requested="$1" alternate expanded group alternate_group mismatch=0 protected=0
  alternate="$(alternate_standard_skills_root)" || return 0
  expanded="$(selected_uninstall_groups "$requested")"

  for group in $expanded; do
    if ! group_has_installed_skill "$CODEX_SKILLS_DIR" "$group" &&
       group_has_installed_skill "$alternate" "$group"; then
      warn "selected target has no installed '$group' skills, but the alternate discovery root does: $alternate"
      mismatch=1
    fi
  done
  if [[ "$mismatch" -eq 1 ]]; then
    die "Refusing uninstall from the wrong skill target. Re-run with CODEX_DEV_SKILLS_TARGET=legacy when uninstalling a legacy installation."
  fi

  for group in $expanded; do
    [[ -n "$(group_templates "$group")" ]] || continue
    for alternate_group in $(all_groups); do
      if group_depends_on "$alternate_group" "$group" &&
         group_has_installed_skill "$alternate" "$alternate_group"; then
        warn "alternate-root '$alternate_group' skills still depend on templates from '$group': $alternate"
        protected=1
      fi
    done
  done
  if [[ "$protected" -eq 1 ]]; then
    die "Refusing to remove shared templates while dependent skills remain in the alternate discovery root."
  fi
}

preflight_uninstall_same_root() {
  local requested="$1" selected group dependent protected=0
  selected="$(selected_uninstall_groups "$requested" | tr '\n' ' ')"
  preflight_agent_target
  for group in $selected; do
    for dependent in $(all_groups); do
      case " $selected " in
        *" $dependent "*) continue ;;
      esac
      if group_depends_on "$dependent" "$group" &&
         group_has_installed_artifact "$dependent"; then
        warn "installed '$dependent' skills still depend on '$group' in the selected discovery root: $CODEX_SKILLS_DIR"
        protected=1
      fi
    done
  done
  if [[ "$protected" -eq 1 ]]; then
    die "Refusing to remove a group while installed groups in the selected discovery root still depend on it."
  fi
}

record_state() {
  local action="$1" group="$2" ts
  ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || return 1
  ensure_owned_safe_directory "$STATE_DIR" "Installer state directory" || return 1
  if [[ -e "$STATE_FILE" || -L "$STATE_FILE" ]]; then
    checked_validator validate_existing_artifact "$STATE_FILE" file "installer state receipt" || return 1
  else
    (umask 077; : > "$STATE_FILE") || return 1
  fi
  printf '{"repo":"codex-dev-skills","version":"%s","action":"%s","group":"%s","target_mode":"%s","installed_at":"%s"}\n' \
    "$VERSION" "$action" "$group" "$CODEX_DEV_SKILLS_TARGET" "$ts" >> "$STATE_FILE" || return 1
}

remove_transient_skill_files() {
  local root="$1"
  find "$root" -type f \( -name '*.pyc' -o -name '.DS_Store' \) -delete
  find "$root" -depth -type d -name '__pycache__' -empty -delete
}

normalize_staged_file_permissions() {
  local src="$1" staged="$2"
  if [[ -x "$src" ]]; then
    chmod 700 "$staged"
  else
    chmod 600 "$staged"
  fi
}

normalize_staged_tree_permissions() {
  local root="$1"
  python3 - "$root" <<'PY'
import os
import stat
import sys

root = sys.argv[1]
for current, dirs, files in os.walk(root, followlinks=False):
    os.chmod(current, 0o700, follow_symlinks=False)
    for name in dirs:
        path = os.path.join(current, name)
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            raise SystemExit(f"unsafe staged directory entry: {path}")
        os.chmod(path, 0o700, follow_symlinks=False)
    for name in files:
        path = os.path.join(current, name)
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            raise SystemExit(f"unsafe staged file entry: {path}")
        os.chmod(path, 0o700 if mode & 0o111 else 0o600, follow_symlinks=False)
PY
}

install_skill() {
  local skill="$1" src dst
  src="$ROOT_DIR/skills/$skill"
  dst="$(safe_path_under_root "$CODEX_SKILLS_DIR" "$skill")" || return 1
  [[ -d "$src" ]] || die "Missing skill source: skills/$skill"
  sync_dir "$src" "$dst" "skill $skill" 0
}

install_template() {
  local rel="$1" target_rel src dst
  target_rel="$(template_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_TEMPLATES_DIR" "$target_rel")" || return 1
  [[ -f "$src" ]] || die "Missing template source: $rel"
  sync_file "$src" "$dst" "template $target_rel" 0
}

profile_target() {
  basename "$1"
}

install_agent_profile() {
  local rel="$1" src dst target_rel
  target_rel="$(profile_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
  [[ -f "$src" && ! -L "$src" ]] || die "Missing or unsafe agent profile source: $rel"
  sync_file "$src" "$dst" "agent profile $target_rel" 0
}

file_sha256() {
  python3 -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$1"
}

validate_agent_profile_sources() {
  local validator registry
  validator="$ROOT_DIR/skills/loop-engineering/scripts/profile_preflight.py"
  registry="$ROOT_DIR/skills/loop-engineering/references/agent-profile-registry.json"
  [[ -f "$validator" && ! -L "$validator" ]] || die "Missing or unsafe agent profile validator: $validator"
  [[ -f "$registry" && ! -L "$registry" ]] || die "Missing or unsafe agent profile registry: $registry"
  PYTHONDONTWRITEBYTECODE=1 python3 "$validator" \
    --profile-dir "$ROOT_DIR/agent-profiles" \
    --registry "$registry" >/dev/null
}

preflight_agent_profile_sync() {
  local action="$1" force="$2" item target_rel src dst
  PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT_DIR/skills/loop-engineering/scripts/local_model_mapping.py" \
    installer-check "$CODEX_CUSTOM_AGENTS_DIR" || die "Refusing to replace a local model mapping destination"
  for item in $(group_agent_profiles codex-agent-profiles); do
    target_rel="$(profile_target "$item")"
    src="$ROOT_DIR/$item"
    dst="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
    [[ -f "$src" && ! -L "$src" ]] || die "Missing or unsafe agent profile source: $item"
    validate_existing_artifact "$dst" file "agent profile $target_rel"
    if [[ -e "$dst" ]] && ! diff -q "$src" "$dst" >/dev/null 2>&1; then
      if [[ "$action" == "install" ]]; then
        die "Refusing to overwrite existing agent profile: $dst"
      fi
      if [[ "$force" -ne 1 ]]; then
        warn "modified agent profile $target_rel; use update --force after reviewing diff"
        diff -u "$src" "$dst" 2>/dev/null | sed -n '1,80p' || true
        return 1
      fi
      safe_backup_path "$CODEX_CUSTOM_AGENTS_DIR" agent-profiles "$target_rel" >/dev/null
    fi
  done
}

record_agent_profile_state() {
  local item target_rel temp digest
  ensure_owned_safe_directory "$STATE_DIR" "Installer state directory" || return 1
  temp="$(umask 077; mktemp "$STATE_DIR/.codex-dev-skills.$(basename "$PROFILE_STATE_FILE").tmp.XXXXXX")" || return 1
  for item in $(group_agent_profiles codex-agent-profiles); do
    target_rel="$(profile_target "$item")"
    digest="$(file_sha256 "$CODEX_CUSTOM_AGENTS_DIR/$target_rel")" || {
      rm -f "$temp" || true
      return 1
    }
    if ! printf '%s\t%s\n' "$target_rel" "$digest" >> "$temp"; then
      rm -f "$temp" || true
      return 1
    fi
  done
  if ! mv "$temp" "$PROFILE_STATE_FILE"; then
    rm -f "$temp" || true
    return 1
  fi
}

report_loop_cli_dependency() {
  if ! python3 -c 'import yaml' >/dev/null 2>&1; then
    warn "Loop Engineering YAML commands require PyYAML in the selected Python environment."
    info "Install explicitly: python3 -m pip install -r $CODEX_SKILLS_DIR/loop-engineering/requirements.txt"
  fi
}

sync_file() {
  local src="$1" dst="$2" label="$3" force="$4" staging staged parent
  if [[ ! -e "$dst" ]]; then
    parent="$(dirname "$dst")"
    ensure_owned_safe_directory "$parent" "$label destination parent" || return 1
    staging="$(mktemp -d "$parent/.codex-dev-skills.$(basename "$dst").tmp.XXXXXX")" || return 1
    staged="$staging/value"
    if ! cp "$src" "$staged"; then
      rm -rf "$staging"
      return 1
    fi
    if ! normalize_staged_file_permissions "$src" "$staged"; then
      rm -rf "$staging"
      return 1
    fi
    if ! mv "$staged" "$dst"; then
      rm -rf "$staging"
      return 1
    fi
    rmdir "$staging"
    ok "new $label"
    return 0
  fi
  if diff -q "$src" "$dst" >/dev/null 2>&1; then
    ok "up-to-date $label"
    return 0
  fi
  if [[ "$force" -eq 1 ]]; then
    die "Internal error: forced file updates must use the managed transaction"
  fi
  warn "modified $label; use update --force to overwrite after reviewing diff"
  diff -u "$src" "$dst" 2>/dev/null | sed -n '1,80p' || true
  return 1
}

sync_dir() {
  local src="$1" dst="$2" label="$3" force="$4" staging staged parent
  if [[ ! -e "$dst" ]]; then
    parent="$(dirname "$dst")"
    ensure_owned_safe_directory "$parent" "$label destination parent" || return 1
    staging="$(mktemp -d "$parent/.codex-dev-skills.$(basename "$dst").tmp.XXXXXX")" || return 1
    staged="$staging/value"
    if ! mkdir -m 700 "$staged"; then
      rm -rf "$staging"
      return 1
    fi
    if ! cp -R "$src"/. "$staged"/; then
      rm -rf "$staging"
      return 1
    fi
    if ! remove_transient_skill_files "$staged" || ! normalize_staged_tree_permissions "$staged"; then
      rm -rf "$staging"
      return 1
    fi
    if ! mv "$staged" "$dst"; then
      rm -rf "$staging"
      return 1
    fi
    rmdir "$staging"
    ok "new $label"
    return 0
  fi
  if diff -rq -x '__pycache__' -x '*.pyc' -x '.DS_Store' "$src" "$dst" >/dev/null 2>&1; then
    ok "up-to-date $label"
    return 0
  fi
  if [[ "$force" -eq 1 ]]; then
    die "Internal error: forced directory updates must use the managed transaction"
  fi
  warn "modified $label; use update --force to overwrite after reviewing diff"
  diff -rq -x '__pycache__' -x '*.pyc' -x '.DS_Store' "$src" "$dst" || true
  return 1
}

update_skill() {
  local skill="$1" src dst force="$2"
  src="$ROOT_DIR/skills/$skill"
  dst="$(safe_path_under_root "$CODEX_SKILLS_DIR" "$skill")" || return 1
  [[ -d "$src" ]] || die "Missing skill source: skills/$skill"
  sync_dir "$src" "$dst" "skill $skill" "$force"
}

update_template() {
  local rel="$1" target_rel src dst force="$2"
  target_rel="$(template_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_TEMPLATES_DIR" "$target_rel")" || return 1
  [[ -f "$src" ]] || die "Missing template source: $rel"
  sync_file "$src" "$dst" "template $target_rel" "$force"
}

update_agent_profile() {
  local rel="$1" force="$2" src dst target_rel
  target_rel="$(profile_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
  [[ -f "$src" && ! -L "$src" ]] || die "Missing or unsafe agent profile source: $rel"
  sync_file "$src" "$dst" "agent profile $target_rel" "$force"
}

TX_SRCS=()
TX_DSTS=()
TX_LABELS=()
TX_EXPECTED=()
TX_ROOTS=()
TX_KINDS=()
TX_RELS=()
TX_BACKUPS=()
TX_IDENTITIES=()
TX_REPLACEMENT_IDENTITIES=()
TX_DEST_PARENT_IDENTITIES=()
TX_BACKUP_PARENT_IDENTITIES=()
TX_STAGING=()
TX_STAGED=()
TX_STATUS=()
RX_PATHS=()
RX_LABELS=()
RX_IDENTITIES=()
RX_REPLACEMENT_IDENTITIES=()
RX_PARENT_IDENTITIES=()
RX_STAGING=()
RX_STAGED=()
RX_OLD=()
RX_STATUS=()

transaction_reset() {
  TX_SRCS=()
  TX_DSTS=()
  TX_LABELS=()
  TX_EXPECTED=()
  TX_ROOTS=()
  TX_KINDS=()
  TX_RELS=()
  TX_BACKUPS=()
  TX_IDENTITIES=()
  TX_REPLACEMENT_IDENTITIES=()
  TX_DEST_PARENT_IDENTITIES=()
  TX_BACKUP_PARENT_IDENTITIES=()
  TX_STAGING=()
  TX_STAGED=()
  TX_STATUS=()
  RX_PATHS=()
  RX_LABELS=()
  RX_IDENTITIES=()
  RX_REPLACEMENT_IDENTITIES=()
  RX_PARENT_IDENTITIES=()
  RX_STAGING=()
  RX_STAGED=()
  RX_OLD=()
  RX_STATUS=()
}

artifact_identity() {
  python3 "$ROOT_DIR/scripts/installer-inventory.py" identity "$1" "$2"
}

# With staging arguments, also check both rename boundaries. Each stat is
# deliberately independent. Applying the transaction re-reads identities.
path_identity() {
  python3 - "$@" <<'PY'
import os
import stat
import sys


def identity(path):
    s = os.lstat(path)
    return f"{s.st_dev}:{s.st_ino}:{stat.S_IFMT(s.st_mode)}:{stat.S_IMODE(s.st_mode)}:{s.st_uid}"


def device(path):
    return os.stat(path, follow_symlinks=False).st_dev


if len(sys.argv) == 2:
    print(identity(sys.argv[1]))
else:
    parent, backup_parent, staging, label, dst, backup = sys.argv[1:]
    backup_identity = ""
    if backup:
        if device(parent) != device(backup_parent):
            raise SystemExit(f"[WARN] Refusing cross-filesystem backup rename for {label}: {dst} -> {backup}")
        backup_identity = identity(backup_parent)
    destination_identity = identity(parent)
    if device(parent) != device(staging):
        raise SystemExit(f"[WARN] Refusing cross-filesystem transaction staging for {label}: {dst}")
    print(destination_identity, backup_identity)
PY
}

restore_transaction_signal_handlers() {
  trap 'handle_transaction_signal 130' INT
  trap 'handle_transaction_signal 129' HUP
  trap 'handle_transaction_signal 143' TERM
}

begin_recovery_critical_section() {
  trap '' INT HUP TERM
}

end_recovery_critical_section() {
  if [[ "$TRANSACTION_LOCK_HELD" -eq 1 ]]; then
    restore_transaction_signal_handlers
  else
    trap - INT HUP TERM
  fi
}

recover_receipt_failure() {
  local last="$1"
  begin_recovery_critical_section
  rollback_force_update_receipts "$last" || true
  cleanup_receipt_staging || true
  end_recovery_critical_section
}

recover_artifact_failure() {
  local last="$1"
  begin_recovery_critical_section
  rollback_force_update_transaction "$last" || true
  cleanup_transaction_staging || true
  end_recovery_critical_section
}

tx_forward_rename() {
  local index="$1" src="$2" dst="$3" success_status="$4" failure_status="$5"
  trap '' INT HUP TERM
  if mv "$src" "$dst"; then
    TX_STATUS[$index]="$success_status"
    restore_transaction_signal_handlers
    return 0
  fi
  TX_STATUS[$index]="$failure_status"
  restore_transaction_signal_handlers
  return 1
}

rx_forward_rename() {
  local index="$1" src="$2" dst="$3" success_status="$4" failure_status="$5"
  trap '' INT HUP TERM
  if mv "$src" "$dst"; then
    RX_STATUS[$index]="$success_status"
    restore_transaction_signal_handlers
    return 0
  fi
  RX_STATUS[$index]="$failure_status"
  restore_transaction_signal_handlers
  return 1
}

transaction_has_destination() {
  local candidate="$1" existing
  [[ "${#TX_DSTS[@]}" -gt 0 ]] || return 1
  for existing in "${TX_DSTS[@]}"; do
    [[ "$existing" != "$candidate" ]] || return 0
  done
  return 1
}

transaction_add_artifact() {
  local src="$1" dst="$2" label="$3" expected="$4" target_root="$5" kind="$6" rel="$7"
  local backup="" identity index verified_identity="$8"
  if [[ -n "$src" ]]; then
    checked_validator validate_source_artifact "$src" "$expected" "$label" || return 1
  fi
  checked_validator validate_existing_artifact "$dst" "$expected" "$label" || return 1
  identity="$(artifact_identity "$dst" "$expected")" || return 1
  [[ "$identity" == "$verified_identity" ]] || { warn "Verified installed identity changed before transaction build: $dst"; return 1; }
  if [[ -e "$dst" ]]; then
    backup="$(safe_backup_path "$target_root" "$kind" "$rel")" || return 1
  fi
  transaction_has_destination "$dst" && return 0
  index="${#TX_SRCS[@]}"
  TX_SRCS[$index]="$src"
  TX_DSTS[$index]="$dst"
  TX_LABELS[$index]="$label"
  TX_EXPECTED[$index]="$expected"
  TX_ROOTS[$index]="$target_root"
  TX_KINDS[$index]="$kind"
  TX_RELS[$index]="$rel"
  TX_BACKUPS[$index]="$backup"
  TX_IDENTITIES[$index]="$identity"
  TX_REPLACEMENT_IDENTITIES[$index]=""
  TX_DEST_PARENT_IDENTITIES[$index]=""
  TX_BACKUP_PARENT_IDENTITIES[$index]=""
  TX_STAGING[$index]=""
  TX_STAGED[$index]=""
  TX_STATUS[$index]="pending"
}

build_force_update_transaction() {
  local requested="$1" operation kind rel expected source src dst target_root records verified_identity
  transaction_reset || return 1
  records="$(printf '%s' "$MANAGED_PLAN" | python3 "$ROOT_DIR/scripts/installer-inventory.py" emit)" || return 1
  [[ -n "$records" ]] || return 0
  while IFS=$'\t' read -r operation kind rel expected source verified_identity; do
    case "$kind" in
      skills) target_root="$CODEX_SKILLS_DIR" ;;
      templates) target_root="$CODEX_TEMPLATES_DIR" ;;
      agent_profiles) target_root="$CODEX_CUSTOM_AGENTS_DIR" ;;
      *) die "Unsupported managed artifact kind: $kind" ;;
    esac
    dst="$(safe_path_under_root "$target_root" "$rel")" || return 1
    src="$SOURCE_DIR/$source"
    if [[ "$operation" == "retire" ]]; then src=""; fi
    transaction_add_artifact "$src" "$dst" "$kind $rel" "$expected" \
      "$target_root" "$kind" "$rel" "$verified_identity" || return 1
  done <<< "$records"
}

cleanup_transaction_staging() {
  local index staging candidate identity cleanup_failed=0
  for ((index=0; index<${#TX_BACKUPS[@]}; index++)); do
    if [[ -n "${TX_BACKUPS[$index]}" && -e "${TX_BACKUPS[$index]}" ]]; then
      # A failed rollback must retain both originals and staged evidence.
      return 0
    fi
  done
  for ((index=0; index<${#TX_STAGING[@]}; index++)); do
    staging="${TX_STAGING[$index]}"
    [[ -n "$staging" && -d "$staging" ]] || continue
    [[ "${TX_STATUS[$index]}" != "recovery-failed" ]] || continue
    for candidate in "$staging/value" "$staging/value.rollback"; do
      [[ -e "$candidate" || -L "$candidate" ]] || continue
      identity="$(artifact_identity "$candidate" "${TX_EXPECTED[$index]}")" || identity="unreadable"
      if [[ "$identity" != "${TX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
        warn "Preserving unknown or changed transaction staging: $candidate"
        cleanup_failed=1
      else
        rm -rf "$candidate" || cleanup_failed=1
      fi
    done
    rmdir "$staging" 2>/dev/null || { warn "Staging cleanup pending: $staging"; cleanup_failed=1; }
  done
  return "$cleanup_failed"
}

cleanup_receipt_staging() {
  local index staging candidate identity expected cleanup_failed=0
  for ((index=0; index<${#RX_STAGING[@]}; index++)); do
    staging="${RX_STAGING[$index]}"
    [[ -n "$staging" && -d "$staging" ]] || continue
    if [[ "${RX_STATUS[$index]}" == "recovery-failed" ]]; then
      warn "Preserving receipt recovery directory for manual recovery: $staging"
      continue
    fi
    for candidate in "$staging/value" "$staging/value.failed" "$staging/original"; do
      [[ -e "$candidate" || -L "$candidate" ]] || continue
      expected="${RX_REPLACEMENT_IDENTITIES[$index]}"
      [[ "$candidate" != "$staging/original" ]] || expected="${RX_IDENTITIES[$index]}"
      identity="$(artifact_identity "$candidate" file)" || identity="unreadable"
      if [[ "$identity" != "$expected" ]]; then
        warn "Preserving unknown or changed receipt staging: $candidate"
        cleanup_failed=1
      else
        rm -f "$candidate" || cleanup_failed=1
      fi
    done
    rmdir "$staging" 2>/dev/null || { warn "Receipt cleanup pending: $staging"; cleanup_failed=1; }
  done
  return "$cleanup_failed"
}

# Only collect names here. For each unstaged file, check its type and
# symlink status immediately before reading its live contents.
write_profile_receipt() {
  local item target_rel destination staged index
  local -a profiles=()
  [[ " $MANAGED_GROUPS " == *" codex-agent-profiles "* ]] || return 0
  for item in $(group_agent_profiles codex-agent-profiles); do
    target_rel="${item##*/}"
    destination="$CODEX_CUSTOM_AGENTS_DIR/$target_rel"
    staged=""
    for ((index=0; index<${#TX_DSTS[@]}; index++)); do
      if [[ "${TX_DSTS[$index]}" == "$destination" ]]; then
        staged="${TX_STAGED[$index]}"
        break
      fi
    done
    profiles+=("$target_rel" "$staged")
  done
  python3 - "$CODEX_CUSTOM_AGENTS_DIR" "$1" "${profiles[@]}" <<'PY'
import hashlib
import os
from pathlib import Path
import sys

for index in range(3, len(sys.argv), 2):
    name, staged = sys.argv[index:index + 2]
    path = staged or os.path.join(sys.argv[1], name)
    if not staged and (not os.path.isfile(path) or os.path.islink(path)):
        raise SystemExit(1)
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    # As with one shell append per row, bind the output path after hashing.
    with open(sys.argv[2], "a", encoding="utf-8") as stream:
        print(name, digest, sep="\t", file=stream)
PY
}

stage_receipt_file() {
  local path="$1" label="$2" mode="$3" expanded="$4"
  local index parent staging staged old group ts verified_identity
  parent="$(dirname "$path")"
  ensure_owned_safe_directory "$parent" "$label parent" || return 1
  if [[ -e "$path" || -L "$path" ]]; then
    checked_validator validate_existing_artifact "$path" file "$label" || return 1
    checked_validator validate_receipt_writable "$path" "$label" || return 1
  fi
  index="${#RX_PATHS[@]}"
  staging="$(mktemp -d "$parent/.codex-dev-skills.$(basename "$path").receipt.XXXXXX")" || return 1
  staged="$staging/value"
  old="$staging/original"
  RX_PATHS[$index]="$path"
  RX_LABELS[$index]="$label"
  RX_STAGING[$index]="$staging"
  RX_STAGED[$index]="$staged"
  RX_OLD[$index]="$old"
  RX_STATUS[$index]="pending"
  case "$path" in
    "$STATE_FILE") verified_identity="$MANAGED_HISTORY_ID" ;;
    "$MANAGED_RECEIPT") verified_identity="$MANAGED_INVENTORY_ID" ;;
    "$PROFILE_STATE_FILE") verified_identity="$MANAGED_PROFILE_ID" ;;
    *) return 1 ;;
  esac
  RX_IDENTITIES[$index]="$verified_identity"
  if [[ "$(artifact_identity "$path" file)" != "$verified_identity" ]]; then
    warn "Verified receipt identity changed before staging: $path"
    return 1
  fi
  RX_REPLACEMENT_IDENTITIES[$index]=""
  RX_PARENT_IDENTITIES[$index]="$(path_identity "$parent")" || return 1
  case "$mode" in
    inventory)
      printf '%s' "$MANAGED_PLAN" | python3 "$ROOT_DIR/scripts/installer-inventory.py" receipt > "$staged" || return 1
      ;;
    installed-state)
      if [[ -e "$path" ]]; then
        cp "$path" "$staged" || return 1
      else
        (umask 077; : > "$staged") || return 1
      fi
      ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || return 1
      for group in $expanded; do
        printf '{"repo":"codex-dev-skills","version":"%s","action":"%s","group":"%s","target_mode":"%s","installed_at":"%s"}\n' \
          "$VERSION" "$MANAGED_ACTION" "$group" "$CODEX_DEV_SKILLS_TARGET" "$ts" >> "$staged" || return 1
      done
      ;;
    profile-state)
      (umask 077; : > "$staged") || return 1
      write_profile_receipt "$staged" || return 1
      ;;
    *) die "Internal error: unsupported receipt staging mode: $mode" ;;
  esac
  chmod 600 "$staged" || return 1
  checked_validator validate_source_artifact "$staged" file "$label staged receipt" || return 1
  RX_REPLACEMENT_IDENTITIES[$index]="$(artifact_identity "$staged" file)" || return 1
}

stage_force_update_receipts() {
  local expanded="$1"
  stage_receipt_file "$STATE_FILE" "installer state receipt" installed-state "$expanded" || {
    cleanup_receipt_staging || true
    return 1
  }
  stage_receipt_file "$MANAGED_RECEIPT" "managed inventory receipt" inventory "$expanded" || {
    cleanup_receipt_staging || true
    return 1
  }
  if [[ "$MANAGED_PROFILE_ID" != "-" ]]; then
    stage_receipt_file "$PROFILE_STATE_FILE" "agent profile state receipt" profile-state "$expanded" || {
      cleanup_receipt_staging || true
      return 1
    }
  fi
}

rollback_force_update_receipts() {
  local last="$1" index status path old staged label current_identity rollback_failed=0
  for ((index=last; index>=0; index--)); do
    status="${RX_STATUS[$index]}"
    path="${RX_PATHS[$index]}"
    old="${RX_OLD[$index]}"
    staged="${RX_STAGED[$index]}"
    label="${RX_LABELS[$index]}"
    case "$status" in
      replaced)
        current_identity="$(artifact_identity "$path" file)" || current_identity="unreadable"
        if [[ "$current_identity" != "${RX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
          warn "CRITICAL: refusing to move identity-drifted $label during rollback; original remains at $old"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        elif ! mv "$path" "$staged.failed"; then
          warn "CRITICAL: failed to move replacement aside while rolling back $label; original remains at $old"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        elif ! mv "$old" "$path"; then
          warn "CRITICAL: failed to restore $label; original remains at $old"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        else
          RX_STATUS[$index]="rolled-back"
        fi
        ;;
      backed-up)
        if [[ -e "$path" || -L "$path" ]] || ! mv "$old" "$path"; then
          warn "CRITICAL: failed to restore $label; original remains at $old"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        else
          RX_STATUS[$index]="rolled-back"
        fi
        ;;
      created)
        current_identity="$(artifact_identity "$path" file)" || current_identity="unreadable"
        if [[ "$current_identity" != "${RX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
          warn "CRITICAL: refusing to move identity-drifted new $label during rollback: $path"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        elif ! mv "$path" "$staged.failed"; then
          warn "CRITICAL: failed to remove newly created $label during rollback: $path"
          RX_STATUS[$index]="recovery-failed"
          rollback_failed=1
        else
          RX_STATUS[$index]="rolled-back"
        fi
        ;;
    esac
  done
  return "$rollback_failed"
}

apply_force_update_receipts() {
  local index path label parent current_identity parent_identity staged old replacement_status failure_status
  for ((index=0; index<${#RX_PATHS[@]}; index++)); do
    path="${RX_PATHS[$index]}"
    label="${RX_LABELS[$index]}"
    parent="$(dirname "$path")"
    staged="${RX_STAGED[$index]}"
    old="${RX_OLD[$index]}"
    parent_identity="$(path_identity "$parent")" || {
      warn "$label parent became unavailable before apply: $parent"
      recover_receipt_failure "$((index - 1))"
      return 1
    }
    current_identity="$(artifact_identity "$path" file)" || {
      warn "$label identity became unreadable before apply: $path"
      recover_receipt_failure "$((index - 1))"
      return 1
    }
    if [[ "$parent_identity" != "${RX_PARENT_IDENTITIES[$index]}" ||
          "$current_identity" != "${RX_IDENTITIES[$index]}" ]]; then
      warn "$label identity changed before apply: $path"
      recover_receipt_failure "$((index - 1))"
      return 1
    fi
    if [[ "$(artifact_identity "$staged" file)" != "${RX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
      warn "Staged receipt identity changed before apply: $staged"
      recover_receipt_failure "$((index - 1))"
      return 1
    fi
    checked_validator validate_source_artifact "$staged" file "$label staged receipt" || {
      recover_receipt_failure "$((index - 1))"
      return 1
    }
    if [[ -e "$path" ]]; then
      if ! rx_forward_rename "$index" "$path" "$old" backed-up pending; then
        warn "failed to stage current $label for replacement: $path"
        recover_receipt_failure "$((index - 1))"
        return 1
      fi
    fi
    if [[ -e "$path" || -L "$path" ]]; then
      warn "CRITICAL: $label path reappeared during replacement; original remains at $old"
      RX_STATUS[$index]="recovery-failed"
      recover_receipt_failure "$((index - 1))"
      return 1
    fi
    if [[ -e "$old" ]]; then
      replacement_status="replaced"
      failure_status="backed-up"
    else
      replacement_status="created"
      failure_status="pending"
    fi
    if ! rx_forward_rename "$index" "$staged" "$path" "$replacement_status" "$failure_status"; then
      warn "failed to replace $label: $path"
      recover_receipt_failure "$index"
      return 1
    fi
  done
}

stage_force_update_transaction() {
  local index src dst label expected target_root backup destination_parent backup_parent staging staged staging_parent
  local identities
  local -a directories
  for ((index=0; index<${#TX_SRCS[@]}; index++)); do
    src="${TX_SRCS[$index]}"
    dst="${TX_DSTS[$index]}"
    label="${TX_LABELS[$index]}"
    expected="${TX_EXPECTED[$index]}"
    target_root="${TX_ROOTS[$index]}"
    backup="${TX_BACKUPS[$index]}"
    destination_parent="${dst%/*}"
    directories=("$target_root" "$label target root" "$destination_parent" "$label destination parent")
    backup_parent=""
    if [[ -n "$backup" ]]; then
      backup_parent="${backup%/*}"
      directories+=("$backup_parent" "$label backup parent")
    fi
    validate_mutable_directory_chain --ensure "${directories[@]}" || {
      cleanup_transaction_staging || true
      return 1
    }
    if [[ -n "$backup" && ( -e "$backup" || -L "$backup" ) ]]; then
      report_backup_collision "$dst" "$backup"
      warn "Refusing to overwrite existing managed backup path: $backup"
      cleanup_transaction_staging || true
      return 1
    fi
    staging_parent="$TRANSACTION_DATA_DIR"
    identities="$(path_identity "$destination_parent" "$backup_parent" "$staging_parent" "$label" "$dst" "$backup")" || {
      cleanup_transaction_staging || true
      return 1
    }
    if [[ "$identities" != ?*" "* || ( -n "$backup" && "$identities" == *" " ) ]]; then
      cleanup_transaction_staging || true
      return 1
    fi
    TX_DEST_PARENT_IDENTITIES[$index]="${identities%% *}"
    TX_BACKUP_PARENT_IDENTITIES[$index]="${identities#* }"
    staging="$(mktemp -d "$staging_parent/.codex-dev-skills.${dst##*/}.tmp.XXXXXX")" || {
      cleanup_transaction_staging || true
      return 1
    }
    staged="$staging/value"
    TX_STAGING[$index]="$staging"
    TX_STAGED[$index]="$staged"
    if [[ -z "$src" ]]; then
      # Retirement uses the same verified rename and rollback as replacement.
      continue
    elif [[ "$expected" == "directory" ]]; then
      mkdir "$staged" || {
        cleanup_transaction_staging || true
        return 1
      }
      if ! cp -R "$src"/. "$staged"/; then
        warn "failed to stage $label"
        cleanup_transaction_staging || true
        return 1
      fi
      remove_transient_skill_files "$staged" || {
        warn "failed to sanitize staged $label"
        cleanup_transaction_staging || true
        return 1
      }
      normalize_staged_tree_permissions "$staged" || {
        warn "failed to secure staged $label permissions"
        cleanup_transaction_staging || true
        return 1
      }
    elif ! cp "$src" "$staged"; then
      warn "failed to stage $label"
      cleanup_transaction_staging || true
      return 1
    elif ! normalize_staged_file_permissions "$src" "$staged"; then
      warn "failed to secure staged $label permissions"
      cleanup_transaction_staging || true
      return 1
    fi
    TX_REPLACEMENT_IDENTITIES[$index]="$(artifact_identity "$staged" "$expected")" || {
      cleanup_transaction_staging || true
      return 1
    }
  done
}

rollback_force_update_transaction() {
  local last="$1" index status dst backup staged label expected current_identity rollback_failed=0 displaced
  for ((index=last; index>=0; index--)); do
    status="${TX_STATUS[$index]}"
    dst="${TX_DSTS[$index]}"
    backup="${TX_BACKUPS[$index]}"
    staged="${TX_STAGED[$index]}"
    label="${TX_LABELS[$index]}"
    expected="${TX_EXPECTED[$index]}"
    case "$status" in
      replaced)
        displaced="$staged.rollback"
        current_identity="$(artifact_identity "$dst" "$expected")" || current_identity="unreadable"
        if [[ "$current_identity" != "${TX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
          warn "CRITICAL: refusing to move identity-drifted $label during rollback; original remains at $backup"
          rollback_failed=1
        elif ! mv "$dst" "$displaced"; then
          warn "CRITICAL: failed to move replacement aside while rolling back $label; original remains at $backup"
          rollback_failed=1
        elif ! mv "$backup" "$dst"; then
          warn "CRITICAL: failed to restore $label; original remains at $backup"
          rollback_failed=1
        else
          TX_STATUS[$index]="rolled-back"
        fi
        ;;
      backed-up)
        if [[ -e "$dst" || -L "$dst" ]]; then
          warn "CRITICAL: refusing to restore $label onto a reappeared destination; original remains at $backup"
          rollback_failed=1
        elif ! mv "$backup" "$dst"; then
          warn "CRITICAL: failed to restore $label; original remains at $backup"
          rollback_failed=1
        else
          TX_STATUS[$index]="rolled-back"
        fi
        ;;
      created)
        current_identity="$(artifact_identity "$dst" "$expected")" || current_identity="unreadable"
        if [[ "$current_identity" != "${TX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
          warn "CRITICAL: refusing to move identity-drifted new $label during rollback: $dst"
          rollback_failed=1
        elif ! mv "$dst" "$staged.rollback"; then
          warn "CRITICAL: failed to remove newly created $label during rollback: $dst"
          rollback_failed=1
        else
          TX_STATUS[$index]="rolled-back"
        fi
        ;;
    esac
  done
  return "$rollback_failed"
}

apply_force_update_transaction() {
  local index dst backup staged label expected current_identity destination_parent backup_parent
  local current_destination_parent_identity current_backup_parent_identity replacement_status failure_status
  for ((index=0; index<${#TX_SRCS[@]}; index++)); do
    dst="${TX_DSTS[$index]}"
    backup="${TX_BACKUPS[$index]}"
    staged="${TX_STAGED[$index]}"
    label="${TX_LABELS[$index]}"
    expected="${TX_EXPECTED[$index]}"
    destination_parent="${dst%/*}"
    current_destination_parent_identity="$(path_identity "$destination_parent")" || {
      warn "Destination parent became unavailable before applying $label: $destination_parent"
      recover_artifact_failure "$((index - 1))"
      return 1
    }
    if [[ "$current_destination_parent_identity" != "${TX_DEST_PARENT_IDENTITIES[$index]}" ]]; then
      warn "Destination parent identity changed before applying $label: $destination_parent"
      recover_artifact_failure "$((index - 1))"
      return 1
    fi
    current_identity="$(artifact_identity "$dst" "$expected")" || {
      warn "Destination identity became unreadable before applying $label: $dst"
      recover_artifact_failure "$((index - 1))"
      return 1
    }
    if [[ "$current_identity" != "${TX_IDENTITIES[$index]}" ]]; then
      warn "Destination identity changed before applying $label: $dst"
      recover_artifact_failure "$((index - 1))"
      return 1
    fi
    if [[ -n "${TX_SRCS[$index]}" ]] && [[ "$(artifact_identity "$staged" "$expected")" != "${TX_REPLACEMENT_IDENTITIES[$index]}" ]]; then
      warn "Staged artifact identity changed before apply: $staged"
      recover_artifact_failure "$((index - 1))"
      return 1
    fi
    if [[ -n "${TX_SRCS[$index]}" ]] && ! checked_validator validate_source_artifact "$staged" "$expected" "staged $label"; then
      warn "Staged artifact became unsafe before applying $label: $staged"
      recover_artifact_failure "$((index - 1))"
      return 1
    fi
    if [[ -n "$backup" ]]; then
      backup_parent="${backup%/*}"
      current_backup_parent_identity="$(path_identity "$backup_parent")" || {
        warn "Managed backup parent became unavailable before applying $label: $backup_parent"
        recover_artifact_failure "$((index - 1))"
        return 1
      }
      if [[ "$current_backup_parent_identity" != "${TX_BACKUP_PARENT_IDENTITIES[$index]}" ]]; then
        warn "Managed backup parent identity changed before applying $label: $backup_parent"
        recover_artifact_failure "$((index - 1))"
        return 1
      fi
      if [[ -e "$backup" || -L "$backup" ]]; then
        report_backup_collision "$dst" "$backup"
        warn "Refusing to overwrite managed backup path created after preflight: $backup"
        recover_artifact_failure "$((index - 1))"
        return 1
      fi
      if ! tx_forward_rename "$index" "$dst" "$backup" backed-up pending; then
        warn "failed to create backup for $label at managed path: $backup"
        recover_artifact_failure "$((index - 1))"
        return 1
      fi
    fi
    if [[ -z "${TX_SRCS[$index]}" ]]; then
      # The verified original remains outside discovery until the receipt commits.
      TX_STATUS[$index]="backed-up"
      continue
    fi
    if [[ -e "$dst" || -L "$dst" ]]; then
      if [[ -n "$backup" ]]; then
        TX_STATUS[$index]="recovery-failed"
        warn "CRITICAL: destination reappeared after backing up $label; original remains at $backup"
      else
        warn "Destination appeared after preflight for $label: $dst"
      fi
      recover_artifact_failure "$((index - 1))"
      return 1
    fi
    if [[ -n "$backup" ]]; then
      replacement_status="replaced"
      failure_status="backed-up"
    else
      replacement_status="created"
      failure_status="pending"
    fi
    if ! tx_forward_rename "$index" "$staged" "$dst" "$replacement_status" "$failure_status"; then
      warn "failed to replace $label; rolling back the complete update"
      recover_artifact_failure "$index"
      return 1
    fi
  done
  return 0
}

report_force_update_transaction() {
  local index backup label
  for ((index=0; index<${#TX_SRCS[@]}; index++)); do
    backup="${TX_BACKUPS[$index]}"
    label="${TX_LABELS[$index]}"
    if [[ -z "${TX_SRCS[$index]}" ]]; then
      ok "retired $label"
    elif [[ -n "$backup" ]]; then
      ok "updated $label"
    else
      ok "new $label"
    fi
  done
}

force_update_transaction() {
  local requested="$1" expanded group index
  expanded="$MANAGED_GROUPS"
  preflight_nonforce_state "$requested" || return 1
  preflight_nonforce_receipt "$MANAGED_RECEIPT" "managed inventory receipt" || return 1
  build_force_update_transaction "$requested" || return 1
  if [[ "${#TX_SRCS[@]}" -gt 0 ]]; then
    stage_force_update_transaction || return 1
  fi
  if ! verify_plugin_sources || ! {
    printf '%s\n' "$MANAGED_PLAN"
    for ((index=0; index<${#TX_SRCS[@]}; index++)); do
      [[ -n "${TX_SRCS[$index]}" ]] || continue
      printf '%s\t%s\t%s\n' "${TX_KINDS[$index]}" "${TX_RELS[$index]}" "${TX_STAGED[$index]}"
    done
  } | python3 "$ROOT_DIR/scripts/installer-inventory.py" verify-staged; then
    cleanup_transaction_staging || true
    return 1
  fi
  if [[ "$MANAGED_ACTION" == "uninstall" ]]; then expanded="$(selected_uninstall_groups "$requested")"; fi
  stage_force_update_receipts "$expanded" || {
    cleanup_transaction_staging || true
    return 1
  }
  TRANSACTION_APPLY_ACTIVE=1
  if [[ "${#TX_SRCS[@]}" -gt 0 ]] && ! apply_force_update_transaction; then
    TRANSACTION_APPLY_ACTIVE=0
    cleanup_receipt_staging || true
    return 1
  fi
  if ! verify_plugin_sources || ! verify_managed_payload || ! verify_installed_core "$requested"; then
    begin_recovery_critical_section
    if [[ "${#TX_SRCS[@]}" -gt 0 ]]; then
      rollback_force_update_transaction "$(( ${#TX_SRCS[@]} - 1 ))" || true
    fi
    TRANSACTION_APPLY_ACTIVE=0
    cleanup_transaction_staging || true
    cleanup_receipt_staging || true
    end_recovery_critical_section
    return 1
  fi
  if ! apply_force_update_receipts; then
    begin_recovery_critical_section
    if [[ "${#TX_SRCS[@]}" -gt 0 ]]; then
      rollback_force_update_transaction "$(( ${#TX_SRCS[@]} - 1 ))" || true
    fi
    TRANSACTION_APPLY_ACTIVE=0
    cleanup_transaction_staging || true
    cleanup_receipt_staging || true
    end_recovery_critical_section
    return 1
  fi
  if ! verify_plugin_sources || ! verify_managed_payload || ! verify_managed_receipts; then
    begin_recovery_critical_section
    rollback_force_update_receipts "$(( ${#RX_STATUS[@]} - 1 ))" || true
    if [[ "${#TX_SRCS[@]}" -gt 0 ]]; then
      rollback_force_update_transaction "$(( ${#TX_SRCS[@]} - 1 ))" || true
    fi
    TRANSACTION_APPLY_ACTIVE=0
    cleanup_transaction_staging || true
    cleanup_receipt_staging || true
    end_recovery_critical_section
    return 1
  fi
  TRANSACTION_APPLY_ACTIVE=0
  discard_verified_transaction_originals || { warn "Payload and receipts committed; original cleanup pending."; return 1; }
  cleanup_transaction_staging || { warn "Payload/receipts committed; staging cleanup pending."; return 1; }
  cleanup_receipt_staging || { warn "Payload/receipts committed; receipt cleanup pending."; return 1; }
  report_force_update_transaction
  for group in $expanded; do
    info "$MANAGED_ACTION $group"
    [[ "$group" != "codex-delivery-workflow" ]] || report_loop_cli_dependency
  done
}

verify_managed_payload() {
  printf '%s' "$MANAGED_PLAN" | python3 "$ROOT_DIR/scripts/installer-inventory.py" verify
}

verify_managed_receipts() {
  local index identity
  for ((index=0; index<${#RX_PATHS[@]}; index++)); do
    identity="$(artifact_identity "${RX_PATHS[$index]}" file)" || return 1
    [[ "$identity" == "${RX_REPLACEMENT_IDENTITIES[$index]}" ]] || return 1
  done
  printf '%s' "$MANAGED_PLAN" | python3 "$ROOT_DIR/scripts/installer-inventory.py" receipt | cmp -s - "$MANAGED_RECEIPT"
}

discard_verified_transaction_originals() {
  local index backup identity
  for ((index=0; index<${#TX_BACKUPS[@]}; index++)); do
    backup="${TX_BACKUPS[$index]}"
    [[ -n "$backup" && -e "$backup" ]] || continue
    identity="$(artifact_identity "$backup" "${TX_EXPECTED[$index]}")" || return 1
    if [[ "$identity" != "${TX_IDENTITIES[$index]}" ]]; then
      warn "CRITICAL: original changed after promotion; preserving transaction recovery data: $TRANSACTION_DATA_DIR"
      return 1
    fi
  done
  for ((index=0; index<${#TX_BACKUPS[@]}; index++)); do
    backup="${TX_BACKUPS[$index]}"
    [[ -n "$backup" && -e "$backup" ]] || continue
    rm -rf "$backup" || return 1
  done
}

prepare_managed_plan() {
  local action="$1" requested="$2" groups aliases
  MANAGED_ACTION="$action"
  if [[ "$action" == "uninstall" ]]; then
    groups="$(selected_uninstall_groups "$requested")" || return 1
  else
    groups="$(expand_groups "$requested")" || return 1
  fi
  MANAGED_RECEIPT="$STATE_DIR/managed-$(python3 -c 'import hashlib,os,sys; print(hashlib.sha256("\0".join(os.path.realpath(p) for p in sys.argv[1:]).encode()).hexdigest())' "$CODEX_SKILLS_DIR" "$CODEX_TEMPLATES_DIR" "$CODEX_CUSTOM_AGENTS_DIR").json"
  MANAGED_PLAN="$(python3 "$ROOT_DIR/scripts/installer-inventory.py" plan \
    --source "$SOURCE_DIR" --previous-source "$PREVIOUS_SOURCE_DIR" \
    --receipt "$MANAGED_RECEIPT" --history "$STATE_FILE" --target-mode "$CODEX_DEV_SKILLS_TARGET" \
    --action "$action" --groups "$groups" --selection="$requested" \
    --roots "$CODEX_SKILLS_DIR" "$CODEX_TEMPLATES_DIR" "$CODEX_CUSTOM_AGENTS_DIR")" || return 1
  # Extract the immutable fields together. Rebuild this summary from scratch
  # on every planning pass, including after taking the transaction lock.
  local summary
  summary="$(printf '%s' "$MANAGED_PLAN" | python3 -c '
import json, sys
plan = json.load(sys.stdin)
receipt = plan["receipt"]
source = receipt["source"]
print(" ".join(receipt["groups"]))
print(source["version"])
print(json.dumps(source, sort_keys=True))
print(int(bool(source["core"])))
print(int(any(i["kind"] == "agent_profiles" for i in plan["puts"] + plan["retired"] + receipt["artifacts"])))
from pathlib import Path
ids = plan["receipt_identities"]
print(int(plan["check_sources"]))
print(plan["aliases"])
print(ids[sys.argv[1]])
print(ids[sys.argv[2]])
# The first pass discovers whether to initialize the profile target.
# Only the locked pass stages receipts. Match its key without resolving links.
needs_profile = any(i["kind"] == "agent_profiles" for i in receipt["artifacts"] + plan["retired"])
print(ids[str(Path(sys.argv[3]))] if needs_profile and sys.argv[4] == "1" else "-")
' "$STATE_FILE" "$MANAGED_RECEIPT" "$PROFILE_STATE_FILE" "$TRANSACTION_LOCK_HELD")" || return 1
  {
    IFS= read -r MANAGED_GROUPS &&
    IFS= read -r VERSION &&
    IFS= read -r MANAGED_SOURCE &&
    IFS= read -r MANAGED_CORE &&
    IFS= read -r MANAGED_PROFILES &&
    IFS= read -r MANAGED_SKILLS &&
    IFS= read -r aliases &&
    IFS= read -r MANAGED_HISTORY_ID &&
    IFS= read -r MANAGED_INVENTORY_ID &&
    IFS= read -r MANAGED_PROFILE_ID
  } <<< "$summary" || return 1
  if [[ -z "$aliases" || ( -n "$ALIAS_SNAPSHOT" && "$aliases" != "$ALIAS_SNAPSHOT" ) ]]; then
    warn "Skill alias inventory changed during planning"
    return 1
  fi
  ALIAS_SNAPSHOT="$aliases"
  verify_plugin_sources
}

verify_plugin_sources() {
  [[ "$MANAGED_SKILLS" == 0 ]] || preflight_plugin_distribution_collision
}

run_managed_transaction() {
  local action="$1" requested="$2" status=0
  local PLUGIN_SNAPSHOT="" ALIAS_SNAPSHOT=""
  local MANAGED_SOURCE MANAGED_CORE MANAGED_SKILLS MANAGED_PROFILES MANAGED_HISTORY_ID MANAGED_INVENTORY_ID MANAGED_PROFILE_ID
  prepare_managed_plan "$action" "$requested" || return 1
  info "Selected fixed source and included Core: $MANAGED_SOURCE"
  info "Managed groups after $action: $MANAGED_GROUPS"
  if [[ "$MANAGED_CORE" == 1 && "$action" != "uninstall" ]]; then
    PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT_DIR/scripts/validate-core-contract-snapshot.py" --root "$SOURCE_DIR" --layout source --allow-reviewed-history >/dev/null || return 1
    preflight_core_destination shared-review-gates || return 1
  fi
  if [[ "$MANAGED_PROFILES" == 1 ]]; then
    preflight_agent_target || return 1
    PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT_DIR/skills/loop-engineering/scripts/local_model_mapping.py" \
      installer-check "$CODEX_CUSTOM_AGENTS_DIR" || { warn "Refusing a local model mapping destination"; return 1; }
    validate_agent_profile_sources || return 1
    init_agent_target || return 1
  fi
  acquire_transaction_lock || return 1
  if ! prepare_managed_plan "$action" "$requested" || ! force_update_transaction "$requested"; then status=1; fi
  # Never remove a failed transaction that still holds an original.
  cleanup_managed_workspace || status=1
  if ! release_transaction_lock; then status=1; fi
  trap - EXIT INT HUP TERM
  return "$status"
}

cleanup_managed_workspace() {
  local index parent
  [[ -n "$TRANSACTION_DATA_DIR" && -d "$TRANSACTION_DATA_DIR" ]] || return 0
  for ((index=0; index<${#TX_BACKUPS[@]}; index++)); do
    [[ -n "${TX_BACKUPS[$index]}" ]] || continue
    parent="$(dirname "${TX_BACKUPS[$index]}")"
    while [[ "$parent" == "$TRANSACTION_DATA_DIR/"* ]]; do
      [[ -d "$parent" ]] || { parent="$(dirname "$parent")"; continue; }
      rmdir "$parent" 2>/dev/null || break
      parent="$(dirname "$parent")"
    done
  done
  if ! rmdir "$TRANSACTION_DATA_DIR" 2>/dev/null; then
    warn "Recovery or cleanup data preserved; inspect before retry: $TRANSACTION_DATA_DIR"
    return 1
  fi
}

install_group() {
  local group="$1" item
  info "Installing $group"
  ensure_owned_safe_directory "$CODEX_SKILLS_DIR" "CODEX_SKILLS_DIR target root" || return 1
  ensure_owned_safe_directory "$CODEX_TEMPLATES_DIR" "CODEX_TEMPLATES_DIR target root" || return 1
  for item in $(group_skills "$group"); do
    install_skill "$item"
  done
  for item in $(group_templates "$group"); do
    install_template "$item"
  done
  for item in $(group_agent_profiles "$group"); do
    install_agent_profile "$item"
  done
  verify_installed_core "$group" || return 1
  if [[ "$group" == "codex-agent-profiles" ]]; then
    record_agent_profile_state
  fi
  [[ "$group" != "codex-delivery-workflow" ]] || report_loop_cli_dependency
  record_state "install" "$group"
}

update_group() {
  local group="$1" force="$2" item
  info "Updating $group"
  ensure_owned_safe_directory "$CODEX_SKILLS_DIR" "CODEX_SKILLS_DIR target root" || return 1
  ensure_owned_safe_directory "$CODEX_TEMPLATES_DIR" "CODEX_TEMPLATES_DIR target root" || return 1
  for item in $(group_skills "$group"); do
    update_skill "$item" "$force" || return 1
  done
  for item in $(group_templates "$group"); do
    update_template "$item" "$force" || return 1
  done
  for item in $(group_agent_profiles "$group"); do
    update_agent_profile "$item" "$force" || return 1
  done
  verify_installed_core "$group" || return 1
  if [[ "$group" == "codex-agent-profiles" ]]; then
    record_agent_profile_state
  fi
  [[ "$group" != "codex-delivery-workflow" ]] || report_loop_cli_dependency
  record_state "update" "$group"
}

diff_skill() {
  local skill="$1" src dst
  src="$ROOT_DIR/skills/$skill"
  dst="$(safe_path_under_root "$CODEX_SKILLS_DIR" "$skill")" || return 1
  if [[ ! -d "$dst" ]]; then
    warn "missing installed skill: $skill"
    return 1
  fi
  diff -rq -x '__pycache__' -x '*.pyc' -x '.DS_Store' "$src" "$dst" || return 1
}

diff_template() {
  local rel="$1" target_rel src dst
  target_rel="$(template_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_TEMPLATES_DIR" "$target_rel")" || return 1
  if [[ ! -f "$dst" ]]; then
    warn "missing installed template: $target_rel"
    return 1
  fi
  diff -q "$src" "$dst" || return 1
}

diff_agent_profile() {
  local rel="$1" src dst target_rel
  target_rel="$(profile_target "$rel")"
  src="$ROOT_DIR/$rel"
  dst="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
  if [[ ! -f "$dst" ]]; then
    warn "missing installed agent profile: $target_rel"
    return 1
  fi
  diff -q "$src" "$dst" || return 1
}

diff_group() {
  local group="$1" item had_diff=0
  info "Diff $group"
  if [[ "$group" == "codex-agent-profiles" ]]; then
    preflight_agent_target || return 1
  fi
  for item in $(group_skills "$group"); do
    diff_skill "$item" || had_diff=1
  done
  for item in $(group_templates "$group"); do
    diff_template "$item" || had_diff=1
  done
  for item in $(group_agent_profiles "$group"); do
    diff_agent_profile "$item" || had_diff=1
  done
  return "$had_diff"
}

uninstall_group() {
  local group="$1" item target target_rel expected
  info "Uninstalling $group"
  if [[ "$group" == "codex-agent-profiles" ]]; then
    init_agent_target
  fi
  for item in $(group_skills "$group"); do
    target="$(safe_path_under_root "$CODEX_SKILLS_DIR" "$item")" || return 1
    rm -rf "$target"
    ok "removed skill $item"
  done
  for item in $(group_templates "$group"); do
    target_rel="$(template_target "$item")"
    target="$(safe_path_under_root "$CODEX_TEMPLATES_DIR" "$target_rel")" || return 1
    rm -f "$target"
    ok "removed template $target_rel"
  done
  if [[ "$group" == "codex-agent-profiles" ]]; then
    for item in $(group_agent_profiles "$group"); do
      target_rel="$(profile_target "$item")"
      target="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
      if [[ -e "$target" ]]; then
        expected=""
        if [[ -f "$PROFILE_STATE_FILE" ]]; then
          expected="$(awk -F '\t' -v name="$target_rel" '$1 == name { print $2; exit }' "$PROFILE_STATE_FILE")"
        fi
        if [[ -n "$expected" ]]; then
          [[ "$(file_sha256 "$target")" == "$expected" ]] || die "Refusing to remove modified agent profile: $target"
        elif ! diff -q "$ROOT_DIR/$item" "$target" >/dev/null 2>&1; then
          die "Refusing to remove agent profile without matching ownership evidence: $target"
        fi
      fi
    done
  fi
  for item in $(group_agent_profiles "$group"); do
    target_rel="$(profile_target "$item")"
    target="$(safe_path_under_root "$CODEX_CUSTOM_AGENTS_DIR" "$target_rel")" || return 1
    if [[ ! -e "$target" ]]; then
      warn "missing installed agent profile: $target_rel"
    else
      rm -f "$target"
      ok "removed agent profile $target_rel"
    fi
  done
  if [[ "$group" == "codex-agent-profiles" ]]; then
    rm -f "$PROFILE_STATE_FILE"
  fi
  record_state "uninstall" "$group"
}

cmd_list() {
  local group
  printf '%s\n' 'Use install, update or diff --native for shared review and delivery without session adapters or custom profiles.'
  printf '%s\n' 'Use install, update or diff --orchestrated to include CLI handoff and Desktop workflows without new custom profiles.'
  printf 'codex-dev-skills groups:\n\n'
  for group in $(all_groups); do
    printf '  %s\n    %s\n' "$group" "$(group_description "$group")"
    if [[ -n "$(group_deps "$group")" ]]; then
      printf '    depends_on: %s\n' "$(group_deps "$group")"
    fi
  done
}

cmd_status() {
  printf 'Codex skills target mode: %s\n' "$CODEX_DEV_SKILLS_TARGET"
  printf 'Codex skills target: %s\n' "$CODEX_SKILLS_DIR"
  if alternate_standard_skills_root >/dev/null; then
    printf 'Alternate discovery target: %s\n' "$(alternate_standard_skills_root)"
  fi
  printf 'Codex templates target: %s\n' "$CODEX_TEMPLATES_DIR"
  printf 'Custom agents target: %s\n' "$CODEX_CUSTOM_AGENTS_DIR"
  printf 'State file: %s\n\n' "$STATE_FILE"
  report_cross_root_skill_collisions
  printf '\n'
  if [[ -f "$STATE_FILE" ]]; then
    tail -50 "$STATE_FILE"
  else
    printf 'No install state recorded yet.\n'
  fi
}

cmd_manifest() {
  local group item
  for group in $(all_groups); do
    for item in $(group_skills "$group"); do
      printf '%s source: skills/%s\n' "$group" "$item"
    done
    for item in $(group_templates "$group"); do
      printf '%s source: %s\n' "$group" "$item"
    done
    for item in $(group_agent_profiles "$group"); do
      printf '%s source: %s\n' "$group" "$item"
    done
  done
}

run_for_groups() {
  local action="$1" requested="$2" force="${3:-0}" group failed=0 expanded has_agent_profiles=0
  expanded="$(expand_groups "$requested")"
  for group in $expanded; do
    [[ "$group" != "codex-agent-profiles" ]] || has_agent_profiles=1
  done
  if [[ "$has_agent_profiles" -eq 1 && ( "$action" == "install" || "$action" == "update" ) ]]; then
    init_agent_target
  fi
  for group in $expanded; do
    case "$action" in
      install) install_group "$group" ;;
      update) update_group "$group" "$force" || failed=1 ;;
      diff) diff_group "$group" || failed=1 ;;
    esac
  done
  return "$failed"
}

cmd_uninstall() {
  local requested="" yes=0 group
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --all) requested="--all"; shift ;;
      --native|--orchestrated) die "$1 is not an uninstall selector" ;;
      --yes) yes=1; shift ;;
      --source) [[ $# -ge 2 ]] || die "Missing --source path"; SOURCE_DIR="$2"; shift 2 ;;
      --previous-source) [[ $# -ge 2 ]] || die "Missing --previous-source path"; PREVIOUS_SOURCE_DIR="$2"; shift 2 ;;
      *) requested="$1"; shift ;;
    esac
  done
  [[ -n "$requested" ]] || die "Usage: ./install.sh uninstall <group> --yes"
  if [[ "$yes" -ne 1 ]]; then
    warn "Uninstall removes installed Codex skills/templates/profiles for the selected group."
    warn "Re-run with --yes after reviewing the target group."
    return 2
  fi
  if [[ "$requested" == "codex-agent-profiles" ]]; then
    preflight_agent_target
    run_managed_transaction uninstall "$requested"
  else
    preflight_uninstall_cross_root "$requested"
    preflight_uninstall_same_root "$requested"
    preflight_targets
    run_managed_transaction uninstall "$requested"
  fi
}

check_workflow_selectors() {
  local selector
  [[ "$#" -gt 1 ]] || return 0
  for selector in "$@"; do
    case "$selector" in
      --native|--orchestrated) die "$selector cannot be combined with another selector" ;;
    esac
  done
}

main() {
  local cmd="${1:-}" requested="" force=0 selectors=0
  [[ -n "$cmd" ]] || { usage; exit 1; }
  shift || true

  case "$cmd" in
    list) cmd_list; return ;;
    manifest) cmd_manifest; return ;;
    status) cmd_status; return ;;
    -h|--help|help) usage; return ;;
  esac

  case "$cmd" in
    install|update)
      while [[ $# -gt 0 ]]; do
        case "$1" in
          --force) force=1; shift ;;
          --source) [[ $# -ge 2 ]] || die "Missing --source path"; SOURCE_DIR="$2"; shift 2 ;;
          --previous-source) [[ $# -ge 2 ]] || die "Missing --previous-source path"; PREVIOUS_SOURCE_DIR="$2"; shift 2 ;;
          *)
            selectors=$((selectors + 1))
            if [[ "$selectors" -gt 1 ]]; then check_workflow_selectors "$requested" "$1"; fi
            requested="$1"; shift ;;
        esac
      done
      [[ -n "$requested" ]] || die "Usage: ./install.sh $cmd <group> [--source path] [--previous-source path]" ;;
    diff)
      [[ -n "${1:-}" ]] || die "Usage: ./install.sh diff <group>"
      check_workflow_selectors "$@"
      requested="$1" ;;
    uninstall) : ;;
    *) usage; die "Unknown command: $cmd" ;;
  esac

  case "$cmd" in
    install|update)
      preflight_targets
      preflight_cross_root_skill_collisions "$requested"
      run_managed_transaction "$cmd" "$requested"
      ;;
    diff)
      preflight_targets
      run_for_groups diff "$requested"
      ;;
    uninstall) cmd_uninstall "$@" ;;
  esac
}

main "$@"
