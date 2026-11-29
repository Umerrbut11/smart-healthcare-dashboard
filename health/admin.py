from django.contrib import admin

from health.models import HealthRecord

admin.site.site_header = "Smart Health admin"


@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "food", "exercise", "water", "sleep", "weight", "height", "bmi")
    list_filter = ("date", "user")
    search_fields = ("user__username",)
    ordering = ("-date",)
