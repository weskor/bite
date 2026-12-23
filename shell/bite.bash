# bite key bindings for bash. In ~/.bashrc:  source /path/to/bite.bash
#   Ctrl-R  search history     Ctrl-T  insert paths     Alt-C  cd into a directory
[[ $- == *i* ]] || return 0

__bite_history() {
  local picked
  # Newest first, one NUL-ended entry per command, duplicates dropped.
  picked=$(set +o pipefail
    HISTTIMEFORMAT='' builtin fc -lnr -2147483648 2>/dev/null |
      awk 'function out() { if (NR > 1 && !seen[e]++) printf "%s%c", e, 0 }
           /^\t/ { out(); e = substr($0, 2); sub(/^[ *]/, "", e); next }
           { e = e "\n" $0 } END { if (NR && !seen[e]++) printf "%s%c", e, 0 }' |
      bite --read0 --scheme history --height "${BITE_HEIGHT:-40%}" --query "$READLINE_LINE") || return
  READLINE_LINE=$picked
  READLINE_POINT=${#READLINE_LINE}
}

__bite_paths() { # $1: f for files and directories, d for directories only
  if command -v bfd >/dev/null; then
    if [[ $1 == d ]]; then command bfd --type d; else command bfd; fi
  elif command -v fd >/dev/null; then
    if [[ $1 == d ]]; then command fd --type d; else command fd; fi
  elif [[ $1 == d ]]; then
    command find . -mindepth 1 -name .git -prune -o -type d -print 2>/dev/null | sed 's|^\./||'
  else
    command find . -mindepth 1 -name .git -prune -o -print 2>/dev/null | sed 's|^\./||'
  fi
}

__bite_insert_paths() {
  local line text=
  while IFS= read -r line; do printf -v line '%q' "$line"; text+="$line "; done \
    < <(__bite_paths f | bite -m --reverse --height "${BITE_HEIGHT:-40%}")
  READLINE_LINE=${READLINE_LINE:0:READLINE_POINT}$text${READLINE_LINE:READLINE_POINT}
  READLINE_POINT=$((READLINE_POINT + ${#text}))
}

__bite_cd() {
  local dir
  dir=$(__bite_paths d | bite --reverse --height "${BITE_HEIGHT:-40%}") && printf 'builtin cd -- %q' "$dir"
}

bind -m emacs-standard -x '"\C-r": __bite_history'
bind -m emacs-standard -x '"\C-t": __bite_insert_paths'
bind -m vi-insert -x '"\C-r": __bite_history'
bind -m vi-insert -x '"\C-t": __bite_insert_paths'
bind -m emacs-standard '"\er": redraw-current-line'
bind -m emacs-standard '"\ec": " \C-b\C-k \C-u`__bite_cd`\e\C-e\er\C-m\C-y\C-h\e \C-y\ey\C-x\C-x\C-d"'
