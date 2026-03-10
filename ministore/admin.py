from django.contrib import admin

# Register your models here.

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Item, Product, Payment

admin.site.register(CustomUser, UserAdmin)
admin.site.register(Item)
admin.site.register(Product)
admin.site.register(Payment)
