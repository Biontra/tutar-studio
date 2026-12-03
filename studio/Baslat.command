#!/bin/zsh
# Preserve the original macOS launcher path for existing links.
exec "${0:A:h}/start-studio.command" "$@"
