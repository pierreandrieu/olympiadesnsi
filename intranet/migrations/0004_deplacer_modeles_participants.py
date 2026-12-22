from django.db import migrations


MODELES_DEPLACES = ("groupeparticipant", "participantestdansgroupe")


def deplacer_types_de_contenu(apps, schema_editor, ancienne_app, nouvelle_app):
    types_de_contenu = apps.get_model("contenttypes", "ContentType")
    types = types_de_contenu.objects.using(schema_editor.connection.alias)
    for modele in MODELES_DEPLACES:
        ancien_type = types.filter(app_label=ancienne_app, model=modele).first()
        if ancien_type is None:
            continue
        if types.filter(app_label=nouvelle_app, model=modele).exists():
            raise RuntimeError(
                f"Deux types de contenu existent pour {modele} "
                f"({ancienne_app} et {nouvelle_app}). "
                "Vérifiez leurs permissions et leurs références avant de relancer la migration."
            )
        # Conserver la clé primaire préserve les permissions et le journal d'administration.
        ancien_type.app_label = nouvelle_app
        ancien_type.save(using=schema_editor.connection.alias, update_fields=["app_label"])


def vers_participants(apps, schema_editor):
    deplacer_types_de_contenu(apps, schema_editor, "intranet", "participants")


def vers_intranet(apps, schema_editor):
    deplacer_types_de_contenu(apps, schema_editor, "participants", "intranet")


class Migration(migrations.Migration):
    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("epreuve", "0015_groupes_vers_participants"),
        ("inscription", "0019_groupes_vers_participants"),
        ("intranet", "0003_remove_groupeparticipant_inscripteur_and_more"),
    ]

    operations = [
        migrations.RunPython(vers_participants, vers_intranet),
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.DeleteModel(name="ParticipantEstDansGroupe"),
                migrations.DeleteModel(name="GroupeParticipant"),
            ],
        ),
    ]
