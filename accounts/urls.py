from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LogoutView,
    list_medecins_by_receptionniste_clinique,
    ManagerCreateView,
    current_user_view,
    list_patients_by_receptionniste_clinique,
    LoginView,
    UserViewSet,
    create_medecin_view,
    delete_medecin_view,
    update_medecin_view,
    list_medecins_view,
    create_patient_view,
    list_patients_view,
    update_patient_view,
    delete_patient_view,
    create_receptionniste_view,
    list_receptionnistes_view,
    update_receptionniste_view,
    delete_receptionniste_view,
    create_user_template_view,
    PatientDetailForStaffSimpleView,    patient_count_view,
)



router = DefaultRouter()
router.register('users', UserViewSet, basename='user')


urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('create-manager/', ManagerCreateView.as_view(), name='create_manager'),
    path('current-user/', current_user_view, name='current_user'),
    path('create-medecin/', create_medecin_view, name='create_medecin'),
    path('medecins/<int:pk>/delete/', delete_medecin_view, name='delete_medecin'),
    path('medecins/<int:pk>/', update_medecin_view, name='update_medecin'),
    path('list-medecins/', list_medecins_view, name='list_medecins')
    ,path('create-patient/', create_patient_view, name='create_patient'),
    path('patients/count/', patient_count_view, name='patient_count'),  # Add this line

    path('patients/', list_patients_view, name='list_patients'),
    path('patients/<int:pk>/', update_patient_view, name='update_patient'),
    path('patients/<int:pk>/delete/', delete_patient_view, name='delete_patient'),

    path('create-receptionniste/', create_receptionniste_view, name='create_receptionniste'),
    path('patients/by-clinique/', list_patients_by_receptionniste_clinique,name='patients_by_receptionniste_clinique',
    ),
    path('medecins/by-clinique/', list_medecins_by_receptionniste_clinique, name='medecins_by_clinique'),
    path('receptionnistes/', list_receptionnistes_view, name='list_receptionnistes'),
    path('receptionnistes/<int:pk>/', update_receptionniste_view, name='update_receptionniste'),
    path('receptionnistes/<int:pk>/delete/', delete_receptionniste_view, name='delete_receptionniste'),
    path('users/create/template/', create_user_template_view, name='create_user_template'),
    path('', include(router.urls)),
    path('patients/<int:pk>/simple/', PatientDetailForStaffSimpleView.as_view(), name='patient-detail-simple'),


]