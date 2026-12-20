from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from accounts.exceptions import MemberProfileNotFoundError
from accounts.models import MemberProfile, User
from accounts.selectors import (
    member_profile_get,
    member_profile_get_by_user,
    member_profile_list,
    user_get,
    user_list,
)
from accounts.services import (
    member_profile_update,
    user_create,
    user_set_active,
    user_update,
)
from accounts.throttles import RegisterIPThrottle
from core.exceptions import error_response
from core.pagination import (
    DefaultPagination,
    get_paginated_response,
    paginated_schema,
)
from core.views import ManagementAPIView, MemberAPIView, PublicAPIView


class UserOutputSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    full_name = serializers.CharField()
    phone = serializers.CharField()
    email = serializers.EmailField(allow_null=True)
    role = serializers.CharField()
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class MemberProfileOutputSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    code = serializers.CharField()
    birth_date = serializers.DateField(allow_null=True)
    gender = serializers.ChoiceField(
        choices=MemberProfile.Gender.choices,
        allow_null=True,
    )
    notes = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class UserRegisterInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(required=True)
    phone = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True, min_length=8)
    email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    is_active = serializers.BooleanField(required=False)
    birth_date = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(
        choices=MemberProfile.Gender.choices,
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UserMeInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(required=False)
    phone = serializers.CharField(required=False)
    email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    password = serializers.CharField(required=False, write_only=True, min_length=8)


class MemberProfileMeInputSerializer(serializers.Serializer):
    birth_date = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(
        choices=MemberProfile.Gender.choices,
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ManageMemberProfileDetailInputSerializer(serializers.Serializer):
    birth_date = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(
        choices=MemberProfile.Gender.choices,
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class PhoneTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        phone = str(attrs.get("phone", "")).strip()
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            phone=phone,
            password=password,
        )
        if not user or not user.is_active:
            raise AuthenticationFailed(_("No active account found with the given credentials."))

        refresh = self.get_token(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class PhoneTokenObtainPairView(TokenObtainPairView):
    serializer_class = PhoneTokenObtainPairSerializer

    @extend_schema(
        operation_id="accounts_token_create",
        tags=["accounts"],
        responses={
            200: inline_serializer(
                name="TokenObtainPairResponse",
                fields={
                    "refresh": serializers.CharField(),
                    "access": serializers.CharField(),
                },
            )
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


def _get_user_or_404(user_id):
    user = user_get(user_id=user_id)
    if user is None:
        return None, error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            message=_("User not found."),
            code="user_not_found",
        )
    return user, None


def _get_profile_or_404(profile_id=None, user_id=None):
    if profile_id is not None:
        profile = member_profile_get(profile_id=profile_id)
    else:
        profile = member_profile_get_by_user(user_id=user_id)
    if profile is None:
        raise MemberProfileNotFoundError()
    return profile


class UserRegisterAPIView(PublicAPIView):
    throttle_classes = [RegisterIPThrottle]

    @extend_schema(
        operation_id="accounts_register",
        request=UserRegisterInputSerializer,
        responses={201: UserOutputSerializer},
    )
    def post(self, request):
        serializer = UserRegisterInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = user_create(data=serializer.validated_data)
        return Response(UserOutputSerializer(user).data, status=status.HTTP_201_CREATED)


class UserMeAPIView(MemberAPIView):
    @extend_schema(
        operation_id="accounts_me_retrieve",
        responses=UserOutputSerializer,
    )
    def get(self, request):
        return Response(UserOutputSerializer(request.user).data, status=status.HTTP_200_OK)

    @extend_schema(
        operation_id="accounts_me_partial_update",
        request=UserMeInputSerializer,
        responses=UserOutputSerializer,
    )
    def patch(self, request):
        serializer = UserMeInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = user_update(user=request.user, data=serializer.validated_data)
        return Response(UserOutputSerializer(user).data, status=status.HTTP_200_OK)


class MemberProfileMeAPIView(MemberAPIView):
    @extend_schema(
        operation_id="accounts_me_profile_retrieve",
        responses=MemberProfileOutputSerializer,
    )
    def get(self, request):
        profile = _get_profile_or_404(user_id=request.user.id)
        return Response(MemberProfileOutputSerializer(profile).data, status=status.HTTP_200_OK)

    @extend_schema(
        operation_id="accounts_me_profile_partial_update",
        request=MemberProfileMeInputSerializer,
        responses=MemberProfileOutputSerializer,
    )
    def patch(self, request):
        profile = _get_profile_or_404(user_id=request.user.id)
        serializer = MemberProfileMeInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_profile = member_profile_update(profile=profile, data=serializer.validated_data)
        return Response(
            MemberProfileOutputSerializer(updated_profile).data,
            status=status.HTTP_200_OK,
        )


class ManageUserListAPIView(ManagementAPIView):
    required_permissions = {"GET": ["accounts.view_user"]}

    class FilterSerializer(serializers.Serializer):
        search = serializers.CharField(required=False)
        role = serializers.ChoiceField(choices=User.Role.choices, required=False)
        is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
        ordering = serializers.CharField(required=False)

    @extend_schema(
        operation_id="manage_accounts_users_list",
        tags=["manage: users"],
        parameters=[FilterSerializer],
        responses=paginated_schema(UserOutputSerializer, "ManageUserListAPIViewPage"),
    )
    def get(self, request):
        filters_serializer = self.FilterSerializer(data=request.query_params)
        filters_serializer.is_valid(raise_exception=True)
        users = user_list(filters=filters_serializer.validated_data)
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=UserOutputSerializer,
            queryset=users,
            request=request,
            view=self,
        )


class ManageUserDetailAPIView(ManagementAPIView):
    required_permissions = {"GET": ["accounts.view_user"]}

    @extend_schema(
        operation_id="manage_accounts_users_retrieve",
        tags=["manage: users"],
        responses=UserOutputSerializer,
    )
    def get(self, request, user_id):
        target_user, err = _get_user_or_404(user_id)
        if err:
            return err
        return Response(UserOutputSerializer(target_user).data, status=status.HTTP_200_OK)


class ManageMemberProfileListAPIView(ManagementAPIView):
    required_permissions = {"GET": ["accounts.view_memberprofile"]}

    class FilterSerializer(serializers.Serializer):
        search = serializers.CharField(required=False)
        gender = serializers.ChoiceField(
            choices=MemberProfile.Gender.choices, required=False
        )
        is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
        ordering = serializers.CharField(required=False)

    @extend_schema(
        operation_id="manage_accounts_member_profiles_list",
        tags=["manage: member-profiles"],
        parameters=[FilterSerializer],
        responses=paginated_schema(
            MemberProfileOutputSerializer, "ManageMemberProfileListAPIViewPage"
        ),
    )
    def get(self, request):
        filters_serializer = self.FilterSerializer(data=request.query_params)
        filters_serializer.is_valid(raise_exception=True)
        profiles = member_profile_list(filters=filters_serializer.validated_data)
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=MemberProfileOutputSerializer,
            queryset=profiles,
            request=request,
            view=self,
        )


class ManageMemberProfileDetailAPIView(ManagementAPIView):
    required_permissions = {
        "GET": ["accounts.view_memberprofile"],
        "PATCH": ["accounts.change_memberprofile"],
    }

    @extend_schema(
        operation_id="manage_accounts_member_profiles_retrieve",
        tags=["manage: member-profiles"],
        responses=MemberProfileOutputSerializer,
    )
    def get(self, request, profile_id):
        profile = _get_profile_or_404(profile_id=profile_id)
        return Response(MemberProfileOutputSerializer(profile).data, status=status.HTTP_200_OK)

    @extend_schema(
        operation_id="manage_accounts_member_profiles_partial_update",
        tags=["manage: member-profiles"],
        request=ManageMemberProfileDetailInputSerializer,
        responses=MemberProfileOutputSerializer,
    )
    def patch(self, request, profile_id):
        profile = _get_profile_or_404(profile_id=profile_id)
        serializer = ManageMemberProfileDetailInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_profile = member_profile_update(profile=profile, data=serializer.validated_data)
        return Response(
            MemberProfileOutputSerializer(updated_profile).data,
            status=status.HTTP_200_OK,
        )


class ManageUserActivateAPIView(ManagementAPIView):
    is_active = True
    required_permissions = {"POST": ["accounts.view_user", "accounts.change_user"]}

    @extend_schema(
        operation_id="manage_accounts_users_activate",
        tags=["manage: users"],
        request=None,
        responses=UserOutputSerializer,
    )
    def post(self, request, user_id):
        target_user, err = _get_user_or_404(user_id)
        if err:
            return err
        updated_user = user_set_active(user=target_user, is_active=True)
        return Response(UserOutputSerializer(updated_user).data, status=status.HTTP_200_OK)


class ManageUserDeactivateAPIView(ManagementAPIView):
    is_active = False
    required_permissions = {"POST": ["accounts.view_user", "accounts.change_user"]}

    @extend_schema(
        operation_id="manage_accounts_users_deactivate",
        tags=["manage: users"],
        request=None,
        responses=UserOutputSerializer,
    )
    def post(self, request, user_id):
        target_user, err = _get_user_or_404(user_id)
        if err:
            return err
        updated_user = user_set_active(user=target_user, is_active=False)
        return Response(UserOutputSerializer(updated_user).data, status=status.HTTP_200_OK)