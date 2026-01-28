from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action, display
from .models import CallRecord, CallStatus


@admin.register(CallRecord)
class CallRecordAdmin(ModelAdmin):
    list_display = ['id', 'agent', 'duration_formatted', 'language', 'display_status', 'call_date']
    list_display_links = ['id', 'agent']  # Click ID or Agent to view details
    list_filter = ['status', 'language', 'call_date']
    search_fields = ['agent__name', 'agent__employee_id', 'external_id', 'transcript']
    ordering = ['-call_date']
    list_filter_submit = True
    date_hierarchy = 'call_date'
    actions = ['transcribe_selected', 'transcribe_background', 'reset_to_pending']
    actions_detail = ['transcribe_this_call']  # Button on detail page
    
    @display(
        description="Status",
        ordering="status",
        label={
            CallStatus.PENDING: "warning",
            CallStatus.TRANSCRIBING: "info",
            CallStatus.TRANSCRIBED: "success",
            CallStatus.EVALUATING: "info",
            CallStatus.COMPLETED: "success",
            CallStatus.FAILED: "danger",
        }
    )
    def display_status(self, obj):
        return obj.status

    fieldsets = (
        ('Basic Info', {
            'fields': ('agent', 'call_date', 'external_id'),
            'classes': ['tab'],
        }),
        ('Audio & Transcript', {
            'fields': ('audio_file', 'transcript', 'transcript_with_speakers', 'language', 'duration_seconds'),
            'classes': ['tab'],
        }),
        ('Status', {
            'fields': ('status', 'error_message'),
            'classes': ['tab'],
        }),
    )
    
    @action(description="🎙️ Transcribe This Call", url_path="transcribe")
    def transcribe_this_call(self, request, object_id):
        """Transcribe button on the detail/change page"""
        from services.transcription import create_pipeline
        from django.shortcuts import redirect
        
        call = self.get_object(request, object_id)
        
        if not call:
            self.message_user(request, "Call not found.", messages.ERROR)
            return redirect(request.META.get('HTTP_REFERER', '/admin/'))
        
        if not call.audio_file:
            self.message_user(request, "No audio file to transcribe.", messages.ERROR)
            return redirect(f'/admin/calls/callrecord/{object_id}/change/')
        
        if call.status not in [CallStatus.PENDING, CallStatus.FAILED]:
            self.message_user(
                request, 
                f"Call already has status '{call.status}'. Reset to Pending first.", 
                messages.WARNING
            )
            return redirect(f'/admin/calls/callrecord/{object_id}/change/')
        
        try:
            # Update status
            call.status = CallStatus.TRANSCRIBING
            call.save()
            
            # Run transcription (with diarization if HF token available)
            from django.conf import settings
            hf_token = getattr(settings, 'HUGGINGFACE_TOKEN', '')
            enable_diarization = bool(hf_token)
            
            pipeline = create_pipeline(enable_diarization=enable_diarization)
            
            if enable_diarization:
                try:
                    result = pipeline.process(call.audio_file.path)
                except Exception:
                    # Fall back to transcription only if diarization fails
                    result = pipeline.transcribe_only(call.audio_file.path)
            else:
                result = pipeline.transcribe_only(call.audio_file.path)
            
            # Save results - use formatted transcript with timestamps
            call.transcript = result.formatted_transcript
            call.transcript_with_speakers = result.to_json_segments()
            call.language = result.language
            call.duration_seconds = int(result.duration_seconds)
            call.status = CallStatus.TRANSCRIBED
            call.error_message = ""
            call.save()
            
            self.message_user(request, "✅ Transcription completed!", messages.SUCCESS)
            
        except Exception as e:
            call.status = CallStatus.FAILED
            call.error_message = str(e)[:500]
            call.save()
            self.message_user(request, f"❌ Transcription failed: {e}", messages.ERROR)
        
        return redirect(f'/admin/calls/callrecord/{object_id}/change/')
    
    @action(description="🎙️ Transcribe (wait for result)")
    def transcribe_selected(self, request, queryset):
        """Trigger transcription for selected calls (runs synchronously - waits for result)"""
        from services.transcription import create_pipeline
        
        pending_calls = queryset.filter(status=CallStatus.PENDING)
        count = pending_calls.count()
        
        if count == 0:
            self.message_user(
                request,
                "No pending calls selected. Only calls with 'Pending' status can be transcribed.",
                messages.WARNING
            )
            return
        
        success_count = 0
        failed_count = 0
        
        for call in pending_calls:
            if not call.audio_file:
                call.status = CallStatus.FAILED
                call.error_message = "No audio file"
                call.save()
                failed_count += 1
                continue
            
            try:
                # Update status
                call.status = CallStatus.TRANSCRIBING
                call.save()
                
                # Run transcription (with diarization if HF token available)
                from django.conf import settings
                hf_token = getattr(settings, 'HUGGINGFACE_TOKEN', '')
                enable_diarization = bool(hf_token)
                
                pipeline = create_pipeline(enable_diarization=enable_diarization)
                
                if enable_diarization:
                    try:
                        result = pipeline.process(call.audio_file.path)
                    except Exception:
                        result = pipeline.transcribe_only(call.audio_file.path)
                else:
                    result = pipeline.transcribe_only(call.audio_file.path)
                
                # Save results - use formatted transcript with timestamps
                call.transcript = result.formatted_transcript
                call.transcript_with_speakers = result.to_json_segments()
                call.language = result.language
                call.duration_seconds = int(result.duration_seconds)
                call.status = CallStatus.TRANSCRIBED
                call.error_message = ""
                call.save()
                success_count += 1
                
            except Exception as e:
                call.status = CallStatus.FAILED
                call.error_message = str(e)[:500]
                call.save()
                failed_count += 1
        
        # Report results
        if success_count > 0:
            self.message_user(
                request,
                f"✅ Successfully transcribed {success_count} call(s)!",
                messages.SUCCESS
            )
        if failed_count > 0:
            self.message_user(
                request,
                f"❌ Failed to transcribe {failed_count} call(s). Check error messages.",
                messages.ERROR
            )
    
    @action(description="🚀 Transcribe in background (Celery)")
    def transcribe_background(self, request, queryset):
        """Queue transcription in background using Celery (requires Redis + Celery worker)"""
        from .tasks import transcribe_call
        
        pending_calls = queryset.filter(status=CallStatus.PENDING)
        count = pending_calls.count()
        
        if count == 0:
            self.message_user(
                request,
                "No pending calls selected. Only calls with 'Pending' status can be transcribed.",
                messages.WARNING
            )
            return
        
        queued_count = 0
        
        try:
            for call in pending_calls:
                if call.audio_file:
                    transcribe_call.delay(call.id)
                    queued_count += 1
                else:
                    call.status = CallStatus.FAILED
                    call.error_message = "No audio file"
                    call.save()
            
            self.message_user(
                request,
                f"🚀 Queued {queued_count} call(s) for background transcription. "
                f"Refresh the page to see progress.",
                messages.SUCCESS
            )
        except Exception as e:
            self.message_user(
                request,
                f"❌ Celery not running. Start it with: celery -A agent_evaluator worker -l info\n"
                f"Or use 'Transcribe (wait for result)' instead.\n"
                f"Error: {e}",
                messages.ERROR
            )
    
    @action(description="🔄 Reset to Pending")
    def reset_to_pending(self, request, queryset):
        """Reset selected calls to pending status for re-transcription"""
        count = queryset.update(
            status=CallStatus.PENDING,
            error_message=""
        )
        self.message_user(
            request,
            f"Reset {count} call(s) to pending status.",
            messages.SUCCESS
        )

