from pydantic import BaseModel
from typing import Optional, List


class TripRequirement(BaseModel):
    summary: Optional[str] = None
    from_location: Optional[str] = None
    destination: Optional[str] = None
    travel_date: Optional[str] = None
    duration: Optional[int] = None
    number_of_travelers: Optional[int] = None
    budget: Optional[float] = None
    transport_preference: Optional[str] = None
    hotel_preference: Optional[str] = None
    trip_type: Optional[str] = None
    constraints: List[str] = []
    missing_information: List[str] = []