from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Profile(models.Model):
  user = models.OneToOneField(User, on_delete=models.CASCADE)
  balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

  def __str__(self):
    return f"{self.user.username} — {self.balance}₽"


class Auction(models.Model):
  title = models.CharField(max_length = 255)
  description = models.TextField()
  image = models.ImageField(upload_to='auctions/', null=True, blank=True)

  start_price = models.DecimalField(max_digits = 10, decimal_places = 2)
  current_price = models.DecimalField(max_digits = 10, decimal_places = 2)

  owner = models.ForeignKey(User, on_delete = models.CASCADE, related_name = 'auctions')

  start_time = models.DateTimeField(auto_now_add = True)
  end_time = models.DateTimeField()

  winner_processed = models.BooleanField(default=False)

  @property
  def is_active(self):
    return self.end_time > timezone.now()

  def __str__(self):
    return self.title


class Bid(models.Model):
  user = models.ForeignKey(User, on_delete = models.CASCADE)
  auction = models.ForeignKey(Auction, on_delete = models.CASCADE, related_name = 'bids')

  amount = models.DecimalField(max_digits = 10, decimal_places = 2)
  created_at = models.DateTimeField(auto_now_add = True)

  def __str__(self):
    return f'{self.user} - {self.amount}'


class Comment(models.Model):
  auction = models.ForeignKey('Auction', on_delete=models.CASCADE, related_name='comments')
  user = models.ForeignKey(User, on_delete=models.CASCADE)
  text = models.TextField()
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return f"{self.user.username}: {self.text[:20]}"