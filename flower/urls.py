from django.urls import path
from core import views, pwa
urlpatterns=[path('',views.catalog),path('panel/',views.panel),path('instalar/',views.setup),path('ingresar/',views.signin),path('salir/',views.signout),path('api/state/',views.state),path('api/product-photo/',views.upload_photo),path('placeholder.svg',views.placeholder),path('health/',views.health),path('manifest.webmanifest',pwa.manifest),path('pwa/icon/<int:size>.png',pwa.icon),path('service-worker.js',pwa.service_worker),path('media/<str:key>',views.media)]
