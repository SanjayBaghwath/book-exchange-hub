from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import (
    ALLOWED_IMAGE_EXTENSIONS,
    MAX_AVATAR_SIZE_BYTES,
    BookListing,
    BorrowRequest,
    UserProfile,
)


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    room_or_block = forms.CharField(max_length=80, required=False)
    avatar = forms.ImageField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            ext = "." + avatar.name.rsplit(".", 1)[-1].lower() if "." in avatar.name else ""
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise forms.ValidationError("Avatar must be JPG, JPEG, PNG, or WEBP.")
            if avatar.size > MAX_AVATAR_SIZE_BYTES:
                raise forms.ValidationError("Avatar size must not exceed 2 MB.")
        return avatar

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.room_or_block = self.cleaned_data.get("room_or_block", "")
            if self.cleaned_data.get("avatar"):
                profile.avatar = self.cleaned_data["avatar"]
            profile.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ("room_or_block", "avatar")

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar and hasattr(avatar, "size"):
            ext = "." + avatar.name.rsplit(".", 1)[-1].lower() if "." in avatar.name else ""
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise forms.ValidationError("Avatar must be JPG, JPEG, PNG, or WEBP.")
            if avatar.size > MAX_AVATAR_SIZE_BYTES:
                raise forms.ValidationError("Avatar size must not exceed 2 MB.")
        return avatar


class BookListingForm(forms.ModelForm):
    class Meta:
        model = BookListing
        fields = (
            "title",
            "author",
            "isbn",
            "edition",
            "copies_available",
            "exchange_mode",
            "status",
            "notes",
        )
        widgets = {
            "title": forms.TextInput(attrs={"required": True, "placeholder": "e.g., Operating System Concepts"}),
            "author": forms.TextInput(attrs={"required": True, "placeholder": "e.g., Silberschatz, Galvin"}),
            "isbn": forms.TextInput(attrs={"required": True, "placeholder": "e.g., 978-1118063330"}),
            "edition": forms.NumberInput(attrs={"min": 1, "max": 100, "required": True}),
            "copies_available": forms.NumberInput(attrs={"min": 1, "max": 50, "required": True}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Book title cannot be empty.")
        return title

    def clean_author(self):
        author = self.cleaned_data["author"].strip()
        if not author:
            raise forms.ValidationError("Author name cannot be empty.")
        return author

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        copies = cleaned.get("copies_available")
        if status == BookListing.AvailabilityStatus.AVAILABLE and copies is not None and copies < 1:
            self.add_error("copies_available", "Available books must have at least 1 copy.")
        if status == BookListing.AvailabilityStatus.RESERVED and copies is not None and copies < 0:
            self.add_error("copies_available", "Copies cannot be negative.")
        return cleaned


class BorrowRequestForm(forms.ModelForm):
    class Meta:
        model = BorrowRequest
        fields = ("requested_copies", "message")
        widgets = {
            "requested_copies": forms.NumberInput(attrs={"min": 1, "max": 10, "required": True}),
            "message": forms.TextInput(attrs={"required": True, "placeholder": "Preferred pickup time or swap book title"}),
        }