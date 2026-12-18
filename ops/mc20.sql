-- Aplicar una sola vez después de 0008 y del sello original, sin tráfico.
BEGIN;
SET LOCAL search_path = public, pg_catalog;
SET LOCAL lock_timeout = '5s';
LOCK TABLE aula_evento, aula_laboratorio, aula_modulo IN SHARE ROW EXCLUSIVE MODE;
DO $$
BEGIN
 IF current_database() <> 'aads_events_prod' OR current_user <> pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='aula_modulo'::regclass))
 OR current_user='aads_runtime' OR (SELECT count(*) FROM aads_release)<>1
 OR NOT EXISTS (SELECT FROM django_migrations WHERE app='aula' AND name='0008_mc20')
 OR NOT EXISTS (SELECT FROM aula_evento WHERE id=1 AND fase='preparacion' AND NOT abierto AND NOT sala AND NOT evaluacion)
 OR EXISTS (SELECT FROM aula_laboratorio WHERE publicado OR codigo LIKE 'MC20-%')
 OR EXISTS (SELECT FROM aula_modulo) OR EXISTS (SELECT FROM aula_inscripcion)
 THEN RAISE EXCEPTION 'Estado incompatible con instalación cerrada de MC20'; END IF;
END $$;
WITH labs AS (
 INSERT INTO aula_laboratorio(codigo,publicado)
 SELECT 'MC20-'||x,false FROM unnest(ARRAY['ET','I','II','III','V','IV','D','EV']) x
 RETURNING id,codigo
)
INSERT INTO aula_modulo(codigo,laboratorio_id,estado)
 SELECT substring(codigo FROM 6),id,'bloqueado' FROM labs;
GRANT SELECT,UPDATE ON aula_modulo TO aads_runtime;
GRANT SELECT,INSERT,UPDATE ON aula_material,aula_cuaderno TO aads_runtime;
GRANT USAGE ON SEQUENCE aula_material_id_seq,aula_cuaderno_id_seq TO aads_runtime;
COMMIT;
