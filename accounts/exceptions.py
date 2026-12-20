from core.exceptions import NotFoundError


class MemberProfileNotFoundError(NotFoundError):
    default_detail = "Member profile not found."
    default_code = "member_profile_not_found"