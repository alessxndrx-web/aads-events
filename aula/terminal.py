"""Archivos ficticios. Sin acceso al disco ni procesos externos."""
from .programa import ITEMS
LOG="15:41 302 inicio\n15:42 403 rectoria\n15:43 403 rectoria\n15:44 403 rectoria\n15:45 200 entrega 1089"
FILES={
2:("arquitectura.txt","Navegador · botón oculto\nAplicación · sesión estudiante\nAPI · política de permisos\nBase · expedientes"),
3:("http.log","E-01 GET exportar\nSesión estudiante válida\nHTTP 403 Forbidden"),
4:("casos.log","E-02 EST-104 200 entrega 1042\nTitular sin dato"),
5:("permisos.log","E-03 EST-104 200 entrega 1089\n1089 titular EST-219\nPolítica: solo titular"),
6:("catalogo.txt","E-04 200 catálogo\nCampos: títulos y fechas\nPolítica: acceso público"),
7:("revision.txt","C-01 · control de lectura\n01 sesión validada\n02 entrega localizada\n03 cotejo de titular ausente\n04 lectura registrada"),
8:("pruebas.log","C-02 A · texto unido a la consulta\nC-02 B · parámetros separados\nRegresión B · texto conservado como dato"),
9:("sesion.log",LOG),
10:("informe.txt","E-05 tres denegaciones\nProducto sin identificar\nVersión sin confirmar\nSeveridad sin calcular"),
11:("ia.txt","IA simulada · base comprometida\nIA simulada · revisar titularidad de 1089\nIA simulada · CVE crítico sin fuente"),
12:("agente.log","Entrada: ticket externo\nLectura: permitida\nEscritura: permitida\nAprobación humana: ausente")}
def files(n):
    label,body=FILES[n]
    return {label:body,'ficha.txt':ITEMS[n]['evidencia'],**({'sesion.log':LOG} if n in (10,11,12) else {})}

def inspected(n,trace):
    for cmd in trace.split('|'):
        parts=cmd.split()
        if not parts or parts[-1]!=FILES[n][0]:continue
        if len(parts)==2 and parts[0] in ('cat','head','tail'):return True
        if len(parts)==3 and parts[0]=='grep' and parts[1].lower() in FILES[n][1].lower():return True
    return False
