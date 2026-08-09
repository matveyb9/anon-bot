"""Russian strings."""

from __future__ import annotations

RU: dict[str, str] = {
    "start.owner": (
        "\U0001f464 <b>Твоя анонимная ссылка</b>\n\n"
        "<code>{link}</code>\n\n"
        "Размести её в профиле или сторис — люди смогут писать тебе анонимно. "
        "Ты будешь получать сообщения здесь и сможешь отвечать, не раскрывая никого."
    ),
    "start.sender": (
        "\U0001f510 Ты пишешь <b>анонимно</b>. Отправь текст или медиа — "
        "получатель не узнает, кто ты.\n\n"
        "Диалог #<code>{code}</code>"
    ),
    "start.self": "Это твоя собственная ссылка. Отправь её тем, от кого ждёшь сообщений.",
    "start.unknown_link": "Ссылка недействительна. Попроси у автора актуальную.",
    "start.closed": "Автор сейчас не принимает анонимные сообщения.",
    "help": (
        "<b>Как это работает</b>\n\n"
        "1. /start — получить свою анонимную ссылку.\n"
        "2. Делись ссылкой; сообщения приходят сюда.\n"
        "3. Отвечай <b>реплаем</b> на сообщение или кнопкой «Ответить».\n\n"
        "Команды:\n"
        "/link — моя ссылка\n"
        "/settings — настройки\n"
        "/cancel — выйти из диалога\n"
        "/delete_me — удалить все мои данные"
    ),
    "link": "\U0001f517 Твоя ссылка:\n<code>{link}</code>",
    "incoming.header": "\U0001f4e9 Анонимное сообщение · #{code}",
    "incoming.reply_header": "\U0001f4ac Ответ · #{code}",
    "delivered": "\u2705 Доставлено анонимно.",
    "delivered.reply": "\u2705 Ответ отправлен.",
    "reply.prompt": "Напиши ответ для диалога #<code>{code}</code>. /cancel — отмена.",
    "reply.no_thread": "Не понимаю, кому это адресовано. Ответь реплаем на сообщение.",
    "no_active_thread": (
        "Чтобы написать анонимно, открой чью-нибудь ссылку вида "
        "<code>t.me/{bot}?start=xxxxxx</code>."
    ),
    "cancel.done": "Диалог закрыт. Твоя ссылка: /link",
    "cancel.nothing": "Нечего отменять.",
    "blocked.by_owner": "Получатель заблокировал этот диалог. Сообщение не доставлено.",
    "blocked.owner_side": "\U0001f6ab Диалог #{code} заблокирован. Больше сообщений не будет.",
    "unblocked.owner_side": "\u2705 Диалог #{code} разблокирован.",
    "banned": "Доступ к боту ограничен.",
    "recipient_unavailable": "Получатель недоступен (возможно, он остановил бота).",
    "error.generic": "Что-то пошло не так. Попробуй ещё раз чуть позже.",
    "error.too_long": "Слишком длинно: максимум {limit} символов.",
    "error.too_short": "Слишком коротко.",
    "error.forwarded": "Пересланные сообщения нельзя отправить анонимно — они раскрывают автора.",
    "error.content_type": "Такой тип вложения не поддерживается. Разрешено: {allowed}.",
    "error.media_disabled": "Получатель принимает только текст.",
    "error.duplicate": "Ты уже отправлял это сообщение.",
    "error.rate_limited": "Слишком часто. Подожди {seconds} с.",
    "error.thread_limit": "Слишком много новых диалогов за сегодня. Попробуй завтра.",
    "settings.title": "\u2699\ufe0f <b>Настройки</b>",
    "settings.accepting_on": "Приём сообщений: включён",
    "settings.accepting_off": "Приём сообщений: выключен",
    "settings.media_on": "Медиа: разрешены",
    "settings.media_off": "Медиа: только текст",
    "settings.language": "Язык: {language}",
    "settings.saved": "Сохранено.",
    "button.reply": "\u2709\ufe0f Ответить · #{code}",
    "button.block": "\U0001f6ab Заблокировать",
    "button.unblock": "\u267b\ufe0f Разблокировать",
    "button.report": "\u26a0\ufe0f Жалоба",
    "button.toggle_accepting": "Приём сообщений",
    "button.toggle_media": "Медиа",
    "button.language": "Язык",
    "button.close": "Закрыть",
    "report.done": "Жалоба отправлена модераторам. Спасибо.",
    "report.duplicate": "Ты уже жаловался на это.",
    "delete_me.confirm": (
        "Удалить <b>все</b> твои данные: ссылку, диалоги и сообщения? Действие необратимо."
    ),
    "button.delete_confirm": "\U0001f5d1 Да, удалить",
    "delete_me.done": "Все данные удалены. /start создаст новый профиль.",
    "admin.stats": (
        "\U0001f4ca Пользователей: {users}\nДиалогов: {threads}\n"
        "Сообщений: {messages}\nОткрытых жалоб: {reports}"
    ),
    "admin.report_notice": (
        "\u26a0\ufe0f Новая жалоба в диалоге #{code}. Всего на этого пользователя: {count}."
    ),
    "admin.forbidden": "Команда только для администраторов.",
    "admin.banned": "Пользователь заблокирован.",
    "admin.unbanned": "Пользователь разблокирован.",
    "admin.usage": "Использование: {usage}",
    "admin.thread_not_found": "Диалог не найден.",
}
