# 📋 CLIENTE QUERIES - REFERENCIA RÁPIDA

Generated: 2026-04-13T20:50:10.228539

## Estado de Tickets Activos (Sin Closed, Rejected, Done)

### Clientes Configurados


### INTERBARGE (Project ID: 12)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 12 OR p.parent_id = 12)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

### COT (Project ID: 180)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 180 OR p.parent_id = 180)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

### FRATELLI (Project ID: 122)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 122 OR p.parent_id = 122)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

### GF (Project ID: 11)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 11 OR p.parent_id = 11)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

### CAB (Sin Proyecto OP)

⚠️ No tiene proyecto configurado en OpenProject.

### VOY (Project ID: 107)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 107 OR p.parent_id = 107)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

### RIP (Project ID: 124)

```sql
SELECT s.name as status, COUNT(*) as count
FROM work_packages wp
JOIN statuses s ON s.id = wp.status_id
JOIN projects p ON p.id = wp.project_id
WHERE (p.id = 124 OR p.parent_id = 124)
AND p.active = true
AND s.id NOT IN (12, 14, 15)  -- Closed, Rejected, Done
GROUP BY s.id, s.name
ORDER BY s.name;
```

## Horas Semanales (Todos los Clientes)

```sql
SELECT u.firstname, u.lastname, p.name as proyecto, COALESCE(SUM(te.hours), 0) as hours
FROM time_entries te
JOIN users u ON u.id = te.user_id
JOIN projects p ON p.id = te.project_id
WHERE te.spent_on BETWEEN '2026-04-07' AND '2026-04-13'
AND p.id IN (12, 180, 122, 11, 107, 124)
GROUP BY u.id, u.firstname, u.lastname, p.id, p.name
ORDER BY p.name, hours DESC;
```

## Recursos

- **API OpenProject**: https://project.binetz.com/api/v3
- **Wiki Binetz**: https://wiki.binetz.com
- **Teams Channels**: Weeklys de Clientes
