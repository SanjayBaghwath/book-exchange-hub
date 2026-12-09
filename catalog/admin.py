from django.contrib import admin
from .models import BookListing, BorrowRequest, UserProfile

admin.site.register(UserProfile)
admin.site.register(BookListing)
admin.site.register(BorrowRequest)