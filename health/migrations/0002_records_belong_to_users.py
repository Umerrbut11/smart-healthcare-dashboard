"""
Records now belong to a user.

Existing records (from the single-user version) are given to the first superuser.
If there is no superuser yet, they are given to a new account called "owner" with an
unusable password; set one with:  python manage.py changepassword owner
"""

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations, models


def give_old_records_an_owner(apps, schema_editor):
    HealthRecord = apps.get_model("health", "HealthRecord")
    if not HealthRecord.objects.filter(user__isnull=True).exists():
        return
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    owner = User.objects.filter(is_superuser=True).order_by("id").first()
    if owner is None:
        owner, _ = User.objects.get_or_create(username="owner", defaults={"password": make_password(None)})
    HealthRecord.objects.filter(user__isnull=True).update(user=owner)


def rng(low, high):
    return [django.core.validators.MinValueValidator(low), django.core.validators.MaxValueValidator(high)]


class Migration(migrations.Migration):
    dependencies = [
        ("health", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(model_name="healthrecord", name="date", field=models.DateField()),
        migrations.AddField(
            model_name="healthrecord",
            name="user",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name="health_records", to=settings.AUTH_USER_MODEL),
        ),
        migrations.RunPython(give_old_records_an_owner, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="healthrecord",
            name="user",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                    related_name="health_records", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name="healthrecord",
            constraint=models.UniqueConstraint(fields=("user", "date"), name="one_record_per_user_per_day"),
        ),
        migrations.AlterField(model_name="healthrecord", name="food",
                              field=models.FloatField(help_text="Daily food calories (kcal)", validators=rng(0, 10000))),
        migrations.AlterField(model_name="healthrecord", name="exercise",
                              field=models.FloatField(help_text="Exercise minutes", validators=rng(0, 1440))),
        migrations.AlterField(model_name="healthrecord", name="water",
                              field=models.FloatField(help_text="Water intake in ml", validators=rng(0, 15000))),
        migrations.AlterField(model_name="healthrecord", name="sleep",
                              field=models.FloatField(help_text="Sleep hours", validators=rng(0, 24))),
        migrations.AlterField(model_name="healthrecord", name="weight",
                              field=models.FloatField(help_text="Weight in kg", validators=rng(2, 500))),
        migrations.AlterField(model_name="healthrecord", name="height",
                              field=models.FloatField(help_text="Height in cm", validators=rng(30, 272))),
    ]
