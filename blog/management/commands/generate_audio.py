from django.core.management.base import BaseCommand, CommandError
from blog.models import MorningDose
from blog.utils import text_to_speech
import os
import tempfile
from django.core.files import File
from django.utils import timezone
from datetime import timedelta
import argparse

class Command(BaseCommand):
    help = 'Generate audio files for Morning Dose devotionals'

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true', help='Generate audio for all devotionals without audio')
        parser.add_argument('--id', type=int, help='Generate audio for a specific devotional by ID')
        parser.add_argument('--days', type=int, help='Generate audio for devotionals from the last N days')
        parser.add_argument('--force', action='store_true', help='Force regeneration even if audio already exists')

    def handle(self, *args, **options):
        if options['id']:
            # Generate for a specific devotional
            try:
                devotional = MorningDose.objects.get(id=options['id'])
                self.generate_audio_for_devotional(devotional, force=options['force'])
                self.stdout.write(self.style.SUCCESS(f'Successfully generated audio for "{devotional.title}"'))
            except MorningDose.DoesNotExist:
                raise CommandError(f'Devotional with ID {options["id"]} does not exist')
        
        elif options['days']:
            # Generate for devotionals from the last N days
            days = options['days']
            start_date = timezone.now() - timedelta(days=days)
            devotionals = MorningDose.objects.filter(created_at__gte=start_date)
            
            if not devotionals:
                self.stdout.write(self.style.WARNING(f'No devotionals found from the last {days} days'))
                return
            
            for devotional in devotionals:
                if not devotional.has_audio() or options['force']:
                    self.generate_audio_for_devotional(devotional, force=options['force'])
                    self.stdout.write(self.style.SUCCESS(f'Generated audio for "{devotional.title}"'))
            
            self.stdout.write(self.style.SUCCESS(f'Processed {devotionals.count()} devotionals from the last {days} days'))
        
        elif options['all']:
            # Generate for all devotionals without audio
            devotionals = MorningDose.objects.all()
            count = 0
            
            for devotional in devotionals:
                if not devotional.has_audio() or options['force']:
                    self.generate_audio_for_devotional(devotional, force=options['force'])
                    count += 1
                    self.stdout.write(self.style.SUCCESS(f'Generated audio for "{devotional.title}"'))
            
            self.stdout.write(self.style.SUCCESS(f'Successfully generated audio for {count} devotionals'))
        
        else:
            # Default: Generate for today's devotional
            today = timezone.now().date()
            try:
                devotional = MorningDose.objects.filter(published=True).latest('created_at')
                self.generate_audio_for_devotional(devotional, force=options['force'])
                self.stdout.write(self.style.SUCCESS(f'Successfully generated audio for today\'s devotional: "{devotional.title}"'))
            except MorningDose.DoesNotExist:
                self.stdout.write(self.style.WARNING('No devotional found for today'))

    def generate_audio_for_devotional(self, devotional, force=False):
        """Generate audio file for a devotional"""
        if devotional.has_audio() and not force:
            self.stdout.write(self.style.WARNING(f'Audio already exists for "{devotional.title}". Use --force to regenerate.'))
            return
        
        # Prepare text for TTS
        text = f"{devotional.title}. {devotional.bible_passage}. {devotional.daily_verse}. {devotional.body}"
        
        # Generate audio file using TTS
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_path = temp_file.name
            
            # Call the TTS function from utils.py
            duration = text_to_speech(text, temp_path)
            
            # Save the audio file to the model
            with open(temp_path, 'rb') as f:
                file_name = f"morning_dose_{devotional.id}.mp3"
                devotional.audio_file.save(file_name, File(f), save=False)
                devotional.audio_duration = duration
                devotional.save()
            
            # Clean up the temporary file
            os.unlink(temp_path)
