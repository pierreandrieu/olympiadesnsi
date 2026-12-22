import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("epreuve", "0015_groupes_vers_participants"),
        ("inscription", "0019_groupes_vers_participants"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # La table, ses contraintes et ses index existent déjà.
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="GroupeParticipeAEpreuve",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        (
                            "epreuve",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE, to="epreuve.epreuve"
                            ),
                        ),
                        (
                            "groupe",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                to="participants.groupeparticipant",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "GroupeParticipeAEpreuve",
                    },
                ),
                migrations.AlterField(
                    model_name="epreuve",
                    name="groupes_participants",
                    field=models.ManyToManyField(
                        related_name="epreuves",
                        through="epreuve.GroupeParticipeAEpreuve",
                        to="participants.groupeparticipant",
                    ),
                ),
                migrations.AddIndex(
                    model_name="groupeparticipeaepreuve",
                    index=models.Index(fields=["groupe"], name="GroupeParti_groupe__ad4326_idx"),
                ),
                migrations.AddIndex(
                    model_name="groupeparticipeaepreuve",
                    index=models.Index(fields=["epreuve"], name="GroupeParti_epreuve_50d550_idx"),
                ),
                migrations.AlterUniqueTogether(
                    name="groupeparticipeaepreuve",
                    unique_together={("groupe", "epreuve")},
                ),
            ],
        ),
    ]
