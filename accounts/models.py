from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom user model (D3). No extra fields yet; set before the first migration."""
