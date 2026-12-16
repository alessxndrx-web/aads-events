# Profiling de Rendimiento — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Entorno medido**: Linux x86_64, 2 vCPU, 7.8 GiB RAM, Python 3.11.2, Django 5.2.20, PostgreSQL 15.20 local.
- **Protección criptográfica**: Intacta (`Argon2PasswordHasher` por defecto de Django 5.2: `time_cost=2`, `memory_cost=102400` [100 MiB], `parallelism=8`). No se redujo ningún parámetro criptográfico.

## 1. Perfilado de Argon2id (CPU y contención de hilos)

| Escenario | Tiempo pared (ms) | p50 por hash (ms) | Máximo (ms) |
|---|---:|---:|---:|
| `make_password` (1 hilo) | 121.3 | 121.3 | 121.3 |
| `check_password` (1 hilo) | 111.7 | 111.7 | 111.7 |
| `make_password` (2 hilos, 4 hashes) | 379.9 | 185.8 | 208.3 |
| `make_password` (4 hilos, 8 hashes) | 805.7 | 394.4 | 451.4 |
| `make_password` (8 hilos, 16 hashes) | 2370.1 | 1058.0 | 1839.7 |

**Diagnóstico**: Cada hash Argon2id consume ~115–121 ms de CPU y 100 MiB transitorios con 8 carriles internos. Con 8 hilos concurrentes en 2 vCPU, la latencia por hash se multiplica ~9–10x por sobresuscripción de CPU y ancho de banda de memoria.

## 2. Reducción de consultas SQL por endpoint (PostgreSQL 15.20)

| Endpoint | Base `6a23f1f` (queries) | Optimizado Fase 1.2 (queries) | Reducción | Notas |
|---|---:|---:|---:|---|
| `GET /` (anónimo) | 1 | 1 | 0% | Solo `Evento` |
| `POST /?alta` | 23 | 11 | -52% | UPSERT atómico en `Limite` |
| `POST /verificar/` | 15 | 3 | -80% | UPSERT atómico sin `SAVEPOINT` |
| `POST /` (login) | 25 | 13 | -48% | UPSERT atómico |
| `GET /` (autenticado) | 13 | 8 | -38% | Sin duplicar `Inscripcion`/`Evento`/`Laboratorio` ni N+1 en `Avance` |
| `GET /?lab=LAB-001` | 13 | 8 | -38% | Igual que `GET /` |
| `POST /?lab=LAB-001` | 24 | 15 | -38% | UPSERT atómico + `Inscripcion` en request |
| `GET /estado/` (polling) | 12 (con escritura BD) | 5 (solo lectura) | -58% (-100% escrituras) | Rate limit en memoria (`limite_memoria`) |

## 3. Comparación de servidores WSGI (HTTP real contra PostgreSQL 15.20, 2 vCPU)

Cada usuario ejecuta flujo completo: `portal` → `alta` → `verificar` → `login` → `nav_inicio` → `nav_lab` → `polling` → `guardar` → `polling`. Cero errores (0 HTTP 429, 0 HTTP 5xx) en todas las configuraciones.

| Servidor | Usuarios | Wall (s) | Req/s | RSS (MB) | CPU (%) | `alta` p95 (ms) | `login` p95 (ms) | `nav_lab` p95 (ms) | `guardar` p95 (ms) | `polling` p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `waitress --threads=8` | 10 | 4.38 | 25.13 | 68.1 | 170.6 | 3283.1 | 1052.5 | 123.9 | 158.5 | 79.7 |
| `waitress --threads=4` | 10 | 2.73 | 40.28 | **63.6** | 158.2 | **1260.3** | 857.1 | 264.8 | 197.1 | 139.5 |
| `gunicorn 2w × 2t (gthread)` | 10 | 2.60 | 42.32 | 140.5 | 162.7 | 1436.8 | 1010.1 | 503.5 | 106.0 | 107.3 |
| `gunicorn 4w (sync)` | 10 | 2.74 | 40.09 | 255.6 | 166.9 | 1306.8 | 831.9 | 259.5 | 125.1 | 224.5 |
| `waitress --threads=8` | 25 | 6.58 | 41.80 | 68.2 | 166.3 | 2814.2 | 2362.5 | 597.0 | 221.4 | 468.2 |
| `waitress --threads=4` | 25 | 6.58 | 41.80 | **63.7** | 161.1 | 2742.4 | 2470.4 | **366.8** | 205.3 | **332.3** |
| `gunicorn 2w × 2t (gthread)` | 25 | 6.32 | 43.48 | 141.1 | 164.9 | **1759.3** | **1481.1** | 1289.9 | 811.2 | 612.4 |
| `gunicorn 4w (sync)` | 25 | 6.20 | 44.36 | 256.9 | 165.2 | 2146.1 | 2004.6 | 789.7 | **109.6** | 371.4 |

### Conclusión sobre servidor WSGI
- **Gunicorn no resuelve el cuello de botella de CPU de Argon2id**: en 2 vCPU, el throughput total se estabiliza en ~40–44 req/s en los 4 servidores porque la CPU está saturada (~160–170% de 200%).
- `gunicorn 4w (sync)` consume **256.9 MB RSS base** (4x más que Waitress); sumado a los buffers transitorios de Argon2id (100 MiB/hash), corre riesgo de **OOM kill** en instancias económicas de 512 MB RAM (p. ej. Render Starter USD 7/mes).
- `gunicorn 2w × 2t` degradó `nav_lab` (1289.9 ms) y `guardar` (811.2 ms) por encolamiento detrás de hilos con Argon2id.
- **`waitress --threads=4`** ofrece el mejor equilibrio para infraestructura de USD 0–15/mes: **63.7 MB RSS**, mejora de **-62% en `alta_p95` a 10 usuarios** frente a `--threads=8`, y mantiene `nav_lab` (366.8 ms) y `guardar` (205.3 ms) muy por debajo de los objetivos.

## 4. Impacto del envío síncrono de correo
En `6a23f1f`, `enviar()` bloqueaba la petición HTTP `POST /?alta` hasta completar `send_mail()` (hasta `EMAIL_TIMEOUT=8` s). Con `ASYNC_EMAIL=True` (activo por defecto en `LIVE`), `POST /?alta` persiste `envio='En proceso'` y delega el transporte SMTP a un `ThreadPoolExecutor(max_workers=4)` acotado sin infraestructura adicional, manteniendo la latencia HTTP independiente de la red SMTP.
