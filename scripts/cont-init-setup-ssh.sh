#!/bin/sh
# Run as root during cont-init — copy host SSH keys so user hermes can read them.
set -eu
/opt/hermes/setup-host-ssh.sh
