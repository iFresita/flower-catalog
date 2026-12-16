import re, math, json, base64, datetime
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
CATEGORIES=['Aniversario','Día de la Madre','San Valentín','Cumpleaños','Otros']
TAGS=['Rosas','Peonías','Tulipanes','De temporada']
STATUSES=['Registrado','En preparación','En ruta','Entregado','Cancelado']
METHODS=['Yape','Efectivo','Transferencia','Tarjeta','Plin']
DEFAULTS={'appName':'Flower Catalog','businessName':'Mi florería','logo':'','favicon':'','primary':'#917e70','secondary':'#491c2c','background':'#ffffff','adminColor':'#425b48','description':'','address':'','mapsUrl':'','phone':'','email':'','hours':'','ruc':'','legalName':'','whatsapp':'','generalMessage':'Hola, quisiera información sobre sus arreglos florales.','productMessage':'Hola, me interesa {producto} ({precio}). ¿Podrían indicarme su disponibilidad?','facebook':'','instagram':'','tiktok':'','footerTitle':'¿Buscas algo más? Escríbenos','footerText':'¿No encontraste lo que buscas o necesitas un pedido especial? Escríbenos directamente a WhatsApp.','photos':{},'photoShape':'arch','cartMessage':'Hola, quisiera realizar el siguiente pedido:'}
# Optional footer settings are backwards compatible with older JSON workspaces.
FOOTER_DEFAULTS={
 'footerBackground':'#faf7f4',
 'footerTerms':'','footerDelivery':'','footerPrivacy':'',
 'footerPickup':'','footerCustomerUrl':'','footerExtraLabel':'','footerExtraUrl':'',
 'footerPaymentMethods':'','footerPaymentsImage':'','footerClaimsUrl':'','footerClaimsImage':'',
}
DEFAULTS.update(FOOTER_DEFAULTS)
FOOTER_IMAGES=('footerPaymentsImage','footerClaimsImage')
FOOTER_URLS=('footerCustomerUrl','footerExtraUrl','footerClaimsUrl')
FOOTER_POLICIES=('footerTerms','footerDelivery','footerPrivacy')
PHOTO_SHAPES=('arch','rounded','rectangle')
# Keep any previously saved claims settings dormant/private; the public catalog
# and settings UI no longer expose the feature.
PUBLIC_FIELDS=set(DEFAULTS)-{'legalName','ruc','adminColor','appName','photos','footerClaimsUrl','footerClaimsImage'}

def initial(demo=False):
 db={'stock':[],'products':[],'clients':[],'orders':[],'categories':CATEGORIES.copy(),'tags':TAGS.copy()}; cfg={**DEFAULTS,'photos':{}}
 if demo:
  for p in json.loads((ROOT/'sample_products.json').read_text()):
   cfg['photos'][str(p['id'])]=p.pop('img');db['products'].append({**p,'recipe':{},'extra':0,'published':True})
  db['stock']=[{'id':1,'name':'Rosas rojas','unit':'tallo','qty':18,'min':30,'cost':0.9},{'id':2,'name':'Papel decorativo','unit':'hoja','qty':55,'min':20,'cost':2}]
  db['products'][0]['recipe']={'1':50,'2':3};db['products'][0]['extra']=8
 return db,cfg

def require(condition,message):
 if not condition: raise ValueError(message)
def text(v,maxlen=1000,required=False):
 require(isinstance(v,str) and len(v)<=maxlen and (not required or bool(v.strip())), 'Texto inválido o demasiado largo.');return v

def number(v,positive=False,integer=False):
 require(type(v) in (int,float) and math.isfinite(v) and (v>0 if positive else v>=0) and v<=100000000 and (not integer or int(v)==v),'Cantidad o importe inválido.');return v

def list_text(v):
 require(isinstance(v,list) and len(v)<=100,'Clasificación inválida.');return [text(x,100,True) for x in v]

def image(v):
 text(v,4*1024*1024)
 if not v:return v
 if re.fullmatch(r'/media/[a-f0-9]{64}\.(jpg|png|webp)',v):return v
 m=re.fullmatch(r'data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)',v)
 require(m is not None,'Formato de imagen inválido.')
 raw=base64.b64decode(m[2],validate=True)
 require(len(raw)<=3*1024*1024,'Imagen demasiado grande.')
 require((m[1]=='jpeg' and raw.startswith(b'\xff\xd8')) or (m[1]=='png' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or (m[1]=='webp' and raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'),'Imagen inválida.')
 return v

MAX_PRODUCT_PHOTOS=8

def gallery(value):
 if isinstance(value,str):return [value] if value else []
 require(isinstance(value,list) and len(value)<=MAX_PRODUCT_PHOTOS,'Máximo 8 fotografías por producto.')
 require(all(isinstance(v,str) and v for v in value),'Fotografía inválida.')
 for v in value:image(v)
 return value

def whatsapp_digits(value):
 # Peru is the default only for a nine-digit mobile entered without a prefix.
 # A leading + or 00 explicitly indicates an international number.
 value=text(value,100).strip()
 if not value:return ''
 require(re.fullmatch(r'\+?[0-9][0-9 ().-]*',value),'WhatsApp inválido. Usa un número móvil o internacional con código de país.')
 digits=re.sub(r'[^0-9]','',value)
 explicit=value.startswith('+') or digits.startswith('00')
 if not value.startswith('+') and digits.startswith('00'):digits=digits[2:]
 if not explicit and re.fullmatch(r'9[0-9]{8}',digits):digits='51'+digits
 require(re.fullmatch(r'[1-9][0-9]{7,14}',digits),'WhatsApp inválido. Revisa el código de país y el número.')
 # A Peru mobile must have exactly nine national digits; landlines remain supported.
 if digits.startswith('519'):require(len(digits)==11,'WhatsApp de Perú: ingresa 9 dígitos de celular después del 51.')
 return digits

def validate(db,cfg):
 require(isinstance(db,dict) and isinstance(cfg,dict),'Formato inválido.')
 for k in ('categories','tags'): list_text(db[k])
 for k in ('stock','products','clients','orders'):
  a=db[k];require(isinstance(a,list) and len(a)<=20000,'Límite de registros superado.');ids=[]
  for x in a:
   require(isinstance(x,dict),'Registro inválido.');ids.append(number(x['id'],True,True))
  require(len(ids)==len(set(ids)),'Identificadores duplicados.')
 stock={x['id'] for x in db['stock']};products={x['id'] for x in db['products']};clients={x['id'] for x in db['clients']}
 for s in db['stock']:
  text(s['name'],180,True);text(s['unit'],40,True)
  for k in ('qty','min','cost'):number(s[k])
 for p in db['products']:
  text(p['name'],180,True);text(p.get('description',''));number(p['price'],True);number(p['extra']);require(isinstance(p.get('published',True),bool),'Publicación inválida.')
  if p.get('old') is not None: require(number(p['old'],True)>p['price'],'Precio anterior inválido.')
  for k in ('categories','tags'):require(set(list_text(p[k]))<=set(db[k]),'Clasificación inexistente.')
  require(isinstance(p['recipe'],dict),'Receta inválida.')
  for k,v in p['recipe'].items():require(int(k) in stock,'Insumo inexistente.');number(v)
 for c in db['clients']:text(c['name'],180,True);require(c['kind'] in ('Particular','Corporativo'),'Tipo de cliente inválido.');text(c.get('phone',''),40)
 for o in db['orders']:
  require(o['client'] in clients and o['product'] in products,'Pedido con referencias inválidas.');number(o['qty'],True,True);number(o['price'],True);number(o['cost']);require(number(o['paid'])<=o['price']*o['qty']+1e-8,'Cobro superior al pedido.');require(o['status'] in STATUSES and o['method'] in METHODS,'Estado o medio inválido.')
  for k in ('date','delivery'):datetime.date.fromisoformat(o[k])
  datetime.time.fromisoformat(o['time'])
 # Older workspaces do not yet have this optional visual preference.
 cfg.setdefault('photoShape',DEFAULTS['photoShape'])
 cfg.setdefault('cartMessage',DEFAULTS['cartMessage'])
 for k,v in FOOTER_DEFAULTS.items():cfg.setdefault(k,v)
 for k in DEFAULTS:
  if k=='photoShape':require(cfg[k] in PHOTO_SHAPES,'Estilo de fotografía inválido.')
  elif k in ('logo','favicon',*FOOTER_IMAGES):image(cfg[k])
  elif k in FOOTER_POLICIES:text(cfg[k],12000)
  elif k in FOOTER_URLS:
   v=text(cfg[k],1000).strip();cfg[k]=v
   if v:
    parsed=urlsplit(v)
    require(parsed.scheme=='https' and bool(parsed.hostname) and not parsed.username and not parsed.password and not re.search(r'[\s<>"\'\\]',v),'Enlace HTTPS del pie de página inválido.')
  elif k=='photos':
   require(isinstance(cfg[k],dict),'Fotos inválidas.')
   for i,v in cfg[k].items():
    require(int(i) in products,'Foto sin producto.');
    for photo in gallery(v):image(photo)
  elif k in ('primary','secondary','background','adminColor','footerBackground'):require(isinstance(cfg[k],str) and re.fullmatch(r'#[0-9a-fA-F]{6}',cfg[k]),'Color inválido.')
  else:text(cfg[k],1000,k in ('appName','businessName'))
 for k in ('mapsUrl','facebook','instagram','tiktok'):require(not cfg[k] or re.fullmatch(r'https://[^\s<>"\']+',cfg[k]),'Enlace HTTPS inválido.')
 require(bool(cfg['footerExtraLabel'].strip())==bool(cfg['footerExtraUrl']),'Completa el nombre y el enlace adicional del pie de página.')
 require(len(cfg['footerPaymentMethods'])<=300,'Los medios de pago admiten hasta 300 caracteres.')
 digits=whatsapp_digits(cfg['whatsapp']);cfg['whatsapp']='+'+digits if digits else ''
 return db,{k:cfg[k] for k in DEFAULTS}

def public_data(db,cfg):
 out={k:cfg.get(k,DEFAULTS[k]) for k in PUBLIC_FIELDS}
 if out['photoShape'] not in PHOTO_SHAPES:out['photoShape']=DEFAULTS['photoShape']
 try:out['whatsapp']=whatsapp_digits(out['whatsapp'])
 except (ValueError,TypeError):out['whatsapp']=''
 out['logo']=out['logo'] or '/placeholder.svg';out['categories']=db['categories'];out['tags']=db['tags']
 return out,[{k:p.get(k) for k in ('id','name','price','old','description','categories','tags')}|{'img':(gallery(cfg.get('photos',{}).get(str(p['id']),'')) or ['/placeholder.svg'])[0],'images':gallery(cfg.get('photos',{}).get(str(p['id']),'')) or ['/placeholder.svg']} for p in db['products'] if p.get('published',True)]

def record_delivery_dates(orders, previous_orders, today):
 """Server-owned actual delivery dates; old delivered orders use an explicitly estimated date."""
 previous={o['id']:o for o in previous_orders}
 for order in orders:
  order.pop('deliveredOn',None);order.pop('deliveryDateEstimated',None)
  if order['status']!='Entregado':continue
  old=previous.get(order['id'])
  if old and old['status']=='Entregado':
   order['deliveredOn']=old.get('deliveredOn') or old['delivery']
   order['deliveryDateEstimated']=old.get('deliveryDateEstimated',not bool(old.get('deliveredOn')))
  else:
   order['deliveredOn']=today
   order['deliveryDateEstimated']=False
 return {str(o['id']):{'deliveredOn':o['deliveredOn'],'deliveryDateEstimated':o['deliveryDateEstimated']} for o in orders if o['status']=='Entregado'}

def script_json(x):return json.dumps(x,ensure_ascii=True,allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
