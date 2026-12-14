**Board**
============

Summary
---------------

The Board file of Chess-Analytica contains the Board class, which 
is used by the ChessDotComProfile and LichessProfile classes to represent a board/chess game.  This class is built off of 
the chess library, which allowed for the easy implementation of the board and game logic.

All of the methods in ChessDotComProfile and LichessProfile that involve the board are built off of this class and return objects of the Board class, so 
methods in the Board class will be needed to interpret results from them.

This board class can also be used on its own, without the ChessDotComProfile class, to represent a board and game (any PGN works, whether it's from chess.com, lichess, or somewhere else).

To import the Board class alone, you can use the following code:

.. code-block:: python

   from chess_analytica import Board

Attributes
-------------
Below I've provided all useful attributes of the Board class along with a use case for each.  For more information on each attribute, please refer to the docstrings in the code.

**Note:** There are some attributes that I don't include in this list, such as the pgn attribute (which is the unformatted PGN scraped directly from chess.com or lichess), as they are not meant to be used by the user, and are only meant to be used by the other more important attributes and methods.

* date
* white_player
* black_player
* white_elo
* black_elo
* time_control
* time_class
* termination
* start_time
* end_time
* link
* time_length
* eco
* opening
* board
* moves_left
* final_state
* winner

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   game = profile.games[0]
   
   print(game.date) #2023.05.11
   
   print(game.white_player) #aronfrish
   
   print(game.black_player) #8ak34
   
   print(game.white_elo) #590
   
   print(game.black_elo) #746
   
   print(game.time_control) #600

   print(game.time_class) #rapid
   
   print(game.termination) #8ak34 won by resignation
   
   print(game.start_time) #8:34:58
   
   print(game.end_time) #8:36:15
   
   print(game.link) #https://www.chess.com/game/live/77569257661
   
   print(game.time_length) #77

   print(game.eco) #C42

   print(game.opening) #Petrovs Defense Classical Variation
   
   print(game.board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # P P P P P P P P
   # R N B Q K B N R
   
   print(game.moves_left) #['e2e4', 'e7e5', 'g1f3', 'g8f6', 'f3e5', 'd8e7', 'e5g4', 'f6e4', 'd2d3', 'e4c3', 'e1d2', 'c3d1']
   
   print(game.final_state)
   # r n b . k b . r
   # p p p p q p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . N .
   # . . . P . . . .
   # P P P K . P P P
   # R N B n . B . R

   print(game.winner) #8ak34
   #Note: this returns "draw" in the case of a draw, and None if the game isn't finished yet

Methods
----------------
Below I've provided all useful methods of the Board class, along with a brief description and example usage of each.  For more information on each method, please refer to the docstrings in the code.

Note: There are some methods that I don't include in this list, such as the calculate_time_length method (which is used to calculate the length of chess games), as they are not meant to be used by the user, and are only meant to be used by the other more important methods.

__init__
--------------------
Parameters: pgn (str), time_class (str)

Constructor for the Board class.  Takes in the PGN of the game (in the format provided by the Chess.com API) and sets the attributes of the board object, 
including the board object, date, white player, black elo, time control, etc... (all of which can be retrieved)

**Note:** the time_class is the type of game (ex. "rapid" or "bullet").  The chess.com and lichess APIs give this separately from the PGN, so the profile classes pass it in automatically.  If you make a Board yourself, it can be left out.  PGNs from lichess (or anywhere else) work too, and any info that the PGN doesn't have (ex. a link to the game) is set to None.  If the PGN doesn't have a chess game in it at all, a ValueError is raised.

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly
   
   print(board.date) #2023.05.11

__str__
-------------
Parameters: None

Returns the string representation of the board, which is a visual representation of the board in its current state

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly
   
   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # P P P P P P P P
   # R N B Q K B N R

move
----------
Parameters: None

Simulates a move on the board.  This will pop the first element in moves_left, and push it to the board.  If there are no moves left, an exception will be raised.

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly
   
   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # P P P P P P P P
   # R N B Q K B N R

   board.move() #Note: in this example the next move is e2e4

   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . P . . .
   # . . . . . . . .
   # P P P P . P P P
   # R N B Q K B N R

get_fen
------------
Parameters: None

Returns the FEN (Forsyth–Edwards Notation) of the board, in its current state

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   board.move() #Note: in this example the next move is e2e4
   
   print(board.get_fen()) #rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR

has_move
------------
Parameters: None

Returns whether there are moves left in the game

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   print(board.has_move()) #True

   board.move() #Note: in this example the next move is e2e4.  We also assume that the opponent resigns after the first move for this example

   print(board.has_move()) #False

reset
---------
Parameters: None

Resets the board to the beginning of the game.  This will reset the board to a new state, and reset moves_left to be full of all of the moves of the game again.

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   board.move() #Note: in this example the next move is e2e4

   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . P . . .
   # . . . . . . . .
   # P P P P . P P P
   # R N B Q K B N R

   board.reset()

   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . . .
   # P P P P P P P P
   # R N B Q K B N R

contains_fen
----------------
Parameters: fen (str)

Simulates the board through all moves, checking after each move is made to see if the current FEN of the board matches the given FEN.  If it does, the method returns True.  Otherwise, it returns False.  This method is used to check if the state of the game ever matches a given FEN.

**Note:** the FEN can be the whole FEN (ex. copied from chess.com) or just the part that shows where the pieces are, and the starting position is checked too.  Also, this method actually moves the board.  If the FEN is found, the board is left at that position (so get_next_move() gives the move that was played next).  If it isn't found, the board is left at the end of the game.  To go back to the start, use reset().

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   board.move()

   print(board)
   # r n b q k b n r
   # p p p p p p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . P . . .
   # . . . . . . . .
   # P P P P . P P P
   # R N B Q K B N R

   print(board.contains_fen("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR")) #True Note: this is the FEN after e2e4

   print(board.contains_fen("rnbqkbnr/pppppppp/8/8/P7/8/1PPPPPPP/RNBQKBNR")) #False Note: this is the FEN after a2a4 at the start, which does not occur in this game

get_next_move
-----------------
Parameters: None

Returns the next move in the game, or None if there are no moves left

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   print(board.get_next_move()) #e2e4

__repr__
-----------------
Parameters: None

Returns a short description of the game (ex. "Board(aronfrish vs 8ak34, 2023.05.11)"), which is what shows up when you print a list of games

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)

   print(profile.games[:2]) #[Board(aronfrish vs 8ak34, 2023.05.11), Board(Mickici vs aronfrish, 2023.05.11)]

evaluate
-----------------
Parameters: depth (int), engine_path (str), download (bool)

Uses stockfish to evaluate the board in its current state, and returns who the position favors (white or black) and by how much.  Since it uses the current state of the board, you can call move() a few times first to evaluate the position at any point in the game.

The score is shown the same way chess.com shows it, from white's point of view.  A positive score means white is better, and a negative score means black is better (ex. "+1.50" means white is up about a pawn and a half, and "-0.80" means black is up almost a pawn).  If there's a forced checkmate, the score shows how many moves away it is (ex. "#3" means white has mate in 3, and "#-3" means black has mate in 3).  If the game is already over, the score is the result of the game (ex. "1-0").

Along with the score, it also returns pawns (the score as a number, which is useful for making graphs), favors ("white", "black" or "equal", where a lead of less than half a pawn counts as equal) and best_move (the move stockfish thinks is best).

**Note:** this requires stockfish.  If you pass in engine_path, the stockfish at that location is used (and if there's nothing there, an error is raised).  Otherwise, it looks for stockfish on your PATH (ex. if you installed it with winget, brew or apt), and then in the folder where Chess-Analytica keeps the stockfish it downloads.  If it isn't found anywhere, it asks in the command line if you want to download it (about 80 MB).  This only happens once, since after that it's found automatically.

**Note:** the download parameter decides what happens if stockfish isn't found.  True downloads it without asking, False never downloads it (an error is raised instead), and leaving it out asks in the command line.  If there's no command line to ask in (ex. a Jupyter notebook or a script running in the background), an error is raised instead of asking, since nobody could answer.  The depth is how many moves ahead stockfish looks (the default is 15), and depth, engine_path and download can all be left out.

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   board.move() #Note: in this example the first three moves are e2e4, e7e5 and g1f3

   board.move()

   board.move()

   print(board.evaluate())
   #{'score': '+0.25', 'pawns': 0.25, 'favors': 'equal', 'best_move': 'b8c6'}
   #Note: this means that white is up by about a quarter of a pawn (which is basically equal), and stockfish's best move for black is b8c6

   print(board.evaluate(20, "C:/stockfish/stockfish.exe")) #Note: this looks 20 moves ahead, and uses the stockfish at the given location

   print(board.evaluate(download=True)) #Note: if stockfish isn't found, this downloads it without asking

evaluate_game
-----------------
Parameters: depth (int), engine_path (str), download (bool)

Uses stockfish to evaluate the position after every move in the game, which shows how the advantage changed over the course of the game (like the graph in chess.com's game review).  Each evaluation is the same as what evaluate() returns, along with the move that was played.  This uses a temp board, so the actual board isn't moved.

**Note:** this also requires stockfish, which is found (or downloaded) the same way as evaluate().  The default depth is 12 (a little lower than evaluate()), since every move in the game is being evaluated.

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   evaluations = board.evaluate_game()

   print(evaluations[0]) #{'score': '+0.31', 'pawns': 0.31, 'favors': 'equal', 'best_move': 'c7c5', 'move': 'e2e4'} Note: this is the position after the first move, e2e4

   print(evaluations[-1]) #{'score': '-8.88', 'pawns': -8.88, 'favors': 'black', 'best_move': 'd2d1', 'move': 'c3d1'} Note: this is the position after the last move, where black is up by almost 9 pawns

   for evaluation in evaluations :
      print(evaluation["move"], evaluation["score"])
   # e2e4 +0.31
   # e7e5 +0.34
   # g1f3 +0.34
   # g8f6 +0.39
   # f3e5 +0.39
   # d8e7 +1.00
   # ...

analyze
-----------------
Parameters: depth (int), engine_path (str)

Another name for evaluate(), which works exactly the same way

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   print(board.analyze()) #{'score': '+0.32', 'pawns': 0.32, 'favors': 'equal', 'best_move': 'e2e4'} Note: this is the same as board.evaluate()

analysis
-----------------
Parameters: depth (int), engine_path (str)

Another name for evaluate(), which works exactly the same way

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   print(board.analysis()) #{'score': '+0.32', 'pawns': 0.32, 'favors': 'equal', 'best_move': 'e2e4'} Note: this is the same as board.evaluate()

analyze_game
-----------------
Parameters: depth (int), engine_path (str)

Another name for evaluate_game(), which works exactly the same way

Example usage:

.. code-block:: python

   board = Board(game.pgn) #Note: assuming game.pgn is formatted correctly

   evaluations = board.analyze_game() #Note: this is the same as board.evaluate_game()

download_stockfish
------------------------
Parameters: folder (str)

Downloads the newest version of stockfish from its official GitHub page (https://github.com/official-stockfish/Stockfish), and puts it in the folder where Chess-Analytica looks for it.  This is the same download that evaluate() offers, so you only need this if you want to download it ahead of time (ex. in a Jupyter notebook, where evaluate() can't ask).  It can also be used to update stockfish to the newest version.

**Note:** this isn't part of the Board class, so it's imported straight from chess_analytica.  By default, stockfish is put in the .chess_analytica folder in your home folder (ex. C:/Users/aron/.chess_analytica/stockfish).  The download is checked against the fingerprint GitHub gives for the file, so a broken download is never saved.

Example usage:

.. code-block:: python

   from chess_analytica import download_stockfish

   download_stockfish() #Note: prints "Stockfish downloaded to C:/Users/aron/.chess_analytica/stockfish/stockfish.exe" when it's done

**Note:** in older versions of Chess-Analytica, some of these were called get_FEN, contains_FEN and PGN (with capitals).  Those names still work, so older code won't break, but the new lowercase names are the ones to use from now on.
