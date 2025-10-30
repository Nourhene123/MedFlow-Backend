# accounts/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ManagerCreateView, LoginView, UserViewSet

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')


urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('create-manager/', ManagerCreateView.as_view(), name='create_manager'),
    path('', include(router.urls)),
]