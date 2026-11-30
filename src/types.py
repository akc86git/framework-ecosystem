from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class RepoStats():
    info_date: datetime
    full_name: str
    created_at: datetime
    pushed_at: datetime
    stars: int
    forks: int
    open_issues_count: int
    age_days: int = field(init=False)
    days_since_push: int = field(init=False)
    stars_per_month: float = field(init=False)   # stars / (возраст в месяцах, минимум 1)
    open_issues_to_stars: float = field(init=False)

    def __post_init__(self):
        created_at = datetime.fromisoformat(self.created_at)
        self.age_days = (self.info_date - created_at).days
        self.days_since_push = (self.info_date - datetime.fromisoformat(self.pushed_at)).days

        full_months_age = (self.info_date.year - created_at.year) * 12 + (self.info_date.month - created_at.month)
        self.stars_per_month = round(self.stars / max(full_months_age, 1), 1)
        self.open_issues_to_stars = round(self.open_issues_count / self.stars, 5) if self.stars > 0 else 0