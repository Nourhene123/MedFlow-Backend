from django.urls import path
from .views import (CliniqueListView,get_manager_clinics, CliniqueCreateView, CliniqueUpdateView, assign_clinics_to_manager,CliniqueDeleteView,assign_managers_to_clinique)

urlpatterns = [
    path('list/', CliniqueListView.as_view(), name='list_cliniques'),
    path('create-clinique/', CliniqueCreateView.as_view(), name='create_clinique'),
    path('<int:pk>/update/', CliniqueUpdateView.as_view(), name='update_clinique'),
    path('<int:pk>/delete/', CliniqueDeleteView.as_view(), name='delete_clinique'),
    path('<int:pk>/assign-managers/', assign_managers_to_clinique, name='assign_managers'),
    path('managers/<int:pk>/clinics/', get_manager_clinics, name='manager-clinics'),
    path('managers/<int:pk>/assign-clinics/', assign_clinics_to_manager, name='assign_clinics'),  # New endpoint
]