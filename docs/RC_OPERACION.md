# Cierre operativo

A. Dominio propio ya controlado y verificado. Usar AADS_HOST con el nombre exacto y AADS_PRODUCTION_AUTH con release@ seguido del mismo nombre. Omitir AADS_VERCEL_PRODUCTION_HOST. Requiere validación DNS y TLS antes de abrir.

B. Sin dominio propio usar únicamente el alias estable del proyecto productivo que Vercel identifica en VERCEL_PROJECT_PRODUCTION_URL. Requiere autorización escrita del nombre exacto, AADS_HOST idéntico, la autorización anterior y AADS_VERCEL_PRODUCTION_HOST idéntico, exclusivamente en Production. Si el proveedor informa otro dominio, detenerse. No copiar variables del proyecto de ensayo ni cambiar su protección. El mantenimiento fuera de Vercel usa portal.maintenance con el mismo alias y autorización, sin variables VERCEL ni servidor HTTP. Ningún hostname ha sido autorizado.
