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

 def test_whatsapp_normalization_and_public_catalog(self):
  from .domain import whatsapp_digits
  for number in ('987654321','51987654321','+51 987 654 321','0051-987-654-321'):
   self.assertEqual(whatsapp_digits(number),'51987654321')
   db,cfg=initial(True);cfg['whatsapp']=number
   self.assertEqual(public_data(db,cfg)[0]['whatsapp'],'51987654321')
   _,saved=validate(db,cfg)
   self.assertEqual(saved['whatsapp'],'+51987654321')
   self.assertEqual(public_data(db,saved)[0]['whatsapp'],'51987654321')
  self.assertEqual(whatsapp_digits('+1 (202) 555-0100'),'12025550100')
  self.assertEqual(whatsapp_digits(''),'')
  for invalid in ('https://wa.me/51987654321','abc','+5198765','000000000'):
   with self.assertRaises(ValueError):whatsapp_digits(invalid)
 def test_whatsapp_saved_number_in_public_catalog(self):
  u=get_user_model().objects.create_superuser(username='whatsapp-admin',password='test-only-password-147')
  self.client.force_login(u)
  state=self.client.get('/api/state/').json();state['settings']['whatsapp']='987 654 321'
  response=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.json()['settings']['whatsapp'],'+51987654321')
  self.client.logout()
  self.assertContains(self.client.get('/'),'"whatsapp": "51987654321"')

 def test_photo_shape_legacy_and_validation(self):
  db,cfg=initial(True);cfg.pop('photoShape');photos=cfg['photos'].copy()
  self.assertEqual(public_data(db,cfg)[0]['photoShape'],'arch')
  self.assertEqual(validate(db,cfg)[1]['photoShape'],'arch')
  for shape in ('arch','rounded','rectangle'):
   cfg['photoShape']=shape
   saved=validate(db,cfg)[1]
   self.assertEqual(saved['photoShape'],shape)
   self.assertEqual(public_data(db,saved)[0]['photoShape'],shape)
   self.assertEqual(saved['photos'],photos)
  cfg['photoShape']='invalid'
  with self.assertRaises(ValueError):validate(db,cfg)
 def test_photo_shape_saved_and_public(self):
  u=get_user_model().objects.create_superuser(username='shape-admin',password='test-only-password-147');self.client.force_login(u)
  w=Workspace.objects.get_or_create(pk=1,defaults={'data':initial()[0],'settings':initial()[1]})[0]
  w.settings.pop('photoShape',None);w.save()
  state=self.client.get('/api/state/').json();state['settings']['photoShape']='rounded'
  response=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(response.status_code,200)
  self.assertEqual(Workspace.objects.get(pk=1).settings['photoShape'],'rounded')
  self.client.logout();self.assertContains(self.client.get('/'),'"photoShape": "rounded"')

 def test_delivery_date_is_server_owned_and_not_duplicated(self):
  from unittest.mock import patch
  from datetime import date
  u=get_user_model().objects.create_superuser(username='delivery-admin',password='test-only-password-147');self.client.force_login(u)
  db,cfg=initial(True);db['clients']=[{'id':1,'name':'Cliente prueba','kind':'Particular','phone':''}]
  w=Workspace.objects.get_or_create(pk=1,defaults={'data':db,'settings':cfg})[0]
  w.data,w.settings=db,cfg;w.save()
  state=self.client.get('/api/state/').json();p=state['db']['products'][0]
  state['db']['orders']=[{'id':101,'client':1,'product':p['id'],'qty':1,'price':p['price'],'cost':45,'paid':25,'status':'Registrado','method':'Yape','date':'2026-12-07','delivery':'2026-12-16','time':'12:00'}]
  def save(payload):
   res=self.client.put('/api/state/',json.dumps(payload),content_type='application/json');self.assertEqual(res.status_code,200,res.content);return self.client.get('/api/state/').json()
  state=save(state);o=state['db']['orders'][0];o['status']='Entregado';o['deliveredOn']='1900-01-01'
  with patch('core.views.timezone.localdate',return_value=date(2026,12,16)):state=save(state)
  o=state['db']['orders'][0];self.assertEqual(o['deliveredOn'],'2026-12-16');self.assertFalse(o['deliveryDateEstimated']);self.assertEqual(o['paid'],25)
  with patch('core.views.timezone.localdate',return_value=date(2026,12,17)):state=save(state)
  self.assertEqual(len(state['db']['orders']),1);self.assertEqual(state['db']['orders'][0]['deliveredOn'],'2026-12-16')
 def test_legacy_delivery_date(self):
  from .domain import record_delivery_dates
  old={'id':101,'status':'Entregado','delivery':'2026-12-01'};new={**old,'delivery':'2026-12-03'}
  record_delivery_dates([new],[old],'2026-12-07')
  self.assertEqual(new['deliveredOn'],'2026-12-01');self.assertTrue(new['deliveryDateEstimated'])

 def test_footer_defaults_and_public_settings(self):
  from .domain import FOOTER_DEFAULTS
  db,cfg=initial(True)
  for key in FOOTER_DEFAULTS:cfg.pop(key,None)
  self.assertEqual(public_data(db,cfg)[0]['footerBackground'],'#faf7f4')
  _,saved=validate(db,cfg)
  for key,value in FOOTER_DEFAULTS.items():self.assertEqual(saved[key],value)
  self.assertEqual(saved['photos'],cfg['photos'])
  self.assertEqual(saved['whatsapp'],cfg['whatsapp'])

 def test_footer_validation_and_persistence(self):
  user=get_user_model().objects.create_superuser(username='footer-admin',password='test-only-password-147')
  self.client.force_login(user)
  state=self.client.get('/api/state/').json()
  state['settings'].update(footerTerms='Política de prueba\nSegunda línea',footerDelivery='Entrega de prueba',footerPrivacy='<script>texto literal</script>',footerPickup='Recojo previa coordinación',footerCustomerUrl='https://example.com/customer',footerExtraLabel='Trabaja con nosotros',footerExtraUrl='https://example.com/jobs',footerPaymentMethods='Yape, Plin, Visa',footerClaimsUrl='https://example.com/claims',footerBackground='#f1eae6')
  response=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(response.status_code,200,response.content)
  state=self.client.get('/api/state/').json()
  for k,v in [('footerClaimsUrl','javascript:alert(1)'),('footerTerms','x'*12001),('footerBackground','red'),('footerExtraUrl',''),('footerPaymentsImage','bad-image')]:
   payload={**state,'settings':{**state['settings'],k:v}}
   self.assertEqual(self.client.put('/api/state/',json.dumps(payload),content_type='application/json').status_code,400,k)
  self.assertEqual(self.client.get('/api/state/').json()['revision'],state['revision'])
  self.client.logout()
  response=self.client.get('/')
  self.assertNotContains(response,'https://example.com/claims')
  self.assertNotContains(response,'footerClaimsUrl')
  self.assertNotContains(response,'footer-claims')
  self.assertNotContains(response,'Libro de Reclamaciones')
  self.assertEqual(Workspace.objects.get(pk=1).settings['footerClaimsUrl'],'https://example.com/claims')
  self.assertContains(response,'Yape, Plin, Visa')
  self.assertNotContains(response,'<script>texto literal</script>')

 def test_cart_message_is_optional_for_legacy_workspaces(self):
  from .domain import DEFAULTS
  db,cfg=initial(True)
  cfg.pop('cartMessage',None)
  self.assertEqual(public_data(db,cfg)[0]['cartMessage'],DEFAULTS['cartMessage'])
  _,saved=validate(db,cfg)
  self.assertEqual(saved['cartMessage'],DEFAULTS['cartMessage'])
  self.assertEqual(saved['photos'],cfg['photos'])
  self.assertEqual(saved['photoShape'],cfg['photoShape'])

 def test_saved_cart_message_published_without_changing_orders(self):
  user=get_user_model().objects.create_superuser(username='cart-admin',password='test-only-password-147')
  self.client.force_login(user)
  state=self.client.get('/api/state/').json()
  state['settings']['cartMessage']='Hola, este es mi nuevo pedido.'
  initial_orders=state['db']['orders']
  response=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(response.status_code,200,response.content)
  self.assertEqual(self.client.get('/api/state/').json()['db']['orders'],initial_orders)
  self.client.logout()
  response=self.client.get('/')
  self.assertContains(response,'Hola, este es mi nuevo pedido.')
  self.assertContains(response,'Comprar ahora')
  self.assertContains(response,'Añadir al carrito')
  self.assertNotContains(response,'footerClaimsUrl')

 def test_public_category_navigation_from_saved_categories(self):
  user=get_user_model().objects.create_superuser(username='categories-admin',password='test-only-password-147')
  self.client.force_login(user)
  state=self.client.get('/api/state/').json()
  state['db']['categories'].extend(['Navidad','Colección primavera'])
  response=self.client.put('/api/state/',json.dumps(state),content_type='application/json')
  self.assertEqual(response.status_code,200,response.content)
  self.client.logout()
  response=self.client.get('/')
  self.assertContains(response,'id="category-track"')
  self.assertContains(response,'Navidad')
  self.assertContains(response,'Colecci')
  self.assertContains(response,'primavera')
  workspace=Workspace.objects.get(pk=1)
  self.assertEqual(public_data(workspace.data,workspace.settings)[0]['categories'],state['db']['categories'])

@override_settings(SECURE_SSL_REDIRECT=False)
class PwaTests(TestCase):
 def test_manifest_and_catalog_install_metadata(self):
  db,cfg=initial();cfg.update(businessName='Florería “Prueba” & Cía',primary='#ee3377',ruc='private-value')
  Workspace.objects.create(pk=1,data=db,settings=cfg)
  res=self.client.get('/manifest.webmanifest')
  self.assertEqual(res.status_code,200)
  self.assertEqual(res['Content-Type'],'application/manifest+json')
  manifest=json.loads(res.content)
  self.assertEqual(manifest['name'],cfg['businessName'])
  self.assertEqual(manifest['start_url'],'/')
  self.assertEqual(manifest['id'],'/')
  self.assertEqual(manifest['display'],'standalone')
  self.assertEqual(manifest['theme_color'],'#ee3377')
  self.assertNotIn('private-value',res.content.decode())
  self.assertEqual([item['sizes'] for item in manifest['icons']],['192x192','512x512'])
  for item in manifest['icons']:
   response=self.client.get(item['src'])
   self.assertEqual(response.status_code,200)
   self.assertEqual(response['Content-Type'],'image/png')
  page=self.client.get('/')
  self.assertContains(page,'id="install-app"')
  self.assertContains(page,'href="/manifest.webmanifest"')
  self.assertContains(page,'href="/pwa/icon/180.png"')
  self.assertContains(page,'Florería “Prueba” &amp; Cía')
  self.assertNotContains(page,'__FLOWER_PWA_')
  worker=self.client.get('/service-worker.js')
  self.assertEqual(worker.status_code,200)
  self.assertEqual(worker['Service-Worker-Allowed'],'/')
  self.assertIn('no-store',worker['Cache-Control'])
  self.assertEqual(self.client.get('/panel/').status_code,302)
  self.assertEqual(self.client.get('/api/state/').status_code,403)
  self.assertEqual(self.client.get('/pwa/icon/999.png').status_code,404)

 def test_app_icon_uses_logo_and_favicon_and_real_png_sizes(self):
  import base64,io,hashlib
  from PIL import Image
  from .models import ProductMedia
  def sample(color):
   b=io.BytesIO();Image.new('RGB',(300,100),color).save(b,format='PNG');return b.getvalue()
  db,cfg=initial()
  raw=sample('#ff0000')
  cfg['logo']='data:image/png;base64,'+base64.b64encode(raw).decode()
  w=Workspace.objects.create(pk=1,data=db,settings=cfg)
  for size in (180,192,512):
   response=self.client.get(f'/pwa/icon/{size}.png')
   icon=Image.open(io.BytesIO(response.content))
   self.assertEqual(icon.size,(size,size))
   self.assertEqual(icon.getpixel((size//2,size//2)),(255,0,0))
   self.assertEqual(icon.getpixel((0,0)),(255,255,255))
  blue=sample('#0000ff')
  key=hashlib.sha256(blue).hexdigest()+'.png'
  ProductMedia.objects.create(key=key,content=blue,mime='image/png')
  cfg['favicon']='/media/'+key
  w.settings=cfg;w.save()
  icon=Image.open(io.BytesIO(self.client.get('/pwa/icon/192.png').content))
  self.assertEqual(icon.getpixel((96,96)),(0,0,255))
  cfg['favicon']='data:image/png;base64,aW52YWxpZA=='
  w.settings=cfg;w.save()
  icon=Image.open(io.BytesIO(self.client.get('/pwa/icon/192.png').content))
  self.assertEqual(icon.getpixel((96,96)),(255,0,0))
