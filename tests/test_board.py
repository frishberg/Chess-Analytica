import unittest
import shutil
from unittest.mock import patch
import chess
import chess.engine
from chess_analytica import Board
from chess_analytica.board import calculate_time_length, extract_winner, evaluate_position

#a chess.com style PGN of a short game (scholar's mate), so these tests don't need the internet
PGN = """[Event "Live Chess"]
[Site "Chess.com"]
[Date "2021.05.01"]
[White "aronfrishb"]
[Black "opponent"]
[Result "1-0"]
[ECO "C20"]
[ECOUrl "https://www.chess.com/openings/Kings-Pawn-Opening-Wayward-Queen-Attack"]
[UTCDate "2021.05.01"]
[WhiteElo "700"]
[BlackElo "650"]
[TimeControl "600"]
[Termination "aronfrishb won by checkmate"]
[StartTime "8:34:58"]
[EndDate "2021.05.01"]
[EndTime "8:36:15"]
[Link "https://www.chess.com/game/live/12345"]

1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0
"""

#the same game, the way lichess writes PGNs
LICHESS_PGN = """[Event "rated blitz game"]
[Site "https://lichess.org/game/abcd1234"]
[Date "2021.05.01"]
[White "aron"]
[Black "opponent"]
[Result "1-0"]
[UTCDate "2021.05.01"]
[UTCTime "08:34:58"]
[WhiteElo "1500"]
[BlackElo "1480"]
[Variant "Standard"]
[TimeControl "300+0"]
[ECO "C20"]
[Opening "King's Pawn Game: Wayward Queen Attack"]
[Termination "Normal"]

1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0
"""

#how chess.com writes a daily game that's still being played (copied from a real one)
DAILY_PGN = """[Event "Let's Play!"]
[Site "Chess.com"]
[Date "2026.12.08"]
[Round "1"]
[White "alayn"]
[Black "erik"]
[Result "*"]
[CurrentPosition "rnbqkb1r/ppp1pppp/3p1n2/8/3P4/5N2/PPP1PPPP/RNBQKB1R w KQkq -"]
[Timezone "UTC"]
[ECO "A46"]
[ECOUrl "https://www.chess.com/openings/Indian-Game-Tartakower-Defense"]
[UTCDate "2026.12.08"]
[UTCTime "02:10:52"]
[WhiteElo "1453"]
[BlackElo "1492"]
[TimeControl "1/259200"]
[StartTime "02:10:52"]
[Link "https://www.chess.com/game/daily/1083501730"]

1. d4 {[%clk 72:00:00]} 1... d6 {[%clk 71:59:58]} 2. Nf3 {[%clk 52:31:26]} 2... Nf6 {[%clk 70:58:06]} *
"""

class FakeEngine :
    """
    Pretends to be stockfish, so evaluate() and evaluate_game() can be tested without stockfish installed.  It always gives back the same score
    """
    def __init__(self, score) :
        self.score = score
        self.closed = False

    def analyse(self, board, limit) :
        return {"score": chess.engine.PovScore(self.score, chess.WHITE), "pv": [chess.Move.from_uci("e7e5")]}

    def quit(self) :
        self.closed = True


class BoardTesting(unittest.TestCase):

    def setUp(self):
        self.board = Board(PGN)

    def test_game_info(self) :
        self.assertEqual(self.board.date, "2021.05.01")
        self.assertEqual(self.board.white_player, "aronfrishb")
        self.assertEqual(self.board.black_player, "opponent")
        self.assertEqual(self.board.white_elo, 700)
        self.assertEqual(self.board.black_elo, 650)
        self.assertEqual(self.board.time_control, "600")
        self.assertEqual(self.board.link, "https://www.chess.com/game/live/12345")
        self.assertEqual(self.board.time_length, 77) #8:34:58 to 8:36:15
        self.assertEqual(self.board.winner, "aronfrishb")
        self.assertEqual(self.board.eco, "C20")
        self.assertEqual(self.board.opening, "Kings Pawn Opening Wayward Queen Attack")

    def test_repr(self) :
        self.assertEqual(repr(self.board), "Board(aronfrishb vs opponent, 2021.05.01)")

    def test_pgn_missing_info(self) :
        board = Board("1. e4 e5 2. Nf3 *") #a PGN with no headers at all shouldn't crash, the info is just None
        self.assertEqual(board.white_player, None)
        self.assertEqual(board.white_elo, None)
        self.assertEqual(board.time_length, None)
        self.assertEqual(board.winner, None)
        self.assertEqual(board.opening, None)

    def test_move_and_get_fen(self) :
        self.board.move() #e2e4
        self.assertEqual(self.board.get_fen(), "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR")
        self.assertEqual(len(self.board.moves_left), 6)

    def test_move_with_no_moves_left(self) :
        while (self.board.has_move()) :
            self.board.move()
        self.assertRaises(Exception, self.board.move)
        self.assertEqual(self.board.get_next_move(), None)

    def test_reset(self) :
        self.board.move()
        self.board.move()
        self.board.reset()
        self.assertEqual(len(self.board.moves_left), 7)
        self.assertEqual(self.board.get_fen(), "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR")

    def test_reset_keeps_time_class(self) :
        board = Board(PGN, "rapid")
        board.reset()
        self.assertEqual(board.time_class, "rapid")

    def test_contains_fen(self) :
        self.assertTrue(self.board.contains_fen("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR")) #after e2e4
        self.assertFalse(self.board.contains_fen("rnbqkbnr/pppppppp/8/8/P7/8/1PPPPPPP/RNBQKBNR")) #after a2a4, which never happens in this game

    def test_old_names_still_work(self) :
        #code written for older versions uses get_FEN(), contains_FEN() and PGN, so those should still work
        self.board.move()
        self.assertEqual(self.board.get_FEN(), self.board.get_fen())
        self.assertTrue(self.board.contains_FEN("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR"))
        self.assertEqual(self.board.PGN, PGN)

    def test_lichess_pgn(self) :
        #lichess PGNs put the link in Site, the opening name in Opening, and don't have the winner's name in Termination
        board = Board(LICHESS_PGN, "blitz")
        self.assertEqual(board.link, "https://lichess.org/game/abcd1234")
        self.assertEqual(board.opening, "King's Pawn Game: Wayward Queen Attack")
        self.assertEqual(board.winner, "aron")
        self.assertEqual(board.time_length, None) #lichess PGNs don't say when the game ended
        self.assertEqual(board.time_class, "blitz")

    def test_bad_pgn(self) :
        self.assertRaises(ValueError, Board, "") #an empty PGN should give a clear error instead of crashing somewhere else

    def test_chess_com_daily_game_in_progress(self) :
        #the way chess.com writes a daily game that's still going: no Termination, no EndTime, and the result is *
        board = Board(DAILY_PGN, "daily")
        self.assertEqual(board.winner, None)
        self.assertEqual(board.termination, None)
        self.assertEqual(board.time_length, None)
        self.assertEqual(board.time_control, "1/259200")
        self.assertEqual(board.opening, "Indian Game Tartakower Defense")
        self.assertEqual(len(board.moves_left), 4)

    def test_game_from_a_custom_position(self) :
        #lichess "from position" games start from a FEN instead of the normal starting position
        board = Board('[SetUp "1"]\n[FEN "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"]\n\n1. e4 *')
        self.assertEqual(board.get_fen(), "4k3/8/8/8/8/8/4P3/4K3")
        board.move()
        self.assertEqual(board.get_fen(), "4k3/8/8/8/4P3/8/8/4K3")
        board.reset()
        self.assertEqual(board.get_fen(), "4k3/8/8/8/8/8/4P3/4K3") #reset goes back to the custom position, not the normal one

    def test_unknown_elo(self) :
        board = Board('[WhiteElo "?"]\n[BlackElo "1500"]\n\n1. e4 *')
        self.assertEqual(board.white_elo, None)
        self.assertEqual(board.black_elo, 1500)

    def test_contains_fen_with_whole_fen(self) :
        self.assertTrue(self.board.contains_fen("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1")) #the whole FEN, the way chess.com gives it
        self.assertTrue(self.board.contains_fen("  rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR  ")) #extra spaces
        self.assertFalse(self.board.contains_fen(""))

    def test_contains_fen_starting_position(self) :
        self.assertTrue(self.board.contains_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR")) #the position before any moves
        self.assertEqual(self.board.get_next_move().uci(), "e2e4") #the board is left at the starting position, so the next move is the first move

    def test_weird_pgns(self) :
        self.assertEqual(len(Board("1. e4 e5 2. Ke3 Nc6 *").moves_left), 2) #an illegal move, so the game stops there
        self.assertEqual(len(Board("1. e4 e5 1-0\n\n1. d4 d5 0-1").moves_left), 2) #two games, so the first one is used
        self.assertEqual([move.uci() for move in Board("1. e4 {good move} e5! (1... c5 2. Nf3) 2. Nf3?! *").moves_left], ["e2e4", "e7e5", "g1f3"]) #comments and side lines are skipped
        self.assertEqual(Board('\ufeff[White "a"]\r\n[Result "1-0"]\r\n\r\n1. e4 1-0').winner, "a") #windows line endings and a BOM
        self.assertEqual(Board('[White "Дмитрий"]\n[Black "张伟"]\n[Result "0-1"]\n\n1. e4 0-1').winner, "张伟") #names that aren't in english
        board = Board('[Result "*"]\n\n*') #no moves at all
        self.assertEqual(board.get_next_move(), None)
        self.assertTrue(board.contains_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR"))

    def test_final_state(self) :
        temp_board = chess.Board()
        for move in ["e2e4", "e7e5", "d1h5", "b8c6", "f1c4", "g8f6", "h5f7"] :
            temp_board.push_uci(move)
        self.assertEqual(self.board.final_state, str(temp_board))


class HelperFunctionTesting(unittest.TestCase):

    def test_calculate_time_length(self) :
        self.assertEqual(calculate_time_length("8:34:58", "8:36:15"), 77)
        self.assertEqual(calculate_time_length("23:59:00", "0:02:00"), 180) #game went past midnight
        self.assertEqual(calculate_time_length("8:00:00", "9:00:00", "2024.12.20", "2024.12.23"), 3*86400 + 3600) #a daily game that lasted 3 days and an hour
        self.assertEqual(calculate_time_length("23:00:00", "1:00:00", "2024.12.31", "2025.01.01"), 7200) #over new year's

    def test_extract_winner(self) :
        self.assertEqual(extract_winner("1-0", "aronfrish", "hikaru"), "aronfrish")
        self.assertEqual(extract_winner("0-1", "aronfrish", "hikaru"), "hikaru")
        self.assertEqual(extract_winner("1/2-1/2", "aronfrish", "hikaru"), "draw")
        self.assertEqual(extract_winner("*", "aronfrish", "hikaru"), None) #the game isn't over yet


class EvaluateTesting(unittest.TestCase):

    def setUp(self):
        self.board = Board(PGN)

    def test_white_is_better(self) :
        evaluation = evaluate_position(FakeEngine(chess.engine.Cp(150)), chess.Board(), 15)
        self.assertEqual(evaluation, {"score": "+1.50", "pawns": 1.5, "favors": "white", "best_move": "e7e5"})

    def test_black_is_better(self) :
        evaluation = evaluate_position(FakeEngine(chess.engine.Cp(-80)), chess.Board(), 15)
        self.assertEqual(evaluation["score"], "-0.80")
        self.assertEqual(evaluation["pawns"], -0.8)
        self.assertEqual(evaluation["favors"], "black")

    def test_equal(self) :
        evaluation = evaluate_position(FakeEngine(chess.engine.Cp(20)), chess.Board(), 15)
        self.assertEqual(evaluation["score"], "+0.20")
        self.assertEqual(evaluation["favors"], "equal") #less than half a pawn

    def test_mate(self) :
        evaluation = evaluate_position(FakeEngine(chess.engine.Mate(-3)), chess.Board(), 15)
        self.assertEqual(evaluation["score"], "#-3") #black has mate in 3
        self.assertEqual(evaluation["pawns"], -100)
        self.assertEqual(evaluation["favors"], "black")

    def test_checkmate_already_on_board(self) :
        while (self.board.has_move()) :
            self.board.move()
        evaluation = evaluate_position(None, self.board.board, 15) #no engine needed, the game is already over
        self.assertEqual(evaluation, {"score": "1-0", "pawns": 100, "favors": "white", "best_move": None})

    def test_evaluate(self) :
        engine = FakeEngine(chess.engine.Cp(150))
        with patch("chess_analytica.board.find_engine", return_value="stockfish"), patch("chess.engine.SimpleEngine.popen_uci", return_value=engine) :
            evaluation = self.board.evaluate()
        self.assertEqual(evaluation["favors"], "white")
        self.assertTrue(engine.closed) #stockfish should always be shut down afterwards

    def test_evaluate_game(self) :
        engine = FakeEngine(chess.engine.Cp(30))
        self.board.move() #moving the actual board, to make sure evaluate_game() doesn't touch it
        with patch("chess_analytica.board.find_engine", return_value="stockfish"), patch("chess.engine.SimpleEngine.popen_uci", return_value=engine) :
            evaluations = self.board.evaluate_game()
        self.assertEqual(len(evaluations), 7) #one for every move in the game
        self.assertEqual(evaluations[0]["move"], "e2e4")
        self.assertEqual(evaluations[-1]["score"], "1-0") #the last move was checkmate
        self.assertEqual(len(self.board.moves_left), 6) #the actual board wasn't moved
        self.assertTrue(engine.closed)

    def test_analyze_and_analysis_call_evaluate(self) :
        engine = FakeEngine(chess.engine.Cp(150))
        with patch("chess_analytica.board.find_engine", return_value="stockfish"), patch("chess.engine.SimpleEngine.popen_uci", return_value=engine) :
            self.assertEqual(self.board.analyze(), self.board.evaluate())
            self.assertEqual(self.board.analysis(), self.board.evaluate())
            self.assertEqual(self.board.analyze_game(), self.board.evaluate_game())

    def test_finished_game_doesnt_need_stockfish(self) :
        while (self.board.has_move()) :
            self.board.move()
        with patch("chess_analytica.board.find_engine", side_effect=Exception("stockfish shouldn't be needed")) :
            self.assertEqual(self.board.evaluate()["score"], "1-0")

    def test_stalemate(self) :
        board = Board('[SetUp "1"]\n[FEN "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"]\n\n*') #black to move, but has no moves and isn't in check
        self.assertEqual(board.evaluate()["score"], "1/2-1/2")
        self.assertEqual(board.evaluate()["favors"], "equal")

    def test_white_mates(self) :
        evaluation = evaluate_position(FakeEngine(chess.engine.Mate(2)), chess.Board(), 15)
        self.assertEqual(evaluation["score"], "#2")
        self.assertEqual(evaluation["favors"], "white")
        self.assertEqual(evaluation["pawns"], 100)

    def test_engine_path_is_not_stockfish(self) :
        self.assertRaises(FileNotFoundError, self.board.evaluate, 15, "docs") #a folder
        self.assertRaises(FileNotFoundError, self.board.evaluate, 15, "README.rst") #a file that isn't a program

    def test_no_stockfish(self) :
        self.assertRaises(FileNotFoundError, self.board.evaluate, 15, "not/a/real/stockfish.exe")

@unittest.skipIf(shutil.which("stockfish") == None, "stockfish isn't installed, so these tests can't run")
class RealStockfishTesting(unittest.TestCase):
    """
    Tests that use the real stockfish engine, with positions where the right answer is known.  These only run if stockfish is installed
    """

    def test_start_is_equal(self) :
        evaluation = Board("1. e4 *").evaluate()
        self.assertEqual(evaluation["favors"], "equal")
        self.assertTrue(evaluation["best_move"] != None)

    def test_up_a_queen(self) :
        board = Board('[SetUp "1"]\n[FEN "rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"]\n\n*') #black is missing their queen
        evaluation = board.evaluate()
        self.assertEqual(evaluation["favors"], "white")
        self.assertTrue(evaluation["pawns"] > 5)

    def test_black_mate_in_one(self) :
        board = Board("1. f3 e5 2. g4 Qh4# 0-1") #fool's mate
        board.move()
        board.move()
        board.move()
        self.assertEqual(board.evaluate(), {"score": "#-1", "pawns": -100, "favors": "black", "best_move": "d8h4"})

    def test_white_mate_in_one(self) :
        board = Board(PGN) #scholar's mate
        for i in range(6) :
            board.move()
        self.assertEqual(board.analyze()["score"], "#1")
        self.assertEqual(board.analysis()["best_move"], "h5f7")

    def test_evaluate_game(self) :
        evaluations = Board(PGN).evaluate_game(depth=10)
        self.assertEqual(len(evaluations), 7)
        self.assertEqual(evaluations[-2]["score"], "#1") #white can mate next move
        self.assertEqual(evaluations[-1]["score"], "1-0") #white mated

if __name__ == '__main__':
    unittest.main()
