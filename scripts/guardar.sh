#!/usr/bin/env bash
# Commit y push a la rama actual con barrera de privacidad (22/12/2026).  uso: guardar.sh "mensaje" ruta [ruta...]
set -uo pipefail
msg="$1"; shift
rama="${RAMA_DATOS:-prop-lab}"
git config user.name "cuotas-bot"
git config user.email "cuotas-bot@users.noreply.github.com"
for r in "$@"; do [ -e "$r" ] && git add -A -- "$r"; done
py=$(command -v python || command -v python3)
priv=0; "$py" scripts/privacidad.py preparados || priv=1   # los archivos con hallazgos ya salieron del commit
if ! git diff --cached --quiet; then
  git commit -q -m "$msg $(TZ=America/Santiago date '+%Y-%m-%d %H:%M')" || exit 1
  git stash -q --include-untracked 2>/dev/null || true
  ok=0
  for i in 1 2 3 4; do git pull -q --rebase origin "$rama" && git push -q origin "HEAD:$rama" && ok=1 && break; git rebase --abort 2>/dev/null; sleep $((5 * i)); done
  [ $ok = 1 ] || { echo "::error::No se pudo subir a $rama"; exit 1; }
  echo "Subido a $rama: $(git log -1 --format='%h %s')"
else echo "Sin cambios que guardar."; fi
exit $priv
