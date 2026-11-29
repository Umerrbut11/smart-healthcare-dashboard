def theme_settings(request):
    """Theme choice and the 'days logged' counter shown in the top bar of every page."""
    context = {"dark_mode": request.session.get("dark_mode", False) if hasattr(request, "session") else False}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        from health.models import HealthRecord

        context["record_count"] = HealthRecord.objects.filter(user=user).count()
    return context
