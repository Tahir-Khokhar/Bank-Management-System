from django.contrib import admin

from .models import CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "account_number", "balance", "phone", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name", "account_number")
    ordering = ("-created_at",)

