from django.contrib.auth import get_user_model

PASSWORD = "Trail-mix-2026!"


def make_user(username="alice", staff=False, **extra):
    return get_user_model().objects.create_user(
        username=username, password=PASSWORD, is_staff=staff, **extra
    )
