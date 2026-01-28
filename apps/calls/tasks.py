"""
Celery tasks for call processing
"""
import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def transcribe_call(self, call_id: int):
    """
    Transcribe a call recording asynchronously.
    
    Args:
        call_id: ID of the CallRecord to transcribe
        
    This task:
    1. Updates status to 'transcribing'
    2. Runs the transcription pipeline
    3. Saves transcript and speaker segments
    4. Updates status to 'transcribed' or 'failed'
    """
    from apps.calls.models import CallRecord, CallStatus
    from services.transcription import create_pipeline
    
    try:
        # Get call record
        call = CallRecord.objects.get(id=call_id)
        
        # Check if already transcribed
        if call.status in [CallStatus.TRANSCRIBED, CallStatus.COMPLETED]:
            logger.info(f"Call {call_id} already transcribed, skipping")
            return {'status': 'skipped', 'reason': 'already_transcribed'}
        
        # Check if audio file exists
        if not call.audio_file:
            logger.error(f"Call {call_id} has no audio file")
            call.status = CallStatus.FAILED
            call.error_message = "No audio file found"
            call.save()
            return {'status': 'failed', 'reason': 'no_audio'}
        
        # Update status
        call.status = CallStatus.TRANSCRIBING
        call.save()
        logger.info(f"Starting transcription for call {call_id}")
        
        # Create pipeline and process (with diarization for speaker labels)
        from django.conf import settings
        hf_token = getattr(settings, 'HUGGINGFACE_TOKEN', '')
        pipeline = create_pipeline(enable_diarization=bool(hf_token))
        
        if hf_token:
            try:
                result = pipeline.process(call.audio_file.path)
            except Exception:
                result = pipeline.transcribe_only(call.audio_file.path)
        else:
            result = pipeline.transcribe_only(call.audio_file.path)
        
        # Save results - use formatted transcript with timestamps and speaker labels
        call.transcript = result.formatted_transcript
        call.transcript_with_speakers = result.to_json_segments()
        call.language = result.language
        call.duration_seconds = int(result.duration_seconds)
        call.status = CallStatus.TRANSCRIBED
        call.error_message = ""
        call.save()
        
        logger.info(f"Transcription complete for call {call_id}: {len(result.segments)} segments")
        
        return {
            'status': 'success',
            'call_id': call_id,
            'segments': len(result.segments),
            'language': result.language,
            'duration': result.duration_seconds
        }
        
    except CallRecord.DoesNotExist:
        logger.error(f"Call {call_id} not found")
        return {'status': 'failed', 'reason': 'not_found'}
        
    except Exception as e:
        logger.exception(f"Transcription failed for call {call_id}: {e}")
        
        # Update call status
        try:
            call = CallRecord.objects.get(id=call_id)
            call.status = CallStatus.FAILED
            call.error_message = str(e)[:500]  # Truncate long errors
            call.save()
        except:
            pass
        
        # Retry on failure
        raise self.retry(exc=e)


@shared_task
def transcribe_call_sync(call_id: int):
    """
    Synchronous version of transcribe_call for testing without Celery.
    """
    from apps.calls.models import CallRecord, CallStatus
    from services.transcription import create_pipeline
    
    call = CallRecord.objects.get(id=call_id)
    
    if not call.audio_file:
        raise ValueError("No audio file")
    
    call.status = CallStatus.TRANSCRIBING
    call.save()
    
    try:
        # Enable diarization for speaker labels
        from django.conf import settings
        hf_token = getattr(settings, 'HUGGINGFACE_TOKEN', '')
        pipeline = create_pipeline(enable_diarization=bool(hf_token))
        
        if hf_token:
            try:
                result = pipeline.process(call.audio_file.path)
            except Exception:
                result = pipeline.transcribe_only(call.audio_file.path)
        else:
            result = pipeline.transcribe_only(call.audio_file.path)
        
        # Use formatted transcript with timestamps and speaker labels  
        call.transcript = result.formatted_transcript
        call.transcript_with_speakers = result.to_json_segments()
        call.language = result.language
        call.duration_seconds = int(result.duration_seconds)
        call.status = CallStatus.TRANSCRIBED
        call.save()
        
        return result
        
    except Exception as e:
        call.status = CallStatus.FAILED
        call.error_message = str(e)[:500]
        call.save()
        raise


@shared_task
def batch_transcribe_calls(call_ids: list):
    """
    Transcribe multiple calls in batch.
    
    Args:
        call_ids: List of CallRecord IDs to transcribe
    """
    results = []
    for call_id in call_ids:
        try:
            result = transcribe_call.delay(call_id)
            results.append({'call_id': call_id, 'task_id': result.id})
        except Exception as e:
            results.append({'call_id': call_id, 'error': str(e)})
    
    return results
