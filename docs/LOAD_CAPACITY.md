# Certificación de Capacidad y Carga Progresiva — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Servidor probado**: `waitress --threads=4` + PostgreSQL 15.20 (`CONN_MAX_AGE=60`, `CONN_HEALTH_CHECKS=True`) en 2 vCPU / 7.8 GiB RAM.
- **Metodología**: Clientes HTTP reales (`urllib` con cookies, CSRF y cabecera `X-Forwarded-For`), ejecutando en paralelo el flujo completo: portada → inscripción (`alta`) → confirmación (`verificar`) → login → navegación autenticada (`nav_inicio`, `nav_lab`) → polling (`/estado/`) → guardado de progreso (`guardar`) → polling.

## 1. Carga progresiva con ráfaga completa (inscripción + verificación + login + aula simultáneos)

| Usuarios concurrentes | Wall (s) | Sol. totales | Throughput (req/s) | Errores (429/5xx) | RSS (MB) | CPU (%) | PG activas máx | `alta` p95 (obj <3000) | `login` p95 (obj <2000) | `nav_lab` p95 (obj <1000) | `guardar` p95 (obj <500) | `polling` p95 | Integridad (altas/intentos) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **1** | 0.42 | 11 | 26.16 | 0 (0/0) | 59.7 | 107.0 | 1 | **179.7 ms** ✅ | **127.2 ms** ✅ | **8.1 ms** ✅ | **12.7 ms** ✅ | 5.6 ms | 1 / 1 (0 pérdida) |
| **5** | 1.30 | 55 | 42.15 | 0 (0/0) | 60.5 | 154.8 | 2 | **779.3 ms** ✅ | **467.9 ms** ✅ | **70.4 ms** ✅ | **71.7 ms** ✅ | 63.3 ms | 5 / 5 (0 pérdida) |
| **10** | 2.58 | 110 | 42.69 | 0 (0/0) | 61.1 | 160.3 | 2 | **1367.3 ms** ✅ | **954.6 ms** ✅ | **181.2 ms** ✅ | **224.6 ms** ✅ | 151.1 ms | 10 / 10 (0 pérdida) |
| **25** | 6.61 | 275 | 41.58 | 0 (0/0) | 61.9 | 158.6 | 3 | **2655.1 ms** ✅ | **2359.1 ms** ⚠️ | **447.8 ms** ✅ | **210.3 ms** ✅ | 249.9 ms | 25 / 25 (0 pérdida) |
| **50** | 13.52 | 550 | 40.69 | 0 (0/0) | 62.3 | 158.4 | 3 | **4962.8 ms** ❌ | **4749.5 ms** ❌ | **825.8 ms** ✅ | **594.4 ms** ⚠️ | 570.0 ms | 50 / 50 (0 pérdida) |

### Detalle de percentiles en etapa de 50 usuarios concurrentes (ráfaga completa)
- `alta`: p50 = 2661.3 ms, p95 = 4962.8 ms, p99 = 4979.4 ms (0 errores)
- `verificar`: p50 = 115.4 ms, p95 = 2689.9 ms, p99 = 3208.9 ms (0 errores)
- `login`: p50 = 2918.4 ms, p95 = 4749.5 ms, p99 = 4868.1 ms (0 errores)
- `nav_lab`: p50 = 422.1 ms, p95 = 825.8 ms, p99 = 921.2 ms (0 errores)
- `guardar`: p50 = 384.6 ms, p95 = 594.4 ms, p99 = 616.3 ms (0 errores)
- `polling` (100 req): p50 = 372.2 ms, p95 = 570.0 ms, p99 = 575.1 ms (0 errores)

**Decisión de parada antes de 100 y 200**: Conforme a los criterios de la Fase 1.2, **no se escaló a 100 ni 200 usuarios concurrentes en ráfaga** porque en 50 usuarios simultáneos con inscripción + login Argon2id en el mismo segundo la CPU de 2 núcleos se satura (~158%) y `alta_p95` / `login_p95` superan los umbrales de 3 s y 2 s.

## 2. Escenario realista de clase en vivo (50 usuarios autenticados simultáneos, inscripción anticipada)

Con 50 participantes preinscritos y autenticados activando `LAB-001`, enviando polling y guardando progreso al mismo tiempo (200 peticiones HTTP simultáneas):
- **Tiempo pared**: 1.38 s | **Throughput**: 144.6 req/s | **Errores**: 0 (0 HTTP 429, 0 HTTP 5xx)
- `nav_lab`: p50 = 199.4 ms | **p95 = 454.4 ms** (< 1000 ms ✅) | p99 = 468.1 ms
- `guardar`: p50 = 339.7 ms | **p95 = 427.3 ms** (< 500 ms ✅) | p99 = 444.1 ms
- `polling`: p50 = 343.0 ms | **p95 = 468.4 ms** | p99 = 478.9 ms

## 3. Capacidad acreditada y veredicto
- **Veredicto**: **GO CONDICIONAL** (hasta **50 participantes simultáneos en clase** con preinscripción anticipada y acceso escalonado de 10–15 min antes del inicio, o hasta **15–20 registros/logins simultáneos por segundo** en 2 vCPU).
- **Condición obligatoria**: Repetir la prueba progresiva contra el entorno real de staging (TLS + latencia de red hacia Neon PostgreSQL + CPU real contratada) antes de anunciar cupos superiores a 50 participantes.
