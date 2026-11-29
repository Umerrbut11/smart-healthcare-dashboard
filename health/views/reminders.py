from datetime import datetime

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from health.forms import ReminderSettingsForm


@require_http_methods(["GET", "POST"])
def reminders_view(request):
    defaults = {
        "reminder_time": datetime.strptime(
            request.session.get("reminder_time", "09:00"), "%H:%M"
        ).time(),
        "enabled": request.session.get("reminder_enabled", False),
        "sound_enabled": request.session.get("reminder_sound", True),
    }

    if request.method == "POST":
        form = ReminderSettingsForm(request.POST)
        if form.is_valid():
            request.session["reminder_time"] = form.cleaned_data[
                "reminder_time"
            ].strftime("%H:%M")
            request.session["reminder_enabled"] = form.cleaned_data["enabled"]
            request.session["reminder_sound"] = form.cleaned_data["sound_enabled"]
            messages.success(request, "Reminder settings saved.")
            return redirect("health:reminders")
    else:
        form = ReminderSettingsForm(initial=defaults)

    context = {
        "page_title": "Daily Reminders",
        "active_nav": "reminders",
        "form": form,
        "reminder_time": request.session.get("reminder_time", "09:00"),
        "reminder_enabled": request.session.get("reminder_enabled", False),
        "reminder_sound": request.session.get("reminder_sound", True),
        "reminder_config": {
            "enabled": bool(request.session.get("reminder_enabled", False)),
            "time": request.session.get("reminder_time", "09:00"),
            "notify": bool(request.session.get("reminder_sound", True)),
        },
    }
    return render(request, "health/reminders.html", context)
