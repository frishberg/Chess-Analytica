**ChessDotComProfile**
=========================

Summary
---------------

The chessdotcom file of Chess-Analytica contains the ChessDotComProfile class, which 
is the main class of the library.  It allows for the easy scraping of 
data from the chess.com API, filtering of data, analysis of data, and several other features through its various methods (all detailed below).

To import the ChessDotComProfile class, you can use the following code:

.. code-block:: python

   from chess_analytica import Board, ChessDotComProfile

It's important to import the Board class as well, as the ChessDotComProfile class is built on top of it.

For lichess players, use the LichessProfile class instead (refer to the LichessProfile page).  The only difference between the two is where the games come from.  Once they're turned into Board objects, everything is the same, so every method on this page works for LichessProfile too.

**Note:** only regular chess games are included.  Variants (chess960, bughouse, crazyhouse, ...) are left out, since FENs, openings and stockfish don't work the same way for them.

**Note: in general, attributes are for scraping, and methods are for analysis.**

Upon creation, a ChessDotComProfile object scrapes the chess.com API for the player's profile, stats, current games, and games.  These are stored as final attributes in the Object, as they are not meant to be changed.  Thus, these should primarily be used for data scraping purposes, as they help with general scraping.

The class contains several methods that allow for accurate analysis of these games, like filtering and searching for specific FEN notations.  These methods are meant to be used for analysis purposes, as they help with specific analysis.

**Note: the ChessDotComProfile constructor has a parameter called "save_mode".  In most cases, this should be set to True, as it will allow for programs to run faster.  Please refer to the __init__() documentation below for more info.**

Attributes
-------------
Below I've provided all useful attributes of the ChessDotComProfile class along with a use case for each.  For more information on each attribute, please refer to the docstrings in the code.

**Note:** There are some attributes that I don't include in this list, such as the pgn attribute of each game (which is the unformatted PGN scraped directly from chess.com), as they are not meant to be used by the user, and are only meant to be used by the other more important attributes and methods.

* username
* info
* stats
* current_games
* games
* white_games
* black_games

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True) #Note: will create a save file
   
   print(profile.username) #aronfrish
   
   print(profile.info)
   #{'avatar': 'https://images.chesscomfiles.com/uploads/v1/user/284524683.bd5b154a.200x200o.6803b80151dc.png', 'player_id': 284524683, '@id': 'https://api.chess.com/pub/player/aronfrish', 'url': 'https://www.chess.com/member/aronfrish', 'name': 'Aron Frishberg', 'username': 'aronfrish', 'followers': 14, 'country': 'https://api.chess.com/pub/country/US', 'last_online': 1693357812, 'joined': 1683830055, 'status': 'basic', 'is_streamer': False, 'verified': False, 'league': 'Champion'}
   
   print(profile.stats)
   #{'daily': {'rating': 1191, 'won': 1, 'lost': 0, 'drawn': 0, 'played': 1, 'pct-won': 100.0, 'pct-lost': 0.0, 'pct-drawn': 0.0}, 'rapid': {'rating': 920, 'won': 334, 'lost': 299, 'drawn': 56, 'played': 689, 'pct-won': 48.48, 'pct-lost': 43.4, 'pct-drawn': 8.13}, 'bullet': {'rating': 479, 'won': 55, 'lost': 50, 'drawn': 6, 'played': 111, 'pct-won': 49.55, 'pct-lost': 45.05, 'pct-drawn': 5.41}, 'blitz': {'rating': 440, 'won': 0, 'lost': 3, 'drawn': 1, 'played': 4, 'pct-won': 0.0, 'pct-lost': 75.0, 'pct-drawn': 25.0}}
   
   print(len(profile.current_games)) #0 Note: this player doesn't have any current games right now
   
   print(profile.games[0].final_state)
   # r n b . k b . r
   # p p p p q p p p
   # . . . . . . . .
   # . . . . . . . .
   # . . . . . . N .
   # . . . P . . . .
   # P P P K . P P P
   # R N B n . B . R
   #Note: this is what the final state of this players first game looked like

   n = 0

   for game in profile.games :
      if (game.time_length>100) :
         n += 1
   
   print(n)
   #671
   #Note: this means that the player has played 671 games that lasted longer than 100 seconds

Methods
----------------
Below I've provided all useful methods of the ChessDotComProfile class, along with a brief description and example usage of each.  For more information on each method, please refer to the docstrings in the code.

**Note:** There are some methods that I don't include in this list, such as the import_json_from_url method (which is used to scrape from the chess.com API), as they are not meant to be used by the user, and are only meant to be used by the other more important methods.

__init__
---------------------------------------------------------------------
Parameters: username (str), save_mode (bool)

This serves as the constructor method for the ChessDotComProfile class.  It takes in the username of the player and uses class methods to scrape the chess.com API for the player's profile, stats, current games, and games, 
and then modifies the data to be more useful and accessible.  It also stores the games as Board objects, which can be used to get information about the games and play through the sequence of moves.

**Note:** If save_mode is True, then the constructor tries to call the load_info() method.  If the file exists, it successfully loads the data from the file and returns True.  If the file does not exist, it scrapes the data from the API and saves it for the next use.  If save_mode is False, then the constructor scrapes the data from the API and does not save it to a file.

**Note:** the save file is called (username).json, and it's put in a folder called cache, in the folder your program is run from (ex. cache/aronfrish.json).  To get fully up to date data, either delete the save file or set save_mode to False.  If the save file is ever broken (ex. the program was stopped while it was being saved), it's scraped from the API again and saved over.

**Note:** if the username doesn't exist on chess.com, a ValueError is raised, saying to check that the username is spelled correctly.  Usernames aren't case sensitive (ex. "AronFrish" works the same as "aronfrish").

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True) #Note: will create a save file
   
   print(profile.username) #aronfrish


filter_game_type
---------------------------
Parameters: type (str)

This method filters the games list to only contain games of a given type ("rapid", "blitz", "bullet" or "daily") or a given time control (ex. "600" or "180+2"), allowing for more specific analysis (ex. analyzing only bullet games to see the player's most popular bullet openings).  Use "all" to remove the filter.

**Note:** the filter always starts from all of the player's games, so filtering twice doesn't combine the filters (ex. filtering to "bullet" and then "600" gives all of the 600 games, not 0).  The type isn't case sensitive, and the time control can also be given as a number (ex. 600).

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   print(len(profile.games)) #855
   
   profile.filter_game_type("bullet")
   
   print(len(profile.games)) #113

   profile.filter_game_type("600") #Note: this is a 10-minute game

   print(len(profile.games)) #720

   profile.filter_game_type("all") #Note: this resets the filter

   print(len(profile.games)) #855

find_games_with_fen
---------------------------------
Parameters: fen (str)

Finds all of the games that contain a given FEN.  This goes through all of the board objects in games (potentially filtered by filter_game_type()) and checks if they contain the given FEN using their contains_fen() method.  This method simulates through the entire game and checks if the given FEN matches at any point throughout the game.

**Note:** the FEN can be the whole FEN (ex. copied from chess.com) or just the part that shows where the pieces are.

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   print(len(profile.games)) #855
   
   found_games = profile.find_games_with_fen("r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R") #Note: this is the FEN for the 4 knights opening
   
   print(len(found_games)) #95 Note: this means that the player has played the 4 knights opening in 95 of their games
   
   print(len(found_games)/len(profile.games)) #0.1111111111111111 Note: this means that 11% of the player's games contained the 4 knights opening

find_games_with_fen_and_color
------------------------------------------------------------
Parameters: fen (str), is_white (bool)

Finds all of the games that contain a given FEN and where the player is white (if is_white bool is True) or black (if is_white bool is False) using the find_games_with_fen() method.

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   print(len(profile.games)) #855
   
   found_games = profile.find_games_with_fen_and_color("r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R", True) #Note: this is the FEN for the 4 knights opening, and the True means that the player was white
   
   print(len(found_games)) #67 Note: this means that the player has played the 4 knights opening in 67 of their games as white

find_games_with_opening
------------------------------------------------
Parameters: opening (str)

Finds all of the games where a given opening was played (ex. "Italian Game"), using the opening name chess.com (or lichess) gives each game.  This goes through all of the board objects in games (potentially filtered by filter_game_type()).  Any game whose opening name contains the given name counts, so searching "Italian Game" also finds variations like "Italian Game Two Knights Defense".

**Note:** the search isn't case sensitive, and dashes, apostrophes, colons and commas don't matter, since chess.com and lichess write the names differently (ex. "King's Gambit" finds "Kings Gambit").  Also, the names are the ones chess.com gives, which aren't always the most common name for an opening (ex. chess.com calls some Italian Game lines "Giuoco Piano Game").  To find a position no matter what it's called, use find_games_with_fen() instead.

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)

   found_games = profile.find_games_with_opening("Sicilian Defense")

   print(len(found_games)) #324 Note: this means that the player has played the Sicilian Defense (or one of its variations) in 324 of their games

   print(found_games[0].opening) #Sicilian Defense French Variation 3.Nc3 d5 4.exd5 exd5

find_moves_after_fen
------------------------------------------------
Parameters: fen (str), is_white (bool)

Goes through all games, where the player is white (if is_white bool is True) or black (if is_white bool is False), and finds the most common moves (with frequency) played right after that FEN.  This method uses the find_games_with_fen() method to find the games, and then uses the get_next_move() method from the Board class to find the next move in the game.  It then sorts the moves and frequencies by frequency using the sort_moves_and_frequencies() function.

**Note:** the moves are made by whoever's turn it is in that position, so if it's the opponent's turn, these are the opponent's moves.  The FEN can also be the starting position, which shows the player's most common first moves.

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   moves = profile.find_moves_after_fen("r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R", True) #Note: this is the FEN for the 4 knights opening, and the True means that the player was white
   
   print(moves)
   #(['c3d5', 'f1d3', 'f1c4', 'd2d3', 'a2a3', 'd2d4'], [27, 16, 15, 4, 3, 2])
   #Note: this means that in the four knights opening, the player's most common move as white was c3d5, which they played 27 times, their second most common move was f1d3, which they played 16 times, and so on

   print(profile.find_moves_after_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR", True)) #Note: this is the FEN for the starting position
   #(['e2e4', 'e2e3'], [3246, 3])
   #Note: this means that as white, the player's first move was e2e4 in 3246 games, and e2e3 in 3 games

move_table
--------------------------------------------
Parameters: fen (str), is_white (bool)

Returns a printable table of the most frequent moves after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then formats them into a printable table.

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   print(profile.move_table("r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R", False)) #Note: this is the FEN for the 4 knights opening, and the False means that the player was black
   
   #f1c4: 11
   #d2d4: 5
   #f1b5: 5
   #f3e5: 3
   #a2a3: 1
   #b2b3: 1
   #g2g3: 1
   #f1e2: 1

   #Note: this means that in the four knights opening, when the player was black, the most common move played next was f1c4 (11 times), then d2d4 (5 times), and so on.  These are the opponent's moves, since it's white's turn in this position

most_common_move
----------------------------------------------
Parameters: fen (str), is_white (bool)

Returns the most frequent move after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then returns the first move in the list of moves (which is the most frequent move).

Example usage:

.. code-block:: python

   profile = ChessDotComProfile("aronfrish", True)
   
   print(profile.most_common_move("r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R", False)) #Note: this is the FEN for the 4 knights opening, and the False means that the player was black
   #f1c4
   #Note: this means that in the four knights opening, when the player was black, the most common move played next was f1c4 (by their opponent, since it's white's turn in this position)

**Note:** in older versions of Chess-Analytica, the ChessDotComProfile class was called Profile (or ChessDotCom.Profile), and some of these methods were called find_games_with_FEN, find_games_with_FEN_and_Color and find_moves_after_FEN (with capitals).  Those names still work, so older code won't break, but the new names are the ones to use from now on.
