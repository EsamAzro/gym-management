from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import MemberProfile

User = get_user_model()


class AccountsAPITests(APITestCase):
    def setUp(self):
        self.register_url = reverse("accounts:auth-register")
        self.token_url = reverse("accounts:token-obtain-pair")
        self.refresh_url = reverse("accounts:token-refresh")
        self.me_url = reverse("accounts:auth-me")
        self.me_profile_url = reverse("accounts:auth-member-profile")
        self.manage_profiles_url = reverse("accounts_manage:manage-member-profile-list")

        self.member_password = "StrongPassword123!"
        self.admin_password = "AdminPassword123!"

        self.admin_user = User.objects.create_superuser(
            phone="0990000001",
            password=self.admin_password,
            full_name="Admin User",
        )

    def _auth_client(self, phone, password):
        response = self.client.post(
            self.token_url,
            {"phone": phone, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access = response.data["access"]
        refresh = response.data["refresh"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return access, refresh

    def test_register_token_me_and_profile_flow(self):
        register_payload = {
            "full_name": "Ahmad Ali",
            "phone": "0991112233",
            "password": self.member_password,
        }
        res = self.client.post(self.register_url, register_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["phone"], "0991112233")
        self.assertEqual(res.data["role"], User.Role.MEMBER)

        access, refresh = self._auth_client("0991112233", self.member_password)
        self.assertTrue(access)
        self.assertTrue(refresh)

        me_res = self.client.get(self.me_url)
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["phone"], "0991112233")

        profile_res = self.client.get(self.me_profile_url)
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertTrue(profile_res.data["code"].startswith("GYM-"))

        patch_res = self.client.patch(
            self.me_profile_url,
            {
                "birth_date": "1998-05-14",
                "gender": MemberProfile.Gender.MALE,
                "notes": "جدول صباحي",
            },
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["gender"], MemberProfile.Gender.MALE)
        self.assertEqual(patch_res.data["notes"], "جدول صباحي")

        refresh_res = self.client.post(
            self.refresh_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)

    def test_unauthenticated_me_returns_401(self):
        self.client.credentials()
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_cannot_access_manage_profiles_and_admin_can_update(self):
        self.client.post(
            self.register_url,
            {
                "full_name": "Member Two",
                "phone": "0992223344",
                "password": self.member_password,
            },
            format="json",
        )
        self._auth_client("0992223344", self.member_password)

        forbidden_res = self.client.get(self.manage_profiles_url)
        self.assertIn(
            forbidden_res.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

        self._auth_client(self.admin_user.phone, self.admin_password)
        list_res = self.client.get(self.manage_profiles_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        results = list_res.data.get("results", list_res.data)
        self.assertGreaterEqual(len(results), 1)

        profile_id = results[0]["id"]
        detail_url = reverse(
            "accounts_manage:manage-member-profile-detail",
            kwargs={"profile_id": profile_id},
        )

        get_res = self.client.get(detail_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)

        patch_res = self.client.patch(
            detail_url,
            {"notes": "محدّث من الإدارة"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["notes"], "محدّث من الإدارة")
    def test_manage_member_profiles_filters_404_and_blank_gender(self):
        self.client.post(
            self.register_url,
            {
                "full_name": "Filtered Member",
                "phone": "0993334455",
                "password": self.member_password,
            },
            format="json",
        )
        self._auth_client(self.admin_user.phone, self.admin_password)

        filtered_res = self.client.get(
            self.manage_profiles_url,
            {"search": "0993334455", "is_active": "true", "ordering": "-created_at"},
        )
        self.assertEqual(filtered_res.status_code, status.HTTP_200_OK)
        results = filtered_res.data.get("results", filtered_res.data)
        self.assertEqual(len(results), 1)

        profile_id = results[0]["id"]
        detail_url = reverse(
            "accounts_manage:manage-member-profile-detail",
            kwargs={"profile_id": profile_id},
        )

        blank_gender_res = self.client.patch(
            detail_url,
            {"gender": ""},
            format="json",
        )
        self.assertIn(
            blank_gender_res.status_code,
            (status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST),
        )

        not_found_url = reverse(
            "accounts_manage:manage-member-profile-detail",
            kwargs={"profile_id": 999999},
        )
        not_found_res = self.client.get(not_found_url)
        self.assertEqual(not_found_res.status_code, status.HTTP_404_NOT_FOUND)    