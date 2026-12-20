from rest_framework.throttling import SimpleRateThrottle


class RegisterIPThrottle(SimpleRateThrottle):
    scope = "register_ip"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }