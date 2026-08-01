import base64
from pathlib import Path
from textwrap import dedent

import streamlit as st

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
            },
            {
                "word": "勿",
                "pinyin": "wù",
                "meaning": "не, нельзя",
            },
            {
                "word": "重复",
                "pinyin": "chóngfù",
                "meaning": "повторять; повторно",
            },
            {
                "word": "提交",
                "pinyin": "tíjiāo",
                "meaning": "отправлять; подавать",
            },
        ],
        "answers": [
            "Пожалуйста, не подчиняйтесь повторно.",
            "Не отправляйте повторно.",
            "Пожалуйста, не повторяйте представление.",
        ],
        "correct_index": 1,
        "explanation": (
            "提交 в интерфейсе обычно означает «отправить» или «подать». "
            "Пользователя просят не отправлять одни и те же данные повторно."
        ),
        "wrong_reactions": [
            "Подчиняться здесь никому не нужно. Хотя я уже почти подчинился судьбе.",
            "",
            "«Повторять представление» можно в театре. У нас, к сожалению, интерфейс.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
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
            },
            {
                "word": "已经 / 已",
                "pinyin": "yǐjīng / yǐ",
                "meaning": "уже; действие завершено",
            },
            {
                "word": "取消",
                "pinyin": "qǔxiāo",
                "meaning": "отменить",
            },
        ],
        "answers": [
            "Заказ отменён.",
            "Распоряжение было устранено.",
            "Покупка подверглась аннулированию.",
        ],
        "correct_index": 0,
        "explanation": (
            "Для короткого статуса интерфейса естественный вариант — "
            "«Заказ отменён». Остальные переводы перегружены "
            "или неверно передают значение 订单."
        ),
        "wrong_reactions": [
            "",
            "Мы продаём товары, а не устраняем распоряжения.",
            "Пользователь хотел купить носки, а оказался на заседании суда?!",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
        ],
    },
    {
        "chinese": "暂无相关内容",
        "pinyin": "Zàn wū xiāngguān nèiróng",
        "level": "advanced",
        "category": "ui",
        "pack": "release_burning",
        "context": "Пустой экран результатов поиска.",
        "words": [
            {
                "word": "暂无",
                "pinyin": "zànwú",
                "meaning": "пока нет; временно отсутствует",
            },
            {
                "word": "相关",
                "pinyin": "xiāngguān",
                "meaning": "связанный; соответствующий",
            },
            {
                "word": "内容",
                "pinyin": "nèiróng",
                "meaning": "содержание; контент",
            },
        ],
        "answers": [
            "Соответствующее содержание временно не существует.",
            "Ничего не найдено.",
            "Пока что отсутствует относящийся контент.",
        ],
        "correct_index": 1,
        "explanation": (
            "В интерфейсе перевод не обязан повторять структуру оригинала. "
            "«Ничего не найдено» кратко и естественно передаёт смысл экрана."
        ),
        "wrong_reactions": [
            "Этот перевод существует. К сожалению.",
            "",
            "Контент, возможно, и относится. Перевод — уже нет.",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_neutral.png",
        ],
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
            },
            {
                "word": "油",
                "pinyin": "yóu",
                "meaning": "масло; топливо",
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
            "Персонаж увидел, как его любимый человек разговаривает "
            "с кем-то другим."
        ),
        "words": [
            {
                "word": "他",
                "pinyin": "tā",
                "meaning": "он",
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "указывает на текущее состояние -> в данный момент",
            },
            {
                "word": "吃",
                "pinyin": "chī",
                "meaning": "есть",
            },
            {
                "word": "醋",
                "pinyin": "cù",
                "meaning": "уксус",
            },
        ],
        "answers": [
            "Он ест уксус.",
            "Он ревнует.",
            "Он решил попробовать что-то кислое.",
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
                "Он попробовал не кислое. Он попробовал ревность. "
                "Она, судя по всему, тоже кислая."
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
            "Стажёр паникует из-за сложного задания. "
            "Господин Ли пытается его успокоить."
        ),
        "words": [
            {
                "word": "慢",
                "pinyin": "màn",
                "meaning": "медленный; медленно",
            },
            {
                "word": "来",
                "pinyin": "lái",
                "meaning": "приходить",
            },
        ],
        "answers": [
            "Иди медленнее, дедлайн подождёт.",
            "Приходи медленно.",
            "Не торопись, делай всё постепенно.",
        ],
        "correct_index": 2,
        "explanation": (
            "慢慢来 не означает буквальное движение с маленькой скоростью. "
            "Так говорят, когда хотят успокоить человека: "
            "«Не торопись», «Делай постепенно», «Всё получится»."
        ),
        "wrong_reactions": [
            (
                "Дедлайн, к сожалению, не подождёт. "
                "А вот паниковать действительно можно чуть медленнее."
            ),
            (
                "Ты и так передо мной. Куда тебе приходить???"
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
        "chinese": "多喝热水！",
        "pinyin": "Duō hē rèshuǐ!",
        "level": "beginner",
        "category": "everyday",
        "pack": "literally_not",
        "context": (
            "Стажёр очень устал и жалуется господину Ли. "
            "Господин Ли отвечает: 多喝热水。"
        ),
        "prompt": "Почему в этой ситуации используют 多喝热水?",
        "words": [
            {
                "word": "多",
                "pinyin": "duō",
                "meaning": "много; больше",
            },
            {
                "word": "喝",
                "pinyin": "hē",
                "meaning": "пить",
            },
            {
                "word": "热",
                "pinyin": "rè",
                "meaning": "горячий; горячо",
            },
            {
                "word": "水",
                "pinyin": "shuǐ",
                "meaning": "вода",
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
            "Но в бытовом разговоре эту фразу часто используют как "
            "универсальный способ выразить заботу, когда не знают, "
            "что ещё можно посоветовать."
        ),
        "wrong_reactions": [
            (
                "Ты устал, а не потерялся в пустыне. "
                "Диагноз по одной реплике отменяется."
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
        "chinese": "别忘打卡!",
        "pinyin": "Dǎ kǎ",
        "level": "beginner",
        "category": "work",
        "pack": "literally_not",
        "context": (
            "Сотрудник пришёл в офис и должен отметить начало рабочего дня "
            "в системе."
        ),
        "words": [
            {
                "word": "别",
                "pinyin": "bié",
                "meaning": "не",
            },
            {
                "word": "忘",
                "pinyin": "wàng",
                "meaning": "забывать",
            },
            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": "бить; делать",
            },
            {
                "word": "卡",
                "pinyin": "kǎ",
                "meaning": "карта; карточка",
            },
        ],
        "answers": [
            "Не забудь ударить карту!",
            "Обязательно отметься в системе!",
            "Стоит проверить банковскую карту на прочность!",
        ],
        "correct_index": 1,
        "explanation": (
            "В рабочем контексте 打卡 означает отметиться в системе, "
            "зафиксировать начало смены или приложить пропуск."
        ),
        "wrong_reactions": [
            (
                "Пропуск нужно приложить к терминалу, а не избивать. "
                "Служба безопасности уже идёт."
            ),
            "",
            (
                "Банковская карта ни в чём не виновата. "
                "Хотя стажёр, кажется, считает иначе."
            ),
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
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
            },
            {
                "word": "颈",
                "pinyin": "jǐng",
                "meaning": "шея",
            },
            {
                "word": "鹿",
                "pinyin": "lù",
                "meaning": "олень",
            },
            {
                "word": "太",
                "pinyin": "tài",
                "meaning": "слишком",
            },
            {
                "word": "高",
                "pinyin": "gāo",
                "meaning": "высокий",
            },
        ],
        "answers": [
            "Жираф слишком высокий.",
            "Жираф такой милый.",
            "Жираф плохо пахнет.",
        ],
        "correct_index": 0,
        "explanation": (
            "长颈鹿 означает «жираф», а 太高 — «слишком высокий». "
            "Поэтому правильный перевод: «Жираф слишком высокий». "
            "Остальные варианты меняют признак животного и не соответствуют исходной фразе."
        ),
        "wrong_reactions": [
            "",
            "Милый — возможно. Но в исходной фразе обсуждают его рост.",
            "Запах жирафа в задании не оценивали. К счастью.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_horrified.png",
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
            },
            {
                "word": "鼠",
                "pinyin": "shǔ",
                "meaning": "мышь; крыса",
            },
            {
                "word": "呢",
                "pinyin": "ne",
                "meaning": "а где?; что насчёт...?",
            },
        ],
        "answers": [
            "Кенгуру голодный?",
            "А где кенгуру?",
            "Здесь есть кенгуру?",
        ],
        "correct_index": 1,
        "explanation": (
            "袋鼠 означает «кенгуру». 呢 переводится как «а где?; что насчёт...?» "
            "Поэтому правильный перевод: «А где кенгуру?» "
            "Остальные варианты говорят о другом и не соответствуют исходной фразе."
        ),
        "wrong_reactions": [
            "Голод кенгуру станет проблемой, когда посетитель его увидит.",
            "",
            "Стажёр, спросили не про это. Будь внимательнее.",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
            "",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "别看河马了，他害羞。",
        "pinyin": "Bié kàn hémǎle, tā hàixiū.",
        "level": "beginner",
        "category": "animals",
        "pack": "zoo",
        "context": "Животное в зоопарке прячется от посетителей.",
        "words": [
            {
                "word": "别......了",
                "pinyin": "bié... le",
                "meaning": "Не...",
            },
            {
                "word": "看",
                "pinyin": "kàn",
                "meaning": "смотреть; читать",
            },
            {
                "word": "河",
                "pinyin": "hé",
                "meaning": "река",
            },

            {
                "word": "马",
                "pinyin": "mǎ",
                "meaning": "лошадь",
            },

            {
                "word": "害羞",
                "pinyin": "hàixiū",
                "meaning": "стесняться; смущаться",
            },

        ],
        "answers": [
            "Не смотри на бегемота, он пугается.",
            "Не наблюдай за бегемотом: он спит.",
            "Не смотри на бегемота, он стесняется.",
        ],
        "correct_index": 2,
        "explanation": (
            "别......了 обозначают «не». 看 — это «смотреть». 河马 — это «бегемот». А 害羞 — это «стесняться». "
            "Поэтому верный перевод: «Не смотри на бегемота, он стесняется.» "
            "Остальные варианты придают бегемоту качества, которых нет в исходной фразе."
        ),
        "wrong_reactions": [
            "Пугаюсь я, стажёр. Когда смотрю на твой перевод.",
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
            },
            {
                "word": "没有",
                "pinyin": "méiyǒu",
                "meaning": "нет; не иметь",
            },
            {
                "word": "企",
                "pinyin": "qǐ",
                "meaning": "вставать на цыпочки; ожидать",
            },
            {
                "word": "鹅",
                "pinyin": "é",
                "meaning": "гусь",
            },
        ],
        "answers": [
            "Здесь нет гусей.",
            "Здесь нет пингвинов.",
            "Здесь нет птиц.",
        ],
        "correct_index": 1,
        "explanation": (
            "企鹅 означает «пингвин». Буквальный разбор по отдельным "
            "иероглифам не даёт нормального русского названия животного."
        ),
        "wrong_reactions": [
            "Пингвин и гусь выглядят по-разному. Разве бывают такие громадные гуси?!",
            "",
            "Птицы тут есть. В другом вольере. Не разочаровывай туристов.",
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
            },
            {
                "word": "豚",
                "pinyin": "tún",
                "meaning": "поросёнок; свинья",
            },
            {
                "word": "非常",
                "pinyin": "fēicháng",
                "meaning": "очень; чрезвычайно",
            },
            {
                "word": "好看",
                "pinyin": "hǎokàn",
                "meaning": "красивый; приятно выглядеть",
            },
        ],
        "answers": [
            "Дельфин очень красивый.",
            "Косатка очень хорошо выглядит.",
            "Акула производит впечатление.",
        ],
        "correct_index": 0,
        "explanation": (
            "海豚 — это «дельфин». "
            "Поэтому правильный перевод: «Дельфин очень красивый.» "
            "虎鲸 hǔjīng — это «касатка». 鲨鱼 shāyú это «акула»."
        ),
        "wrong_reactions": [
            "",
            "Тебе стоит протереть очки, стажёр.",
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
            },
            {
                "word": "猫",
                "pinyin": "māo",
                "meaning": "кошка",
            },
            {
                "word": "很",
                "pinyin": "hěn",
                "meaning": "очень",
            },
            {
                "word": "懒",
                "pinyin": "lǎn",
                "meaning": "ленивый",
            },
        ],
        "answers": [
            "Медведь очень ленивый.",
            "Панда очень ленивая.",
            "Кошка очень ленивая.",
        ],
        "correct_index": 1,
        "explanation": (
            "熊猫 — это «панда». "
            "Поэтому правильный перевод: «Панда очень ленивая.» "
            "熊 xióng — это «медведь». 猫 māo — это «кошка»."
        ),
        "wrong_reactions": [
            "Это конкретный представитель семейства медвежьих, стажёр. Панда.",
            "",
            "Она большевата для кошки, хаха.",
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
            },
            {
                "word": "鸡",
                "pinyin": "jī",
                "meaning": "курица",
            },
            {
                "word": "跑了",
                "pinyin": "pǎo le",
                "meaning": "убежала; сбежала",
            },
        ],
        "answers": [
            "Индейка улетела!",
            "Индейка исчезла!",
            "Индейка убежала!",
        ],
        "correct_index": 2,
        "explanation": (
            "火鸡 — это «индейка», буквальный перевод — «огненная курица». "
            "跑 — это «бегать». "
            "Поэтому правильный перевод: «Индейка убежала!»"
        ),
        "wrong_reactions": [
            "Её не видели летящей.",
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
            },
            {
                "word": "象",
                "pinyin": "xiàng",
                "meaning": "слон",
            },
            {
                "word": "怎么",
                "pinyin": "zěnme",
                "meaning": "почему; как",
            },
            {
                "word": "那么",
                "pinyin": "nàme",
                "meaning": "настолько; такой",
            },
            {
                "word": "胖",
                "pinyin": "pàng",
                "meaning": "толстый; полный",
            },
        ],

        "answers": [
            "Почему морской слон такой толстый?",
            "Почему морж такой толстый?",
            "Отчего этот слон из моря настолько упитан?",
        ],
        "correct_index": 1,
        "explanation": (
            "海象 — это «морж». Буквальное «морской слон» "
            "не является нормальным русским названием."
        ),
        "wrong_reactions": [
            "Это морж. Слон в море сейчас тоже удивился.",
            "",
            "Морж просил передать, что он просто крупный.",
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
            },
            {
                "word": "的",
                "pinyin": "de",
                "meaning": "притяжательная частица",
            },
            {
                "word": "冰",
                "pinyin": "bīng",
                "meaning": "лёд",
            },
            {
                "word": "箱",
                "pinyin": "xiāng",
                "meaning": "ящик; коробка",
            },
            {
                "word": "呢",
                "pinyin": "ne",
                "meaning": "а где?; что насчёт...?",
            },
        ],

        "answers": [
            "Где новая кофемашина?",
            "Где новая микроволновка?",
            "Где новый холодильник?",
        ],
        "correct_index": 2,
        "explanation": (
            "冰箱 — это «холодильник». Дословный перевод — «ледяной ящик» "
            "Поэтому правильный перевод: «Где новый холодильник?»"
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
        "context": "Мальчик смотрит на вещь на кухне.",
        "words": [
            {
                "word": "微",
                "pinyin": "wēi",
                "meaning": "маленький; микро-",
            },
            {
                "word": "波",
                "pinyin": "bō",
                "meaning": "волна",
            },
            {
                "word": "炉",
                "pinyin": "lú",
                "meaning": "печь; плита",
            },
            {
                "word": "怎么",
                "pinyin": "zěnme",
                "meaning": "почему; как",
            },
            {
                "word": "这么",
                "pinyin": "zhème",
                "meaning": "так; настолько",
            },
            {
                "word": "热",
                "pinyin": "rè",
                "meaning": "горячий; жарко",
            },
        ],
        "answers": [
            "Почему печь такая горячая?",
            "Почему микроволновка настолько маленькая?",
            "Почему микроволновка так нагрелась?",
        ],
        "correct_index": 2,
        "explanation": (
            "微波炉 — это «микроволновка», 热 — это «горячий». "
            "Поэтому правильный перевод: «Почему микроволновка так нагрелась?»"
        ),
        "wrong_reactions": [
            "Печь допустима. Но звучит так, будто вы пишете инструкцию из прошлого века.",
            "Размер микроволновки не при чём. Не втягивайте его в перевод.",
            ""
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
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
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "указывает на текущее состояние -> в данный момент",
            },
            {
                "word": "睡觉",
                "pinyin": "shuìjiào",
                "meaning": "спать",
            },
            {
                "word": "别",
                "pinyin": "bié",
                "meaning": "не",
            },
            {
                "word": "开",
                "pinyin": "kāi",
                "meaning": "открывать; включать",
            },
            {
                "word": "吸",
                "pinyin": "xī",
                "meaning": "всасывать; втягивать",
            },
            {
                "word": "尘",
                "pinyin": "chén",
                "meaning": "пыль",
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
            },
        ],
        "answers": [
            "Ребёнок спит, не открывай окно!",
            "Ребёнок спит, не включай пылесос!",
            "Девочка спит, не шуми!",
        ],
        "correct_index": 1,
        "explanation": (
            "孩子 — это «ребёнок», 开— это «включать», 吸尘器 — это «пылесос». "
            "Поэтому правильный перевод: «Ребёнок спит, не включай пылесос!»"
        ),
        "wrong_reactions": [
            "Тут речь не об окне, стажёр.",
            "",
            "Мы не знаем, что это за ребёнок. Чутко спят не только девочки.",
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
            },
            {
                "word": "衣",
                "pinyin": "yī",
                "meaning": "одежда",
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат",
            },
            {
                "word": "太……了",
                "pinyin": "tài... le",
                "meaning": "слишком; чересчур",
            },
            {
                "word": "吵",
                "pinyin": "chǎo",
                "meaning": "шумный; громкий",
            },
        ],
        "answers": [
            "Стиральная машина слишком шумная!",
            "Пылесос слишком громкий!",
            "Соседи шумят!",
        ],
        "correct_index": 0,
        "explanation": (
            "洗衣机 — это «стиральная машина», 吵 — это «шумный». "
            "Поэтому правильный перевод: «Стиральная машина слишком громкая!»"
        ),
        "wrong_reactions": [
            "",
            "Я думал, с пылесосом мы уже разобрались.",
            "Откуда взялись соседи?",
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
        "context": "Господин Ли обмахивается договором и говорит это стажёру.",
        "words": [
            {
                "word": "空",
                "pinyin": "kōng",
                "meaning": "воздух; пустой",
            },
            {
                "word": "调",
                "pinyin": "tiáo",
                "meaning": "регулировать; настраивать",
            },
            {
                "word": "有问题",
                "pinyin": "yǒu wèntí",
                "meaning": "есть проблема; что-то не так",
            },
            {
                "word": "吧",
                "pinyin": "ba",
                "meaning": "частица предположения или уточнения",
            },
        ],
        "answers": [
            "Компьютер, наверное, сломался?",
            "Фен, наверное, сломался?",
            "Кондиционер, наверное, сломался?",
        ],
        "correct_index": 2,
        "explanation": (
            "空调 — это «кондиционер», 有问题 — это «есть проблема; что-то не так», в данном контексте можно перевести как «сломался». "
            "Поэтому правильный перевод: «Кондиционер, наверное, сломался?»"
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
        "context": "Девушка из другого отдела ищет бытовой прибор и спрашивает стажёра.",
        "words": [
            {
                "word": "吹",
                "pinyin": "chuī",
                "meaning": "дуть",
            },
            {
                "word": "风",
                "pinyin": "fēng",
                "meaning": "ветер",
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат",
            },
            {
                "word": "在",
                "pinyin": "zài",
                "meaning": "находиться; быть",
            },
            {
                "word": "哪儿",
                "pinyin": "nǎr",
                "meaning": "где; куда",
            },
        ],
        "answers": [
            "Где мыло?",
            "Где фен?",
            "Где расчёска?",
        ],
        "correct_index": 1,
        "explanation": (
            "吹风机 — это «фен». "
            "Поэтому правильный перевод: «Где фен?»"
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
            },
            {
                "word": "可以",
                "pinyin": "kěyǐ",
                "meaning": "можно; мочь",
            },
            {
                "word": "用",
                "pinyin": "yòng",
                "meaning": "использовать",
            },
            {
                "word": "打",
                "pinyin": "dǎ",
                "meaning": "бить; ударять",
            },
            {
                "word": "印",
                "pinyin": "yìn",
                "meaning": "печатать; отпечаток",
            },
            {
                "word": "机",
                "pinyin": "jī",
                "meaning": "машина; аппарат",
            },
        ],
        "answers": [
            "Ей разрешается воспользоваться принтером.",
            "Они могут воспользоваться принтером.",
            "Ты можешь воспользоваться принтером.",
        ],
        "correct_index": 2,
        "explanation": (
            "你 — это «ты». "
            "В этой ситуации лучше всего сказать: "
            "«Ты можешь воспользоваться принтером.»"
        ),
        "wrong_reactions": [
            "Внимательнее посмотри на первый иероглиф, стажёр.",
            "Ты видишь в офисе кого-то кроме нас?",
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
                "meaning": "мой",
            },
            {
                "word": "充",
                "pinyin": "chōng",
                "meaning": "наполнять; заряжать",
            },
            {
                "word": "电",
                "pinyin": "diàn",
                "meaning": "электричество",
            },
            {
                "word": "器",
                "pinyin": "qì",
                "meaning": "прибор; устройство",
            },
            {
                "word": "丢了",
                "pinyin": "diū le",
                "meaning": "потерялся; пропал",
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
        ),
        "wrong_reactions": [
            "",
            "У нас в офисе и так холодно. Она явно ищет не это.",
            "Если бы она потеряла телефон, она бы плакала куда больше.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "哪里哪里。",
        "pinyin": "Nǎli nǎli.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": "Девушка из соседнего отдела отвечает господину Ли в ответ на похвалу.",
        "words": [
            {
                "word": "哪里",
                "pinyin": "nǎli",
                "meaning": "где",
            },
        ],
        "answers": [
            "Где-где?",
            "Что?",
            "Вы мне льстите.",
        ],
        "correct_index": 2,
        "explanation": (
            "哪里哪里 — это «не преувеличивайте». Так говорят в ответ на похвалу. "
            "В этой ситуации лучше всего подходит: "
            "«Вы мне льстите.»"
        ),
        "wrong_reactions": [
            "Она не глухая, стажёр.",
            "Хмм... она выглядит скорее тайно довольной, чем недоумённой.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
            "",
        ],
    },
    {
        "chinese": "麻烦你了。",
        "pinyin": "Máfan nǐ le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": "Господин Ли добавил этого после того, как попросил стажёра полить цветок.",
        "words": [
            {
                "word": "麻烦",
                "pinyin": "máfan",
                "meaning": "хлопоты, беспокойство; беспокоить",
            },
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты",
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, которая здесь смягчает и завершает реплику",
            },
        ],
        "answers": [
            "Спасибо за помощь.",
            "Я тебя побеспокоил.",
            "Я тебе помешал.",
        ],
        "correct_index": 0,
        "explanation": (
            "麻烦你了 — это «будьте добры; спасибо за помощь». Используется, когда мы благодарим "
            "человека за помощь, которую он окажет или уже оказал. "
            "Кроме того, «работу» создали человеку мы. "
            "В этой ситуации лучше всего подходит: "
            "«Спасибо за помощь.»"
        ),
        "wrong_reactions": [
            "",
            "Я не извинюсь из-за того, что ты полил этот хилый цветок.",
            "Это мой офис, стажёр. Мешаешь здесь ты.",
        ],
        "wrong_images": [
            "",
            "images/mr_li_neutral.png",
            "images/mr_li_neutral.png",
        ],
    },
    {
        "chinese": "辛苦了。",
        "pinyin": "Xīnkǔ le.",
        "level": "beginner",
        "category": "politeness",
        "pack": "politeness",
        "context": "Господин Ли добавил этого после того, как стажёр закончил со сложным переводом.",
        "words": [
            {
                "word": "辛苦",
                "pinyin": "xīnkǔ",
                "meaning": " тяжело трудиться; тяжёлый (о труде)",
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, которая здесь смягчает и завершает реплику",
            },
        ],
        "answers": [
            "Ты горький.",
            "Ты много работал и устал.",
            "Спасибо за работу.",
        ],
        "correct_index": 2,
        "explanation": (
            "辛苦了 — это «спасибо за работу». Используется, когда мы благодарим человека за "
            "проделанную работу. Особенно, если он хорошо потрудился. "
            " В этой ситуации лучше всего подходит: "
            "«Спасибо за работу.»"
        ),
        "wrong_reactions": [
            "Ты думаешь, я хочу сварить из тебя суп, стажёр?!",
            "Очевидно. Твои мешки под глазами уже об этом говорят.",
            "",
        ],
        "wrong_images": [
            "images/mr_li_horrified.png",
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
        "context": "Девушка ответила это, когда стажёр поблагодарил её за молочный чай.",
        "words": [
            {
                "word": "客气",
                "pinyin": "kèqi",
                "meaning": "вежливый, учтивый; церемониться",
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица, которая здесь смягчает и завершает реплику",
            },
        ],
        "prompt": "Что здесь выражает 客气了?",
        "answers": [
            "Говорящая просит стажёра не церемониться.",
            "Говорящая считает стажёра слишком холодным и формальным.",
            "Говорящая благодарит стажёра за его вежливость.",
        ],
        "correct_index": 0,
        "explanation": (
            "客气 означает «быть вежливым, церемониться». "
            "В ответ на благодарность 客气了 показывает, что собеседник "
            "слишком церемонится. По-русски здесь естественно сказать: "
            "«Ну что вы, не стоит» или «Не нужно церемоний»."
        ),
        "wrong_reactions": [
            "",
            (
                "Холодность здесь никто не измерял. "
                "Стажёр просто слишком старательно благодарит."
            ),
            (
                "Она не благодарит его за благодарность. "
                "Этот разговор и без того достаточно вежливый."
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
            },
            {
                "word": "走",
                "pinyin": "zǒu",
                "meaning": "идти; уходить",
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
            "Знакомые встречаются в обычной бытовой обстановке. "
            "Один из них спрашивает: 你吃饭了吗？"
        ),
        "words": [
            {
                "word": "你",
                "pinyin": "nǐ",
                "meaning": "ты; вы",
            },
            {
                "word": "吃饭",
                "pinyin": "chīfàn",
                "meaning": "есть; принимать пищу",
            },
            {
                "word": "了",
                "pinyin": "le",
                "meaning": "частица изменения или завершённости",
            },
            {
                "word": "吗",
                "pinyin": "ma",
                "meaning": "вопросительная частица",
            },
        ],
        "prompt": "Зачем здесь спрашивают 你吃饭了吗？",
        "answers": [
            "Говорящий обязательно приглашает собеседника пообедать.",
            "Говорящий может проявлять внимание или просто поддерживать разговор.",
            "Говорящий проверяет, соблюдает ли собеседник режим питания.",
        ],
        "correct_index": 1,
        "explanation": (
            "你吃饭了吗？ буквально означает «Ты поел?». "
            "В бытовом общении этот вопрос может быть не только запросом "
            "о приёме пищи, но и привычным способом проявить внимание "
            "или начать разговор. Точный смысл зависит от ситуации."
        ),
        "wrong_reactions": [
            (
                "Вопрос о еде ещё не является приглашением в ресторан. "
                "Не планируйте банкет без подтверждения."
            ),
            "",
            (
                "Мы переводчики, а не отдел контроля питания сотрудников."
            ),
        ],
        "wrong_images": [
            "images/mr_li_neutral.png",
            "",
            "images/mr_li_horrified.png",
        ],
    },
]

PACK_NAMES = {
    "literally_not": "Буквально нельзя",
    "release_burning": "Релиз горит",
    "pack": "zoo",
}

PACKS = {
    "literally_not": {
        "title": "Буквально нельзя",
        "description": (
            "Простые китайские слова и выражения, "
            "которые стажёр разобрал слишком буквально."
        ),
        "icon": "🈶",
        "price": 0,
    },
    "zoo": {
        "title": "Зоопарк переводчика",
        "description": (
            "Животные превращаются в речных лошадей, "
            "мешочных мышей и огненных куриц."
        ),
        "icon": "🐼",
        "price": 0,
    },
    "appliances": {
        "title": "Магазин техники",
        "description": (
            "Холодильники превращаются в ледяные ящики, "
            "а принтеры — в машины для избиения печати."
        ),
        "icon": "🔌",
        "price": 0,
    },
    "politeness": {
        "title": "Китайская вежливость",
        "description": (
            "Комплименты отрицают, труд замечают, "
            "а вопрос о еде иногда вообще не про еду."
        ),
        "icon": "🫖",
        "price": 0,
    },
    "release_burning": {
        "title": "Релиз горит",
        "description": (
            "Интерфейсы, уведомления и другие задачи "
            "для тех, кого Господин Ли почти допускает к релизу."
        ),
        "icon": "🔥",
        "price": 8,
    },
}

DEFAULT_STATE = {
    "selected_pack": None,
    "question_index": 0,
    "answered": False,
    "selected_index": None,
    "score": 0,
    "patience": 100,
    "coins": 3,
    "words_opened": False,
    "game_finished": False,
    "unlocked_packs": [
        "literally_not",
        "zoo",
        "appliances",
        "politeness",
    ],
    "best_scores": {
        "literally_not": 0,
        "zoo": 0,
        "appliances": 0,
        "politeness": 0,
        "release_burning": 0,
    },
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


def reset_answer_state():
    st.session_state.answered = False
    st.session_state.selected_index = None

def start_pack(pack_id):
    st.session_state.selected_pack = pack_id
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.game_finished = False


def return_to_pack_menu():
    st.session_state.selected_pack = None
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.game_finished = False  

def restart_game():
    st.session_state.question_index = 0
    st.session_state.answered = False
    st.session_state.selected_index = None
    st.session_state.score = 0
    st.session_state.patience = 100
    st.session_state.words_opened = False
    st.session_state.game_finished = False

if st.session_state.selected_pack is None:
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
        </div>
        """,
        unsafe_allow_html=True,
    )

    pack_items = list(PACKS.items())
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

            is_unlocked = (
                pack_id in st.session_state.unlocked_packs
            )
            pack_price = pack_data.get("price", 0)

            if is_unlocked:
                pack_status = "✅ Открыто"
            else:
                pack_status = f"🔒 Нужно 🪙 {pack_price}"

            with column:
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
                    ):
                        start_pack(pack_id)
                        st.rerun()

                elif st.session_state.coins >= pack_price:
                    if st.button(
                        f"Открыть за 🪙 {pack_price}",
                        key=f"unlock_{pack_id}",
                        width="stretch",
                    ):
                        st.session_state.coins -= pack_price
                        st.session_state.unlocked_packs.append(
                            pack_id
                        )
                        st.rerun()

                else:
                    st.button(
                        f"Нужно 🪙 {pack_price}",
                        key=f"locked_{pack_id}",
                        width="stretch",
                        disabled=True,
                    )
    st.stop()

    # pack_columns = st.columns(4)

    # for column, (pack_id, pack_data) in zip(
    #     pack_columns,
    #     PACKS.items(),
    # ):
    #     question_count = sum(
    #         question["pack"] == pack_id
    #         for question in QUESTIONS
    #     )

    #     best_score = st.session_state.best_scores.get(pack_id, 0)

    #     is_unlocked = pack_id in st.session_state.unlocked_packs
    #     pack_price = pack_data.get("price", 0)

    #     if is_unlocked:
    #         pack_status = "✅ Открыто"
    #     else:
    #         pack_status = f"🔒 Нужно 🪙 {pack_price}"

    #     with column:
    #         st.markdown(
    #             f"""
    #             <div class="pack-card">
    #                 <div class="pack-icon">
    #                     {pack_data["icon"]}
    #                 </div>
    #                 <h3>{pack_data["title"]}</h3>
    #                 <p>{pack_data["description"]}</p>
    #                 <div class="pack-meta">
    #                     <span>{question_count} заданий</span>
    #                         <span class="best-score">
    #                             🏆 Рекорд: {best_score}/{question_count}
    #                         </span>
    #                     <span class="pack-status">{pack_status}</span>
    #                 </div>
    #             </div>
    #             """,
    #             unsafe_allow_html=True,
    #         )

    #         if is_unlocked:
    #             if st.button(
    #                 "Начать",
    #                 key=f"start_{pack_id}",
    #                 width="stretch",
    #             ):
    #                 start_pack(pack_id)
    #                 st.rerun()

    #         elif st.session_state.coins >= pack_price:
    #             if st.button(
    #                 f"Открыть за 🪙 {pack_price}",
    #                 key=f"unlock_{pack_id}",
    #                 width="stretch",
    #             ):
    #                 st.session_state.coins -= pack_price
    #                 st.session_state.unlocked_packs.append(pack_id)
    #                 st.rerun()

    #         else:
    #             st.button(
    #                 f"Нужно 🪙 {pack_price}",
    #                 key=f"locked_{pack_id}",
    #                 width="stretch",
    #                 disabled=True,
    #             )

    # st.stop()

selected_pack = st.session_state.selected_pack

pack_questions = [
    question
    for question in QUESTIONS
    if question["pack"] == selected_pack
]

question = pack_questions[st.session_state.question_index]
total_questions = len(pack_questions)
pack_data = PACKS[selected_pack]

pack_title_col, pack_menu_col = st.columns(
    [4, 1],
    vertical_alignment="center",
)

with pack_title_col:
    st.markdown(
        f"### {pack_data['title']}"
    )

with pack_menu_col:
    if st.button(
        "← К темам",
        width="stretch",
    ):
        return_to_pack_menu()
        st.rerun()

mr_li_avatar = image_to_base64("images/mr_li_neutral.png")
trainee_avatar = image_to_base64("images/trainee.png")

title_image_col, title_text_col, trainee_col = st.columns(
    [1, 4, 1],
    vertical_alignment="center",
)

with title_image_col:
    st.markdown(
        f"""
        <div class="hero-avatar hero-avatar-left">
            <img
                src="data:image/png;base64,{mr_li_avatar}"
                alt="Господин Ли"
            >
        </div>
        """,
        unsafe_allow_html=True,
    )

with title_text_col:
    st.markdown(
        """
        <div class="hero-text">
            <h1 class="hero-title">Господин Ли хочет на пенсию</h1>
            <p class="hero-subtitle">
                Все переводы плохи. Но один всё-таки меньше угрожает релизу.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with trainee_col:
    st.markdown(
        f"""
        <div class="hero-avatar hero-avatar-right">
            <img
                src="data:image/png;base64,{trainee_avatar}"
                alt="Стажёр"
            >
        </div>
        """,
        unsafe_allow_html=True,
    )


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

if not st.session_state.words_opened:
    if st.session_state.coins >= 1:
        if st.button(
            "🪙 Посмотреть слова — 1 монета",
            width="stretch",
            disabled=st.session_state.answered,
            key=f"words_{st.session_state.question_index}",
        ):
            st.session_state.coins -= 1
            st.session_state.words_opened = True
            st.rerun()
    else:
        st.button(
            "🪙 Недостаточно монет",
            width="stretch",
            disabled=True,
            key=f"no_coins_{st.session_state.question_index}",
        )

if st.session_state.words_opened:
    with st.expander(
        "🔍 Подсказка открыта",
        expanded=True,
    ):
        for item in question["words"]:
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

letters = ["A", "B", "C"]

for index, answer_text in enumerate(question["answers"]):
    if st.button(
        f"{letters[index]}. {answer_text}",
        width="stretch",
        disabled=st.session_state.answered,
        key=f"question_{st.session_state.question_index}_answer_{index}",
    ):
        st.session_state.selected_index = index
        st.session_state.answered = True

        if index == question["correct_index"]:
            st.session_state.score += 1

            if st.session_state.words_opened:
                st.session_state.coins += 1
            else:
                st.session_state.coins += 2
        else:
            st.session_state.patience = max(
                0,
                st.session_state.patience - 20,
            )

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

    st.markdown(
        f"""
        <div class="sentence-pinyin">
            {question["pinyin"]}
        </div>
        """,
        unsafe_allow_html=True,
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
        ):
            st.session_state.question_index += 1
            st.session_state.answered = False
            st.session_state.selected_index = None
            st.session_state.words_opened = False
            st.rerun()

    else:
        if not st.session_state.game_finished:
            if st.button(
                "Завершить смену",
                width="stretch",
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