from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('aula', '0010_identificadores')]
    operations = [
        migrations.AlterField(
            model_name='inscripcion',
            name='correo',
            field=models.EmailField(blank=True, max_length=254, null=True, unique=True),
        ),
    ]
