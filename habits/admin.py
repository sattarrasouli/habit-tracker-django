from django.contrib import admin

from .models import CheckIn, Habit


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "cadence", "target_per_period", "is_archived"]
    list_filter = ["cadence", "is_archived"]
    search_fields = ["name"]


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ["habit", "done_at", "value"]
    date_hierarchy = "done_at"
