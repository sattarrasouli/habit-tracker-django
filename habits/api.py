from datetime import date
from typing import Annotated

from django.db import IntegrityError, transaction
from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja import NinjaAPI, PatchDict, Schema, Status
from ninja.errors import HttpError
from ninja.security import django_auth
from pydantic import Field, StringConstraints

from .models import Cadence, CheckIn, Habit
from .streaks import compute_streaks

# Sessions of Django's own sign-in; ninja checks the CSRF token along with them.
api = NinjaAPI(title="Habit tracker", auth=django_auth)

MAX_INT = 2_147_483_647
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
Amount = Annotated[int, Field(ge=1, le=MAX_INT)]


class HabitIn(Schema):
    name: Name
    description: str = ""
    cadence: Cadence = Cadence.DAILY
    target_per_period: Amount = 1
    color: Color = "#9ece6a"


class HabitChange(HabitIn):
    is_archived: bool = False


class HabitOut(Schema):
    id: int
    name: str
    description: str
    cadence: Cadence
    target_per_period: int
    color: str
    is_archived: bool


class CheckInIn(Schema):
    value: Amount = 1
    note: str = ""


class CheckInOut(Schema):
    done_at: date
    value: int
    note: str


class StatsOut(Schema):
    current_streak: int
    longest_streak: int
    done_this_period: int
    target_per_period: int


def own_habit(request: HttpRequest, habit_id: int) -> Habit:
    """404 for other people's habits too, so that their IDs cannot be probed."""
    return get_object_or_404(Habit, id=habit_id, owner=request.user)


def save(habit: Habit) -> Habit:
    try:
        with transaction.atomic():
            habit.save()
    except IntegrityError:
        raise HttpError(409, "You already have a habit with this name.") from None
    return habit


@api.get("/habits", response=list[HabitOut])
def list_habits(request, archived: bool = False):
    return Habit.objects.filter(owner=request.user, is_archived=archived)


@api.post("/habits", response={201: HabitOut})
def create_habit(request, payload: HabitIn):
    return Status(201, save(Habit(owner=request.user, **payload.dict())))


@api.get("/habits/{int:habit_id}", response=HabitOut)
def get_habit(request, habit_id: int):
    return own_habit(request, habit_id)


@api.patch("/habits/{int:habit_id}", response=HabitOut)
def change_habit(request, habit_id: int, payload: PatchDict[HabitChange]):
    habit = own_habit(request, habit_id)
    for field, value in payload.items():
        if value is None:
            raise HttpError(422, f"{field} cannot be null.")
        setattr(habit, field, value)
    return save(habit)


@api.delete("/habits/{int:habit_id}", response={204: None})
def delete_habit(request, habit_id: int):
    own_habit(request, habit_id).delete()
    return Status(204, None)


@api.get("/habits/{int:habit_id}/checkins", response=list[CheckInOut])
def list_checkins(request, habit_id: int):
    return own_habit(request, habit_id).checkins.all()


@api.put("/habits/{int:habit_id}/checkins/{day}", response=CheckInOut)
def check_in(request, habit_id: int, day: date, payload: CheckInIn):
    """One check-in per day: a second one replaces the first."""
    habit = own_habit(request, habit_id)
    if day > timezone.localdate():
        raise HttpError(422, "A check-in cannot be in the future.")
    checkin, _ = CheckIn.objects.update_or_create(habit=habit, done_at=day, defaults=payload.dict())
    return checkin


@api.delete("/habits/{int:habit_id}/checkins/{day}", response={204: None})
def undo_check_in(request, habit_id: int, day: date):
    get_object_or_404(CheckIn, habit=own_habit(request, habit_id), done_at=day).delete()
    return Status(204, None)


@api.get("/habits/{int:habit_id}/stats", response=StatsOut)
def habit_stats(request, habit_id: int):
    habit = own_habit(request, habit_id)
    days = habit.checkins.values_list("done_at", "value")
    streaks = compute_streaks(days, habit.cadence, habit.target_per_period, timezone.localdate())
    return {
        "current_streak": streaks.current,
        "longest_streak": streaks.longest,
        "done_this_period": streaks.done_this_period,
        "target_per_period": habit.target_per_period,
    }
