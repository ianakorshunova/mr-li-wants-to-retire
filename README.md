# Mr. Li Wants to Retire

A humorous Streamlit mini-game for learners of Chinese.

The player works as a translation trainee and chooses the most natural Russian translation for Chinese words and phrases. Wrong answers reduce Mr. Li's patience, while correct answers earn coins and unlock new question packs.

## Features

- Multiple themed question packs
- Chinese words and phrases with pinyin
- Translation explanations
- Individual character reactions
- Patience and coin system
- Unlockable content
- Best-score tracking during the session

## Built with

- Python
- Streamlit
- Custom CSS

## Run locally

1. Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/mr-li-wants-to-retire.git
```

2. Open the project folder:

```bash
cd mr-li-wants-to-retire
```

3. Install the dependencies:

```bash
python3 -m pip install -r requirements.txt
```

4. Run the application:

```bash
python3 -m streamlit run game.py
```

## Project structure

```text
mr-li-wants-to-retire/
├── game.py
├── style.css
├── requirements.txt
├── README.md
└── images/
    ├── mr_li_neutral.png
    ├── mr_li_approved.png
    ├── mr_li_angry.png
    ├── mr_li_horrified.png
    └── trainee.png
```

## How the game works

The player selects a themed question pack and completes translation tasks.

Each task contains:

- A Chinese word or phrase
- Pinyin
- Several Russian translation options
- An explanation of the correct meaning
- A reaction from Mr. Li

Correct answers earn coins. Wrong answers reduce Mr. Li's patience.

Coins can be used to unlock additional question packs.

## Question packs

The game currently includes several themed packs:

- Literally Not
- Translator's Zoo
- Electronics Store
- Chinese Politeness
- The Release Is on Fire

## About the project

This project was created as a small educational game demonstrating:

- Python data structures
- Streamlit session state
- Interactive application logic
- Custom interface styling
- Basic game mechanics
- Chinese-language learning content

The project combines language learning with humorous character reactions and lightweight progression mechanics.

## Language

The game interface and translation exercises are currently available in Russian.

## Author

Created by Iana Korshunova.