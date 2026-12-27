from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from users.models import CustomUser


class AdminTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = CustomUser.objects.create_superuser(1, "correct horse")
        cls.user = CustomUser.objects.create_user(2, username="ann")

    def setUp(self):
        self.client.force_login(self.boss)


class PagesTest(AdminTestCase):
    def test_every_page_opens(self):
        product = Product.objects.create(slug="crown", kind="item", price_stars=5)
        entry, _ = post_entry(2, 10, Entry.Kind.ADJUSTMENT, "test")
        order = Order.objects.create(user=self.user, product=product, method="stars", price=5)

        pages = [reverse("admin:index"), reverse("admin:shop_product_add")]
        for item in (self.user, product, order, entry):
            name = f"admin:{item._meta.app_label}_{item._meta.model_name}"
            pages += [reverse(f"{name}_changelist"), reverse(f"{name}_change", args=[item.pk])]
        for page in pages:
            with self.subTest(page):
                self.assertEqual(self.client.get(page).status_code, 200)


class UserPageTest(AdminTestCase):
    def save(self, pk, **fields):
        page = reverse("admin:users_customuser_change", args=[pk])
        return self.client.post(page, {"first_name": "New", "is_active": "on"} | fields)

    def test_staff_cannot_make_themselves_a_superuser(self):
        staff = CustomUser.objects.create_user(3, is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="change_customuser"))
        self.client.force_login(staff)

        self.save(3, telegram_id=3, is_superuser="on", is_staff="on")
        staff.refresh_from_db()
        self.assertEqual((staff.first_name, staff.is_superuser), ("New", False))

    def test_a_superuser_can_appoint_staff(self):
        self.save(2, telegram_id=2, is_staff="on")
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_staff)

    def test_the_telegram_id_never_changes(self):
        self.assertEqual(self.save(2, telegram_id=99).status_code, 302)
        self.assertEqual(set(CustomUser.objects.values_list("pk", flat=True)), {1, 2})

    def test_users_are_not_added_by_hand(self):
        self.assertEqual(self.client.get(reverse("admin:users_customuser_add")).status_code, 403)


class LoginTest(TestCase):
    def setUp(self):
        cache.clear()
        CustomUser.objects.create_superuser(1, "correct horse")

    def sign_in(self, username, password):
        data = {"username": username, "password": password}
        return self.client.post(reverse("admin:login"), data)

    def test_the_right_password_opens_the_admin(self):
        self.sign_in(1, "correct horse")
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_a_word_instead_of_the_id_is_a_form_error(self):
        self.assertContains(self.sign_in("admin", "admin"), "Enter a whole number")

    def test_guessing_closes_the_login_of_one_account(self):
        CustomUser.objects.create_superuser(2, "another horse")
        for _ in range(5):
            self.sign_in(1, "guess")
        self.assertContains(self.sign_in(1, "correct horse"), "Too many tries")
        self.assertEqual(self.sign_in(2, "another horse").status_code, 302)
