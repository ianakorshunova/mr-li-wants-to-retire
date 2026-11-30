
from supabase import create_client

def create_server_client(url, server_key):
    """Создаёт отдельный клиент для защищённых операций."""
    return create_client(url, server_key)

def create_auth_client(url, key):
    """Создаёт отдельный клиент Supabase для игрока."""
    return create_client(url, key)


def register_user(client, email, password):
    """Регистрирует нового игрока."""
    return client.auth.sign_up({
        "email": email.strip().lower(),
        "password": password,
    })


def verify_email(client, email, code):
    """Подтверждает почту кодом из письма."""
    return client.auth.verify_otp({
        "email": email.strip().lower(),
        "token": code.strip(),
        "type": "email",
    })


def login_user(client, email, password):
    """Выполняет вход по email и паролю."""
    return client.auth.sign_in_with_password({
        "email": email.strip().lower(),
        "password": password,
    })

def logout_user(client):
    """Завершает только текущую сессию игрока."""
    return client.auth.sign_out(options={"scope": "local"})


def get_current_user(client):
    """Получает подтверждённые сервером данные пользователя."""
    return client.auth.get_user()

def load_game_progress(client, user_id):
    """Загружает сохранённый прогресс игрока."""

    response = (
        client.table("mr_li_saves")
        .select("game_state")
        .eq("user_id", user_id)
        .maybe_single()
        .execute()
    )

    if response is None:
        return None

    if response.data:
        return response.data.get("game_state", {})

    return None


def save_game_progress(client, user_id, game_state):
    """Сохраняет прогресс игрока."""

    response = (
        client.table("mr_li_saves")
        .upsert({
            "user_id": user_id,
            "game_state": game_state,
        })
        .execute()
    )

    return response.data

def load_subscription(client, user_id):
    """Загружает срок подписки текущего игрока."""

    response = get_current_user(client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    result = (
        client.table("mr_li_subscriptions")
        .select("paid_at, access_until")
        .eq("user_id", str(user.id))
        .maybe_single()
        .execute()
    )

    return result.data if result and result.data else None

def load_unlocked_packs(client, user_id):
    """Загружает купленные смены игрока из Supabase."""

    response = get_current_user(client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    result = (
        client.table("mr_li_unlocked_packs")
        .select("pack_id")
        .eq("user_id", str(user.id))
        .execute()
    )

    if result.data is None:
        raise RuntimeError(
            "Не удалось загрузить открытые смены."
        )

    return [
        pack["pack_id"]
        for pack in result.data
    ]

def load_secure_economy(client, user_id):
    """Загружает защищённый баланс и коллекцию игрока."""

    # Подтверждаем личность через Supabase Auth
    response = get_current_user(client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    # Загружаем кошелёк
    wallet_response = (
        client.table("mr_li_wallets")
        .select("coins")
        .eq("user_id", str(user.id))
        .single()
        .execute()
    )

    # Загружаем коллекцию
    cards_response = (
        client.table("mr_li_owned_cards")
        .select("card_id")
        .eq("user_id", str(user.id))
        .execute()
    )

    # Загружаем историю уже оплаченных вопросов
    rewards_response = (
        client.table("mr_li_question_rewards")
        .select("question_id")
        .eq("user_id", str(user.id))
        .execute()
    )

    # Загружаем ранее купленные подсказки
    hints_response = (
        client.table("mr_li_hint_purchases")
        .select("question_id")
        .eq("user_id", str(user.id))
        .not_.is_("question_id", "null")
        .execute()
    )

    return {
        "coins": wallet_response.data["coins"],
        "owned_cards": [
            card["card_id"]
            for card in cards_response.data
        ],
        "rewarded_questions": [
            reward["question_id"]
            for reward in rewards_response.data
        ],
        "purchased_hints": [
            hint["question_id"]
            for hint in hints_response.data
        ],
    }


def purchase_card_secure(client, user_id, card_id):
    """Покупает карточку через защищённую функцию Supabase."""

    response = get_current_user(client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    result = (
        client.rpc(
            "mr_li_purchase_card",
            {"p_card_id": card_id},
        )
        .execute()
    )

    if not result.data:
        raise RuntimeError("Supabase не подтвердил покупку.")

    return result.data[0]

def purchase_pack_secure(
    auth_client,
    server_client,
    user_id,
    pack_id,
):
    """Покупает дополнительную смену через Supabase."""

    # Проверяем действующую сессию игрока.
    response = get_current_user(auth_client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    # Покупку и списание монет выполняет база.
    result = (
        server_client.rpc(
            "mr_li_purchase_pack",
            {
                "p_user_id": str(user.id),
                "p_pack_id": pack_id,
            },
        )
        .execute()
    )

    if not result.data:
        raise RuntimeError(
            "Supabase не подтвердил покупку смены."
        )

    return result.data[0]

def award_question_secure(
    auth_client,
    server_client,
    user_id,
    question_id,
    amount,
):
    """Начисляет награду через защищённую функцию Supabase."""

    # Подтверждаем личность игрока
    response = get_current_user(auth_client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    if amount not in (5, 10):
        raise ValueError("Некорректная награда.")

    # Списание/начисление выполняет база,
    # а не локальный баланс Streamlit.
    result = (
        server_client.rpc(
            "mr_li_award_question",
            {
                "p_user_id": str(user.id),
                "p_question_id": question_id,
                "p_amount": amount,
            },
        )
        .execute()
    )

    if not result.data:
        raise RuntimeError("Supabase не подтвердил награду.")

    return result.data[0]

def spend_hint_secure(
    auth_client,
    server_client,
    user_id,
    operation_id,
    question_id,
):
    """Списывает монеты за подсказку через Supabase."""

    from uuid import UUID

    # Проверяем действующую сессию игрока
    response = get_current_user(auth_client)
    user = response.user if response else None

    if user is None or str(user.id) != str(user_id):
        raise RuntimeError("Сессия игрока недействительна.")

    # Проверяем формат идентификатора операции
    operation_id = str(UUID(str(operation_id)))

    # Списание выполняется только в базе
    result = (
        server_client.rpc(
            "mr_li_spend_hint_v2",
            {
                "p_user_id": str(user.id),
                "p_operation_id": operation_id,
                "p_question_id": question_id,
            },
        )
        .execute()
    )

    if not result.data:
        raise RuntimeError(
            "Supabase не подтвердил покупку подсказки."
        )

    return result.data[0]