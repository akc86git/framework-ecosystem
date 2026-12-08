# from dataclasses import dataclass, field
from pydantic import BaseModel, Field
from datetime import datetime

class RepoStats(BaseModel):
    info_date: datetime
    full_name: str = Field(pattern='^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9._-]{1,100}$')
    created_at: datetime
    pushed_at: datetime
    stars: int = Field(ge=0)
    forks: int
    open_issues_count: int
    age_days: int | None = None
    days_since_push: int | None = None
    stars_per_month: float | None = None   # stars / (возраст в месяцах, минимум 1)
    open_issues_to_stars: float | None = None

    def model_post_init(self, __context) -> None:
        created_at = datetime.fromisoformat(str(self.created_at))
        self.age_days = (self.info_date - created_at).days
        self.days_since_push = (self.info_date - datetime.fromisoformat(str(self.pushed_at))).days

        full_months_age = (self.info_date.year - created_at.year) * 12 + (self.info_date.month - created_at.month)
        self.stars_per_month = round(self.stars / max(full_months_age, 1), 1)
        self.open_issues_to_stars = round(self.open_issues_count / self.stars, 5) if self.stars > 0 else 0