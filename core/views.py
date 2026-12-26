import os,json,hmac,base64,hashlib,re,logging
from pathlib import Path
from django.contrib.auth import authenticate,login,logout,get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse,JsonResponse,Http404
from django.shortcuts import redirect,render
from django.middleware.csrf import get_token
from django.views.decorators.http import require_http_methods,require_POST
from django.views.decorators.cache import never_cache
from django.utils.html import escape
from django.utils import timezone
from .models import Workspace, ProductMedia
from .domain import initial,validate,public_data,script_json,ROOT,DEFAULTS,image,record_delivery_dates,FOOTER_IMAGES
logger=logging.getLogger(__name__)

def getws():
 db,cfg=initial();return Workspace.objects.get_or_create(pk=1,defaults={'data':db,'settings':cfg})[0]
def blob(w):return {'db':w.data,'settings':w.settings,'revision':w.revision}
def template(name):return (ROOT/'templates'/name).read_text()
def secure(r):return r.user.is_authenticated and r.user.is_superuser
@never_cache
def setup(r):
 if get_user_model().objects.filter(is_superuser=True).exists():return redirect('/ingresar/')
 error=''
 if r.method=='POST':
  token=os.getenv('FLOWER_SETUP_TOKEN','')
  if len(token)<24 or not hmac.compare_digest(r.POST.get('token',''),token):error='Código de instalación incorrecto o no configurado.'
  else:
   try:
    user=r.POST.get('username','').strip();password=r.POST.get('password','');name=r.POST.get('business','').strip()
    if not re.fullmatch(r'[\w.@+-]{3,80}',user) or not name or len(name)>180:raise ValueError('Completa usuario y nombre comercial válidos.')
    validate_password(password)
    with transaction.atomic():
     getws();w=Workspace.objects.select_for_update().get(pk=1)
     if get_user_model().objects.filter(is_superuser=True).exists():return redirect('/ingresar/')
     u=get_user_model().objects.create_superuser(username=user,password=password)
     w.data,w.settings=initial(r.POST.get('demo')=='on');w.settings['businessName']=name;w.revision+=1;w.save()
    login(r,u);return redirect('/panel/')
   except (ValueError,ValidationError) as e:error=str(e)
 return render(r,'access.html',{'setup':True,'error':error})
@never_cache
def signin(r):
 if not get_user_model().objects.filter(is_superuser=True).exists():return redirect('/instalar/')
 if secure(r):return redirect('/panel/')
 error=''
 if r.method=='POST':
  u=authenticate(r,username=r.POST.get('username',''),password=r.POST.get('password',''))
  if u and u.is_superuser:login(r,u);return redirect('/panel/')
  error='Credenciales incorrectas.'
 return render(r,'access.html',{'error':error})
@require_POST
def signout(r):logout(r);return redirect('/ingresar/')
@never_cache
def panel(r):
 if not secure(r):return redirect('/ingresar/')
 csrf='<input type="hidden" name="csrfmiddlewaretoken" value="'+str(escape(get_token(r)))+'">'
 return HttpResponse(template('panel.html').replace('<!--CSRF-->',csrf).replace('/*BOOTSTRAP*/{}',script_json(blob(getws())),1))
@never_cache
def catalog(r):
 w=getws();cfg,products=public_data(w.data,w.settings)
 page=template('catalog.html').replace('__FLOWER_PWA_NAME__',str(escape(cfg.get('businessName') or 'Mi florería'))).replace('__FLOWER_PWA_THEME__',cfg['primary'] if re.fullmatch(r'#[0-9a-fA-F]{6}',cfg.get('primary') or '') else DEFAULTS['primary'])
 return HttpResponse(re.sub(r'/\*FLOWER_(CONFIG|PRODUCTS)\*/(?:\{\}|\[\])',lambda m:script_json(cfg if m[1]=='CONFIG' else products),page))

def storage():
 import boto3
 from botocore.config import Config
 host=os.environ.get('CELLAR_ADDON_HOST','').strip()
 endpoint=os.getenv('CELLAR_ENDPOINT','').strip() or (('https://'+host) if host and not host.startswith(('http://','https://')) else host)
 key=os.getenv('CELLAR_ADDON_KEY_ID');secret=os.getenv('CELLAR_ADDON_KEY_SECRET')
 if not endpoint or not key or not secret:raise RuntimeError('CELLAR_CONFIG_MISSING')
 return boto3.client('s3',region_name='us-east-1',endpoint_url=endpoint,aws_access_key_id=key,aws_secret_access_key=secret,config=Config(signature_version='s3v4',request_checksum_calculation='when_required',response_checksum_validation='when_required',s3={'addressing_style':'path'},connect_timeout=8,read_timeout=20,retries={'max_attempts':2,'mode':'standard'}))

def photo_backend():
 mode=os.getenv('FLOWER_MEDIA_WRITE_BACKEND','auto').strip().lower()
 if mode not in ('auto','cellar','mysql'):raise ValueError('MEDIA_BACKEND_INVALID')
 return ('cellar' if os.getenv('CELLAR_BUCKET','').strip() else 'mysql') if mode=='auto' else mode

def photo_error(exc):
 from botocore.exceptions import ClientError, EndpointConnectionError, ConnectTimeoutError, ReadTimeoutError, NoCredentialsError, SSLError
 if isinstance(exc,ClientError):
  code=str(exc.response.get('Error',{}).get('Code','S3Error'))
  return code if re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',code) else 'S3Error'
 if isinstance(exc,(EndpointConnectionError,ConnectTimeoutError,ReadTimeoutError,NoCredentialsError,SSLError)):return type(exc).__name__
 if isinstance(exc,(RuntimeError,ValueError)) and str(exc) in ('CELLAR_CONFIG_MISSING','MEDIA_BACKEND_INVALID','CELLAR_BUCKET_MISSING'):return str(exc)
 return type(exc).__name__

def persist_photo(raw,mime):
 ext={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[mime]
 key=hashlib.sha256(raw).hexdigest()+'.'+ext
 if photo_backend()=='cellar':
  bucket=os.getenv('CELLAR_BUCKET','').strip()
  if not bucket:raise RuntimeError('CELLAR_BUCKET_MISSING')
  storage().put_object(Bucket=bucket,Key='flower/'+key,Body=raw,ContentType=mime,ContentLength=len(raw))
 else:
  ProductMedia.objects.get_or_create(key=key,defaults={'content':raw,'mime':mime})
 return '/media/'+key

def store_images(cfg, previous):
 # Keep all existing product photos (including legacy inline images) untouched.
 # Only new branding and footer images are converted. New product files use upload_photo.
 if photo_backend()=='mysql':return cfg
 for k in ('logo','favicon',*FOOTER_IMAGES):
  v=cfg[k]
  if v.startswith('data:') and v!=previous.get(k):
   mime,raw=v.split(',',1)
   cfg[k]=persist_photo(base64.b64decode(raw),mime[5:].split(';')[0])
 return cfg

@never_cache
@require_POST
def upload_photo(r):
 if not secure(r):return JsonResponse({'error':'Acceso no autorizado'},status=403)
 f=r.FILES.get('photo')
 if not f or f.size>3*1024*1024:return JsonResponse({'error':'Selecciona una fotografía de hasta 3 MB después de comprimir.'},status=400)
 mime=f.content_type
 if mime not in ('image/jpeg','image/png','image/webp'):return JsonResponse({'error':'Formato no admitido. Usa JPG, PNG o WEBP.'},status=400)
 raw=f.read()
 try:image('data:'+mime+';base64,'+base64.b64encode(raw).decode('ascii'))
 except (ValueError,TypeError):return JsonResponse({'error':'El archivo no es una imagen válida.'},status=400)
 try:return JsonResponse({'url':persist_photo(raw,mime)})
 except Exception as exc:
  code=photo_error(exc)
  logger.exception('Error al almacenar fotografía de producto [%s]',code)
  return JsonResponse({'error':'No se pudo almacenar la fotografía. Código: '+code+'. Consulta los Logs del servidor.','code':code},status=503)

@never_cache
@require_http_methods(['GET','PUT'])
def state(r):
 if not secure(r):return JsonResponse({'error':'Acceso no autorizado'},status=403)
 if r.method=='GET':return JsonResponse(blob(getws()))
 try:
  payload=json.loads(r.body);db,cfg=validate(payload['db'],payload['settings']);revision=payload['revision']
  with transaction.atomic():
   getws();w=Workspace.objects.select_for_update().get(pk=1)
   if revision!=w.revision:return JsonResponse({'error':'Otro usuario modificó los datos. Recarga antes de guardar.'},status=409)
   # preserve order snapshots for existing orders
   previous={o['id']:o for o in w.data['orders']}
   for o in db['orders']:
    if o['id'] in previous:
     for k in ('price','cost','qty','product','date','client'):
      if o[k]!=previous[o['id']][k]:raise ValueError('No se puede modificar el costo o precio histórico de un pedido.')
   if not set(previous)<= {o['id'] for o in db['orders']}:raise ValueError('No se permite eliminar pedidos históricos.')
   delivery_dates=record_delivery_dates(db['orders'],w.data['orders'],timezone.localdate().isoformat())
   cfg=store_images(cfg,w.settings);w.data=db;w.settings=cfg;w.revision+=1;w.save()
  return JsonResponse({'revision':w.revision,'settings':w.settings,'deliveryDates':delivery_dates})
 except (ValueError,KeyError,TypeError,OverflowError) as e:return JsonResponse({'error':str(e)},status=400)
 except Exception:
  logger.exception('Error guardando estado de Flower Catalog')
  return JsonResponse({'error':'No se pudo guardar en el servidor. Revisa los Logs y la conexión de MySQL o Cellar.'},status=503)

def placeholder(r):return HttpResponse((ROOT/'static'/'placeholder.svg').read_text(),content_type='image/svg+xml')
def media(r,key):
 if not re.fullmatch(r'[a-f0-9]{64}\.(jpg|png|webp)',key):raise Http404
 local=ProductMedia.objects.filter(key=key).first()
 if local:
  response=HttpResponse(bytes(local.content),content_type=local.mime);response['Cache-Control']='public, max-age=86400';return response
 if not os.getenv('CELLAR_BUCKET'):raise Http404
 try:
  obj=storage().get_object(Bucket=os.environ['CELLAR_BUCKET'].strip(),Key='flower/'+key)
  response=HttpResponse(obj['Body'].read(3*1024*1024+1),content_type={'jpg':'image/jpeg','png':'image/png','webp':'image/webp'}[key.rsplit('.',1)[1]]);response['Cache-Control']='public, max-age=86400';return response
 except Exception:raise Http404

def health(r):return JsonResponse({'status':'ok'})
