from django.urls import path
from core import views
urlpatterns=[path('',views.catalog),path('panel/',views.panel),path('instalar/',views.setup),path('ingresar/',views.signin),path('salir/',views.signout),path('api/state/',views.state),path('api/product-photo/',views.upload_photo),path('placeholder.svg',views.placeholder),path('health/',views.health),path('media/<str:key>',views.media)]
