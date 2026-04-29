from typing import TypedDict


class User_Details(TypedDict):
    points: int
    name: str
    last_login: float

Ordered_Users = list[User_Details]
"""a list of position, (name, details)"""