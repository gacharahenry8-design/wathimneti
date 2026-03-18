from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages

from .models import Item, Product, Payment
from django_daraja.mpesa.core import MpesaClient
from django.conf import settings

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
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        messages.success(request, 'Account created!')
        return redirect('home')

    return render(request, 'signup.html')

def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("home")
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

@login_required(login_url='login')
def payment(request, id):
    item = get_object_or_404(Item, pk=id)
    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        amount = item.price

        if not phone:
            messages.error(request, 'Phone number is required.')
            return render(request, 'payment.html', {'item': item})

        payment_record = Payment.objects.create(
            user=request.user,
            item=item,
            phone=phone,
            amount=amount
        )

        cl = MpesaClient()
        response = cl.stk_push(
            phone_number=phone,
            amount=int(amount),
            account_reference='Wathimneti Purchase',
            transaction_desc=f'Payment for {item.title}',
            callback_url='https://yourdomain.com/mpesa/callback/'
        )

        payment_record.checkout_request_id = response.checkout_request_id or ''
        payment_record.save()

        messages.success(request, f'Payment request sent to {phone}')
        return redirect('home')

    return render(request, 'payment.html', {'item': item})

@login_required(login_url='login')
def view_account(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        name = request.POST.get('name', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        user = request.user

        if User.objects.filter(username=username).exclude(pk=user.pk).exists():
            messages.error(request, 'Username already taken.')
            return redirect('view_account')

        if User.objects.filter(email=email).exclude(pk=user.pk).exists():
            messages.error(request, 'Email already in use.')
            return redirect('view_account')

        user.username = username
        user.email = email
        user.name = name

        if new_password:
            if new_password != confirm_password:
                messages.error(request, 'Passwords do not match.')
                return redirect('view_account')
            user.set_password(new_password)
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')

        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('view_account')

    return render(request, 'view_account.html')

@login_required(login_url='login')
def delete_account(request):
    if request.method == 'POST':
        request.user.delete()
        messages.success(request, 'Account deleted.')
        return redirect('signup')
    return redirect('view_account')

@login_required(login_url='login')
def purchase_history(request):
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'purchase_history.html', {'payments': payments})

@login_required(login_url='login')
def home(request):
    query = request.GET.get('q', '')
    if query:
        items = Item.objects.filter(title__icontains=query) | Item.objects.filter(category__icontains=query) | Item.objects.filter(description__icontains=query)
    else:
        items = Item.objects.all()
    return render(request, 'home.html', {'items': items, 'query': query})

@login_required(login_url='login')
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return render(request, 'cart.html', {'cart': cart})

@login_required(login_url='login')
def add_to_cart(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, item=item)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, f'"{item.title}" added to cart!')
    return redirect('home')

@login_required(login_url='login')
def remove_from_cart(request, item_id):
    cart = get_object_or_404(Cart, user=request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, item_id=item_id)
    cart_item.delete()
    messages.success(request, 'Item removed from cart.')
    return redirect('cart_view')

@login_required(login_url='login')
def update_cart(request, item_id):
    cart = get_object_or_404(Cart, user=request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, item_id=item_id)
    quantity = int(request.POST.get('quantity', 1))
    if quantity < 1:
        cart_item.delete()
    else:
        cart_item.quantity = quantity
        cart_item.save()
    return redirect('cart_view')
@login_required(login_url='login')
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user)
    cart_items = cart.cartitem_set.all()

    if not cart_items:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart_view')

    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()

        if not phone:
            messages.error(request, 'Phone number is required.')
            return render(request, 'checkout.html', {'cart': cart, 'cart_items': cart_items})

        cl = MpesaClient()

        for cart_item in cart_items:
            payment_record = Payment.objects.create(
                user=request.user,
                item=cart_item.item,
                phone=phone,
                amount=cart_item.subtotal()
            )
            response = cl.stk_push(
                phone_number=phone,
                amount=int(cart_item.subtotal()),
                account_reference='Wathimneti Purchase',
                transaction_desc=f'Payment for {cart_item.item.title}',
                callback_url='https://yourdomain.com/mpesa/callback/'
            )
            payment_record.checkout_request_id = response.checkout_request_id or ''
            payment_record.save()

        # Clear cart after checkout
        cart_items.delete()

        messages.success(request, 'Payment requests sent! Check your phone.')
        return redirect('purchase_history')

    return render(request, 'checkout.html', {'cart': cart, 'cart_items': cart_items})