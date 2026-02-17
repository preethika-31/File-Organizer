from django.urls import path
from . import views

urlpatterns = [
    path('', views.organize_files, name='organize'),
    path('history/', views.history, name='history'),

]
