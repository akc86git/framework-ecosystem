from dataclasses import dataclass

@dataclass
class Config():
    base_url: str
    api_key: str
    model: str

    def __repr__(self) -> str:
        return f'Config with base URL ({self.base_url})'


cl = Config(1,2,3)
print(cl)    