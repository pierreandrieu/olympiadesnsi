from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("inscription", "0022_compteenseignant")]
    operations = [
        migrations.AddField(
            model_name="inscriptionolympiades",
            name="associations_confirmees_le",
            field=models.DateTimeField(null=True, blank=True, editable=False),
        ),
    ]
