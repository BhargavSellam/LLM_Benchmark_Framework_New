from django.core.management.base import BaseCommand
from benchmark.models import ResearchRun
from benchmark.services.research import execute
class Command(BaseCommand):
    help='Execute queued research runs (run from a separate terminal).'
    def handle(self,*args,**kwargs):
        for run in ResearchRun.objects.filter(status='queued').order_by('id'):
            execute(run); self.stdout.write(f'{run.pk}: {run.status}')
