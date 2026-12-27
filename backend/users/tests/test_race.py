from functools import partial

from django.test import override_settings

from config.tests.race import RaceTestCase
from users.models import CustomUser
from users.services import sync_user


@override_settings(REFERRAL_BONUS=10)
class InviteRaceTest(RaceTestCase):
    def setUp(self):
        self.inviter = CustomUser.objects.create_user(1)
        self.link = f"ref_{self.inviter.referral_code}"

    def open_app(self, *telegram_ids):
        users = self.run_together(
            *(partial(sync_user, pk, "ann", start_param=self.link) for pk in telegram_ids)
        )
        self.assertEqual([getattr(user, "pk", user) for user in users], list(telegram_ids))
        self.inviter.refresh_from_db()
        return self.inviter.balance

    def test_parallel_first_requests_create_one_user(self):
        self.assertEqual(self.open_app(*[5] * 8), 10)

    def test_friends_who_come_together_all_count(self):
        self.assertEqual(self.open_app(*range(10, 18)), 80)
