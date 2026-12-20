#!/usr/bin/env bash
# Check workflow files for disallowed self-hosted runner labels.
#
# Rec 3 from AAR aar-recs-implementation (2026-08-19): extract the guardrail
# bash logic from ci-policy-guardrails.yml into a standalone script so it
# can be tested locally without CI.
#
# Approved: [self-hosted, Windows, X64] (anvil-windows-hummbl-io)
#           [self-hosted, Linux]       (hummbl-runner-isolated)
# Disallowed: everything else with `self-hosted` in runs-on
#
# Requires Ruby 3.1+ with the standard Psych YAML parser.
# Usage:
#   bash scripts/check_self_hosted_labels.sh [path/to/file.yml ...]
#   bash scripts/check_self_hosted_labels.sh .github/workflows/  # directory
#
# Exit codes:
#   0 = no disallowed self-hosted labels
#   1 = one or more disallowed labels found
set -euo pipefail

shopt -s nullglob dotglob
FILES=()

if [ "$#" -eq 0 ]; then
  # Default: scan .github/workflows/
  if [ -d ".github/workflows" ]; then
    for f in .github/workflows/*.yml .github/workflows/*.yaml; do
      [ -f "$f" ] && FILES+=("$f")
    done
  fi
else
  for arg in "$@"; do
    if [ -d "$arg" ]; then
      for f in "$arg"/*.yml "$arg"/*.yaml; do
        [ -f "$f" ] && FILES+=("$f")
      done
    elif [ -f "$arg" ]; then
      FILES+=("$arg")
    fi
  done
fi

if [ "${#FILES[@]}" -eq 0 ]; then
  echo "No workflow files to check."
  exit 0
fi

# Parse job definitions, including flow and block forms of lists and maps.
# This is a static label check. It does not evaluate Actions expressions.
ruby -rpsych - "${FILES[@]}" <<'RUBY'
approved = [%w[self-hosted Windows X64], %w[self-hosted Linux]]
violations = 0
ARGV.each do |path|
  begin
    doc = Psych.safe_load_file(path, aliases: true)
  rescue Psych::Exception, SystemCallError
    abort "Cannot parse workflow #{path.inspect}"
  end
  unless doc.is_a?(Hash) && doc["jobs"].is_a?(Hash)
    abort "Missing jobs in #{path.inspect}"
  end
  doc["jobs"].each do |name, job|
    abort "Invalid job in #{path.inspect}" unless job.is_a?(Hash)
    next unless job.key?("runs-on")
    runner = job["runs-on"]
    labels = runner.is_a?(Hash) ? runner["labels"] : runner
    next if labels.nil? && runner.is_a?(Hash) && runner.key?("group")
    labels = [labels] unless labels.is_a?(Array)
    unless !labels.empty? && labels.all? { |label| label.is_a?(String) }
      abort "Invalid runner labels in #{path.inspect}"
    end
    next unless labels.any? { |label| label.downcase.include?("self-hosted") }
    next if approved.include?(labels)
    warn "Disallowed self-hosted labels in #{path.inspect}, job #{name.inspect}"
    violations += 1
  end
end
abort "FAIL: #{violations} disallowed self-hosted runner selection(s)." if violations.positive?
puts "PASS: no disallowed self-hosted labels."
RUBY
