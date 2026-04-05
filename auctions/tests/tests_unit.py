import pytest
from django.contrib.auth.models import User
from django.utils import timezone
from auctions.models import Auction, Bid, Comment, Profile
from unittest.mock import patch

# --------------------------
# Фикстуры для тестов
# --------------------------
@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", password="12345")

@pytest.fixture
def profile(user):
    profile, _ = Profile.objects.get_or_create(user=user, defaults={'balance': 1000})
    return profile

@pytest.fixture
def auction(user):
    return Auction.objects.create(
        title="Тестовый аукцион",
        description="Описание лота",
        start_price=50,
        current_price=100,
        owner=user,
        end_time=timezone.now() + timezone.timedelta(days=1)
    )

# --------------------------
# Тесты возвращаемого значения
# --------------------------
def test_auction_current_price(auction):
    assert auction.current_price == 100


# --------------------------
# Тесты коллекций
# --------------------------
def test_get_bids_returns_list(auction, user):
    Bid.objects.create(user=user, auction=auction, amount=150)
    bids = list(auction.bids.all())
    assert len(bids) == 1
    assert bids[0].amount == 150

# --------------------------
# Тесты void-методов
# --------------------------
def test_add_comment_creates_comment(auction, user):
    initial_count = auction.comments.count()
    Comment.objects.create(user=user, auction=auction, text="Тестовый комментарий")
    assert auction.comments.count() == initial_count + 1