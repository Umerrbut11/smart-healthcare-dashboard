def theme_settings(request):
    from health.models import HealthRecord

    return {
        "dark_mode": request.session.get("dark_mode", False),
        "record_count": HealthRecord.objects.count(),
    }
