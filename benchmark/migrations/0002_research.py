from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[('benchmark','0001_initial')]
    operations=[
        migrations.CreateModel(name='ResearchRun', fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('name',models.CharField(max_length=150)),('mode',models.CharField(max_length=20)),('status',models.CharField(default='queued',max_length=20)),('configuration',models.JSONField(default=dict)),('tasks',models.JSONField(default=list)),('error',models.TextField(blank=True)),('created_at',models.DateTimeField(auto_now_add=True)),('completed_at',models.DateTimeField(null=True,blank=True))]),
        migrations.CreateModel(name='ResearchObservation',fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('task_id',models.CharField(max_length=100)),('domain',models.CharField(max_length=100)),('repetition',models.PositiveIntegerField()),('provider',models.CharField(max_length=60)),('model',models.CharField(max_length=150)),('response',models.JSONField(default=dict)),('objective',models.JSONField(default=dict)),('assessments',models.JSONField(default=list)),('quality',models.FloatField(null=True)),('run',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='observations',to='benchmark.researchrun'))])]
