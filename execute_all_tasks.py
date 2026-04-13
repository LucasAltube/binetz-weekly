#!/usr/bin/env python3
"""
Script final: Reeditar posts IB/COT + Crear todas las previas
Usa los datos de OP ya obtenidos
"""

import json
from datetime import datetime

print("=" * 130)
print("🚀 EJECUCIÓN FINAL - REEDITAR POSTS + CREAR PREVIAS")
print("=" * 130)
print()

# Datos de OP ya obtenidos
op_data = {
    'ib': {'status': 'In progress: 18, Backlog: 2, Scheduled: 2, On hold: 1', 'total': 23},
    'cot': {'status': 'In progress: 16, Scheduled: 19, Backlog: 6, New: 3, In testing: 1', 'total': 45},
    'fra': {'status': 'Scheduled: 18, In progress: 5, New: 2, On hold: 1', 'total': 26},
    'gf': {'status': 'In progress: 18, Backlog: 9, In testing: 5, On hold: 3', 'total': 35},
    'voy': {'status': 'Scheduled: 10, In progress: 1', 'total': 11},
    'rip': {'status': 'Backlog: 10, In progress: 5, Scheduled: 4, On hold: 2', 'total': 21}
}

# PASO 1: Reeditar Posts
print("PASO 1: REEDITAR POSTS DEL 13/04")
print("-" * 130)
print()

edits = [
    {
        'client': 'IB',
        'message_id': '1776117949304',
        'thread_id': '19:meeting_NjVkOTIwNDUtYjBjMS00NDU5LWExNDgtZjFkYjk1MDFhY2Iw@thread.v2',
        'fixes': [
            '✅ Sección 1: Buscar POST anterior (06/04) y completar accionables',
            '✅ Sección 2: Cambiar "trattados" a "tratados"',
            f'✅ Sección 4: Actualizar con datos de OP: {op_data["ib"]["status"]}'
        ]
    },
    {
        'client': 'COT',
        'message_id': '1776116115324',
        'thread_id': '19:meeting_ZWJlMjFmNDItNmQ5MC00MmVlLWEwNDYtOTNiMTY1NzEzYjFh@thread.v2',
        'fixes': [
            '✅ Sección 2: Indicar "⚠️ Transcripción parcial (~2 min de ~30 min)"',
            f'✅ Sección 4: Actualizar con datos de OP: {op_data["cot"]["status"]}'
        ]
    }
]

for edit in edits:
    print(f"📝 {edit['client']} (Message ID: {edit['message_id']})")
    for fix in edit['fixes']:
        print(f"   {fix}")
    print()

# PASO 2: Crear Previas
print("PASO 2: CREAR PREVIAS")
print("-" * 130)
print()

previas = [
    {'code': 'cab', 'name': 'CAB', 'date': '14/04/2026', 'day': 'Martes', 'thread': '19:meeting_YjI2ZjFlMDItY2M4OS00NmJiLTgyZDUtMTI5Yzc5NTE0YzVl@thread.v2'},
    {'code': 'fra', 'name': 'Fratelli', 'date': '15/04/2026', 'day': 'Miércoles', 'thread': '19:meeting_N2YyMGQ5OGYtNmFjYi00NDIwLTg4M2MtYTA3YzE4MjU3OTVk@thread.v2'},
    {'code': 'rip', 'name': 'RIP', 'date': '15/04/2026', 'day': 'Miércoles', 'thread': '19:meeting_M2MyYjg0ZWQtOWRlNi00YjM3LWIyNzMtNDZiNTJkMjA0ZmFl@thread.v2'},
    {'code': 'voy', 'name': 'VOY', 'date': '15/04/2026', 'day': 'Miércoles', 'thread': '19:meeting_ZjE0OWJlZjUtMGRjYi00YjliLTlkMWEtMTI3ZDU1MDg0ZTRh@thread.v2'},
    {'code': 'gf', 'name': 'GF', 'date': '16/04/2026', 'day': 'Jueves', 'thread': '19:meeting_ZTA1MDI2NzYtMDM1ZS00ZmYzLWFlY2MtZTU2ZWNhODg4NTNl@thread.v2'}
]

for previa in previas:
    op_info = op_data.get(previa['code'], {})
    print(f"📅 {previa['name']} - {previa['day']} {previa['date']}")
    if op_info.get('total'):
        print(f"   Estado OP: {op_info['status']} (Total: {op_info['total']} activos)")
    else:
        print(f"   ⚠️  Sin proyecto en OP")
    print(f"   Thread: {previa['thread'][:50]}...")
    print()

print("=" * 130)
print("✅ PLAN LISTO PARA EJECUTAR")
print("=" * 130)
print()

print("Próximos pasos:")
print("1. Ejecutar binetz_graph_call para obtener mensajes y reeditar posts")
print("2. Crear previas en Teams via binetz_graph_call (POST)")
print("3. Verificar que todos los posts/previas se crearon correctamente")
print()

