ADMIN = "ADMIN"
RECEPTIONIST = "RECEPTIONIST"
TRAINER = "TRAINER"
MEMBER = "MEMBER"

ROLE_DEFINITIONS = {
    ADMIN: {
        "description": "Manages gym users, staff roles, member profiles, subscriptions, and system settings.",
        "permissions": [
            "accounts.view_user",
            "accounts.add_user",
            "accounts.change_user",
            "accounts.delete_user",
            "accounts.view_memberprofile",
            "accounts.add_memberprofile",
            "accounts.change_memberprofile",
            "accounts.delete_memberprofile",
            "subscriptions.view_subscription",
            "subscriptions.add_subscription",
            "subscriptions.change_subscription",
            "subscriptions.delete_subscription",
        ],
    },
    RECEPTIONIST: {
        "description": "Registers members, updates member profiles, and manages cash subscription workflows.",
        "permissions": [
            "accounts.view_user",
            "accounts.add_user",
            "accounts.change_user",
            "accounts.view_memberprofile",
            "accounts.add_memberprofile",
            "accounts.change_memberprofile",
            "subscriptions.view_subscription",
            "subscriptions.add_subscription",
            "subscriptions.change_subscription",
        ],
    },
    TRAINER: {
        "description": "Views assigned member profiles and subscription status for training follow-up.",
        "permissions": [
            "accounts.view_user",
            "accounts.view_memberprofile",
            "subscriptions.view_subscription",
        ],
    },
    MEMBER: {
        "description": "Views own account and member profile details and own subscription status.",
        "permissions": [
            "accounts.view_user",
            "accounts.change_user",
            "accounts.view_memberprofile",
            "subscriptions.view_subscription",
        ],
    },
}

ROLE_NAMES = list(ROLE_DEFINITIONS)