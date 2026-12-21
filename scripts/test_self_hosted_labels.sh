#!/usr/bin/env bash
# Exercise the real guard with temporary YAML documents.
set -euo pipefail
dir=$(mktemp -d)
trap 'rm -f "$dir/job.yaml" && rmdir "$dir"' EXIT
check() {
  local expected=$1 value=$2 actual=0
  printf 'jobs:\n  test:\n    runs-on: %s\n' "$value" > "$dir/job.yaml"
  bash "$(dirname "$0")/check_self_hosted_labels.sh" "$dir" >/dev/null 2>&1 || actual=$?
  if [[ "$actual" != "$expected" ]]; then
    echo "Expected $expected, received $actual for $value" >&2
    exit 1
  fi
}
check 0 'ubuntu-24.04'
check 0 '[self-hosted, Windows, X64]'
check 0 $'\n      - self-hosted\n      - Linux'
check 0 $'\n      labels: [self-hosted, Linux]'
check 1 '[self-hosted, unapproved]'
check 1 $'\n      - self-hosted\n      - unapproved'
check 1 $'\n      labels:\n        - self-hosted\n        - unapproved'
check 1 'self-hosted'
check 1 '[self-hosted, Linux, unapproved]'
check 1 '[unclosed'
