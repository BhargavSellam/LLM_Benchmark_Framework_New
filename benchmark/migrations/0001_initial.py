from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='BenchmarkTask',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('task_id', models.CharField(max_length=30, unique=True)),
                ('domain', models.CharField(max_length=100)),
                ('subdomain', models.CharField(blank=True, max_length=100)),
                ('difficulty', models.CharField(max_length=20)),
                ('prompt', models.TextField()),
                ('evaluation_type', models.CharField(default='auto', max_length=100)),
                ('evaluation_config', models.JSONField(blank=True, default=dict)),
                ('source_type', models.CharField(blank=True, max_length=255)),
                ('dataset_version', models.CharField(default='v1.0', max_length=30)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['task_id']},
        ),
        migrations.CreateModel(
            name='Experiment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150)), ('provider', models.CharField(max_length=50)),
                ('model_name', models.CharField(max_length=120)), ('dataset_version', models.CharField(default='v1.0', max_length=30)),
                ('temperature', models.FloatField(default=0.0)), ('max_tokens', models.PositiveIntegerField(default=1000)),
                ('status', models.CharField(default='planned', max_length=30)), ('started_at', models.DateTimeField(blank=True, null=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)), ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='ModelResponse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('run_number', models.PositiveIntegerField(default=1)), ('raw_response', models.TextField(blank=True)),
                ('latency_seconds', models.FloatField(blank=True, null=True)), ('input_tokens', models.PositiveIntegerField(blank=True, null=True)),
                ('output_tokens', models.PositiveIntegerField(blank=True, null=True)), ('total_tokens', models.PositiveIntegerField(blank=True, null=True)),
                ('estimated_cost_usd', models.DecimalField(blank=True, decimal_places=6, max_digits=12, null=True)),
                ('error', models.TextField(blank=True)), ('created_at', models.DateTimeField(auto_now_add=True)),
                ('experiment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='responses', to='benchmark.experiment')),
                ('task', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='responses', to='benchmark.benchmarktask')),
            ],
        ),
        migrations.CreateModel(
            name='EvaluationResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('evaluation_method_used', models.CharField(blank=True, max_length=100)),
                ('relevance_score', models.FloatField(blank=True, null=True)), ('completeness_score', models.FloatField(blank=True, null=True)),
                ('coherence_score', models.FloatField(blank=True, null=True)), ('clarity_score', models.FloatField(blank=True, null=True)),
                ('instruction_following_score', models.FloatField(blank=True, null=True)), ('factuality_score', models.FloatField(blank=True, null=True)),
                ('hallucination_score', models.FloatField(blank=True, null=True)), ('functional_correctness_score', models.FloatField(blank=True, null=True)),
                ('reasoning_score', models.FloatField(blank=True, null=True)), ('semantic_relevance_score', models.FloatField(blank=True, null=True)),
                ('consistency_score', models.FloatField(blank=True, null=True)), ('overall_score', models.FloatField(blank=True, null=True)),
                ('evaluation_details', models.JSONField(blank=True, default=dict)), ('ready_for_formal_use', models.BooleanField(default=False)),
                ('notes', models.TextField(blank=True)), ('evaluated_at', models.DateTimeField(auto_now=True)),
                ('response', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='evaluation', to='benchmark.modelresponse')),
            ],
        ),
        migrations.AddConstraint(
            model_name='modelresponse',
            constraint=models.UniqueConstraint(fields=('experiment','task','run_number'), name='unique_experiment_task_run'),
        ),
    ]
