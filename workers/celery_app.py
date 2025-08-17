import os
from celery import Celery
from kombu import Queue

# Create Celery instance
celery_app = Celery('advanced_web_scraper')

# Configuration
celery_app.conf.update(
    # Broker settings
    broker_url=os.getenv('REDIS_URL', 'redis://localhost:6379'),
    result_backend=os.getenv('REDIS_URL', 'redis://localhost:6379'),
    
    # Task settings
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Task routing
    task_routes={
        'workers.tasks.scrape_task': {'queue': 'scraping'},
        'workers.tasks.batch_scrape_task': {'queue': 'batch'},
        'workers.tasks.process_results': {'queue': 'processing'},
    },
    
    # Queue configuration
    task_default_queue='default',
    task_queues=(
        Queue('default', routing_key='default'),
        Queue('scraping', routing_key='scraping'),
        Queue('batch', routing_key='batch'),
        Queue('processing', routing_key='processing'),
    ),
    
    # Worker settings
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=1000,
    
    # Rate limiting
    task_annotations={
        'workers.tasks.scrape_task': {'rate_limit': '10/m'},
        'workers.tasks.batch_scrape_task': {'rate_limit': '5/m'},
    },
    
    # Result settings
    result_expires=3600,  # 1 hour
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Auto-discover tasks
celery_app.autodiscover_tasks(['workers'])