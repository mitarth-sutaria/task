from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'subjects', views.SubjectViewSet, basename='subject')
router.register(r'marks', views.MarkViewSet, basename='mark')

urlpatterns = [
    # Authentication endpoints
    path('auth/register/', views.register_user, name='register'),
    path('auth/login/', views.login_user, name='login'),
    path('auth/logout/', views.logout_user, name='logout'),
    path('auth/profile/', views.user_profile, name='profile'),
    
    # Reports
    path('report/', views.student_report, name='student-report'),
    path('students/', views.list_students, name='list-students'),
    
    # Router URLs
    path('', include(router.urls)),
]