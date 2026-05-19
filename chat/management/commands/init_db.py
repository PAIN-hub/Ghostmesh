"""
GhostMesh Database Initialization Command
Creates superuser and example data
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from chat.models import ChatRoom, UserIdentity


class Command(BaseCommand):
    help = 'Initialize GhostMesh database with default data'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Initializing GhostMesh...'))
        
        # Create superuser if doesn't exist
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@ghostmesh.local', 'admin')
            self.stdout.write(self.style.SUCCESS('✓ Admin user created'))
        
        # Create default public rooms
        default_rooms = [
            {
                'name': 'General',
                'slug': 'general',
                'description': 'General discussion room',
                'room_type': 'public'
            },
            {
                'name': 'Lounge',
                'slug': 'lounge',
                'description': 'Casual conversation',
                'room_type': 'public'
            },
            {
                'name': 'Tech Talk',
                'slug': 'tech-talk',
                'description': 'Technology discussion',
                'room_type': 'public'
            },
            {
                'name': 'Security',
                'slug': 'security',
                'description': 'Security and privacy discussion',
                'room_type': 'public'
            }
        ]
        
        for room_data in default_rooms:
            if not ChatRoom.objects.filter(slug=room_data['slug']).exists():
                ChatRoom.objects.create(**room_data)
                self.stdout.write(self.style.SUCCESS(f"✓ Room '{room_data['name']}' created"))
        
        self.stdout.write(self.style.SUCCESS('\n✓ GhostMesh initialization complete!'))
        self.stdout.write(self.style.WARNING('\nIMPORTANT: Change the admin password and SECRET_KEY in production!'))
