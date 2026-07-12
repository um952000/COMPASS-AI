# from django.utils import timezone
# from .processors.text import process_pdf, process_docx
# from .processors.audio import process_audio
# from .processors.video import process_video

# PROCESSORS = {
#     "pdf": process_pdf,
#     "docx": process_docx,
#     "audio": process_audio,
#     "video": process_video,
# }

# def run_processing(source):
#     source.status = 'processing'
#     source.save(update_fields=['status'])
#     try:
#         chunks = PROCESSORS[source.source_type](source)
#         from retrieval.embeddings import embed_and_store
#         embed_and_store(source, chunks)
#         source.status = 'completed'          # ← was 'processed'
#         source.processed_at = timezone.now()
#         source.save(update_fields=['status', 'processed_at'])
#     except Exception as e:
#         source.status = 'failed'             # ← was 'error'
#         source.error_message = str(e)
#         source.save(update_fields=['status', 'error_message'])
#         raise

import logging

from django.utils import timezone
from .processors.text import process_pdf, process_docx
from .processors.audio import process_audio
from .processors.video import process_video

logger = logging.getLogger(__name__)

PROCESSORS = {
    "pdf": process_pdf,
    "docx": process_docx,
    "audio": process_audio,
    "video": process_video,
}


def run_processing(source):
    logger.info("=" * 70)
    logger.info(f"Started processing source {source.id}")
    logger.info(f"Source type: {source.source_type}")
    logger.info(f"File: {source.file.path}")

    source.status = "processing"
    source.save(update_fields=["status"])

    try:
        logger.info("STEP 1: Starting processor")

        chunks = PROCESSORS[source.source_type](source)

        logger.info("STEP 2: Processor completed")
        logger.info(f"Generated {len(chunks)} chunks")

        logger.info("STEP 3: Importing embedding module")

        from retrieval.embeddings import embed_and_store

        logger.info("STEP 4: Starting embeddings")

        embed_and_store(source, chunks)

        logger.info("STEP 5: Embeddings completed")

        source.status = "completed"
        source.processed_at = timezone.now()
        source.save(update_fields=["status", "processed_at"])

        logger.info("STEP 6: Source marked completed")
        logger.info("=" * 70)

    except Exception as e:
        logger.exception("PROCESSING FAILED")

        source.status = "failed"
        source.error_message = str(e)
        source.save(update_fields=["status", "error_message"])
        raise