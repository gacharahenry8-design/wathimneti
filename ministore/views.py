from django.contrib.auth import login, authenticate, logout, get_user_model
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from .models import Item, Product

User = get_user_model()

@login_required(login_url='login')
def home(request):
    items = Item.objects.all()
    return render(request, 'home.html', {'items': items})

def signup(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password1 = request.POST['password']
        password2 = request.POST['confirm-password']
        if password1 != password2:
            messages.error(request, 'Passwords do not match')
            return redirect('signup')
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken')
            return redirect('signup')
        user = User.objects.create_user(username=username, email=email, password=password1)
        user.save()
        login(request, user)
        messages.success(request, 'Account created!')
        return redirect('home')
    return render(request, 'signup.html')
def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")   # redirect to homepage
    else:
        form = RegisterForm()

    return render(request, "register.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("home")   # redirect after login
        else:
            return render(request, "login.html", {"error": "Invalid credentials"})

    return render(request, "login.html")

def logout_view(request):
    logout(request)
    return redirect('login')

@staff_member_required(login_url='login')
def admin_dashboard(request):
    if request.method == 'POST':
        title = request.POST['title']
        description = request.POST['description']
        category = request.POST['category']
        price = request.POST['price']
        image = request.FILES.get('image')
        Item.objects.create(
            title=title,
            description=description,
            category=category,
            price=price,
            image=image
        )
        messages.success(request, 'Product uploaded successfully!')
        return redirect('admin_dashboard')
    items = Item.objects.all().order_by('-date')
    return render(request, 'admin_dashboard.html', {'items': items})

@staff_member_required(login_url='login')
def edit_item(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    if request.method == 'POST':
        item.title = request.POST['title']
        item.description = request.POST['description']
        item.category = request.POST['category']
        item.price = request.POST['price']
        if request.FILES.get('image'):
            item.image = request.FILES['image']
        item.save()
        messages.success(request, 'Product updated!')
    return redirect('admin_dashboard')

@staff_member_required(login_url='login')
def delete_item(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    item.delete()
    messages.success(request, 'Product deleted!')
    return redirect('admin_dashboard')