from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .forms import BookListingForm, BorrowRequestForm, ProfileUpdateForm, SignUpForm
from .models import BookListing, UserProfile


class CustomLoginView(LoginView):
    template_name = "catalog/login.html"


class CustomLogoutView(LogoutView):
    next_page = "book_list"


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("book_list")
    if request.method == "POST":
        form = SignUpForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("book_list")
    else:
        form = SignUpForm()
    return render(request, "catalog/signup.html", {"form": form})


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileUpdateForm(instance=profile)
    user_books = BookListing.objects.filter(owner=request.user)
    return render(request, "catalog/profile.html", {"profile": profile, "form": form, "user_books": user_books})


def book_list_view(request):
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    queryset = BookListing.objects.select_related("owner", "owner__profile")

    if query:
        queryset = queryset.filter(
            Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query)
        )
    if status_filter in dict(BookListing.AvailabilityStatus.choices):
        queryset = queryset.filter(status=status_filter)

    paginator = Paginator(queryset, 5)
    page_number = request.GET.get("page", 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "catalog/book_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status_filter": status_filter,
        },
    )


def book_detail_view(request, pk):
    book = get_object_or_404(BookListing.objects.select_related("owner", "owner__profile"), pk=pk)
    borrow_form = BorrowRequestForm()
    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Please log in to submit a borrow or swap request.")
            return redirect("login")
        borrow_form = BorrowRequestForm(request.POST)
        if borrow_form.is_valid():
            req = borrow_form.save(commit=False)
            req.book = book
            req.requester = request.user
            req.save()
            messages.success(request, "Borrow/swap request submitted.")
            return redirect("book_detail", pk=book.pk)

    requests_qs = book.requests.select_related("requester") if request.user == book.owner else None
    return render(
        request,
        "catalog/book_detail.html",
        {
            "book": book,
            "borrow_form": borrow_form,
            "requests_qs": requests_qs,
        },
    )


@login_required
def book_create_view(request):
    if request.method == "POST":
        form = BookListingForm(request.POST)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            messages.success(request, "Book listing created.")
            return redirect("book_detail", pk=book.pk)
    else:
        form = BookListingForm()
    return render(request, "catalog/book_form.html", {"form": form, "action": "Create"})


@login_required
def book_update_view(request, pk):
    book = get_object_or_404(BookListing, pk=pk)
    if book.owner != request.user:
        return HttpResponseForbidden("You are not allowed to edit this listing.")
    if request.method == "POST":
        form = BookListingForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, "Book listing updated.")
            return redirect("book_detail", pk=book.pk)
    else:
        form = BookListingForm(instance=book)
    return render(request, "catalog/book_form.html", {"form": form, "action": "Update", "book": book})


@login_required
def book_delete_view(request, pk):
    book = get_object_or_404(BookListing, pk=pk)
    if book.owner != request.user:
        return HttpResponseForbidden("You are not allowed to delete this listing.")
    if request.method == "POST":
        book.delete()
        messages.success(request, "Book listing deleted.")
        return redirect("book_list")
    return render(request, "catalog/book_confirm_delete.html", {"book": book})