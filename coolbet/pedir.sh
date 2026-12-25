#!/usr/bin/env bash
# Uso (en la rama coolbet, con pedido.json ya editado): bash coolbet/pedir.sh
# Sube el pedido, espera la corrida y deja el resultado en /tmp/coolbet.json
set -euo pipefail
R=repos/andrxxsv122/betano-cuotas
cd "$(dirname "$0")/.."
[ "$(git branch --show-current)" = coolbet ] || { echo "ERROR: cambia a la rama coolbet"; exit 1; }
git add coolbet/pedido.json
if git diff --cached --quiet; then echo "ERROR: el pedido no cambió; edita el campo \"id\""; exit 1; fi
git commit -q -m "Pedido Coolbet $(TZ=America/Santiago date '+%Y-%m-%d %H:%M')" -- coolbet/pedido.json
git push -q origin coolbet
SHA=$(git rev-parse HEAD); ID=""
for _ in $(seq 1 45); do
  sleep 6
  L=$(gh api "$R/actions/runs?head_sha=$SHA" --jq '.workflow_runs[]|select(.name=="Cuotas Coolbet a pedido")|[.id,.status]|@tsv')
  if [ "$(echo "$L" | cut -f2)" = completed ]; then ID=$(echo "$L" | cut -f1); break; fi
done
[ -n "$ID" ] || { echo "ERROR: la corrida no terminó a tiempo"; exit 1; }
J=$(gh api "$R/actions/runs/$ID/jobs" --jq '.jobs[0].id')
gh api "$R/actions/jobs/$J/logs" | sed 's/^[0-9T:.Z-]* //' > /tmp/coolbet_log.txt
sed -n '/^INICIO_JSON/,/^FIN_JSON/p' /tmp/coolbet_log.txt | sed '1d;$d' > /tmp/coolbet.json
grep -E '^(calendario|partidos:|ERROR|sha256|créditos)' /tmp/coolbet_log.txt | tail -5
