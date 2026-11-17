#!/usr/bin/env bash
# Build the site from the committed data and copy it to the web host with rsync.
#
# Usage: scripts/deploy.sh [--env FILE] [--dry-run]
#
# The env file (default: .env at the repo root) sets:
#   DEPLOY_HOST      SSH destination, for example "user@host". Empty: copy to a folder on this machine.
#   DEPLOY_PORT      SSH port. Optional; default 22.
#   DEPLOY_PATH      Target folder, for example "~/gov2.ro/liste/jurnalism". Required.
#                    "~/x" is x in the home folder of the target (local or remote).
#   DEPLOY_DELETE    "1" removes files in DEPLOY_PATH that the build does not contain.
#                    Use it only when DEPLOY_PATH holds this list and nothing else. Default 0.
#
# The script reads the env file as plain KEY=VALUE lines. It does not run the file as shell code.
#
# Steps: validate.py --publication, build.py into a temporary folder, rsync to the target.
# The script refuses to run when data/, scripts/ or site/ has uncommitted changes,
# so that the target always matches a commit. DEPLOY_ALLOW_DIRTY=1 skips that check.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT/.env"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --env) ENV_FILE="$2"; shift 2 ;;
    --dry-run|-n) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    *) echo "deploy: unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ ! -f "$ENV_FILE" ]; then
  echo "deploy: env file not found: $ENV_FILE (copy .env.example to .env)" >&2
  exit 2
fi
# Read KEY=VALUE lines as plain text. A leading "~" stays literal: it is the home folder of the target.
while IFS= read -r line || [ -n "$line" ]; do
  line="${line%$'\r'}"
  case "$line" in ''|'#'*) continue ;; esac
  key="${line%%=*}"; val="${line#*=}"
  key="${key//[[:space:]]/}"
  case "$val" in \"*\") val="${val:1:${#val}-2}" ;; \'*\') val="${val:1:${#val}-2}" ;; esac
  case "$key" in
    DEPLOY_PATH|DEPLOY_HOST|DEPLOY_PORT|DEPLOY_DELETE|DEPLOY_ALLOW_DIRTY) printf -v "$key" '%s' "$val" ;;
    *) echo "deploy: ignored unknown key in $ENV_FILE: $key" >&2 ;;
  esac
done < "$ENV_FILE"

DEPLOY_HOST="${DEPLOY_HOST:-}"
DEPLOY_PORT="${DEPLOY_PORT:-22}"
DEPLOY_DELETE="${DEPLOY_DELETE:-0}"
DEPLOY_PATH="${DEPLOY_PATH:-}"

case "$DEPLOY_PATH" in
  ""|"/"|"~"|"~/"|"."|"./")
    echo "deploy: DEPLOY_PATH is empty or unsafe: '$DEPLOY_PATH'" >&2; exit 2 ;;
esac
DEPLOY_PATH="${DEPLOY_PATH%/}"
# Over SSH, a path without a leading "/" is relative to the remote home folder.
case "$DEPLOY_PATH" in
  "~/"*) if [ -z "$DEPLOY_HOST" ]; then DEPLOY_PATH="$HOME/${DEPLOY_PATH#\~/}"; else DEPLOY_PATH="${DEPLOY_PATH#\~/}"; fi ;;
esac

cd "$ROOT"
WATCHED=(data/ scripts/ site/)
if [ "${DEPLOY_ALLOW_DIRTY:-0}" != "1" ] && [ -n "$(git status --porcelain -- "${WATCHED[@]}")" ]; then
  echo "deploy: uncommitted changes:" >&2
  git status --short -- "${WATCHED[@]}" >&2
  echo "Commit them, or set DEPLOY_ALLOW_DIRTY=1." >&2
  exit 1
fi

python3 scripts/validate.py --publication

BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
python3 scripts/build.py --site-dir "$BUILD"

OPTS=(-rlt --itemize-changes --exclude=.DS_Store)
if [ "$DEPLOY_DELETE" = "1" ]; then OPTS+=(--delete); fi
if [ "$DRY_RUN" = "1" ]; then OPTS+=(--dry-run); fi

REV="$(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain -- "${WATCHED[@]}")" ]; then REV="$REV-dirty"; fi
NOTE=""
if [ "$DRY_RUN" = "1" ]; then NOTE=" (dry run)"; fi

if [ -z "$DEPLOY_HOST" ]; then
  DEST="$DEPLOY_PATH/"
  [ "$DRY_RUN" = "1" ] || mkdir -p "$DEPLOY_PATH"
else
  OPTS+=(-e "ssh -p $DEPLOY_PORT")
  DEST="$DEPLOY_HOST:$DEPLOY_PATH/"
  [ "$DRY_RUN" = "1" ] || ssh -p "$DEPLOY_PORT" "$DEPLOY_HOST" "mkdir -p '$DEPLOY_PATH'"
fi

echo "deploy: $REV -> $DEST$NOTE"
rsync "${OPTS[@]}" "$BUILD/" "$DEST"
echo "deploy: done"
