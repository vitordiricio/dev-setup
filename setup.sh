#!/usr/bin/env bash
# Sets up a new Linux or macOS machine in one command: terminal tools, fonts, prompt, ble.sh, atuin and Herdr with the warp-gruvbox layout.
#
#   ./setup.sh                    everything; extra options go to scripts/install.sh
#   ./setup.sh --resume           also enables conversation recovery (Linux only, see docs/recovery.md)
#   ./setup.sh --no-ghostty       skips the Ghostty terminal and its config
#   ./setup.sh --no-packages      skips apt/Homebrew packages (no sudo)
#   ./setup.sh --only-dotfiles    only copies the prompt, Ghostty and font files again
#   ./setup.sh --save-dotfiles    copies this machine's prompt/Ghostty files back into dotfiles/ (to commit)
#
# Safe to run again: it installs only what's missing, and backs up any config it replaces as *.bak-<date>.
# Written for bash 3.2 too, the one macOS ships: no arrays, so nothing empty is expanded under set -u.
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
DOT="$ROOT/dotfiles"
BIN="$HOME/.local/bin"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
STAMP=$(date +%Y%m%d-%H%M%S)

case "$(uname -s)" in
  Linux) OS=linux FONTS="${XDG_DATA_HOME:-$HOME/.local/share}/fonts" ;;
  Darwin) OS=mac FONTS="$HOME/Library/Fonts" ;;
  *) echo "Sistema não suportado: $(uname -s) (só Linux e macOS)" >&2; exit 1 ;;
esac

packages=1 ghostty=1 only_dotfiles=0 save=0 herdr_args=""
for arg in "$@"; do
  case "$arg" in
    --no-packages|--no-apt) packages=0 ;;
    --no-ghostty) ghostty=0 ;;
    --only-dotfiles) only_dotfiles=1 ;;
    --save-dotfiles) save=1 ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --resume)
      if [[ $OS == mac ]]; then echo "Aviso: --resume só funciona no Linux; seguindo sem ele." >&2
      else herdr_args="$herdr_args $arg"; fi ;;
    *) herdr_args="$herdr_args $arg" ;;
  esac
done
[[ -n $herdr_args ]] || herdr_args=" --ctrl-v"

step() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }
ok() { printf '    %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
pretty() { local tilde='~'; printf '%s' "${1/#"$HOME"/$tilde}"; }

# Copies src to dst. If dst exists and differs, it's kept as dst.bak-<date> first.
place() {
  local src=$1 dst=$2 mode=${3:-644}
  mkdir -p "$(dirname "$dst")"
  if [[ -e $dst ]] && cmp -s "$src" "$dst"; then ok "igual: $(pretty "$dst")"; return; fi
  if [[ -e $dst ]]; then cp -p "$dst" "$dst.bak-$STAMP"; ok "backup: $(pretty "$dst").bak-$STAMP"; fi
  install -m "$mode" "$src" "$dst"
  ok "instalado: $(pretty "$dst")"
}

# --- Linux: apt ---------------------------------------------------------------

apt_packages() {
  # gawk: ble.sh is much slower with mawk, Ubuntu's default awk.
  local want="curl git jq python3 fontconfig tar xz-utils gawk eza" missing="" available="" p
  if (( ghostty )); then want="$want ghostty"; fi
  for p in $want; do dpkg -s "$p" >/dev/null 2>&1 || missing="$missing $p"; done
  if [[ -z $missing ]]; then ok "tudo instalado"; return; fi
  if (( ! packages )) || ! have apt-get; then ok "faltando (instale manualmente):$missing"; return; fi
  sudo apt-get update -qq
  for p in $missing; do
    if apt-cache show "$p" >/dev/null 2>&1; then available="$available $p"; else ok "não existe no apt desta distro: $p"; fi
  done
  [[ -n $available ]] || return 0
  ok "instalando:$available"
  # shellcheck disable=SC2086 # word splitting is the point
  sudo apt-get install -y $available
}

linux_starship() {
  step "Starship"
  if have starship; then ok "já instalado: $(starship --version | head -1)"; return; fi
  mkdir -p "$BIN"
  curl -fsSL https://starship.rs/install.sh | sh -s -- --yes --bin-dir "$BIN"
}

linux_nerd_font() {
  step "JetBrainsMono Nerd Font"
  if [[ -n $(fc-list 'JetBrainsMono Nerd Font' family 2>/dev/null) ]]; then ok "já instalada"; return; fi
  local tmp; tmp=$(mktemp -d)
  curl -fsSL -o "$tmp/font.tar.xz" https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.tar.xz
  mkdir -p "$FONTS/JetBrainsMonoNerdFont"
  tar -xJf "$tmp/font.tar.xz" -C "$FONTS/JetBrainsMonoNerdFont" --wildcards 'JetBrainsMonoNerdFont-*.ttf'
  rm -rf "$tmp"
  ok "instalada em $(pretty "$FONTS")/JetBrainsMonoNerdFont"
}

# --- macOS: Homebrew ----------------------------------------------------------

brew_env() {
  local b
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x $b ]]; then eval "$("$b" shellenv)"; return 0; fi
  done
  return 1
}

brew_packages() {
  if ! have brew && ! brew_env; then
    if (( ! packages )); then ok "Homebrew ausente; pulei os pacotes"; return; fi
    ok "instalando o Homebrew (pede a senha do Mac)"
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    brew_env
  fi
  # bash 4+ and coreutils (gtimeout) for prompt-account; python 3.11+ for scripts/install.py.
  local formulae="bash coreutils jq git python eza starship" casks="font-jetbrains-mono-nerd-font" missing="" p
  if (( ghostty )); then casks="$casks ghostty"; fi
  # Autosuggestions and highlighting: ble.sh for bash, two plugins for zsh (the macOS default).
  case "${SHELL##*/}" in
    zsh) formulae="$formulae zsh-autosuggestions zsh-syntax-highlighting" ;;
    bash) formulae="$formulae gawk" ;;
  esac
  for p in $formulae; do brew list --formula "$p" >/dev/null 2>&1 || missing="$missing $p"; done
  if [[ -n $missing ]]; then
    if (( packages )); then
      ok "instalando:$missing"
      # shellcheck disable=SC2086
      brew install $missing
    else ok "faltando (brew install):$missing"; fi
  fi
  local casks_missing=""
  for p in $casks; do brew list --cask "$p" >/dev/null 2>&1 || casks_missing="$casks_missing $p"; done
  # Ghostty or the font may have come from elsewhere (a .dmg, a manual copy).
  if [[ $casks_missing == *" ghostty"* && -d /Applications/Ghostty.app ]]; then
    casks_missing=${casks_missing/ ghostty/}
  fi
  if [[ $casks_missing == *font-jetbrains* ]] && ls "$FONTS"/JetBrainsMonoNerdFont-* >/dev/null 2>&1; then
    casks_missing=${casks_missing/ font-jetbrains-mono-nerd-font/}
  fi
  if [[ -n $casks_missing ]]; then
    if (( packages )); then
      ok "instalando:$casks_missing"
      # shellcheck disable=SC2086
      brew install --cask $casks_missing
    else ok "faltando (brew install --cask):$casks_missing"; fi
  fi
  if [[ -z $missing && -z $casks_missing ]]; then ok "tudo instalado"; fi
}

# --- Both ---------------------------------------------------------------------

# ble.sh is for bash: always on Linux, on macOS only if the login shell is bash.
wants_blesh() { [[ $OS == linux || ${SHELL##*/} == bash ]]; }

install_blesh() {
  step "ble.sh"
  if ! wants_blesh; then ok "pulado: o shell é ${SHELL##*/} (usa os plugins do zsh)"; return; fi
  if [[ -f $HOME/.local/share/blesh/ble.sh ]]; then ok "já instalado"; return; fi
  local tmp; tmp=$(mktemp -d)
  curl -fsSL https://github.com/akinomyoga/ble.sh/releases/download/nightly/ble-nightly.tar.xz | tar -xJf - -C "$tmp"
  bash "$tmp"/ble-nightly/ble.sh --install "$HOME/.local/share" >/dev/null 2>&1
  rm -rf "$tmp"
  ok "instalado em ~/.local/share/blesh"
}

ATUIN="$HOME/.atuin/bin/atuin"

install_atuin() {
  step "atuin"
  if have atuin || [[ -x $ATUIN ]]; then ok "já instalado"; return; fi
  # The binary installer, without setup.atuin.sh: that one asks questions and edits rc files; rc.sh does the init.
  curl --proto '=https' --tlsv1.2 -fsSL https://github.com/atuinsh/atuin/releases/latest/download/atuin-installer.sh |
    ATUIN_NO_MODIFY_PATH=1 sh -s -- --quiet
  ok "instalado em ~/.atuin/bin"
}

# atuin's config path, as atuin itself reports it (~/.atuin/config.toml in current versions).
atuin_config() {
  local a path=""
  a=$(command -v atuin 2>/dev/null || echo "$ATUIN")
  [[ -x $a ]] && path=$("$a" info 2>/dev/null | sed -n 's/^client config: "\(.*\)"$/\1/p')
  printf '%s' "${path:-$HOME/.atuin/config.toml}"
}

atuin_dotfiles() {
  local a fresh=0; a=$(command -v atuin 2>/dev/null || echo "$ATUIN")
  [[ -x $a ]] || return 0
  # Checked before running atuin at all: any atuin command creates an empty database.
  [[ -f $HOME/.atuin/data/history.db || -f ${XDG_DATA_HOME:-$HOME/.local/share}/atuin/history.db ]] || fresh=1
  place "$DOT/atuin/config.toml" "$(atuin_config)" 600
  # First time only: bring the existing shell history in.
  if (( fresh )); then
    "$a" import auto >/dev/null 2>&1 && ok "histórico do shell importado no atuin" || true
  fi
}

# Adds a line that sources rc.sh to an rc file, once.
hook_rc() {
  local rc=$1 marker="# >>> dev-setup >>>"
  if grep -qF "$marker" "$rc" 2>/dev/null; then ok "$(pretty "$rc") já carrega o dev-setup"; return; fi
  printf '\n%s\n[ -f "%s" ] && . "%s"\n%s\n' "$marker" \
    '${XDG_CONFIG_HOME:-$HOME/.config}/dev-setup/rc.sh' \
    '${XDG_CONFIG_HOME:-$HOME/.config}/dev-setup/rc.sh' \
    "# <<< dev-setup <<<" >>"$rc"
  ok "$(pretty "$rc") agora carrega ~/.config/dev-setup/rc.sh"
}

# macOS Terminal starts bash as a login shell, which reads ~/.bash_profile, not ~/.bashrc.
hook_bash_profile() {
  local p="$HOME/.bash_profile"
  if grep -qF '.bashrc' "$p" 2>/dev/null; then return; fi
  printf '\n[ -f ~/.bashrc ] && . ~/.bashrc\n' >>"$p"
  ok "~/.bash_profile agora carrega ~/.bashrc"
}

install_dotfiles() {
  step "Prompt, Ghostty e ícones"
  place "$DOT/starship.toml" "$CONFIG/starship.toml"
  place "$DOT/bin/prompt-account" "$BIN/prompt-account" 755
  place "$DOT/bin/prompt-git-status" "$BIN/prompt-git-status" 755
  # Ghostty reads ~/.config/ghostty on macOS as well.
  if (( ghostty )); then place "$DOT/ghostty/config.ghostty" "$CONFIG/ghostty/config.ghostty"; fi
  place "$DOT/fonts/PromptIcons.ttf" "$FONTS/PromptIcons.ttf"
  place "$DOT/shell/rc.sh" "$CONFIG/dev-setup/rc.sh"
  if wants_blesh; then place "$DOT/blesh/init.sh" "$CONFIG/blesh/init.sh"; fi
  atuin_dotfiles
  if have fc-cache; then fc-cache -f >/dev/null && ok "cache de fontes atualizado"; fi

  # The login shell's rc file (zsh is the macOS default), plus ~/.bashrc on Linux.
  case "${SHELL##*/}" in
    zsh) hook_rc "$HOME/.zshrc" ;;
    bash) hook_rc "$HOME/.bashrc"; if [[ $OS == mac ]]; then hook_bash_profile; fi ;;
  esac
  if [[ $OS == linux && ${SHELL##*/} != bash ]]; then hook_rc "$HOME/.bashrc"; fi
}

# The reverse of install_dotfiles: live files -> repo, for files that changed.
save_dotfiles() {
  step "Copiando desta máquina para dotfiles/"
  local pair src dst
  for pair in "$CONFIG/starship.toml:starship.toml" "$BIN/prompt-account:bin/prompt-account" \
              "$BIN/prompt-git-status:bin/prompt-git-status" "$CONFIG/ghostty/config.ghostty:ghostty/config.ghostty" \
              "$CONFIG/dev-setup/rc.sh:shell/rc.sh" "$CONFIG/blesh/init.sh:blesh/init.sh" \
              "$(atuin_config):atuin/config.toml"; do
    src=${pair%%:*} dst="$DOT/${pair#*:}"
    if [[ ! -f $src ]]; then ok "não existe: $(pretty "$src")"; continue; fi
    if cmp -s "$src" "$dst"; then continue; fi
    cp "$src" "$dst"; ok "atualizado: dotfiles/${pair#*:}"
  done
  ok "Revise com: git -C \"$ROOT\" diff -- dotfiles"
}

install_herdr() {
  step "Herdr App"
  if have herdr-app || [[ -x $BIN/herdr-app ]]; then ok "já instalado"; else
    curl -fsSL https://releases.herdr.dev/app/install.sh | sh
  fi
  local args=$herdr_args
  # --activate needs an open Herdr window; on a fresh machine there's none yet.
  if { pgrep -x herdr-app || pgrep -x Herdr; } >/dev/null 2>&1 &&
     [[ " $args " != *" --activate "* && " $args " != *" --dry-run "* ]]; then
    args="$args --activate"
  fi
  step "Layout warp-gruvbox (scripts/install.sh$args)"
  # shellcheck disable=SC2086
  PATH="$BIN:$PATH" "$ROOT/scripts/install.sh" $args
  if [[ " $args " != *" --activate "* ]]; then
    ok "Abra o Herdr e rode: herdr-app do layout.switch --name warp-gruvbox"
  fi
}

if (( save )); then
  save_dotfiles
  exit 0
fi

if (( ! only_dotfiles )); then
  if [[ $OS == mac ]]; then
    step "Pacotes (Homebrew)"
    brew_packages
  else
    step "Pacotes do sistema (apt)"
    apt_packages
    linux_starship
    linux_nerd_font
  fi
  install_blesh
  install_atuin
fi
install_dotfiles
if (( ! only_dotfiles )); then install_herdr; fi

step "Pronto"
ok "Abra um terminal novo e recarregue o Ghostty, se usar."
