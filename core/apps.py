from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"

    def ready(self):
        from django.contrib import admin

        admin.site.site_header = "ReUseHub administration"
        admin.site.site_title = "ReUseHub admin"
        admin.site.index_title = "Manage users, listings, categories, saved items and reports"
