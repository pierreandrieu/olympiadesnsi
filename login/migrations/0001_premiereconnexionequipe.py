from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="PremiereConnexionEquipe",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False,
                                           verbose_name="ID")),
                ("date", models.DateTimeField()),
                ("equipe", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,
                                               related_name="premiere_connexion_equipe",
                                               to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "première connexion enregistrée",
                     "verbose_name_plural": "premières connexions enregistrées"},
        ),
    ]
