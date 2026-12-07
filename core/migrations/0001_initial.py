from django.db import migrations,models
class Migration(migrations.Migration):
 initial=True
 dependencies=[]
 operations=[migrations.CreateModel(name='Workspace',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('revision',models.PositiveBigIntegerField(default=0)),('data',models.JSONField(default=dict)),('settings',models.JSONField(default=dict)),('updated_at',models.DateTimeField(auto_now=True))])]
