# catalog/urls.py
from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.index, name='index'),
    path('search/', views.global_search, name='search'),

    path('herbs/', views.herb_list, name='herb_list'),
    path('herbs/new/', views.herb_form, name='herb_create'),
    path('herbs/export/', views.herb_export, name='herb_export'),
    path('herbs/<int:pk>/', views.herb_detail, name='herb_detail'),
    path('herbs/<int:pk>/edit/', views.herb_form, name='herb_update'),
    path('herbs/<int:pk>/delete/', views.herb_delete, name='herb_delete'),

    path('formulas/', views.formula_list, name='formula_list'),
    path('formulas/new/', views.formula_form, name='formula_create'),
    path('formulas/<int:pk>/', views.formula_detail, name='formula_detail'),
    path('formulas/<int:pk>/edit/', views.formula_form, name='formula_update'),
    path('formulas/<int:pk>/delete/', views.formula_delete, name='formula_delete'),

    path('cases/', views.case_list, name='case_list'),
    path('cases/new/', views.case_form, name='case_create'),
    path('cases/<int:pk>/', views.case_detail, name='case_detail'),
    path('cases/<int:pk>/edit/', views.case_form, name='case_update'),
    path('cases/<int:pk>/delete/', views.case_delete, name='case_delete'),

    path('api/herbs/search/', views.api_herb_search, name='api_herb_search'),
    path('api/formulas/check/', views.api_check_rx, name='api_check_rx'),
    path('data/reset/', views.data_reset, name='data_reset'),
]
