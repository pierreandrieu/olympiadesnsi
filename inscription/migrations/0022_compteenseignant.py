from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("inscription", "0021_anonymat_participation_pratique"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="CompteEnseignant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False,
                                           verbose_name="ID")),
                ("email_connexion", models.EmailField(max_length=100, unique=True)),
                ("date_creation", models.DateTimeField(auto_now_add=True)),
                ("inscripteur", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,
                    related_name="compte_enseignant", to="inscription.inscripteurexterne")),
                ("utilisateur", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,
                    related_name="compte_enseignant", to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
