import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inscription", "0018_alter_inscriptiondomaine_epreuve_and_more"),
        ("participants", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # Les tables et les clés étrangères existent déjà.
            database_operations=[],
            state_operations=[
                migrations.AlterField(
                    model_name="groupeparticipeaepreuve",
                    name="groupe",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="participants.groupeparticipant",
                    ),
                ),
                migrations.AlterField(
                    model_name="inscriptionannales",
                    name="groupes_associes",
                    field=models.ManyToManyField(
                        blank=True,
                        related_name="inscriptions_annales_associees",
                        to="participants.groupeparticipant",
                    ),
                ),
                migrations.AlterField(
                    model_name="inscriptionolympiadesgroupe",
                    name="groupe",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="inscriptions_olympiades_associees",
                        to="participants.groupeparticipant",
                    ),
                ),
            ],
        ),
    ]
