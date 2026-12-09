import re
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_AVATAR_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_avatar_file(file_obj):
    ext = "." + file_obj.name.rsplit(".", 1)[-1].lower() if "." in file_obj.name else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Only JPG, JPEG, PNG, and WEBP images are allowed.")
    if file_obj.size > MAX_AVATAR_SIZE_BYTES:
        raise ValidationError("Profile image must be 2 MB or smaller.")


def validate_isbn(value):
    cleaned = value.replace("-", "").replace(" ", "").upper()
    if not re.fullmatch(r"(\d{9}[\dX]|\d{13})", cleaned):
        raise ValidationError("Enter a valid 10-digit or 13-digit ISBN.")


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/", validators=[validate_avatar_file], blank=True, null=True)
    room_or_block = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return f"{self.user.username} Profile"


class BookListing(models.Model):
    class AvailabilityStatus(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved / Borrowed"

    class ExchangeMode(models.TextChoices):
        LEND = "LEND", "Lend"
        SWAP = "SWAP", "Swap"
        BOTH = "BOTH", "Lend or Swap"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_listings")
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    isbn = models.CharField(max_length=20, validators=[validate_isbn])
    edition = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(100)])
    copies_available = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(50)])
    exchange_mode = models.CharField(max_length=10, choices=ExchangeMode.choices, default=ExchangeMode.LEND)
    status = models.CharField(max_length=15, choices=AvailabilityStatus.choices, default=AvailabilityStatus.AVAILABLE)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.author})"


class BorrowRequest(models.Model):
    book = models.ForeignKey(BookListing, on_delete=models.CASCADE, related_name="requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="borrow_requests")
    requested_copies = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(10)])
    message = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.book_id and self.requested_copies and self.requested_copies > self.book.copies_available:
            raise ValidationError({"requested_copies": "Requested copies exceed available copies."})

    def __str__(self):
        return f"{self.requester.username} -> {self.book.title}"