from django.urls import path
from .views import CliniqueCreateView, CliniqueDeleteView

urlpatterns = [
    path('create-clinique/', CliniqueCreateView.as_view(), name='create_clinique'),
    path('<int:pk>/delete/', CliniqueDeleteView.as_view(), name='delete_clinique'),
]
