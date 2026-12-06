import sys

MORSE_CODE_DICT = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "0": "-----",
    "1": ".----",
    "2": "..---",
    "3": "...--",
    "4": "....-",
    "5": ".....",
    "6": "-....",
    "7": "--...",
    "8": "---..",
    "9": "----.",
    ".": ".-.-.-",
    ",": "--..--",
    "?": "..--..",
    "'": ".----.",
    "!": "-.-.--",
    "/": "-..-.",
    "(": "-.--.",
    ")": "-.--.-",
    "&": ".-...",
    ":": "---...",
    ";": "-.-.-.",
    "=": "-...-",
    "+": ".-.-.",
    "-": "-....-",
    "_": "..--.-",
    '"': ".-..-.",
    "$": "...-..-",
    "@": ".--.-.",
}


def text_to_morse(text: str) -> str:
    words = text.upper().split()
    morse_words = []

    for word in words:
        morse_chars = [MORSE_CODE_DICT.get(char, "?") for char in word]
        morse_words.append(" ".join(morse_chars))

    return " / ".join(morse_words)


def main() -> None:
    if len(sys.argv) > 1:
        print(text_to_morse(" ".join(sys.argv[1:])))
        return

    print("Morse Code Converter (type 'quit' or 'exit' to stop)")
    while True:
        try:
            user_input = input("\nEnter text to convert: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_input.strip().lower() in {"quit", "exit"}:
            print("Goodbye!")
            break

        print(f"Morse Code: {text_to_morse(user_input)}")


if __name__ == "__main__":
    main()
