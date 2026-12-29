"""Small provider contracts; implementations can be replaced without changing the agent."""
from typing import Protocol, Any


class WeatherProvider(Protocol):
    def forecast(self, city: str, travel_date: str) -> dict[str, Any]: ...
