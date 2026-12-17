-- Ejecutar una vez en base nueva, como propietario, en una ventana sin tráfico.
BEGIN;
DO $$
DECLARE t text; dirty boolean;
BEGIN
 IF current_database() <> 'aads_events_prod' OR current_user='aads_runtime' THEN
   RAISE EXCEPTION 'Se requiere la base nueva y su propietario';
 END IF;
 FOR t IN SELECT tablename FROM pg_tables WHERE schemaname='public'
   AND (tablename LIKE 'aula_%' OR tablename IN ('auth_user','django_session','django_admin_log'))
   AND tablename NOT IN ('aula_evento','aula_laboratorio')
 LOOP
   EXECUTE format('SELECT EXISTS(SELECT FROM public.%I)',t) INTO dirty;
   IF dirty THEN RAISE EXCEPTION 'Se encontraron registros en %',t; END IF;
 END LOOP;
 IF (SELECT count(*) FROM public.aula_evento)<>1 OR NOT EXISTS(SELECT FROM public.aula_evento WHERE id=1)
    OR (SELECT array_agg(codigo::text ORDER BY codigo) FROM public.aula_laboratorio)
       IS DISTINCT FROM ARRAY['LAB-001','LAB-003','LAB-005']
 THEN RAISE EXCEPTION 'Catálogo incorrecto'; END IF;
END $$;
UPDATE public.aula_evento SET fase='preparacion',abierto=false,sala=false,evaluacion=false,meet='',aviso='',instrucciones='';
UPDATE public.aula_laboratorio SET publicado=false;
REVOKE ALL ON DATABASE aads_events_prod FROM PUBLIC;
GRANT CONNECT ON DATABASE aads_events_prod TO aads_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO aads_runtime;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO aads_runtime;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO aads_runtime;
GRANT INSERT,UPDATE,DELETE ON django_session TO aads_runtime;
GRANT INSERT ON django_admin_log,auth_user TO aads_runtime;
GRANT UPDATE(password,last_login) ON auth_user TO aads_runtime;
GRANT INSERT,UPDATE ON aula_inscripcion,aula_avance,aula_correosaliente,aula_resultado,
 aula_certificado,aula_incidencia,aula_limite,aula_intento,aula_solicitud TO aads_runtime;
GRANT DELETE ON aula_limite TO aads_runtime;
GRANT UPDATE ON aula_evento,aula_laboratorio TO aads_runtime;
GRANT UPDATE(ultimo,reservas) ON aula_factor TO aads_runtime;
CREATE TABLE public.aads_release(fingerprint text NOT NULL CHECK(fingerprint ~ '^[0-9a-f]{64}$'));
INSERT INTO public.aads_release VALUES (:'fingerprint');
GRANT SELECT ON public.aads_release TO aads_runtime;
COMMIT;
