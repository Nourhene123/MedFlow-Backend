from django.urls import path
from .views import (
    CliniqueListView,
    CliniqueCreateView,
    CliniqueUpdateView,
    CliniqueDeleteView,
    assign_managers_to_clinique,
    get_manager_clinics,
    assign_clinics_to_manager,
    all_assignments,
    remove_manager_from_clinique,
)

urlpatterns = [
    # CRUD operations
    path('list/', CliniqueListView.as_view(), name='list_cliniques'),
    path('create-clinique/', CliniqueCreateView.as_view(), name='create_clinique'),
    path('<int:pk>/update/', CliniqueUpdateView.as_view(), name='update_clinique'),
    path('<int:pk>/delete/', CliniqueDeleteView.as_view(), name='delete_clinique'),
    path('assignments/', all_assignments, name='all_assignments'),
    # Assign / manage relations
    path('<int:pk>/assign-managers/', assign_managers_to_clinique, name='assign_managers'),
    path('managers/<int:pk>/clinics/', get_manager_clinics, name='manager_clinics'),
    path('managers/<int:pk>/assign-clinics/', assign_clinics_to_manager, name='assign_clinics'),
    path('<int:pk>/remove-manager/', remove_manager_from_clinique, name='remove_manager'),
]
