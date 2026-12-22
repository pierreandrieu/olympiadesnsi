import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("intranet", "0003_remove_groupeparticipant_inscripteur_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # Les tables et les clés étrangères existent déjà.
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="GroupeParticipant",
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
                        ("nom", models.CharField(max_length=100, verbose_name="Nom du groupe")),
                        (
                            "date_creation",
                            models.DateField(auto_now_add=True, verbose_name="Date de création"),
                        ),
                        (
                            "statut",
                            models.CharField(
                                choices=[
                                    ("VALIDE", "Valide"),
                                    ("CREATION", "En cours de création"),
                                    ("ECHEC", "Échec"),
                                ],
                                default="CREATION",
                                max_length=10,
                                verbose_name="Statut",
                            ),
                        ),
                        (
                            "inscription_externe",
                            models.ForeignKey(
                                blank=True,
                                null=True,
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="inscription_externe_groupe",
                                to="inscription.inscriptionexterne",
                                verbose_name="Inscription externe du groupe",
                            ),
                        ),
                        (
                            "referent",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="groupes_administres",
                                to=settings.AUTH_USER_MODEL,
                                verbose_name="Référent",
                            ),
                        ),
                    ],
                    options={
                        "verbose_name": "groupe de participants",
                        "verbose_name_plural": "groupes de participants",
                        "db_table": "GroupeParticipant",
                    },
                ),
                migrations.CreateModel(
                    name="ParticipantEstDansGroupe",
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
                        ("date_ajout", models.DateField(auto_now_add=True)),
                        (
                            "groupe",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="membres",
                                to="participants.groupeparticipant",
                            ),
                        ),
                        (
                            "utilisateur",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="appartenances",
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        "verbose_name": "appartenance de groupe",
                        "verbose_name_plural": "appartenances de groupe",
                        "db_table": "Participant_EstDansGroupe",
                    },
                ),
                migrations.AddIndex(
                    model_name="groupeparticipant",
                    index=models.Index(
                        fields=["referent", "nom"], name="GroupeParti_referen_405865_idx"
                    ),
                ),
                migrations.AlterUniqueTogether(
                    name="groupeparticipant",
                    unique_together={("referent", "nom")},
                ),
                migrations.AlterUniqueTogether(
                    name="participantestdansgroupe",
                    unique_together={("utilisateur", "groupe")},
                ),
            ],
        ),
    ]
