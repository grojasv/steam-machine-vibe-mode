#!/bin/bash
# Runs inside Ubuntu: the T3 Code server that your Mac, PC or phone connects to.
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME" && exec t3 serve --port "${1:-3773}"
