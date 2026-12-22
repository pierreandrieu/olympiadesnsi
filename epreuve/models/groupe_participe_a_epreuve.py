from django.db import models


class GroupeParticipeAEpreuve(models.Model):
    groupe = models.ForeignKey("participants.GroupeParticipant", on_delete=models.CASCADE)
    epreuve = models.ForeignKey("epreuve.Epreuve", on_delete=models.CASCADE)

    class Meta:
        db_table = "GroupeParticipeAEpreuve"
        unique_together = ["groupe", "epreuve"]
        indexes = [
            models.Index(fields=["groupe"]),
            models.Index(fields=["epreuve"]),
        ]

    def __str__(self) -> str:
        return f"{self.groupe_id} - {self.epreuve_id}"
