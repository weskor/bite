# bite key bindings for zsh. In ~/.zshrc:  source /path/to/bite.zsh
#   Ctrl-R  search history     Ctrl-T  insert paths     Alt-C  cd into a directory
[[ -o interactive ]] || return 0
zmodload -F zsh/parameter p:history 2>/dev/null

__bite_paths() { # $1: f for files and directories, d for directories only
  if (( $+commands[bfd] )); then
    if [[ $1 == d ]]; then command bfd --type d; else command bfd; fi
  elif (( $+commands[fd] )); then
    if [[ $1 == d ]]; then command fd --type d; else command fd; fi
  elif [[ $1 == d ]]; then
    command find . -mindepth 1 -name .git -prune -o -type d -print 2>/dev/null | sed 's|^\./||'
  else
    command find . -mindepth 1 -name .git -prune -o -print 2>/dev/null | sed 's|^\./||'
  fi
}

bite-history() {
  setopt localoptions pipefail no_aliases
  local picked
  # $history is newest first; (u) drops repeats.
  picked=$(printf '%s\0' "${(@u)history}" |
    bite --read0 --scheme history --height "${BITE_HEIGHT:-40%}" --query "$BUFFER") && BUFFER=$picked CURSOR=$#BUFFER
  zle reset-prompt
}

bite-paths() {
  setopt localoptions pipefail no_aliases
  local line
  __bite_paths f | bite -m --reverse --height "${BITE_HEIGHT:-40%}" | while IFS= read -r line; do LBUFFER+="${(q)line} "; done
  zle reset-prompt
}

bite-cd() {
  setopt localoptions pipefail no_aliases
  local dir
  dir=$(__bite_paths d | bite --reverse --height "${BITE_HEIGHT:-40%}") || { zle reset-prompt; return 0 }
  zle push-line
  BUFFER="builtin cd -- ${(q)dir:a}"
  zle accept-line
}

zle -N bite-history; zle -N bite-paths; zle -N bite-cd
for km in emacs viins; do
  bindkey -M $km '^R' bite-history
  bindkey -M $km '^T' bite-paths
  bindkey -M $km '\ec' bite-cd
done
unset km
