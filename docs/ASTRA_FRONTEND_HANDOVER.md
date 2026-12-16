# Events · entrega técnica del 15 de diciembre de 2026

Candidato de aplicación 7763a3fe7f75ce9c0052029031dff9cc649356c0, espejo local 778df65. Cada árbol se comparó por SHA al publicarlo. PR #1 conserva su rama. La serie es acumulativa, revisar en orden. No integrar la recuperación por sí sola. Revertir en orden inverso. Antes de revertir migraciones de datos, ensayar restauración en una base nueva.

| PR | Rama | SHA GitHub | CI |
|---|---|---|---|
| [#2](https://github.com/alessxndrx-web/aads-events/pull/2) | integration/gemini-recovery | 8f3b6e04228f0df3739110f81fa15cf4c9cf33ae | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49716535497) |
| [#3](https://github.com/alessxndrx-web/aads-events/pull/3) | fix/holder-activation | 0310024998d56d4279459d3d2a4169c51571804b | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49717035414) |
| [#4](https://github.com/alessxndrx-web/aads-events/pull/4) | ui/editorial | 1b887bca9db98a738f916c6cc0cac91c925121d3 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49717060195) |
| [#5](https://github.com/alessxndrx-web/aads-events/pull/5) | ui/campus | cf17cabf554a5cf80ba09a70534c700190b5975c | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49717231863) |
| [#6](https://github.com/alessxndrx-web/aads-events/pull/6) | ui/rooms | 0989c05db60342d18361f4c5a2773fd7b3f5769b | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49717249371) |
| [#7](https://github.com/alessxndrx-web/aads-events/pull/7) | ui/rectoria | b8848ca6294235a3225ba9120713e866d9247f36 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49717316456) |
| [#8](https://github.com/alessxndrx-web/aads-events/pull/8) | qa/browser | ffa11fee0798fe4f0a139240b811ad75588b7ef5 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49718045127) |
| [#9](https://github.com/alessxndrx-web/aads-events/pull/9) | fix/bench-isolation | fe1fe43803abe61010915fa1aea3aa36dbbfd9c0 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49718283784) |
| [#10](https://github.com/alessxndrx-web/aads-events/pull/10) | fix/events-access | b1e9f7e64b764348f91193467240abdc5203c4f0 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49718494138) |
| [#11](https://github.com/alessxndrx-web/aads-events/pull/11) | ui/experience | 7763a3fe7f75ce9c0052029031dff9cc649356c0 | [success](https://github.com/alessxndrx-web/aads-events/actions/runs/49718648984) |

## Reproducción

Windows, Python 3.12, Django 5.2.20, Argon2 sin sustitución. Configurar AADS_SECRET aleatorio por entorno. Instalar requirements-test.txt y las dependencias de navegador de Playwright. Usar bases vacías y correo de memoria. Comandos del candidato con salida 0.

- python manage.py check y python manage.py makemigrations --check --dry-run. Sin incidencias ni cambios.
- python manage.py collectstatic --noinput antes de tests. Sin manifiesto la primera ejecución falló.
- python manage.py test en SQLite, 33 aprobados y 6 omitidos en 20,295 s.
- python manage.py migrate --noinput y python manage.py test en PostgreSQL 19 efímero, 39 aprobados en 42,661 s. GitHub valida por separado PostgreSQL 17.6.
- python ensayo.py chrome msedge pasó con inscripción adulta, enlace del buzón en memoria, creación de clave, reingreso, ocho decisiones, citas, filtro, orden, teclado, cambio de tema, pérdida de red, evaluación y acceso administrativo. TOTP primero y reserva en la segunda ejecución. No registra tiempo individual. Firefox de Playwright agotó 180 s al iniciar. Sin Safari, WebKit ni dispositivo real.
- El primer ensayo PostgreSQL del cambio de identidad falló en la comprobación de cuota. El límite usa ventanas fijas. Se fijó el reloj en esa prueba y se comprobó también la ventana siguiente. La causa temporal es plausible, no demostrada. El límite de lectura sigue por proceso.
- No hay suite recuperada de 49. No se afirma equivalencia. Los casos opcionales de Hypothesis requieren dependencias aparte. El workflow usa pipefail para que tee no oculte fallos. No se inyectó un fallo deliberado remoto.

## Capacidad y datos

Evidencia local de scripts/bench_capacity.py progressive waitress en 53968dc y scripts/bench_soak.py 45 10 en el mismo árbol. Servidor Waitress de cuatro hilos. PostgreSQL 19 local, PGHOST 127.0.0.1, PGDATABASE aads_qa_* desechable, AADS_EPHEMERAL_BENCH=yes. Los scripts borran cuotas del entorno de ensayo y generan usuarios sintéticos. Nunca ejecutar sobre staging compartido. 1/5/10 sin error HTTP. 10 usuarios tuvieron p95 de acceso 715,5 ms. Segundo ensayo de 47,5 s con 10 usuarios y 1 instructor, 514 muestras, 0 errores según umbrales del script, 483,6 MB RSS máximo. Algunos 302 y 409 se permiten en el guion. Un 302 por sí solo no demuestra acierto académico. El guion usa token firmado localmente y no mide correo externo. Medición anterior a #10 y #11, repetir sobre el candidato en infraestructura objetivo.

En fe1fe43 se pobló una base temporal con scripts/cert_pg_restore.py populate, se migró una segunda, se copiaron tablas con COPY y se sincronizaron secuencias. verify comprobó UTF-8, UUID, MFA, 23 migraciones y un correo pendiente. No se probó recuperación de un backup del proveedor ni pg_dump. Los JSON de evidence conservan las mediciones, sin las semillas ni los logs del motor.
