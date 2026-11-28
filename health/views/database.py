from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from health.models import HealthRecord
from health.views.mixins import get_health_context


def database_view(request):
    records = HealthRecord.objects.all()
    context = get_health_context()
    context.update(
        {
            "page_title": "Database Records",
            "active_nav": "database",
            "records": records,
        }
    )
    return render(request, "health/database.html", context)


@require_http_methods(["POST"])
def delete_record_view(request, record_id):
    record = get_object_or_404(HealthRecord, pk=record_id)
    record.delete()
    messages.success(request, f"Record for {record.date} deleted.")
    return redirect("health:database")
