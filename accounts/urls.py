# accounts/urls.py
from django.urls import path
from .views import ManagerCreateView, LoginView

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('create-manager/', ManagerCreateView.as_view(), name='create_manager'),

]