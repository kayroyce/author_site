from django import forms
from .models import MorningDose
from django.core.exceptions import ValidationError
import os

class MorningDoseForm(forms.ModelForm):
    class Meta:
        model = MorningDose
        fields = ['title', 'content', 'bible_passage', 'daily_verse', 'created_at', 'image', 'audio_file', 'audio_duration']
        widgets = {
            'created_at': forms.DateInput(attrs={'type': 'date'}),
            'content': forms.Textarea(attrs={'rows': 10}),
            'daily_verse': forms.Textarea(attrs={'rows': 3}),
        }
    
    def clean_audio_file(self):
        audio_file = self.cleaned_data.get('audio_file')
        if audio_file:
            # Check file extension
            ext = os.path.splitext(audio_file.name)[1].lower()
            valid_extensions = ['.mp3', '.wav', '.ogg', '.m4a']
            if ext not in valid_extensions:
                raise ValidationError('Unsupported file extension. Please upload an MP3, WAV, OGG, or M4A file.')
            
            # Check file size (limit to 20MB)
            if audio_file.size > 20 * 1024 * 1024:
                raise ValidationError('File size cannot exceed 20MB.')
        
        return audio_file
    
    def clean_audio_duration(self):
        audio_duration = self.cleaned_data.get('audio_duration')
        audio_file = self.cleaned_data.get('audio_file')
        
        if audio_file and not audio_duration:
            raise ValidationError('Please provide the duration for the audio file.')
        
        if audio_duration:
            # Validate format (MM:SS)
            if not audio_duration.replace(':', '').isdigit():
                raise ValidationError('Duration must be in MM:SS format.')
            
            parts = audio_duration.split(':')
            if len(parts) != 2:
                raise ValidationError('Duration must be in MM:SS format.')
            
            minutes, seconds = parts
            if not (0 <= int(seconds) < 60):
                raise ValidationError('Seconds must be between 0 and 59.')
        
        return audio_duration
