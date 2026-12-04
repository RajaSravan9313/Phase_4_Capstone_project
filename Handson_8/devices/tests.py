from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceModelTests(TestCase):
	def setUp(self):
		self.device = Device.objects.create(
			device_id='RTR001',
			device_name='Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.10.1',
			location='Chennai',
		)

	def test_default_status_and_string_representation(self):
		self.assertEqual(self.device.status, Device.Status.ONLINE)
		self.assertEqual(str(self.device), 'RTR001 - Core Router')
		self.assertIsNotNone(self.device.created_at)

	def test_device_id_is_unique(self):
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(
				device_id='RTR001', device_name='Other',
				device_type=Device.DeviceType.SWITCH,
				ip_address='192.168.10.2', location='Mumbai',
			)

	def test_admin_registration_and_configuration(self):
		device_admin = admin.site._registry[Device]
		self.assertEqual(device_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(device_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(device_admin.ordering, ('device_id',))

	def test_admin_list_and_add_are_available_to_staff(self):
		user = get_user_model().objects.create_superuser(username='admin-test')
		self.client.force_login(user)
		response = self.client.get(reverse('admin:devices_device_changelist'))
		self.assertContains(response, 'Core Router')
		self.assertEqual(self.client.get(reverse('admin:devices_device_add')).status_code, 200)

	def test_admin_can_create_change_and_delete_a_device(self):
		user = get_user_model().objects.create_superuser(username='admin-crud-test')
		self.client.force_login(user)
		data = {
			'device_id': 'SRV001', 'device_name': 'Application Server',
			'device_type': 'Server', 'ip_address': '192.168.10.3',
			'status': 'Online', 'location': 'Chennai',
		}
		response = self.client.post(reverse('admin:devices_device_add'), data)
		self.assertEqual(response.status_code, 302)
		device = Device.objects.get(device_id='SRV001')
		data['device_name'] = 'Updated Server'
		response = self.client.post(reverse('admin:devices_device_change', args=[device.pk]), data)
		self.assertEqual(response.status_code, 302)
		device.refresh_from_db()
		self.assertEqual(device.device_name, 'Updated Server')
		response = self.client.post(reverse('admin:devices_device_delete', args=[device.pk]), {'post': 'yes'})
		self.assertEqual(response.status_code, 302)
		self.assertFalse(Device.objects.filter(pk=device.pk).exists())


class DeviceViewsTests(TestCase):
	def setUp(self):
		self.router = Device.objects.create(
			device_id='RTR001', device_name='Core Router', device_type='Router',
			ip_address='192.168.10.1', status='Online', location='Chennai',
		)
		self.switch = Device.objects.create(
			device_id='SWT001', device_name='Branch Switch', device_type='Switch',
			ip_address='192.168.10.2', status='Offline', location='Mumbai',
		)

	def test_dashboard_totals_and_add_device_link(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['totals'], {
			'total': 2, 'online': 1, 'offline': 1, 'locations': 2,
		})
		self.assertContains(response, reverse('admin:devices_device_add'))
		self.assertContains(response, 'Core Router')

	def test_inventory_contains_fields_and_admin_link(self):
		response = self.client.get(reverse('devices:device_list'))
		for value in ('RTR001', 'Core Router', 'Router', '192.168.10.1', 'Online', 'Chennai'):
			self.assertContains(response, value)
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_matches_name_id_ip_and_location_case_insensitively(self):
		for search in ('core', 'rtr001', '192.168.10.1', 'chennai'):
			with self.subTest(search=search):
				response = self.client.get(reverse('devices:device_list'), {'search': search})
				self.assertQuerySetEqual(response.context['devices'], [self.router])

	def test_filters_combine_without_changing_records(self):
		response = self.client.get(reverse('devices:device_list'), {
			'search': 'branch', 'device_type': 'Switch', 'status': 'Offline',
		})
		self.assertQuerySetEqual(response.context['devices'], [self.switch])
		self.assertEqual(Device.objects.count(), 2)
		response = self.client.get(reverse('devices:device_list'), {
			'device_type': 'Router', 'status': 'Offline',
		})
		self.assertContains(response, 'No devices found')
		self.assertContains(response, 'Clear filters')

	def test_empty_database(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['totals'], {
			'total': 0, 'online': 0, 'offline': 0, 'locations': 0,
		})
		self.assertContains(response, 'No devices yet')
		self.assertContains(self.client.get(reverse('devices:device_list')), 'Your inventory is currently empty')


class SeedDevicesTests(TestCase):
	def test_seed_counts_and_idempotency(self):
		first_output = StringIO()
		second_output = StringIO()
		call_command('seed_devices', stdout=first_output)
		call_command('seed_devices', stdout=second_output)

		self.assertIn('Created: 15; existing: 0; current total: 15', first_output.getvalue())
		self.assertIn('Created: 0; existing: 15; current total: 15', second_output.getvalue())
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type in Device.DeviceType.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['totals'], {
			'total': 15, 'online': 11, 'offline': 4, 'locations': 5,
		})

	def test_seed_preserves_existing_demo_id_and_other_learner_records(self):
		learner_device = Device.objects.create(
			device_id='RTR801', device_name='Learner Router', device_type='Router',
			ip_address='192.168.9.9', status='Offline', location='Learner Site',
		)
		other_device = Device.objects.create(
			device_id='CUSTOM1', device_name='Personal Server', device_type='Server',
			ip_address='192.168.9.10', status='Online', location='Learner Site',
		)
		output = StringIO()
		call_command('seed_devices', stdout=output)
		learner_device.refresh_from_db()
		other_device.refresh_from_db()
		self.assertEqual(learner_device.device_name, 'Learner Router')
		self.assertEqual(learner_device.ip_address, '192.168.9.9')
		self.assertEqual(learner_device.status, 'Offline')
		self.assertEqual(other_device.device_name, 'Personal Server')
		self.assertIn('Created: 14; existing: 1; current total: 16', output.getvalue())

	def test_seeded_inventory_and_admin_filters(self):
		call_command('seed_devices', stdout=StringIO())
		response = self.client.get(reverse('devices:device_list'), {
			'search': 'hyderabad', 'device_type': 'Router', 'status': 'Offline',
		})
		self.assertQuerySetEqual(response.context['devices'].values_list('device_id', flat=True), ['RTR803'])

		user = get_user_model().objects.create_superuser(username='admin-filter-test')
		self.client.force_login(user)
		admin_url = reverse('admin:devices_device_changelist')
		response = self.client.get(admin_url, {'q': '10.80.1.3', 'device_type__exact': 'Router', 'status__exact': 'Offline'})
		self.assertContains(response, 'Hyderabad Branch Router')
		self.assertNotContains(response, 'Chennai Core Router')
