from django.urls import path

from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('bookings/', views.my_bookings, name='my_bookings'),
    path('profile/', views.profile_edit, name='profile_edit'),
    path('forgot/', views.forgot_password, name='forgot_password'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('reset/', views.reset_password, name='reset_password'),
]
