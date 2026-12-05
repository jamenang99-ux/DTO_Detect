from types import SimpleNamespace

from app.groups import apply_group_actions
from app.pipeline import Outcome


class FakeBot:
    id = 999

    def __init__(self, member_status: str = "member") -> None:
        self.deleted: list[tuple[int, int]] = []
        self.sent: list[str] = []
        self.restricted: list[int] = []
        self.member_status = member_status

    async def delete_message(self, chat_id: int, message_id: int) -> None:
        self.deleted.append((chat_id, message_id))

    async def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append(text)

    async def get_chat_member(self, chat_id: int, user_id: int):
        return SimpleNamespace(status=self.member_status)

    async def restrict_chat_member(self, chat_id: int, user_id: int, **kwargs) -> None:
        self.restricted.append(user_id)


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def exists(self, key: str) -> int:
        return 1 if key in self.store else 0

    async def set(self, key: str, value: str, ex=None) -> None:
        self.store[key] = value


class GroupSettings:
    def __init__(self, *, allow_delete=True, allow_restrict=False):
        self.allow_delete = allow_delete
        self.allow_restrict = allow_restrict


def _outcomes(*verdicts: str) -> list[Outcome]:
    return [
        Outcome(verdict=v, reasons=["ti_malicious"], subject=f"domain{i}.example")
        for i, v in enumerate(verdicts)
    ]


async def test_dangerous_deletes_warns_and_restricts_once():
    bot = FakeBot()
    redis = FakeRedis()
    result = await apply_group_actions(
        bot,
        chat_id=1,
        message_id=10,
        user_id=20,
        outcomes=_outcomes("dangerous", "dangerous"),
        settings=GroupSettings(allow_delete=True, allow_restrict=True),
        redis=redis,
        language="en",
    )
    assert result == {"deleted": 1, "warned": 1, "restricted": 1}
    assert bot.deleted == [(1, 10)]
    assert len(bot.sent) == 1
    assert bot.restricted == [20]


async def test_clean_message_has_no_side_effects():
    bot = FakeBot()
    result = await apply_group_actions(
        bot,
        chat_id=1,
        message_id=10,
        user_id=20,
        outcomes=_outcomes("clean", "suspicious"),
        settings=GroupSettings(),
        redis=FakeRedis(),
        language="en",
    )
    assert result == {"deleted": 0, "warned": 0, "restricted": 0}
    assert bot.deleted == []
    assert bot.sent == []


async def test_warn_deduplicated_per_message():
    bot = FakeBot()
    redis = FakeRedis()
    settings = GroupSettings(allow_delete=False)
    kwargs = {
        "chat_id": 1,
        "message_id": 10,
        "user_id": 20,
        "outcomes": _outcomes("dangerous"),
        "settings": settings,
        "redis": redis,
        "language": "en",
    }
    first = await apply_group_actions(bot, **kwargs)
    second = await apply_group_actions(bot, **kwargs)
    assert first["warned"] == 1
    assert second["warned"] == 0
    assert len(bot.sent) == 1


async def test_restrict_skips_admins():
    bot = FakeBot(member_status="administrator")
    result = await apply_group_actions(
        bot,
        chat_id=1,
        message_id=10,
        user_id=20,
        outcomes=_outcomes("dangerous"),
        settings=GroupSettings(allow_restrict=True),
        redis=FakeRedis(),
        language="en",
    )
    assert result["restricted"] == 0
    assert bot.restricted == []
