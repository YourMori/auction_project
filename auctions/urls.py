from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.auction_list, name='auction_list'),
    path('auction/<int:pk>/', views.auction_detail, name='auction_detail'),
    path('create/', views.create_auction, name='create_auction'),
    path('profile/<str:username>/', views.profile, name='profile'),
    path('deposit/', views.stripe_deposit, name='deposit'),
    path('deposit/success/', views.deposit_success, name='deposit_success'),

    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='auctions/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='auction_list'), name='logout'),
]