from django.contrib.auth.models import User
from django.test import LiveServerTestCase
from selenium import webdriver
from auctions.models import Auction
from django.utils import timezone

class AuctionUITest(LiveServerTestCase):
    def setUp(self):
        self.browser = webdriver.Chrome()
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.auction = Auction.objects.create(
            title="Тестовый лот",
            description="Описание",
            start_price=50,
            current_price=100,
            owner=self.user,
            end_time=timezone.now() + timezone.timedelta(days=1)
        )

    def tearDown(self):
        self.browser.quit()

    def test_auction_page_title(self):
        self.browser.get(f"{self.live_server_url}/auction/{self.auction.id}/")
        title = self.browser.find_element("tag name", "h1").text
        self.assertEqual(title, "Тестовый лот")