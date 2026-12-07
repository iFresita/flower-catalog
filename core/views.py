import os,json,hmac,base64,hashlib,re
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
from .models import Workspace
from .domain import initial,validate,public_data,script_json,ROOT,DEFAULTS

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
 return HttpResponse(re.sub(r'/\*FLOWER_(CONFIG|PRODUCTS)\*/(?:\{\}|\[\])',lambda m:script_json(cfg if m[1]=='CONFIG' else products),template('catalog.html')))

def storage():
 import boto3
 host=os.environ.get('CELLAR_ADDON_HOST','');endpoint=os.getenv('CELLAR_ENDPOINT',('https://'+host) if host and not host.startswith('http') else host)
 return boto3.client('s3',endpoint_url=endpoint,aws_access_key_id=os.getenv('CELLAR_ADDON_KEY_ID'),aws_secret_access_key=os.getenv('CELLAR_ADDON_KEY_SECRET'))
def store_images(cfg):
 bucket=os.getenv('CELLAR_BUCKET')
 if not bucket:return cfg
 client=storage()
 def save(v):
  if not v.startswith('data:'):return v
  mime,raw=v.split(',',1);raw=base64.b64decode(raw);ext={'data:image/jpeg;base64':'jpg','data:image/png;base64':'png','data:image/webp;base64':'webp'}[mime];key=hashlib.sha256(raw).hexdigest()+'.'+ext
  client.put_object(Bucket=bucket,Key='flower/'+key,Body=raw,ContentType=mime[5:].split(';')[0]);return '/media/'+key
 for k in ('logo','favicon'):cfg[k]=save(cfg[k])
 cfg['photos']={k:save(v) for k,v in cfg['photos'].items()};return cfg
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
   cfg=store_images(cfg);w.data=db;w.settings=cfg;w.revision+=1;w.save()
  return JsonResponse({'revision':w.revision,'settings':w.settings})
 except (ValueError,KeyError,TypeError,OverflowError) as e:return JsonResponse({'error':str(e)},status=400)

def placeholder(r):return HttpResponse((ROOT/'static'/'placeholder.svg').read_text(),content_type='image/svg+xml')
def media(r,key):
 if not re.fullmatch(r'[a-f0-9]{64}\.(jpg|png|webp)',key) or not os.getenv('CELLAR_BUCKET'):raise Http404
 try:
  obj=storage().get_object(Bucket=os.environ['CELLAR_BUCKET'],Key='flower/'+key)
  response=HttpResponse(obj['Body'].read(3*1024*1024+1),content_type={'jpg':'image/jpeg','png':'image/png','webp':'image/webp'}[key.rsplit('.',1)[1]]);response['Cache-Control']='public, max-age=86400';return response
 except Exception:raise Http404

def health(r):return JsonResponse({'status':'ok'})
