from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from . import views
from . import api_views

urlpatterns = [
    # Web Views
    path('', views.course_list, name='course_list'), # Landing page is now course list
    path('dashboard/', views.course_dashboard, name='course_dashboard'),
    path('profile/', views.profile_setup, name='profile_setup'),
    path('request-course/', views.request_course, name='request_course'),
    path('lesson/<int:lesson_id>/', views.lesson_detail, name='lesson_detail'),
    path('lesson/<int:lesson_id>/ask/', views.ask_lesson_question, name='ask_lesson_question'),
    path('lesson/<int:lesson_id>/append/', views.append_explanation, name='append_explanation'),
    path('course/<int:course_id>/export-pdf/', views.export_course_pdf, name='export_course_pdf'),

    # API Views
    path('api/generate-course/', api_views.CourseGenerationAPI.as_view(), name='api_generate_course'),
    path('api/lesson/<int:lesson_id>/', api_views.LessonDetailAPI.as_view(), name='api_lesson_detail'),

    # Swagger Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
