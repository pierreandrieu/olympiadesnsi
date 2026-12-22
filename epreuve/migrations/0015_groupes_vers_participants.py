from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("epreuve", "0014_alter_exercice_code_a_soumettre_and_more"),
        ("inscription", "0018_alter_inscriptiondomaine_epreuve_and_more"),
        ("participants", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # Les tables et les clés étrangères existent déjà.
            database_operations=[],
            state_operations=[
                migrations.AlterField(
                    model_name="epreuve",
                    name="groupes_participants",
                    field=models.ManyToManyField(
                        related_name="epreuves",
                        through="inscription.GroupeParticipeAEpreuve",
                        to="participants.groupeparticipant",
                    ),
                ),
            ],
        ),
    ]
