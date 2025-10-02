import factory
from factory.fuzzy import FuzzyInteger
from src.models import Score

class ScoreFactory(factory.Factory):
    class Meta:
        model = Score

    id = None  # SQLAlchemy will assign
    player = factory.Faker("user_name")
    score = FuzzyInteger(0, 50000)
    level = FuzzyInteger(1, 9)
