from django.db import migrations

def create_profiles_for_existing_users(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Profile = apps.get_model('accounts', 'Profile')
    
    # Get all users
    users = User.objects.all()
    
    # Create profile for each user if they don't have one
    for user in users:
        Profile.objects.get_or_create(user=user)

class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),  # Replace with your last migration
    ]

    operations = [
        migrations.RunPython(create_profiles_for_existing_users),
    ]
