"""
Test transcription command

Usage:
    # Test with a file
    python manage.py test_transcription /path/to/audio.mp3
    
    # Test with a CallRecord ID
    python manage.py test_transcription --call-id 1
    
    # Specify model
    python manage.py test_transcription /path/to/audio.mp3 --model small
"""
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
import os


class Command(BaseCommand):
    help = 'Test transcription service with an audio file'

    def add_arguments(self, parser):
        parser.add_argument(
            'audio_file',
            nargs='?',
            type=str,
            help='Path to audio file to transcribe'
        )
        parser.add_argument(
            '--call-id',
            type=int,
            help='Transcribe existing CallRecord by ID'
        )
        parser.add_argument(
            '--model',
            type=str,
            default=None,
            help='Whisper model to use (tiny/base/small/medium/large-v3)'
        )
        parser.add_argument(
            '--no-diarization',
            action='store_true',
            help='Skip speaker diarization'
        )

    def handle(self, *args, **options):
        audio_file = options['audio_file']
        call_id = options['call_id']
        model = options['model'] or getattr(settings, 'WHISPER_MODEL', 'small')
        enable_diarization = not options['no_diarization']
        
        if call_id:
            self._transcribe_call(call_id)
        elif audio_file:
            self._transcribe_file(audio_file, model, enable_diarization)
        else:
            raise CommandError('Please provide either an audio file path or --call-id')
    
    def _transcribe_file(self, audio_path: str, model: str, enable_diarization: bool):
        """Transcribe an audio file directly"""
        from services.transcription import create_pipeline
        
        if not os.path.exists(audio_path):
            raise CommandError(f'Audio file not found: {audio_path}')
        
        self.stdout.write(f'🎙️ Transcribing: {audio_path}')
        self.stdout.write(f'📦 Model: {model}')
        self.stdout.write(f'👥 Diarization: {"enabled" if enable_diarization else "disabled"}')
        self.stdout.write('')
        
        try:
            # Create pipeline
            pipeline = create_pipeline(
                whisper_model=model,
                enable_diarization=enable_diarization
            )
            
            # Transcribe
            if enable_diarization and pipeline.diarization_service and pipeline.diarization_service.is_available():
                result = pipeline.process(audio_path)
            else:
                if enable_diarization:
                    self.stdout.write(self.style.WARNING('⚠️ Diarization not available (missing HuggingFace token)'))
                result = pipeline.transcribe_only(audio_path)
            
            # Display results
            self.stdout.write(self.style.SUCCESS(f'✅ Transcription complete!'))
            self.stdout.write(f'📝 Segments: {len(result.segments)}')
            self.stdout.write(f'🌐 Language: {result.language}')
            self.stdout.write(f'⏱️ Duration: {result.duration_seconds:.1f}s')
            self.stdout.write('')
            self.stdout.write('--- TRANSCRIPT ---')
            self.stdout.write('')
            
            for segment in result.segments:
                self.stdout.write(str(segment))
            
            self.stdout.write('')
            self.stdout.write('--- PLAIN TEXT ---')
            self.stdout.write(result.full_text)
            
        except Exception as e:
            raise CommandError(f'Transcription failed: {e}')
    
    def _transcribe_call(self, call_id: int):
        """Transcribe an existing CallRecord"""
        from apps.calls.models import CallRecord, CallStatus
        from apps.calls.tasks import transcribe_call_sync
        
        try:
            call = CallRecord.objects.get(id=call_id)
        except CallRecord.DoesNotExist:
            raise CommandError(f'CallRecord with ID {call_id} not found')
        
        if not call.audio_file:
            raise CommandError(f'CallRecord {call_id} has no audio file')
        
        self.stdout.write(f'🎙️ Transcribing CallRecord #{call_id}')
        self.stdout.write(f'👤 Agent: {call.agent}')
        self.stdout.write(f'📁 File: {call.audio_file.path}')
        self.stdout.write('')
        
        try:
            result = transcribe_call_sync(call_id)
            
            # Refresh from DB
            call.refresh_from_db()
            
            self.stdout.write(self.style.SUCCESS(f'✅ Transcription saved!'))
            self.stdout.write(f'📝 Status: {call.status}')
            self.stdout.write(f'🌐 Language: {call.language}')
            self.stdout.write(f'⏱️ Duration: {call.duration_formatted}')
            self.stdout.write('')
            self.stdout.write('--- TRANSCRIPT ---')
            self.stdout.write(call.transcript)
            
        except Exception as e:
            raise CommandError(f'Transcription failed: {e}')
