import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent.parent
DEBUG=os.getenv('DJANGO_DEBUG','0')=='1'
SECRET_KEY=os.getenv('DJANGO_SECRET_KEY','dev-only-not-for-production' if DEBUG else '')
if not SECRET_KEY or (not DEBUG and len(SECRET_KEY)<40): raise RuntimeError('Configura DJANGO_SECRET_KEY (40 caracteres aleatorios como mínimo).')
ALLOWED_HOSTS=[x.strip() for x in os.getenv('DJANGO_ALLOWED_HOSTS','localhost,127.0.0.1').split(',') if x.strip()]
CSRF_TRUSTED_ORIGINS=[x.strip() for x in os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS','').split(',') if x.strip()]
ROOT_URLCONF='flower.urls'; WSGI_APPLICATION='flower.wsgi.application'
INSTALLED_APPS=['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.staticfiles','core']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'core/templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth']}}]
if os.getenv('MYSQL_ADDON_HOST') or os.getenv('DB_HOST'):
 DATABASES={'default':{'ENGINE':'django.db.backends.mysql','HOST':os.getenv('MYSQL_ADDON_HOST',os.getenv('DB_HOST')),'PORT':os.getenv('MYSQL_ADDON_PORT',os.getenv('DB_PORT','3306')),'NAME':os.getenv('MYSQL_ADDON_DB',os.getenv('DB_NAME')),'USER':os.getenv('MYSQL_ADDON_USER',os.getenv('DB_USER')),'PASSWORD':os.getenv('MYSQL_ADDON_PASSWORD',os.getenv('DB_PASSWORD')),'CONN_MAX_AGE':60,'OPTIONS':{'charset':'utf8mb4','init_command':"SET sql_mode='STRICT_TRANS_TABLES'"}}}
elif DEBUG or os.getenv('ALLOW_SQLITE')=='1': DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
else: raise RuntimeError('Conecta MySQL antes de desplegar.')
LANGUAGE_CODE='es'; TIME_ZONE='America/Lima'; USE_I18N=True; USE_TZ=True
STATIC_URL='/assets/'; STATIC_ROOT=BASE_DIR/'staticfiles'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'; LOGIN_URL='/ingresar/'
SESSION_COOKIE_SECURE=not DEBUG; CSRF_COOKIE_SECURE=not DEBUG; SESSION_COOKIE_HTTPONLY=True
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https'); SECURE_SSL_REDIRECT=not DEBUG and os.getenv('DJANGO_SSL_REDIRECT','1')=='1'
SECURE_CONTENT_TYPE_NOSNIFF=True; X_FRAME_OPTIONS='SAMEORIGIN'; DATA_UPLOAD_MAX_MEMORY_SIZE=16*1024*1024
AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator','OPTIONS':{'min_length':12}},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},{'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'}]
