"""Deep links, onboarding and the owner's own commands."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message

from anonbot.bot.deps import Services
from anonbot.bot.keyboards.inline import delete_confirm_keyboard, settings_keyboard
from anonbot.config import Settings
from anonbot.db.models import User
from anonbot.i18n import Translator
from anonbot.metrics import THREADS_CREATED
from anonbot.services.ratelimit import RateLimiter
from anonbot.utils.codes import is_valid_code

router = Router(name="start")


@router.message(CommandStart(deep_link=True))
async def start_with_link(
    message: Message,
    command: CommandObject,
    user: User,
    translate: Translator,
    svc: Services,
    settings: Settings,
    limiter: RateLimiter,
    bot_username: str,
) -> None:
    """Enter (or resume) an anonymous conversation with the link's owner."""
    slug = (command.args or "").strip()
    if not is_valid_code(slug):
        await message.answer(translate("start.unknown_link"))
        return

    owner = await svc.users.by_slug(slug)
    if owner is None:
        await message.answer(translate("start.unknown_link"))
        return
    if owner.id == user.id:
        await message.answer(
            translate("start.self")
            + "\n\n"
            + translate("link", link=svc.users.deep_link(bot_username, user.slug))
        )
        return
    if not owner.accepting_messages or owner.is_banned:
        await message.answer(translate("start.closed"))
        return

    thread = await svc.threads.get_pair(owner.id, user.id)
    if thread is None:
        quota = await limiter.hit(f"threads:{user.id}", settings.new_threads_per_day, 86_400)
        if not quota.allowed:
            await message.answer(translate("error.thread_limit"))
            return
        thread = await svc.threads.create(owner.id, user.id)
        THREADS_CREATED.inc()

    await svc.users.set_active_thread(user.id, thread.id)
    await message.answer(translate("start.sender", code=thread.code))


@router.message(CommandStart())
async def start(
    message: Message,
    user: User,
    translate: Translator,
    svc: Services,
    bot_username: str,
) -> None:
    """Show the owner their personal anonymous link."""
    await svc.users.set_active_thread(user.id, None)
    await message.answer(
        translate("start.owner", link=svc.users.deep_link(bot_username, user.slug))
    )


@router.message(Command("link"))
async def link(
    message: Message, user: User, translate: Translator, svc: Services, bot_username: str
) -> None:
    await message.answer(translate("link", link=svc.users.deep_link(bot_username, user.slug)))


@router.message(Command("help"))
async def help_(message: Message, translate: Translator) -> None:
    await message.answer(translate("help"))


@router.message(Command("cancel"))
async def cancel(message: Message, user: User, translate: Translator, svc: Services) -> None:
    """Leave the current conversation so plain messages are not relayed."""
    if user.active_thread_id is None:
        await message.answer(translate("cancel.nothing"))
        return
    await svc.users.set_active_thread(user.id, None)
    await message.answer(translate("cancel.done"))


@router.message(Command("settings"))
async def settings_command(message: Message, user: User, translate: Translator) -> None:
    await message.answer(
        translate("settings.title"), reply_markup=settings_keyboard(translate, user)
    )


@router.message(Command("delete_me"))
async def delete_me(message: Message, translate: Translator) -> None:
    await message.answer(
        translate("delete_me.confirm"), reply_markup=delete_confirm_keyboard(translate)
    )
