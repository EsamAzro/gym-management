from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts import apis

app_name = "accounts"

urlpatterns = [
    path("token/", apis.PhoneTokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("register/", apis.UserRegisterAPIView.as_view(), name="auth-register"),
    path("me/", apis.UserMeAPIView.as_view(), name="auth-me"),
    path("me/profile/", apis.MemberProfileMeAPIView.as_view(), name="auth-member-profile"),
]