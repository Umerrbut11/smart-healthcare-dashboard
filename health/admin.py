from django.contrib import admin

from health.models import HealthRecord


@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "food",
        "exercise",
        "water",
        "sleep",
        "weight",
        "height",
        "bmi",
    )
    list_filter = ("date",)
    search_fields = ("date",)
    ordering = ("-date",)
