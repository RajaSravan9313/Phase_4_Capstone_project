from django.core.management.base import BaseCommand

from devices.models import Device


DEMO_DEVICES = (
    ('RTR801', 'Chennai Core Router', 'Router', '10.80.1.1', 'Online', 'Chennai'),
    ('RTR802', 'Bengaluru Edge Router', 'Router', '10.80.1.2', 'Online', 'Bengaluru'),
    ('RTR803', 'Hyderabad Branch Router', 'Router', '10.80.1.3', 'Offline', 'Hyderabad'),
    ('RTR804', 'Coimbatore WAN Router', 'Router', '10.80.1.4', 'Online', 'Coimbatore'),
    ('RTR805', 'Mumbai Core Router', 'Router', '10.80.1.5', 'Online', 'Mumbai'),
    ('SWT801', 'Chennai Access Switch', 'Switch', '10.80.2.1', 'Online', 'Chennai'),
    ('SWT802', 'Bengaluru Floor Switch', 'Switch', '10.80.2.2', 'Offline', 'Bengaluru'),
    ('SWT803', 'Hyderabad Access Switch', 'Switch', '10.80.2.3', 'Online', 'Hyderabad'),
    ('SWT804', 'Coimbatore Floor Switch', 'Switch', '10.80.2.4', 'Online', 'Coimbatore'),
    ('SWT805', 'Mumbai Distribution Switch', 'Switch', '10.80.2.5', 'Offline', 'Mumbai'),
    ('SRV801', 'Chennai Application Server', 'Server', '10.80.3.1', 'Online', 'Chennai'),
    ('SRV802', 'Bengaluru Database Server', 'Server', '10.80.3.2', 'Online', 'Bengaluru'),
    ('SRV803', 'Hyderabad Backup Server', 'Server', '10.80.3.3', 'Online', 'Hyderabad'),
    ('SRV804', 'Coimbatore Monitoring Server', 'Server', '10.80.3.4', 'Offline', 'Coimbatore'),
    ('SRV805', 'Mumbai File Server', 'Server', '10.80.3.5', 'Online', 'Mumbai'),
)


class Command(BaseCommand):
    help = 'Create 15 demo devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        for device_id, name, device_type, ip_address, status, location in DEMO_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': name,
                    'device_type': device_type,
                    'ip_address': ip_address,
                    'status': status,
                    'location': location,
                },
            )
            created_count += int(created)

        self.stdout.write(self.style.SUCCESS(
            f'Created: {created_count}; existing: {len(DEMO_DEVICES) - created_count}; '
            f'current total: {Device.objects.count()}'
        ))