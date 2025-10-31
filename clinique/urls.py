from django.urls import path
from .views import (CliniqueListView, CliniqueCreateView, CliniqueUpdateView, CliniqueDeleteView)

urlpatterns = [
    path('list/', CliniqueListView.as_view(), name='list_cliniques'),
    path('create-clinique/', CliniqueCreateView.as_view(), name='create_clinique'),
    path('<int:pk>/update/', CliniqueUpdateView.as_view(), name='update_clinique'),
    path('<int:pk>/delete/', CliniqueDeleteView.as_view(), name='delete_clinique'),
]