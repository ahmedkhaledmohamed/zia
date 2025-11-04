from pydantic import BaseModel, Field
from typing import List
from datetime import datetime, timedelta

class Weekday(BaseModel):
    mon: bool = True
    tue: bool = True
    wed: bool = True
    thu: bool = True
    fri: bool = True
    sat: bool = False
    sun: bool = False

class ScheduleChoresIn(BaseModel):
    name: str
    start_date: datetime
    hour_local: int = 18
    weekdays: Weekday = Field(default_factory=Weekday)
    days: int = 14

class Occurrence(BaseModel):
    name: str
    at: datetime

class ScheduleChoresOut(BaseModel):
    occurrences: List[Occurrence]

def schedule_chores(inp: ScheduleChoresIn) -> ScheduleChoresOut:
    out: List[Occurrence] = []
    cur = inp.start_date
    for i in range(inp.days):
        d = cur + timedelta(days=i)
        wd = d.weekday()  # 0=Mon
        ok = [inp.weekdays.mon, inp.weekdays.tue, inp.weekdays.wed, inp.weekdays.thu, inp.weekdays.fri, inp.weekdays.sat, inp.weekdays.sun][wd]
        if ok:
            at = d.replace(hour=inp.hour_local, minute=0, second=0, microsecond=0)
            out.append(Occurrence(name=inp.name, at=at))
    return ScheduleChoresOut(occurrences=out)
