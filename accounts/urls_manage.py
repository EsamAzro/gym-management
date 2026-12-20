from django.urls import path

from accounts import apis

app_name = "accounts_manage"

urlpatterns = [
    path("users/", apis.ManageUserListAPIView.as_view(), name="manage-user-list"),
    path("users/<int:user_id>/", apis.ManageUserDetailAPIView.as_view(), name="manage-user-detail"),
    path(
        "users/<int:user_id>/deactivate/",
        apis.ManageUserDeactivateAPIView.as_view(),
        name="manage-user-deactivate",
    ),
    path(
        "users/<int:user_id>/activate/",
        apis.ManageUserActivateAPIView.as_view(),
        name="manage-user-activate",
    ),
    path(
        "member-profiles/",
        apis.ManageMemberProfileListAPIView.as_view(),
        name="manage-member-profile-list",
    ),
    path(
        "member-profiles/<int:profile_id>/",
        apis.ManageMemberProfileDetailAPIView.as_view(),
        name="manage-member-profile-detail",
    ),
]