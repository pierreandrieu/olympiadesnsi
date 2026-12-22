from django.db import migrations


def deplacer_type_de_contenu(apps, schema_editor, ancienne_app, nouvelle_app):
    types_de_contenu = apps.get_model("contenttypes", "ContentType")
    alias = schema_editor.connection.alias
    types = types_de_contenu.objects.using(alias).filter(model="groupeparticipeaepreuve")
    ancien_type = types.filter(app_label=ancienne_app).first()
    if ancien_type is None:
        return
    if types.filter(app_label=nouvelle_app).exists():
        raise RuntimeError(
            "Deux types de contenu existent pour GroupeParticipeAEpreuve "
            f"({ancienne_app} et {nouvelle_app}). Vérifiez leurs permissions "
            "et leurs références avant de relancer la migration."
        )
    ancien_type.app_label = nouvelle_app
    ancien_type.save(using=alias, update_fields=["app_label"])


def vers_epreuve(apps, schema_editor):
    deplacer_type_de_contenu(apps, schema_editor, "inscription", "epreuve")


def vers_inscription(apps, schema_editor):
    deplacer_type_de_contenu(apps, schema_editor, "epreuve", "inscription")


class Migration(migrations.Migration):
    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("epreuve", "0016_deplacer_lien_groupe_epreuve"),
        ("inscription", "0019_groupes_vers_participants"),
    ]

    operations = [
        migrations.RunPython(vers_epreuve, vers_inscription),
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[migrations.DeleteModel(name="GroupeParticipeAEpreuve")],
        ),
    ]
