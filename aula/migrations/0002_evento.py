from django.db import migrations
def seed(apps,schema_editor):
    apps.get_model('aula','Evento').objects.create(pk=1)
    for n in ('001','003','005'):
        apps.get_model('aula','Laboratorio').objects.create(codigo='LAB-'+n)
class Migration(migrations.Migration):
    dependencies=[('aula','0001_initial')]
    operations=[migrations.RunPython(seed)]
