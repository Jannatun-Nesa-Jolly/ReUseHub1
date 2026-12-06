"""Upload rules from the proposal: check image type and keep file sizes reasonable."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

validate_image_extension = FileExtensionValidator(
    allowed_extensions=settings.ALLOWED_IMAGE_EXTENSIONS,
    message="Upload a JPG, PNG or WebP image.",
)


def validate_image_size(file):
    limit_mb = settings.MAX_IMAGE_UPLOAD_MB
    try:
        size = file.size
    except (OSError, ValueError):
        # The stored file is missing on disk; nothing new to check.
        return
    if size > limit_mb * 1024 * 1024:
        raise ValidationError(
            f"This image is {size / 1024 / 1024:.1f} MB. The limit is {limit_mb} MB."
        )


IMAGE_VALIDATORS = [validate_image_extension, validate_image_size]
