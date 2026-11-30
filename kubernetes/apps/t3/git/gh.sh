#!/bin/sh
set -eu

# Read the token from the memory-backed mount at invocation.
GH_TOKEN=$(cat /opt/coder-credentials/github-token)
export GH_TOKEN
exec /opt/coder/bin/gh-real "$@"
