from django.utils.http import url_has_allowed_host_and_scheme


def safe_next_url(request, default):
    """Return ?next= / the form's next field / the referrer, but only if it stays on this site."""
    candidate = request.POST.get("next") or request.GET.get("next") or request.META.get("HTTP_REFERER")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return default
