# Ensayo local del 16 de diciembre de 2026 · parcial

Aplicación y script en 4e53d7f7e030cdb7f3c71df8b1d7c673300cc070. En PostgreSQL local descartable, preparar PGHOST=127.0.0.1, PGPORT, PGUSER, PGPASSWORD y una PGDATABASE vacía cuyo nombre empiece por aads_qa_. Usar AADS_EPHEMERAL_BENCH=yes y AADS_SECRET aleatorio exclusivo, sin variables de despliegue. Instalar las dependencias del proyecto y las versiones del JSON adjunto. Ejecutar desde la raíz.

```sh
python manage.py migrate
python manage.py test
python scripts/bench_soak.py 10800 15 soak13final.json
```

Waitress local con cuatro hilos, 15 alumnos sintéticos y un instructor. El guion distribuye los tres laboratorios en bloques de una hora con dos pausas de 90 segundos, polling, guardados, evaluación y reautenticación. Consulta /control/ por HTTP. Cambia aviso y disponibilidad mediante ORM al principio, sin demostrar la pausa del laboratorio ocupado desde la interfaz. La sesión nueva simula pérdida de cookies, no un corte real de red. Alumnos precargados, sin volumen de correo. 

Última muestra comprobada a los 5220 segundos. Los extractos y versiones están en benchmarks/partial_4e53d7f.json. Sin salida final verificada quedan pendientes duración completa, latencias, errores, máximos, CPU y evaluaciones persistidas. La memoria de una muestra no dimensiona Argon2id. No se ensayó en Vercel ni se presupone una solicitud por instancia. Sin aforo acreditado ni tasa sostenida de altas o logins. Solo tras autorizar apertura, observar 5 y luego 10 personas, deteniendo admisión ante errores, saturación o pérdida de progreso.

## Archivo histórico del 15 de diciembre

Conservar los resultados anteriores como referencias de sus entornos. Los nombres de los archivos históricos no permiten atribuir por sí solos cada ejecución a un árbol exacto. Las ráfagas no acreditan una clase de tres horas.

---

# Certificación de Capacidad y Carga — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Entorno medido**: Linux x86_64, **2 vCPU, 7.8 GiB RAM**, Python 3.11.2, Django 5.2.20, PostgreSQL 15.20 local.
- **Reproducibilidad**: Scripts en `scripts/bench_capacity.py` y `scripts/bench_soak.py`; resultados crudos JSON y freeze de dependencias en `benchmarks/` (`wsgi_compare_3ddabd5.json`, `progressive_3ddabd5.json`, `soak_fase1_3.json`, `environment_freeze.txt`).
- **Advertencia de extrapolación**: Estas cifras corresponden a **2 vCPU y 7.8 GiB RAM** con PostgreSQL local. **No se extrapolan directamente** a instancias de 0.5 vCPU / 512 MB RAM ni a entornos con latencia de red TLS hacia Neon PostgreSQL.

## 1. Carga progresiva en ráfaga (`3ddabd5`, `waitress --threads=4`)

| Usuarios concurrentes | Wall (s) | Sol. totales | Req/s | Errores (429/5xx) | CPU (%) | PG activas máx | `alta` p95 | `login` p95 | `nav_lab` p95 | `guardar` p95 | `polling` p95 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | 0.42 | 11 | 26.16 | 0 (0/0) | 107.0 | 1 | 179.7 ms | 127.2 ms | 8.1 ms | 12.7 ms | 5.6 ms |
| **5** | 1.30 | 55 | 42.15 | 0 (0/0) | 154.8 | 2 | 779.3 ms | 467.9 ms | 70.4 ms | 71.7 ms | 63.3 ms |
| **10** | 2.58 | 110 | 42.69 | 0 (0/0) | 160.3 | 2 | 1367.3 ms | 954.6 ms | 181.2 ms | 224.6 ms | 151.1 ms |
| **25** | 6.61 | 275 | 41.58 | 0 (0/0) | 158.6 | 3 | 2655.1 ms | 2359.1 ms | 447.8 ms | 210.3 ms | 249.9 ms |
| **50** | 13.52 | 550 | 40.69 | 0 (0/0) | 158.4 | 3 | 4962.8 ms | 4749.5 ms | 825.8 ms | 594.4 ms | 570.0 ms |

*Nota*: No se avanzó a 100 ni 200 usuarios concurrentes en ráfaga porque en 50 usuarios simultáneos con inscripción + login Argon2id en el mismo segundo se superan los umbrales de 3 s (`alta`) y 2 s (`login`).

## 2. Prueba prolongada representativa de Masterclass (Fase 1.3 — `benchmarks/soak_fase1_3.json`)

Simulación continua de **47.64 s** con **30 participantes sintéticos** (actividad intermitente, pausas de inactividad de 2.5 s, polling, apertura de los 3 laboratorios, guardado y recuperación de sesión) + **1 instructor** autenticado con MFA ejecutando `/control/`, avisos en vivo, pausa/reapertura de `LAB-005` y drenaje del outbox de correos:

- **Solicitudes totales**: 1,522 (`31.95 req/s`) | **Errores**: **0** (0 HTTP 429, 0 HTTP 5xx).
- **Pico real de memoria RSS del servidor (`waitress --threads=4`)**: **479.8 MB** (62 MB base + hasta 4 hashes Argon2id concurrentes × ~100 MiB transitorios cada uno).
- **CPU promedio**: **28.7%** (13.67 s de CPU en 47.64 s de reloj).
- **Conexiones PostgreSQL**: máx. 6 totales, máx. **2 activas**.
- **Outbox pendiente al cierre**: **0**.

| Operación | Solicitudes | Errores | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|---:|---:|
| `polling` (`/estado/`) | 690 | 0 | 4.0 | 73.1 | 1189.5 |
| `nav_lab` (`/?lab=...`) | 690 | 0 | 6.2 | 99.8 | 1071.2 |
| `guardar` (`POST /?lab=...`) | 90 | 0 | 81.0 | 267.9 | 1194.2 |
| `recuperacion_sesion` | 5 | 0 | 151.5 | 178.3 | 178.3 |
| `admin_control` (`/control/`) | 15 | 0 | 11.2 | 622.1 | 622.1 |
| `login` (30 escalonados) | 30 | 0 | 960.9 | 2120.1 | 2146.1 |

### Hallazgo crítico de memoria (Argon2id)
El muestreo continuo durante el soak test demostró que `waitress --threads=4` alcanza **479.8 MB RSS pico** durante picos de autenticación Argon2id (frente a ~62 MB en reposo). Por ello, en cualquier instancia persistente de 512 MB RAM **no deben usarse 4 hilos concurrentes** (riesgo real de OOM kill; reducir a `--threads=2` o escalar RAM ≥ 1 GB). En serverless medir concurrencia efectiva y memoria por instancia.

## 3. Criterio de capacidad final para el domingo 20/12/2026 (2:00 p. m., Nicaragua, 3 horas)
La capacidad anunciada al público deberá ser estrictamente el **menor valor** entre:
1. **Capacidad verificada de AADS Events en staging real** (pendiente de acreditar).
2. **Capacidad audiovisual confirmada** de la edición real de Google Meet disponible (cuentas personales gratuitas limitan llamadas grupales a 60 minutos).
3. **Capacidad operativa del instructor** para atender consultas en vivo durante 3 horas.
