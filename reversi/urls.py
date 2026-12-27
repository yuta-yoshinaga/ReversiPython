from django.urls import re_path
from . import views

urlpatterns = [
    re_path(r'^FrontController', views.frontController, name='frontController'),
    re_path(r'', views.index_template, name='index_template'),
]
