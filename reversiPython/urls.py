from django.urls import include, path

urlpatterns = [
    path('', include('reversi.urls')),
]
