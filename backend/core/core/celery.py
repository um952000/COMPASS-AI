import os
from celery import Celery

#setting the environment var for celery 
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

#creating the celery app
app = Celery('core')

app.config_from_object('django.conf:settings', namespace='CELERY')

#auto discover the tasks from other apps file named tasks.py
app.autodiscover_tasks()