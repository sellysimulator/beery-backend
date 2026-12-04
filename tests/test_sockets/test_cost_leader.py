"""``cost_leaders`` on the wire (spec §6.5, §8.6): who has the lowest cost so
far reaches each player in ``your_state`` and the host in ``host_state``;
``show_cost_leader: false`` hides it from the players only, and the room-wide
``week_closed`` never carries it."""

from __future__ import annotations

import pytest

from app.core.config_models import (
    ConstantDemand,
    FactoryConfig,
    GameConfig,
    RoleConfig,
    VisibilityConfig,
)
from app.core.enums import Role
from app.sockets.handlers.play import request_state, submit_order

pytestmark = pytest.mark.asyncio

_FREE = RoleConfig(
    holding_cost_per_unit_week=0.0,
    backlog_cost_per_unit_week=0.0,
)


def _config(show: bool) -> GameConfig:
    return GameConfig(
        roles={
            Role.RETAILER.value: RoleConfig(),
            Role.WHOLESALER.value: _FREE,
            Role.DISTRIBUTOR.value: RoleConfig(),
            Role.FACTORY.value: FactoryConfig(),
        },
        demand=ConstantDemand(value=4),
        duration_weeks=8,
        role_assignment_mode="PLAYER_CHOOSES",
        visibility=VisibilityConfig(show_cost_leader=show),
    )


def _events(fake_socket_manager, sid: str, name: str) -> list[dict]:
    return [
        data
        for target, event, data in fake_socket_manager.sid_emits
        if target == sid and event == name
    ]


async def _close_week(game, week: int) -> None:
    for role in ("RETAILER", "WHOLESALER", "DISTRIBUTOR", "FACTORY"):
        await submit_order(
            game["sids_by_role"][role],
            {"room_id": game["room_code"], "week": week, "order": 4},
        )


async def test_players_and_host_are_told_who_has_the_lowest_cost(
    make_room_from_config, start_running_game, fake_socket_manager
):
    game = await start_running_game(await make_room_from_config(_config(True)))
    retailer = game["sids_by_role"]["RETAILER"]
    assert (
        _events(fake_socket_manager, retailer, "your_state")[-1]["cost_leaders"] is None
    )

    await _close_week(game, 1)

    assert _events(fake_socket_manager, retailer, "your_state")[-1]["cost_leaders"] == [
        "WHOLESALER"
    ]
    assert _events(fake_socket_manager, game["host_sid"], "host_state")[-1][
        "cost_leaders"
    ] == ["WHOLESALER"]
    closed = [
        d
        for _room, event, d in fake_socket_manager.room_emits
        if event == "week_closed"
    ]
    assert closed
    assert all("cost_leaders" not in data for data in closed)

    fake_socket_manager.clear()
    await request_state(retailer, {"room_id": game["room_code"]})
    (state,) = _events(fake_socket_manager, retailer, "your_state")
    assert state["cost_leaders"] == ["WHOLESALER"]


async def test_with_the_setting_off_only_the_host_is_told(
    make_room_from_config, start_running_game, fake_socket_manager
):
    game = await start_running_game(await make_room_from_config(_config(False)))
    await _close_week(game, 1)

    for sid in game["sids_by_role"].values():
        assert (
            _events(fake_socket_manager, sid, "your_state")[-1]["cost_leaders"] is None
        )
    assert _events(fake_socket_manager, game["host_sid"], "host_state")[-1][
        "cost_leaders"
    ] == ["WHOLESALER"]
