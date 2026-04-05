from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Case, When, Value, BooleanField
from django.contrib.auth.models import User
from .models import Auction, Bid, Profile
import stripe
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from decimal import Decimal
from .forms import AuctionForm, CommentForm
from .forms import DepositForm

stripe.api_key = settings.STRIPE_SECRET_KEY


@login_required
def stripe_deposit(request):
  profile, _ = Profile.objects.get_or_create(user=request.user)

  if request.method == "POST":
    amount = int(float(request.POST.get("amount", 0)) * 100)
    if amount > 0:
      request.session['last_deposit_amount'] = amount / 100  # рубли
      session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=[{
          'price_data': {
            'currency': 'rub',
            'product_data': {
                'name': f'Пополнение баланса для {request.user.username}',
            },
            'unit_amount': amount,
          },
          'quantity': 1,
        }],
        mode='payment',
        success_url=request.build_absolute_uri('/deposit/success/'),
        cancel_url=request.build_absolute_uri('/deposit/'),
    )
    return redirect(session.url, code=303)

  return render(request, "auctions/deposit.html", {
    "profile": profile,
    "stripe_public_key": settings.STRIPE_PUBLISHABLE_KEY
  })

@login_required
def deposit_success(request):
  profile, _ = Profile.objects.get_or_create(user=request.user)

  last_amount = request.session.get('last_deposit_amount', 0)
  if last_amount > 0:
    profile.balance += Decimal(str(last_amount))
    profile.save()
    request.session['last_deposit_amount'] = 0 

  return render(request, "auctions/deposit_success.html", {"profile": profile})


@login_required
def deposit(request):
  if request.method == "POST":
    form = DepositForm(request.POST)
    if form.is_valid():
      amount = form.cleaned_data['amount']
      profile = request.user.profile
      profile.balance += amount
      profile.save()
      return redirect('profile', username=request.user.username)
  else:
    form = DepositForm()
  return render(request, 'auctions/deposit.html', {'form': form})


def register(request):
  if request.method == 'POST':
    form = UserCreationForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, 'Аккаунт создан! Теперь можно войти.')
        return redirect('login')
  else:
    form = UserCreationForm()
  return render(request, 'auctions/register.html', {'form': form})

def auction_list(request):
  auctions = Auction.objects.all()

  # --- Фильтр по активности ---
  filter_status = request.GET.get('status')  # 'active', 'ended', or None
  now = timezone.now()

  if filter_status == 'active':
    auctions = auctions.filter(end_time__gt=now)
  elif filter_status == 'ended':
    auctions = auctions.filter(end_time__lte=now)

  # --- Поиск по названию и описанию ---
  query = request.GET.get('q')
  if query:
    auctions = auctions.filter(
      Q(title__icontains=query) | Q(description__icontains=query)
    )

  # --- Сортировка: активные сверху, затем по дате окончания ---
  auctions = auctions.annotate(
    active_order=Case(
      When(end_time__gt=now, then=Value(True)),
      default=Value(False),
      output_field=BooleanField()
    )
  ).order_by('-active_order', 'end_time')

  context = {
    'auctions': auctions,
    'filter_status': filter_status,
    'query': query,
  }
  return render(request, 'auctions/auction_list.html', context)

from decimal import Decimal

def auction_detail(request, pk):
  auction = get_object_or_404(Auction, pk=pk)

  # --- Автоматическое завершение аукциона ---
  if not auction.is_active and not auction.winner_processed:
    highest_bid = auction.bids.order_by('-amount').first()

    if highest_bid:
      winner = highest_bid.user
      profile, _ = Profile.objects.get_or_create(user=winner)

      if profile.balance >= highest_bid.amount:
        profile.balance -= highest_bid.amount
        profile.save()

    auction.winner_processed = True
    auction.save()

  bids = auction.bids.all().order_by('-amount')
  comments = auction.comments.all().order_by('-created_at')
  now = timezone.now()

  if request.user.is_authenticated:
    profile, _ = Profile.objects.get_or_create(user=request.user)
  else:
    profile = None

  # --- Обработка ставки ---
  if request.method == 'POST' and 'bid_amount' in request.POST:
    if not request.user.is_authenticated:
      messages.error(request, 'Сначала войдите в аккаунт!')
      return redirect('auction_detail', pk=pk)

    if not auction.is_active:
      messages.error(request, 'Аукцион уже завершён!')
      return redirect('auction_detail', pk=pk)

    try:
      bid_amount = Decimal(request.POST.get('bid_amount', '0'))
    except:
      messages.error(request, 'Введите корректную сумму ставки!')
      return redirect('auction_detail', pk=pk)

    if bid_amount <= auction.current_price:
      messages.error(request, f'Ставка должна быть больше текущей цены ({auction.current_price})!')
    elif request.user.profile.balance < bid_amount:
      messages.error(request, 'Недостаточно средств на балансе для этой ставки!')
    else:
      Bid.objects.create(user=request.user, auction=auction, amount=bid_amount)
      auction.current_price = bid_amount
      auction.save()
      messages.success(request, 'Ставка принята!')

    return redirect('auction_detail', pk=pk)

  # --- Обработка комментария ---
  comment_form = CommentForm()
  if request.method == 'POST' and 'text' in request.POST:
    if not request.user.is_authenticated:
      messages.error(request, 'Сначала войдите в аккаунт!')
      return redirect('auction_detail', pk=pk)

    comment_form = CommentForm(request.POST)
    if comment_form.is_valid():
      comment = comment_form.save(commit=False)
      comment.user = request.user
      comment.auction = auction
      comment.save()
      messages.success(request, 'Комментарий добавлен!')

    return redirect('auction_detail', pk=pk)

  return render(request, 'auctions/auction_detail.html', {
    'auction': auction,
    'bids': bids,
    'comments': comments,
    'comment_form': comment_form,
    'profile': profile,
    'now': now,
  })


@login_required
def create_auction(request):
  if request.method == 'POST':
    form = AuctionForm(request.POST, request.FILES)
    if form.is_valid():
      auction = form.save(commit=False)
      auction.owner = request.user
      auction.current_price = auction.start_price
      auction.save()
      messages.success(request, "Аукцион создан успешно!")
      return redirect('auction_detail', pk=auction.pk)
  else:
    form = AuctionForm()
  return render(request, 'auctions/create_auction.html', {'form': form})


@login_required
def profile(request, username):
  user_profile = get_object_or_404(User, username=username)

  # Аукционы, созданные пользователем
  created_auctions = Auction.objects.filter(owner=user_profile).order_by('-end_time')

  # Аукционы, в которых пользователь участвовал через ставки
  participated_auctions = Auction.objects.filter(bids__user=user_profile).distinct().order_by('-end_time')

  return render(request, 'auctions/profile.html', {
    'user_profile': user_profile,
    'created_auctions': created_auctions,
    'participated_auctions': participated_auctions,
  })


@login_required
def finalize_auction(request, pk):
  auction = get_object_or_404(Auction, pk=pk)

  if auction.end_time > timezone.now():
    messages.error(request, "Аукцион ещё не завершился!")
    return redirect('auction_detail', pk=pk)

  highest_bid = auction.bids.order_by('-amount').first()

  if not highest_bid:
    messages.info(request, "Ставок не было. Аукцион завершён без победителя.")
    return redirect('auction_detail', pk=pk)

  winner = highest_bid.user
  profile, _ = Profile.objects.get_or_create(user=winner)

  if profile.balance < highest_bid.amount:
    messages.error(request, "Недостаточно средств у победителя! Аукцион отменён.")
    return redirect('auction_detail', pk=pk)

  profile.balance -= highest_bid.amount
  profile.save()

  messages.success(request, f"Аукцион завершён! Победитель: {winner.username}, ставка: {highest_bid.amount}₽")
  return redirect('auction_detail', pk=pk)


def process_payment(user, amount):
    charge = stripe.Charge.create(
        amount=amount,
        currency="usd",
        customer=user.stripe_customer_id
    )
    return charge["status"] == "succeeded"