#!/bin/bash
# Bot de Weeklys - Trigger diario para cron
#
# CRON (crontab -e en el servidor):
#   0 21 * * 1-5 /ruta/absoluta/weekly.sh >> /var/log/weekly_bot.log 2>&1
#   Nota: 21h UTC = 18h ARG (UTC-3)
#
# PRE-REQUISITO: autenticar una vez en el servidor antes del primer cron:
#   cd /ruta/al/proyecto && python auth.py
#   (solo necesario una vez cada ~90 días)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
elif [ -f "$SCRIPT_DIR/venv/bin/activate" ]; then
    source "$SCRIPT_DIR/venv/bin/activate"
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] === Iniciando bot de weeklys ==="

if ! python auth.py --verify; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] Token inválido o expirado."
    echo "Re-autenticar manualmente: cd $SCRIPT_DIR && python auth.py"
    exit 1
fi

python bot.py "$@"
EXIT_CODE=$?
echo "[$(date '+%Y-%m-%d %H:%M:%S')] === Bot finalizado (exit: $EXIT_CODE) ==="
exit $EXIT_CODE
