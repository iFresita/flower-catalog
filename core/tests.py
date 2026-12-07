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

 def test_legacy_and_multiple_photos(self):
  db,cfg=initial(True);pid=str(db['products'][0]['id']);old=cfg['photos'][pid]
  self.assertEqual(public_data(db,cfg)[1][0]['images'],[old])
  new='/media/'+'a'*64+'.webp';cfg['photos'][pid]=[new,old]
  validate(db,cfg);p=public_data(db,cfg)[1][0];self.assertEqual(p['img'],new);self.assertEqual(p['images'],[new,old])
  cfg['photos'][pid]=[new]*9
  with self.assertRaises(ValueError):validate(db,cfg)
 def test_photo_upload(self):
  from django.core.files.uploadedfile import SimpleUploadedFile
  from unittest.mock import patch
  import base64,os
  from .models import ProductMedia
  raw=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jP2sAAAAASUVORK5CYII=')
  def file():return SimpleUploadedFile('flower.png',raw,content_type='image/png')
  self.assertEqual(self.client.post('/api/product-photo/',{'photo':file()}).status_code,403)
  u=get_user_model().objects.create_superuser(username='photo-admin',password='test-only-password-147');self.client.force_login(u)
  with patch.dict(os.environ,{'CELLAR_BUCKET':''}):
   response=self.client.post('/api/product-photo/',{'photo':file()});self.assertEqual(response.status_code,200)
   url=response.json()['url'];self.assertEqual(self.client.get(url).content,raw);self.assertEqual(ProductMedia.objects.count(),1)
   self.assertEqual(self.client.post('/api/product-photo/',{'photo':file()}).json()['url'],url)
   self.assertEqual(self.client.post('/api/product-photo/',{'photo':SimpleUploadedFile('bad.png',b'not an image',content_type='image/png')}).status_code,400)
