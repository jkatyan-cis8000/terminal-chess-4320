#!/usr/bin/env python3
"""
Terminal Chess Game
A fully functional chess game playable from the Linux terminal.
Supports castling, en passant, pawn promotion, check, and checkmate.
"""

import re
from enum import Enum
from typing import Optional, List, Tuple, Dict, Set
from copy import deepcopy
import os

class Color(Enum):
    WHITE = "white"
    BLACK = "black"

class PieceType(Enum):
    PAWN = 'p'
    KNIGHT = 'n'
    BISHOP = 'b'
    ROOK = 'r'
    QUEEN = 'q'
    KING = 'k'

class Piece:
    def __init__(self, piece_type: PieceType, color: Color):
        self.piece_type = piece_type
        self.color = color
        self.has_moved = False

    def __repr__(self):
        symbol = self.piece_type.value.upper() if self.color == Color.WHITE else self.piece_type.value.lower()
        return symbol

class ChessBoard:
    def __init__(self):
        self.board: List[List[Optional[Piece]]] = [[None for _ in range(8)] for _ in range(8)]
        self.turn = Color.WHITE
        self.en_passant_target: Optional[Tuple[int, int]] = None
        self.move_history: List[str] = []
        self.game_over = False
        self.winner: Optional[Color] = None
        self.setup_board()

    def setup_board(self):
        """Set up the initial board position."""
        for col in range(8):
            self.board[1][col] = Piece(PieceType.PAWN, Color.BLACK)
            self.board[6][col] = Piece(PieceType.PAWN, Color.WHITE)

        back_row = [
            PieceType.ROOK, PieceType.KNIGHT, PieceType.BISHOP, PieceType.QUEEN,
            PieceType.KING, PieceType.BISHOP, PieceType.KNIGHT, PieceType.ROOK
        ]
        for col, piece_type in enumerate(back_row):
            self.board[0][col] = Piece(piece_type, Color.BLACK)
            self.board[7][col] = Piece(piece_type, Color.WHITE)

    def is_valid_position(self, row: int, col: int) -> bool:
        return 0 <= row < 8 and 0 <= col < 8

    def get_piece(self, row: int, col: int) -> Optional[Piece]:
        if self.is_valid_position(row, col):
            return self.board[row][col]
        return None

    def set_piece(self, row: int, col: int, piece: Optional[Piece]):
        if self.is_valid_position(row, col):
            self.board[row][col] = piece

    def find_king(self, color: Color) -> Optional[Tuple[int, int]]:
        for row in range(8):
            for col in range(8):
                piece = self.board[row][col]
                if piece and piece.piece_type == PieceType.KING and piece.color == color:
                    return (row, col)
        return None

    def is_square_attacked(self, row: int, col: int, by_color: Color) -> bool:
        """Check if a square is attacked by any piece of the given color."""
        # Check pawn attacks
        pawn_direction = 1 if by_color == Color.WHITE else -1
        for dc in [-1, 1]:
            pr, pc = row + pawn_direction, col + dc
            if self.is_valid_position(pr, pc):
                piece = self.board[pr][pc]
                if piece and piece.color == by_color and piece.piece_type == PieceType.PAWN:
                    return True

        # Check knight attacks
        knight_moves = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        for dr, dc in knight_moves:
            pr, pc = row + dr, col + dc
            if self.is_valid_position(pr, pc):
                piece = self.board[pr][pc]
                if piece and piece.color == by_color and piece.piece_type == PieceType.KNIGHT:
                    return True

        # Check king attacks (for adjacent kings)
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                pr, pc = row + dr, col + dc
                if self.is_valid_position(pr, pc):
                    piece = self.board[pr][pc]
                    if piece and piece.color == by_color and piece.piece_type == PieceType.KING:
                        return True

        # Check rook/queen attacks (straight lines)
        for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            pr, pc = row + dr, col + dc
            while self.is_valid_position(pr, pc):
                piece = self.board[pr][pc]
                if piece:
                    if piece.color == by_color and piece.piece_type in [PieceType.ROOK, PieceType.QUEEN]:
                        return True
                    break
                pr += dr
                pc += dc

        # Check bishop/queen attacks (diagonals)
        for dr, dc in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
            pr, pc = row + dr, col + dc
            while self.is_valid_position(pr, pc):
                piece = self.board[pr][pc]
                if piece:
                    if piece.color == by_color and piece.piece_type in [PieceType.BISHOP, PieceType.QUEEN]:
                        return True
                    break
                pr += dr
                pc += dc

        return False

    def is_in_check(self, color: Color) -> bool:
        king_pos = self.find_king(color)
        if not king_pos:
            return False
        opponent_color = Color.BLACK if color == Color.WHITE else Color.WHITE
        return self.is_square_attacked(king_pos[0], king_pos[1], opponent_color)

    def is_move_valid(self, start_row: int, start_col: int, end_row: int, end_col: int, 
                      check_check: bool = True) -> bool:
        """Check if a move is valid according to chess rules."""
        piece = self.board[start_row][start_col]
        if not piece:
            return False

        # Cannot capture own piece
        target = self.board[end_row][end_col]
        if target and target.color == piece.color:
            return False

        # Get basic move validity
        if not self.is_basic_move_valid(start_row, start_col, end_row, end_col):
            return False

        # Simulate the move to check for self-check
        if check_check:
            original_end = self.board[end_row][end_col]
            original_start = self.board[start_row][start_col]
            
            # Handle en passant capture simulation
            captured_en_passant = None
            if (piece.piece_type == PieceType.PAWN and 
                end_col != start_col and target is None and 
                self.en_passant_target == (end_row, end_col)):
                captured_en_passant = self.board[start_row][end_col]
                self.board[start_row][end_col] = None

            self.board[end_row][end_col] = original_start
            self.board[start_row][start_col] = None
            
            in_check = self.is_in_check(piece.color)
            
            # Restore board state
            self.board[start_row][start_col] = original_start
            self.board[end_row][end_col] = original_end
            if captured_en_passant:
                self.board[start_row][end_col] = captured_en_passant

            if in_check:
                return False

        return True

    def is_basic_move_valid(self, start_row: int, start_col: int, end_row: int, end_col: int) -> bool:
        """Check if the move follows the piece's movement pattern (ignoring check)."""
        piece = self.board[start_row][start_col]
        if not piece:
            return False

        dr = end_row - start_row
        dc = end_col - start_col

        if piece.piece_type == PieceType.PAWN:
            direction = 1 if piece.color == Color.BLACK else -1
            start_rank = 1 if piece.color == Color.BLACK else 6

            # Forward move (no capture)
            if end_col == start_col and self.board[end_row][end_col] is None:
                if dr == direction:
                    return True
                if start_row == start_rank and dr == 2 * direction:
                    # Two-square move - check square in between
                    if self.board[start_row + direction][start_col] is None:
                        return True
                return False

            # Capture move
            if abs(dr) == 1 and abs(dc) == 1:
                # Regular capture
                if self.board[end_row][end_col] and self.board[end_row][end_col].color != piece.color:
                    return True
                # En passant capture
                if self.en_passant_target == (end_row, end_col):
                    return True
            return False

        elif piece.piece_type == PieceType.KNIGHT:
            return (abs(dr), abs(dc)) in [(1, 2), (2, 1)]

        elif piece.piece_type == PieceType.BISHOP:
            if abs(dr) != abs(dc) or dr == 0:
                return False
            return self.is_path_clear(start_row, start_col, end_row, end_col)

        elif piece.piece_type == PieceType.ROOK:
            if dr != 0 and dc != 0:
                return False
            return self.is_path_clear(start_row, start_col, end_row, end_col)

        elif piece.piece_type == PieceType.QUEEN:
            if dr != 0 and dc != 0 and abs(dr) != abs(dc):
                return False
            return self.is_path_clear(start_row, start_col, end_row, end_col)

        elif piece.piece_type == PieceType.KING:
            if abs(dr) <= 1 and abs(dc) <= 1:
                return True
            # Castling
            if not piece.has_moved and not self.is_in_check(piece.color):
                if end_row == start_row and abs(dc) == 2:
                    if dc == 2:  # Kingside
                        if (self.board[start_row][5] is None and 
                            self.board[start_row][6] is None):
                            rook = self.board[start_row][7]
                            if rook and rook.piece_type == PieceType.ROOK and not rook.has_moved:
                                return True
                    elif dc == -2:  # Queenside
                        if (self.board[start_row][1] is None and 
                            self.board[start_row][2] is None and 
                            self.board[start_row][3] is None):
                            rook = self.board[start_row][0]
                            if rook and rook.piece_type == PieceType.ROOK and not rook.has_moved:
                                return True
            return False

        return False

    def is_path_clear(self, start_row: int, start_col: int, end_row: int, end_col: int) -> bool:
        """Check if the path between start and end is clear (for sliding pieces)."""
        dr = 1 if end_row > start_row else (-1 if end_row < start_row else 0)
        dc = 1 if end_col > start_col else (-1 if end_col < start_col else 0)
        
        pr, pc = start_row + dr, start_col + dc
        while (pr, pc) != (end_row, end_col):
            if self.board[pr][pc] is not None:
                return False
            pr += dr
            pc += dc
        return True

    def make_move(self, start_row: int, start_col: int, end_row: int, end_col: int, 
                  promotion_piece: Optional[PieceType] = None) -> bool:
        """Execute a move on the board."""
        piece = self.board[start_row][start_col]
        if not piece:
            return False

        # Handle castling
        if piece.piece_type == PieceType.KING and abs(end_col - start_col) == 2:
            if end_col > start_col:  # Kingside castling
                rook = self.board[start_row][7]
                self.board[start_row][5] = rook
                self.board[start_row][7] = None
                rook.has_moved = True
            else:  # Queenside castling
                rook = self.board[start_row][0]
                self.board[start_row][3] = rook
                self.board[start_row][0] = None
                rook.has_moved = True

        # Handle en passant capture
        if (piece.piece_type == PieceType.PAWN and 
            end_col != start_col and self.board[end_row][end_col] is None):
            captured_pawn = self.board[start_row][end_col]
            self.board[start_row][end_col] = None
            self.move_history.append(f"{piece.piece_type.value.upper()}x{chr(97+end_col)}{8-end_row}")
        else:
            self.move_history.append(self.notation_from_move(start_row, start_col, end_row, end_col, piece))

        # Move the piece
        self.board[end_row][end_col] = piece
        self.board[start_row][start_col] = None
        piece.has_moved = True

        # Handle pawn promotion
        if promotion_piece:
            self.board[end_row][end_col] = Piece(promotion_piece, piece.color)

        # Set en passant target
        if piece.piece_type == PieceType.PAWN and abs(end_row - start_row) == 2:
            self.en_passant_target = (start_row + (end_row - start_row) // 2, start_col)
        else:
            self.en_passant_target = None

        # Switch turn
        self.turn = Color.BLACK if self.turn == Color.WHITE else Color.WHITE

        # Check for checkmate or stalemate
        if self.is_checkmate():
            self.game_over = True
            self.winner = Color.BLACK if self.turn == Color.WHITE else Color.WHITE
        elif self.is_stalemate():
            self.game_over = True
            self.winner = None

        return True

    def is_checkmate(self) -> bool:
        """Check if the current player is in checkmate (no legal moves while in check)."""
        if not self.is_in_check(self.turn):
            return False
        
        # Check if any legal move exists for the current player
        for start_row in range(8):
            for start_col in range(8):
                piece = self.board[start_row][start_col]
                if piece and piece.color == self.turn:
                    for end_row in range(8):
                        for end_col in range(8):
                            if self.is_move_valid(start_row, start_col, end_row, end_col):
                                return False
        return True

    def is_stalemate(self) -> bool:
        """Check if the current player is in stalemate."""
        if self.is_in_check(self.turn):
            return False
        
        # Check if any legal move exists
        for start_row in range(8):
            for start_col in range(8):
                piece = self.board[start_row][start_col]
                if piece and piece.color == self.turn:
                    for end_row in range(8):
                        for end_col in range(8):
                            if self.is_move_valid(start_row, start_col, end_row, end_col):
                                return False
        return True

    def notation_from_move(self, start_row: int, start_col: int, end_row: int, end_col: int, 
                           piece: Piece) -> str:
        """Convert a move to standard chess notation."""
        piece_letter = '' if piece.piece_type == PieceType.PAWN else piece.piece_type.value.upper()
        
        capture = 'x' if self.board[end_row][end_col] else ''
        
        # For pawns capturing, include the source file
        if piece.piece_type == PieceType.PAWN and capture:
            piece_letter = chr(97 + start_col)
        
        dest_square = f"{chr(97 + end_col)}{8 - end_row}"
        
        return f"{piece_letter}{capture}{dest_square}"


class ChessGame:
    def __init__(self):
        self.board = ChessBoard()
        self.selected_square: Optional[Tuple[int, int]] = None

    def clear_screen(self):
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_board(self, highlight_squares: Optional[List[Tuple[int, int]]] = None):
        """Print the current board state."""
        self.clear_screen()
        print("=" * 40)
        print("  TERMINAL CHESS")
        print("=" * 40)
        
        # Print column headers
        print("    a b c d e f g h")
        print("  +-----------------+")
        
        for row in range(8):
            # Print row number
            print(f"{8 - row} |", end=" ")
            
            for col in range(8):
                piece = self.board.board[row][col]
                
                # Check if this square should be highlighted
                is_highlighted = highlight_squares and (row, col) in highlight_squares
                
                if is_highlighted:
                    # Highlight selected or valid move squares
                    if piece:
                        print(f"\033[1;33m{piece}\033[0m", end=" ")
                    else:
                        print("\033[1;33m·\033[0m", end=" ")
                elif piece:
                    # Print piece with appropriate color
                    if piece.color == Color.WHITE:
                        print(f"\033[1;37m{piece}\033[0m", end=" ")
                    else:
                        print(f"\033[0;30m{piece}\033[0m", end=" ")
                else:
                    print("·", end=" ")
            
            print(f" | {8 - row}")
        
        print("  +-----------------+")
        print("    a b c d e f g h")
        
        # Print game status
        print()
        if self.board.game_over:
            if self.board.winner:
                print(f"  \033[1;32mGAME OVER - {self.board.winner.value.upper()} WINS!\033[0m")
            else:
                print("  \033[1;33mGAME OVER - STALEMATE\033[0m")
        elif self.board.is_in_check(self.board.turn):
            print(f"  \033[1;31m{self.board.turn.value.upper()} is in CHECK!\033[0m")
        else:
            print(f"  {self.board.turn.value.upper()}'s turn to move")
        
        # Print move history
        print()
        print("  Move History:")
        for i, move in enumerate(self.board.move_history, 1):
            if i % 2 == 1:
                print(f"  {i//2 + 1}. {move:8}", end="")
            else:
                print(move)
        print()

    def parse_move(self, move_str: str) -> Tuple[Optional[Tuple[int, int]], Optional[Tuple[int, int]]]:
        """Parse a move in standard chess notation (e.g., 'e2e4' or 'Ke8')."""
        move_str = move_str.strip().lower()
        
        # Handle various formats: e2e4, e2 e4, ke8, Kxe7, etc.
        # First try to parse as coordinate notation (e2e4)
        if len(move_str) >= 4:
            # Check for coordinate notation
            match = re.match(r'^([a-h])([1-8])([a-h])([1-8])([qrbn])?$', move_str)
            if match:
                start_col = ord(match.group(1)) - ord('a')
                start_row = 8 - int(match.group(2))
                end_col = ord(match.group(3)) - ord('a')
                end_row = 8 - int(match.group(4))
                promotion = match.group(5)
                
                if promotion:
                    promotion_map = {'q': PieceType.QUEEN, 'r': PieceType.ROOK, 
                                   'b': PieceType.BISHOP, 'n': PieceType.KNIGHT}
                    return ((start_row, start_col), (end_row, end_col), promotion_map[promotion])
                
                return ((start_row, start_col), (end_row, end_col), None)
        
        # Try algebraic notation parsing
        return self.parse_algebraic(move_str)

    def parse_algebraic(self, move_str: str) -> Tuple[Optional[Tuple[int, int]], Optional[Tuple[int, int]]]:
        """Parse algebraic chess notation."""
        move_str = move_str.strip().lower()
        
        # Remove check (+) and checkmate (#) indicators
        move_str = move_str.rstrip('+#')
        
        # Handle castling
        if move_str == 'o-o' or move_str == '0-0':
            row = 7 if self.board.turn == Color.WHITE else 0
            return ((row, 4), (row, 6), None)  # Kingside
        if move_str == 'o-o-o' or move_str == '0-0-0':
            row = 7 if self.board.turn == Color.WHITE else 0
            return ((row, 4), (row, 2), None)  # Queenside
        
        # Regular piece moves
        promotion = None
        if '=' in move_str:
            # Pawn promotion: e.g., e8=q
            parts = move_str.split('=')
            move_str = parts[0]
            promotion_map = {'q': PieceType.QUEEN, 'r': PieceType.ROOK, 
                           'b': PieceType.BISHOP, 'n': PieceType.KNIGHT}
            promotion = promotion_map.get(parts[1][0])
        
        # Determine piece type
        piece_type = PieceType.PAWN
        if move_str[0] in 'nbrqk':
            piece_map = {'n': PieceType.KNIGHT, 'b': PieceType.BISHOP, 
                        'r': PieceType.ROOK, 'q': PieceType.QUEEN, 'k': PieceType.KING}
            piece_type = piece_map[move_str[0]]
            move_str = move_str[1:]
        
        # Check for capture
        is_capture = 'x' in move_str
        move_str = move_str.replace('x', '')
        
        if len(move_str) < 2:
            return None, None
        
        # Extract destination
        end_col = ord(move_str[-2]) - ord('a')
        end_row = 8 - int(move_str[-1])
        
        # Extract disambiguator (optional file and/or rank)
        disambig_file = None
        disambig_rank = None
        if len(move_str) > 2:
            if move_str[0] in 'abcdefgh':
                disambig_file = ord(move_str[0]) - ord('a')
            elif move_str[0] in '12345678':
                disambig_rank = 8 - int(move_str[0])
            if len(move_str) > 3 and move_str[1] in 'abcdefgh':
                disambig_file = ord(move_str[1]) - ord('a')
        
        # Find the piece and calculate the move
        start_row, start_col = self.find_piece(piece_type, end_row, end_col, disambig_file, disambig_rank)
        
        if start_row is None:
            return None, None
        
        return ((start_row, start_col), (end_row, end_col), promotion)

    def find_piece(self, piece_type: PieceType, end_row: int, end_col: int, 
                   disambig_file: Optional[int], disambig_rank: Optional[int]) -> Tuple[int, int]:
        """Find the piece that can make the move."""
        # For pawns, we need special handling
        if piece_type == PieceType.PAWN:
            direction = -1 if self.board.turn == Color.WHITE else 1
            start_rank = 6 if self.board.turn == Color.WHITE else 1
            
            # Check for single square move
            if self.board.is_valid_position(end_row - direction, end_col):
                piece = self.board.board[end_row - direction][end_col]
                if piece and piece.piece_type == PieceType.PAWN and piece.color == self.board.turn:
                    if disambig_file is None or disambig_file == end_col:
                        if disambig_rank is None or disambig_rank == end_row - direction:
                            return (end_row - direction, end_col)
            
            # Check for two square move
            if end_row == 3 or end_row == 4:
                check_row = end_row - 2 * direction
                if self.board.is_valid_position(check_row, end_col):
                    piece = self.board.board[check_row][end_col]
                    if piece and piece.piece_type == PieceType.PAWN and piece.color == self.board.turn:
                        if (piece.has_moved == False and 
                            (disambig_file is None or disambig_file == end_col) and
                            (disambig_rank is None or disambig_rank == check_row)):
                            return (check_row, end_col)
            return None, None
        
        # For other pieces
        for row in range(8):
            for col in range(8):
                piece = self.board.board[row][col]
                if (piece and piece.piece_type == piece_type and 
                    piece.color == self.board.turn):
                    if disambig_file is not None and disambig_file != col:
                        continue
                    if disambig_rank is not None and disambig_rank != row:
                        continue
                    if self.board.is_move_valid(row, col, end_row, end_col):
                        return (row, col)
        return None, None

    def get_valid_moves_for_square(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Get all valid moves for a piece at the given position."""
        moves = []
        for end_row in range(8):
            for end_col in range(8):
                if self.board.is_move_valid(row, col, end_row, end_col):
                    moves.append((end_row, end_col))
        return moves

    def play(self):
        """Main game loop."""
        print("\n" + "=" * 40)
        print("  WELCOME TO TERMINAL CHESS!")
        print("=" * 40)
        print("\nInstructions:")
        print("  - Enter moves in format: e2e4 or e2 e4 (coordinate notation)")
        print("  - Or use algebraic notation: Nf3, O-O, e8=Q, etc.")
        print("  - Type 'quit' or 'q' to exit")
        print("  - Type 'hint' to see valid moves for selected piece")
        print()
        
        input("Press Enter to start...")
        
        while not self.board.game_over:
            self.print_board()
            
            # Get player input
            if self.selected_square:
                print(f"Selected: {chr(97 + self.selected_square[1])}{8 - self.selected_square[0]}")
                valid_moves = self.get_valid_moves_for_square(*self.selected_square)
                if valid_moves:
                    moves_str = ", ".join([f"{chr(97 + c)}{8 - r}" for r, c in valid_moves])
                    print(f"Valid moves: {moves_str}")
            
            move_input = input(f"\n{self.board.turn.value.capitalize()}'s move: ").strip()
            
            if move_input.lower() in ['quit', 'q', 'exit', 'x']:
                print("\nGame terminated.")
                return
            
            if move_input.lower() == 'hint':
                if self.selected_square:
                    valid_moves = self.get_valid_moves_for_square(*self.selected_square)
                    print(f"\nValid moves for {chr(97 + self.selected_square[1])}{8 - self.selected_square[0]}: {valid_moves}")
                    input("Press Enter to continue...")
                else:
                    print("Select a piece first by entering its position (e.g., 'e2').")
                    input("Press Enter to continue...")
                continue
            
            # Try to select a piece first
            if len(move_input) == 2 and move_input[0] in 'abcdefgh' and move_input[1] in '12345678':
                col = ord(move_input[0]) - ord('a')
                row = 8 - int(move_input[1])
                piece = self.board.board[row][col]
                if piece and piece.color == self.board.turn:
                    self.selected_square = (row, col)
                    continue
                else:
                    print("No piece at that position or it's not your turn!")
                    input("Press Enter to continue...")
                    continue
            
            # Try to parse as a move
            parsed = self.parse_move(move_input)
            if parsed[0] and parsed[1]:
                start_row, start_col = parsed[0]
                end_row, end_col = parsed[1]
                promotion = parsed[2]
                
                # Check if it's a valid move
                if self.board.is_move_valid(start_row, start_col, end_row, end_col):
                    if promotion:
                        # Ask for promotion type if not specified
                        if promotion is None:
                            promo_input = input("Promote to (Q/R/B/N): ").strip().lower()
                            promo_map = {'q': PieceType.QUEEN, 'r': PieceType.ROOK, 
                                        'b': PieceType.BISHOP, 'n': PieceType.KNIGHT}
                            promotion = promo_map.get(promo_input[0], PieceType.QUEEN)
                    
                    if self.board.make_move(start_row, start_col, end_row, end_col, promotion):
                        self.selected_square = None
                    else:
                        print("Invalid move!")
                        input("Press Enter to continue...")
                else:
                    print("Invalid move!")
                    input("Press Enter to continue...")
            else:
                print("Invalid move format!")
                input("Press Enter to continue...")
        
        # Game over screen
        self.print_board()
        print("\nThanks for playing!")


def main():
    game = ChessGame()
    game.play()


if __name__ == "__main__":
    main()
