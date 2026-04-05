from django.contrib import admin
from .models import Auction, Bid

@admin.register(Auction)
class AuctionAdmin(admin.ModelAdmin):
  list_display = ('title', 'owner', 'start_price', 'current_price', 'end_time')
  search_fields = ('title', 'description', 'owner__username')
  list_filter = ('end_time',)

@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
  list_display = ('auction', 'user', 'amount', 'created_at')