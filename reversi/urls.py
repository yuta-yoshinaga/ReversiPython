from django.urls import path
from . import views

urlpatterns = [
    path('FrontController', views.frontController, name='frontController'),
    path('version', views.version, name='version'),
    path('', views.index_template, name='index_template'),
]
