from __future__ import annotations

WINNING_COMBINATIONS = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


def create_board() -> list[str]:
    return [" "] * 9


def format_board(board: list[str]) -> str:
    rows = [
        f" {board[i]} | {board[i + 1]} | {board[i + 2]} "
        for i in range(0, 9, 3)
    ]
    return "\n---+---+---\n".join(rows)


def check_winner(board: list[str]) -> str | None:
    for a, b, c in WINNING_COMBINATIONS:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a]
    return None


def is_draw(board: list[str]) -> bool:
    return " " not in board and check_winner(board) is None


def parse_move(raw_input: str, board: list[str]) -> int:
    text = raw_input.strip()
    if not text.isdigit():
        raise ValueError("Please enter a number from 1 to 9.")
    position = int(text)
    if position < 1 or position > 9:
        raise ValueError("Position must be between 1 and 9.")
    index = position - 1
    if board[index] != " ":
        raise ValueError("That square is already taken. Choose another.")
    return index


def play_round() -> None:
    board = create_board()
    current_player = "X"

    print("\nPositions are numbered 1-9 (top-left to bottom-right):")
    print(format_board([str(i) for i in range(1, 10)]))

    while True:
        print(f"\n{format_board(board)}\n")
        try:
            move = parse_move(input(f"Player {current_player}, choose a square (1-9): "), board)
        except ValueError as exc:
            print(exc)
            continue

        board[move] = current_player
        winner = check_winner(board)
        if winner is not None:
            print(f"\n{format_board(board)}\n")
            print(f"Player {winner} wins!")
            return

        if is_draw(board):
            print(f"\n{format_board(board)}\n")
            print("It's a draw!")
            return

        current_player = "O" if current_player == "X" else "X"


def main() -> None:
    print("Welcome to Tic Tac Toe!")
    while True:
        play_round()
        again = input("\nPlay again? (y/n): ").strip().lower()
        if again not in ("y", "yes"):
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()
