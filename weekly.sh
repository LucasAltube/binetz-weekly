#!/bin/bash
# Bot de Weeklys - Trigger diario
# Corre todos los días a las 18:00 Argentina via cron
# Instalación: crontab -e
# 0 18 * * 1-5 /path/aweekly.sh >> /tmp/weekly_bot.log 2>&1

cd "$(dirname "$0")"

opencode --no-stream "Ejecutar las weeklys de la semana actual para todos los clientes. Procesar POST para reuniones que ya ocurrieron y PREVIA para las que aún no occurred. Generar los mensajes HTML y publicarlos en los chats de Teams correspondientes. Respetar las reglas del skill: usar transcripts, actualizar accionables anteriores, consultar OP para tickets y horas."