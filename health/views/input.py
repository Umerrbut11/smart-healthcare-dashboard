import logging

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from health.forms import HealthEntryForm, ImportDataForm
from health.services.importer import ImportProblem, import_file

logger = logging.getLogger(__name__)


@require_http_methods(["GET", "POST"])
def input_view(request):
    entry_form = HealthEntryForm(user=request.user)
    import_form = ImportDataForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "submit_entry":
            entry_form = HealthEntryForm(request.POST, user=request.user)
            if entry_form.is_valid():
                record = entry_form.save()
                messages.success(request, f"Saved your data for {record.date:%d %b %Y}.")
                return redirect("health:input")
            messages.error(request, "Please correct the highlighted fields.")
        elif action == "import_file":
            import_form = ImportDataForm(request.POST, request.FILES)
            if import_form.is_valid():
                try:
                    count = import_file(request.user, import_form.cleaned_data["file"])
                except ImportProblem as problem:
                    messages.error(request, f"Import failed: {problem}")
                except Exception:
                    logger.exception("Unexpected import error for user %s", request.user.pk)
                    messages.error(request, "Import failed because of an unexpected problem with the file.")
                else:
                    messages.success(request, f"Imported {count} records successfully.")
                    return redirect("health:input")

    return render(request, "health/input.html", {
        "entry_form": entry_form, "import_form": import_form,
        "page_title": "Log Health Data", "active_nav": "input",
    })
