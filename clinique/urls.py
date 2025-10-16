from django.urls import path
from .views import CliniqueCreateView

urlpatterns = [
    path('create-clinique/', CliniqueCreateView.as_view(), name='create_clinique'),
]
