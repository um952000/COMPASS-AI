from celery import shared_task
from .models import Source
from .processing import run_processing

@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_source_task(self, source_id):
    source  = Source.objects.get(id=source_id)
    try:
        run_processing(source)
    except Exception as exc:
        raise self.retry(exc=exc)    