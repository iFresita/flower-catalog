from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from .domain import initial, validate, public_data
from .models import Workspace
import json
@override_settings(SECURE_SSL_REDIRECT=False)
class SmokeTests(TestCase):
 def test_domain(self):
  for demo in (False,True):
   db,cfg=initial(demo);validate(db,cfg);public,products=public_data(db,cfg)
   self.assertNotIn('ruc',public);self.assertNotIn('legalName',public)
   self.assertEqual(len(products),3 if demo else 0)
 def test_access(self):
  self.assertEqual(self.client.get('/').status_code,200)
  self.assertEqual(self.client.get('/panel/').status_code,302)
  self.assertEqual(self.client.get('/api/state/').status_code,403)
  u=get_user_model().objects.create_superuser(username='tester',password='test-only-password-147')
  self.client.force_login(u)
  self.assertEqual(self.client.get('/panel/').status_code,200)
  state=self.client.get('/api/state/').json();state['settings']['businessName']='Test Florería'
  res=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(res.status_code,200)
  self.assertEqual(Workspace.objects.get(pk=1).settings['businessName'],'Test Florería')
  self.assertEqual(self.client.put('/api/state/',json.dumps(state),content_type='application/json').status_code,409)
