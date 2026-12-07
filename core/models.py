from django.db import models
class Workspace(models.Model):
    revision=models.PositiveBigIntegerField(default=0)
    data=models.JSONField(default=dict)
    settings=models.JSONField(default=dict)
    updated_at=models.DateTimeField(auto_now=True)

class ProductMedia(models.Model):
    key=models.CharField(max_length=70,primary_key=True)
    content=models.BinaryField()
    mime=models.CharField(max_length=30)
