from typing import TypedDict


class User_Details(TypedDict):
    points: int
    username: str
    real_name: str
    last_login: float

Ordered_Users = list[User_Details]
"""a list of position, (username, details)"""
