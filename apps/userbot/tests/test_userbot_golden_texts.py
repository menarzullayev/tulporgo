"""Golden texts of the driver's post template: the exact group text in two languages, the JSON round trip, and the
refusal of links and contact details. Written before the modules move; they must pass on the old and the new code."""

import pytest
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.shared.enums import Lang
from tulporgo_userbot.domain.errors import Invalid
from tulporgo_userbot.presentation import template


def _settings() -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:", bot_token="1:TEST", bot_username="tulporgobot"
    )


def test_post_text_with_price_in_uzbek_matches_the_golden_text():
    tpl = template.make_template("Toshkent", "Samarqand", "18:30", "3", "50000")
    expected = (
        "\U0001f695 Toshkent → Samarqand\n"
        "\U0001f552 18:30\n"
        "\U0001f4ba Böş joy: 3\n"
        "\U0001f4b0 50 000 söm\n"
        "\U0001f4f2 @tulporgobot orqali boğlaning"
    )
    assert template.build_post_text(tpl, Lang.UZ_NEW, _settings()) == expected


def test_post_text_without_price_in_english_omits_the_price_line():
    tpl = template.make_template("Toshkent", "Samarqand", "18:30", "2")
    expected = "\U0001f695 Toshkent → Samarqand\n\U0001f552 18:30\n\U0001f4ba Free seats: 2\n\U0001f4f2 Contact via @tulporgobot"
    assert template.build_post_text(tpl, Lang.EN, _settings()) == expected


def test_template_json_round_trip_keeps_every_field():
    tpl = template.make_template("Toshkent", "Samarqand", "18:30", "3", "50000")
    assert template.loads(template.dumps(tpl)) == tpl
    assert (
        template.dumps(tpl)
        == '{"from_": "Toshkent", "to": "Samarqand", "time": "18:30", "seats": 3, "price": 50000}'
    )


@pytest.mark.parametrize(
    "from_, to", [("Toshkent", "t.me/somegroup"), ("a@b", "Samarqand"), ("Toshkent", "x.com")]
)
def test_links_and_contact_details_in_fields_are_refused(from_, to):
    with pytest.raises(Invalid) as info:
        template.make_template(from_, to, "18:30", "2")
    assert info.value.code == "bad_template"
