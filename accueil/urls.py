from django.urls import path
from . import views

from . import views_annales

urlpatterns = [
    path('', views.home, name='home'),
    path('annales/2025/', views_annales.annale_2025, name='annale_2025'),
    path('about', views.about, name='about'),
    path('nouveautes/', views.nouveautes, name='nouveautes'),
    path('donnees-personnelles/', views.donnees_personnelles, name='donnees_personnelles'),

]
