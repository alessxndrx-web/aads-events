# Certificación de Respaldo y Restauración PostgreSQL y UTF-8 — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Motor**: PostgreSQL 15.20 (`x86_64-pc-linux-gnu`), codificación `UTF8`, locale `C.UTF-8`.
- **Bases aisladas utilizadas**: `aads_cert_src` (origen sintético) y `aads_cert_dst` (destino vacío aislado). No se tocó ninguna base de producción.

## 1. Procedimiento ejecutado (parámetros nativos sin redirecciones de shell)

1. Creación de bases UTF-8:
   - `createdb -h 127.0.0.1 -p 5432 -U postgres -E UTF8 aads_cert_src`
   - `createdb -h 127.0.0.1 -p 5432 -U postgres -E UTF8 aads_cert_dst`
2. Migraciones en origen (`python manage.py migrate --noinput`) y carga de datos sintéticos completos.
3. Respaldo en formato custom con archivo nativo `-f`:
   - `pg_dump -h 127.0.0.1 -p 5432 -U postgres -d aads_cert_src -Fc -Z 6 -f aads_cert.dump`
   - Tamaño resultante: `61 KB`, código de salida `0`.
4. Restauración estricta en destino vacío:
   - `pg_restore -h 127.0.0.1 -p 5432 -U postgres -d aads_cert_dst --no-owner --exit-on-error aads_cert.dump`
   - Código de salida `0`.
5. Verificación de esquema:
   - `python manage.py migrate --check` sobre `aads_cert_dst` → código de salida `0` (`22` migraciones registradas).

## 2. Verificación de conteos e integridad

| Modelo / Tabla | Origen (`aads_cert_src`) | Destino (`aads_cert_dst`) | Estado |
|---|---:|---:|---|
| `auth_user` (`User`) | 6 | 6 | Exacto |
| `aula_evento` (`Evento`) | 1 | 1 | Exacto |
| `aula_laboratorio` (`Laboratorio`) | 3 | 3 | Exacto |
| `aula_inscripcion` (`Inscripcion`) | 5 | 5 | Exacto |
| `aula_avance` (`Avance`) | 3 | 3 | Exacto |
| `aula_intento` (`Intento`) | 3 | 3 | Exacto |
| `aula_resultado` (`Resultado`) | 1 | 1 | Exacto |
| `aula_certificado` (`Certificado`) | 2 | 2 | Exacto |
| `aula_incidencia` (`Incidencia`) | 1 | 1 | Exacto |
| `aula_solicitud` (`Solicitud`) | 1 | 1 | Exacto |
| `aula_factor` (`Factor` MFA) | 1 | 1 | Exacto |
| `aula_limite` (`Limite`) | 1 | 1 | Exacto |
| `django_admin_log` (`LogEntry`) | 1 | 1 | Exacto |
| `django_migrations` | 22 | 22 | Exacto |

## 3. Comprobaciones de UTF-8, UUID y criptografía MFA
- **Tildes y Unicode verificados sin alteración**: `Sofía Núñez-Pérez`, `José Ángel Muñoz`, `Andrés Güell · Ωmega`, `María José O’Connor`, `Lucía Peña (日本語/Ümlaut)` y justificaciones de intentos con `áéíóúñ`.
- **UUIDs exactos**: coincidencia bit a bit en `Inscripcion.codigo`, `Inscripcion.nonce`, `Certificado.verificacion` y `Factor.version`.
- **Datos binarios de MFA (`Factor.secreto`)**: descifrado exitoso mediante Fernet con la clave de prueba y validación positiva de un código `pyotp.TOTP` generado en vivo contra la semilla restaurada.
- **Relaciones**: claves foráneas entre `User`, `Inscripcion`, `Avance`, `Intento`, `Resultado`, `Certificado`, `Solicitud`, `Factor` y `LogEntry` intactas.

## 4. Veredicto
- **PostgreSQL y UTF-8 (local aislado)**: **GO**.
- **Nota operativa**: Repetir el mismo comando `pg_dump -Fc -f ...` y `pg_restore --no-owner --exit-on-error` contra la instancia administrada de staging (Neon PostgreSQL) antes de producción.
