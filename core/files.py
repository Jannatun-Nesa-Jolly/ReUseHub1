"""Keep the media folder tidy: remove an image file when it is replaced or its row is deleted."""
from django.db import transaction
from django.db.models.signals import post_delete, pre_save


def _delete_after_commit(fieldfile):
    storage, name = fieldfile.storage, fieldfile.name
    if name:
        transaction.on_commit(lambda: storage.delete(name))


def connect_image_cleanup(model, field_name):
    def remove_replaced_file(sender, instance, **kwargs):
        if not instance.pk:
            return
        try:
            old = sender.objects.only(field_name).get(pk=instance.pk)
        except sender.DoesNotExist:
            return
        old_file = getattr(old, field_name)
        new_file = getattr(instance, field_name)
        if old_file and old_file.name != (new_file.name if new_file else None):
            _delete_after_commit(old_file)

    def remove_file_with_row(sender, instance, **kwargs):
        _delete_after_commit(getattr(instance, field_name))

    label = f"{model._meta.label}.{field_name}"
    pre_save.connect(remove_replaced_file, sender=model, weak=False, dispatch_uid=f"img-replace-{label}")
    post_delete.connect(remove_file_with_row, sender=model, weak=False, dispatch_uid=f"img-delete-{label}")
