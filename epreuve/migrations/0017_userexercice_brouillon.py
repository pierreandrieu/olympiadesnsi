from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("epreuve", "0016_deplacer_lien_groupe_epreuve")]
    operations = [
        migrations.AddField(
            model_name="userexercice", name="code_brouillon",
            field=models.TextField(null=True, blank=True, editable=False),
        ),
        migrations.AddField(
            model_name="userexercice", name="revision_brouillon",
            field=models.PositiveIntegerField(default=0, editable=False),
        ),
    ]
