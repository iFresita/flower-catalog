from django.db import migrations, models
class Migration(migrations.Migration):
 dependencies=[('core','0001_initial')]
 operations=[migrations.CreateModel(name='ProductMedia',fields=[('key',models.CharField(max_length=70,primary_key=True,serialize=False)),('content',models.BinaryField()),('mime',models.CharField(max_length=30))])]
