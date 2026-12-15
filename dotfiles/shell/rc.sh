# dev-setup shell setup, for bash and zsh. setup.sh copies this file to
# ~/.config/dev-setup/rc.sh and sources it from ~/.bashrc and/or ~/.zshrc.
#
# Each part checks for a function its own init defines, not an exported
# variable, so a shell started inside another one still sets itself up,
# and an rc file that already does it by hand isn't repeated.

for _hw_dir in "$HOME/.local/bin" "$HOME/.atuin/bin"; do
  case ":$PATH:" in *":$_hw_dir:"*) ;; *) [ -d "$_hw_dir" ] && export PATH="$_hw_dir:$PATH" ;; esac
done
unset _hw_dir

# eza: modern ls with icons
if command -v eza >/dev/null 2>&1; then
  alias ls='eza --icons --group-directories-first'
  alias ll='eza -la --icons --octal-permissions --group-directories-first'
  alias lt='eza --tree --level=2 --icons'
fi

case $- in *i*) ;; *) return 0 2>/dev/null ;; esac   # the rest is for interactive shells

if [ -n "${BASH_VERSION:-}" ]; then
  _hw_shell=bash
  # ble.sh: highlighting and grey autosuggestions as you type (not inside Warp, which has its own).
  if [ -z "${WARP_IS_LOCAL_SHELL_SESSION:-}" ] && ! declare -F ble-attach >/dev/null \
     && [ -f "$HOME/.local/share/blesh/ble.sh" ]; then
    source "$HOME/.local/share/blesh/ble.sh"
  fi
elif [ -n "${ZSH_VERSION:-}" ]; then
  _hw_shell=zsh
  # The zsh equivalents of ble.sh, from Homebrew (macOS) or the distro.
  for _hw_plugin in zsh-autosuggestions/zsh-autosuggestions.zsh zsh-syntax-highlighting/zsh-syntax-highlighting.zsh; do
    for _hw_prefix in /opt/homebrew/share /usr/local/share /usr/share /usr/share/zsh/plugins; do
      if [ -f "$_hw_prefix/$_hw_plugin" ]; then source "$_hw_prefix/$_hw_plugin"; break; fi
    done
  done
  unset _hw_plugin _hw_prefix
fi

if [ -n "${_hw_shell:-}" ]; then
  # Starship prompt
  if command -v starship >/dev/null 2>&1 \
     && ! typeset -f starship_precmd >/dev/null 2>&1 && ! typeset -f prompt_starship_precmd >/dev/null 2>&1; then
    eval "$(starship init $_hw_shell)"
  fi
  # atuin: searchable shell history on Ctrl+R and the up arrow
  if command -v atuin >/dev/null 2>&1 \
     && ! typeset -f __atuin_precmd >/dev/null 2>&1 && ! typeset -f _atuin_precmd >/dev/null 2>&1; then
    eval "$(atuin init $_hw_shell)"
  fi
fi
unset _hw_shell
