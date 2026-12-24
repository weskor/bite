# bite key bindings for bash. In ~/.bashrc:  source /path/to/bite.bash
#   Ctrl-R  search history     Ctrl-T  insert paths     Alt-C  cd into a directory
#   p [query]                  go to a project or git worktree
# BITE_KEYS=0 leaves the three keys alone. BITE_PROJECTS holds the folders your projects are in,
# separated by colons; default ~/workspace.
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

__bite_projects() { # every project and its git worktrees, the latest commit or checkout first
  local IFS=$' \t\n' root dir line git seen=$'\n' roots
  local -a found=() marks=()
  IFS=: read -ra roots <<< "${BITE_PROJECTS:-$HOME/workspace}"
  while IFS= read -r dir; do
    [[ -d $dir && $seen != *$'\n'"$dir"$'\n'* ]] || continue
    seen+=$dir$'\n'
    git=$dir/.git
    if [[ -f $git ]]; then
      IFS= read -r line < "$git"
      git=${line#gitdir: }
      [[ $git == /* ]] || git=$dir/$git
    fi
    found+=("$dir")
    if [[ -f $git/logs/HEAD ]]; then marks+=("$git/logs/HEAD"); else marks+=("$dir"); fi
  done < <(
    for root in "${roots[@]}"; do
      [[ -n $root ]] || continue
      for dir in "${root%/}"/*/; do
        dir=${dir%/}
        [[ -d $dir ]] || continue
        printf '%s\n' "$dir"
        [[ -d $dir/.git/worktrees ]] || continue
        command git -C "$dir" worktree list --porcelain 2>/dev/null | sed -n 's/^worktree //p'
      done
    done)
  (( ${#found[@]} )) || return 0
  paste <(command stat -L -c %Y -- "${marks[@]}" 2>/dev/null || command stat -L -f %m -- "${marks[@]}") \
    <(printf '%s\n' "${found[@]}") | sort -s -k1,1nr | cut -f2- |
    while IFS= read -r dir; do
      if [[ $dir == "$HOME"/* ]]; then dir="~${dir#"$HOME"}"; fi
      printf '%s\n' "$dir"
    done
}

__bite_project_preview='d={}
case $d in "~/"*) d=$HOME/${d#"~/"} ;; esac
cd -- "$d" || exit
if git rev-parse --git-dir >/dev/null 2>&1; then
  export GIT_OPTIONAL_LOCKS=0
  git -c color.status=always status -sb | head -n 12
  echo
  git log -n 15 --color=always --format="%C(yellow)%h%C(reset) %s %C(blue)(%cr)%C(reset)"
else
  ls
fi'

p() {
  local dir list
  list=$(__bite_projects)
  if [[ -z $list ]]; then
    printf 'p: no projects in %s; set BITE_PROJECTS to the folders that hold yours\n' "${BITE_PROJECTS:-$HOME/workspace}" >&2
    return 1
  fi
  dir=$(printf '%s\n' "$list" | bite --reverse --scheme path --height "${BITE_HEIGHT:-60%}" \
    --prompt 'project> ' --query "$*" --select-1 --preview "$__bite_project_preview") || return
  if [[ $dir == '~/'* ]]; then dir=$HOME/${dir#'~/'}; fi
  builtin cd -- "$dir"
}

[[ ${BITE_KEYS:-1} == 0 ]] && return 0
bind -m emacs-standard -x '"\C-r": __bite_history'
bind -m emacs-standard -x '"\C-t": __bite_insert_paths'
bind -m vi-insert -x '"\C-r": __bite_history'
bind -m vi-insert -x '"\C-t": __bite_insert_paths'
bind -m emacs-standard '"\er": redraw-current-line'
bind -m emacs-standard '"\ec": " \C-b\C-k \C-u`__bite_cd`\e\C-e\er\C-m\C-y\C-h\e \C-y\ey\C-x\C-x\C-d"'
