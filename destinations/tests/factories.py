from destinations.models import Destination, Review, SavedDestination

_counter = {"n": 0}


def make_destination(**overrides):
    _counter["n"] += 1
    n = _counter["n"]
    data = {
        "name": f"Place {n}",
        "category": Destination.Category.WATERFALL,
        "country": "Iceland",
        "region": "South Region",
        "description": "A remarkable place worth the detour.",
        "latitude": "63.532111",
        "longitude": "-19.511139",
        "image_url": f"https://upload.wikimedia.org/example/{n}.jpg",
        "image_credit": "Photo: Example · CC BY-SA 4.0 · via Wikimedia Commons",
        "is_published": True,
    }
    data.update(overrides)
    destination = Destination(**data)
    destination.full_clean()
    destination.save()
    return destination


def save_for(user, destination):
    return SavedDestination.objects.create(user=user, destination=destination)


def make_review(user, destination, rating=5, body="Go early to beat the crowds."):
    review = Review(user=user, destination=destination, rating=rating, body=body)
    review.full_clean()
    review.save()
    return review
