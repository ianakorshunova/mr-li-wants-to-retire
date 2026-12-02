import base64
from pathlib import Path
from textwrap import dedent

import streamlit as st

from mr_li_auth import (
    create_auth_client,
    create_server_client,
    register_user,
    verify_email,
    login_user,
    logout_user,
    get_current_user,
    load_game_progress,
    save_game_progress,
    load_secure_economy,
    load_subscription,
    load_unlocked_packs,
    purchase_card_secure,
    purchase_pack_secure,
    award_question_secure,
    spend_hint_secure,
)

from supabase_auth.errors import AuthApiError

from copy import deepcopy

import random

import logging

import hashlib

import textwrap

from uuid import uuid4

from datetime import datetime, timezone

@st.cache_resource
def get_server_client():
    """Создаёт серверный клиент Supabase."""
    return create_server_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_SECRET_KEY"],
    )

STARTING_COINS = 30
HINT_COST = 5
REWARD_WITHOUT_HINT = 10
REWARD_WITH_HINT = 5
PACK_UNLOCK_PRICE = 200


def load_css(file_path):
    try:
        with open(file_path, encoding="utf-8") as css_file:
            st.markdown(
                f"<style>{css_file.read()}</style>",
                unsafe_allow_html=True,
            )
    except FileNotFoundError:
        st.warning("Файл style.css не найден.")

def image_to_base64(file_path):
    image_bytes = Path(file_path).read_bytes()
    return base64.b64encode(image_bytes).decode()


st.set_page_config(
    page_title="Господин Ли хочет на пенсию",
    page_icon="🧑‍🦲",
    layout="centered",
)

if not Path(".local_dev").exists():
    st.title("🧓 Господин Ли временно отдыхает")
    st.info("Игра временно недоступна.")
    st.stop()

load_css("style.css")

QUESTIONS = [
    {
        "chinese": "请勿重复提交",
        "pinyin": "Qǐng wù chóngfù tíjiāo",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Сообщение после отправки формы.",
        "words": [
            {
                "word": "请",
                "pinyin": "qǐng",
                "meaning": "пожалуйста",
                "hint_visible": True,
            },
            {
                "word": "重复",
                "pinyin": "chóngfù",
                "meaning": "повторять; повторно",
                "hint_visible": True,
            },
            {
                "word": "提交",
                "pinyin": "tíjiāo",
                "meaning": "отправлять; подавать",
                "hint_visible": True,
            },
            {
                "word": "勿",
                "pinyin": "wù",
                "meaning": "не; запрещается (книжный или официальный запрет)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Не отправляйте форму повторно.",
            "Повторная отправка формы невозможна.",
            "Пожалуйста, повторите отправку формы.",
        ],
        "correct_index": 0,
        "explanation": (
            "请勿重复提交 — это просьба не отправлять данные повторно. "
            "Второй вариант ошибочно утверждает, что повторная отправка "
            "технически невозможна, а третий меняет запрет на просьбу "
            "повторить действие. Для интерфейса лучше всего подходит "
            "«Не отправляйте форму повторно»."
        ),
        "wrong_reactions": [
            "",
            "Невозможна?! Стажёр, с каких пор ты стал разбираться в системах?",
            "Ты уверен, стажёр? Тебе подарить очки?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "订单已取消",
        "pinyin": "Dìngdān yǐ qǔxiāo",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Статус заказа в интернет-магазине.",
        "words": [
            {
                "word": "订单",
                "pinyin": "dìngdān",
                "meaning": "заказ",
                "hint_visible": True,
            },
            {
                "word": "取消",
                "pinyin": "qǔxiāo",
                "meaning": "отменять; отмена",
                "hint_visible": True,
            },
            {
                "word": "已",
                "pinyin": "yǐ",
                "meaning": "уже; указывает, что действие совершено",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Заказ ожидает отмены.",
            "Заказ отменён.",
            "Запрос на отмену заказа отправлен.",
        ],
        "correct_index": 1,
        "explanation": (
            "已取消 сообщает, что заказ уже отменён. "
            "В первом варианте отмена ещё ожидается, "
            "а в третьем только отправлен запрос на неё. "
            "Для короткого статуса интерфейса естественный перевод — "
            "«Заказ отменён»."
        ),
        "wrong_reactions": [
            "Ожидает отмены? Стажёр, она уже произошла.",
            "",
            "Мда, так мы ещё будем ждать одобрения запроса? Ты думаешь, мы в банке?",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "暂无相关内容",
        "pinyin": "Zànwú xiāngguān nèiróng",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Пустой экран результатов поиска.",
        "words": [
            {
                "word": "相关",
                "pinyin": "xiāngguān",
                "meaning": "связанный; соответствующий",
                "hint_visible": True,
            },
            {
                "word": "内容",
                "pinyin": "nèiróng",
                "meaning": "содержание; контент",
                "hint_visible": True,
            },
            {
                "word": "暂无",
                "pinyin": "zànwú",
                "meaning": "пока нет; на данный момент отсутствует",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Результаты поиска временно недоступны.",
            "По вашему запросу ничего не найдено.",
            "Поиск завершён с ошибкой. Повторите попытку.",
        ],
        "correct_index": 1,
        "explanation": (
            "暂无相关内容 означает, что подходящий контент пока отсутствует. "
            "В контексте пустой страницы поиска естественно написать "
            "«По вашему запросу ничего не найдено». "
            "Первый вариант ошибочно намекает на недоступность результатов поиска, "
            "а третий сообщает о технической ошибке, которой в оригинале нет."
        ),
        "wrong_reactions": [
            "Стажёр, ты же знаешь, что иногда... по запросу бывает нечего найти?",
            "",
            "Ошибку нашёл только одну. И она сейчас сидит передо мной.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "请稍后重试",
        "pinyin": "Qǐng shāohòu chóngshì",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Сообщение после неудачной попытки подключиться к сервису.",
        "words": [
            {"word": "请", "pinyin": "qǐng", "meaning": "пожалуйста", "hint_visible": True},
            {"word": "稍后", "pinyin": "shāohòu", "meaning": "немного позже", "hint_visible": True},
            {"word": "重试", "pinyin": "chóngshì", "meaning": "попробовать снова", "hint_visible": False},
        ],
        "answers": [
            "Пожалуйста, подождите: система повторит попытку автоматически.",
            "Повторите попытку немного позже.",
            "Повторная попытка больше не допускается.",
        ],
        "correct_index": 1,
        "explanation": (
            "请稍后重试 просит пользователя попробовать ещё раз спустя некоторое время. "
            "Здесь не сказано, что система сделает это автоматически, и нет запрета "
            "на повторную попытку."
        ),
        "wrong_reactions": [
            "Автоматически? Стажёр, ты только что пообещал функцию, которой у нас нет.",
            "",
            "Как это не допускается? Мы же сами просим попробовать ещё раз!",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "正在上传，请勿关闭页面",
        "pinyin": "Zhèngzài shàngchuán, qǐng wù guānbì yèmiàn",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Подпись под индикатором загрузки большого файла.",
        "words": [
            {"word": "正在", "pinyin": "zhèngzài", "meaning": "действие происходит прямо сейчас", "hint_visible": True},
            {"word": "上传", "pinyin": "shàngchuán", "meaning": "загружать файл на сервер", "hint_visible": True},
            {"word": "关闭", "pinyin": "guānbì", "meaning": "закрывать", "hint_visible": True},
            {"word": "页面", "pinyin": "yèmiàn", "meaning": "страница", "hint_visible": True},
            {"word": "请勿", "pinyin": "qǐng wù", "meaning": "пожалуйста, не...; просьба-запрет", "hint_visible": False},
        ],
        "answers": [
            "Файл загружен. Можете закрыть страницу.",
            "Чтобы начать загрузку, закройте эту страницу.",
            "Идёт загрузка файла. Не закрывайте страницу.",
        ],
        "correct_index": 2,
        "explanation": (
            "正在上传 означает, что файл загружается сейчас, а не уже загружен. "
            "请勿关闭页面 — просьба не закрывать страницу до окончания процесса."
        ),
        "wrong_reactions": [
            "Загружен?! Полоска даже до половины не дошла!",
            "Если закрыть страницу, загрузка не начнётся. Она закончится. Вместе с моим терпением.",
            "",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "更改尚未保存",
        "pinyin": "Gēnggǎi shàngwèi bǎocún",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Предупреждение, когда пользователь отредактировал документ, но ещё не нажал «Сохранить».",
        "words": [
            {"word": "更改", "pinyin": "gēnggǎi", "meaning": "изменения", "hint_visible": True},
            {"word": "保存", "pinyin": "bǎocún", "meaning": "сохранять", "hint_visible": True},
            {"word": "尚未", "pinyin": "shàngwèi", "meaning": "ещё не; пока не", "hint_visible": False},
        ],
        "answers": [
            "Изменения ещё не сохранены.",
            "Изменения сохранены только что.",
            "Сохранение изменений запрещено.",
        ],
        "correct_index": 0,
        "explanation": (
            "尚未 означает «пока ещё не». Сообщение предупреждает о несохранённых изменениях, "
            "а не подтверждает сохранение и не вводит запрет на него."
        ),
        "wrong_reactions": [
            "",
            "Поздравляю, стажёр. Ты только что превратил предупреждение в ложное подтверждение.",
            "Никто ничего не запрещал. Кнопка «Сохранить» прямо перед тобой.",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "删除后无法恢复",
        "pinyin": "Shānchú hòu wúfǎ huīfù",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Предупреждение в окне подтверждения удаления проекта.",
        "words": [
            {"word": "删除", "pinyin": "shānchú", "meaning": "удалять", "hint_visible": True},
            {"word": "后", "pinyin": "hòu", "meaning": "после", "hint_visible": True},
            {"word": "恢复", "pinyin": "huīfù", "meaning": "восстанавливать", "hint_visible": True},
            {"word": "无法", "pinyin": "wúfǎ", "meaning": "невозможно; не удастся", "hint_visible": False},
        ],
        "answers": [
            "После удаления проект можно будет восстановить.",
            "Удалённый проект будет восстановлен автоматически.",
            "После удаления восстановить проект будет невозможно.",
        ],
        "correct_index": 2,
        "explanation": (
            "无法恢复 — «невозможно восстановить». Это предупреждение о необратимом действии, "
            "поэтому нельзя обещать пользователю возможность восстановления."
        ),
        "wrong_reactions": [
            "Где ты увидел кнопку восстановления? Покажи. Я тоже хочу её увидеть.",
            "Автоматически? А резервную копию ты тоже автоматически придумал?",
            "",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "您的余额不足",
        "pinyin": "Nín de yú'é bùzú",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Сообщение при попытке оплатить покупку с внутреннего кошелька приложения.",
        "words": [
            {"word": "您的", "pinyin": "nín de", "meaning": "ваш (вежливо)", "hint_visible": True},
            {"word": "余额", "pinyin": "yú'é", "meaning": "остаток средств; баланс", "hint_visible": True},
            {"word": "不足", "pinyin": "bùzú", "meaning": "недостаточно; нехватка", "hint_visible": False},
        ],
        "answers": [
            "На вашем счёте недостаточно средств.",
            "Средства с вашего счёта успешно списаны.",
            "Ваш баланс временно недоступен для просмотра.",
        ],
        "correct_index": 0,
        "explanation": (
            "余额不足 сообщает, что доступного остатка средств не хватает для операции. "
            "Это не подтверждение списания и не ошибка отображения баланса."
        ),
        "wrong_reactions": [
            "",
            "Успешно?! Мы даже платёж провести не смогли!",
            "Баланс мы видим прекрасно. Вот только денег там мало.",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "商品已售罄",
        "pinyin": "Shāngpǐn yǐ shòuqìng",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Надпись на карточке популярного товара в интернет-магазине.",
        "words": [
            {"word": "商品", "pinyin": "shāngpǐn", "meaning": "товар", "hint_visible": True},
            {"word": "已", "pinyin": "yǐ", "meaning": "уже; действие завершено", "hint_visible": True},
            {"word": "售", "pinyin": "shòu", "meaning": "продавать", "hint_visible": True},
            {"word": "罄", "pinyin": "qìng", "meaning": "исчерпаться полностью (книжн.)", "hint_visible": False},
        ],
        "answers": [
            "Товар скоро появится в продаже.",
            "Товар распродан.",
            "Продажа товара временно приостановлена.",
        ],
        "correct_index": 1,
        "explanation": (
            "售罄 означает, что весь доступный товар распродан. 已 подчёркивает завершённость. "
            "Сообщение не говорит ни о предстоящем старте продаж, ни о приостановке торговли."
        ),
        "wrong_reactions": [
            "Скоро появится? Стажёр, его только что раскупили до последней штуки.",
            "",
            "Мы не останавливали продажи. Просто продавать больше нечего.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "订单正在配送中",
        "pinyin": "Dìngdān zhèngzài pèisòng zhōng",
        "level": "intermediate",
        "category": "ui",
        "pack": "release_burning",
        "context": "Статус заказа в приложении доставки.",
        "words": [
            {"word": "订单", "pinyin": "dìngdān", "meaning": "заказ", "hint_visible": True},
            {"word": "正在", "pinyin": "zhèngzài", "meaning": "действие происходит сейчас", "hint_visible": True},
            {"word": "配送", "pinyin": "pèisòng", "meaning": "доставлять; доставка", "hint_visible": True},
            {"word": "中", "pinyin": "zhōng", "meaning": "в процессе (после действия)", "hint_visible": False},
        ],
        "answers": [
            "Заказ уже доставлен.",
            "Заказ ожидает передачи курьеру.",
            "Заказ находится в процессе доставки.",
        ],
        "correct_index": 2,
        "explanation": (
            "正在配送中 подчёркивает, что доставка идёт сейчас. "
            "Это не завершённая доставка и не ожидание начала доставки."
        ),
        "wrong_reactions": [
            "Уже доставлен? Тогда почему курьер всё ещё в дороге?",
            "Курьер давно забрал заказ. Ты ему предлагаешь вернуться?",
            "",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_neutral.png", ""],
    },
    {
        "chinese": "该功能暂未开放",
        "pinyin": "Gāi gōngnéng zàn wèi kāifàng",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Сообщение при нажатии на неактивный пункт в приложении.",
        "words": [
            {"word": "该", "pinyin": "gāi", "meaning": "данный; этот (официально)", "hint_visible": True},
            {"word": "功能", "pinyin": "gōngnéng", "meaning": "функция; возможность", "hint_visible": True},
            {"word": "开放", "pinyin": "kāifàng", "meaning": "открывать доступ; делать доступным", "hint_visible": True},
            {"word": "暂未", "pinyin": "zàn wèi", "meaning": "пока ещё не; на данный момент не", "hint_visible": False},
        ],
        "answers": [
            "Эта функция пока недоступна.",
            "Эта функция была окончательно удалена.",
            "Эта функция доступна только после обновления.",
        ],
        "correct_index": 0,
        "explanation": (
            "该功能暂未开放 сообщает, что доступ к функции пока не открыт. "
            "Никакой окончательной отмены или обязательного обновления здесь не упомянуто."
        ),
        "wrong_reactions": [
            "",
            "Окончательно? Стажёр, ты уже сам решаешь судьбу наших функций?",
            "Обновление?! Разработчики об этом впервые слышат.",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "您没有权限查看此内容",
        "pinyin": "Nín méiyǒu quánxiàn chákàn cǐ nèiróng",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Сообщение при открытии закрытого документа без нужных прав доступа.",
        "words": [
            {"word": "您", "pinyin": "nín", "meaning": "вы (вежливо)", "hint_visible": True},
            {"word": "没有", "pinyin": "méiyǒu", "meaning": "не иметь; отсутствует", "hint_visible": True},
            {"word": "查看", "pinyin": "chákàn", "meaning": "просматривать", "hint_visible": True},
            {"word": "此内容", "pinyin": "cǐ nèiróng", "meaning": "этот контент; эти материалы", "hint_visible": True},
            {"word": "权限", "pinyin": "quánxiàn", "meaning": "права доступа; разрешение", "hint_visible": False},
        ],
        "answers": [
            "Документ удалён владельцем.",
            "У вас нет прав на просмотр этого содержимого.",
            "Документ временно не загружается.",
        ],
        "correct_index": 1,
        "explanation": (
            "没有权限查看 прямо указывает на отсутствие прав просмотра. "
            "В тексте нет сведений об удалении документа или о технической проблеме загрузки."
        ),
        "wrong_reactions": [
            "Откуда удалён? У нас документ на месте. Просто доступ закрыт.",
            "",
            "Он загружается прекрасно. Но не для всех подряд.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "退款申请已提交，等待审核",
        "pinyin": "Tuìkuǎn shēnqǐng yǐ tíjiāo, děngdài shěnhé",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Статус заявки в разделе возвратов интернет-магазина.",
        "words": [
            {"word": "退款", "pinyin": "tuìkuǎn", "meaning": "возврат денег", "hint_visible": True},
            {"word": "申请", "pinyin": "shēnqǐng", "meaning": "заявка; подавать заявку", "hint_visible": True},
            {"word": "提交", "pinyin": "tíjiāo", "meaning": "отправлять; подавать", "hint_visible": True},
            {"word": "等待", "pinyin": "děngdài", "meaning": "ожидать", "hint_visible": True},
            {"word": "已", "pinyin": "yǐ", "meaning": "уже; действие завершено", "hint_visible": True},
            {"word": "审核", "pinyin": "shěnhé", "meaning": "проверка; рассмотрение заявки", "hint_visible": False},
        ],
        "answers": [
            "Возврат денег одобрен, средства уже отправлены.",
            "Заявка на возврат отклонена после проверки.",
            "Заявка на возврат отправлена и ожидает рассмотрения.",
        ],
        "correct_index": 2,
        "explanation": (
            "已提交 относится к отправке заявки, а 等待审核 — к ожиданию её проверки. "
            "Деньги ещё не обязательно возвращены: результат рассмотрения пока неизвестен."
        ),
        "wrong_reactions": [
            "Деньги отправлены? Кем? Когда? Почему я узнаю об этом из твоего перевода?!",
            "Отклонена? Да её ещё никто даже не рассмотрел!",
            "",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "试用期结束后将自动续费",
        "pinyin": "Shìyòngqī jiéshù hòu jiāng zìdòng xùfèi",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Предупреждение под кнопкой оформления пробного доступа к платной подписке.",
        "words": [
            {"word": "试用期", "pinyin": "shìyòngqī", "meaning": "пробный период", "hint_visible": True},
            {"word": "结束", "pinyin": "jiéshù", "meaning": "заканчиваться", "hint_visible": True},
            {"word": "后", "pinyin": "hòu", "meaning": "после", "hint_visible": True},
            {"word": "自动", "pinyin": "zìdòng", "meaning": "автоматически", "hint_visible": True},
            {"word": "续费", "pinyin": "xùfèi", "meaning": "продление с оплатой", "hint_visible": False},
            {"word": "将", "pinyin": "jiāng", "meaning": "указывает на будущее действие", "hint_visible": True},
        ],
        "answers": [
            "После окончания пробного периода подписка продлится автоматически за плату.",
            "После окончания пробного периода подписка автоматически отменится.",
            "Пробный период автоматически продлится бесплатно.",
        ],
        "correct_index": 0,
        "explanation": (
            "自动续费 означает автоматическое платное продление. "
            "Фраза не обещает бесплатного продолжения и не говорит об отмене подписки. "
            "Точный размер платежа здесь не указан."
        ),
        "wrong_reactions": [
            "",
            "Отменится? Стажёр, ты только что спрятал от пользователя будущий платёж.",
            "Бесплатно?! Отдел подписок уже ищет тебя с калькулятором.",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "撤销此操作",
        "pinyin": "Chèxiāo cǐ cāozuò",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Кнопка рядом с уведомлением о только что выполненном действии.",
        "words": [
            {"word": "此", "pinyin": "cǐ", "meaning": "этот; данный", "hint_visible": True},
            {"word": "操作", "pinyin": "cāozuò", "meaning": "действие; операция", "hint_visible": True},
            {"word": "撤销", "pinyin": "chèxiāo", "meaning": "отменить уже совершённое действие", "hint_visible": False},
        ],
        "answers": [
            "Повторить это действие.",
            "Отменить последнее действие.",
            "Удалить историю всех действий.",
        ],
        "correct_index": 1,
        "explanation": (
            "撤销此操作 — отменить (откатить) данное действие. "
            "Это не команда повторить его и не удаление всей истории операций. "
            "Для кнопки естественно краткое «Отменить действие»."
        ),
        "wrong_reactions": [
            "Повторить? Стажёр, нам нужно исправить ошибку, а не воспроизвести её дважды.",
            "",
            "Всю историю? Я просил отменить одно действие. Одно!",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "", "images/mr_li_horrified.png"],
    },

    {
        "chinese": "加油！",
        "pinyin": "Jiā yóu!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Коллега нервничает перед важной презентацией. "
            "Господин Ли хочет его поддержать."
        ),
        "words": [
            {
                "word": "加",
                "pinyin": "jiā",
                "meaning": "добавлять",
                "hint_visible": True,
            },
            {
                "word": "油",
                "pinyin": "yóu",
                "meaning": "масло; топливо",
                "hint_visible": True,
            },
            {
                "word": "加油",
                "pinyin": "jiāyóu",
                "meaning": "подбадривать; «Давай!», «Вперёд!», «Ты справишься!»",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Добавь масла.",
            "Заправься перед презентацией.",
            "Давай, у тебя всё получится!",
        ],
        "correct_index": 2,
        "explanation": (
            "加油 буквально связано с добавлением топлива или масла, "
            "но в разговорной речи это очень частое выражение поддержки: "
            "«Давай!», «Вперёд!», «Ты справишься!»."
        ),
        "wrong_reactions": [
            (
                "У человека горит презентация, а не сковорода. "
                "Хотя после вашего перевода я уже ни в чём не уверен."
            ),
            (
                "Заправлять коллегу перед совещанием не нужно. "
                "Достаточно было его поддержать."
            ),
            "",
        ],
        "wrong_images": [
                    "images/mr_li_horrified.png",
                    "images/mr_li_neutral.png",
                    "",
        ],
    },
    {
        "chinese": "他在吃醋！",
        "pinyin": "Tā zài chīcù!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "На вечеринке мужчина замечает, что его знакомая "
            "увлечённо разговаривает с другим гостем. "
            "Его настроение резко меняется."
        ),
        "words": [
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "показатель действия, происходящего сейчас",
                "hint_visible": True,
            },
            {
                "word": "吃",
                "pinyin": "chī",
                "meaning": "есть",
                "hint_visible": True,
            },
            {
                "word": "醋",
                "pinyin": "cù",
                "meaning": "уксус",
                "hint_visible": True,
            },
            {
                "word": "吃醋",
                "pinyin": "chīcù",
                "meaning": "ревновать; испытывать ревность",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он ест уксус.",
            "Он ревнует.",
            "Он злится.",
        ],
        "correct_index": 1,
        "explanation": (
            "吃醋 буквально означает «есть уксус», но в разговорной речи "
            "это устойчивое выражение со значением «ревновать»."
        ),
        "wrong_reactions": [
            (
                "Это романтическая сцена, а не дегустация приправ. "
                "Хотя уксус в ней действительно присутствует. Метафорически."
            ),
            "",
            (
                "Злость и ревность могут идти рука об руку, стажёр. "
                "Но здесь речь именно о ревности."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "慢慢来。",
        "pinyin": "Mànmàn lái.",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр пытается разобраться "
            "со сложным заданием. Его коллега "
            "говорит: 慢慢来。"
        ),
        "words": [
            {
                "word": "慢",
                "pinyin": "màn",
                "meaning": "медленный; медленно",
                "hint_visible": True,
            },
            {
                "word": "来",
                "pinyin": "lái",
                "meaning": "приходить; подходить",
                "hint_visible": True,
            },
            {
                "word": "慢慢来",
                "pinyin": "mànmàn lái",
                "meaning": "не торопиться; делать постепенно, в своём темпе; «Не спеши!»",
                "hint_visible": False,
            },
        ],
        "answers": [
                    "Вперёд, у тебя всё получится.",
                    "Не торопись, разбирайся постепенно.",
                    "Если устал, отложи это задание до завтра.",
        ],
        "correct_index": 1,
        "explanation": (
            "慢慢来 буквально можно понять как «делай медленно, постепенно». "
            "Но здесь коллега не просит стажёра повторить или отложить действие, "
            "а пытается его успокоить: «Не торопись», «Разбирайся постепенно», "
            "«Не нужно спешить»."
        ),
        "wrong_reactions": [
            (
                "Стажёр, это не известное нам 加油. "
                "Но всё равно скажи спасибо коллеге."
            ),
            "",
            (
                "До завтра? Он сказал не спешить, "
                "а не объявил выходной. "
                "Хотя идея заманчивая."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "多喝热水！",
        "pinyin": "Duō hē rèshuǐ!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр жалуется, что плохо себя чувствует. "
            "Господин Ли говорит ему: 多喝热水。"
        ),
        "prompt": "Почему в этой ситуации используют 多喝热水?",
        "words": [
            {
                "word": "多",
                "pinyin": "duō",
                "meaning": "много; больше",
                "hint_visible": True,
            },
            {
                "word": "喝",
                "pinyin": "hē",
                "meaning": "пить",
                "hint_visible": True,
            },
            {
                "word": "热",
                "pinyin": "rè",
                "meaning": "горячий; горячо",
                "hint_visible": True,
            },
            {
                "word": "水",
                "pinyin": "shuǐ",
                "meaning": "вода",
                "hint_visible": True,
            },
            {
                "word": "多喝热水",
                "pinyin": "duō hē rèshuǐ",
                "meaning": "«Пей больше горячей воды»; распространённый бытовой совет, нередко используемый для выражения заботы",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Потому что он боится, что у стажёра обезвоживание.",
            "Потому что стажёр пьёт слишком холодную воду.",
            (
                "Потому что он хочет выразить заботу."
            ),
        ],
        "correct_index": 2,
        "explanation": (
            "多喝热水 буквально означает «пей больше горячей воды». "
            "В китайском бытовом общении это распространённый способ "
            "выразить заботу, особенно когда человек устал или плохо "
            "себя чувствует. Фраза настолько часто встречается, "
            "что давно стала поводом для многочисленных интернет-мемов "
            "и шуток о её универсальности."
        ),
        "wrong_reactions": [
            (
                "Стажёр пожаловался на самочувствие, "
                "а не сообщил, что три дня провёл без воды в пустыне. "
                "Не нужно ставить диагноз по одному совету."
            ),
            (
                "Температуру воды никто не расследует. "
                "Мы всё ещё переводчики."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "别忘了打卡!",
        "pinyin": "Bié wàng le dǎkǎ!",
        "level": "beginner",
        "category": "work",
        "pack": "literally_not",
        "context": (
            "Утром сотрудник торопится на рабочее место. "
            "Коллега окликает его и напоминает о чём-то."
        ),
        "words": [
            {
                "word": "别",
                "pinyin": "bié",
                "meaning": "не (в запретах и просьбах)",
                "hint_visible": True,
            },
            {
                "word": "忘",
                "pinyin": "wàng",
                "meaning": "забывать",
                "hint_visible": True,
            },
            {
                "word": "别忘了",
                "pinyin": "bié wàng le",
                "meaning": "не забудь; смотри не забудь",
                "hint_visible": True,
            },

            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": "бить; ударять; делать",
                "hint_visible": True,
            },
            {
                "word": "卡",
                "pinyin": "kǎ",
                "meaning": "карта; карточка",
                "hint_visible": True,
            },
            {
                "word": "打卡",
                "pinyin": "dǎkǎ",
                "meaning": "отмечаться; регистрировать приход или уход с работы; проходить отметку в системе",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Не забудь показать карточку в столовой!",
            "Не забудь отметиться в системе!",
            "Не забудь взять пропуск на работу!",
        ],
        "correct_index": 1,
        "explanation": (
            "别忘了 означает «не забудь», а 打卡 — "
            "«отметиться», например зафиксировать приход на работу. "
            "В современном китайском 打卡 также используют, "
            "когда отмечают посещение кафе или достопримечательности "
            "либо выполнение ежедневной привычки. "
            "В данном рабочем контексте правильный перевод — "
            "«Не забудь отметиться в системе!»."
        ),
        "wrong_reactions": [
            (
                "Только начала дня. Вряд ли он уже мечтает о столовой."
            ),
            "",
            (
                "Пропуск — вещь полезная, стажёр. "
                "Но человека попросили зарегистрировать приход, "
                "а не проверить содержимое карманов."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "没关系！",
        "pinyin": "Méi guānxi!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр случайно пролил чай на документы господина Ли. "
            "Он извиняется, а господин Ли неожиданно отвечает: 没关系！"
        ),
        "words": [
            {
                "word": "没",
                "pinyin": "méi",
                "meaning": "нет; не иметь",
                "hint_visible": True,
            },
            {
                "word": "关系",
                "pinyin": "guānxi",
                "meaning": "отношение; связь; отношения между людьми",
                "hint_visible": True,
            },
            {
                "word": "没关系",
                "pinyin": "méi guānxi",
                "meaning": (
                    "ничего страшного; неважно; "
                    "не беспокойся об этом"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Смотри, куда льёшь чай!",
            "Ничего страшного!",
            "Будь осторожнее!",
        ],
        "correct_index": 1,
        "explanation": (
            "没关系 буквально можно разобрать как "
            "«нет связи», «нет отношения», но в разговорной речи "
            "это распространённый ответ на извинение: "
            "«Ничего страшного», «Не беспокойся», "
            "«Всё в порядке». "
            "关系 действительно может означать отношения "
            "между людьми, но здесь никто не обсуждает "
            "личную жизнь господина Ли."
        ),
        "wrong_reactions": [
            (
                "Стажёр, я сказал «ничего страшного». "
                "Теперь весь офис думает, что я на тебя наорал."
            ),
            "",
            (
                "Это я хотел сказать следующим. "
                "Ты только что залил чаем квартальный отчёт."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "你有病吧？！",
        "pinyin": "Nǐ yǒu bìng ba?!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр предлагает удалить все файлы клиента, "
            "чтобы освободить место на компьютере. "
            "Господин Ли смотрит на него и произносит: 你有病吧？！"
        ),
        "prompt": "Что выражает господин Ли этой репликой?",
        "words": [
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты",
                "hint_visible": True,
            },
            {
                "word": "有",
                "pinyin": "yǒu",
                "meaning": "иметь; есть",
                "hint_visible": True,
            },
            {
                "word": "病",
                "pinyin": "bìng",
                "meaning": "болезнь; заболевание",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": (
                    "модальная частица; здесь усиливает "
                    "разговорный оттенок реплики"
                ),
                "hint_visible": True,
            },
            {
                "word": "你有病吧",
                "pinyin": "nǐ yǒu bìng ba",
                "meaning": (
                    "грубое выражение недовольства или "
                    "возмущения: «Ты что, ненормальный?!», "
                    "«Ты с ума сошёл?!»"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он грубо выражает возмущение умственными способностями стажёра.",
            "Он грубо выражает возмущение его предложением.",
            "Он советует стажёру обратиться к врачу.",
        ],
        "correct_index": 1,
        "explanation": (
            "Буквально 你有病吧 можно понять как "
            "«Ты, наверное, болен?». Однако в разговорной "
            "речи эту фразу часто используют, чтобы резко "
            "выразить недовольство чужим поведением: "
            "«Ты что, ненормальный?!», «Ты с ума сошёл?!». "
            "Это грубое выражение, которое не подходит "
            "для вежливого или официального общения. "
            "В данной ситуации господин Ли возмущается "
            "предложением удалить файлы клиента, "
            "а не интересуется здоровьем стажёра."
        ),
        "wrong_reactions": [
            (
                "Нет, стажёр, твои умственные способности меня не волнуют. "
                "Меня волнует судьба файлов клиента. Пока ещё существующих."
            ),
            "",
            (
                "Ох, кажется, врач понадобится мне. "
                "Особенно если ты действительно удалишь эти файлы."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "小熊猫很可爱。",
        "pinyin": "Xiǎo xióngmāo hěn kě'ài.",
        "level": "beginner",
        "category": "animals",
        "pack": "literally_not",
        "context": (
            "Стажёр переводит описание животного для сайта зоопарка."
        ),
        "words": [
            {
                "word": "小",
                "pinyin": "xiǎo",
                "meaning": "маленький",
                "hint_visible": True,
            },
            {
                "word": "熊",
                "pinyin": "xióng",
                "meaning": "медведь",
                "hint_visible": True,
            },
            {
                "word": "猫",
                "pinyin": "māo",
                "meaning": "кошка",
                "hint_visible": True,
            },
            {
                "word": "很",
                "pinyin": "hěn",
                "meaning": "очень; показатель степени",
                "hint_visible": True,
            },
            {
                "word": "可爱",
                "pinyin": "kě'ài",
                "meaning": "милый; очаровательный",
                "hint_visible": True,
            },
            {
                "word": "小熊猫",
                "pinyin": "xiǎo xióngmāo",
                "meaning": "малая панда; красная панда",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Маленькая пантера очень милая.",
            "Красная панда очень милая.",
            "Детёныш большой панды очень милый.",
        ],
        "correct_index": 1,
        "explanation": (
            "熊 означает «медведь», а 猫 — «кошка». "
            "Но вместе 熊猫 обозначает панду, "
            "а 小熊猫 — отдельный вид: малую, или красную, панду. "
            "Поэтому 小熊猫很可爱 означает "
            "«Красная панда очень милая». "
            "Это не детёныш большой панды и не пантера. "
            "При переводе китайских названий животных "
            "нельзя всегда полагаться на значения "
            "отдельных иероглифов."
        ),
        "wrong_reactions": [
            (
                "Пантера?! Стажёр, я понимаю, что там есть 猫, "
                "но это не повод превращать каждую кошку "
                "в хищника из джунглей."
            ),
            "",
            (
                "Это не детёныш большой панды. "
                "Стажёр, ты не видишь, что у него "
                "мех совсем другого цвета?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "哥哥，可以帮我一下吗？",
        "pinyin": "Gēge, kěyǐ bāng wǒ yíxià ma?",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Девушка ласково обращается к знакомому парню "
            "и просит помочь донести тяжёлую коробку. "
        ),
        "prompt": (
            "Как лучше передать обращение 哥哥 "
            "в этой ситуации?"
        ),
        "words": [
            {
                "word": "哥哥",
                "pinyin": "gēge",
                "meaning": (
                    "старший брат; также обращение "
                    "к парню или молодому мужчине"
                ),
                "hint_visible": False,
            },
            {
                "word": "可以",
                "pinyin": "kěyǐ",
                "meaning": "можно; мочь",
                "hint_visible": True,
            },
            {
                "word": "帮",
                "pinyin": "bāng",
                "meaning": "помогать",
                "hint_visible": True,
            },
            {
                "word": "一下",
                "pinyin": "yíxià",
                "meaning": (
                    "немного; смягчает просьбу "
                    "о выполнении действия"
                ),
                "hint_visible": True,
            },
        ],
        "answers": [
            "Братан, поможешь мне немножко?",
            "Старший брат, поможешь мне?",
            "Поможешь мне, милый?",
        ],
        "correct_index": 2,
        "explanation": (
            "哥哥 буквально означает «старший брат». "
            "Однако в разговорной речи так могут обращаться "
            "к парню или молодому мужчине, который "
            "не является родственником говорящего. "
            "Оттенок обращения зависит от ситуации: "
            "оно может звучать дружелюбно, ласково "
            "или даже кокетливо. "
            "В данном контексте «милый» — возможная "
            "адаптация ласкового обращения, а не "
            "универсальный перевод 哥哥. "
            "В других ситуациях оно может означать "
            "«старший брат» или использоваться "
            "как дружеское обращение."
        ),
        "wrong_reactions": [
            (
                "«Братан»? Стажёр, она с ним флиртует, "
                "а не зовёт разгружать грузовик."
            ),
            (
                "Нет, они не родственники. "
                "И, судя по её интонации, "
                "семейное воссоединение здесь не планируется."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "我给你打电话。",
        "pinyin": "Wǒ gěi nǐ dǎ diànhuà.",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Коллега говорит это стажёру после совещания. "
            "Стажёр бледнеет."
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "给",
                "pinyin": "gěi",
                "meaning": (
                    "давать; здесь указывает, "
                    "кому адресовано действие"
                ),
                "hint_visible": True,
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; тебе",
                "hint_visible": True,
            },
            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": (
                    "бить; ударять; также входит "
                    "в состав многих устойчивых сочетаний"
                ),
                "hint_visible": True,
            },
            {
                "word": "电话",
                "pinyin": "diànhuà",
                "meaning": "телефон; телефонный звонок",
                "hint_visible": True,
            },
            {
                "word": "打电话",
                "pinyin": "dǎ diànhuà",
                "meaning": "звонить по телефону",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я разобью тебе телефон.",
            "Я позвоню тебе.",
            "Я ударю тебя телефоном.",
        ],
        "correct_index": 1,
        "explanation": (
            "打电话 — устойчивое сочетание "
            "со значением «звонить по телефону». "
            "Хотя 打 может означать «бить», "
            "в данном выражении переводить "
            "его буквально нельзя. "
            "Предлог 给 указывает, кому звонят. "
            "Поэтому естественный перевод — "
            "«Я позвоню тебе»."
        ),
        "wrong_reactions": [
            (
                "Стажёр, ты пересмотрел криминальных сериалов? "
                "Никому не нужен твой бедный Xiaomi."
            ),
            "",
            (
                "Стажёр, вряд ли коллега хочет "
                "отправить тебя в травмпункт."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "他打字很快。",
        "pinyin": "Tā dǎzì hěn kuài.",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Господин Ли оценивает навыки нового сотрудника "
            "и оставляет комментарий в его характеристике."
        ),
        "words": [
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": (
                    "бить; ударять; выполнять "
                    "некоторые действия"
                ),
                "hint_visible": True,
            },
            {
                "word": "字",
                "pinyin": "zì",
                "meaning": "иероглиф; письменный знак",
                "hint_visible": True,
            },
            {
                "word": "很",
                "pinyin": "hěn",
                "meaning": "очень; показатель степени",
                "hint_visible": True,
            },
            {
                "word": "快",
                "pinyin": "kuài",
                "meaning": "быстрый; быстро",
                "hint_visible": True,
            },
            {
                "word": "打字",
                "pinyin": "dǎzì",
                "meaning": (
                    "печатать; набирать текст "
                    "на клавиатуре"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он очень быстро пишет от руки.",
            "Он очень быстро набирает текст.",
            "Он быстро исправляет ошибки в тексте.",
        ],
        "correct_index": 1,
        "explanation": (
            "打字 означает «печатать», "
            "«набирать текст на клавиатуре». "
            "Несмотря на буквальные значения "
            "отдельных иероглифов, "
            "здесь не говорится ни о рукописном письме, "
            "ни об исправлении ошибок. "
            "Поэтому 他打字很快 — "
            "«Он очень быстро набирает текст»."
        ),
        "wrong_reactions": [
            (
                "Стажёр, ты видишь у него ручку? "
                "Он уже десять минут стучит по клавиатуре."
            ),
            "",
            (
                "Быстро печатать и быстро исправлять ошибки — "
                "не одно и то же. "
                "Поверь моему профессиональному опыту."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "不关你屁事儿！",
        "pinyin": "Bù guān nǐ pì shìr!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр настойчиво расспрашивает коллегу "
            "о его личной жизни. Коллега раздражается "
            "и отвечает: 不关你屁事儿！"
        ),
        "prompt": "Как лучше передать тон этой реплики?",
        "words": [
            {
                "word": "不",
                "pinyin": "bù",
                "meaning": "не; отрицание",
                "hint_visible": True,
            },
            {
                "word": "关",
                "pinyin": "guān",
                "meaning": (
                    "касаться; иметь отношение; "
                    "также закрывать"
                ),
                "hint_visible": True,
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; тебя",
                "hint_visible": True,
            },
            {
                "word": "屁",
                "pinyin": "pì",
                "meaning": (
                    "пук; в некоторых разговорных "
                    "выражениях усиливает грубость"
                ),
                "hint_visible": True,
            },
            {
                "word": "事儿",
                "pinyin": "shìr",
                "meaning": "дело; вопрос; ситуация",
                "hint_visible": True,
            },
            {
                "word": "不关你屁事儿",
                "pinyin": "bù guān nǐ pì shìr",
                "meaning": (
                    "грубое «Не твоё дело!», "
                    "«Тебя это не касается!»"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Меня не касается, кто здесь пустил ветры!",
            "Не твоё дело, не лезь!",
            "Это не входит в твои обязанности!",
        ],
        "correct_index": 1,
        "explanation": (
            "不关你屁事儿 — грубый и раздражённый "
            "способ сказать «Не твоё дело!». "
            "По смыслу выражение близко к 不关你的事, "
            "но 屁 делает его заметно резче. "
            "Первый вариант ошибочно воспринимает 屁 буквально "
            "и полностью искажает смысл высказывания. "
            "Третий превращает грубый отказ обсуждать "
            "личную тему в деловое разграничение обязанностей. "
        ),
        "wrong_reactions": [
            (
                "Стажёр, я даже не хочу знать, "
                "каким образом ты пришёл к этому выводу. "
                "Но теперь мне придётся проветрить кабинет."
            ),
            "",
            (
                "Это не обсуждение должностных обязанностей. "
                "Человек тебя довольно грубо послал. "
                "Хотя я начинаю понимать почему."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "算了，不用了。",
        "pinyin": "Suàn le, bú yòng le.",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Господин Ли долго ждёт, пока стажёр "
            "найдёт нужный документ. Наконец он "
            "вздыхает и говорит: 算了，不用了。"
        ),
        "words": [
            {
                "word": "算",
                "pinyin": "suàn",
                "meaning": "считать; вычислять",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": (
                    "частица; здесь входит "
                    "в устойчивое выражение 算了"
                ),
                "hint_visible": True,
            },
            {
                "word": "不用",
                "pinyin": "bú yòng",
                "meaning": "не нужно; нет необходимости",
                "hint_visible": True,
            },
            {
                "word": "算了",
                "pinyin": "suàn le",
                "meaning": (
                    "ладно, забудь; оставь; "
                    "неважно; ну и ладно"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Ладно, забудь. Уже не нужно.",
            "Как же я от тебя устал. Уже не нужно",
            "Давай пока отложим это на потом. Я хочу отдохнуть.",
        ],
        "correct_index": 0,
        "explanation": (
            "算了 в разговорной речи часто означает "
            "«ладно, забудь», «оставь», «ну и ладно». "
            "Здесь господин Ли отказывается "
            "от дальнейших поисков документа. "
            "Первый вариант передаёт эту мысль. "
            "Второй ошибочно добавляет более личную реплику, "
            "а третий — предложение отложить дело "
            "на потом, которого в оригинале нет."
        ),
        "wrong_reactions": [
            "",
            (
                "Уже не нужно, стажёр. "
                "Но от тебя я не устал. "
                "Ты же учишься."
            ),
            (
                "Отложим это на потом? "
                "Нет, стажёр. Я пытаюсь прекратить "
                "эти мучения, а не перенести их на другой день."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "我只是开个玩笑。",
        "pinyin": "Wǒ zhǐshì kāi ge wánxiào.",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Коллега говорит стажёру, что господин Ли "
            "собирается закрыть весь отдел. "
            "Стажёр пугается, и коллега сразу "
            "объясняет: 我只是开个玩笑。"
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "只是",
                "pinyin": "zhǐshì",
                "meaning": "только; всего лишь",
                "hint_visible": True,
            },
            {
                "word": "开",
                "pinyin": "kāi",
                "meaning": "открывать; начинать",
                "hint_visible": True,
            },
            {
                "word": "个",
                "pinyin": "ge",
                "meaning": "универсальное счётное слово",
                "hint_visible": True,
            },
            {
                "word": "玩笑",
                "pinyin": "wánxiào",
                "meaning": "шутка",
                "hint_visible": True,
            },
            {
                "word": "开玩笑",
                "pinyin": "kāi wánxiào",
                "meaning": "шутить; говорить несерьёзно",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я просто так ляпнул.",
            "Я всего лишь пошутил.",
            "Я всего лишь предположил.",
        ],
        "correct_index": 1,
        "explanation": (
            "开玩笑 означает «шутить». "
            "Фраза 我只是开个玩笑 в этой ситуации "
            "передаёт мысль «Я всего лишь пошутил». "
            "Первый вариант добавляет"
            "ненамеренность сказанного "
            "которого в оригинале нет. "
            "Третий добавляет оттенок предположения, "
            "который в оригинале отсутствует."
        ),
        "wrong_reactions": [
            (
                "Похоже, у твоего коллеги действительно "
                "особое чувство юмора. "
                "Но он подумал, прежде чем так пошутить."
            ),
            "",
            (
                "Предположил? У него совсем мало работы "
                "что ли?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "我真的受不了了！",
        "pinyin": "Wǒ zhēn de shòu bu liǎo le!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Господин Ли третий час проверяет переводы "
            "стажёра. После очередной ошибки "
            "он закрывает глаза и говорит: "
            "我真的受不了了！"
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "真的",
                "pinyin": "zhēn de",
                "meaning": "действительно; правда",
                "hint_visible": True,
            },
            {
                "word": "受",
                "pinyin": "shòu",
                "meaning": "терпеть; переносить; испытывать",
                "hint_visible": True,
            },
            {
                "word": "不了",
                "pinyin": "bu liǎo",
                "meaning": (
                    "после глагола указывает "
                    "на невозможность выполнить "
                    "или выдержать действие"
                ),
                "hint_visible": True,
            },
            {
                "word": "受不了",
                "pinyin": "shòu bu liǎo",
                "meaning": (
                    "не выдерживать; не мочь терпеть"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я правда больше не могу это терпеть!",
            "Небеса, одолжите мне терпения!",
            "Я увольняюсь!",
        ],
        "correct_index": 0,
        "explanation": (
            "受不了 означает «не выдерживать», "
            "«не мочь терпеть». Конструкция 不了 после глагола "
            "указывает здесь на невозможность продолжать "
            "терпеть ситуацию. Финальная 了 подчёркивает "
            "изменение состояния: терпение закончилось. "
            "Поэтому наиболее точный перевод — "
            "«Я правда больше не могу это терпеть!». "
            "Второй вариант ошибочно предполагает, что "
            "господин Ли хочет получить терпения "
            "от небес."
            "Третий вариант передаёт желание уволиться, "
            "которого нет в оригинале."
        ),
        "wrong_reactions": [
            "",
            (
                "Стажёр, с терпением небеса мне "
                "вряд ли помогут."
            ),
            (
                "Увольняюсь? "
                "По-твоему я настолько драматичен?"
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "长颈鹿太高！",
        "pinyin": "Chángjǐnglù tài gāo!",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Посетитель смотрит на животное в зоопарке.",
        "words": [
            {
                "word": "长",
                "pinyin": "cháng",
                "meaning": "длинный",
                "hint_visible": True,
            },
            {
                "word": "颈",
                "pinyin": "jǐng",
                "meaning": "шея",
                "hint_visible": True,
            },
            {
                "word": "鹿",
                "pinyin": "lù",
                "meaning": "олень",
                "hint_visible": True,
            },
            {
                "word": "太",
                "pinyin": "tài",
                "meaning": "слишком; очень (в зависимости от контекста)",
                "hint_visible": False,
            },
            {
                "word": "高",
                "pinyin": "gāo",
                "meaning": "высокий",
                "hint_visible": False,
            },
            {
                "word": "长颈鹿",
                "pinyin": "chángjǐnglù",
                "meaning": "жираф (буквально «длинношеий олень»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "У жирафа слишком длинная шея!",
            "Жираф слишком высокий!",
            "Жираф выше остальных животных!",
        ],
        "correct_index": 1,
        "explanation": (
            "长颈鹿 означает «жираф», а 太高 — «слишком высокий». "
            "Первый вариант ошибочно превращает название животного "
            "в описание его шеи. Третий добавляет сравнение "
            "с другими животными, которого нет в оригинале."
        ),
        "wrong_reactions": [
            "Шея у него действительно длинная. Но никто о ней не спрашивал.",
            "",
            "А остальных животных ты измерял, стажёр?",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "袋鼠呢？",
        "pinyin": "Dàishǔ ne?",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Посетитель ищет животное в зоопарке.",
        "words": [
            {
                "word": "袋",
                "pinyin": "dài",
                "meaning": "мешок; сумка",
                "hint_visible": True,
            },
            {
                "word": "鼠",
                "pinyin": "shǔ",
                "meaning": "мышь; крыса",
                "hint_visible": True,
            },
            {
                "word": "呢",
                "pinyin": "ne",
                "meaning": "частица, которая позволяет переспросить о чём-либо или узнать, где кто-то находится",
                "hint_visible": True,
            },
            {
                "word": "袋鼠",
                "pinyin": "dàishǔ",
                "meaning": "кенгуру (буквально «сумчатая мышь»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "А где опоссумы?",
            "А где кенгуру?",
            "А где выдры?",
        ],
        "correct_index": 1,
        "explanation": (
            "袋鼠 означает «кенгуру» (буквально «сумчатая мышь»). "
            "Частица 呢 позволяет переспросить о ком-то или о чём-то, "
            "а в контексте поиска может подразумевать вопрос о местонахождении. "
            "Поэтому здесь естественный перевод — «А где кенгуру?». "
            "В остальных вариантах добавляются названия животных, "
            "которых нет в оригинале. "
            "负鼠(fùshǔ) — это опоссум, "
            "а 水獭 (shuǐtǎ) — это выдра."
        ),
        "wrong_reactions": [
            "Вопрос был не об опоссумах, стажёр.",
            "",
            "Стажёр, спросили не про выдр. Будь внимательнее. "
            "И выучи наконец названия животных.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "别看河马了，他害羞。",
        "pinyin": "Bié kàn hémǎ le, tā hàixiū.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Животное в зоопарке прячется от посетителей.",
        "words": [
            {
                "word": "别……了",
                "pinyin": "bié... le",
                "meaning": "перестань(те) что-либо делать; больше не...",
                "hint_visible": True,
            },
            {
                "word": "看",
                "pinyin": "kàn",
                "meaning": "смотреть; читать",
                "hint_visible": True,
            },
            {
                "word": "河",
                "pinyin": "hé",
                "meaning": "река",
                "hint_visible": True,
            },
            {
                "word": "马",
                "pinyin": "mǎ",
                "meaning": "лошадь",
                "hint_visible": True,
            },
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "河马",
                "pinyin": "hémǎ",
                "meaning": "бегемот (буквально «речная лошадь»)",
                "hint_visible": False,
            },
            {
                "word": "害羞",
                "pinyin": "hàixiū",
                "meaning": "стесняться; смущаться; быть застенчивым",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Не смотри на бегемота, он боится.",
            "Не смотри на бегемота, он спит.",
            "Не смотри на бегемота, он стесняется.",
        ],
        "correct_index": 2,
        "explanation": (
            "害羞 — это «стесняться». "
            "Поэтому верный перевод: «Не смотри на бегемота, он стесняется.» "
            "Остальные варианты придают бегемоту качества, которых нет в исходной фразе."
        ),
        "wrong_reactions": [
            "Боюсь я, стажёр. Когда смотрю на твой перевод.",
            "Бегемот сейчас вопросительно смотрит на тебя и на экскурсию.",
            ""
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "这儿没有企鹅。",
        "pinyin": "Zhèr méiyǒu qì'é.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Посетитель ошибся павильоном.",
        "words": [
            {
                "word": "这儿",
                "pinyin": "zhèr",
                "meaning": "здесь",
                "hint_visible": True,
            },
            {
                "word": "没有",
                "pinyin": "méiyǒu",
                "meaning": "нет; отсутствовать; не иметь",
                "hint_visible": True,
            },
            {
                "word": "企",
                "pinyin": "qǐ",
                "meaning": "вставать на цыпочки; ожидать",
                "hint_visible": True,
            },
            {
                "word": "鹅",
                "pinyin": "é",
                "meaning": "гусь",
                "hint_visible": True,
            },
            {
                "word": "企鹅",
                "pinyin": "qǐ'é",
                "meaning": "пингвин",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Здесь нет цапель.",
            "Здесь нет пингвинов.",
            "Здесь нет эму.",
        ],
        "correct_index": 1,
        "explanation": (
            "企鹅 означает «пингвин». Буквальный разбор по отдельным "
            "иероглифам не даёт нормального русского названия животного."
            "鹭 (lù) — «цапля» "
            "и 鸸鹋 (érmiáo) — «эму»."
        ),
        "wrong_reactions": [
            "Цапли выглядят не так, стажёр.",
            "",
            "Эму тут есть. В другом вольере. Не разочаровывай туристов.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "海豚非常好看。",
        "pinyin": "Hǎitún fēicháng hǎokàn.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Посетитель любуется животным в морском вольере.",
        "words": [
            {
                "word": "海",
                "pinyin": "hǎi",
                "meaning": "море",
                "hint_visible": True,
            },
            {
                "word": "豚",
                "pinyin": "tún",
                "meaning": "поросёнок; свинья",
                "hint_visible": True,
            },
            {
                "word": "非常",
                "pinyin": "fēicháng",
                "meaning": "очень; чрезвычайно",
                "hint_visible": True,
            },
            {
                "word": "好看",
                "pinyin": "hǎokàn",
                "meaning": "красивый; приятный на вид",
                "hint_visible": True,
            },
            {
                "word": "海豚",
                "pinyin": "hǎitún",
                "meaning": "дельфин (буквально «морская свинья»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Дельфин очень красивый.",
            "Косатка очень хорошо выглядит.",
            "Акула производит впечатление.",
        ],
        "correct_index": 0,
        "explanation": (
            "海豚 означает «дельфин», буквально «морская свинья». "
            "Поэтому правильный перевод — «Дельфин очень красивый». "
            "Не путайте с 虎鲸 (hǔjīng) — «косатка» "
            "и 鲨鱼 (shāyú) — «акула»."
        ),
        "wrong_reactions": [
            "",
            "Тебе стоит проверить зрение, стажёр.",
            "Дельфин не снимался в фильме «Челюсти».",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "熊猫很懒。",
        "pinyin": "Xióngmāo hěn lǎn.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Животное в зоопарке лежит и отказывается вставать.",
        "words": [
            {
                "word": "熊",
                "pinyin": "xióng",
                "meaning": "медведь",
                "hint_visible": True,
            },
            {
                "word": "猫",
                "pinyin": "māo",
                "meaning": "кошка",
                "hint_visible": True,
            },
            {
                "word": "很",
                "pinyin": "hěn",
                "meaning": "очень; служит связкой перед прилагательным",
                "hint_visible": True,
            },
            {
                "word": "熊猫",
                "pinyin": "xióngmāo",
                "meaning": "панда (буквально «медведь-кошка»)",
                "hint_visible": False,
            },
            {
                "word": "懒",
                "pinyin": "lǎn",
                "meaning": "ленивый",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Панда очень грустная.",
            "Панда очень ленивая.",
            "Панда очень толстая.",
        ],
        "correct_index": 1,
        "explanation": (
            "熊猫 означает «панда», буквально «медведь-кошка». "
            "懒 — «ленивый». "
            "Поэтому правильный перевод — «Панда очень ленивая». "
            "В оригинале ничего не говорится о грусти или полноте животного."
        ),
        "wrong_reactions": [
            "Поверь мне, эта панда счастливее всех нас вместе взятых.",
            "",
            "Да, толстая, но лень ей не из-за толщины.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "火鸡跑了！",
        "pinyin": "Huǒjī pǎo le!",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Птица в зоопарке сбежала из вольера.",
        "words": [
            {
                "word": "火",
                "pinyin": "huǒ",
                "meaning": "огонь",
                "hint_visible": True,
            },
            {
                "word": "鸡",
                "pinyin": "jī",
                "meaning": "курица; домашняя птица",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, указывающая здесь на изменение ситуации",
                "hint_visible": True,
            },
            {
                "word": "火鸡",
                "pinyin": "huǒjī",
                "meaning": "индейка (буквально «огненная курица»)",
                "hint_visible": False,
            },
            {
                "word": "跑",
                "pinyin": "pǎo",
                "meaning": "бежать; бегать; убегать",
                "hint_visible": False,
            },
            {
                "word": "跑了",
                "pinyin": "pǎo le",
                "meaning": "убежала; сбежала",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Феникс улетел!",
            "Индейка исчезла!",
            "Индейка убежала!",
        ],
        "correct_index": 2,
        "explanation": (
            "火鸡 означает «индейка», буквально «огненная курица». "
            "跑 — «бегать; бежать», а 跑了 в данном контексте "
            "означает, что птица убежала. "
            "Поэтому правильный перевод — «Индейка убежала!». "
            "В оригинале не говорится, что она загадочно исчезла. "
            "Кроме того, феникс в китайском это 凤凰 (fènghuáng)."
        ),
        "wrong_reactions": [
            "Фениксов тут нет. Мы не в Цзянху.",
            "Это не детектив, стажёр. Или я похож на Эркюля Пуаро?",
            ""
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "海象怎么那么胖？",
        "pinyin": "Hǎixiàng zěnme nàme pàng?",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Посетитель удивляется размеру морского животного в зоопарке.",
        "words": [
            {
                "word": "海",
                "pinyin": "hǎi",
                "meaning": "море",
                "hint_visible": True,
            },
            {
                "word": "象",
                "pinyin": "xiàng",
                "meaning": "слон",
                "hint_visible": True,
            },
            {
                "word": "怎么",
                "pinyin": "zěnme",
                "meaning": "как; почему (в вопросах и выражениях удивления)",
                "hint_visible": True,
            },
            {
                "word": "那么",
                "pinyin": "nàme",
                "meaning": "настолько; такой",
                "hint_visible": True,
            },
            {
                "word": "胖",
                "pinyin": "pàng",
                "meaning": "толстый; полный",
                "hint_visible": True,
            },
            {
                "word": "海象",
                "pinyin": "hǎixiàng",
                "meaning": "морж (буквально «морской слон»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Почему морской слон такой толстый?",
            "Почему морж такой толстый?",
            "Почему морской лев такой толстый?",
        ],
        "correct_index": 1,
        "explanation": (
            "海象 означает «морж», хотя буквально "
            "состоит из иероглифов «море» и «слон». "
            "Морской слон по-китайски — 象海豹 (xiànghǎibào), "
            "а морской лев — 海狮 (hǎishī). "
            "Поэтому правильный перевод — «Почему морж такой толстый?». "
            "Выражение 怎么那么 здесь передаёт удивление говорящего."
        ),
        "wrong_reactions": [
            "Это морж. Но морскому слону сейчас тоже обидно.",
            "",
            "Морской лев просил передать, что его не звали.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "墙上有一只壁虎！",
        "pinyin": "Qiáng shang yǒu yì zhī bìhǔ!",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Посетитель замечает животное "
            "на стене павильона и зовёт сотрудника зоопарка."
        ),
        "words": [
            {
                "word": "墙上",
                "pinyin": "qiáng shang",
                "meaning": "на стене",
                "hint_visible": True,
            },
            {
                "word": "有",
                "pinyin": "yǒu",
                "meaning": "есть; имеется; находится",
                "hint_visible": True,
            },
            {
                "word": "一只",
                "pinyin": "yì zhī",
                "meaning": (
                    "один; счётное слово 只 "
                    "используют со многими животными"
                ),
                "hint_visible": True,
            },
            {
                "word": "壁",
                "pinyin": "bì",
                "meaning": "стена; стенка",
                "hint_visible": True,
            },
            {
                "word": "虎",
                "pinyin": "hǔ",
                "meaning": "тигр",
                "hint_visible": True,
            },
            {
                "word": "壁虎",
                "pinyin": "bìhǔ",
                "meaning": "геккон",
                "hint_visible": False,
            },
        ],
        "answers": [
            "На стене сидит маленький тигр!",
            "На стене геккон!",
            "Возле стены заметили тигровую ящерицу!",
        ],
        "correct_index": 1,
        "explanation": (
            "壁虎 означает «геккон». "
            "Иероглифы 壁 («стена») и 虎 («тигр») "
            "могут подтолкнуть к буквальному переводу "
            "«настенный тигр», но это название ящерицы. "
            "Третий вариант тоже неточен: "
            "он заменяет геккона неопределённой "
            "«тигровой ящерицей» и переносит животное "
            "со стены куда-то рядом с ней. "
            "В оригинале говорится, что геккон "
            "находится прямо на стене."
        ),
        "wrong_reactions": [
            (
                "Тигр?! На стене?! "
                "Стажёр, если ты увидишь тигра, "
                "спокойно сидящего на стене, "
                "пожалуйста, сначала вызови ветеринара. "
                "А потом уже меня."
            ),
            "",
            (
                "«Тигровая ящерица»? "
                "Стажёр, мы переводим название животного, "
                "а не придумываем новый вид для научного журнала."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "无尾熊正在睡觉。",
        "pinyin": "Wúwěixióng zhèngzài shuìjiào.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Посетитель читает описание животного "
            "в австралийском павильоне зоопарка."
        ),
        "words": [
            {
                "word": "无",
                "pinyin": "wú",
                "meaning": "не иметь; отсутствие; без",
                "hint_visible": True,
            },
            {
                "word": "尾",
                "pinyin": "wěi",
                "meaning": "хвост",
                "hint_visible": True,
            },
            {
                "word": "熊",
                "pinyin": "xióng",
                "meaning": "медведь",
                "hint_visible": True,
            },
            {
                "word": "正在",
                "pinyin": "zhèngzài",
                "meaning": (
                    "указывает на действие, "
                    "происходящее сейчас"
                ),
                "hint_visible": True,
            },
            {
                "word": "睡觉",
                "pinyin": "shuìjiào",
                "meaning": "спать",
                "hint_visible": True,
            },
            {
                "word": "无尾熊",
                "pinyin": "wúwěixióng",
                "meaning": (
                    "коала; название, распространённое "
                    "в тайваньском китайском"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Вомбат спит.",
            "Коала спит.",
            "Утконос спит.",
        ],
        "correct_index": 1,
        "explanation": (
            "无尾熊 означает «коала», "
            "хотя буквально иероглифы можно разобрать "
            "как «медведь без хвоста». "
            "Однако коала не относится к медведям: "
            "это сумчатое животное. "
            "Название 无尾熊 особенно распространено "
            "в тайваньском китайском. "
            "В материковом Китае чаще говорят "
            "考拉 (kǎolā) или 树袋熊 (shùdàixióng). "
            "Поэтому правильный перевод — «Коала спит»."
            "Вомбат по-китайски — 袋熊 (dàixióng), "
            "а утконос — 鸭嘴兽 (yāzuǐshòu). "
        ),
        "wrong_reactions": [
            (
                "Стажёр, я понимаю, что название "
                "звучит подозрительно. "
                "Но коала — не вомбат. "
                "Даже если она очень старается им казаться."
            ),
            "",
            (
                "Утконос?! "
                "Стажёр, ты сейчас серьёзно предполагаешь, "
                "что существуют утконосы без клюва?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "小心！这里有海胆。",
        "pinyin": "Xiǎoxīn! Zhèlǐ yǒu hǎidǎn.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Сотрудник у морского аквариума предупреждает "
            "посетителя, который собирается опустить "
            "руку в открытый резервуар."
        ),
        "words": [
            {
                "word": "小心",
                "pinyin": "xiǎoxīn",
                "meaning": "осторожно; будь осторожен",
                "hint_visible": True,
            },
            {
                "word": "这里",
                "pinyin": "zhèlǐ",
                "meaning": "здесь",
                "hint_visible": True,
            },
            {
                "word": "有",
                "pinyin": "yǒu",
                "meaning": "есть; имеется",
                "hint_visible": True,
            },
            {
                "word": "海",
                "pinyin": "hǎi",
                "meaning": "море; морской",
                "hint_visible": True,
            },
            {
                "word": "胆",
                "pinyin": "dǎn",
                "meaning": (
                    "желчный пузырь; смелость, "
                    "храбрость в некоторых сочетаниях"
                ),
                "hint_visible": True,
            },
            {
                "word": "海胆",
                "pinyin": "hǎidǎn",
                "meaning": "морской ёж",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Осторожно! Здесь морские огурцы.",
            "Осторожно! Здесь морские ежи.",
            "Осторожно! Здесь морские звёзды.",
        ],
        "correct_index": 1,
        "explanation": (
            "海胆 означает «морской ёж». "
            "Хотя 胆 встречается в словах, связанных "
            "со смелостью, здесь нельзя переводить "
            "название животного по отдельным иероглифам. "
            "Морской огурец — это 海參 (hǎishēn), "
            "а морская звезда — 海星 (hǎixīng). "
        ),
        "wrong_reactions": [
            (
                "Морские огурцы более вытянутые, стажёр."
            ),
            "",
            (
                "Морские звёзды выглядят не так. "
                "Похоже, мне нужно будет оплатить тебе "
                "курс по биологии."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "松鼠在吃花生。",
        "pinyin": "Sōngshǔ zài chī huāshēng.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Сотрудник зоопарка рассказывает "
            "посетителям, чем занято небольшое животное."
        ),
        "words": [
            {
                "word": "松",
                "pinyin": "sōng",
                "meaning": "сосна",
                "hint_visible": True,
            },
            {
                "word": "鼠",
                "pinyin": "shǔ",
                "meaning": "мышь; крыса; грызун",
                "hint_visible": True,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "показатель действия, происходящего сейчас",
                "hint_visible": True,
            },
            {
                "word": "吃",
                "pinyin": "chī",
                "meaning": "есть; кушать",
                "hint_visible": True,
            },
            {
                "word": "花生",
                "pinyin": "huāshēng",
                "meaning": "арахис",
                "hint_visible": True,
            },
            {
                "word": "松鼠",
                "pinyin": "sōngshǔ",
                "meaning": "белка",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Сосновая мышь ест арахис.",
            "Белка ест арахис.",
            "Бурундук ест арахис.",
        ],
        "correct_index": 1,
        "explanation": (
            "松鼠 (sōngshǔ) означает «белка». "
            "Хотя 松 — это «сосна», а 鼠 — «мышь» "
            "или «грызун», вместе они образуют "
            "название животного. "
            "在吃 указывает, что белка ест арахис "
            "прямо сейчас. "
            "Первый вариант буквально переводит "
            "название животного, а третий подменяет "
            "белку бурундуком. "
            "Бурундук — это 花鼠 (huāshǔ)."
        ),
        "wrong_reactions": [
            (
                "Сосновая мышь?! "
                "Стажёр, я не просил тебя "
                "придумывать новое животное. "
                "Хотя звучит так, будто оно "
                "сейчас потребует отдельный вольер."
            ),
            "",
            (
                "Стажёр, это всё-таки белка. "
                "Бурундуки полосатые."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "这只龙虾的钳子很大。",
        "pinyin": "Zhè zhī lóngxiā de qiánzi hěn dà.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Сотрудник морского аквариума показывает "
            "посетителям крупного ракообразного."
        ),
        "words": [
            {
                "word": "这只",
                "pinyin": "zhè zhī",
                "meaning": "этот; эта (о животном)",
                "hint_visible": True,
            },
            {
                "word": "龙",
                "pinyin": "lóng",
                "meaning": "дракон",
                "hint_visible": True,
            },
            {
                "word": "虾",
                "pinyin": "xiā",
                "meaning": "креветка; ракообразное",
                "hint_visible": True,
            },
            {
                "word": "的",
                "pinyin": "de",
                "meaning": (
                    "частица, связывающая "
                    "определение с существительным"
                ),
                "hint_visible": True,
            },
            {
                "word": "钳子",
                "pinyin": "qiánzi",
                "meaning": "клешни; щипцы",
                "hint_visible": True,
            },
            {
                "word": "很大",
                "pinyin": "hěn dà",
                "meaning": "очень большой; крупный",
                "hint_visible": True,
            },
            {
                "word": "龙虾",
                "pinyin": "lóngxiā",
                "meaning": (
                    "омар; лобстер; более широкое "
                    "название некоторых ракообразных"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "У этой драконьей креветки огромные клешни.",
            "У этого омара большие клешни.",
            "У этого краба большие клешни.",
        ],
        "correct_index": 1,
        "explanation": (
            "龙虾 в данном контексте "
            "означает «омар» или «лобстер». "
            "Хотя 龙 — «дракон», а 虾 — «креветка», "
            "переводить название буквально "
            "как «драконья креветка» не нужно. "
            "龙虾 может использоваться и в более "
            "широких названиях ракообразных, "
            "поэтому точный перевод зависит от вида. "
            "Здесь речь идёт об омаре с крупными клешнями. "
            "Третий вариант ошибочно заменяет его крабом."
        ),
        "wrong_reactions": [
            (
                "Драконья креветка? "
                "Стажёр, это аквариум, а не фэнтези. "
                "Пожалуйста, не говори посетителям, "
                "что это заколдованный сын императора."
            ),
            "",
            (
                "Краб?! Стажёр, у этих животных "
                "даже строение тела разное. "
                "И я очень надеюсь, что ты не предложишь "
                "поменять их названия местами."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "别碰刺猬，它身上有很多刺！",
        "pinyin": "Bié pèng cìwei, tā shēnshang yǒu hěn duō cì!",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Сотрудник зоопарка предупреждает ребёнка, "
            "который протягивает руку к небольшому "
            "колючему животному."
        ),
        "words": [
            {
                "word": "别",
                "pinyin": "bié",
                "meaning": "не; не делай чего-либо",
                "hint_visible": True,
            },
            {
                "word": "碰",
                "pinyin": "pèng",
                "meaning": "трогать; прикасаться",
                "hint_visible": True,
            },
            {
                "word": "刺",
                "pinyin": "cì",
                "meaning": "колючка; шип; колоть",
                "hint_visible": True,
            },
            {
                "word": "猬",
                "pinyin": "wei",
                "meaning": "компонент слова 刺猬 — «ёж»",
                "hint_visible": True,
            },
            {
                "word": "身上",
                "pinyin": "shēnshang",
                "meaning": "на теле; на себе",
                "hint_visible": True,
            },
            {
                "word": "很多",
                "pinyin": "hěn duō",
                "meaning": "очень много",
                "hint_visible": True,
            },
            {
                "word": "刺猬",
                "pinyin": "cìwei",
                "meaning": "ёж",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Не трогай дикобраза, у него очень много иголок!",
            "Не трогай ежа, у него много колючек!",
            "Не трогай ежа, он кусается!",
        ],
        "correct_index": 1,
        "explanation": (
            "刺猬 означает «ёж», "
            "а дикобраз по-китайски — 豪猪 (háozhū). "
            "刺 — это «колючка» или «шип». "
            "Поэтому наиболее точный перевод — "
            "«Не трогай ежа, у него много колючек!». "
            "Первый вариант ошибочно заменяет ежа "
            "дикобразом. Третий правильно определяет "
            "животное, но заменяет сообщение о наличии "
            "колючек предположением о том, "
            "что ёж может укусить ребёнка."
        ),
        "wrong_reactions": [
            (
                "Дикобраз?! Стажёр, это ёж. "
                "Не все обладатели колючек "
                "приходятся друг другу родственниками. "
                "По крайней мере, настолько близкими."
            ),
            "",
            (
                "Если ты увидишь кусающегося ежа, "
                "зови сотрудника зоопарка. Или ежиного психолога."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "树懒一天睡很长时间。",
        "pinyin": "Shùlǎn yì tiān shuì hěn cháng shíjiān.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": (
            "Экскурсовод рассказывает посетителям "
            "о привычках животного, которое "
            "почти всё время проводит на деревьях."
        ),
        "words": [
            {
                "word": "树",
                "pinyin": "shù",
                "meaning": "дерево",
                "hint_visible": True,
            },
            {
                "word": "懒",
                "pinyin": "lǎn",
                "meaning": "ленивый; лениться",
                "hint_visible": True,
            },
            {
                "word": "一天",
                "pinyin": "yì tiān",
                "meaning": "один день; за день",
                "hint_visible": True,
            },
            {
                "word": "睡",
                "pinyin": "shuì",
                "meaning": "спать",
                "hint_visible": True,
            },
            {
                "word": "很长时间",
                "pinyin": "hěn cháng shíjiān",
                "meaning": "очень долго; длительное время",
                "hint_visible": True,
            },
            {
                "word": "树懒",
                "pinyin": "shùlǎn",
                "meaning": "ленивец",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Ленивое дерево спит большую часть дня.",
            "Ленивец каждый день спит подолгу.",
            "Ленивец целыми днями не слезает с дерева.",
        ],
        "correct_index": 1,
        "explanation": (
            "树懒 означает «ленивец», "
            "хотя отдельные иероглифы 树 и 懒 "
            "могут вызвать ассоциацию "
            "с «ленивым деревом». "
            "В выражении 一天睡很长时间 говорится, "
            "что животное ежедневно подолгу спит. "
            "Первый вариант ошибочно понимает "
            "название животного буквально "
            "и дополнительно усиливает длительность сна. "
            "Третий вариант заменяет сон "
            "нахождением на дереве, хотя в оригинале "
            "об этом ничего не сообщается."
        ),
        "wrong_reactions": [
            (
                "Ленивое дерево?! "
                "Стажёр, я не специалист по ботанике, "
                "но деревья, насколько мне известно, "
                "не ленятся. "
                "Хотя... я бы хотел стать таким деревом."
            ),
            "",
            (
                "Он действительно любит висеть на деревьях. "
                "Но речь шла о сне, стажёр. "
                "И знаешь, я начинаю завидовать "
                "этому животному всё сильнее."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "新的冰箱呢？",
        "pinyin": "Xīn de bīngxiāng ne?",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Привезли бытовую технику.",
        "words": [
            {
                "word": "新",
                "pinyin": "xīn",
                "meaning": "новый",
                "hint_visible": True,
            },
            {
                "word": "的",
                "pinyin": "de",
                "meaning": "частица, связывающая определение с существительным",
                "hint_visible": True,
            },
            {
                "word": "冰",
                "pinyin": "bīng",
                "meaning": "лёд",
                "hint_visible": True,
            },
            {
                "word": "箱",
                "pinyin": "xiāng",
                "meaning": "ящик; коробка",
                "hint_visible": True,
            },
            {
                "word": "呢",
                "pinyin": "ne",
                "meaning": "вопросительная частица; здесь помогает спросить, где что-либо находится",
                "hint_visible": True,
            },
            {
                "word": "冰箱",
                "pinyin": "bīngxiāng",
                "meaning": "холодильник (буквально «ледяной ящик»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Где новая кофемашина?",
            "Где новая микроволновка?",
            "Где новый холодильник?",
        ],
        "correct_index": 2,
        "explanation": (
            "冰箱 означает «холодильник», буквально «ледяной ящик». "
            "新的 — «новый», где 的 связывает определение с существительным. "
            "В контексте доставки 呢 помогает спросить, где находится предмет. "
            "Поэтому правильный перевод — «Где новый холодильник?». "
            "咖啡机 (kāfēijī) — «кофемашина», "
            "а 微波炉 (wēibōlú) — «микроволновка»."
        ),
        "wrong_reactions": [
            "Кофемашина будет от слова «кофе», не от слова «лёд».",
            "Зачем тебе понадобилась микроволновка? Клиенту колбасу класть некуда.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "微波炉怎么这么热？",
        "pinyin": "Wēibōlú zěnme zhème rè?",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "Мальчик заходит на кухню, замечает "
            "что-то необычное и удивлённо зовёт маму."
        ),
        "words": [
            {
                "word": "微",
                "pinyin": "wēi",
                "meaning": "маленький; микро-",
                "hint_visible": True,
            },
            {
                "word": "波",
                "pinyin": "bō",
                "meaning": "волна",
                "hint_visible": True,
            },
            {
                "word": "炉",
                "pinyin": "lú",
                "meaning": "печь; плита",
                "hint_visible": True,
            },
            {
                "word": "怎么",
                "pinyin": "zěnme",
                "meaning": "как; почему",
                "hint_visible": True,
            },
            {
                "word": "这么",
                "pinyin": "zhème",
                "meaning": "так; настолько",
                "hint_visible": True,
            },
            {
                "word": "热",
                "pinyin": "rè",
                "meaning": "горячий; жаркий",
                "hint_visible": False,
            },
            {
                "word": "微波炉",
                "pinyin": "wēibōlú",
                "meaning": "микроволновая печь; микроволновка",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Почему микроволновка такая горячая?",
            "Почему микроволновка такая грязная?",
            "Почему микроволновка такая шумная?",
        ],
        "correct_index": 0,
        "explanation": (
            "微波炉 означает «микроволновка», "
            "а 热 — «горячий». "
            "Конструкция 怎么这么 выражает удивление: "
            "«Почему такая...?». "
            "Поэтому наиболее точный перевод — "
            "«Почему микроволновка такая горячая?». "
            "脏 (zāng) — «грязная», "
            "а 吵 (chǎo) — «шумная»."
        ),
        "wrong_reactions": [
            "",
            "Чистота микроволновки здесь вообще ни при чём. Мы температуру обсуждаем.",
            (
                "Стажёр, мальчик удивляется, что микроволновка горячая. "
                "Не нужно превращать её во взлетающую ракету."
            )
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "孩子在睡觉，别开吸尘器！",
        "pinyin": "Háizi zài shuìjiào, bié kāi xīchénqì!",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Жена говорит мужу, глядя на спящего ребёнка.",
        "words": [
            {
                "word": "孩子",
                "pinyin": "háizi",
                "meaning": "ребёнок",
                "hint_visible": False,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "показатель действия, происходящего сейчас",
                "hint_visible": True,
            },
            {
                "word": "睡觉",
                "pinyin": "shuìjiào",
                "meaning": "спать",
                "hint_visible": True,
            },
            {
                "word": "别",
                "pinyin": "bié",
                "meaning": "не (в запретах и просьбах)",
                "hint_visible": True,
            },
            {
                "word": "开",
                "pinyin": "kāi",
                "meaning": "открывать; включать",
                "hint_visible": True,
            },
            {
                "word": "吸",
                "pinyin": "xī",
                "meaning": "всасывать; втягивать",
                "hint_visible": True,
            },
            {
                "word": "尘",
                "pinyin": "chén",
                "meaning": "пыль",
                "hint_visible": True,
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
                "hint_visible": True,
            },
            {
                "word": "吸尘器",
                "pinyin": "xīchénqì",
                "meaning": "пылесос (буквально «устройство для всасывания пыли»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Мальчик спит, не включай пылесос!",
            "Ребёнок спит, не включай пылесос!",
            "Девочка спит, не включай пылесос!",
        ],
        "correct_index": 1,
        "explanation": (
            "吸尘器 означает «пылесос»: 吸 — «всасывать», "
            "尘 — «пыль», 器 — «устройство». "
            "Здесь 别开 означает «не включай», "
            "поэтому правильный перевод — «Ребёнок спит, не включай пылесос!»"
            "女孩子 (nǚháizi) — «девочка», "
            "а 男孩子 (nánháizi) — «мальчик»."
        ),
        "wrong_reactions": [
            "Тут речь не о мальчике, стажёр.",
            "",
            (
                "Эх, стажёр. Похоже, отпуск тебе нужен не меньше, чем мне. "
                "Забыл слово 孩子？",
            )
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "洗衣机太吵了！",
        "pinyin": "Xǐyījī tài chǎo le!",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Девушка жалуется парню.",
        "words": [
            {
                "word": "洗",
                "pinyin": "xǐ",
                "meaning": "мыть; стирать",
                "hint_visible": True,
            },
            {
                "word": "衣",
                "pinyin": "yī",
                "meaning": "одежда",
                "hint_visible": True,
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат",
                "hint_visible": True,
            },
            {
                "word": "太……了",
                "pinyin": "tài... le",
                "meaning": "слишком; чересчур (выражает высокую степень признака)",
                "hint_visible": True,
            },
            {
                "word": "吵",
                "pinyin": "chǎo",
                "meaning": "шумный; громкий",
                "hint_visible": True,
            },
            {
                "word": "洗衣机",
                "pinyin": "xǐyījī",
                "meaning": "стиральная машина (буквально «машина для стирки одежды»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Стиральная машина слишком шумная!",
            "Пылесос слишком громкий!",
            "Соседи шумят!",
        ],
        "correct_index": 0,
        "explanation": (
            "洗衣机 означает «стиральная машина»: 洗 — «стирать», "
            "衣 — «одежда», 机 — «машина; аппарат». "
            "Поэтому правильный перевод — «Стиральная машина слишком шумная!»."
            "吸尘器 (xīchénqì) — «пылесос», "
            "а 邻居 (línjū) — «соседи»."
        ),
        "wrong_reactions": [
            "",
            "Я думал, с пылесосом мы уже разобрались.",
            "Откуда в этом предложении взялись соседи?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "空调有问题吧？",
        "pinyin": "Kōngtiáo yǒu wèntí ba?",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Господин Ли выглядит подозрительно бледным и говорит это стажёру.",
        "words": [
            {
                "word": "空",
                "pinyin": "kōng",
                "meaning": "воздух; пустой",
                "hint_visible": True,
            },
            {
                "word": "调",
                "pinyin": "tiáo",
                "meaning": "регулировать; настраивать",
                "hint_visible": True,
            },
            {
                "word": "有问题",
                "pinyin": "yǒu wèntí",
                "meaning": "есть проблема; что-то не так",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица предположения или уточнения",
                "hint_visible": True,
            },
            {
                "word": "空调",
                "pinyin": "kōngtiáo",
                "meaning": "кондиционер; сокращение от 空气调节",
                "hint_visible": False,
            },
        ],
        "answers": [
            "С компьютером, наверное, что-то не так?",
            "С феном, наверное, что-то не так?",
            "С кондиционером, наверное, что-то не так?"
        ],
        "correct_index": 2,
        "explanation": (
            "空调 означает «кондиционер», а 有问题 — «что-то не так». "
            "Частица 吧 здесь выражает предположение. "
            "Поэтому наиболее подходящий перевод — "
            "«С кондиционером, наверное, что-то не так?»."
            "电脑 (diànnǎo) — «компьютер», "
            "а 吹风机 (chuīfēngjī) — «фен»."
        ),
        "wrong_reactions": [
            "Компьютер у нас цел. Ты не видишь пот на моём лице?",
            "В нашем офисе нет фена, стажёр.",
            ""
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "吹风机在哪儿？",
        "pinyin": "Chuīfēngjī zài nǎr?",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Девушка из другого отдела ищет бытовой прибор и спрашивает подругу.",
        "words": [
            {
                "word": "吹",
                "pinyin": "chuī",
                "meaning": "дуть; выдувать",
                "hint_visible": False,
            },
            {
                "word": "风",
                "pinyin": "fēng",
                "meaning": "ветер",
                "hint_visible": False,
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат; устройство",
                "hint_visible": False,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "находиться; быть расположенным",
                "hint_visible": True,
            },
            {
                "word": "哪儿",
                "pinyin": "nǎr",
                "meaning": "где; куда (в зависимости от конструкции)",
                "hint_visible": True,
            },
            {
                "word": "吹风机",
                "pinyin": "chuīfēngjī",
                "meaning": "фен (буквально «устройство, выдувающее воздух»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Где мыло?",
            "Где фен?",
            "Где расчёска?",
        ],
        "correct_index": 1,
        "explanation": (
            "吹风机 означает «фен». "
            "吹 — «дуть», 风 — «ветер», а 机 — "
            "«машина» или «устройство». "
            "Вместе эти иероглифы образуют название "
            "прибора, который выдувает воздух. "
            "Поэтому 吹风机在哪儿？ означает «Где фен?». "
            "肥皂 (féizào) — «компьютер», "
            "а 梳子 (shūzi) — «фен»."
        ),
        "wrong_reactions": [
            "Мыло она бы искала в туалете, стажёр.",
            "",
            "Ты не слышал, что делиться расчёсками негигиенично?!",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "你可以用打印机。",
        "pinyin": "Nǐ kěyǐ yòng dǎyìnjī.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Стажёр вопросительно смотрит на прибор в офисе. Господин Ли вздыхает.",
        "words": [
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты",
                "hint_visible": True,
            },
            {
                "word": "可以",
                "pinyin": "kěyǐ",
                "meaning": "можно; мочь; иметь разрешение",
                "hint_visible": True,
            },
            {
                "word": "用",
                "pinyin": "yòng",
                "meaning": "использовать; пользоваться",
                "hint_visible": False,
            },
            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": "бить; ударять; выполнять действие",
                "hint_visible": True,
            },
            {
                "word": "印",
                "pinyin": "yìn",
                "meaning": "печатать; отпечаток",
                "hint_visible": True,
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат; устройство",
                "hint_visible": True,
            },
            {
                "word": "打印机",
                "pinyin": "dǎyìnjī",
                "meaning": "принтер (буквально «устройство для печати»)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Ты можешь воспользоваться сканером.",
            "Ты можешь взять печать.",
            "Ты можешь воспользоваться принтером.",
        ],
        "correct_index": 2,
        "explanation": (
            "打印机 — это принтер. "
            "В этой ситуации лучше всего сказать: "
            "«Ты можешь воспользоваться принтером.» "
            "Сканер — это 扫描仪 (sǎomiáoyí). "
            "Печать — это 印章 (yìnzhāng)."
        ),
        "wrong_reactions": [
            "Я говорю не о сканере, стажёр.",
            (
                "Думаешь, что я подпущу тебя к ремонту принтера?! ",
                "Размечтался!"
            ),
            ""
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "我的充电器丢了。",
        "pinyin": "Wǒ de chōngdiànqì diū le.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": "Девушка из соседнего отдела плачет, потому что потеряла электрический прибор.",
        "words": [
            {
                "word": "我的",
                "pinyin": "wǒ de",
                "meaning": "мой; моя; моё",
                "hint_visible": True,
            },
            {
                "word": "充",
                "pinyin": "chōng",
                "meaning": "наполнять; заряжать",
                "hint_visible": False,
            },
            {
                "word": "电",
                "pinyin": "diàn",
                "meaning": "электричество",
                "hint_visible": True,
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
                "hint_visible": True,
            },
            {
                "word": "丢了",
                "pinyin": "diū le",
                "meaning": "потерялся; пропал; потерять",
                "hint_visible": True,
            },
            {
                "word": "充电器",
                "pinyin": "chōngdiànqì",
                "meaning": "зарядное устройство; зарядка",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я потеряла зарядку.",
            "Я потеряла ручной вентилятор.",
            "Я потеряла телефон.",
        ],
        "correct_index": 0,
        "explanation": (
            "充电器 — это «зарядка». "
            "В этой ситуации лучше всего подходит: "
            "«Я потеряла зарядку.»"
            "随身风扇 (suíshēn fēngshàn) — «ручной вентилятор», "
            "а 手机 (shǒujī) — «телефон»."
        ),
        "wrong_reactions": [
            "",
            "Если бы ей было жарко, то она бы просто села под кондиционером.",
            "Если бы она потеряла телефон, она бы плакала куда больше.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "遥控器在哪儿？",
        "pinyin": "Yáokòngqì zài nǎr?",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "Господин Ли сидит на диванчике в комнате отдыха и"
            "не может найти нужную ему вещь."
        ),
        "words": [
            {
                "word": "遥",
                "pinyin": "yáo",
                "meaning": "далёкий; удалённый",
                "hint_visible": True,
            },
            {
                "word": "控",
                "pinyin": "kòng",
                "meaning": "контролировать; управлять",
                "hint_visible": True,
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
                "hint_visible": True,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "находиться; располагаться",
                "hint_visible": True,
            },
            {
                "word": "哪儿",
                "pinyin": "nǎr",
                "meaning": "где",
                "hint_visible": False,
            },
            {
                "word": "遥控器",
                "pinyin": "yáokòngqì",
                "meaning": "пульт дистанционного управления",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Где пульт?",
            "Где ключи от машины?",
            "Где кошелёк?",
        ],
        "correct_index": 0,
        "explanation": (
            "遥控器 означает "
            "«пульт дистанционного управления». "
            "遥 — «далёкий», 控 — «управлять», "
            "器 — «устройство». "
            "Слово обозначает прибор для управления "
            "другой техникой на расстоянии. "
            "在那儿 — «где». "
            "В данном контексте господин Ли ищет "
            "пульт от телевизора. "
            "Про ключи от машины или кошелёк "
            "здесь речи не идёт."
            "汽车钥匙 (qìchē yàoshi) — «ключ от машины», "
            "а 钱包 (qiánbāo) — «кошелёк»."
        ),
        "wrong_reactions": [
            "",
            (
                "Ключи от машины?!"
                "Стажёр, я просто хочу включить телевизор, а не "
                "сбежать домой."
            ),
            (
                "Зачем мне кошелёк? "
                "Это вы, молодёжь, предпочитаете снэки из автомата."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "这个电饭煲坏了。",
        "pinyin": "Zhège diànfànbāo huài le.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "Сотрудник жалуется на неисправный прибор "
            "в офисной кухне. Господину Ли поручили "
            "передать сообщение администрации."
        ),
        "words": [
            {
                "word": "这个",
                "pinyin": "zhège",
                "meaning": "этот; эта; это",
                "hint_visible": True,
            },
            {
                "word": "电",
                "pinyin": "diàn",
                "meaning": "электричество; электрический",
                "hint_visible": True,
            },
            {
                "word": "饭",
                "pinyin": "fàn",
                "meaning": "рис в готовом виде; еда",
                "hint_visible": True,
            },
            {
                "word": "煲",
                "pinyin": "bāo",
                "meaning": (
                    "варить или тушить в специальной посуде; "
                    "кастрюля для такой готовки"
                ),
                "hint_visible": True,
            },
            {
                "word": "坏了",
                "pinyin": "huài le",
                "meaning": "сломался; вышел из строя",
                "hint_visible": True,
            },
            {
                "word": "电饭煲",
                "pinyin": "diànfànbāo",
                "meaning": "электрическая рисоварка",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Эта мультиварка сломалась.",
            "Эта микроволновая печь сломалась.",
            "Эта рисоварка сломалась.",
        ],
        "correct_index": 2,
        "explanation": (
            "电饭煲 означает "
            "«электрическая рисоварка». "
            "电 — «электричество», 饭 — «рис» "
            "или «еда», а 煲 связано с приготовлением "
            "пищи в специальной посуде. "
            "Первый вариант ошибочно "
            "заменяет рисоварку мультиваркой"
            "А второй — микроволновой печью. "
            "坏了 здесь означает, что прибор сломался."
            "多功能电饭煲 (duōgōngnéng diànfànbāo) — «мультиварка», "
            "а 微波炉 (wēibōlú) — «микроволновая печь»."
        ),
        "wrong_reactions": [
            (
                "Тебе не кажется, что будь это мультиварка, мы готовили бы "
                "не только один рис?"
            ),
            (
                "Микроволновка?! "
                "Стажёр, мы уже разбирали 微波炉. "
                "Почему у тебя такая дырявая память?"
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "扫地机器人又撞到椅子了！",
        "pinyin": "Sǎodì jīqìrén yòu zhuàngdào yǐzi le!",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "В офисе установили новый прибор для уборки. "
            "Господин Ли наблюдает за его работой "
            "и недовольно комментирует происходящее."
        ),
        "words": [
            {
                "word": "扫",
                "pinyin": "sǎo",
                "meaning": "подметать; мести",
                "hint_visible": True,
            },
            {
                "word": "地",
                "pinyin": "dì",
                "meaning": "земля; пол",
                "hint_visible": True,
            },
            {
                "word": "机器人",
                "pinyin": "jīqìrén",
                "meaning": "робот",
                "hint_visible": True,
            },
            {
                "word": "又",
                "pinyin": "yòu",
                "meaning": "снова; опять",
                "hint_visible": True,
            },
            {
                "word": "撞到",
                "pinyin": "zhuàngdào",
                "meaning": "столкнуться с чем-либо; врезаться",
                "hint_visible": True,
            },
            {
                "word": "椅子",
                "pinyin": "yǐzi",
                "meaning": "стул",
                "hint_visible": True,
            },
            {
                "word": "扫地机器人",
                "pinyin": "sǎodì jīqìrén",
                "meaning": "робот-пылесос",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Робот-уборщик опять сломал стул!",
            "Робот-пылесос снова врезался в стул!",
            "Робот-уборщик опять сломался!",
        ],
        "correct_index": 1,
        "explanation": (
            "扫地机器人 — "
            "робот-пылесос. 扫地 означает "
            "«подметать пол», а 机器人 — «робот». "
            "撞到椅子 означает «врезаться в стул». "
            "Первый вариант ошибочно добавляет, "
            "что стул был сломан: в оригинале "
            "говорится только о столкновении. "
            "Третий заменяет «врезался в стул» "
            "«на сломался», "
            "又 показывает, что это произошло снова."
        ),
        "wrong_reactions": [
            (
                "Сломал стул?! "
                "Стажёр, он пока только врезался. "
                "Не нужно записывать на него ущерб, "
                "который он ещё не успел причинить."
            ),
            "",
            (
                "Да не сломался он! "
                "Хотя, признаюсь, у него и у нашего отдела "
                "есть одна общая черта: "
                "оба регулярно врезаются в препятствия."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "我的充电宝没电了！",
        "pinyin": "Wǒ de chōngdiànbǎo méi diàn le!",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "Коллега собирается в командировку "
            "и с раздражением проверяет свои вещи. "
            "Он произносит эту фразу."
        ),
        "words": [
            {
                "word": "我的",
                "pinyin": "wǒ de",
                "meaning": "мой; моя; моё",
                "hint_visible": True,
            },
            {
                "word": "充",
                "pinyin": "chōng",
                "meaning": "заряжать; наполнять",
                "hint_visible": False,
            },
            {
                "word": "电",
                "pinyin": "diàn",
                "meaning": "электричество",
                "hint_visible": True,
            },
            {
                "word": "宝",
                "pinyin": "bǎo",
                "meaning": "сокровище; драгоценность",
                "hint_visible": True,
            },
            {
                "word": "没电了",
                "pinyin": "méi diàn le",
                "meaning": "разрядился; закончился заряд",
                "hint_visible": True,
            },
            {
                "word": "充电宝",
                "pinyin": "chōngdiànbǎo",
                "meaning": "пауэрбанк; внешний аккумулятор",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Мой телефон разрядился!",
            "У моего зарядного устройства сломался кабель!",
            "Мой пауэрбанк разрядился!",
        ],
        "correct_index": 2,
        "explanation": (
            "充电宝 означает "
            "«пауэрбанк», или «внешний аккумулятор». "
            "Хотя 宝 переводится как «сокровище», "
            "в этом сочетании речь идёт "
            "об устройстве для зарядки электроники. "
            "没电了 означает, что заряд закончился. "
            "Первый вариант буквально ошибочно называет телефон. "
            "Второй добавляет поломку кабеля, "
            "о которой в оригинале ничего нет."
            "充电器 (chōngdiànqì) — «зарядник», "
            "а 手机 (shǒujī) — «телефон»."
        ),
        "wrong_reactions": [
            (
                "Ну... раздражение это объясняет, но "
                "充电宝 это всё-таки не телефон."
            ),
            (
                "Кабель? Никто не говорил о кабеле. "
                "У человека просто разрядился аккумулятор. "
                "Не нужно заодно ломать ему остальные вещи."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "我想买一个空气炸锅。",
        "pinyin": "Wǒ xiǎng mǎi yí ge kōngqì zhàguō.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "Покупатель приходит в магазин техники "
            "и объясняет продавцу, какой кухонный "
            "прибор он хочет приобрести."
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "想",
                "pinyin": "xiǎng",
                "meaning": "хотеть; намереваться",
                "hint_visible": True,
            },
            {
                "word": "买",
                "pinyin": "mǎi",
                "meaning": "покупать",
                "hint_visible": True,
            },
            {
                "word": "一个",
                "pinyin": "yí ge",
                "meaning": "один; одну штуку",
                "hint_visible": True,
            },
            {
                "word": "空气",
                "pinyin": "kōngqì",
                "meaning": "воздух",
                "hint_visible": True,
            },
            {
                "word": "炸",
                "pinyin": "zhà",
                "meaning": "жарить во фритюре; обжаривать",
                "hint_visible": True,
            },
            {
                "word": "锅",
                "pinyin": "guō",
                "meaning": "кастрюля; котёл; сковорода",
                "hint_visible": True,
            },
            {
                "word": "空气炸锅",
                "pinyin": "kōngqì zhàguō",
                "meaning": "аэрофритюрница; аэрогриль",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я хочу купить кастрюлю для жарки воздуха.",
            "Я хочу купить обычную фритюрницу для масла.",
            "Я хочу купить аэрогриль.",
        ],
        "correct_index": 2,
        "explanation": (
            "空气炸锅 (kōngqì zhàguō) — "
            "аэрофритюрница, которую в русском языке "
            "часто называют аэрогрилем. "
            "空气 означает «воздух», 炸 — «жарить», "
            "锅 — «кастрюля» или «сковорода». "
            "Название связано с приготовлением еды "
            "потоками горячего воздуха. "
            "Первый вариант буквально разбирает "
            "название и создаёт впечатление, "
            "что жарят сам воздух. "
            "Второй ошибочно заменяет прибор "
            "обычной масляной фритюрницей."
        ),
        "wrong_reactions": [
            (
                "Жарить воздух?! "
                "Стажёр, если покупатель хочет "
                "пожарить воздух, пусть сначала "
                "объяснит, с каким гарниром "
                "он собирается его подавать."
            ),
            (
                "Обычную фритюрницу? "
                "Стажёр, здесь принцип приготовления другой. "
                "Пожалуйста, не повышай покупателю "
                "холестерин."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "热水器坏了，今天没热水。",
        "pinyin": "Rèshuǐqì huài le, jīntiān méi rèshuǐ.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "В гостинице гость выходит из ванной комнаты и "
            "жалуется на неисправность. "
            "Администратор передаёт "
            "сообщение технической службе."
        ),
        "words": [
            {
                "word": "热",
                "pinyin": "rè",
                "meaning": "горячий; нагревать",
                "hint_visible": True,
            },
            {
                "word": "水",
                "pinyin": "shuǐ",
                "meaning": "вода",
                "hint_visible": True,
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
                "hint_visible": True,
            },
            {
                "word": "坏了",
                "pinyin": "huài le",
                "meaning": "сломался; вышел из строя",
                "hint_visible": True,
            },
            {
                "word": "今天",
                "pinyin": "jīntiān",
                "meaning": "сегодня",
                "hint_visible": True,
            },
            {
                "word": "没",
                "pinyin": "méi",
                "meaning": "нет; отсутствует",
                "hint_visible": True,
            },
            {
                "word": "热水器",
                "pinyin": "rèshuǐqì",
                "meaning": "водонагреватель",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Электрический чайник сломался, сегодня нет кипятка.",
            "Водонагреватель сломался, сегодня нет горячей воды.",
            "Водонагреватель перегрелся, сегодня вода слишком горячая.",
        ],
        "correct_index": 1,
        "explanation": (
            "热水器 (rèshuǐqì) означает «водонагреватель». "
            "热 — «горячий», 水 — «вода», 器 — «прибор». "
            "В гостиничном контексте речь идёт "
            "об устройстве, обеспечивающем горячую воду. "
            "Первый вариант ошибочно заменяет "
            "водонагреватель электрическим чайником, "
            "а горячую воду — кипятком. "
            "Третий вариант добавляет перегрев "
            "и противоположную проблему: "
            "в оригинале горячей воды вообще нет."
        ),
        "wrong_reactions": [
            (
                "Чайник?! Стажёр, гость вряд ли "
                "готовит чай в ванной. "
                "Или ты думаешь, он собирался "
                "устроить чаепитие на унитазе?!"
            ),
            "",
            (
                "Слишком горячая вода?! "
                "Стажёр, у человека вообще нет горячей воды. "
                "Если ты отправишь сантехника устранять "
                "перегрев, я боюсь представить результат."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "办公室太干燥了，打开加湿器吧。",
        "pinyin": "Bàngōngshì tài gānzào le, dǎkāi jiāshīqì ba.",
        "level": "beginner",
        "category": "appliances",
        "pack": "appliances",
        "context": (
            "В офисе постоянно работает кондиционер. "
            "Один из сотрудников жалуется на качество воздуха "
            "и предлагает воспользоваться прибором."
        ),
        "words": [
            {
                "word": "办公室",
                "pinyin": "bàngōngshì",
                "meaning": "офис; рабочий кабинет",
                "hint_visible": True,
            },
            {
                "word": "太……了",
                "pinyin": "tài... le",
                "meaning": "слишком; чересчур",
                "hint_visible": True,
            },
            {
                "word": "干燥",
                "pinyin": "gānzào",
                "meaning": "сухой; пересушенный",
                "hint_visible": False,
            },
            {
                "word": "打开",
                "pinyin": "dǎkāi",
                "meaning": "открывать; включать",
                "hint_visible": True,
            },
            {
                "word": "加",
                "pinyin": "jiā",
                "meaning": "добавлять; увеличивать",
                "hint_visible": True,
            },
            {
                "word": "湿",
                "pinyin": "shī",
                "meaning": "влажный; сырой",
                "hint_visible": False,
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица, смягчающая предложение или просьбу",
                "hint_visible": True,
            },
            {
                "word": "加湿器",
                "pinyin": "jiāshīqì",
                "meaning": "увлажнитель воздуха",
                "hint_visible": False,
            },
        ],
        "answers": [
            "В офисе слишком сухо, давай включим увлажнитель воздуха.",
            "В офисе слишком влажно, давай включим осушитель воздуха.",
            "В офисе слишком сухо, давай включим очиститель воздуха.",
        ],
        "correct_index": 0,
        "explanation": (
            "加湿器 означает «увлажнитель воздуха». "
            "加 — «добавлять», 湿 — «влажный», "
            "器 — «прибор». "
            "干燥 означает «сухой», а 打开 "
            "в данном контексте — «включить». "
            "Поэтому сотрудник предлагает повысить "
            "влажность воздуха в офисе. "
            "Второй вариант меняет проблему "
            "на противоположную и путает 加湿器 "
            "с 除湿机 — осушителем. "
            "Третий ошибочно заменяет увлажнитель "
            "очистителем воздуха."
        ),
        "wrong_reactions": [
            "",
            (
                "Слишком влажно?! "
                "Стажёр, мы тут скоро превратимся "
                "в сухофрукты, а ты предлагаешь "
                "высушить воздух ещё сильнее. "
                "У тебя личная неприязнь к этому отделу?"
            ),
            (
                "Очиститель воздуха? "
                "Стажёр, пыль и сухость — разные проблемы. "
                "Хотя после твоих переводов "
                "я бы предпочёл очиститель сознания."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "哪里哪里。",
        "pinyin": "Nǎli nǎli.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Господин Ли хвалит работу сотрудницы из соседнего отдела. "
            "Она отвечает с улыбкой: 哪里哪里。"
        ),
        "words": [
            {
                "word": "哪里",
                "pinyin": "nǎli",
                "meaning": "где; куда",
                "hint_visible": True,
            },
            {
                "word": "哪里哪里",
                "pinyin": "nǎli nǎli",
                "meaning": "скромный ответ на похвалу: «Ну что вы!», «Что вы, преувеличиваете!»",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Спасибо, мне очень приятно!",
            "Ну что вы, преувеличиваете!",
            "Да, я тоже так считаю!",
        ],
        "correct_index": 1,
        "explanation": (
            "哪里哪里 — традиционный скромный ответ на похвалу. "
            "Говорящий не столько благодарит собеседника, сколько "
            "мягко преуменьшает собственные заслуги. "
            "Поэтому здесь лучше всего подходит "
            "«Ну что вы, преувеличиваете!»."
        ),
        "wrong_reactions": [
            "Поблагодарить можно. Но она явно решила поскромничать.",
            "",
            "Стажёр, она принимает комплимент или сама себя хвалит?",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "麻烦你了。",
        "pinyin": "Máfan nǐ le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
                    "Господин Ли попросил стажёра полить цветок. "
                    "Стажёр согласился, и господин Ли добавил: 麻烦你了。"
                ),
        "words": [
            {
                "word": "麻烦",
                "pinyin": "máfan",
                "meaning": "хлопоты; беспокойство; беспокоить",
                "hint_visible": True,
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; тебя",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, здесь завершающая реплику",
                "hint_visible": True,
            },
            {
                "word": "麻烦你了",
                "pinyin": "máfan nǐ le",
                "meaning": (
                    "вежливая формула признательности за доставленные хлопоты: "
                    "«Спасибо за помощь», «Извините за беспокойство» "
                    "(в зависимости от ситуации)"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Спасибо, что согласился помочь.",
            "Извини, что я тебе помешал.",
            "Не доставляй мне лишних хлопот.",
        ],
        "correct_index": 0,
        "explanation": (
            "麻烦你了 — вежливое выражение, которым "
            "признают, что обратились к человеку с просьбой "
            "или доставили ему хлопоты. "
            "Его можно использовать как до выполнения просьбы, "
            "так и после оказанной помощи. "
            "В этой ситуации стажёр согласился полить цветок, "
            "поэтому естественный перевод — "
            "«Спасибо, что согласился помочь». "
            "Господин Ли выражает признательность, "
            "а не просит стажёра перестать его беспокоить."
        ),
        "wrong_reactions": [
            "",
            (
                "Да, я попросил тебя об услуге, стажёр. "
                "Но я благодарю тебя за согласие помочь, "
                "а не извиняюсь за то, что попросил тебя полить этот хилый цветок."
            ),
            "Стажёр, я тебя попросил о помощи. Почему вдруг ты решил, что я запрещаю тебе меня беспокоить?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "辛苦了。",
        "pinyin": "Xīnkǔ le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "После очередного напряжённого рабочего дня "
            "господин Ли обращается к стажёру."
        ),
        "words": [
            {
                "word": "辛苦",
                "pinyin": "xīnkǔ",
                "meaning": "тяжёлый, утомительный (о труде); много трудиться",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, здесь завершающая высказывание",
                "hint_visible": True,
            },
            {
                "word": "辛苦了",
                "pinyin": "xīnkǔ le",
                "meaning": (
                    "формула признательности за приложенные усилия: "
                    "«Спасибо за работу!», «Ты хорошо потрудился!»"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Спасибо, что уделил мне время.",
            "Надеюсь, ты понимаешь, почему пришлось задержаться.",
            "Спасибо за работу.",
        ],
        "correct_index": 2,
        "explanation": (
            "辛苦了 — распространённая формула признательности "
            "за приложенные усилия. Ею благодарят человека "
            "за работу или отмечают, что он потрудился. "
            "В данном контексте естественный перевод — "
            "«Спасибо за работу»."
        ),
        "wrong_reactions": [
            (
                "За уделённое время? Стажёр, "
                "мы с тобой не на деловой встрече."
            ),
            (
                "Понимаешь? Я вообще-то хотел поблагодарить тебя, "
                "а не оправдываться за переработки."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "客气了。",
        "pinyin": "Kèqi le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "После короткого разговора девушка протягивает "
            "стажёру молочный чай. Он благодарит её."
        ),
        "words": [
            {
                "word": "客气",
                "pinyin": "kèqi",
                "meaning": "быть вежливым; церемониться",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, здесь подчёркивающая оценку ситуации",
                "hint_visible": True,
            },
            {
                "word": "客气了",
                "pinyin": "kèqi le",
                "meaning": (
                    "в ответ на благодарность: «Да не за что!», "
                    "«Ну что вы!», «Не стоит благодарности!»"
                ),
                "hint_visible": False,
            },
        ],
        "prompt": "Как лучше понять ответ девушки 客气了?",
            "answers": [
                "Она даёт понять, что благодарить её не обязательно.",
                "Она просит стажёра вести себя с ней менее официально.",
                "Она благодарит стажёра за его вежливость.",
            ],
        "correct_index": 0,
        "explanation": (
            "客气 означает «быть вежливым; церемониться». "
            "В ответ на благодарность 客气了 — дружелюбная формула, "
            "которой показывают, что благодарить необязательно: "
            "«Да не за что!», «Ну что вы!». "
            "Поэтому первый вариант лучше всего передаёт смысл реплики."
        ),
        "wrong_reactions": [
            "",
            (
                "Она не устанавливает новые правила общения, стажёр. "
                "Просто говорит, что благодарности излишни."
            ),
            (
                "Она не благодарит тебя за благодарность. "
                "Мы же не собираемся благодарить друг друга до завтра?"
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "慢走。",
        "pinyin": "Màn zǒu.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Гость собирается уходить. "
            "Хозяин провожает его до двери и говорит: 慢走。"
        ),
        "words": [
            {
                "word": "慢",
                "pinyin": "màn",
                "meaning": "медленный; медленно",
                "hint_visible": True,
            },
            {
                "word": "走",
                "pinyin": "zǒu",
                "meaning": "идти; уходить",
                "hint_visible": True,
            },
            {
                "word": "慢走",
                "pinyin": "màn zǒu",
                "meaning": (
                    "вежливая формула прощания с уходящим гостем: "
                    "«Счастливого пути!», «Берегите себя!», "
                    "«Всего доброго!»"
                ),
                "hint_visible": False,
            },
        ],
        "prompt": "Что означает 慢走 в этой ситуации?",
        "answers": [
            "Хозяин просит гостя идти медленнее.",
            "Хозяин вежливо прощается и желает осторожной дороги.",
            "Хозяин просит гостя пока не уходить.",
        ],
        "correct_index": 1,
        "explanation": (
            "慢走 буквально можно разобрать как «идите медленно». "
            "Но при прощании эта фраза выражает заботу о госте: "
            "по-русски уместно передать её как «счастливого пути», "
            "«берегите себя» или просто вежливое «до свидания»."
        ),
        "wrong_reactions": [
            (
                "Я не регулирую скорость передвижения гостей. "
                "Я с ними прощаюсь."
            ),
            "",
            (
                "Гость уже уходит. Не превращайте прощание "
                "в попытку удержать его в офисе."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "你吃饭了吗？",
        "pinyin": "Nǐ chīfàn le ma?",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Утром сосед встречает знакомого во дворе. "
            "Они обмениваются несколькими фразами, "
            "и сосед спрашивает: 你吃饭了吗？"
        ),
        "words": [
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; вы (неформальное обращение)",
                "hint_visible": True,
            },
            {
                "word": "吃饭",
                "pinyin": "chīfàn",
                "meaning": "есть; принимать пищу",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, здесь связанная с завершённостью действия",
                "hint_visible": True,
            },
            {
                "word": "吗",
                "pinyin": "ma",
                "meaning": "вопросительная частица",
                "hint_visible": True,
            },
            {
                "word": "你吃饭了吗",
                "pinyin": "nǐ chīfàn le ma",
                "meaning": (
                    "«Ты поел?»; в бытовом общении также может "
                    "служить проявлением внимания или способом начать разговор"
                ),
                "hint_visible": False,
            },
        ],
        "prompt": "Как правильно понять эту реплику?",
        "answers": [
            "Он интересуется, поел ли знакомый, и обязательно ждёт подробного ответа.",
            "Он спрашивает о еде, но вопрос также может служить проявлением внимания.",
            "Он предлагает знакомому вместе позавтракать.",
        ],
        "correct_index": 1,
        "explanation": (
            "你吃饭了吗？ буквально означает «Ты поел?». "
            "В повседневном китайском общении такой вопрос "
            "иногда служит способом проявить внимание или начать разговор. "
            "Однако он может быть и обычным вопросом о еде. "
            "Сам по себе он не означает приглашения поесть вместе."
        ),
        "wrong_reactions": [
            (
                "Подробного отчёта о завтраке никто не требовал. "
                "Хотя стажёр уже приготовил анкету."
            ),
            "",
            (
                "Стажёр, человек просто задал вопрос. "
                "Не бронируй столик раньше времени."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "不好意思，我来晚了。",
        "pinyin": "Bù hǎoyìsi, wǒ lái wǎn le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Сотрудница опаздывает на совещание. "
            "Войдя в переговорную, она обращается к коллегам."
        ),
        "words": [
            {
                "word": "不",
                "pinyin": "bù",
                "meaning": "не; отрицание",
                "hint_visible": True,
            },
            {
                "word": "好",
                "pinyin": "hǎo",
                "meaning": "хороший; хорошо",
                "hint_visible": True,
            },
            {
                "word": "意思",
                "pinyin": "yìsi",
                "meaning": "смысл; значение; интерес",
                "hint_visible": True,
            },
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "来晚了",
                "pinyin": "lái wǎn le",
                "meaning": "прийти поздно; опоздать",
                "hint_visible": True,
            },
            {
                "word": "不好意思",
                "pinyin": "bù hǎoyìsi",
                "meaning": (
                    "извините; мне неловко; "
                    "простите за беспокойство"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Извините, я потерялась.",
            "Извините, я опоздала.",
            "Извините, я пришла не туда",
        ],
        "correct_index": 1,
        "explanation": (
            "不好意思 часто используют "
            "для вежливого извинения или выражения "
            "неловкости. Несмотря на значения отдельных "
            "иероглифов, это не означает «неинтересно». "
            "Здесь сотрудница извиняется за опоздание. "
            "Первый вариант ошибочно утверждает, что "
            "сотрудница потерялась. "
            "Третий вариант утверждает, что сотрудница "
            "пришла не туда, хотя в оригинале "
            "таких слов нет."
        ),
        "wrong_reactions": [
            (
                "Потерялась?! "
                "Стажёр, она работает тут не первый год. "
                "Не пугай сотрудников."
            ),
            "",
            (
                "Стажёр, если бы она пришла не туда, "
                "она бы не назвала директора Вана. "
                "Будь внимательнее."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "吃什么？随便，你选吧。",
        "pinyin": "Chī shénme? Suíbiàn, nǐ xuǎn ba.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Двое коллег собираются пообедать. "
            "Один спрашивает другого, что тот "
            "хотел бы заказать. Коллега спокойно "
            "отвечает без явного раздражения."
        ),
        "words": [
            {
                "word": "吃",
                "pinyin": "chī",
                "meaning": "есть; кушать",
                "hint_visible": True,
            },
            {
                "word": "什么",
                "pinyin": "shénme",
                "meaning": "что; какой",
                "hint_visible": True,
            },
            {
                "word": "随便",
                "pinyin": "suíbiàn",
                "meaning": (
                    "как угодно; без разницы; "
                    "на твоё усмотрение; также небрежный"
                ),
                "hint_visible": False,
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты",
                "hint_visible": True,
            },
            {
                "word": "选",
                "pinyin": "xuǎn",
                "meaning": "выбирать",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица, смягчающая предложение",
                "hint_visible": True,
            },
        ],
        "answers": [
            "Что будем есть? Мне наплевать. Выбирай сам, как хочешь.",
            "Что будем есть? Мне без разницы, я буду только пить воду.",
            "Что будем есть? Мне без разницы, давай выберешь ты.",
        ],
        "correct_index": 2,
        "explanation": (
            "随便 может означать "
            "«как угодно», «без разницы», "
            "«на твоё усмотрение». "
            "В этой ситуации собеседник спокойно "
            "передаёт право выбора другому человеку. "
            "Первый вариант добавляет резкий, "
            "пренебрежительный оттенок, которого "
            "нет в заданном контексте. "
            "Второй ошибочно добавляет после 随便 "
            "желание выпить воды."
            "Однако само по себе 随便 не всегда "
            "звучит вежливо: многое зависит "
            "от интонации и ситуации."
        ),
        "wrong_reactions": [
            (
                "Стажёр, человек просто разрешил "
                "коллеге выбрать обед. "
                "Зачем ты превращаешь обычный разговор "
                "в начало семейной ссоры?"
            ),
            (
                "Если бы он хотел только пить воду, "
                "он бы не спросил «Что будем есть?»"
                "Всё-таки у людей есть логика. "
                "А теперь нелай-ка мне воды."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "谢谢你！——不客气。",
        "pinyin": "Xièxie nǐ! — Bú kèqi.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Господин Ли и его коллега заканчивают разговор "
            "после совместной работы над документами."
        ),
        "words": [
            {
                "word": "谢谢",
                "pinyin": "xièxie",
                "meaning": "спасибо; благодарить",
                "hint_visible": True,
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; тебя",
                "hint_visible": True,
            },
            {
                "word": "不",
                "pinyin": "bù",
                "meaning": "не; отрицание",
                "hint_visible": True,
            },
            {
                "word": "客气",
                "pinyin": "kèqi",
                "meaning": "быть вежливым; церемониться",
                "hint_visible": True,
            },
            {
                "word": "不客气",
                "pinyin": "bú kèqi",
                "meaning": "не за что; пожалуйста (в ответ на благодарность)",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Спасибо тебе! — Не за что.",
            "Спасибо тебе! — Не собираюсь быть вежливым.",
            "Спасибо тебе! — Не стоит церемониться, говори прямо.",
        ],
        "correct_index": 0,
        "explanation": (
            "不客气 — распространённый "
            "ответ на благодарность: «Не за что», "
            "«Пожалуйста». "
            "Хотя 客气 связано с вежливостью, "
            "выражение 不客气 в этой ситуации "
            "не означает отказ соблюдать правила "
            "вежливости. Говорящий показывает, "
            "что благодарить его необязательно. "
            "Третий вариант также искажает смысл: "
            "никто не отказывается от помощи."
        ),
        "wrong_reactions": [
            "",
            (
                "Не собираюсь быть вежливым?! "
                "Стажёр, почему после твоего перевода "
                "я опять выгляжу главным хамом отдела?"
            ),
            (
                "Говори прямо? Он и так только что сказал спасибо. "
                "Что ещё ты предлагаешь из него вытянуть?"
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "不好意思，借过一下。",
        "pinyin": "Bù hǎoyìsi, jièguò yíxià.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Господин Ли несёт большую коробку по офису "
            "и обращается к двум сотрудникам."
        ),
        "words": [
            {
                "word": "不好意思",
                "pinyin": "bù hǎoyìsi",
                "meaning": "извините; простите за беспокойство",
                "hint_visible": True,
            },
            {
                "word": "借",
                "pinyin": "jiè",
                "meaning": "одалживать; брать взаймы",
                "hint_visible": True,
            },
            {
                "word": "过",
                "pinyin": "guò",
                "meaning": "проходить; пересекать",
                "hint_visible": True,
            },
            {
                "word": "一下",
                "pinyin": "yíxià",
                "meaning": "немного; смягчает просьбу",
                "hint_visible": True,
            },
            {
                "word": "借过",
                "pinyin": "jièguò",
                "meaning": (
                    "разрешите пройти; пропустите, пожалуйста"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Извините, можно одолжить вашу коробку?",
            "Извините, разрешите пройти.",
            "Извините, можно пройти здесь позже?",
        ],
        "correct_index": 1,
        "explanation": (
            "借过 — вежливая просьба "
            "пропустить человека, который хочет пройти. "
            "Хотя 借 отдельно означает «одалживать», "
            "здесь речь не идёт о заимствовании вещей. "
            "一下 делает просьбу мягче. "
            "Поэтому наиболее естественный перевод — "
            "«Извините, разрешите пройти». "
            "Третий вариант ошибочно переносит "
            "просьбу на более позднее время."
        ),
        "wrong_reactions": [
            (
                "Одолжить коробку?! Какую?! "
                "Стажёр, она уже у меня в руках. "
                "Мне нужно пройти, а не открыть "
                "пункт сдачи картона."
            ),
            "",
            (
                "Позже? "
                "Стажёр, я уже стою в коридоре "
                "с этой коробкой. "
                "Ты предлагаешь мне дождаться пенсии?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "您的菜来了，请慢用。",
        "pinyin": "Nín de cài lái le, qǐng màn yòng.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Официант приносит гостю заказанное блюдо "
            "и вежливо обращается к нему."
        ),
        "words": [
            {
                "word": "您的",
                "pinyin": "nín de",
                "meaning": "ваш; ваша; ваше (вежливо)",
                "hint_visible": True,
            },
            {
                "word": "菜",
                "pinyin": "cài",
                "meaning": "блюдо; кушанье",
                "hint_visible": True,
            },
            {
                "word": "来了",
                "pinyin": "lái le",
                "meaning": "прибыло; принесли; вот и...",
                "hint_visible": True,
            },
            {
                "word": "请",
                "pinyin": "qǐng",
                "meaning": "пожалуйста; прошу",
                "hint_visible": True,
            },
            {
                "word": "慢",
                "pinyin": "màn",
                "meaning": "медленно; не спеша",
                "hint_visible": True,
            },
            {
                "word": "用",
                "pinyin": "yòng",
                "meaning": "использовать; употреблять",
                "hint_visible": True,
            },
            {
                "word": "请慢用",
                "pinyin": "qǐng màn yòng",
                "meaning": (
                    "приятного аппетита; угощайтесь; "
                    "кушайте на здоровье"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Ваш заказ готов, пожалуйста, ешьте помедленнее.",
            "Ваше блюдо принесли, пожалуйста, подождите немного.",
            "Ваше блюдо принесли, приятного аппетита!",
        ],
        "correct_index": 2,
        "explanation": (
            "请慢用 — "
            "вежливая формула, которую можно услышать "
            "при подаче еды. По-русски её естественно "
            "передать как «Приятного аппетита!» "
            "или «Угощайтесь!». "
            "Хотя 慢 означает «медленно», "
            "официант не требует от гостя "
            "уменьшить скорость еды. "
            "Третий вариант передаёт назначение "
            "этой фразы, а второй ошибочно "
            "добавляет просьбу подождать."
        ),
        "wrong_reactions": [
            (
                "Ешьте помедленнее?! "
                "Стажёр, человек пришёл пообедать, "
                "а не проходить контроль скорости "
                "пережёвывания пищи. "
                "Оставь его в покое!"
            ),
            (
                "Подождите? "
                "Стажёр, блюдо уже на столе. "
                "Ты хочешь, чтобы посетитель "
                "ждал, пока еда остынет?"
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "今天太晚了，改天再说吧。",
        "pinyin": "Jīntiān tài wǎn le, gǎitiān zài shuō ba.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Стажёр хочет обсудить с господином Ли "
            "новую идею перед самым окончанием "
            "рабочего дня. Господин Ли устало "
            "смотрит на часы и отвечает."
        ),
        "words": [
            {
                "word": "今天",
                "pinyin": "jīntiān",
                "meaning": "сегодня",
                "hint_visible": True,
            },
            {
                "word": "太……了",
                "pinyin": "tài... le",
                "meaning": "слишком; чересчур",
                "hint_visible": True,
            },
            {
                "word": "晚",
                "pinyin": "wǎn",
                "meaning": "поздний; поздно",
                "hint_visible": True,
            },
            {
                "word": "改天",
                "pinyin": "gǎitiān",
                "meaning": "в другой день; как-нибудь в другой раз",
                "hint_visible": False,
            },
            {
                "word": "再说",
                "pinyin": "zài shuō",
                "meaning": "поговорить позже; вернуться к разговору",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица, смягчающая предложение",
                "hint_visible": True,
            },
            {
                "word": "改天再说",
                "pinyin": "gǎitiān zài shuō",
                "meaning": "обсудим в другой день; поговорим позже",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Сегодня уже поздно, давай обсудим это в другой день.",
            "Сегодня уже поздно, давай обсудим это на следующей неделе.",
            "Сегодня уже поздно, давай обсудим это завтра.",
        ],
        "correct_index": 0,
        "explanation": (
            "改天再说 означает «поговорим в другой день» "
            "или «обсудим позже». "
            "改天 не указывает конкретную дату. "
            "В некоторых ситуациях эта фраза "
            "может быть способом уклониться "
            "от разговора, но сама по себе "
            "не означает окончательного отказа. "
            "Поэтому второй вариант слишком категоричен, "
            "а третий добавляет обещание "
            "обсудить вопрос именно завтра."
        ),
        "wrong_reactions": [
            "",
            (
                "На следующей неделе?! "
                "На следующей неделе я уже забуду "
                "об этом, стажёр."
            ),
            (
                "Завтра?! Я не называл дату. "
                "Стажёр, пожалуйста, не назначай мне "
                "совещания без моего согласия. "
                "У меня и так их слишком много."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "有空再联系吧。",
        "pinyin": "Yǒu kòng zài liánxì ba.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Двое бывших коллег случайно встретились "
            "после долгого перерыва. Они немного "
            "поговорили, но обоим пора по делам. "
            "Один из них произносит эту фразу."
        ),
        "words": [
            {
                "word": "有空",
                "pinyin": "yǒu kòng",
                "meaning": "иметь свободное время; быть свободным",
                "hint_visible": True,
            },
            {
                "word": "再",
                "pinyin": "zài",
                "meaning": "снова; ещё раз; позже",
                "hint_visible": True,
            },
            {
                "word": "联系",
                "pinyin": "liánxì",
                "meaning": "связываться; поддерживать связь",
                "hint_visible": True,
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица, смягчающая предложение",
                "hint_visible": True,
            },
            {
                "word": "有空再联系",
                "pinyin": "yǒu kòng zài liánxì",
                "meaning": "свяжемся, когда будет время",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я обязательно позвоню тебе завтра.",
            "Свяжемся ещё, когда будет время.",
            "Надеюсь, мы больше никогда не увидимся.",
        ],
        "correct_index": 1,
        "explanation": (
            "有空再联系 означает «свяжемся, "
            "когда будет свободное время». "
            "Это дружелюбное, но неконкретное "
            "предложение поддерживать связь. "
            "Оно не содержит обещания позвонить "
            "в определённый день. "
            "В зависимости от отношений и ситуации "
            "фраза может быть искренним предложением "
            "или просто вежливым завершением разговора. "
            "Однако сама по себе она не означает "
            "желания прекратить общение."
        ),
        "wrong_reactions": [
            (
                "Завтра?! Стажёр, человек даже не сказал, "
                "кто кому будет звонить. "
                "Откуда у тебя уже появился график звонков?"
            ),
            "",
            (
                "Больше никогда не увидимся?! "
                "Стажёр, они только что мило поговорили. "
                "Зачем ты решил устроить им "
                "драматическое расставание?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "您先请！",
        "pinyin": "Nín xiān qǐng!",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Господин Ли встречает пожилого посетителя "
            "у входа в офис."
        ),
        "words": [
            {
                "word": "您",
                "pinyin": "nín",
                "meaning": "Вы (вежливое обращение)",
                "hint_visible": True,
            },
            {
                "word": "先",
                "pinyin": "xiān",
                "meaning": "сначала; прежде; первым",
                "hint_visible": False,
            },
            {
                "word": "请",
                "pinyin": "qǐng",
                "meaning": "пожалуйста; прошу; приглашать",
                "hint_visible": True,
            },
            {
                "word": "您先请",
                "pinyin": "nín xiān qǐng",
                "meaning": "проходите первым; после вас",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Пожалуйста, сначала представьтесь.",
            "Прошу вас, подождите здесь немного.",
            "После вас! Проходите первым!",
        ],
        "correct_index": 2,
        "explanation": (
            "您 — вежливое обращение «Вы», 先 означает "
            "«сначала» или «первым», а 请 выражает "
            "вежливое приглашение. В данной ситуации "
            "говорящий пропускает посетителя вперёд: "
            "«После вас! Проходите первым!»."
        ),
        "wrong_reactions": [
            (
                "Представиться?! Стажёр, "
                "я встречаю посетителя, "
                "а не провожу собеседование "
                "на должность гостя."
            ),
            (
                "Подождать?! "
                "Стажёр, я пытаюсь пропустить "
                "человека вперёд, а не задержать "
                "его на пороге."
            ),
            "",
        ],
    },
    {
        "chinese": "那我就不送了，路上小心！",
        "pinyin": "Nà wǒ jiù bú sòng le, lùshang xiǎoxīn!",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": (
            "Господин Ли заканчивает встречу со знакомым "
            "посетителем. Они стоят у двери кабинета."
        ),
        "words": [
            {
                "word": "那",
                "pinyin": "nà",
                "meaning": "тогда; ну что ж",
                "hint_visible": True,
            },
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "就",
                "pinyin": "jiù",
                "meaning": "тогда; в таком случае; уж",
                "hint_visible": True,
            },
            {
                "word": "不送了",
                "pinyin": "bú sòng le",
                "meaning": "не буду дальше провожать",
                "hint_visible": False,
            },
            {
                "word": "路上",
                "pinyin": "lùshang",
                "meaning": "по дороге; в пути",
                "hint_visible": True,
            },
            {
                "word": "小心",
                "pinyin": "xiǎoxīn",
                "meaning": "будь осторожен; береги себя",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Ну что ж, дальше провожать не буду. Будьте осторожны в дороге!",
            "Тогда я ничего вам не отправлю. Берегите себя!",
            "Ну что ж, я вас провожу. Будьте осторожны в дороге!",
        ],
        "correct_index": 0,
        "explanation": (
            "不送了 в ситуации прощания означает, "
            "что говорящий не будет провожать "
            "собеседника дальше. "
            "送 здесь связано с проводами, "
            "а не с отправкой посылок. "
            "路上小心 — доброжелательное пожелание "
            "быть осторожным в дороге. "
            "Второй вариант неправильно понимает 送, "
            "а третий меняет отрицание на утверждение."
        ),
        "wrong_reactions": [
            "",
            (
                "Ничего не отправлю?! "
                "Стажёр, мы прощаемся с гостем, "
                "а не обсуждаем условия доставки. "
                "Хотя мне бы очень хотелось "
                "отправить тебя на дополнительное обучение."
            ),
            (
                "Провожу?! Стажёр, я только что сказал, "
                "что дальше не пойду. "
                "Не заставляй меня сопровождать гостя "
                "до самого дома."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "凉皮",
        "pinyin": "Liángpí",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/liangpi.png",
        "context": "Ресторан прислал название холодной закуски. Стажёр написал в меню «Холодная кожа».",
        "prompt": "Что на самом деле подают гостям?",
        "words": [
            {
                "word": "凉",
                "pinyin": "liáng",
                "meaning": "прохладный; холодный",
                "hint_visible": True,
            },
            {
                "word": "皮",
                "pinyin": "pí",
                "meaning": "кожа; оболочка; кожица",
                "hint_visible": True,
            },
            {
                "word": "凉皮",
                "pinyin": "liángpí",
                "meaning": (
                    "лянпи — холодная китайская закуска из широких "
                    "полосок лапши или крахмальных пластов, "
                    "обычно с соусом, овощами и приправами"
                ),
                "hint_visible": False,
            },
        ],
        "answers": ["Холодную лапшу с соусом.", "Карпаччо.", "Охлаждённую рыбью кожу."],
        "correct_index": 0,
        "explanation": (
            "凉 означает «холодный, прохладный», а 皮 — «кожа» или «оболочка». "
            "Но 凉皮 — это холодная закуска из широких полосок лапши, "
            "обычно с соусом, овощами и приправами. "
            "В меню лучше объяснить, что это лапша, а не переводить название буквально."
        ),
        "wrong_reactions": ["", "Говяжьей вырезки тут нет, стажёр.", "Рыбой тут и не пахло, стажёр."],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "蚂蚁上树",
        "pinyin": "Mǎyǐ shàng shù",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/mayi_shangshu.png",
        "context": "В меню появилось блюдо «Муравьи на дереве». Посетитель спрашивает, живые ли они.",
        "prompt": "Как объяснить посетителю, что он получит?",
        "words": [
            {
                "word": "蚂蚁",
                "pinyin": "mǎyǐ",
                "meaning": "муравьи",
                "hint_visible": True,
            },
            {
                "word": "上树",
                "pinyin": "shàng shù",
                "meaning": "забираться на дерево",
                "hint_visible": True,
            },
            {
                "word": "蚂蚁上树",
                "pinyin": "mǎyǐ shàng shù",
                "meaning": (
                    "«Муравьи на дереве» — китайское блюдо "
                    "из стеклянной лапши с мясным фаршем, "
                    "обычно со специями и соусом"
                ),
                "hint_visible": False,
            },
        ],
        "answers": ["Жареных насекомых с зеленью.", "Стеклянную лапшу с мясным фаршем.", "Лапшу с лесными грибами."],
        "correct_index": 1,
        "explanation": (
            "蚂蚁 — «муравьи», а 上树 — «забираться на дерево». "
            "На самом деле это стеклянная лапша с мясным фаршем. "
            "Мелкие кусочки фарша напоминают муравьёв, зацепившихся за тонкие нити лапши. "
            "Название образное: настоящих насекомых в блюде нет."
        ),
        "wrong_reactions": ["Мы открываем ресторан, а не инсектарий.", "", "А откуда в твоём переводе грибы?"],
        "wrong_images": ["images/mr_li_horrified.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "狮子头",
        "pinyin": "Shīzitóu",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/shizitou.png",
        "context": "Шеф-повар просит исправить в русском меню блюдо «Голова льва».",
        "prompt": "Что это за блюдо?",
        "words": [
            {
                "word": "狮子",
                "pinyin": "shīzi",
                "meaning": "лев",
                "hint_visible": True,
            },
            {
                "word": "头",
                "pinyin": "tóu",
                "meaning": "голова",
                "hint_visible": True,
            },
            {
                "word": "狮子头",
                "pinyin": "shīzitóu",
                "meaning": (
                    "«Львиная голова» — традиционное китайское блюдо "
                    "из крупных мясных шариков, обычно из свинины; "
                    "их могут тушить или готовить на пару"
                ),
                "hint_visible": False,
            },
        ],
        "answers": ["Суп из субпродуктов.", "Острая закуска из говяжьего языка.", "Крупные мясные шарики, обычно из свинины."],
        "correct_index": 2,
        "explanation": (
            "狮子 означает «лев», а 头 — «голова». "
            "Но 狮子头 — традиционные крупные мясные шарики, обычно из свинины. "
            "Название связано с их внешним видом, а не с настоящим львиным мясом. "
            "Для гостя полезнее описание блюда, чем буквальный перевод."
        ),
        "wrong_reactions": ["Не всякая «голова» в меню означает субпродукты.", "Говяжий язык тут тоже ни при чём.", ""],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "老婆饼",
        "pinyin": "Lǎopó bǐng",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/laopo_bing.png",
        "context": "В разделе выпечки стажёр предлагает позицию «Пирог с женой».",
        "prompt": "Что получит посетитель, заказав 老婆饼?",
        "words": [
            {
                "word": "老婆",
                "pinyin": "lǎopo",
                "meaning": "жена (разг.)",
                "hint_visible": True,
            },
            {
                "word": "饼",
                "pinyin": "bǐng",
                "meaning": "лепёшка; пирожок; печенье",
                "hint_visible": True,
            },
            {
                "word": "老婆饼",
                "pinyin": "lǎopó bǐng",
                "meaning": (
                    "сладкая слоёная выпечка, часто с начинкой "
                    "из зимней дыни; традиционная китайская сладость"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Пирог с начинкой из человеческого мяса.",
            "Сладкую слоёную выпечку, часто с начинкой из зимней дыни.",
            "Печенье в форме свадебного кольца.",
        ],
        "correct_index": 1,
        "explanation": (
            "老婆 означает «жена», а 饼 — вид выпечки. "
            "老婆饼 — сладкий слоёный пирожок, традиционно с начинкой из зимней дыни. "
            "Название часто передают как «пирожок жены» или wife cake (sweetheart cake), "
            "но в меню лучше добавить описание самой выпечки."
            "Первый вариант ошибочно воспринимает "
            "название как указание на человеческую начинку. "
        ),
        "wrong_reactions": ["Стажёр, пирог называется „Жена“, а не „Пирог из жены“! Убери это из меню, пока нас не арестовали!", "", "Не пытайся угадывать ингредиенты по семейному положению."],
        "wrong_images": ["images/mr_li_horrified.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "虎皮青椒",
        "pinyin": "Hǔpí qīngjiāo",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/hupi_qingjiao.png",
        "context": (
            "Увидев в меню слово «тигр», "
            "посетитель обеспокоенно спрашивает, "
            "не используют ли в блюде мясо "
            "или шкуру настоящего тигра."
        ),
        "prompt": "Какое объяснение выбрать для меню?",
        "words": [
            {
                "word": "虎",
                "pinyin": "hǔ",
                "meaning": "тигр",
                "hint_visible": True,
            },
            {
                "word": "皮",
                "pinyin": "pí",
                "meaning": "шкура; кожа",
                "hint_visible": True,
            },
            {
                "word": "青椒",
                "pinyin": "qīngjiāo",
                "meaning": "зелёный перец",
                "hint_visible": True,
            },
            {
                "word": "虎皮",
                "pinyin": "hǔpí",
                "meaning": "тигриная шкура; в кулинарии — пятнистая поджаренная поверхность",
                "hint_visible": False,
            },
            {
                "word": "虎皮青椒",
                "pinyin": "hǔpí qīngjiāo",
                "meaning": (
                    "зелёный перец, обжаренный до появления "
                    "характерных тёмных пятен на кожице"
                ),
                "hint_visible": False,
            },
        ],
        "answers": ["Зелёный перец, обжаренный до пятнистой корочки.", "Перец, фаршированный тигровым мясом.", "Зелёный перец в сливочном соусе."],
        "correct_index": 0,
        "explanation": (
            "虎皮 — «тигриная шкура», 青椒 — «зелёный перец». "
            "Перец обжаривают, пока на поверхности не появляются тёмные подпалины. "
            "Они напоминают тигриный рисунок — отсюда название. "
            "Настоящая тигриная шкура в рецепте, конечно, не используется."
        ),
        "wrong_reactions": ["", "Тигров в наш ресторан не поставляют, стажёр.", "Наличие соуса выдумал ты."],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "红油抄手",
        "pinyin": "Hóngyóu chāoshǒu",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/hongyou_chaoshou.png",
        "context": "Стажёр перевёл название блюда как «Красное масло со сложенными руками».",
        "prompt": "Какое описание поможет посетителю сделать заказ?",
        "words": [
            {
                "word": "红",
                "pinyin": "hóng",
                "meaning": "красный",
                "hint_visible": True,
            },
            {
                "word": "油",
                "pinyin": "yóu",
                "meaning": "масло",
                "hint_visible": True,
            },
            {
                "word": "抄",
                "pinyin": "chāo",
                "meaning": "переписывать; копировать",
                "hint_visible": True,
            },
            {
                "word": "手",
                "pinyin": "shǒu",
                "meaning": "рука",
                "hint_visible": True,
            },
            {
                "word": "红油",
                "pinyin": "hóngyóu",
                "meaning": "красное масло; обычно масло с чили",
                "hint_visible": False,
            },
            {
                "word": "抄手",
                "pinyin": "chāoshǒu",
                "meaning": "сычуаньские вонтоны; изделия из теста с начинкой",
                "hint_visible": False,
            },
            {
                "word": "红油抄手",
                "pinyin": "hóngyóu chāoshǒu",
                "meaning": "сычуаньские вонтоны в остром масле чили",
                "hint_visible": False,
            },
        ],
        "answers": ["Лапша с томатной пастой.", "Острый суп с кусочками говядины.", "Сычуаньские вонтоны в масле чили."],
        "correct_index": 2,
        "explanation": (
            "红油 означает «красное масло», обычно острое масло чили. "
            "抄手 в сычуаньской кухне — название вонтонов, то есть изделий из теста с начинкой. "
            "Поэтому 红油抄手 — вонтоны в масле чили. "
            "Разбирать 抄手 как обычное сочетание «рук» здесь нельзя."
        ),
        "wrong_reactions": ["Красный цвет не обязательно означает помидоры.", "Ты когда-нибудь видел суп из масла?", ""],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_neutral.png", ""],
    },
    {
        "chinese": "狗不理",
        "pinyin": "Gǒubùlǐ",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/goubuli.png",
        "context": "В финале меню стажёр написал «Собака не обращает внимания». Господин Ли требует объяснений.",
        "prompt": "Что на самом деле обозначает 狗不理?",
        "words": [
            {
                "word": "狗",
                "pinyin": "gǒu",
                "meaning": "собака",
                "hint_visible": True,
            },
            {
                "word": "不理",
                "pinyin": "bù lǐ",
                "meaning": "не обращать внимания; игнорировать",
                "hint_visible": True,
            },
            {
                "word": "狗不理",
                "pinyin": "gǒubùlǐ",
                "meaning": (
                    "Гоубули — известное тяньцзиньское название "
                    "паровых булочек баоцзы с начинкой"
                ),
                "hint_visible": False,
            },
        ],
        "answers": ["Тяньцзиньские паровые булочки баоцзы.", "Блюдо из собачьего мяса.", "Лакомство исключительно для людей."],
        "correct_index": 0,
        "explanation": (
            "狗 — «собака», 不理 — «не обращать внимания». "
            "Но 狗不理 — известное название тяньцзиньских баоцзы. "
            "По распространённому рассказу, пекаря по прозвищу 狗子 так завалили заказами, "
            "что ему было некогда отвечать покупателям. "
            "Поэтому название лучше сохранить и пояснить, что это тяньцзиньскими паровые булочки с начинкой."
        ),
        "wrong_reactions": ["", "Собака не входит в рецепт. К счастью для всех.", "А остальные блюда в ресторане для собак?"],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "夫妻肺片",
        "pinyin": "Fūqī fèipiàn",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/fuqi_feipian.png",
        "context": (
            "Стажёр увидел в меню иероглифы "
            "«муж», «жена» и «лёгкие» "
            "и решил, что ресторан предлагает "
            "что-то совершенно незаконное."
        ),
        "prompt": "Что на самом деле подают гостям?",
        "words": [
            {
                "word": "夫妻",
                "pinyin": "fūqī",
                "meaning": "супруги; муж и жена",
                "hint_visible": True,
            },
            {
                "word": "肺",
                "pinyin": "fèi",
                "meaning": "лёгкие (орган)",
                "hint_visible": True,
            },
            {
                "word": "片",
                "pinyin": "piàn",
                "meaning": "ломтик; тонкий кусочек",
                "hint_visible": True,
            },
            {
                "word": "夫妻肺片",
                "pinyin": "fūqī fèipiàn",
                "meaning": (
                    "сычуаньская холодная закуска "
                    "из говядины и субпродуктов "
                    "в острой заправке"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Острый суп из свиных лёгких.",
            "Холодную мясную закуску из говядины и субпродуктов.",
            "Ломтики человеческих лёгких с острым соусом.",
        ],
        "correct_index": 1,
        "explanation": (
            "夫妻肺片 — известная сычуаньская "
            "холодная мясная закуска, обычно "
            "из говядины и субпродуктов "
            "с острым маслом и приправами. "
            "Несмотря на название, лёгкие "
            "не являются обязательным ингредиентом. "
            "Название связывают с супружеской парой, "
            "продававшей подобное блюдо. "
            "Первый вариант ошибочно превращает "
            "холодную закуску в суп из свинины. "
            "Третий воспринимает название буквально "
            "и добавляет совершенно недопустимый "
            "смысл о человеческих органах."
        ),
        "wrong_reactions": [
            (
                "Суп? Из свинины? "
                "Стажёр, у нас холодная закуска "
                "из говядины. "
                "Ты хотя бы меню того же ресторана читаешь?"
            ),
            "",
            (
                "ЧЕЛОВЕЧЕСКИХ ЛЁГКИХ?! "
                "Стажёр, убери это из меню немедленно! "
                "Ты хочешь, чтобы нас посадили "
                "вместе с владельцем ресторана?"
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "驴打滚",
        "pinyin": "Lǘ dǎgǔn",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/lv_dagun.png",
        "context": (
            "Кондитерская добавила в меню "
            "традиционный пекинский десерт. "
            "Стажёр увидел в названии осла "
            "и предположил, что это мясное блюдо."
        ),
        "prompt": "Что получит покупатель?",
        "words": [
            {
                "word": "驴",
                "pinyin": "lǘ",
                "meaning": "осёл",
                "hint_visible": True,
            },
            {
                "word": "打滚",
                "pinyin": "dǎgǔn",
                "meaning": "кататься по земле; валяться",
                "hint_visible": True,
            },
            {
                "word": "驴打滚",
                "pinyin": "lǘ dǎgǔn",
                "meaning": (
                    "сладкие рулетики из клейкого риса "
                    "с начинкой, обвалянные в соевой муке"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Жареную ослятину с приправами.",
            "Рулет из мяса в хрустящей панировке.",
            "Сладкие рисовые рулетики с начинкой в соевой муке.",
        ],
        "correct_index": 2,
        "explanation": (
            "驴打滚 — традиционная китайская сладость, "
            "особенно известная в Пекине. "
            "Обычно это мягкие рулетики из клейкого риса "
            "с начинкой из сладкой бобовой пасты, "
            "обвалянные в обжаренной соевой муке. "
            "Название буквально означает "
            "«осёл катается по земле». "
            "Его связывают с тем, как рулетики "
            "покрываются мукой, словно осёл пылью. "
            "В блюде нет ослятины. "
            "Второй вариант также ошибочно "
            "превращает десерт в мясное блюдо."
        ),
        "wrong_reactions": [
            (
                "Ослятину?! "
                "Стажёр, мы в кондитерской! "
                "Пожалуйста, не отправляй "
                "покупателей искать мясной отдел."
            ),
            (
                "Мясной рулет? "
                "Стажёр, здесь сладкая начинка. "
                "Я начинаю бояться твоих представлений "
                "о десертах."
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "口水鸡",
        "pinyin": "Kǒushuǐ jī",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/koushui_ji.png",
        "context": (
            "Господин Ли проверяет русский перевод "
            "сычуаньского меню. Стажёр переводит "
            "口水鸡 буквально и вызывает у него "
            "серьёзные сомнения в санитарии ресторана."
        ),
        "prompt": "Какое описание блюда подходит для меню?",
        "words": [
            {
                "word": "口",
                "pinyin": "kǒu",
                "meaning": "рот",
                "hint_visible": True,
            },
            {
                "word": "水",
                "pinyin": "shuǐ",
                "meaning": "вода",
                "hint_visible": True,
            },
            {
                "word": "鸡",
                "pinyin": "jī",
                "meaning": "курица",
                "hint_visible": True,
            },
            {
                "word": "口水",
                "pinyin": "kǒushuǐ",
                "meaning": "слюна",
                "hint_visible": True,
            },
            {
                "word": "口水鸡",
                "pinyin": "kǒushuǐ jī",
                "meaning": (
                    "сычуаньская курица "
                    "в острой ароматной заправке"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Курицу в остром соусе с чили и специями.",
            "Курицу, замаринованную в слюне повара.",
            "Куриный суп с очень жидким бульоном.",
        ],
        "correct_index": 0,
        "explanation": (
            "口水鸡 — сычуаньское блюдо "
            "из курицы в ароматной острой заправке, "
            "часто с маслом чили и сычуаньским перцем. "
            "口水 означает «слюна», "
            "но название связано с аппетитностью блюда: "
            "от одного его вида могут потечь слюнки. "
            "Никакой слюны в рецепте нет. "
            "Третий вариант ошибочно понимает 水 "
            "как указание на жидкий суп."
        ),
        "wrong_reactions": [
            "",
            (
                "СЛЮНЕ ПОВАРА?! "
                "Стажёр, ты хочешь, чтобы "
                "санитарная инспекция закрыла ресторан "
                "раньше, чем мы закончим меню?!"
            ),
            (
                "Это не суп, стажёр. "
                "И наличие 水 в названии "
                "не означает, что блюдо "
                "обязательно должно плавать в бульоне."
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "叫花鸡",
        "pinyin": "Jiàohuā jī",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/jiaohua_ji.png",
        "context": (
            "Ресторан предлагает традиционную "
            "запечённую курицу. "
            "Стажёр видит в названии упоминание "
            "нищего и начинает сомневаться "
            "в качестве блюда."
        ),
        "prompt": "Что на самом деле обозначает 叫花鸡?",
        "words": [
            {
                "word": "叫",
                "pinyin": "jiào",
                "meaning": "звать; кричать",
                "hint_visible": True,
            },
            {
                "word": "花",
                "pinyin": "huā",
                "meaning": "цветок",
                "hint_visible": True,
            },
            {
                "word": "鸡",
                "pinyin": "jī",
                "meaning": "курица",
                "hint_visible": True,
            },
            {
                "word": "叫花鸡",
                "pinyin": "jiàohuā jī",
                "meaning": "курица нищего — традиционное запечённое блюдо",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Курицу с цветами, которые зовут гостей к столу.",
            "Курицу, приготовленную исключительно для бедняков.",
            "Курицу, запечённую в листьях лотоса и защитной оболочке.",
        ],
        "correct_index": 2,
        "explanation": (
            "叫花鸡 — традиционное блюдо, "
            "которое часто называют «курицей нищего». "
            "В классическом способе приготовления "
            "курицу заворачивают в листья лотоса, "
            "покрывают глиной и запекают. "
            "Несмотря на значения отдельных иероглифов "
            "叫 («звать») и 花 («цветок»), "
            "название связано со словом 叫花子 "
            "(jiàohuāzi) — «нищий», «попрошайка». "
            "Поэтому речь не о курице, которая зовёт цветы, "
            "а о традиционном запечённом блюде."
            "С названием связана легенда о бедняке, "
            "приготовившем курицу таким способом. "
            "Оно не означает, что блюдо сделано "
            "из дешёвых остатков или предназначено "
            "только для людей с низким доходом. "
            "Современные способы приготовления "
            "могут отличаться от традиционного."
        ),
        "wrong_reactions": [
            (
                "Цветы зовут гостей?! "
                "Стажёр, у нас ресторан, а не ботанический сад "
                "с системой оповещения!"
            ),
            (
                "Исключительно для бедняков? "
                "Стажёр, ресторан не проверяет "
                "банковский счёт посетителя "
                "перед тем, как подать курицу!"
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "佛跳墙",
        "pinyin": "Fó tiào qiáng",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/fo_tiao_qiang.png",
        "context": (
            "В меню дорогого ресторана появилось "
            "фуцзяньское блюдо. Стажёр прочитал "
            "название буквально и решил, "
            "что посетителям предлагают "
            "посмотреть представление."
        ),
        "prompt": "Что на самом деле заказывают гости?",
        "words": [
            {
                "word": "佛",
                "pinyin": "fó",
                "meaning": "Будда",
                "hint_visible": True,
            },
            {
                "word": "跳",
                "pinyin": "tiào",
                "meaning": "прыгать",
                "hint_visible": True,
            },
            {
                "word": "墙",
                "pinyin": "qiáng",
                "meaning": "стена",
                "hint_visible": True,
            },
            {
                "word": "佛跳墙",
                "pinyin": "fó tiào qiáng",
                "meaning": (
                    "название знаменитого фуцзяньского "
                    "многокомпонентного супа"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Представление о Будде, перепрыгивающем через стену.",
            "Традиционный фуцзяньский суп с мясом, морепродуктами и другими ингредиентами.",
            "Вегетарианский суп, который подают только буддийским монахам.",
        ],
        "correct_index": 1,
        "explanation": (
            "佛跳墙 — знаменитое блюдо фуцзяньской кухни: "
            "насыщенный суп или тушёное блюдо, "
            "в состав которого могут входить "
            "морепродукты, мясо, грибы "
            "и другие ингредиенты. "
            "Название буквально означает "
            "«Будда перепрыгивает через стену». "
            "По известной легенде, аромат блюда "
            "настолько соблазнителен, что даже "
            "буддийский монах мог бы "
            "перепрыгнуть стену ради него. "
            "Это образное название, "
            "а не театральное представление. "
            "Блюдо также не обязательно "
            "вегетарианское — напротив, "
            "традиционные рецепты часто "
            "содержат мясо и морепродукты."
        ),
        "wrong_reactions": [
            (
                "Представление?! "
                "Стажёр, люди пришли ужинать, "
                "а не смотреть, как Будда "
                "преодолевает полосу препятствий!"
            ),
            "",
            (
                "Вегетарианский суп?! "
                "Стажёр, там мясо и морепродукты. "
                "Пожалуйста, не рассказывай "
                "посетителям, что это "
                "специальное монастырское меню."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "糖醋里脊",
        "pinyin": "Tángcù lǐji",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/tangcu_liji.png",
        "context": (
            "Стажёр переводит меню китайского ресторана. "
            "Посетитель хочет заказать мясо "
            "в кисло-сладком соусе, "
            "но не понимает, какое именно блюдо выбрать."
        ),
        "prompt": "Как правильно описать 糖醋里脊?",
        "words": [
            {
                "word": "糖",
                "pinyin": "táng",
                "meaning": "сахар; сладкий",
                "hint_visible": True,
            },
            {
                "word": "醋",
                "pinyin": "cù",
                "meaning": "уксус",
                "hint_visible": True,
            },
            {
                "word": "里脊",
                "pinyin": "lǐji",
                "meaning": "вырезка; филейное мясо",
                "hint_visible": True,
            },
            {
                "word": "糖醋",
                "pinyin": "tángcù",
                "meaning": "кисло-сладкий; с сахаром и уксусом",
                "hint_visible": False,
            },
            {
                "word": "糖醋里脊",
                "pinyin": "tángcù lǐji",
                "meaning": (
                    "свиная вырезка в кисло-сладком соусе; "
                    "популярное китайское мясное блюдо"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Говяжью вырезку в сладком соусе.",
            "Свиную вырезку в кисло-сладком соусе.",
            "Свиные рёбрышки в уксусном соусе.",
        ],
        "correct_index": 1,
        "explanation": (
            "糖醋里脊 — китайское блюдо из свиной "
            "вырезки в кисло-сладком соусе. "
            "糖 означает «сахар», 醋 — «уксус», "
            "а 里脊 — «вырезка». "
            "Мясо обычно нарезают, обжаривают "
            "и покрывают кисло-сладким соусом. "
            "Первый вариант ошибочно заменяет "
            "свинину говядиной и теряет кислый вкус. "
            "Третий путает вырезку с рёбрышками "
            "и не передаёт сладкую составляющую соуса."
        ),
        "wrong_reactions": [
            (
                "Говядина?! Стажёр, мы заказывали свинину. "
                "И куда ты дел уксус? "
                "У блюда, между прочим, "
                "две главные вкусовые составляющие!"
            ),
            "",
            (
                "Рёбрышки?! "
                "Стажёр, вырезка и рёбра — "
                "разные части животного. "
                "Пожалуйста, не заставляй повара "
                "собирать свинью заново."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "猫耳朵",
        "pinyin": "Māo ěrduo",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/mao_erduo.png",
        "context": (
            "Посетитель увидел в разделе лапши "
            "название «Кошачьи ушки» и обеспокоился. "
            "Стажёр должен объяснить, "
            "что именно подают в ресторане."
        ),
        "prompt": "Что такое 猫耳朵 в данном меню?",
        "words": [
            {
                "word": "猫",
                "pinyin": "māo",
                "meaning": "кошка; кот",
                "hint_visible": True,
            },
            {
                "word": "耳朵",
                "pinyin": "ěrduo",
                "meaning": "ухо; уши",
                "hint_visible": True,
            },
            {
                "word": "猫耳朵",
                "pinyin": "māo ěrduo",
                "meaning": (
                    "«кошачьи ушки» — небольшие изделия "
                    "из теста характерной формы; "
                    "традиционная лапша в провинции Шаньси"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Небольшие кусочки теста в форме кошачьих ушек.",
            "Хрустящие свиные ушки с острыми специями.",
            "Настоящие кошачьи уши в бульоне.",
        ],
        "correct_index": 0,
        "explanation": (
            "猫耳朵 буквально означает «кошачьи ушки». "
            "В данном контексте это традиционное "
            "блюдо из теста, особенно известное "
            "в провинции Шаньси. "
            "Небольшим кусочкам теста придают "
            "форму, напоминающую кошачьи ушки, "
            "а затем варят и подают с добавками. "
            "Второй вариант путает блюдо "
            "со свиными ушами. "
            "Третий воспринимает образное название "
            "буквально. Настоящие кошачьи уши "
            "в рецепте не используются."
        ),
        "wrong_reactions": [
            "",
            (
                "Свиные уши?! "
                "Стажёр, у тебя хотя бы животное "
                "совпасть может? "
                "И вообще, мы обсуждаем изделия из теста!"
            ),
            (
                "НАСТОЯЩИЕ КОШАЧЬИ УШИ?! "
                "Стажёр, убери это из меню! "
                "Я не собираюсь объясняться "
                "с каждым владельцем кота в городе!"
            ),
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "鱼香茄子",
        "pinyin": "Yúxiāng qiézi",
        "level": "beginner",
        "category": "food",
        "pack": "food_suspicious",
        "food_image": "images/food/yuxiang_qiezi.png",
        "context": (
            "Посетитель выбирает блюдо из баклажанов, "
            "но не любит рыбу. "
            "Увидев название 鱼香茄子, он спрашивает "
            "стажёра, входит ли рыба в состав."
        ),
        "prompt": "Как правильно объяснить название блюда?",
        "words": [
            {
                "word": "鱼",
                "pinyin": "yú",
                "meaning": "рыба",
                "hint_visible": True,
            },
            {
                "word": "香",
                "pinyin": "xiāng",
                "meaning": "ароматный; аромат",
                "hint_visible": True,
            },
            {
                "word": "茄子",
                "pinyin": "qiézi",
                "meaning": "баклажан",
                "hint_visible": True,
            },
            {
                "word": "鱼香",
                "pinyin": "yúxiāng",
                "meaning": (
                    "«рыбный аромат» — название "
                    "характерного сычуаньского "
                    "сочетания вкусов и приправ"
                ),
                "hint_visible": False,
            },
            {
                "word": "鱼香茄子",
                "pinyin": "yúxiāng qiézi",
                "meaning": (
                    "баклажаны в сычуаньском соусе "
                    "«рыбный аромат»"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Баклажаны с кусочками рыбы в остром соусе.",
            "Баклажаны, запечённые с рыбным фаршем.",
            "Баклажаны в ароматном кисло-сладко-остром соусе.",
        ],
        "correct_index": 2,
        "explanation": (
            "鱼香茄子 — баклажаны, приготовленные "
            "с приправами в стиле «рыбный аромат». "
            "鱼 означает «рыба», 香 — «аромат», "
            "а 茄子 — «баклажан». "
            "Но 鱼香 — название характерного "
            "сычуаньского вкусового сочетания. "
            "Обычно в такой соус входят "
            "чеснок, имбирь, чили, уксус, сахар "
            "и другие приправы, а сама рыба "
            "в рецепте не требуется. "
            "Первый и второй варианты ошибочно "
            "добавляют рыбу как ингредиент. "
            "При переводе названий блюд "
            "важно отличать название вкуса "
            "от фактического состава."
        ),
        "wrong_reactions": [
            (
                "Кусочки рыбы?! "
                "Стажёр, посетитель специально "
                "спросил, есть ли здесь рыба! "
                "Не нужно добавлять её "
                "в рецепт самостоятельно."
            ),
            (
                "Рыбный фарш?! "
                "Стажёр, ты решил, что если "
                "в названии написано 鱼, "
                "то рыбу нужно обязательно "
                "куда-нибудь засунуть?"
            ),
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "他又在摸鱼。",
        "pinyin": "Tā yòu zài mōyú.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Господин Ли заметил, что стажёр третий раз "
            "за час сворачивает окно с видео, "
            "как только кто-нибудь подходит к его столу."
        ),
        "words": [
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "又",
                "pinyin": "yòu",
                "meaning": "опять; снова",
                "hint_visible": True,
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "показатель продолжающегося действия",
                "hint_visible": True,
            },
            {
                "word": "摸",
                "pinyin": "mō",
                "meaning": "трогать; ощупывать",
                "hint_visible": True,
            },
            {
                "word": "鱼",
                "pinyin": "yú",
                "meaning": "рыба",
                "hint_visible": True,
            },
            {
                "word": "摸鱼",
                "pinyin": "mōyú",
                "meaning": "филонить; заниматься посторонними делами на работе",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он снова пытается выведать чужие секреты.",
            "Он опять бездельничает вместо работы.",
            "Он снова ищет способ уволиться.",
        ],
        "correct_index": 1,
        "explanation": (
            "摸鱼 буквально означает «трогать или ловить рыбу», но в разговорной речи "
            "часто относится к безделью в рабочее время. Здесь господин Ли замечает, "
            "что стажёр снова занимается не своими обязанностями."
        ),
        "wrong_reactions": [
            "Секреты? Он пока даже рабочий файл не открыл.",
            "",
            "Если найдёт способ уволиться первее меня, пусть поделится информацией.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "我只是来吃瓜的。",
        "pinyin": "Wǒ zhǐshì lái chīguā de.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "В общем чате двое сотрудников спорят из-за проваленного проекта. "
            "Третий пишет эту фразу, но в обсуждение не вмешивается."
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "只是",
                "pinyin": "zhǐshì",
                "meaning": "всего лишь; просто",
                "hint_visible": True,
            },
            {
                "word": "来",
                "pinyin": "lái",
                "meaning": "приходить; прийти",
                "hint_visible": True,
            },
            {
                "word": "吃",
                "pinyin": "chī",
                "meaning": "есть; кушать",
                "hint_visible": True,
            },
            {
                "word": "瓜",
                "pinyin": "guā",
                "meaning": "дыня; бахчевая культура",
                "hint_visible": True,
            },
            {
                "word": "的",
                "pinyin": "de",
                "meaning": "частица, здесь завершает конструкцию 我只是来……的",
                "hint_visible": True,
            },
            {
                "word": "吃瓜",
                "pinyin": "chīguā",
                "meaning": "наблюдать за сплетнями, скандалами или чужой драмой",
                "hint_visible": False,
            },
            {
                "word": "瓜子",
                "pinyin": "guāzǐ",
                "meaning": "семечки",
                "hint_visible": False,
            },
            {
                "word": "吃瓜群众",
                "pinyin": "chīguā qúnzhòng",
                "meaning": "любопытные наблюдатели, следящие за чужими новостями и сплетнями",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я пришёл просто посмотреть, чем закончится эта драма.",
            "Я пришёл, чтобы помочь разобраться в конфликте.",
            "Я пришёл, потому что уже знаю все подробности.",
        ],
        "correct_index": 0,
        "explanation": (
            "吃瓜 означает «наблюдать за чужой драмой или сплетнями», "
            "не принимая в них непосредственного участия. "
            "По одной из версий, выражение появилось благодаря "
            "китайским интернет-форумам, где пользователи шутили "
            "про 瓜子 — семечки, которые можно грызть, наблюдая "
            "за интересным обсуждением. "
            "Отсюда появилось 吃瓜群众 — «любопытные наблюдатели»."
        ),
        "wrong_reactions": [
            "",
            "Помочь? Он здесь за семечками и чужой драмой.",
            "Знал бы подробности — не сидел бы здесь с таким интересом.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "他是月光族。",
        "pinyin": "Tā shì yuèguāngzú.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "В отделе обсуждают привычки коллеги, который снова отказался "
            "скидываться на общий подарок."
        ),
        "words": [
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "是",
                "pinyin": "shì",
                "meaning": "быть; являться",
                "hint_visible": True,
            },
            {
                "word": "月",
                "pinyin": "yuè",
                "meaning": "месяц; луна",
                "hint_visible": True,
            },
            {
                "word": "光",
                "pinyin": "guāng",
                "meaning": "свет; полностью израсходовать (после глагола)",
                "hint_visible": True,
            },
            {
                "word": "族",
                "pinyin": "zú",
                "meaning": "группа людей, объединённых общим признаком; род, клан",
                "hint_visible": True,
            },
            {
                "word": "月光族",
                "pinyin": "yuèguāngzú",
                "meaning": "люди, которые тратят весь месячный доход, почти ничего не откладывая",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он получает зарплату только раз в месяц.",
            "Он привык откладывать часть зарплаты каждый месяц.",
            "Он обычно тратит за месяц всё, что заработал.",
        ],
        "correct_index": 2,
        "explanation": (
            "月光族 — игра слов: 月 может означать «месяц», а 光 — «израсходовать всё». "
            "Так называют людей, у которых месячный доход уходит целиком, "
            "не оставляя заметных накоплений. Выражение не говорит о размере зарплаты."
        ),
        "wrong_reactions": [
            "Получать зарплату раз в месяц — не так уж и плохо. А вот куда она девается потом?..",
            "Сбережения? Покажи мне этого счастливчика.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "我不想再卷了，我要躺平。",
        "pinyin": "Wǒ bù xiǎng zài juǎn le, wǒ yào tǎngpíng.",
        "level": "advanced",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Сотрудник отправил это сообщение в рабочий чат "
            "после очередного совещания о новых KPI."
        ),
        "words": [
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "不想",
                "pinyin": "bù xiǎng",
                "meaning": "не хотеть",
                "hint_visible": True,
            },
            {
                "word": "再",
                "pinyin": "zài",
                "meaning": "снова; больше (в отрицательной конструкции)",
                "hint_visible": True,
            },
            {
                "word": "卷",
                "pinyin": "juǎn",
                "meaning": "сворачивать; скручивать",
                "hint_visible": True,
            },
            {
                "word": "卷",
                "pinyin": "juǎn",
                "meaning": "разг. участвовать в изматывающей конкуренции (от 内卷)",
                "hint_visible": False,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица изменения ситуации",
                "hint_visible": True,
            },
            {
                "word": "要",
                "pinyin": "yào",
                "meaning": "собираться; намереваться",
                "hint_visible": True,
            },
            {
                "word": "躺",
                "pinyin": "tǎng",
                "meaning": "лежать",
                "hint_visible": True,
            },
            {
                "word": "平",
                "pinyin": "píng",
                "meaning": "ровный; плоский",
                "hint_visible": True,
            },
            {
                "word": "躺平",
                "pinyin": "tǎngpíng",
                "meaning": "отказаться от изнурительной гонки за успехом и навязанных высоких требований",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Я больше не хочу конкурировать — буду жить спокойнее, без этой гонки.",
            "Я больше не хочу конкурировать — теперь буду работать ещё усерднее.",
            "Я больше не хочу конкурировать — немедленно увольняюсь.",
        ],
        "correct_index": 0,
        "explanation": (
            "躺平 буквально означает «лечь плашмя». В современном употреблении это "
            "отказ от изматывающей конкуренции и постоянной гонки за достижениями. "
            "Это не обязательно увольнение или полный отказ от работы."
        ),
        "wrong_reactions": [
            "",
            "Вторая половина предложения, кажется, противоречит первой.",
            "Он сказал, что устал от гонки. Заявление об увольнении пока не подавал.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "看到这个结果，我破防了。",
        "pinyin": "Kàndào zhège jiéguǒ, wǒ pòfáng le.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Господин Ли получает отчёт: весь день команда работала над файлом, "
            "но итоговый перевод по ошибке удалили. Он отправляет сообщение в чат."
        ),
        "words": [
            {
                "word": "看到",
                "pinyin": "kàndào",
                "meaning": "увидеть",
                "hint_visible": True,
            },
            {
                "word": "这个",
                "pinyin": "zhège",
                "meaning": "этот",
                "hint_visible": True,
            },
            {
                "word": "结果",
                "pinyin": "jiéguǒ",
                "meaning": "результат; итог",
                "hint_visible": True,
            },
            {
                "word": "我",
                "pinyin": "wǒ",
                "meaning": "я",
                "hint_visible": True,
            },
            {
                "word": "破",
                "pinyin": "pò",
                "meaning": "ломать; разрушать; нарушать",
                "hint_visible": True,
            },
            {
                "word": "防",
                "pinyin": "fáng",
                "meaning": "защищать; обороняться",
                "hint_visible": True,
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица изменения состояния",
                "hint_visible": True,
            },
            {
                "word": "破防",
                "pinyin": "pòfáng",
                "meaning": "букв. пробить защиту; в интернет-сленге — эмоционально не выдержать, быть сильно задетым или растроганным",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Увидев результат, я понял, что защита файла сломана.",
            "Увидев результат, я не выдержал эмоционально.",
            "Увидев результат, я решил защитить свою работу.",
        ],
        "correct_index": 1,
        "explanation": (
            "破防 буквально связано с «пробитой защитой». В интернет-речи выражение "
            "означает, что что-то сильно задело человека или вызвало сильную эмоцию. "
            "Это может быть обида, злость или даже трогательный момент — здесь явно не радость."
        ),
        "wrong_reactions": [
            "Я сейчас не о настройках безопасности. Хотя к ним тоже есть вопросы.",
            "",
            "Защитить? Уже нечего. Сначала бы вернуть текст, который вы удалили.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "买完东西，我这个月又要吃土了。",
        "pinyin": "Mǎi wán dōngxi, wǒ zhège yuè yòu yào chītǔ le.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Стажёр заказал дорогущие наушники и написал коллегам, "
            "что теперь его ждёт до следующей зарплаты."
        ),
        "words": [
            {"word": "买完", "pinyin": "mǎi wán", "meaning": "закончить покупать; купить", "hint_visible": True},
            {"word": "东西", "pinyin": "dōngxi", "meaning": "вещи; покупки", "hint_visible": True},
            {"word": "这个月", "pinyin": "zhège yuè", "meaning": "в этом месяце", "hint_visible": True},
            {"word": "又", "pinyin": "yòu", "meaning": "опять; снова", "hint_visible": True},
            {"word": "要……了", "pinyin": "yào...le", "meaning": "скоро придётся; вот-вот", "hint_visible": True},
            {"word": "吃", "pinyin": "chī", "meaning": "есть", "hint_visible": True},
            {"word": "土", "pinyin": "tǔ", "meaning": "земля; почва", "hint_visible": True},
            {"word": "吃土", "pinyin": "chītǔ", "meaning": "остаться без денег после трат; сидеть на мели", "hint_visible": False},
        ],
        "answers": [
            "После покупок мне опять придётся питаться одной землёй в этом месяце.",
            "После покупок я опять останусь почти без денег до конца месяца.",
            "После покупок мне снова придётся пахать землю весь месяц.",
        ],
        "correct_index": 1,
        "explanation": (
            "吃土 буквально означает «есть землю». В интернет-речи так шутливо говорят, "
            "когда потратил слишком много денег и теперь вынужден экономить. "
            "Никто не предлагает стажёру на самом деле есть почву."
        ),
        "wrong_reactions": [
            "Нет! Землю есть не надо. Хотя после стоимости его наушников я уже ничему не удивлюсь.",
            "",
            "К счастью, в огороде стажёр не работает.",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "项目又失败了，他干脆摆烂了。",
        "pinyin": "Xiàngmù yòu shībài le, tā gāncuì bǎilàn le.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "После очередного провала проекта сотрудник перестал отвечать "
            "на сообщения и даже не пытается исправлять ошибки."
        ),
        "words": [
            {"word": "项目", "pinyin": "xiàngmù", "meaning": "проект", "hint_visible": True},
            {"word": "又", "pinyin": "yòu", "meaning": "опять", "hint_visible": True},
            {"word": "失败", "pinyin": "shībài", "meaning": "потерпеть неудачу; провалиться", "hint_visible": True},
            {"word": "他", "pinyin": "tā", "meaning": "он", "hint_visible": True},
            {"word": "干脆", "pinyin": "gāncuì", "meaning": "уж тогда; просто взял и", "hint_visible": True},
            {"word": "摆", "pinyin": "bǎi", "meaning": "расставлять; раскладывать", "hint_visible": True},
            {"word": "烂", "pinyin": "làn", "meaning": "гнилой; испорченный", "hint_visible": True},
            {"word": "摆烂", "pinyin": "bǎilàn", "meaning": "махнуть рукой и перестать стараться", "hint_visible": False},
        ],
        "answers": [
            "Проект снова провалился, и он решил просто перестать стараться.",
            "Проект снова провалился, и он принялся раскладывать бракованные товары.",
            "Проект снова провалился, но он решил работать ещё усерднее.",
        ],
        "correct_index": 0,
        "explanation": (
            "摆烂 — разговорное выражение о ситуации, когда человек махнул рукой "
            "на результат и больше не пытается ничего исправлять. Это не то же самое, "
            "что 躺平: там акцент на отказе от изматывающей гонки, а здесь — на капитуляции."
        ),
        "wrong_reactions": [
            "",
            "Бракованные товары пусть раскладывает склад. У нас и без того всё испорчено.",
            "Если бы! Он даже письмо с замечаниями не открыл.",
        ],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "我有点社恐，不想参加聚会。",
        "pinyin": "Wǒ yǒudiǎn shèkǒng, bù xiǎng cānjiā jùhuì.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Коллега отказывается от шумной корпоративной вечеринки "
            "и объясняет своё решение в общем чате."
        ),
        "words": [
            {"word": "我", "pinyin": "wǒ", "meaning": "я", "hint_visible": True},
            {"word": "有点", "pinyin": "yǒudiǎn", "meaning": "немного; слегка", "hint_visible": True},
            {"word": "社", "pinyin": "shè", "meaning": "общество; социальный", "hint_visible": True},
            {"word": "恐", "pinyin": "kǒng", "meaning": "бояться; страх", "hint_visible": True},
            {"word": "不想", "pinyin": "bù xiǎng", "meaning": "не хотеть", "hint_visible": True},
            {"word": "参加", "pinyin": "cānjiā", "meaning": "участвовать", "hint_visible": True},
            {"word": "聚会", "pinyin": "jùhuì", "meaning": "вечеринка; встреча", "hint_visible": True},
            {"word": "社恐", "pinyin": "shèkǒng", "meaning": "социально неловкий; испытывающий страх общения", "hint_visible": False},
        ],
        "answers": [
            "Я немного опасаюсь общественных беспорядков, поэтому не приду на встречу.",
            "Я немного боюсь начальства, поэтому не приду на встречу.",
            "Я немного стесняюсь общения, поэтому не хочу идти на вечеринку.",
        ],
        "correct_index": 2,
        "explanation": (
            "社恐 — сокращение от 社交恐惧 («страх общения»). В повседневной интернет-речи "
            "его часто используют шутливо: человеку трудно или неловко общаться, "
            "особенно в большой компании. Само по себе слово не означает диагноз."
        ),
        "wrong_reactions": [
            "Никаких беспорядков пока нет. Хотя после прошлогоднего корпоратива я бы не зарекался.",
            "Начальства бояться можно. Но здесь человек говорит вообще об общении.",
            "",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_neutral.png", ""],
    },
    {
        "chinese": "新来的同事简直是个社牛。",
        "pinyin": "Xīn lái de tóngshì jiǎnzhí shì ge shèniú.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Новичок в первый же день познакомился со всем отделом, "
            "подружился с охранником и пригласил директора на обед."
        ),
        "words": [
            {"word": "新来的", "pinyin": "xīn lái de", "meaning": "недавно пришедший; новый", "hint_visible": True},
            {"word": "同事", "pinyin": "tóngshì", "meaning": "коллега", "hint_visible": True},
            {"word": "简直", "pinyin": "jiǎnzhí", "meaning": "просто; прямо-таки", "hint_visible": True},
            {"word": "是个", "pinyin": "shì ge", "meaning": "является (кем-то)", "hint_visible": True},
            {"word": "社", "pinyin": "shè", "meaning": "социальный; общество", "hint_visible": True},
            {"word": "牛", "pinyin": "niú", "meaning": "бык; корова; разг. крутой", "hint_visible": True},
            {"word": "社牛", "pinyin": "shèniú", "meaning": "сверхобщительный и уверенный в общении человек", "hint_visible": False},
        ],
        "answers": [
            "Новый коллега — настоящий мастер заводить знакомства.",
            "Новый коллега, кажется, увлекается разведением коров.",
            "Новый коллега совершенно не умеет общаться с людьми.",
        ],
        "correct_index": 0,
        "explanation": (
            "社牛 — шутливое сокращение от 社交牛逼症: человек, который легко "
            "знакомится, не смущается и свободно общается даже с незнакомцами. "
            "Часто воспринимается как противоположность 社恐. К животноводству отношения не имеет."
        ),
        "wrong_reactions": [
            "",
            "Пожалуйста, только не говори ему, что в нашем офисе теперь можно держать скот.",
            "Не умеет общаться? Он уже знает имя моего стоматолога. Откуда?!",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "我们公司太内卷了。",
        "pinyin": "Wǒmen gōngsī tài nèijuǎn le.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Один сотрудник остался после работы на час, другой — на два, "
            "а третий теперь демонстративно ночует в офисе."
        ),
        "words": [
            {"word": "我们", "pinyin": "wǒmen", "meaning": "мы; наш", "hint_visible": True},
            {"word": "公司", "pinyin": "gōngsī", "meaning": "компания", "hint_visible": True},
            {"word": "太……了", "pinyin": "tài...le", "meaning": "слишком; уж очень", "hint_visible": True},
            {"word": "内", "pinyin": "nèi", "meaning": "внутри; внутренний", "hint_visible": True},
            {"word": "卷", "pinyin": "juǎn", "meaning": "сворачивать; скручивать", "hint_visible": True},
            {"word": "内卷", "pinyin": "nèijuǎn", "meaning": "изнурительная конкуренция с постоянным повышением требований", "hint_visible": False},
        ],
        "answers": [
            "Наша компания слишком много занимается внутренним документооборотом.",
            "В нашей компании все слишком сильно втянулись в изматывающую конкуренцию.",
            "Наша компания собирается свернуть внутренние проекты.",
        ],
        "correct_index": 1,
        "explanation": (
            "内卷 в современной разговорной речи — чрезмерная конкуренция, когда все "
            "наращивают усилия и требования, часто без соответствующей пользы. "
            "Сотрудники работают всё больше только потому, что другие тоже так делают."
        ),
        "wrong_reactions": [
            "С документами у нас тоже беда, но сейчас речь о другом.",
            "",
            "Вот бы действительно свернули хотя бы одно совещание.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "这个设计师真是yyds！",
        "pinyin": "Zhège shèjìshī zhēn shì yyds (yǒngyuǎn de shén)!",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Дизайнер за пять минут спас презентацию, которую стажёр "
            "пытался исправить весь день. Коллега написал восторженный комментарий."
        ),
        "words": [
            {"word": "这个", "pinyin": "zhège", "meaning": "этот", "hint_visible": True},
            {"word": "设计师", "pinyin": "shèjìshī", "meaning": "дизайнер", "hint_visible": True},
            {"word": "真是", "pinyin": "zhēn shì", "meaning": "действительно; просто", "hint_visible": True},
            {"word": "yyds", "pinyin": "yyds", "meaning": "сокращение из первых букв пиньиня", "hint_visible": True},
            {"word": "永远的神", "pinyin": "yǒngyuǎn de shén", "meaning": "букв. вечный бог; высшая похвала", "hint_visible": False},
        ],
        "answers": [
            "Этот дизайнер снова забыл пароль от рабочей программы.",
            "Этот дизайнер получил новый корпоративный идентификатор.",
            "Этот дизайнер — просто легенда!",
        ],
        "correct_index": 2,
        "explanation": (
            "yyds — сокращение от 永远的神 («вечный бог»), составленное из первых букв "
            "пиньиня: yǒng yuǎn de shén. Так восторженно хвалят человека или вещь: "
            "«легенда», «лучший», «просто бог». Это не пароль и не рабочий код."
        ),
        "wrong_reactions": [
            "Пароль забыл стажёр. Дизайнер как раз спас нас от катастрофы.",
            "Если это корпоративный идентификатор, почему его пишут с таким восторгом?",
            "",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_neutral.png", ""],
    },
    {
        "chinese": "听说新来的经理是个高富帅。",
        "pinyin": "Tīngshuō xīn lái de jīnglǐ shì ge gāofùshuài.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Сотрудники обсуждают нового руководителя, которого пока видели "
            "только на фотографиях и в дорогой машине."
        ),
        "words": [
            {"word": "听说", "pinyin": "tīngshuō", "meaning": "слышал(а), что; говорят", "hint_visible": True},
            {"word": "新来的", "pinyin": "xīn lái de", "meaning": "новый; недавно пришедший", "hint_visible": True},
            {"word": "经理", "pinyin": "jīnglǐ", "meaning": "менеджер; руководитель", "hint_visible": True},
            {"word": "是个", "pinyin": "shì ge", "meaning": "является (кем-то)", "hint_visible": True},
            {"word": "高", "pinyin": "gāo", "meaning": "высокий", "hint_visible": True},
            {"word": "富", "pinyin": "fù", "meaning": "богатый", "hint_visible": True},
            {"word": "帅", "pinyin": "shuài", "meaning": "красивый; привлекательный (о мужчине)", "hint_visible": True},
            {"word": "高富帅", "pinyin": "gāofùshuài", "meaning": "высокий, богатый и привлекательный мужчина; интернет-ярлык", "hint_visible": False},
        ],
        "answers": [
            "Говорят, новый руководитель высокий, богатый и красавец.",
            "Говорят, новый руководитель очень строгий и отлично управляет отделом.",
            "Говорят, новый руководитель высокий, но совершенно без денег.",
        ],
        "correct_index": 0,
        "explanation": (
            "高富帅 — интернет-ярлык для мужчины, который считается высоким, богатым "
            "и привлекательным. Это не характеристика его профессиональных навыков. "
            "Слово стало популярным ещё в начале 2010-х и может звучать иронично."
        ),
        "wrong_reactions": [
            "",
            "О его управленческих навыках пока ничего не известно. В отличие от цены машины.",
            "Если он без денег, то один иероглиф точно лишний.",
        ],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "大家都说她是白富美。",
        "pinyin": "Dàjiā dōu shuō tā shì báifùměi.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "В офисе обсуждают популярную блогершу, "
            "которая публикует фотографии роскошных путешествий и дорогих нарядов."
        ),
        "words": [
            {"word": "大家", "pinyin": "dàjiā", "meaning": "все", "hint_visible": True},
            {"word": "都", "pinyin": "dōu", "meaning": "все; каждый", "hint_visible": True},
            {"word": "说", "pinyin": "shuō", "meaning": "говорить", "hint_visible": True},
            {"word": "她", "pinyin": "tā", "meaning": "она", "hint_visible": True},
            {"word": "是", "pinyin": "shì", "meaning": "быть; являться", "hint_visible": True},
            {"word": "白", "pinyin": "bái", "meaning": "белый; светлый (о коже)", "hint_visible": True},
            {"word": "富", "pinyin": "fù", "meaning": "богатый", "hint_visible": True},
            {"word": "美", "pinyin": "měi", "meaning": "красивый", "hint_visible": True},
            {"word": "白富美", "pinyin": "báifùměi", "meaning": "красивая обеспеченная женщина со светлой кожей; стереотипный интернет-идеал", "hint_visible": False},
        ],
        "answers": [
            "Все говорят, что она очень богата и любит одежду только белого цвета.",
            "Все считают её красивой, обеспеченной девушкой со светлой кожей.",
            "Все говорят, что она успешная художница, которая пишет белой краской.",
        ],
        "correct_index": 1,
        "explanation": (
            "白富美 — женский аналог 高富帅: 白 («светлая кожа»), 富 («богатая»), "
            "美 («красивая»). Это выражение отражает определённый стереотип внешности "
            "и достатка, а не объективный стандарт красоты."
        ),
        "wrong_reactions": [
            "О цвете одежды никто не спрашивал. Хотя стажёр уже открыл каталог белых рубашек.",
            "",
            "Белая краска здесь вообще ни при чём. Прошу тебя, закрой художественный магазин.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "他们在网上打起了口水战。",
        "pinyin": "Tāmen zài wǎngshàng dǎ qǐ le kǒushuǐzhàn.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Под публикацией компании два пользователя написали уже по тридцать "
            "возмущённых комментариев, но ни один не собирается уступать."
        ),
        "words": [
            {"word": "他们", "pinyin": "tāmen", "meaning": "они", "hint_visible": True},
            {"word": "在网上", "pinyin": "zài wǎngshàng", "meaning": "в интернете", "hint_visible": True},
            {"word": "打起了", "pinyin": "dǎ qǐ le", "meaning": "затевать; начинать (здесь о споре)", "hint_visible": True},
            {"word": "口", "pinyin": "kǒu", "meaning": "рот", "hint_visible": True},
            {"word": "水", "pinyin": "shuǐ", "meaning": "вода", "hint_visible": True},
            {"word": "战", "pinyin": "zhàn", "meaning": "война; сражение", "hint_visible": True},
            {"word": "口水战", "pinyin": "kǒushuǐzhàn", "meaning": "словесная перепалка; война комментариев", "hint_visible": False},
        ],
        "answers": [
            "Они в интернете устроили соревнование по плевкам.",
            "Они в интернете начали обсуждать дефицит питьевой воды.",
            "Они развернули в интернете ожесточённую словесную перепалку.",
        ],
        "correct_index": 2,
        "explanation": (
            "口水战 буквально напоминает «войну слюной», но означает словесную "
            "перепалку, обмен нападками и взаимными обвинениями. Выражение употребляется "
            "не только в интернете; здесь контекст указывает именно на спор в комментариях."
        ),
        "wrong_reactions": [
            "Если они начнут плеваться через экран, я лично выключу интернет.",
            "Вода у нас есть. А вот конструктивного диалога, похоже, не осталось.",
            "",
        ],
        "wrong_images": ["images/mr_li_horrified.png", "images/mr_li_neutral.png", ""],
    },
    {
        "chinese": "看到别人升职，他又变成柠檬精了。",
        "pinyin": "Kàndào biérén shēngzhí, tā yòu biànchéng níngméngjīng le.",
        "level": "intermediate",
        "category": "internet_slang",
        "pack": "internet_slang",
        "context": (
            "Коллегу повысили, а стажёр тут же начал говорить, "
            "что ему просто повезло и должность на самом деле не такая уж хорошая."
        ),
        "words": [
            {"word": "看到", "pinyin": "kàndào", "meaning": "увидеть; узнав о чём-либо", "hint_visible": True},
            {"word": "别人", "pinyin": "biérén", "meaning": "другие люди; кто-то другой", "hint_visible": True},
            {"word": "升职", "pinyin": "shēngzhí", "meaning": "получить повышение по работе", "hint_visible": True},
            {"word": "他", "pinyin": "tā", "meaning": "он", "hint_visible": True},
            {"word": "又", "pinyin": "yòu", "meaning": "опять", "hint_visible": True},
            {"word": "变成", "pinyin": "biànchéng", "meaning": "превратиться; стать", "hint_visible": True},
            {"word": "柠檬", "pinyin": "níngméng", "meaning": "лимон", "hint_visible": True},
            {"word": "精", "pinyin": "jīng", "meaning": "дух; сущность; существо (в сказочных названиях)", "hint_visible": True},
            {"word": "柠檬精", "pinyin": "níngméngjīng", "meaning": "завистник, которого «кислит» от чужих успехов", "hint_visible": False},
        ],
        "answers": [
            "Увидев чужое повышение, он снова начал завидовать.",
            "Увидев чужое повышение, он снова стал настоящим любителем лимонов.",
            "Увидев чужое повышение, он решил открыть магазин цитрусовых.",
        ],
        "correct_index": 0,
        "explanation": (
            "柠檬精 — шутливое название завистливого человека. Лимон ассоциируется "
            "с кислым вкусом, а 酸 в китайском разговорном языке может намекать на зависть. "
            "Здесь стажёр обесценивает успех коллеги, потому что ему завидно."
        ),
        "wrong_reactions": [
            "",
            "Лимоны тут ни при чём. Хотя кислое выражение лица очень подходит.",
            "Сначала пусть научится работать, потом уже займётся торговлей цитрусами.",
        ],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_horrified.png"],
    },

    {
        "chinese": "半是蜜糖半是伤",
        "pinyin": "Bàn shì mìtáng, bàn shì shāng.",
        "level": "intermediate",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стриминг готовит русское название романтической дорамы. "
            "Стажёр предлагает ориентироваться на международное название "
            "Love Is Sweet («Любовь сладка»). "
            "Господин Ли просит сравнить его с китайским оригиналом."
        ),
        "prompt": "Какой важный смысловой элемент теряется в английской адаптации?",
        "words": [
            {"word": "半", "pinyin": "bàn", "meaning": "половина; наполовину", "hint_visible": True},
            {"word": "是", "pinyin": "shì", "meaning": "быть; являться", "hint_visible": False},
            {"word": "蜜糖", "pinyin": "mìtáng", "meaning": "мёд; сладость", "hint_visible": True},
            {"word": "伤", "pinyin": "shāng", "meaning": "рана; боль; причинять боль", "hint_visible": False},
            {
                "word": "半是蜜糖半是伤",
                "pinyin": "bàn shì mìtáng bàn shì shāng",
                "meaning": "образное противопоставление сладости и боли",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Упоминание о том, что любовь приносит не только сладость, но и боль.",
            "Указание на то, что главные герои работают в кондитерской.",
            "Противопоставление любви и дружбы.",
        ],
        "correct_index": 0,
        "explanation": (
            "半是蜜糖半是伤 противопоставляет сладость и боль. "
            "Английское Love Is Sweet сохраняет только положительную часть образа. "
            "Это маркетинговая адаптация, а не буквальный перевод."
        ),
        "wrong_reactions": [
            "",
            "Стажёр, сахар в названии ещё не означает кондитерскую.",
            "А дружбу ты откуда взял? Из соседнего сценария?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "东宫",
        "pinyin": "Dōnggōng.",
        "level": "intermediate",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стажёр переводит название исторической дорамы "
            "как «Дворец на востоке». "
            "Международное название сериала — Goodbye My Princess "
            "(«Прощай, моя принцесса»). "
            "Господин Ли просит проверить исторический смысл оригинала."
        ),
        "prompt": "Что важно учитывать при переводе 东宫?",
        "words": [
            {"word": "东", "pinyin": "dōng", "meaning": "восток; восточный", "hint_visible": True},
            {"word": "宫", "pinyin": "gōng", "meaning": "дворец", "hint_visible": True},
            {
                "word": "东宫",
                "pinyin": "dōnggōng",
                "meaning": (
                    "Восточный дворец; исторически также резиденция "
                    "и окружение наследного принца"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Название обязательно обозначает дворец, расположенный восточнее столицы.",
            "В историческом контексте оно может быть связано с наследным принцем.",
            "Это устойчивое обозначение дворца императрицы.",
        ],
        "correct_index": 1,
        "explanation": (
            "东宫 буквально означает «Восточный дворец», "
            "но в историческом контексте связано с наследным принцем. "
            "Поэтому одного географического толкования недостаточно."
        ),
        "wrong_reactions": [
            "И карту приложи, стажёр. Раз уж решил заниматься географией.",
            "",
            "Стажёр, тебе не мешало бы заняться историей.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "三生三世十里桃花",
        "pinyin": "Sān shēng sān shì shí lǐ táohuā.",
        "level": "intermediate",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стажёр прислал название дорамы Eternal Love "
            "(«Вечная любовь»): «Три жизни, три мира, "
            "десять километров персиковых цветов». "
            "Господин Ли внимательно смотрит на число десять."
        ),
        "prompt": "Какую конкретную ошибку допустил стажёр?",
        "words": [
            {"word": "三", "pinyin": "sān", "meaning": "три", "hint_visible": True},
            {"word": "生", "pinyin": "shēng", "meaning": "жизнь; рождение", "hint_visible": True},
            {"word": "世", "pinyin": "shì", "meaning": "поколение; эпоха; мир"},
            {"word": "十", "pinyin": "shí", "meaning": "десять", "hint_visible": True},
            {"word": "桃花", "pinyin": "táohuā", "meaning": "персиковые цветы", "hint_visible": True},
            {
                "word": "里",
                "pinyin": "lǐ",
                "meaning": (
                    "ли — китайская единица длины; "
                    "в современной КНР равна 500 метрам"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "桃花 означает цветы сливы, а не персика.",
            "三世 обязательно означает три исторические династии.",
            "里 — это не километр, а китайская единица расстояния.",
        ],
        "correct_index": 2,
        "explanation": (
            "里 — китайская единица длины, а не километр. "
            "В современной системе десять ли соответствуют пяти километрам. "
            "Однако в художественном названии лучше сохранить "
            "«десять ли», чтобы передать оригинальный образ."
        ),
        "wrong_reactions": [
            "Стажёр, персики пока оставь в покое.",
            "Три династии? Ты решил переписать историю Китая?",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "隐秘的角落",
        "pinyin": "Yǐnmì de jiǎoluò.",
        "level": "intermediate",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Криминальный сериал получил международное название "
            "The Bad Kids («Плохие дети»). "
            "Стажёр утверждает, что это дословный перевод китайского оригинала."
        ),
        "prompt": "Как оценить утверждение стажёра?",
        "words": [
            {"word": "隐秘", "pinyin": "yǐnmì", "meaning": "скрытый; тайный", "hint_visible": True},
            {"word": "的", "pinyin": "de", "meaning": "частица определения", "hint_visible": True},
            {"word": "角落", "pinyin": "jiǎoluò", "meaning": "уголок; укромное место", "hint_visible": True},
            {
                "word": "隐秘的角落",
                "pinyin": "yǐnmì de jiǎoluò",
                "meaning": "«Скрытый уголок»; оригинальное название сериала",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Это маркетинговая адаптация: оригинал говорит о скрытом месте, а не прямо о плохих детях.",
            "Это точный перевод: 隐秘 означает «плохой», а 角落 — «дети».",
            "Это ошибка: название The Bad Kids относится к совершенно другому жанру.",
        ],
        "correct_index": 0,
        "explanation": (
            "隐秘的角落 буквально означает «Скрытый уголок». "
            "The Bad Kids смещает внимание на персонажей. "
            "Такая адаптация может работать для криминального сериала, "
            "но дословным переводом не является."
        ),
        "wrong_reactions": [
            "",
            "Стажёр, где ты покупал этот словарь? Верни его.",
            "Жанр ты тоже решил определять по настроению?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "庆余年",
        "pinyin": "Qìng yú nián.",
        "level": "advanced",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стажёр увидел международное название Joy of Life "
            "(«Радость жизни») и уверяет господина Ли, "
            "что каждый элемент английского названия "
            "буквально присутствует в китайском оригинале."
        ),
        "prompt": "Что следует объяснить стажёру?",
        "words": [
            {"word": "庆", "pinyin": "qìng", "meaning": "праздновать; торжествовать"},
            {"word": "余", "pinyin": "yú", "meaning": "оставшийся; остаток"},
            {"word": "年", "pinyin": "nián", "meaning": "год; годы"},
            {
                "word": "余年",
                "pinyin": "yúnián",
                "meaning": "оставшиеся годы жизни",
                "hint_visible": False,
            },
            {
                "word": "庆余年",
                "pinyin": "qìng yú nián",
                "meaning": (
                    "литературное название с несколькими смысловыми "
                    "ассоциациями; Joy of Life — международная адаптация"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Joy of Life буквально повторяет все китайские слова.",
            "余年 означает исключительно молодость и беззаботность.",
            "Английское название адаптирует смысл, но не воспроизводит структуру оригинала.",
        ],
        "correct_index": 2,
        "explanation": (
            "余年 может означать «оставшиеся годы жизни». "
            "Joy of Life не является пословным переводом 庆余年. "
            "Название требует литературного осмысления; "
            "в контексте произведения возможны дополнительные "
            "ассоциации с названием династии 庆."
        ),
        "wrong_reactions": [
            "Ты уверен, что видишь в китайском слове слово joy?",
            "Стажёр, оставшиеся годы не обязательно беззаботные.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "香蜜沉沉烬如霜",
        "pinyin": "Xiāng mì chén chén jìn rú shuāng.",
        "level": "advanced",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стажёр готовит название фэнтезийной дорамы Ashes of Love "
            "(«Пепел любви»). Он предлагает буквальный вариант "
            "«Сладкий мёд, тихая ночь» и утверждает, "
            "что передал все основные образы китайского оригинала."
        ),
        "prompt": "Какие образы стажёр потерял или заменил?",
        "words": [
            {"word": "香", "pinyin": "xiāng", "meaning": "ароматный; душистый"},
            {"word": "蜜", "pinyin": "mì", "meaning": "мёд; нектар"},
            {"word": "沉沉", "pinyin": "chénchén", "meaning": "глубокий; тяжёлый; насыщенный"},
            {"word": "如", "pinyin": "rú", "meaning": "подобно; словно"},
            {
                "word": "烬",
                "pinyin": "jìn",
                "meaning": "пепел; тлеющие остатки",
                "hint_visible": False,
            },
            {
                "word": "霜",
                "pinyin": "shuāng",
                "meaning": "иней; изморозь",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Образы цветущей вишни и весеннего дождя.",
            "Образы пепла и инея.",
            "Образы ветра и морских волн.",
        ],
        "correct_index": 1,
        "explanation": (
            "В 香蜜沉沉烬如霜 присутствуют образы душистого мёда, "
            "пепла и инея. 烬 означает «пепел», 霜 — «иней». "
            "Международное Ashes of Love тоже является адаптацией, "
            "а не полным буквальным переводом."
        ),
        "wrong_reactions": [
            "Вишня и дождь уже подали заявление на участие в другом сериале.",
            "",
            "Стажёр, ты случайно не переводишь прогноз погоды?",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "枭起青壤",
        "pinyin": "Xiāo qǐ qīng rǎng.",
        "level": "advanced",
        "category": "cdrama_titles",
        "pack": "cdrama_titles",
        "context": (
            "Стриминг готовит локализацию мистического сериала "
            "Love on the Turquoise Land («Любовь на бирюзовой земле»). "
            "Стажёр утверждает, что китайский оригинал буквально "
            "содержит слова «любовь» и «бирюзовый»."
        ),
        "prompt": "В чём ошибка стажёра?",
        "words": [
            {"word": "起", "pinyin": "qǐ", "meaning": "подниматься; возникать"},
            {"word": "青", "pinyin": "qīng", "meaning": "зелёный; сине-зелёный; тёмный"},
            {"word": "壤", "pinyin": "rǎng", "meaning": "земля; почва"},
            {
                "word": "枭",
                "pinyin": "xiāo",
                "meaning": (
                    "сова; в переносных сочетаниях может обозначать "
                    "грозную или опасную фигуру"
                ),
                "hint_visible": False,
            },
            {
                "word": "枭起青壤",
                "pinyin": "xiāo qǐ qīng rǎng",
                "meaning": (
                    "образное название мистического произведения, "
                    "не содержащее прямого упоминания любви"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "В китайском названии речь исключительно о романтических отношениях.",
            "青壤 — это официальное китайское обозначение бирюзы как минерала.",
            "Английская версия добавляет романтический акцент, которого прямо нет в китайских словах.",
        ],
        "correct_index": 2,
        "explanation": (
            "枭起青壤 — образное название с загадочной атмосферой. "
            "青 связано с цветом, 壤 означает «земля», "
            "а 枭 несёт другие ассоциации, не связанные напрямую с любовью. "
            "Love on the Turquoise Land подчёркивает романтическую составляющую сериала."
        ),
        "wrong_reactions": [
            "И где же ты нашёл слово «любовь», стажёр?",
            "Стажёр, земля ещё не стала драгоценным камнем.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        'chinese': '水龙吟',
        'pinyin': 'Shuǐ lóng yín.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Стриминг готовит карточку фэнтезийной дорамы Whispers of Fate (2025). Стажёр уверяет, что '
                    'китайское название буквально означает «Шёпот судьбы». Господин Ли просит проверить оригинал.',
        'prompt': 'Какое объяснение точнее?',
        'words': [{'word': '水', 'pinyin': 'shuǐ', 'meaning': 'вода', 'hint_visible': True},
                {'word': '龙', 'pinyin': 'lóng', 'meaning': 'дракон', 'hint_visible': True},
                {'word': '吟', 'pinyin': 'yín', 'meaning': 'напевать; декламировать', 'hint_visible': True},
                {'word': '水龙吟',
                    'pinyin': 'shuǐ lóng yín',
                    'meaning': 'название традиционной поэтической формы (ципай); образно «песнь водяного дракона»',
                    'hint_visible': False}],
        'answers': ['В оригинале прямо говорится о предсказаниях судьбы.',
                    'Это название традиционной поэтической формы; английская версия передаёт атмосферу, а не '
                    'буквальные слова.',
                    'Китайское название означает «тихий шёпот у реки».'],
        'correct_index': 1,
        'explanation': '水龙吟 — известное название мелодико-строфической модели для стихов цы (词牌名). Иероглифы '
                        'вызывают образы воды, дракона и пения, но «судьба» в них не названа. Whispers of Fate — '
                        'адаптированное международное название.',
        'wrong_reactions': ['Покажи мне в этих трёх иероглифах слово «судьба».',
                            '',
                            'Шёпот? Стажёр, там дракон. У него, возможно, другие планы на громкость.'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '良言写意',
        'pinyin': 'Liángyán xiěyì.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Стажёр переводит название романтического сериала Lie to Love (2021) как «Ложь ради любви» и '
                    'заявляет, что слова «ложь» и «любовь» написаны и в китайском названии.',
        'prompt': 'Что он упустил?',
        'words': [{'word': '良言', 'pinyin': 'liángyán', 'meaning': 'добрые, хорошие слова', 'hint_visible': True},
                {'word': '写意',
                    'pinyin': 'xiěyì',
                    'meaning': 'живопись свободной манеры; передавать суть, настроение',
                    'hint_visible': True},
                {'word': '良',
                    'pinyin': 'liáng',
                    'meaning': 'хороший; также иероглиф в имени героя',
                    'hint_visible': False},
                {'word': '写意', 'pinyin': 'Xiěyì', 'meaning': 'имя героини Су Сеи (苏写意)', 'hint_visible': False}],
        'answers': ['Китайский оригинал буквально говорит о лжи и любви.',
                    '写意 означает исключительно «признаться в любви».',
                    'В названии есть игра слов и перекличка с именами героев; английское название не является '
                    'пословным переводом.'],
        'correct_index': 2,
        'explanation': '良言 обычно связано с добрыми словами, а 写意 — с художественной передачей смысла или '
                        'настроения. В названии также слышится игра с именами героев 厉择良 и 苏写意. Lie to Love отражает '
                        'сюжетный мотив, но не буквальное значение китайских слов.',
        'wrong_reactions': ['Ложь? Я вижу хорошие слова. У тебя словарь наизнанку?',
                            'Если бы признания в любви переводились так просто, у нас бы не было отдела '
                            'локализации.',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
    {
        'chinese': '月上重火',
        'pinyin': 'Yuè shàng Chónghuǒ.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Для дорамы And the Winner Is Love (2020) стажёр предлагает буквальный перевод «Луна побеждает '
                    'огонь». Господин Ли подозревает, что стажёр опять выдумал соревнование.',
        'prompt': 'Что важно учесть?',
        'words': [{'word': '月', 'pinyin': 'yuè', 'meaning': 'луна', 'hint_visible': True},
                {'word': '上', 'pinyin': 'shàng', 'meaning': 'над; подниматься', 'hint_visible': True},
                {'word': '重火',
                    'pinyin': 'Chónghuǒ',
                    'meaning': 'часть названия дворца/школы 重火宫, имя собственное',
                    'hint_visible': False},
                {'word': '重火宫',
                    'pinyin': 'Chónghuǒ Gōng',
                    'meaning': 'дворец Чунхо — организация в сюжете',
                    'hint_visible': False}],
        'answers': ['重火 связано с названием организации в сюжете, а не с победой луны над огнём.',
                    '上 всегда означает «побеждать соперника».',
                    'Английское название дословно описывает лунное затмение.'],
        'correct_index': 0,
        'explanation': '月上重火 использует образ луны и 重火 — часть имени 重火宫, важной организации в мире сериала. В '
                        'иероглифах нет слова «победитель»; And the Winner Is Love — свободная международная '
                        'адаптация.',
        'wrong_reactions': ['',
                            'Победа над огнём? Ты переводишь турнир пожарных?',
                            'Причём здесь затмение? У нас в сценарии и так хватает катастроф.'],
        'wrong_images': ['', 'images/mr_li_neutral.png', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '猎罪图鉴',
        'pinyin': 'Liè zuì tújiàn.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Криминальную дораму Under the Skin (2022) стажёр собирается рекламировать как историю о '
                    'болезнях кожи. Господин Ли просит сначала разобрать китайские иероглифы.',
        'prompt': 'Какая тема ближе к китайскому названию?',
        'words': [{'word': '猎', 'pinyin': 'liè', 'meaning': 'охотиться; выслеживать', 'hint_visible': True},
                {'word': '罪', 'pinyin': 'zuì', 'meaning': 'преступление; вина', 'hint_visible': True},
                {'word': '图', 'pinyin': 'tú', 'meaning': 'изображение; рисунок', 'hint_visible': True},
                {'word': '鉴', 'pinyin': 'jiàn', 'meaning': 'справочник; альбом; различать', 'hint_visible': True},
                {'word': '图鉴',
                    'pinyin': 'tújiàn',
                    'meaning': 'иллюстрированный справочник',
                    'hint_visible': False}],
        'answers': ['Косметология и уход за кожей.',
                    'Поиск преступников, связанный с изображениями и портретами.',
                    'Ремонт повреждённых картин в музее.'],
        'correct_index': 1,
        'explanation': '猎罪图鉴 сочетает идеи розыска преступлений и изображений/иллюстрированного справочника. Сериал '
                        'рассказывает о полицейском художнике-портретисте. Under the Skin — образная англоязычная '
                        'адаптация, а не указание на дерматологию.',
        'wrong_reactions': ['Стажёр, мы разыскиваем преступников, а не подбираем крем.',
                            '',
                            'Музей? У нас отдел уголовных расследований, а не реставрационная мастерская.'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '鬓边不是海棠红',
        'pinyin': 'Bìn biān bú shì hǎitáng hóng.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Стажёр уверяет, что Winter Begonia (2020) можно дословно перевести как «Зимняя бегония». '
                    'Господин Ли открывает китайский оригинал и не находит там зимы.',
        'prompt': 'Что действительно содержится в оригинале?',
        'words': [{'word': '鬓边', 'pinyin': 'bìnbiān', 'meaning': 'у виска; возле бакенбардов', 'hint_visible': True},
                {'word': '不是', 'pinyin': 'bú shì', 'meaning': 'не является; это не', 'hint_visible': True},
                {'word': '海棠',
                    'pinyin': 'hǎitáng',
                    'meaning': 'китайская декоративная яблоня (цветы хайтан); в названиях часто передаётся как '
                            '«бегония»',
                    'hint_visible': True},
                {'word': '红', 'pinyin': 'hóng', 'meaning': 'красный; алый', 'hint_visible': True},
                {'word': '冬', 'pinyin': 'dōng', 'meaning': 'зима', 'hint_visible': False}],
        'answers': ['В оригинале описано, как цветы распускаются зимой.',
                    'В названии сказано, что бегония растёт у зимнего дворца.',
                    'В названии есть виски, цветы хайтан и красный цвет; слова «зима» в нём нет.'],
        'correct_index': 2,
        'explanation': '鬓边不是海棠红 — поэтичная фраза с образами висков и красных цветов хайтан. Английское Winter '
                        'Begonia короче и не повторяет отрицательную конструкцию китайского названия; слова «зима» в '
                        'оригинале нет.',
        'wrong_reactions': ['Стажёр, найди мне иероглиф 冬. Я подожду.',
                            'Дворец-то ты откуда взял? Из рекламы другого сериала?',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
    {
        'chinese': '暗河传',
        'pinyin': 'Ànhé zhuàn.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Господин Ли сравнивает китайское 暗河传 и международное Blood River (2025). Стажёр уверяет, что '
                    'иероглиф 暗 прямо означает «кровь».',
        'prompt': 'Какая версия точнее?',
        'words': [{'word': '暗', 'pinyin': 'àn', 'meaning': 'тёмный; скрытый', 'hint_visible': True},
                {'word': '河', 'pinyin': 'hé', 'meaning': 'река', 'hint_visible': True},
                {'word': '传', 'pinyin': 'zhuàn', 'meaning': 'повесть; предание; хроника', 'hint_visible': True},
                {'word': '血', 'pinyin': 'xuè', 'meaning': 'кровь', 'hint_visible': False},
                {'word': '暗河',
                    'pinyin': 'Ànhé',
                    'meaning': '«Тёмная река»; название организации убийц в сюжете',
                    'hint_visible': False}],
        'answers': ['暗河 — «Тёмная река», также название организации; Blood River усиливает мрачный образ.',
                    '暗 — это другое написание слова «кровь».',
                    '传 означает «река», а 河 — «легенда».'],
        'correct_index': 0,
        'explanation': '暗河 буквально связано с «тёмной рекой» и является названием организации убийц в сериале. 传 — '
                        '«предание», «повесть». В оригинале нет иероглифа 血 («кровь»), так что Blood River — '
                        'адаптация, а не дословный перевод.',
        'wrong_reactions': ['',
                            'Если 暗 значит «кровь», почему у нас в словарях написано «тёмный»?',
                            'Стажёр, ты не только переводишь наоборот, но и читаешь справа налево?'],
        'wrong_images': ['', 'images/mr_li_neutral.png', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '九重紫',
        'pinyin': 'Jiǔ chóng zǐ.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Платформа предлагает международное название Blossom (2024). Стажёр говорит, что оригинал '
                    'буквально означает «Цветение» и не содержит ни чисел, ни цветов.',
        'prompt': 'Что он проигнорировал?',
        'words': [{'word': '九', 'pinyin': 'jiǔ', 'meaning': 'девять', 'hint_visible': True},
                {'word': '重', 'pinyin': 'chóng', 'meaning': 'слой; уровень; многократный', 'hint_visible': True},
                {'word': '紫', 'pinyin': 'zǐ', 'meaning': 'пурпурный; фиолетовый', 'hint_visible': True},
                {'word': '九重紫',
                    'pinyin': 'jiǔ chóng zǐ',
                    'meaning': 'образное название, буквально «девять слоёв пурпура»',
                    'hint_visible': False}],
        'answers': ['Упоминание девяти растений и цветущей весны.',
                    'Число девять и образ многослойного пурпурного цвета.',
                    'Прямое упоминание цветущих персиков.'],
        'correct_index': 1,
        'explanation': '九重紫 содержит 九 («девять»), 重 («слой», «многократность») и 紫 («пурпурный»). Это образное '
                        'название; Blossom передаёт иной, более простой для международной аудитории образ. '
                        'Буквального слова «цветение» в оригинале нет.',
        'wrong_reactions': ['Не нужно выращивать девять кустов. Нужно прочитать три иероглифа.',
                            '',
                            'Персики снова? Стажёр, мы уже закончили с 桃花!'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '照镜辞',
        'pinyin': 'Zhào jìng cí.',
        'level': 'advanced',
        'category': 'cdrama_titles',
        'pack': 'cdrama_titles',
        'context': 'Дорама Echoes of the Self (2025) получила красивое английское название. Стажёр говорит, что в '
                    'оригинале обязательно есть слова «эхо» и «я». Господин Ли просит прочитать иероглифы.',
        'prompt': 'Как лучше описать расхождение?',
        'words': [{'word': '照', 'pinyin': 'zhào', 'meaning': 'смотреться; отражать; освещать', 'hint_visible': True},
                {'word': '镜', 'pinyin': 'jìng', 'meaning': 'зеркало', 'hint_visible': True},
                {'word': '辞',
                    'pinyin': 'cí',
                    'meaning': 'прощаться; речь, слова; литературное произведение',
                    'hint_visible': True},
                {'word': '照镜', 'pinyin': 'zhào jìng', 'meaning': 'смотреться в зеркало', 'hint_visible': False}],
        'answers': ['В китайском названии прямо названы звуки и эхо.',
                    '辞 однозначно означает «двойник из будущего».',
                    'Оригинал строится вокруг образа зеркала; английская версия свободно интерпретирует тему '
                    'личности и отражения.'],
        'correct_index': 2,
        'explanation': '照镜辞 включает образы смотрения в зеркало и 辞 — многозначного книжного элемента (слова, '
                        'прощание, литературное произведение). Однозначный буквальный перевод без контекста '
                        'затруднителен. Echoes of the Self свободно развивает тему отражения и личности, а не '
                        'повторяет все иероглифы.',
        'wrong_reactions': ['Если тут эхо, покажи мне, где оно написано.',
                            'Будущее? Давай сначала разберёмся с настоящим переводом.',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
    {
        "chinese": "聪明反被聪明误",
        "pinyin": "Cōngmíng fǎn bèi cōngmíng wù.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Стажёр решил обойти систему проверки переводов, "
            "чтобы сдать работу быстрее. В результате программа "
            "удалила его последние изменения. "
            "Господин Ли комментирует ситуацию."
        ),
        "prompt": "Что здесь означает 聪明反被聪明误?",
        "words": [
            {"word": "聪明", "pinyin": "cōngmíng", "meaning": "умный; сообразительный"},
            {"word": "反", "pinyin": "fǎn", "meaning": "наоборот; напротив"},
            {"word": "被", "pinyin": "bèi", "meaning": "показатель пассивной конструкции"},
            {"word": "误", "pinyin": "wù", "meaning": "ошибка; ошибаться; вредить"},
            {
                "word": "聪明反被聪明误",
                "pinyin": "cōngmíng fǎn bèi cōngmíng wù",
                "meaning": "перехитрить самого себя; пострадать от собственной хитрости",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Стажёр оказался слишком глупым для этой работы.",
            "Стажёр перехитрил самого себя.",
            "Стажёр доказал, что он умнее остальных.",
        ],
        "correct_index": 1,
        "explanation": (
            "聪明反被聪明误 описывает ситуацию, когда человек "
            "пытается поступить хитро или умно, но его собственная "
            "хитрость оборачивается против него. "
            "По-русски можно сказать «перехитрил самого себя»."
        ),
        "wrong_reactions": [
            "Я не говорил, что он глупый. Хотя повод задуматься имеется.",
            "",
            "Умнее остальных? Его работу только что уничтожила кнопка.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "明天就要汇报了，他才开始临时抱佛脚。",
        "pinyin": "Míngtiān jiù yào huìbào le, tā cái kāishǐ línshí bào fójiǎo.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Коллеги обсуждают, как один из сотрудников готовится "
            "к завтрашней презентации."
        ),
        "words": [
            {
                "word": "明天",
                "pinyin": "míngtiān",
                "meaning": "завтра",
                "hint_visible": True,
            },
            {
                "word": "就要……了",
                "pinyin": "jiù yào... le",
                "meaning": "уже скоро; вот-вот произойдёт",
                "hint_visible": True,
            },
            {
                "word": "汇报",
                "pinyin": "huìbào",
                "meaning": "докладывать; представлять отчёт или презентацию",
                "hint_visible": True,
            },
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
                "hint_visible": True,
            },
            {
                "word": "才",
                "pinyin": "cái",
                "meaning": "только сейчас; лишь (позже ожидаемого)",
                "hint_visible": True,
            },
            {
                "word": "开始",
                "pinyin": "kāishǐ",
                "meaning": "начинать",
                "hint_visible": True,
            },
            {
                "word": "临时",
                "pinyin": "línshí",
                "meaning": "временный; срочный; незапланированный",
                "hint_visible": True,
            },
            {
                "word": "抱",
                "pinyin": "bào",
                "meaning": "обнимать; хвататься за что-либо",
                "hint_visible": True,
            },
            {
                "word": "佛脚",
                "pinyin": "fójiǎo",
                "meaning": "ноги Будды (佛 — Будда, 脚 — нога, ступня)",
                "hint_visible": True,
            },
            {
                "word": "临时抱佛脚",
                "pinyin": "línshí bào fójiǎo",
                "meaning": "спохватиться и судорожно готовиться в последний момент; хвататься за учёбу или работу перед самым сроком",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он начал подготовку заранее, но только сейчас попросил помощи.",
            "Он готовился понемногу и закончил всё перед выступлением.",
            "Он спохватился и начал срочно готовиться лишь накануне выступления.",
        ],
        "correct_index": 2,
        "explanation": (
            "临时抱佛脚 буквально — «хвататься за ноги Будды в последний момент». "
            "Выражение означает пытаться наскоро подготовиться или исправить ситуацию "
            "перед самым дедлайном. Это старая идиома, а не специально интернет-слово."
        ),
        "wrong_reactions": [
            "Помощи? Он материалы-то впервые открыл сегодня.",
            "Если бы он готовился понемногу, я бы сейчас не пил третий кофе.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "举一反三",
        "pinyin": "Jǔ yī fǎn sān.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Господин Ли объяснил стажёру одну типичную "
            "ошибку перевода. Теперь он надеется, что стажёр "
            "самостоятельно распознает похожие ошибки "
            "в остальных документах."
        ),
        "prompt": "Чего господин Ли ожидает от стажёра?",
        "words": [
            {"word": "举", "pinyin": "jǔ", "meaning": "поднимать; приводить пример"},
            {"word": "一", "pinyin": "yī", "meaning": "один"},
            {"word": "反", "pinyin": "fǎn", "meaning": "обращать; выводить по аналогии"},
            {"word": "三", "pinyin": "sān", "meaning": "три"},
            {
                "word": "举一反三",
                "pinyin": "jǔ yī fǎn sān",
                "meaning": "делать выводы по одному примеру; применять знания по аналогии",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Чтобы он применял одно правило ко всем переводам без исключения.",
            "Чтобы он запоминал исправленные примеры и воспроизводил их в похожих документах.",
            "Чтобы он научился делать выводы по одному примеру.",
        ],
        "correct_index": 2,
        "explanation": (
            "举一反三 буквально связано с идеей вывести три "
            "из одного. Выражение означает способность "
            "делать выводы по аналогии и применять полученные "
            "знания к новым ситуациям."
        ),
        "wrong_reactions": [
            "Без исключения? Стажёр, у нас даже в правилах бывают исключения.",
            "Ты предлагаешь копировать готовые решения? А думать кто будет?",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "大智若愚",
        "pinyin": "Dà zhì ruò yú.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Новый сотрудник кажется тихим и непримечательным. "
            "Стажёр считает его недалёким. Но вскоре выясняется, "
            "что именно этот человек предложил самое разумное "
            "решение сложной проблемы."
        ),
        "prompt": "Как понимать 大智若愚 в этой ситуации?",
        "words": [
            {"word": "大", "pinyin": "dà", "meaning": "большой; великий"},
            {"word": "智", "pinyin": "zhì", "meaning": "ум; мудрость"},
            {"word": "若", "pinyin": "ruò", "meaning": "словно; как будто"},
            {"word": "愚", "pinyin": "yú", "meaning": "глупый; неразумный"},
            {
                "word": "大智若愚",
                "pinyin": "dà zhì ruò yú",
                "meaning": "по-настоящему мудрый человек может казаться простым или не слишком умным",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Настоящая мудрость не всегда заметна с первого взгляда.",
            "Тихий и скромный человек обязательно обладает большим умом.",
            "По-настоящему умный человек намеренно скрывает свои способности.",
        ],
        "correct_index": 0,
        "explanation": (
            "大智若愚 буквально можно понять как "
            "«великая мудрость кажется глупостью». "
            "Выражение напоминает, что по-настоящему мудрый "
            "человек может выглядеть простым и непримечательным."
        ),
        "wrong_reactions": [
            "",
            "Стажёр, если человек молчит, это ещё не значит, что он гений.",
            "Не обязательно притворяться глупым. Некоторые просто не хвастаются.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "运筹帷幄",
        "pinyin": "Yùnchóu wéiwò.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Команда готовится к запуску большого проекта. "
            "Руководитель распределяет ресурсы, оценивает "
            "риски и продумывает несколько сценариев развития событий."
        ),
        "prompt": "Как лучше передать значение 运筹帷幄?",
        "words": [
            {"word": "运筹", "pinyin": "yùnchóu", "meaning": "планировать; разрабатывать стратегию"},
            {"word": "帷", "pinyin": "wéi", "meaning": "занавес; полог"},
            {"word": "幄", "pinyin": "wò", "meaning": "шатёр; палатка"},
            {
                "word": "运筹帷幄",
                "pinyin": "yùnchóu wéiwò",
                "meaning": "осуществлять стратегическое планирование; умело руководить из центра принятия решений",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Руководитель лично выполняет все задачи вместо команды.",
            "Руководитель разрабатывает стратегию и управляет процессом.",
            "Руководитель скрывает от сотрудников информацию о проекте.",
        ],
        "correct_index": 1,
        "explanation": (
            "运筹帷幄 первоначально связано с образом "
            "стратега, который планирует действия из командного шатра. "
            "В современном языке выражение описывает "
            "умелое стратегическое планирование и руководство."
        ),
        "wrong_reactions": [
            "Он руководитель, стажёр, а не целый отдел в одном лице.",
            "",
            "Полог шатра не означает корпоративную тайну.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "明察秋毫",
        "pinyin": "Míngchá qiūháo.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "В отчёте на сорок страниц господин Ли обнаружил "
            "почти незаметную ошибку в одном числе. "
            "Стажёр удивляется его внимательности."
        ),
        "prompt": "Какое качество описывает 明察秋毫?",
        "words": [
            {"word": "明", "pinyin": "míng", "meaning": "ясный; отчётливый"},
            {"word": "察", "pinyin": "chá", "meaning": "наблюдать; внимательно изучать"},
            {"word": "秋", "pinyin": "qiū", "meaning": "осень"},
            {"word": "毫", "pinyin": "háo", "meaning": "тонкий волосок; мельчайшая частица"},
            {
                "word": "明察秋毫",
                "pinyin": "míngchá qiūháo",
                "meaning": "быть чрезвычайно наблюдательным; замечать даже мельчайшие детали",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Умение быстро выполнять большой объём работы.",
            "Способность предсказывать ошибки до начала проекта.",
            "Исключительная наблюдательность и внимание к деталям.",
        ],
        "correct_index": 2,
        "explanation": (
            "明察秋毫 описывает способность замечать "
            "даже мельчайшие детали. Образ связан с умением "
            "разглядеть тончайший осенний волосок. "
            "Здесь речь о наблюдательности, а не о скорости работы."
        ),
        "wrong_reactions": [
            "Быстро работать и внимательно работать — не одно и то же.",
            "Будущее я не предсказываю. Ошибки нахожу в настоящем.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "青出于蓝",
        "pinyin": "Qīng chū yú lán.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Молодая переводчица прошла обучение у опытного "
            "коллеги. Через несколько лет её работы получили "
            "более высокую оценку, чем переводы наставника."
        ),
        "prompt": "Что означает 青出于蓝 в этой ситуации?",
        "words": [
            {"word": "青", "pinyin": "qīng", "meaning": "сине-зелёный; цвет индиго"},
            {"word": "出", "pinyin": "chū", "meaning": "выходить; происходить из"},
            {"word": "于", "pinyin": "yú", "meaning": "из; от (книжный предлог)"},
            {"word": "蓝", "pinyin": "lán", "meaning": "синий; здесь растение, из которого получают краситель"},
            {
                "word": "青出于蓝",
                "pinyin": "qīng chū yú lán",
                "meaning": "ученик превосходит учителя; новое поколение может превзойти наставников",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Учитель всегда остаётся лучшим в своём деле.",
            "Ученик может превзойти своего учителя.",
            "Талант невозможно развить с помощью обучения.",
        ],
        "correct_index": 1,
        "explanation": (
            "青出于蓝 связано с образом красителя индиго, "
            "получаемого из растения. В полном выражении "
            "говорится, что цвет красителя ярче исходного растения. "
            "Переносный смысл — ученик может превзойти учителя."
        ),
        "wrong_reactions": [
            "Как приятно было бы мне в это верить.",
            "",
            "Стажёр, обучение существует не просто для украшения резюме.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "画蛇添足",
        "pinyin": "Huà shé tiān zú.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Дизайнер закончил лаконичный рекламный баннер. Стажёр решил добавить "
            "к нему пять логотипов, три лозунга и анимацию. Клиент попросил всё вернуть обратно."
        ),
        "prompt": "Как господин Ли охарактеризует действия стажёра?",
        "words": [
            {"word": "画", "pinyin": "huà", "meaning": "рисовать", "hint_visible": True},
            {"word": "蛇", "pinyin": "shé", "meaning": "змея", "hint_visible": True},
            {"word": "添", "pinyin": "tiān", "meaning": "добавлять", "hint_visible": True},
            {"word": "足", "pinyin": "zú", "meaning": "нога; ступня", "hint_visible": True},
            {"word": "画蛇添足", "pinyin": "huà shé tiān zú", "meaning": "добавить ненужное и испортить хорошее дело", "hint_visible": False},
        ],
        "answers": [
            "Стажёр добавил лишнего и испортил хороший результат.",
            "Стажёр исправил недочёты, которых не заметил дизайнер.",
            "Стажёр придумал оригинальный способ привлечь внимание клиента.",
        ],
        "correct_index": 0,
        "explanation": (
            "画蛇添足 буквально означает «нарисовать змее ноги». Так говорят, "
            "когда человек добавляет к уже законченному делу ненужные детали "
            "и в результате только портит его."
        ),
        "wrong_reactions": [
            "",
            "Недочёты? Баннер был готов, пока ты не решил улучшить всё сразу.",
            "Внимание клиента ты привлёк. Особенно к кнопке «Отменить изменения».",
        ],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "亡羊补牢",
        "pinyin": "Wáng yáng bǔ láo.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "После утечки одного рабочего файла команда наконец включила резервное копирование "
            "и пересмотрела права доступа. Господин Ли считает, что меры всё ещё имеют смысл."
        ),
        "prompt": "Что означает 亡羊补牢?",
        "words": [
            {"word": "亡", "pinyin": "wáng", "meaning": "потерять; погибнуть", "hint_visible": True},
            {"word": "羊", "pinyin": "yáng", "meaning": "овца", "hint_visible": True},
            {"word": "补", "pinyin": "bǔ", "meaning": "чинить; исправлять", "hint_visible": True},
            {"word": "牢", "pinyin": "láo", "meaning": "загон для скота (в этой идиоме)", "hint_visible": True},
            {"word": "亡羊补牢", "pinyin": "wáng yáng bǔ láo", "meaning": "исправлять упущения после потери, чтобы избежать новых", "hint_visible": False},
        ],
        "answers": [
            "После первой неудачи любые меры уже бесполезны.",
            "Даже после потери стоит исправить проблему, чтобы она не повторилась.",
            "Лучше скрыть потерю, чем сообщать о ней руководству.",
        ],
        "correct_index": 1,
        "explanation": (
            "亡羊补牢 — «чинить загон после того, как пропали овцы». "
            "Смысл не в бесполезности запоздалых мер: исправление ошибки "
            "может предотвратить дальнейшие потери."
        ),
        "wrong_reactions": [
            "Если бы это было бесполезно, зачем я вообще согласовывал резервные копии?",
            "",
            "Скрыть утечку? Стажёр, мне нужны исправления, а не новые проблемы.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "纸上谈兵",
        "pinyin": "Zhǐ shàng tán bīng.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Стажёр написал огромный план оптимизации работы отдела, "
            "но ни разу не проверил, выполнимы ли его предложения на практике."
        ),
        "prompt": "В чём проблема подхода стажёра?",
        "words": [
            {"word": "纸", "pinyin": "zhǐ", "meaning": "бумага", "hint_visible": True},
            {"word": "上", "pinyin": "shàng", "meaning": "на; сверху", "hint_visible": True},
            {"word": "谈", "pinyin": "tán", "meaning": "рассуждать; обсуждать", "hint_visible": True},
            {"word": "兵", "pinyin": "bīng", "meaning": "войска; военное дело", "hint_visible": True},
            {"word": "纸上谈兵", "pinyin": "zhǐ shàng tán bīng", "meaning": "теоретизировать в отрыве от практики", "hint_visible": False},
        ],
        "answers": [
            "Он отказался объяснять свой план коллегам.",
            "Он подготовил слишком короткий план.",
            "Он рассуждает убедительно, но не проверяет идеи на практике.",
        ],
        "correct_index": 2,
        "explanation": (
            "纸上谈兵 буквально — «обсуждать военное дело на бумаге». "
            "Так критикуют теорию и красивые планы, не подкреплённые практическими навыками "
            "или пониманием реальных условий."
        ),
        "wrong_reactions": [
            "Объяснять он умеет. Жаль, работа от этого сама не делается.",
            "Короткий? Я уже третий час листаю его презентацию.",
            "",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "掩耳盗铃",
        "pinyin": "Yǎn ěr dào líng.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Стажёр отключил уведомления о критических ошибках, "
            "чтобы на экране больше не появлялись красные предупреждения. "
            "Сами ошибки, разумеется, никуда не исчезли."
        ),
        "prompt": "Как понимать 掩耳盗铃 в этой ситуации?",
        "words": [
            {"word": "掩", "pinyin": "yǎn", "meaning": "закрывать; прикрывать", "hint_visible": True},
            {"word": "耳", "pinyin": "ěr", "meaning": "ухо", "hint_visible": True},
            {"word": "盗", "pinyin": "dào", "meaning": "красть", "hint_visible": True},
            {"word": "铃", "pinyin": "líng", "meaning": "колокольчик", "hint_visible": True},
            {"word": "掩耳盗铃", "pinyin": "yǎn ěr dào líng", "meaning": "обманывать самого себя, игнорируя очевидное", "hint_visible": False},
        ],
        "answers": [
            "Он обманывает самого себя, делая вид, что проблемы нет.",
            "Он нашёл способ устранить причину ошибок.",
            "Он правильно ограничил доступ к конфиденциальным уведомлениям.",
        ],
        "correct_index": 0,
        "explanation": (
            "掩耳盗铃 — «закрыть себе уши, чтобы украсть колокольчик». "
            "Герой старой истории думал, что, не слыша звона сам, "
            "он сможет незаметно унести колокол. Идиома означает самообман."
        ),
        "wrong_reactions": [
            "",
            "Причина ошибок всё ещё здесь. И, кажется, сидит напротив меня.",
            "Никакой тайны тут нет. Сервер просто продолжает падать молча.",
        ],
        "wrong_images": ["", "images/mr_li_horrified.png", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "欲速则不达",
        "pinyin": "Yù sù zé bù dá.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Стажёр торопился сдать перевод до обеда, пропустил проверку "
            "и теперь вынужден исправлять десятки ошибок. Господин Ли вздыхает."
        ),
        "prompt": "Какую мысль выражает 欲速则不达?",
        "words": [
            {"word": "欲", "pinyin": "yù", "meaning": "желать; стремиться", "hint_visible": True},
            {"word": "速", "pinyin": "sù", "meaning": "быстрый; скорость", "hint_visible": True},
            {"word": "则", "pinyin": "zé", "meaning": "тогда; в таком случае", "hint_visible": True},
            {"word": "不", "pinyin": "bù", "meaning": "не", "hint_visible": True},
            {"word": "达", "pinyin": "dá", "meaning": "достигать цели", "hint_visible": True},
            {"word": "欲速则不达", "pinyin": "yù sù zé bù dá", "meaning": "поспешишь — людей насмешишь; чрезмерная спешка мешает успеху", "hint_visible": False},
        ],
        "answers": [
            "Если работать медленно, результата не будет.",
            "Излишняя спешка может помешать достичь цели.",
            "Для сложной задачи нужно выбрать самый короткий путь.",
        ],
        "correct_index": 1,
        "explanation": (
            "欲速则不达 — «стремясь к скорости, не достигнешь цели». "
            "Выражение предупреждает: слишком сильная спешка может "
            "привести к ошибкам и замедлить работу вместо того, чтобы ускорить её."
        ),
        "wrong_reactions": [
            "Медленно — не значит плохо. А вот перевод без проверки — значит.",
            "",
            "Самый короткий путь привёл нас обратно к первой странице исправлений.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "事半功倍",
        "pinyin": "Shì bàn gōng bèi.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "После внедрения удобного глоссария переводчики стали тратить меньше времени "
            "на поиск терминов, а результат работы заметно улучшился."
        ),
        "prompt": "Какое изменение описывает 事半功倍?",
        "words": [
            {"word": "事", "pinyin": "shì", "meaning": "дело; работа", "hint_visible": True},
            {"word": "半", "pinyin": "bàn", "meaning": "половина", "hint_visible": True},
            {"word": "功", "pinyin": "gōng", "meaning": "результат; заслуга; усилие", "hint_visible": True},
            {"word": "倍", "pinyin": "bèi", "meaning": "вдвое; кратно", "hint_visible": True},
            {"word": "事半功倍", "pinyin": "shì bàn gōng bèi", "meaning": "получать больший результат при меньших усилиях", "hint_visible": False},
        ],
        "answers": [
            "Команда работает вдвое дольше, чтобы получить прежний результат.",
            "Команда стала выполнять только половину прежней работы.",
            "Команда достигает большего результата с меньшими усилиями.",
        ],
        "correct_index": 2,
        "explanation": (
            "事半功倍 буквально передаёт идею «половина усилий — двойной результат». "
            "Так описывают эффективный подход, позволяющий добиться большего, "
            "затрачивая меньше сил."
        ),
        "wrong_reactions": [
            "Нет, стажёр. Работать дольше ради того же самого — это наш старый метод.",
            "Половину работы? Остальную мне, значит, снова доделывать?",
            "",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "images/mr_li_horrified.png", ""],
    },
    {
        "chinese": "班门弄斧",
        "pinyin": "Bān mén nòng fǔ.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Стажёр, посмотрев один короткий ролик о переводе, начал поучать "
            "приглашённого специалиста с двадцатилетним опытом. Коллеги переглянулись."
        ),
        "prompt": "Почему здесь уместно 班门弄斧?",
        "words": [
            {"word": "班", "pinyin": "bān", "meaning": "здесь: Лу Бань, легендарный мастер", "hint_visible": True},
            {"word": "门", "pinyin": "mén", "meaning": "ворота; дверь", "hint_visible": True},
            {"word": "弄", "pinyin": "nòng", "meaning": "манипулировать; демонстрировать умение", "hint_visible": True},
            {"word": "斧", "pinyin": "fǔ", "meaning": "топор", "hint_visible": True},
            {"word": "班门弄斧", "pinyin": "bān mén nòng fǔ", "meaning": "демонстрировать свои скромные умения перед признанным мастером", "hint_visible": False},
        ],
        "answers": [
            "Стажёр самоуверенно учит тому, в чём собеседник разбирается гораздо лучше.",
            "Стажёр пытается изучить ремесло у опытного наставника.",
            "Стажёр предложил специалисту поработать вместе над сложной задачей.",
        ],
        "correct_index": 0,
        "explanation": (
            "班门弄斧 — буквально «махать топором у ворот Лу Баня», "
            "легендарного искусного плотника. Идиома высмеивает человека, "
            "который показывает своё мастерство перед настоящим экспертом."
        ),
        "wrong_reactions": [
            "",
            "Учиться у наставника было бы разумно. Но он пришёл наставника учить.",
            "Если бы. Пока что специалист просто пытается вставить хоть слово.",
        ],
        "wrong_images": ["", "images/mr_li_neutral.png", "images/mr_li_horrified.png"],
    },
    {
        "chinese": "塞翁失马",
        "pinyin": "Sài wēng shī mǎ.",
        "level": "advanced",
        "category": "wisdom_idioms",
        "pack": "wisdom_idioms",
        "context": (
            "Команда расстроилась из-за отмены проекта. Спустя неделю выяснилось, "
            "что заказчик собирался предъявить невыполнимые требования, "
            "а освободившееся время помогло взять более подходящий заказ."
        ),
        "prompt": "Какую мысль передаёт 塞翁失马?",
        "words": [
            {"word": "塞", "pinyin": "sài", "meaning": "пограничная застава; граница", "hint_visible": True},
            {"word": "翁", "pinyin": "wēng", "meaning": "старик; пожилой мужчина", "hint_visible": True},
            {"word": "失", "pinyin": "shī", "meaning": "терять", "hint_visible": True},
            {"word": "马", "pinyin": "mǎ", "meaning": "лошадь", "hint_visible": True},
            {"word": "塞翁失马", "pinyin": "sài wēng shī mǎ", "meaning": "неудача может обернуться удачей; трудно заранее судить о последствиях", "hint_visible": False},
        ],
        "answers": [
            "Любую неудачу нужно обязательно скрывать от коллег.",
            "То, что сначала кажется потерей, позднее может оказаться к лучшему.",
            "Упущенную возможность невозможно заменить другой.",
        ],
        "correct_index": 1,
        "explanation": (
            "塞翁失马 — «старик с пограничья потерял лошадь». "
            "По известной притче потеря обернулась неожиданной выгодой. "
            "Идиома напоминает, что удачи и неудачи способны меняться местами, "
            "поэтому не стоит слишком рано судить о последствиях."
        ),
        "wrong_reactions": [
            "Неудачи у нас и без того видны всем. Особенно в еженедельном отчёте.",
            "",
            "Как видишь, стажёр, новый заказ уже есть. И давай на этот раз без сюрпризов.",
        ],
        "wrong_images": ["images/mr_li_neutral.png", "", "images/mr_li_neutral.png"],
    },
    {
        "chinese": "一见钟情",
        "pinyin": "Yī jiàn zhōng qíng.",
        "level": "intermediate",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "Две сотрудницы обсуждают коллегу, который сходил "
            "на свидание вслепую. Он утверждает, что влюбился "
            "в девушку в ту же секунду, когда увидел её."
        ),
        "prompt": "Какое значение 一见钟情 подходит этой ситуации?",
        "words": [
            {"word": "一", "pinyin": "yī", "meaning": "один"},
            {"word": "见", "pinyin": "jiàn", "meaning": "видеть; встречать"},
            {"word": "钟", "pinyin": "zhōng", "meaning": "сосредоточивать; направлять"},
            {"word": "情", "pinyin": "qíng", "meaning": "чувства; привязанность"},
            {
                "word": "一见钟情",
                "pinyin": "yī jiàn zhōng qíng",
                "meaning": "влюбиться с первого взгляда",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Он понял, что девушка станет его хорошим другом.",
            "Он влюбился в девушку с первого взгляда.",
            "Он полюбил её после нескольких месяцев знакомства.",
        ],
        "correct_index": 1,
        "explanation": (
            "一见钟情 означает «влюбиться с первого взгляда». "
            "Выражение подчёркивает, что романтическое чувство "
            "возникло уже при первой встрече."
        ),
        "wrong_reactions": [
            "Стажёр, он свидание описывает, а не поиск нового друга.",
            "",
            "Несколько месяцев? Они вчера познакомились.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "如胶似漆",
        "pinyin": "Rú jiāo sì qī.",
        "level": "intermediate",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "В офисе обсуждают пару, которая постоянно проводит "
            "время вместе. Даже на обед они ходят вдвоём. "
            "Господин Ли замечает, что их почти невозможно разлучить."
        ),
        "prompt": "Что означает 如胶似漆?",
        "words": [
            {"word": "如", "pinyin": "rú", "meaning": "как; словно"},
            {"word": "胶", "pinyin": "jiāo", "meaning": "клей"},
            {"word": "似", "pinyin": "sì", "meaning": "похожий; словно"},
            {"word": "漆", "pinyin": "qī", "meaning": "лак; краска"},
            {
                "word": "如胶似漆",
                "pinyin": "rú jiāo sì qī",
                "meaning": "быть неразлучными; быть очень близкими",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Они постоянно ссорятся и не могут договориться.",
            "Они скрывают свои отношения от коллег.",
            "Они очень привязаны друг к другу и почти не расстаются.",
        ],
        "correct_index": 2,
        "explanation": (
            "如胶似漆 буквально сравнивает близость с клеем и лаком. "
            "Так описывают людей, которые очень привязаны друг "
            "к другу и практически неразлучны."
        ),
        "wrong_reactions": [
            "Ссорятся? Я пока вижу только совместные обеды.",
            "Стажёр, они вдвоём даже к кофемашине ходят.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
            "",
        ],
    },
    {
        "chinese": "情不自禁",
        "pinyin": "Qíng bù zì jīn.",
        "level": "intermediate",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "Девушка несколько лет не видела старого друга. "
            "Когда он неожиданно вернулся, она расплакалась, "
            "хотя сначала пыталась сохранять спокойствие."
        ),
        "prompt": "Почему здесь подходит 情不自禁?",
        "words": [
            {"word": "情", "pinyin": "qíng", "meaning": "чувства; эмоции"},
            {"word": "不", "pinyin": "bù", "meaning": "не"},
            {"word": "自", "pinyin": "zì", "meaning": "сам; самостоятельно"},
            {"word": "禁", "pinyin": "jīn", "meaning": "сдерживать; удерживать"},
            {
                "word": "情不自禁",
                "pinyin": "qíng bù zì jīn",
                "meaning": "не суметь сдержать чувства; невольно поддаться эмоциям",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Она не смогла сдержать эмоции.",
            "Она сознательно решила показать свои чувства.",
            "Она скрыла эмоции и не выдала своего волнения.",
        ],
        "correct_index": 0,
        "explanation": (
            "情不自禁 означает «не суметь сдержать себя или эмоции». "
            "Выражение не обязательно связано с любовью: "
            "так можно описать слёзы, смех или другую "
            "непроизвольную эмоциональную реакцию."
        ),
        "wrong_reactions": [
            "",
            "Сознательно? Стажёр, она вообще-то пыталась не плакать.",
            "Скрыла? Тогда почему все ищут салфетки?",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "白头偕老",
        "pinyin": "Bái tóu xié lǎo.",
        "level": "intermediate",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "Господин Ли составляет поздравление для коллеги, "
            "которая недавно вышла замуж. "
            "Стажёр предлагает перевести пожелание "
            "как «Пусть ваши головы поседеют»."
        ),
        "prompt": "Как правильно передать смысл 白头偕老?",
        "words": [
            {"word": "白", "pinyin": "bái", "meaning": "белый"},
            {"word": "头", "pinyin": "tóu", "meaning": "голова"},
            {"word": "偕", "pinyin": "xié", "meaning": "вместе; совместно"},
            {"word": "老", "pinyin": "lǎo", "meaning": "старый; стареть"},
            {
                "word": "白头偕老",
                "pinyin": "bái tóu xié lǎo",
                "meaning": "прожить вместе до старости; состариться вместе",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Желаю вам поскорее поседеть.",
            "Желаю вам никогда не стареть.",
            "Желаю вам долгих и счастливых лет вместе.",
        ],
        "correct_index": 2,
        "explanation": (
            "白头偕老 буквально связано с образом пары, "
            "которая вместе дожила до седых волос. "
            "Это традиционное пожелание долгой совместной жизни, "
            "особенно уместное на свадьбе."
        ),
        "wrong_reactions": [
            "Стажёр, зачем ты торопишь молодожёнов с сединой?",
            "Они люди, а не бессмертные персонажи дорамы.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "分道扬镳",
        "pinyin": "Fēn dào yáng biāo.",
        "level": "advanced",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "Два человека долго были вместе, но постепенно "
            "поняли, что хотят совершенно разного от будущего. "
            "В конце концов они решили прекратить отношения."
        ),
        "prompt": "Какой перевод 分道扬镳 здесь наиболее уместен?",
        "words": [
            {"word": "分", "pinyin": "fēn", "meaning": "разделять; расходиться"},
            {"word": "道", "pinyin": "dào", "meaning": "дорога; путь"},
            {"word": "扬", "pinyin": "yáng", "meaning": "поднимать; взмахивать"},
            {"word": "镳", "pinyin": "biāo", "meaning": "часть конской узды; удила"},
            {
                "word": "分道扬镳",
                "pinyin": "fēn dào yáng biāo",
                "meaning": "разойтись; пойти разными путями",
                "hint_visible": False,
            },
        ],
        "answers": [
            "Они решили временно пожить в разных городах.",
            "Они расстались и пошли разными путями.",
            "Они отправились в совместное путешествие.",
        ],
        "correct_index": 1,
        "explanation": (
            "分道扬镳 буквально связано с образом всадников, "
            "которые направляют лошадей по разным дорогам. "
            "Переносное значение — расстаться, пойти разными путями. "
            "Это выражение употребляется не только о любви."
        ),
        "wrong_reactions": [
            "Временную командировку с расставанием не путай.",
            "",
            "Совместное? Стажёр, у них теперь разные дороги.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "爱屋及乌",
        "pinyin": "Ài wū jí wū.",
        "level": "advanced",
        "category": "love_idioms",
        "pack": "love_idioms",
        "context": (
            "Мужчина обожает свою девушку и даже начал "
            "с удовольствием заботиться о её капризной кошке, "
            "хотя раньше никогда не любил животных."
        ),
        "prompt": "Какое значение 爱屋及乌 подходит этой ситуации?",
        "words": [
            {"word": "爱", "pinyin": "ài", "meaning": "любить"},
            {"word": "屋", "pinyin": "wū", "meaning": "дом; жилище"},
            {"word": "及", "pinyin": "jí", "meaning": "доходить до; распространяться на"},
            {"word": "乌", "pinyin": "wū", "meaning": "ворон; ворона"},
            {
                "word": "爱屋及乌",
                "pinyin": "ài wū jí wū",
                "meaning": (
                    "любить всё, что связано с дорогим человеком; "
                    "переносить привязанность на его окружение"
                ),
                "hint_visible": False,
            },
        ],
        "answers": [
            "Любовь к человеку распространяется даже на то, что с ним связано.",
            "Настоящая любовь требует одинаковых увлечений.",
            "Человек любит свой дом сильнее, чем близких.",
        ],
        "correct_index": 0,
        "explanation": (
            "爱屋及乌 буквально связано с образом любви "
            "даже к воронам на крыше дома дорогого человека. "
            "Переносный смысл — привязанность к человеку "
            "распространяется на то, что с ним связано."
        ),
        "wrong_reactions": [
            "",
            "Стажёр, любить одни и те же вещи никто не обязан.",
            "Кошка с таким выводом категорически не согласна.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        'chinese': '她发现男朋友有小三儿了。',
        'pinyin': 'Tā fāxiàn nánpéngyou yǒu xiǎosānr le.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Коллега жалуется подруге: она случайно увидела переписку своего парня с другой '
                    'девушкой, с которой он тайно встречается.',
        'prompt': 'Что в этой ситуации означает 小三儿?',
        'words': [{'word': '她', 'pinyin': 'tā', 'meaning': 'она', 'hint_visible': True},
                {'word': '发现',
                    'pinyin': 'fāxiàn',
                    'meaning': 'обнаружить; выяснить',
                    'hint_visible': True},
                {'word': '男朋友',
                    'pinyin': 'nánpéngyou',
                    'meaning': 'парень; молодой человек',
                    'hint_visible': True},
                {'word': '有',
                    'pinyin': 'yǒu',
                    'meaning': 'иметь; здесь — встречаться с кем-то помимо партнёра',
                    'hint_visible': True},
                {'word': '小', 'pinyin': 'xiǎo', 'meaning': 'маленький', 'hint_visible': True},
                {'word': '三', 'pinyin': 'sān', 'meaning': 'три', 'hint_visible': True},
                {'word': '小三儿',
                    'pinyin': 'xiǎosānr',
                    'meaning': 'разг. третья сторона в отношениях; любовница или любовник',
                    'hint_visible': False}],
        'answers': ['Она узнала, что её парень встречается с другой.',
                    'Она выяснила, что у её парня есть младшая сестра.',
                    'Она узнала, что её парень собирается завести третьего ребёнка.'],
        'correct_index': 0,
        'explanation': '小三(儿) — разговорное, нередко неодобрительное обозначение человека, который '
                        'вступает в отношения с несвободным партнёром. Это не младшая сестра и не число '
                        'детей.',
        'wrong_reactions': ['',
                            'Сестра? Стажёр, ты опять решил, что 三 — это номер ребёнка в семье?',
                            'Третий ребёнок? У них даже первого нет.'],
        'wrong_images': ['', 'images/mr_li_neutral.png', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '他昨天又放我鸽子了。',
        'pinyin': 'Tā zuótiān yòu fàng wǒ gēzi le.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Господин Ли собирался встретиться с дизайнером после работы, чтобы обсудить макеты. '
                    'Дизайнер не пришёл и даже не предупредил.',
        'prompt': 'Что произошло?',
        'words': [{'word': '他', 'pinyin': 'tā', 'meaning': 'он', 'hint_visible': True},
                {'word': '昨天', 'pinyin': 'zuótiān', 'meaning': 'вчера', 'hint_visible': True},
                {'word': '又', 'pinyin': 'yòu', 'meaning': 'снова', 'hint_visible': True},
                {'word': '放',
                    'pinyin': 'fàng',
                    'meaning': 'отпускать; выпускать',
                    'hint_visible': True},
                {'word': '我', 'pinyin': 'wǒ', 'meaning': 'меня', 'hint_visible': True},
                {'word': '鸽子', 'pinyin': 'gēzi', 'meaning': 'голубь', 'hint_visible': True},
                {'word': '放鸽子',
                    'pinyin': 'fàng gēzi',
                    'meaning': 'не прийти на условленную встречу; подвести, не явившись',
                    'hint_visible': False},
                {'word': '了',
                    'pinyin': 'le',
                    'meaning': 'частица изменения ситуации',
                    'hint_visible': True}],
        'answers': ['Он вчера снова прислал мне сообщение с извинениями.',
                    'Он вчера опять не пришёл на нашу встречу.',
                    'Он вчера снова выпустил моего голубя.'],
        'correct_index': 1,
        'explanation': '放鸽子 буквально связано с «выпусканием голубя», но в разговорной речи означает не '
                        'явиться на договорённую встречу или подвести человека. Отношения здесь '
                        'необязательны: так бывает и с рабочими встречами.',
        'wrong_reactions': ['Извинения? Он даже не удосужился написать.',
                            '',
                            'Голуби в офисе запрещены. Особенно вместо ответственных сотрудников.'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '他这是癞蛤蟆想吃天鹅肉。',
        'pinyin': 'Tā zhè shì làiháma xiǎng chī tiān’é ròu.',
        'level': 'advanced',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Стажёр считает, что знаменитая актриса непременно ответит ему взаимностью, потому '
                    'что он однажды поставил лайк её фотографии. Коллега комментирует его '
                    'самоуверенность.',
        'prompt': 'Что означает 癞蛤蟆想吃天鹅肉?',
        'words': [{'word': '他', 'pinyin': 'tā', 'meaning': 'он', 'hint_visible': True},
                {'word': '这是',
                    'pinyin': 'zhè shì',
                    'meaning': 'это; здесь речь о',
                    'hint_visible': True},
                {'word': '癞蛤蟆', 'pinyin': 'làiháma', 'meaning': 'жаба', 'hint_visible': True},
                {'word': '想', 'pinyin': 'xiǎng', 'meaning': 'хотеть; мечтать', 'hint_visible': True},
                {'word': '吃', 'pinyin': 'chī', 'meaning': 'есть', 'hint_visible': True},
                {'word': '天鹅', 'pinyin': 'tiān’é', 'meaning': 'лебедь', 'hint_visible': True},
                {'word': '肉', 'pinyin': 'ròu', 'meaning': 'мясо', 'hint_visible': True},
                {'word': '癞蛤蟆想吃天鹅肉',
                    'pinyin': 'làiháma xiǎng chī tiān’é ròu',
                    'meaning': 'пренебрежительно: претендовать на то, что считают недоступным или не по '
                            'заслугам',
                    'hint_visible': False}],
        'answers': ['Ему не нравится еда, которую подают в ресторанах.',
                    'Он мечтает стать актёром и сыграть лебедя.',
                    'Он слишком самоуверенно рассчитывает на явно недостижимое.'],
        'correct_index': 2,
        'explanation': '癞蛤蟆想吃天鹅肉 — язвительное сравнение: «жаба хочет отведать лебединого мяса». Так '
                        'высмеивают притязания, которые говорящий считает несоразмерными возможностям '
                        'человека. Выражение может звучать грубо и унизительно.',
        'wrong_reactions': ['Стажёр, речь о завышенных ожиданиях, а не о выборе ресторана.',
                            'Лебедь в театре? Ты и так уже устроил спектакль.',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
    {
        'chinese': '这部剧的CP粉又吵起来了。',
        'pinyin': 'Zhè bù jù de CP fěn yòu chǎo qǐlái le.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'В фанатском чате обсуждают двух героев дорамы. Одни зрители хотят видеть их вместе, '
                    'другие считают, что героине больше подходит другой персонаж.',
        'prompt': 'Кто такие CP粉?',
        'words': [{'word': '这部剧', 'pinyin': 'zhè bù jù', 'meaning': 'этот сериал', 'hint_visible': True},
                {'word': '的', 'pinyin': 'de', 'meaning': 'частица определения', 'hint_visible': True},
                {'word': 'CP',
                    'pinyin': 'CP',
                    'meaning': 'пара персонажей или людей, которую поклонники романтически «сводят»',
                    'hint_visible': False},
                {'word': '粉',
                    'pinyin': 'fěn',
                    'meaning': 'фанат; поклонник (сокр. 粉丝)',
                    'hint_visible': True},
                {'word': '又', 'pinyin': 'yòu', 'meaning': 'снова', 'hint_visible': True},
                {'word': '吵起来',
                    'pinyin': 'chǎo qǐlái',
                    'meaning': 'начать спорить или ссориться',
                    'hint_visible': True},
                {'word': '了',
                    'pinyin': 'le',
                    'meaning': 'частица изменения ситуации',
                    'hint_visible': True},
                {'word': 'CP粉',
                    'pinyin': 'CP fěn',
                    'meaning': 'фанаты определённой пары, шипперы',
                    'hint_visible': False}],
        'answers': ['Фанаты определённой пары персонажей снова начали спорить.',
                    'Сотрудники съёмочной группы снова спорят о бюджете.',
                    'Зрители вновь жалуются на качество субтитров.'],
        'correct_index': 0,
        'explanation': 'CP粉 — фанаты романтической пары (реальной или вымышленной), которых часто '
                        'называют шипперами. CP связано с coupling / couple; 粉 — сокращение от 粉丝, '
                        '«фанаты». В этом чате спорят о парах в дораме, а не о съёмочном бюджете.',
        'wrong_reactions': ['',
                            'В бюджете у них пока одна проблема — слишком много времени на споры.',
                            'Субтитры ещё никто не включал. Они уже делят персонажей.'],
        'wrong_images': ['', 'images/mr_li_neutral.png', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '他们又在办公室撒狗粮。',
        'pinyin': 'Tāmen yòu zài bàngōngshì sǎ gǒuliáng.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Влюблённые коллеги весь обед обнимаются, делятся десертом и называют друг друга '
                    'ласковыми прозвищами. Остальные сотрудники закатывают глаза.',
        'prompt': 'Что означает 撒狗粮?',
        'words': [{'word': '他们', 'pinyin': 'tāmen', 'meaning': 'они', 'hint_visible': True},
                {'word': '又', 'pinyin': 'yòu', 'meaning': 'опять', 'hint_visible': True},
                {'word': '在',
                    'pinyin': 'zài',
                    'meaning': 'в; здесь показатель продолжающегося действия',
                    'hint_visible': True},
                {'word': '办公室', 'pinyin': 'bàngōngshì', 'meaning': 'офис', 'hint_visible': True},
                {'word': '撒',
                    'pinyin': 'sǎ',
                    'meaning': 'рассыпать; разбрасывать',
                    'hint_visible': True},
                {'word': '狗粮', 'pinyin': 'gǒuliáng', 'meaning': 'собачий корм', 'hint_visible': True},
                {'word': '撒狗粮',
                    'pinyin': 'sǎ gǒuliáng',
                    'meaning': 'демонстрировать романтические чувства перед окружающими, особенно '
                            'одинокими',
                    'hint_visible': False}],
        'answers': ['Они снова подкармливают бездомных собак возле офиса.',
                    'Они опять демонстративно нежничают на глазах у коллег.',
                    'Они снова спорят, кому кормить офисного питомца.'],
        'correct_index': 1,
        'explanation': '撒狗粮 буквально — «рассыпать собачий корм». В интернет-сленге так говорят о паре, '
                        'которая публично демонстрирует нежность, особенно перед одинокими людьми (单身狗). '
                        'Никакой реальной еды для собак здесь нет.',
        'wrong_reactions': ['Стажёр, собаки в наш офис не устроены.',
                            '',
                            'И питомца у нас нет. Зато свидание в переговорке, кажется, уже идёт.'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '我这个单身狗只能看着他们秀恩爱。',
        'pinyin': 'Wǒ zhège dānshēn gǒu zhǐ néng kànzhe tāmen xiù ēn’ài.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'На корпоративе все пришли парами. Один сотрудник наблюдает за объятиями коллег и в '
                    'шутку жалуется на свою судьбу.',
        'prompt': 'Как здесь понять 单身狗?',
        'words': [{'word': '我', 'pinyin': 'wǒ', 'meaning': 'я', 'hint_visible': True},
                {'word': '这个', 'pinyin': 'zhège', 'meaning': 'этот; такой вот', 'hint_visible': True},
                {'word': '单身',
                    'pinyin': 'dānshēn',
                    'meaning': 'не состоящий в отношениях',
                    'hint_visible': True},
                {'word': '狗', 'pinyin': 'gǒu', 'meaning': 'собака', 'hint_visible': True},
                {'word': '只能',
                    'pinyin': 'zhǐ néng',
                    'meaning': 'мочь только; ничего не остаётся, кроме как',
                    'hint_visible': True},
                {'word': '看着',
                    'pinyin': 'kànzhe',
                    'meaning': 'смотреть; наблюдать',
                    'hint_visible': True},
                {'word': '他们', 'pinyin': 'tāmen', 'meaning': 'они; их', 'hint_visible': True},
                {'word': '秀恩爱',
                    'pinyin': 'xiù ēn’ài',
                    'meaning': 'публично демонстрировать любовь и нежность',
                    'hint_visible': False},
                {'word': '单身狗',
                    'pinyin': 'dānshēn gǒu',
                    'meaning': 'самоироничное «одинокий человек»',
                    'hint_visible': False}],
        'answers': ['Он жалуется, что ему приходится присматривать за собакой.',
                    'Он говорит, что никогда не хотел отношений.',
                    'Он самоиронично называет себя одиночкой, пока остальные милуются.'],
        'correct_index': 2,
        'explanation': '单身狗 буквально — «одинокая собака», но обычно это самоироничное название '
                        'человека без пары. В сочетании с 秀恩爱 («демонстрировать любовь») особенно '
                        'заметен контраст между влюблёнными и наблюдателем.',
        'wrong_reactions': ['Он пришёл на корпоратив без питомца, стажёр.',
                            'Не хотел отношений? Он пока только пожаловался, что остался один.',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
    {
        'chinese': '看到她跟别人聊天，他吃醋了。',
        'pinyin': 'Kàndào tā gēn biérén liáotiān, tā chīcù le.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Сотрудник заметил, что девушка, которая ему нравится, увлечённо разговаривает с '
                    'другим коллегой. Он тут же помрачнел.',
        'prompt': 'Что здесь означает 吃醋?',
        'words': [{'word': '看到', 'pinyin': 'kàndào', 'meaning': 'увидеть', 'hint_visible': True},
                {'word': '她', 'pinyin': 'tā', 'meaning': 'она; её', 'hint_visible': True},
                {'word': '跟', 'pinyin': 'gēn', 'meaning': 'с; вместе с', 'hint_visible': True},
                {'word': '别人',
                    'pinyin': 'biérén',
                    'meaning': 'другой человек; кто-то другой',
                    'hint_visible': True},
                {'word': '聊天',
                    'pinyin': 'liáotiān',
                    'meaning': 'болтать; общаться',
                    'hint_visible': True},
                {'word': '他', 'pinyin': 'tā', 'meaning': 'он', 'hint_visible': True},
                {'word': '吃', 'pinyin': 'chī', 'meaning': 'есть', 'hint_visible': True},
                {'word': '醋', 'pinyin': 'cù', 'meaning': 'уксус', 'hint_visible': True},
                {'word': '吃醋', 'pinyin': 'chīcù', 'meaning': 'ревновать', 'hint_visible': False},
                {'word': '了',
                    'pinyin': 'le',
                    'meaning': 'частица изменения состояния',
                    'hint_visible': True}],
        'answers': ['Он почувствовал ревность.',
                    'Он решил предложить ей совместный обед.',
                    'Он разозлился из-за слишком кислой еды.'],
        'correct_index': 0,
        'explanation': '吃醋 буквально означает «есть уксус», а переносно — ревновать. Здесь мужчина '
                        'ревнует из-за разговора девушки с другим человеком, а не оценивает еду.',
        'wrong_reactions': ['',
                            'Обед? Он даже поздороваться с ними не решился.',
                            'Не всё кислое в офисе связано с уксусом, стажёр.'],
        'wrong_images': ['', 'images/mr_li_neutral.png', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '他把我当备胎。',
        'pinyin': 'Tā bǎ wǒ dàng bèitāi.',
        'level': 'intermediate',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Коллега рассказывает: парень зовёт её на свидания только тогда, когда у него не '
                    'складываются отношения с другой девушкой.',
        'prompt': 'Что в этой ситуации значит 备胎?',
        'words': [{'word': '他', 'pinyin': 'tā', 'meaning': 'он', 'hint_visible': True},
                {'word': '把',
                    'pinyin': 'bǎ',
                    'meaning': 'показатель конструкции с объектом',
                    'hint_visible': True},
                {'word': '我', 'pinyin': 'wǒ', 'meaning': 'меня', 'hint_visible': True},
                {'word': '当',
                    'pinyin': 'dàng',
                    'meaning': 'считать кем-либо; воспринимать как',
                    'hint_visible': True},
                {'word': '备', 'pinyin': 'bèi', 'meaning': 'запасной; резервный', 'hint_visible': True},
                {'word': '胎', 'pinyin': 'tāi', 'meaning': 'шина; покрышка', 'hint_visible': True},
                {'word': '备胎',
                    'pinyin': 'bèitāi',
                    'meaning': 'запасное колесо; перен. запасной романтический вариант',
                    'hint_visible': False}],
        'answers': ['Он считает меня человеком, который поможет ему с машиной.',
                    'Он держит меня как запасной вариант для отношений.',
                    'Он хочет вместе со мной купить запасное колесо.'],
        'correct_index': 1,
        'explanation': '备胎 буквально — «запасная шина». В отношениях это человек, которого держат про '
                        'запас на случай, если основной романтический интерес не ответит взаимностью или '
                        'отношения не сложатся.',
        'wrong_reactions': ['Автомастерская — за углом. Здесь проблема совсем другая.',
                            '',
                            'Если бы всё решалось покупкой колеса, я бы уже оформил заказ.'],
        'wrong_images': ['images/mr_li_neutral.png', '', 'images/mr_li_horrified.png']
    },
    {
        'chinese': '没想到他们最后破镜重圆了。',
        'pinyin': 'Méi xiǎngdào tāmen zuìhòu pò jìng chóng yuán le.',
        'level': 'advanced',
        'category': 'love_idioms',
        'pack': 'love_idioms',
        'context': 'Два бывших супруга несколько лет жили раздельно, но после долгого разговора решили '
                    'снова быть вместе. Коллеги удивлены их решением.',
        'prompt': 'Как понять 破镜重圆?',
        'words': [{'word': '没想到',
                    'pinyin': 'méi xiǎngdào',
                    'meaning': 'не ожидал; неожиданно',
                    'hint_visible': True},
                {'word': '他们', 'pinyin': 'tāmen', 'meaning': 'они', 'hint_visible': True},
                {'word': '最后', 'pinyin': 'zuìhòu', 'meaning': 'в конце концов', 'hint_visible': True},
                {'word': '破', 'pinyin': 'pò', 'meaning': 'сломанный; разбитый', 'hint_visible': True},
                {'word': '镜', 'pinyin': 'jìng', 'meaning': 'зеркало', 'hint_visible': True},
                {'word': '重', 'pinyin': 'chóng', 'meaning': 'снова; повторно', 'hint_visible': True},
                {'word': '圆', 'pinyin': 'yuán', 'meaning': 'круглый; целый', 'hint_visible': True},
                {'word': '破镜重圆',
                    'pinyin': 'pò jìng chóng yuán',
                    'meaning': 'возобновить отношения после разрыва; воссоединиться',
                    'hint_visible': False},
                {'word': '了',
                    'pinyin': 'le',
                    'meaning': 'частица изменения ситуации',
                    'hint_visible': True}],
        'answers': ['Они неожиданно решили разделить имущество.',
                    'Они наконец смогли починить старое зеркало.',
                    'Они неожиданно помирились и снова сошлись.'],
        'correct_index': 2,
        'explanation': '破镜重圆 буквально — «разбитое зеркало вновь стало целым». Идиома описывает '
                        'воссоединение супругов или пары после разлуки и разрыва. В основе образа — '
                        'история о супруге и жене, сохранивших по половине зеркала.',
        'wrong_reactions': ['Имущество делили раньше. Теперь они снова вместе.',
                            'Зеркало здесь образ, а не заявка в ремонтную службу.',
                            ''],
        'wrong_images': ['images/mr_li_neutral.png', 'images/mr_li_neutral.png', '']
    },
]

PACK_NAMES = {
    "literally_not": "Буквально нельзя",
    "release_burning": "Релиз горит",
    "zoo": "Зоопарк переводчика"
}

PACKS = {
    "literally_not": {
        "title": "Буквально нельзя",
        "mode": "vocabulary",
        "description": (
            "Простые китайские слова и выражения, "
            "которые стажёр разобрал слишком буквально."
        ),
        "icon": "🈶",
        "price": 0,
    },
    "zoo": {
        "title": "Зоопарк переводчика",
        "mode": "vocabulary",
        "description": (
            "Животные превращаются в речных лошадей, "
            "мешочных мышей и огненных куриц."
        ),
        "icon": "🐼",
        "price": 0,
    },
    "appliances": {
        "title": "Магазин техники",
        "mode": "vocabulary",
        "mode": "vocabulary",
        "description": (
            "Холодильники превращаются в ледяные ящики, "
            "а принтеры — в машины для избиения печати."
        ),
        "icon": "🔌",
        "price": 0,
    },
    "politeness": {
        "title": "Китайская вежливость",
        "mode": "translation",
        "description": (
            "Комплименты отрицают, труд замечают, "
            "а вопрос о еде иногда вообще не про еду."
        ),
        "icon": "🫖",
        "price": 0,
    },
    "release_burning": {
        "title": "Релиз горит",
        "mode": "translation",
        "description": (
            "Интерфейсы, уведомления и другие задачи "
            "для тех, кого Господин Ли почти допускает к релизу."
        ),
        "icon": "🔥",
        "price": PACK_UNLOCK_PRICE,
    },
    "food_suspicious": {
        "title": "Съедобно, но подозрительно",
        "mode": "vocabulary",
        "description": (
            "Господин Ли проверяет меню "
            "перед открытием ресторана."
        ),
        "icon": "🍜",
        "price": 0,
    },
    "internet_slang": {
        "title": "Интернет испортил китайский",
        "mode": "vocabulary",
        "description": (
            "Стажёр читает рабочие чаты, сотрудники "
            "обсуждают рыбу и дыни, а господин Ли "
            "пытается понять, что происходит."
        ),
        "icon": "📱",
        "price": 0,
    },
    "cdrama_titles": {
        "title": "Название длиннее сериала",
        "mode": "translation",
        "description": (
            "Знакомые китайские дорамы, неожиданные русские "
            "названия и переводческие решения, "
            "которые способны удивить даже господина Ли."
        ),
        "icon": "🎭",
        "price": 150,
    },
    "wisdom_idioms": {
        "title": "Мудрость, которой стажёру не хватает",
        "mode": "translation",
        "description": (
            "15 китайских идиом о мудрости, хитрости "
            "и внимательности. Господин Ли проверяет, "
            "умеет ли стажёр делать выводы."
        ),
        "icon": "🧠",
        "price": 0,
    },
    "love_idioms": {
        "title": "Любовь, слёзы и отдел кадров",
        "mode": "translation",
        "description": (
            "15 выражений о любви, ревности, эмоциях "
            "и расставаниях. Господин Ли вынужден "
            "разбираться с чужими отношениями."
        ),
        "icon": "💌",
        "price": 200,
    },
}

DEFAULT_STATE = {
    "screen": "home",
    "selected_pack": None,
    "show_collection": False,
    "selected_mode": "vocabulary",
    "question_index": 0,
    "answered": False,
    "selected_index": None,
    "answer_order": None,
    "score": 0,
    "patience": 100,
    "coins": STARTING_COINS,
    "rewarded_questions": [],
    "owned_cards": [],
    "purchased_hints": [],
    "words_opened": False,
    "hint_operation_id": None,
    "hint_operation_question_id": None,
    "hint_payment_pending": False,
    "game_finished": False,
    "ended_early": False,
    "unlocked_packs": [
        "literally_not",
        "zoo",
        "appliances",
        "politeness",
        "internet_slang",
    ],
    "best_scores": {
        "literally_not": 0,
        "zoo": 0,
        "appliances": 0,
        "politeness": 0,
        "release_burning": 0,
        "food_suspicious": 0,
        "internet_slang": 0,
        "cdrama_titles": 0,
        "wisdom_idioms": 0,
        "love_idioms": 0,
    },
}

def get_question_reward_id(pack_id, question):
    """Постоянный идентификатор вопроса для начисления монет."""
    raw_id = f"{pack_id}:{question['chinese']}"
    return hashlib.sha256(
        raw_id.encode("utf-8")
    ).hexdigest()

# Поля игрового прогресса, которые сохраняем в Supabase
SAVE_FIELDS = (
    "coins",
    "unlocked_packs",
    "best_scores",
    "rewarded_questions",
    "owned_cards",
)

def get_game_save():
    """Собирает только сохраняемые данные игрока."""
    return {
        field: st.session_state[field]
        for field in SAVE_FIELDS
    }

def get_progress_only_save():
    """Собирает игровые рекорды без защищённой экономики."""

    return {
        "best_scores": deepcopy(
            st.session_state.best_scores
        ),
    }

def validate_progress_only_save(saved_progress):
    """Проверяет рекорды независимо от игровой экономики."""

    if saved_progress is None:
        return deepcopy(DEFAULT_STATE["best_scores"])

    if not isinstance(saved_progress, dict):
        raise ValueError("Неверный формат сохранения.")

    scores = saved_progress.get("best_scores", {})

    if not isinstance(scores, dict):
        raise ValueError("Некорректный формат рекордов.")

    legacy_packs = {"relationship_slang"}

    for pack_id, score in scores.items():
        if (
            not isinstance(pack_id, str)
            or (
                pack_id not in PACKS
                and pack_id not in legacy_packs
            )
            or type(score) is not int
            or score < 0
        ):
            raise ValueError("Некорректные игровые рекорды.")

    clean_scores = deepcopy(DEFAULT_STATE["best_scores"])

    for pack_id, score in scores.items():
        if pack_id in PACKS:
            clean_scores[pack_id] = score

    return clean_scores

def validate_game_save(saved_progress):
    """Проверяет сохранение перед загрузкой в игру."""

    if saved_progress is None:
        return None

    if not isinstance(saved_progress, dict):
        raise ValueError("Неверный формат сохранения.")

    coins = saved_progress.get("coins", STARTING_COINS)
    unlocked = saved_progress.get(
        "unlocked_packs",
        DEFAULT_STATE["unlocked_packs"].copy(),
    )
    scores = saved_progress.get(
        "best_scores",
        DEFAULT_STATE["best_scores"].copy(),
    )


    rewarded = saved_progress.get("rewarded_questions", [])

    if not isinstance(rewarded, list) or not all(
        isinstance(item, str) and len(item) == 64
        for item in rewarded
    ):
        raise ValueError("Некорректная история наград.")

    if type(coins) is not int or coins < 0:
        raise ValueError("Некорректное количество монет.")

    if not isinstance(unlocked, list):
        raise ValueError("Некорректный список наборов.")

    if not all(
        isinstance(pack, str) and pack in PACKS
        for pack in unlocked
    ):
        raise ValueError("В сохранении обнаружен неизвестный набор.")

    if not isinstance(scores, dict):
        raise ValueError("Некорректный формат рекордов.")


    # Разрешаем рекорды от ранее удалённых наборов
    legacy_packs = {"relationship_slang"}

    if not all(
        isinstance(pack, str)
        and (pack in PACKS or pack in legacy_packs)
        and type(score) is int
        and score >= 0
        for pack, score in scores.items()
    ):
        raise ValueError("Некорректные игровые рекорды.")

    # Убираем устаревшие наборы из загружаемых рекордов
    scores = {
        pack: score
        for pack, score in scores.items()
        if pack in PACKS
    }

    owned_cards = saved_progress.get("owned_cards", [])

    valid_card_ids = {
        "mr_li_vacation_cancelled",
        "intern_five_minutes",
    }

    if (
        not isinstance(owned_cards, list)
        or not all(
            isinstance(card_id, str)
            and card_id in valid_card_ids
            for card_id in owned_cards
        )
    ):
        raise ValueError("Некорректная коллекция карточек.")


    return {
        "coins": coins,
        "unlocked_packs": list(dict.fromkeys(unlocked)),
        "best_scores": scores.copy(),
        "rewarded_questions": list(dict.fromkeys(rewarded)),
        "owned_cards": list(dict.fromkeys(owned_cards)),
    }

logger = logging.getLogger(__name__)

def apply_secure_economy(economy):
    """Обновляет локальное отображение экономики из Supabase."""

    st.session_state.coins = economy["coins"]

    st.session_state.owned_cards = list(
        economy["owned_cards"]
    )

    st.session_state.rewarded_questions = list(
        economy["rewarded_questions"]
    )

    st.session_state.purchased_hints = list(
        economy["purchased_hints"]
    )


def load_combined_progress(client, user_id):
    """Загружает рекорды и защищённую экономику игрока."""

    # Обычный игровой прогресс
    saved_progress = load_game_progress(
        client,
        user_id,
    )

    scores = validate_progress_only_save(saved_progress)

    # Бесплатные смены доступны всем.
    free_packs = [
        pack_id
        for pack_id, pack_data in PACKS.items()
        if pack_data.get("price", 0) == 0
    ]

    # Купленные смены загружаем только из Supabase.
    purchased_packs = load_unlocked_packs(
        client,
        user_id,
    )

    unlocked_packs = list(dict.fromkeys(
        free_packs + purchased_packs
    ))

    if not all(pack_id in PACKS for pack_id in unlocked_packs):
        raise ValueError("Неизвестная открытая смена.")



    # Защищённая экономика
    economy = load_secure_economy(
        client,
        user_id,
    )

    return {
        "best_scores": scores,
        "unlocked_packs": unlocked_packs,
        "coins": economy["coins"],
        "owned_cards": economy["owned_cards"],
        "rewarded_questions": economy["rewarded_questions"],
        "purchased_hints": economy["purchased_hints"],
    }

def autosave_scores_only():
    """Сохраняет рекорды, не изменяя старые поля экономики."""

    if not st.session_state.get("auth_user"):
        return True

    try:
        client = st.session_state.supabase_client
        expected_user_id = st.session_state.auth_user["id"]

        # Проверяем действующую сессию
        response = get_current_user(client)
        user = response.user if response else None

        if user is None or str(user.id) != str(expected_user_id):
            raise RuntimeError("Сессия игрока недействительна.")

        # Без подписки новые рекорды в облако не записываем.
        subscription = load_subscription(
            client,
            str(user.id),
        )

        if not subscription or (
            datetime.fromisoformat(
                subscription["access_until"].replace("Z", "+00:00")
            ) <= datetime.now(timezone.utc)
        ):
            st.session_state.scores_save_pending = False
            st.session_state.save_pending = st.session_state.get(
                "full_save_pending", False
            )
            return True

        # Читаем существующий JSON, чтобы не удалить
        # старые данные во время перехода.
        existing_progress = load_game_progress(
            client,
            str(user.id),
        )

        if existing_progress is None:
            existing_progress = {}

        if not isinstance(existing_progress, dict):
            raise ValueError("Неверный формат сохранения.")

        updated_progress = {
            **existing_progress,
            **get_progress_only_save(),
        }

        save_game_progress(
            client,
            str(user.id),
            updated_progress,
        )

        st.session_state.scores_save_pending = False

        st.session_state.save_pending = st.session_state.get(
            "full_save_pending", False
        )

        return True

    except Exception as error:
        st.session_state.save_pending = True
        st.session_state.scores_save_pending = True

        logger.warning(
            "Не удалось сохранить рекорды: %s",
            type(error).__name__,
        )

        return False

def autosave_progress():
    """Проверяет сессию и сохраняет прогресс игрока."""

    if not st.session_state.get("auth_user"):
        return True

    try:
        client = st.session_state.supabase_client
        expected_user_id = st.session_state.auth_user["id"]

        # Проверяем пользователя через Supabase
        response = get_current_user(client)
        user = response.user if response else None

        if user is None or str(user.id) != expected_user_id:
            raise RuntimeError(
                "Сессия недействительна или пользователь изменился."
            )

        # Без подписки не записываем прогресс в облако.
        subscription = load_subscription(
            client,
            str(user.id),
        )

        if not subscription or (
            datetime.fromisoformat(
                subscription["access_until"].replace("Z", "+00:00")
            ) <= datetime.now(timezone.utc)
        ):
            st.session_state.full_save_pending = False
            st.session_state.save_pending = st.session_state.get(
                "scores_save_pending", False
            )
            return True

        # Читаем прежнее сохранение.
        existing_progress = load_game_progress(
            client,
            str(user.id),
        )

        if existing_progress is None:
            existing_progress = {}

        if not isinstance(existing_progress, dict):
            raise ValueError("Неверный формат сохранения.")

        # Обновляем только обычный игровой прогресс.
        updated_progress = {
            **existing_progress,
            "best_scores": deepcopy(
                st.session_state.best_scores
            ),
            "unlocked_packs": list(
                st.session_state.unlocked_packs
            ),
        }

        save_game_progress(
            client,
            str(user.id),
            updated_progress,
        )

        st.session_state.full_save_pending = False

        st.session_state.save_pending = st.session_state.get(
            "scores_save_pending", False
        )

        return True

    except Exception as error:

        st.session_state.save_pending = True
        st.session_state.full_save_pending = True

        logger.warning(
            "Не удалось сохранить прогресс господина Ли: %s",
            type(error).__name__,
        )

        return False

def buy_card(card_id, price):
    """Покупает коллекционную карточку за игровые монеты."""

    valid_prices = {
        "mr_li_vacation_cancelled": 150,
        "intern_five_minutes": 100,
    }

    if card_id not in valid_prices:
        st.error("Неизвестная карточка.")
        return False

    if price != valid_prices[card_id]:
        st.error("Некорректная цена карточки.")
        return False

    if card_id in st.session_state.owned_cards:
        st.warning("Эта карточка уже в вашей коллекции.")
        return False

    if st.session_state.get("auth_user"):
        try:
            result = purchase_card_secure(
                st.session_state.supabase_client,
                st.session_state.auth_user["id"],
                card_id,
            )

            new_balance = result.get("new_balance")
            purchased_card_id = result.get("purchased_card_id")

            if (
                type(new_balance) is not int
                or new_balance < 0
                or purchased_card_id != card_id
            ):
                raise ValueError("Некорректный ответ сервера.")

            st.session_state.coins = new_balance

            if card_id not in st.session_state.owned_cards:
                st.session_state.owned_cards.append(card_id)

            return True

        except Exception:
            try:
                economy = load_secure_economy(
                    st.session_state.supabase_client,
                    st.session_state.auth_user["id"],
                )

                apply_secure_economy(economy)

            except Exception:
                st.error(
                    "Не удалось проверить покупку. "
                    "Её результат пока неизвестен. "
                    "Пожалуйста, войдите в аккаунт повторно."
                )
                return False

            if card_id in st.session_state.owned_cards:
                return True

            st.error(
                "Покупка не подтверждена. "
                "Баланс и коллекция обновлены с сервера."
            )
            return False

    if st.session_state.coins < price:
        st.warning("Недостаточно монет.")
        return False

    st.session_state.coins -= price
    st.session_state.owned_cards.append(card_id)

    if not autosave_progress():
        st.warning(
            "Карточка куплена, но сохранить покупку "
            "пока не удалось. Не выходите из аккаунта."
        )

    return True

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = deepcopy(value)

for flag in (
    "save_pending",
    "scores_save_pending",
    "full_save_pending",
):
    if flag not in st.session_state:
        st.session_state[flag] = False

def validate_hint_purchase_result(result):
    """Проверяет ответ сервера после покупки подсказки."""

    if not isinstance(result, dict):
        raise ValueError("Неверный ответ сервера.")

    charged = result.get("charged")
    new_balance = result.get("new_balance")

    if type(charged) is not bool:
        raise ValueError("Некорректный статус покупки.")

    if type(new_balance) is not int or new_balance < 0:
        raise ValueError("Некорректный баланс.")

    return charged, new_balance

def apply_confirmed_hint_purchase(result):
    """Открывает подсказку после подтверждения оплаты."""

    charged, new_balance = validate_hint_purchase_result(
        result
    )

    question_id = st.session_state.get(
        "hint_operation_question_id"
    )

    if not question_id:
        raise ValueError("Не найден идентификатор оплаченного вопроса.")

    st.session_state.coins = new_balance

    if question_id not in st.session_state.purchased_hints:
        st.session_state.purchased_hints.append(question_id)

    st.session_state.words_opened = True
    st.session_state.hint_payment_pending = False

    return charged

def grant_secure_question_reward(question_id, reward):
    """Начисляет награду за вопрос через Supabase."""

    result = award_question_secure(
        st.session_state.supabase_client,
        get_server_client(),
        st.session_state.auth_user["id"],
        question_id,
        reward,
    )

    if not isinstance(result, dict):
        raise ValueError("Неверный ответ сервера.")

    awarded = result.get("awarded")
    new_balance = result.get("new_balance")

    if type(awarded) is not bool:
        raise ValueError("Некорректный статус награды.")

    if type(new_balance) is not int or new_balance < 0:
        raise ValueError("Некорректный баланс.")

    st.session_state.coins = new_balance

    if question_id not in st.session_state.rewarded_questions:
        st.session_state.rewarded_questions.append(question_id)

    return awarded

def request_secure_hint_purchase(question_id):
    """Запрашивает оплату подсказки через Supabase."""

    if not st.session_state.get("auth_user"):
        raise RuntimeError("Игрок не авторизован.")

    operation_id = get_hint_operation_id(question_id)

    # Сохраняем номер операции до обращения к серверу.
    st.session_state.hint_payment_pending = True

    try:
        result = spend_hint_secure(
            st.session_state.supabase_client,
            get_server_client(),
            st.session_state.auth_user["id"],
            operation_id,
            question_id,
        )

        return apply_confirmed_hint_purchase(result)

    except Exception:
        st.error(
            "⚠️ Не удалось подтвердить покупку подсказки. "
            "Монеты могли быть списаны. "
            "Не начинайте новую покупку."
        )
        return None

def get_hint_operation_id(question_id):
    """Возвращает номер покупки для текущего вопроса."""

    old_question_id = st.session_state.get(
        "hint_operation_question_id"
    )

    old_operation_id = st.session_state.get(
        "hint_operation_id"
    )

    if st.session_state.get("hint_payment_pending", False):
        if old_operation_id is None:
            raise RuntimeError(
                "Не найден номер незавершённой покупки."
            )

        if old_question_id != question_id:
            raise RuntimeError(
                "Сначала нужно завершить предыдущую покупку."
            )

        return old_operation_id

    if (
        old_question_id != question_id
        or old_operation_id is None
    ):
        st.session_state.hint_operation_id = str(uuid4())
        st.session_state.hint_operation_question_id = question_id

    return st.session_state.hint_operation_id

def reset_answer_state():
    st.session_state.answered = False
    st.session_state.selected_index = None

def start_pack(pack_id):
    if st.session_state.get("hint_payment_pending", False):
        st.warning(
            "Сначала нужно подтвердить предыдущую "
            "покупку подсказки."
        )
        return

    if PACKS[pack_id].get("price", 0) > 0:
        if not st.session_state.get("auth_user"):
            st.warning(
                "🔒 Для этой смены нужен платный аккаунт."
            )
            st.stop()

        try:
            subscription = load_subscription(
                st.session_state.supabase_client,
                st.session_state.auth_user["id"],
            )

            if not subscription:
                raise ValueError("Нет активной подписки.")

            access_until = datetime.fromisoformat(
                subscription["access_until"].replace(
                    "Z", "+00:00"
                )
            )

            if access_until <= datetime.now(timezone.utc):
                raise ValueError("Срок подписки истёк.")


            purchased_packs = load_unlocked_packs(
                st.session_state.supabase_client,
                st.session_state.auth_user["id"],
            )

            if pack_id not in purchased_packs:
                raise ValueError(
                    "Эта смена ещё не приобретена."
                )

        except Exception:
            st.warning(
                "🔒 Не удалось подтвердить действующую "
                "подписку. Дополнительная смена недоступна."
            )
            st.stop()

    st.session_state.selected_pack = pack_id
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.answer_order = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.hint_operation_id = None
    st.session_state.hint_operation_question_id = None
    st.session_state.game_finished = False
    st.session_state.ended_early = False
    st.session_state.early_finish_open = False


def return_to_pack_menu():

    if st.session_state.get("hint_payment_pending", False):
        st.warning(
            "Результат покупки подсказки ещё не подтверждён. "
            "Пока нельзя выйти в меню."
        )
        return

    st.session_state.selected_pack = None
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.answer_order = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.game_finished = False
    st.session_state.ended_early = False
    st.session_state.early_finish_open = False

def restart_game():
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.answer_order = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.hint_operation_id = None
    st.session_state.hint_operation_question_id = None
    st.session_state.game_finished = False
    st.session_state.ended_early = False
    st.session_state.early_finish_open = False


# START SCREEN

if "login_message" in st.session_state:
    st.success(st.session_state.pop("login_message"))

if st.session_state.screen == "home":
    st.markdown(
        """
        <div style="text-align: center; padding: 24px 10px;">
            <h1>Господин Ли хочет на пенсию</h1>
            <p style="font-size: 19px; color: #80685B;">
                Стажёр снова испортил перевод.
                Господин Ли снова потерял терпение.
                Кажется, без вас здесь не справятся.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, image_col, right_col = st.columns([1, 2, 1])

    with image_col:
        st.image("images/mr_li_neutral.png", width="stretch")

    st.markdown(
        """
        <div class="welcome-section">
            <h2>Добро пожаловать в отдел переводов!</h2>
            <p>
                Разбирайтесь в китайских выражениях,
                исправляйте ошибки стажёра,
                зарабатывайте монеты и открывайте новые смены.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="text-align: center; margin: 14px 0 26px;">
            <a href="https://ianakorshunova.github.io/chinese-with-iana/"
               target="_blank"
               rel="noopener noreferrer"
               style="
                   color: #9F603C;
                   font-size: 17px;
                   font-weight: 600;
                   text-decoration: none;
                   border-bottom: 1px solid #CDAA91;
                   padding-bottom: 3px;
               ">
                📚 Китайский с Яной — об авторе и занятиях
            </a>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("auth_user"):
        if st.button(
            "🎮 Вернуться к игре",
            width="stretch",
            type="primary",
        ):
            st.session_state.screen = "game"
            st.rerun()

    else:
        if st.button(
            "🎮 Начать игру без регистрации",
            width="stretch",
            type="primary",
        ):
            st.session_state.screen = "game"
            st.rerun()

    if not st.session_state.get("auth_user"):
        if st.button(
            "🔐 Войти в аккаунт",
            width="stretch",
        ):
            st.session_state.screen = "auth"
            st.rerun()
    else:
        st.caption(
            "✅ Вы уже вошли в аккаунт. "
            "Ваш прогресс сохраняется автоматически."
        )

    st.markdown(
        """
        <p class="guest-note">
            Пока прогресс гостя сохраняется только
            в текущей сессии браузера.
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.stop()


# AUTH SCREEN

if st.session_state.screen == "auth":

    # Запрещаем повторный вход поверх активного аккаунта
    if st.session_state.get("auth_user"):
        st.warning(
            "👤 Вы уже вошли в аккаунт. "
            "Чтобы сменить пользователя, сначала выйдите из текущего."
        )

        if st.session_state.get("save_pending", False):
            st.error(
                "⚠️ Есть несохранённый прогресс. "
                "Сначала вернитесь в игру и повторите сохранение."
            )

        if st.button("← Вернуться в игру", key="back_to_game_auth"):
            st.session_state.screen = "game"
            st.rerun()

        st.stop()

    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_auth_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"],
        )

    if "pending_email" not in st.session_state:
        st.session_state.pending_email = None

    if st.button("← На главную", key="auth_back"):
        st.session_state.screen = "home"
        st.rerun()

    st.markdown(
        """
        <div style="text-align: center; padding: 15px 0 25px;">
            <h1>Личный кабинет переводчика</h1>
            <p style="color: #80685B;">
                Сохраните монеты, рекорды и открытые смены.
                Господин Ли оценит вашу предусмотрительность.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, center_col, right_col = st.columns([1, 2, 1])

    with center_col:
        st.image("images/mr_li_neutral.png", width="stretch")

    REGISTRATION_ENABLED = False

    login_tab = st.tabs(["🔑 Вход"])[0]


    if REGISTRATION_ENABLED:
        with st.form("registration_form"):
            register_email = st.text_input(
                "Электронная почта",
                key="register_email",
            )

            register_password = st.text_input(
                "Пароль",
                type="password",
                key="register_password",
            )

            st.caption(
                "🔐 Минимум 8 символов. Рекомендуем 15 и больше. "
                "Используйте уникальный пароль."
            )

            register_confirm = st.text_input(
                "Повторите пароль",
                type="password",
                key="register_confirm",
            )

            register_submit = st.form_submit_button(
                "Создать аккаунт",
                width="stretch",
            )

            if register_submit:
                if not register_email or not register_password:
                    st.warning("Заполните email и пароль.")
                elif len(register_password) < 8:
                    st.warning(
                        "Пароль должен содержать минимум 8 символов."
                    )
                elif register_password != register_confirm:
                    st.error("Пароли не совпадают.")
                else:
                    try:
                        register_user(
                            st.session_state.supabase_client,
                            register_email,
                            register_password,
                        )
                        st.session_state.pending_email = (
                            register_email.strip().lower()
                        )
                        st.rerun()

                    except AuthApiError as error:
                        st.error(f"Ошибка регистрации: {error}")

    if st.session_state.pending_email:
        st.info(
            "На почту отправлен код подтверждения. "
            "Введите его ниже."
        )

        with st.form("verify_email_form"):
            verification_code = st.text_input(
                "Код из письма",
                placeholder="Введите код",
            )

            verify_submit = st.form_submit_button(
                "Подтвердить почту",
                width="stretch",
            )

            if verify_submit:
                try:
                    verify_email(
                        st.session_state.supabase_client,
                        st.session_state.pending_email,
                        verification_code,
                    )

                    st.session_state.pending_email = None
                    st.success(
                        "Почта подтверждена! "
                        "Теперь можно выполнить вход."
                    )

                except AuthApiError as error:
                    st.error(
                        f"Не удалось подтвердить почту: {error}"
                    )

    with login_tab:
        with st.form("login_form"):
            login_email = st.text_input(
                "Электронная почта",
                key="login_email",
            )

            login_password = st.text_input(
                "Пароль",
                type="password",
                key="login_password",
            )

            login_submit = st.form_submit_button(
                "Войти",
                width="stretch",
            )

            if login_submit:
                if not login_email or not login_password:
                    st.warning("Введите email и пароль.")
                else:
                    try:
                        result = login_user(
                            st.session_state.supabase_client,
                            login_email,
                            login_password,
                        )

                        verified_response = get_current_user(
                            st.session_state.supabase_client
                        )

                        user = (
                            verified_response.user
                            if verified_response is not None
                            else None
                        )

                        if user is None or not user.id:
                            st.error("Сервер не вернул данные пользователя.")
                        else:
                            try:

                                saved_progress = load_combined_progress(
                                    st.session_state.supabase_client,
                                    str(user.id),
                                )

                                purchased_hints = saved_progress["purchased_hints"]

                                saved_progress = validate_game_save(saved_progress)

                                saved_progress["purchased_hints"] = purchased_hints


                                saved_subscription = load_subscription(
                                    st.session_state.supabase_client,
                                    str(user.id),
                                )

                            except Exception as error:
                                # Завершаем неудачную попытку входа
                                try:
                                    logout_user(
                                        st.session_state.supabase_client
                                    )
                                except Exception:
                                    pass

                                # Убираем текущий клиент и данные аккаунта
                                st.session_state.pop("supabase_client", None)
                                st.session_state.pop("auth_user", None)

                                # Сбрасываем состояние сохранения
                                st.session_state.save_pending = False
                                st.session_state.scores_save_pending = False
                                st.session_state.full_save_pending = False

                                # Возвращаем гостевые игровые значения
                                for field, default_value in DEFAULT_STATE.items():
                                    st.session_state[field] = deepcopy(
                                        default_value
                                    )

                                st.error(
                                    "Не удалось загрузить игровой прогресс. "
                                    "Вход отменён. Попробуйте ещё раз."
                                )

                            else:
                                # Сбрасываем состояние предыдущего игрока
                                for field, default_value in DEFAULT_STATE.items():
                                    st.session_state[field] = deepcopy(default_value)

                                # Сбрасываем состояние сохранения
                                st.session_state.save_pending = False
                                st.session_state.scores_save_pending = False
                                st.session_state.full_save_pending = False

                                # Восстанавливаем сохранённые данные
                                if isinstance(saved_progress, dict):
                                    for field in SAVE_FIELDS:
                                        if field in saved_progress:
                                            if field == "best_scores":
                                                st.session_state.best_scores.update(
                                                    saved_progress[field]
                                                )
                                            else:
                                                st.session_state[field] = deepcopy(
                                                    saved_progress[field]
                                                )
                                st.session_state.purchased_hints = list(
                                        saved_progress.get("purchased_hints", [])
                                    )

                                st.session_state.auth_user = {
                                    "id": str(user.id),
                                    "email": user.email or "",
                                }

                                st.session_state.subscription = saved_subscription

                                st.session_state.login_message = (
                                    "✅ Вход выполнен! "
                                    "Господин Ли приветствует нового сотрудника."
                                )

                                st.session_state.screen = "game"
                                st.rerun()


                    except AuthApiError as error:
                        st.error(f"Не удалось войти: {error}")

    st.caption(
        "Личный аккаунт позволяет сохранять игровой прогресс "
        "в облаке. Сейчас аккаунты создаются вручную. "
        "Бесплатные смены доступны без регистрации."
    )

    st.stop()

# ACCOUNT PANEL

if st.session_state.get("auth_user"):

    subscription_inactive = False

    try:
        subscription = load_subscription(
            st.session_state.supabase_client,
            st.session_state.auth_user["id"],
        )

        if not subscription:
            subscription_inactive = True
        else:
            access_until = datetime.fromisoformat(
                subscription["access_until"].replace("Z", "+00:00")
            )
            subscription_inactive = (
                access_until <= datetime.now(timezone.utc)
            )

    except Exception:
        st.warning(
            "⚠️ Не удалось проверить подписку. "
            "Попробуйте обновить страницу позже."
        )


    if st.session_state.get("save_pending", False) and not subscription_inactive:
        st.warning(
            "⚠️ Прогресс пока не сохранён. "
            "Не выходите из аккаунта, пока сохранение не завершится."
        )

        if st.button(
            "🔄 Повторить сохранение",
            key="retry_save_button",
        ):
            scores_ok = True
            full_ok = True

            # Обрабатываем старое состояние сохранения
            if (
                st.session_state.get("save_pending", False)
                and not st.session_state.get("scores_save_pending", False)
                and not st.session_state.get("full_save_pending", False)
            ):
                st.session_state.full_save_pending = True

            if st.session_state.get("scores_save_pending", False):
                scores_ok = autosave_scores_only()

            if st.session_state.get("full_save_pending", False):
                full_ok = autosave_progress()

            if (
                scores_ok
                and full_ok
                and not st.session_state.get("save_pending", False)
            ):
                st.success("✅ Прогресс успешно сохранён!")
                st.rerun()
            else:
                st.error(
                    "Не удалось сохранить весь прогресс. "
                    "Попробуйте ещё раз позже."
                )

    if subscription_inactive:
        st.info(
            "🔒 Подписка закончилась. Бесплатные смены "
            "и получение монет доступны, но облачное "
            "сохранение рекордов временно отключено. "
            "Ваш прежний прогресс сохранится."
        )

    st.caption(
        f"👤 Вы вошли как "
        f"{st.session_state.auth_user['email']}"
    )

    if st.button(
        "🚪 Выйти из аккаунта",
        key="logout_button",
        disabled=(
            st.session_state.get("save_pending", False)
            and not subscription_inactive
        ),
    ):
        try:
            logout_user(st.session_state.supabase_client)

            # Удаляем данные авторизации
            st.session_state.pop("auth_user", None)
            st.session_state.pop("login_message", None)

            # Очищаем состояние сохранения
            st.session_state.save_pending = False
            st.session_state.scores_save_pending = False
            st.session_state.full_save_pending = False

            # Сбрасываем игровой прогресс до гостевых значений
            for field, default_value in DEFAULT_STATE.items():
                st.session_state[field] = deepcopy(default_value)

            st.session_state.screen = "home"
            st.rerun()

        except Exception as error:
            st.error(f"Не удалось выйти: {error}")

if st.session_state.selected_pack is None:

    if st.session_state.show_collection:
        if st.button(
            "← К списку смен",
            key="back_from_collection",
            width="stretch",
        ):
            st.session_state.show_collection = False
            st.rerun()

        st.divider()
        st.markdown("## 🖼️ Моя коллекция")
        st.caption(
            "Корпоративные сокровища отдела переводов."
        )

        owned = st.session_state.owned_cards
        st.markdown(f"**Собрано: {len(owned)} из 2**")

        card_left, card_right = st.columns(2)

        with card_left:
            if "mr_li_vacation_cancelled" in owned:
                with st.container(key="collection_li"):
                    st.image(
                        "images/mr_li_vacation.png",
                        width="stretch",
                    )
                    st.markdown(
                        "**🏝️ Господин Ли. Отпуск отменяется**"
                    )
                    st.caption(
                        "Отпуск начинается. Релиз возражает."
                    )
            else:
                st.info("🔒 Отпуск господина Ли ещё не приобретён.")

        with card_right:
            if "intern_five_minutes" in owned:
                with st.container(key="collection_intern"):
                    st.image(
                        "images/trainee_before_release.png",
                        width="stretch",
                    )
                    st.markdown(
                        "**📚 Стажёр. Пять минут до релиза**"
                    )
                    st.caption(
                        "Ошибка найдена. "
                        "Время исправления — неизвестно."
                    )
            else:
                st.info("🔒 Карточка стажёра ещё не приобретена.")

        st.stop()

    if st.button(
        "← На главную",
        key="back_home",
        width="stretch",
    ):
        st.session_state.screen = "home"
        st.rerun()

    st.divider()

    st.markdown(
        """
        <div class="pack-heading">
            <h2>Выберите смену</h2>
            <p>
                Переводы стажёра угрожают компании.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="menu-wallet">
            🪙 Монеты: <strong>{st.session_state.coins}</strong>
            <div class="coin-note">
                За каждый вопрос монеты начисляются только один раз.
                Повторное прохождение помогает улучшить рекорд.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Выберите направление")

    st.radio(
    "Выберите режим:",
    options=["vocabulary", "translation"],
    format_func=lambda mode: {
        "vocabulary": "📚 Изучение лексики",
        "translation": "✍️ Переводческие решения",
    }[mode],
    key="selected_mode",
    horizontal=True,
    label_visibility="collapsed",
)

    if st.session_state.selected_mode == "vocabulary":
        st.caption(
            "Изучайте китайские слова, выражения "
            "и необычные названия."
        )
    else:
        st.caption(
            "Выбирайте естественный перевод "
            "с учётом контекста и ситуации."
        )

    pack_items = [
        (pack_id, pack_data)
        for pack_id, pack_data in PACKS.items()
        if (
            pack_data.get("mode") == st.session_state.selected_mode
            and any(q.get("pack") == pack_id for q in QUESTIONS)
        )
    ]
    cards_per_row = 2

    for row_start in range(0, len(pack_items), cards_per_row):
        row_items = pack_items[row_start:row_start + cards_per_row]
        if len(row_items) == 1:
            left_spacer, center_column, right_spacer = st.columns(
                [1, 2, 1]
            )
            row_columns = [center_column]
        else:
            row_columns = st.columns(cards_per_row)

        for column, (pack_id, pack_data) in zip(
            row_columns,
            row_items,
        ):
            question_count = sum(
                question["pack"] == pack_id
                for question in QUESTIONS
            )

            best_score = st.session_state.best_scores.get(
                pack_id,
                0,
            )

            pack_price = pack_data.get("price", 0)

            is_unlocked = (
                pack_price == 0
                or pack_id in st.session_state.unlocked_packs
            )

            if is_unlocked:
                pack_status = "✅ Открыто"

                if pack_price > 0:
                    subscription = st.session_state.get("subscription")
                    access_active = False

                    if subscription and subscription.get("access_until"):
                        try:
                            access_until = datetime.fromisoformat(
                                subscription["access_until"].replace(
                                    "Z", "+00:00"
                                )
                            )
                            access_active = (
                                access_until > datetime.now(timezone.utc)
                            )
                        except (ValueError, TypeError):
                            pass

                    if not access_active:
                        pack_status = "🔒 Нужна активная подписка"
            else:
                pack_status = f"🔒 Нужно 🪙 {pack_price}"

            with column:
                st.markdown(
                    f'<h3 class="pack-heading">{pack_data["title"]}</h3>',
                    unsafe_allow_html=True,
                )
                card_html = (
                    f'<div class="pack-card">'
                    f'<div class="pack-meta">'
                    f'<span>{question_count} заданий</span>'
                    f'<span class="best-score">'
                    f'🏆 Рекорд: {best_score}/{question_count}'
                    f'</span>'
                    f'<span class="pack-status">{pack_status}</span>'
                    f'</div>'
                    f'</div>'
                )

                st.markdown(
                    card_html,
                    unsafe_allow_html=True,
                )

                if is_unlocked:
                    if st.button(
                        "Начать",
                        key=f"start_{pack_id}",
                        width="stretch",
                        disabled=(
                            pack_price > 0
                            and not access_active
                        ),
                    ):
                        start_pack(pack_id)
                        st.rerun()

                elif st.session_state.coins >= pack_price:
                    if st.button(
                        f"Открыть за 🪙 {pack_price}",
                        key=f"unlock_{pack_id}",
                        width="stretch",
                        disabled=not bool(st.session_state.get("auth_user")),
                    ):

                        try:
                            user_id = st.session_state.auth_user["id"]

                            result = purchase_pack_secure(
                                st.session_state.supabase_client,
                                get_server_client(),
                                user_id,
                                pack_id,
                            )

                            if result["purchased"]:
                                st.session_state.coins = result["new_balance"]

                                free_packs = [
                                    pack_id
                                    for pack_id, pack_data in PACKS.items()
                                    if pack_data.get("price", 0) == 0
                                ]

                                purchased_packs = load_unlocked_packs(
                                    st.session_state.supabase_client,
                                    user_id,
                                )

                                st.session_state.unlocked_packs = list(
                                    dict.fromkeys(free_packs + purchased_packs)
                                )

                                st.toast("🎉 Новая смена открыта!")
                                st.rerun()
                            else:
                                st.warning("Эта смена уже приобретена.")

                        except Exception:
                            st.error(
                                "Не удалось завершить покупку. "
                                "Проверьте баланс и подписку."
                            )

                else:
                    st.button(
                        f"Нужно 🪙 {pack_price}",
                        key=f"locked_{pack_id}",
                        width="stretch",
                        disabled=True,
                    )

    if st.button(
        "🖼️ Посмотреть мою коллекцию",
        key="open_collection",
        width="stretch",
    ):
        st.session_state.show_collection = True
        st.rerun()

    st.markdown(
        """
        <div style="text-align: center; margin: 20px 0 10px;">
            <a href="https://t.me/iana_korshunova"
               target="_blank"
               rel="noopener noreferrer"
               style="
                   color: #9F603C;
                   font-size: 15px;
                   font-weight: 500;
                   text-decoration: none;
                   border-bottom: 1px solid #CDAA91;
                   padding-bottom: 3px;
               ">
                🐛 Нашли ошибку в задании? Напишите автору
            </a>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # COLLECTIBLE CARDS — SHOP PREVIEW

    st.divider()

    st.markdown("### 🖼️ Коллекция отдела переводов")

    st.markdown(
        "За хорошую работу полагается награда. "
        "За плохую — тоже, если стажёр её нарисовал."
    )

    card_left, card_right = st.columns(2)

    with card_left:
        st.image(
            "images/mr_li_vacation.png",
            width="stretch",
        )

        st.markdown("**🏝️ Господин Ли. Отпуск отменяется**")

        st.caption(
            "Редкая карточка · 🪙 150"
        )

        st.caption(
            "Отпуск начинается. Релиз возражает."
        )

        if "mr_li_vacation_cancelled" in st.session_state.owned_cards:
            st.success("✅ Уже в коллекции")
        else:
            if st.button(
                "🪙 Купить за 150",
                key="buy_li_vacation",
                width="stretch",
            ):
                if buy_card("mr_li_vacation_cancelled", 150):
                    st.rerun()

    with card_right:
        st.image(
            "images/trainee_before_release.png",
            width="stretch",
        )

        st.markdown("**📚 Стажёр. Пять минут до релиза**")

        st.caption(
            "Редкая карточка · 🪙 100"
        )

        st.caption(
            "Ошибка найдена. Время исправления — неизвестно."
        )


        if "intern_five_minutes" in st.session_state.owned_cards:
            st.success("✅ Уже в коллекции")
        else:
            if st.button(
                "🪙 Купить за 100",
                key="buy_intern_release",
                width="stretch",
            ):
                if buy_card("intern_five_minutes", 100):
                    st.rerun()

    st.caption(
        "🎁 Купленные карточки остаются в коллекции. "
        "Для постоянного сохранения войдите в аккаунт."
    )

    st.stop()

selected_pack = st.session_state.selected_pack

# Проверяем доступ к уже запущенной платной смене.
if PACKS[selected_pack].get("price", 0) > 0:
    access_ok = False

    try:
        if st.session_state.get("auth_user"):
            user_id = st.session_state.auth_user["id"]

            subscription = load_subscription(
                st.session_state.supabase_client,
                user_id,
            )

            purchased_packs = load_unlocked_packs(
                st.session_state.supabase_client,
                user_id,
            )

            if subscription and selected_pack in purchased_packs:
                access_until = datetime.fromisoformat(
                    subscription["access_until"].replace(
                        "Z", "+00:00"
                    )
                )

                access_ok = (
                    access_until > datetime.now(timezone.utc)
                )

    except Exception:
        access_ok = False

    if not access_ok:
        st.warning(
            "🔒 Не удалось подтвердить доступ к этой смене. "
            "Проверьте подписку или соединение."
        )

        if st.button(
            "← К выбору смен",
            key="paid_pack_access_back",
        ):
            return_to_pack_menu()
            st.rerun()

        st.stop()

pack_questions = [
    question
    for question in QUESTIONS
    if question["pack"] == selected_pack
]

question = pack_questions[st.session_state.question_index]
total_questions = len(pack_questions)
pack_data = PACKS[selected_pack]

# st.markdown(
#     f"### {pack_data['title']}"
# )
st.markdown(
    f'<div class="pack-screen-title">{pack_data["title"]}</div>',
    unsafe_allow_html=True,
)

@st.dialog("🚪 Смена завершена досрочно")
def show_early_finish_dialog():
    answered_count = (
        st.session_state.question_index
        + (1 if st.session_state.answered else 0)
    )

    st.success(
        f"🏆 Правильных ответов: {st.session_state.score} "
        f"из {answered_count} выполненных заданий."
    )

    st.caption(
        f"Всего вопросов в теме: {total_questions}. "
        "Рекорд за неполную смену не обновляется. "
        "Заработанные монеты остаются у вас."
    )

    restart_col, menu_col = st.columns(2)

    with restart_col:
        if st.button(
            "🔄 Начать заново",
            key="dialog_early_restart",
            width="stretch",
            disabled=st.session_state.get(
                "hint_payment_pending", False
            ),
        ):
            restart_game()
            st.rerun()

    with menu_col:
        if st.button(
            "← К выбору смен",
            key="dialog_early_menu",
            width="stretch",
        ):
            return_to_pack_menu()
            st.rerun()

mr_li_avatar = image_to_base64("images/mr_li_neutral.png")
trainee_avatar = image_to_base64("images/trainee.png")

hero_html = f"""
<div class="li-hero">
<div class="li-hero-portrait li-hero-left">
<img src="data:image/png;base64,{mr_li_avatar}" alt="Господин Ли">
</div>
<div class="li-hero-mobile-avatars">
<img src="data:image/png;base64,{mr_li_avatar}" alt="Господин Ли">
<img src="data:image/png;base64,{trainee_avatar}" alt="Стажёр">
</div>
<div class="li-hero-text">
<h1>Господин Ли хочет на пенсию</h1>
<p>Все переводы плохи. Но один всё-таки меньше угрожает релизу.</p>
</div>
<div class="li-hero-portrait li-hero-right">
<img src="data:image/png;base64,{trainee_avatar}" alt="Стажёр">
</div>
</div>
"""

st.markdown(hero_html, unsafe_allow_html=True)

st.divider()

coffee_col, patience_col, release_col, money_col = st.columns(4)

with coffee_col:
    st.metric("☕ Кофе", "82%")

with patience_col:
    st.metric("🧘 Терпение", f"{st.session_state.patience}%")

with release_col:
    st.metric("🚀 Релиз", "сегодня")

with money_col:
    st.metric(
        "Монеты",
        f"🪙 {st.session_state.coins}",
    )

st.progress(
    st.session_state.question_index / total_questions,
    text=f"Задание {st.session_state.question_index + 1} из {total_questions}",
)

st.warning(
    "Господин Ли: Стажёр, выберите перевод. "
    "Желательно тот, после которого нас не удалят из магазина приложений."
)

st.subheader(f"Задание {st.session_state.question_index + 1}")
st.markdown(
    f"""
    <div class="chinese-card">
        <div class="phrase">{question["chinese"]}</div>
        <div class="context">
            Контекст: {question["context"]}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Слова, которые можно открыть до ответа
hint_words = [
    item
    for item in question.get("words", [])
    if item.get("hint_visible", True)
]

# Платная подсказка до ответа
if not st.session_state.answered and hint_words:

    question_id = get_question_reward_id(
        st.session_state.selected_pack,
        question,
    )

    hint_already_purchased = (
        bool(st.session_state.get("auth_user"))
        and question_id in st.session_state.get("purchased_hints", [])
    )

    if not st.session_state.words_opened:

        if (
            st.session_state.get("auth_user")
            and st.session_state.get("hint_payment_pending", False)
        ):
            if st.button(
                "🔄 Повторить подтверждение покупки",
                key="retry_hint_payment",
                width="stretch",
            ):
                question_id = get_question_reward_id(
                    st.session_state.selected_pack,
                    question,
                )

                result = request_secure_hint_purchase(question_id)

                if result is not None:
                    st.rerun()

        if hint_already_purchased:
                if st.button(
                    "🔍 Открыть купленную подсказку",
                    width="stretch",
                    key=f"owned_hint_{st.session_state.question_index}",
                ):
                    st.session_state.words_opened = True
                    st.rerun()

        elif st.session_state.coins >= HINT_COST:
            if st.button(
                f"🪙 Посмотреть слова — {HINT_COST} монет",
                width="stretch",
                key=f"words_{st.session_state.question_index}",
                disabled=bool(
                    st.session_state.get("auth_user")
                    and st.session_state.get("hint_payment_pending", False)
                ),
            ):
                if st.session_state.get("auth_user"):
                    question_id = get_question_reward_id(
                        st.session_state.selected_pack,
                        question,
                    )

                    result = request_secure_hint_purchase(question_id)

                    if result is not None:
                        autosave_progress()
                        st.rerun()
                else:
                    st.session_state.coins -= HINT_COST
                    st.session_state.words_opened = True

                    autosave_progress()
                    st.rerun()
        else:
            st.button(
                "🪙 Недостаточно монет",
                width="stretch",
                disabled=True,
                key=f"no_coins_{st.session_state.question_index}",
            )

    if st.session_state.words_opened:
        with st.expander("🔍 Подсказка открыта", expanded=True):
            for item in hint_words:
                st.markdown(
                    f"**{item['word']}** "
                    f"— *{item['pinyin']}* "
                    f"— {item['meaning']}"
                )

st.write(
    question.get(
        "prompt",
        "Какой перевод подходит лучше всего?",
    )
)

# Создаём порядок ответов один раз для текущего вопроса
if st.session_state.answer_order is None:
    st.session_state.answer_order = list(
        range(len(question["answers"]))
    )
    random.shuffle(st.session_state.answer_order)


letters = ["A", "B", "C"]

for display_index, index in enumerate(
    st.session_state.answer_order
):
    answer_text = question["answers"][index]

    if st.button(
        f"{letters[display_index]}. {answer_text}",
        width="stretch",
        disabled=(
            st.session_state.answered
            or st.session_state.get("hint_payment_pending", False)
        ),
        key=f"question_{st.session_state.question_index}_answer_{index}",
    ):

        if index == question["correct_index"]:
            reward_id = get_question_reward_id(
                selected_pack,
                question,
            )

            if st.session_state.words_opened:
                reward = REWARD_WITH_HINT
            else:
                reward = REWARD_WITHOUT_HINT

            if st.session_state.get("auth_user"):
                try:
                    grant_secure_question_reward(
                        reward_id,
                        reward,
                    )
                except Exception:
                    st.error(
                        "⚠️ Не удалось подтвердить награду. "
                        "Попробуйте выбрать ответ ещё раз."
                    )
                    st.stop()

            elif reward_id not in st.session_state.rewarded_questions:
                st.session_state.coins += reward
                st.session_state.rewarded_questions.append(
                    reward_id
                )

            st.session_state.score += 1

        st.session_state.selected_index = index
        st.session_state.answered = True

        autosave_progress()
        st.rerun()


if st.session_state.answered:
    st.divider()

    selected_index = st.session_state.selected_index
    is_correct = selected_index == question["correct_index"]

    if is_correct:
        reaction_image = "images/mr_li_approved.png"
    else:
        wrong_images = question.get("wrong_images", [])

        if (
            selected_index < len(wrong_images)
            and wrong_images[selected_index]
        ):
            reaction_image = wrong_images[selected_index]
        elif st.session_state.patience <= 40:
            reaction_image = "images/mr_li_angry.png"
        else:
            reaction_image = "images/mr_li_neutral.png"

    reaction_image_col, reaction_text_col = st.columns(
        [1, 3],
        vertical_alignment="center",
    )

    with reaction_image_col:
        st.image(
            reaction_image,
            width="stretch",
        )

    with reaction_text_col:
        if is_correct:
            st.success(
                "✅ Господин Ли не возражает. Это уже достижение."
            )
            st.info(
                "Господин Ли: Приемлемо. "
                "Я пока не буду отправлять ваше резюме конкурентам."
            )
        else:
            wrong_reactions = question.get("wrong_reactions", [])

            if selected_index < len(wrong_reactions):
                reaction_text = wrong_reactions[selected_index]
            else:
                reaction_text = ""

            st.error(
                "❌ Релиз снова оказался под угрозой."
            )
            st.info(
                f"Господин Ли: "
                f"{reaction_text or 'Стажёр, у меня больше нет слов.'}"
            )

    st.markdown("#### Почему?")
    st.write(question["explanation"])

    # Бесплатный словарь после ответа
    if question.get("words"):
        with st.expander("📖 Разбор слов и пиньинь", expanded=False):
            for item in question.get("words", []):
                st.markdown(
                    f"**{item['word']}** "
                    f"— *{item['pinyin']}* "
                    f"— {item['meaning']}"
                )

    # Иллюстрация блюда после ответа
    food_image = question.get("food_image", "")

    if food_image and Path(food_image).is_file():
        left, center, right = st.columns([1, 1.2, 1])

        with center:
            st.image(
                str(food_image),
                width="stretch",
            )

    st.write(
        f"🏆 Счёт: **{st.session_state.score} / "
        f"{st.session_state.question_index + 1}**"
    )

    is_last_question = (
        st.session_state.question_index == total_questions - 1
    )

    if not is_last_question:

        if st.button(
            "Следующее задание →",
            width="stretch",
            disabled=st.session_state.get(
                "hint_payment_pending", False
            ),
        ):

            st.session_state.question_index += 1
            st.session_state.answered = False
            st.session_state.selected_index = None
            st.session_state.words_opened = False
            st.session_state.hint_operation_id = None
            st.session_state.hint_operation_question_id = None
            st.session_state.answer_order = None
            st.rerun()

    else:
        if not st.session_state.game_finished:
            if st.button(
                "Завершить смену",
                width="stretch",
                disabled=st.session_state.get(
                    "hint_payment_pending", False
                ),
            ):
                st.session_state.game_finished = True
                st.rerun()

        else:
            current_pack = st.session_state.selected_pack
            current_score = st.session_state.score
            previous_best = st.session_state.best_scores.get(
                current_pack,
                0,
            )

            if current_score > previous_best:
                st.session_state.best_scores[current_pack] = current_score

                autosave_scores_only()

                st.info("🏆 Новый лучший результат!")

            st.success(
                f"Смена окончена! Результат: "
                f"{current_score} / {total_questions}"
            )

            if current_score == total_questions:
                st.write(
                    "Господин Ли разрешил вам приблизиться "
                    "к релизной кнопке."
                )
            elif current_score >= total_questions / 2:
                st.write(
                    "Испытательный срок продолжается. "
                    "Это почти комплимент."
                )
            else:
                st.write(
                    "Господин Ли открыл сайт с вакансиями. Для себя."
                )

            restart_col, menu_col = st.columns(2)

            with restart_col:
                if st.button(
                    "🔄 Начать заново",
                    width="stretch",
                    disabled=st.session_state.get(
                        "hint_payment_pending", False
                    ),
                ):
                    restart_game()
                    st.rerun()

            with menu_col:
                if st.button(
                    "← К выбору смен",
                    width="stretch",
                ):
                    return_to_pack_menu()
                    st.rerun()

# Кнопка досрочного завершения смены
if (
    not st.session_state.game_finished
    and (
        st.session_state.question_index < total_questions - 1
        or not st.session_state.answered
    )
):
    # Одно место для кнопки и панели результатов
    early_finish_slot = st.empty()

    if not st.session_state.get("early_finish_open", False):
        with early_finish_slot.container():
            if st.button(
                "🚪 Закончить смену — результаты ниже ↓",
                key="finish_early",
                width="stretch",
                disabled=st.session_state.get(
                    "hint_payment_pending", False
                ),
            ):
                st.session_state.early_finish_open = True

    if st.session_state.get("early_finish_open", False):
        with early_finish_slot.container():
            answered_count = (
                st.session_state.question_index
                + (1 if st.session_state.answered else 0)
            )

            st.info("🚪 Итоги смены ниже ↓ Выберите дальнейшее действие.")

            st.success(
                f"🏆 Правильных ответов: {st.session_state.score} "
                f"из {answered_count} выполненных заданий."
            )

            st.caption(
                f"Всего вопросов: {total_questions}. "
                "Рекорд за неполную смену не обновляется. "
                "Заработанные монеты сохраняются."
            )

            restart_col, menu_col = st.columns(2)

            with restart_col:
                if st.button(
                    "🔄 Начать заново",
                    key="inline_early_restart",
                    width="stretch",
                    disabled=st.session_state.get(
                        "hint_payment_pending", False
                    ),
                ):
                    st.session_state.early_finish_open = False
                    restart_game()
                    st.rerun()

            with menu_col:
                if st.button(
                    "← К выбору смен",
                    key="inline_early_menu",
                    width="stretch",
                ):
                    st.session_state.early_finish_open = False
                    return_to_pack_menu()
                    st.rerun()

            if st.button(
                "Продолжить смену",
                key="inline_early_cancel",
                width="stretch",
            ):
                st.session_state.early_finish_open = False
                st.rerun()