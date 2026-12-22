import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("epreuve", "0016_deplacer_lien_groupe_epreuve"),
        ("inscription", "0020_deplacer_lien_groupe_epreuve"),
    ]

    operations = [
        migrations.AddField(
            model_name="anonymatepreuveecrite",
            name="participation_pratique",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="codes_ecrits_associes",
                to="epreuve.userepreuve",
            ),
        ),
    ]
