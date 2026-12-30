#!/usr/bin/env bash
set -euo pipefail

fail() { printf '%s\n' "$*" >&2; exit 1; }
confirm() {
    local answer
    read -r -p "$1 [s/N] " answer && [[ $answer == [sS] ]]
}

[[ $(uname -sm) == 'Linux x86_64' ]] || fail 'Requer Ubuntu x86-64.'
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
base="$HOME/.local/share/tothless"
venv="$base/venv"
bin="$HOME/.local/bin"
entry="$bin/tothless"
for dir in "$HOME/.local" "$HOME/.local/share" "$base" "$venv" "$venv/bin" "$bin"; do
    [[ ! -L $dir ]] || fail "Diretório simbólico recusado: $dir"
done
if [[ -e $entry || -L $entry ]]; then
    [[ $(readlink -- "$entry") == "$venv/bin/tothless" ]] || fail "Já existe $entry."
fi
if command -v tothless >/dev/null && [[ $(command -v tothless) != "$entry" ]]; then
    fail "Outro comando tothless encontrado: $(command -v tothless)"
fi
if [[ -e $venv && ! -f $venv/.tothless ]]; then
    fail "Ambiente desconhecido em $venv."
fi

if [[ -x "$venv/bin/tothless" && -L "$entry" ]] &&
    "$venv/bin/python" -I -c 'import importlib.metadata as m; m.version("tothless")' 2>/dev/null; then
    exec "$venv/bin/python" -I "$root/upgrade.py"
fi

python=/usr/bin/python3
check_python() {
    "$python" -I -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 12))'
}
if ! check_python 2>/dev/null; then
    confirm 'Instalar python3 e python3-venv com sudo apt-get?' || fail 'Instalação cancelada.'
    sudo apt-get install python3 python3-venv
    check_python || fail 'Requer Python 3.12+ com venv e pip.'
fi

if [[ ! -d $venv ]]; then
    mkdir -p -- "$base"
    mkdir -m 700 -- "$venv"
    touch "$venv/.tothless"
fi
"$python" -I -m venv "$venv"
if command -v uv >/dev/null; then
    uv pip install --python "$venv/bin/python" --reinstall-package tothless "$root"
else
    "$venv/bin/python" -I -m pip --isolated install --upgrade "$root"
fi
"$venv/bin/tothless" --help >/dev/null
"$venv/bin/python" -I -c 'import sys; from config_setup.updates import register; register(sys.argv[1])' "$root/dist" 2>/dev/null || printf 'Origem local não registrada. Consulte tl update --help.\n' >&2
mkdir -p -- "$bin"
[[ -L $entry ]] || ln -sT -- "$venv/bin/tothless" "$entry"
printf 'CLI instalado em %s\n' "$entry"

short="$bin/tl"
if [[ -L $short && $(readlink -- "$short") == "$entry" ]]; then
    printf 'Atalho já instalado em %s\n' "$short"
elif command -v tl >/dev/null || [[ -e $short || -L $short ]]; then
    printf 'Atalho tl ocupado. Use tothless.\n'
else
    ln -sT -- "$entry" "$short"
    printf 'Atalho instalado em %s\n' "$short"
fi

if [[ :$PATH: != *":$bin:"* ]]; then
    line='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$PATH:$HOME/.local/bin" ;; esac'
    profile="$HOME/.profile"
    [[ ! -L $profile ]] || fail "Não alterei o link $profile."
    if ! grep -Fqx -- "$line" "$profile" 2>/dev/null && confirm "Adicionar $bin ao PATH em $profile?"; then
        printf '\n%s\n' "$line" >> "$profile"
    fi
    printf 'Para usar nesta sessão, execute export PATH="$PATH:$HOME/.local/bin"\n'
fi
