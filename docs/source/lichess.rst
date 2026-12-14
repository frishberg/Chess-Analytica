**LichessProfile**
=====================

Summary
---------------

The lichess file of Chess-Analytica contains the LichessProfile class, which is the lichess version of the ChessDotComProfile class.  It allows for the easy scraping of
data from the lichess API, and then works exactly the same way as the ChessDotComProfile class.

The only difference between the two classes is where the games come from.  Once the games are turned into Board objects, everything is the same, so all of the methods on the ChessDotComProfile page (filter_game_type(), find_games_with_fen(), move_table(), etc...) work for LichessProfile too.

To import the LichessProfile class, you can use the following code:

.. code-block:: python

   from chess_analytica import Board, LichessProfile

It's important to import the Board class as well, as the LichessProfile class is built on top of it.

**Note: lichess works a little differently than chess.com, so there are a few differences.  The types of games are "ultraBullet", "bullet", "blitz", "rapid", "classical" and "correspondence" (lichess calls daily games correspondence).  The time_length of each game is None, since lichess PGNs don't say when the game ended.  Also, the termination of each game is lichess's description of how it ended (ex. "Normal" or "Time forfeit"), which doesn't have the winner's name in it like chess.com does, so use winner to see who won.**

Attributes
-------------
The LichessProfile class has all of the same attributes as the ChessDotComProfile class (username, info, stats, current_games, games, white_games and black_games).  For more information on each attribute, please refer to the ChessDotComProfile page and the docstrings in the code.

Example usage:

.. code-block:: python

   profile = LichessProfile("aron", True) #Note: will create a save file

   print(profile.username) #aron

   print(profile.stats["blitz"])
   #{'rating': 1511, 'won': 1, 'lost': 4, 'drawn': 1, 'played': 6, 'pct-won': 16.67, 'pct-lost': 66.67, 'pct-drawn': 16.67}

   print(len(profile.current_games)) #0 Note: this means that the player isn't in the middle of any games right now

   print(profile.games[:2]) #[Board(Anonymous vs Aron, 2013.01.23), Board(Aron vs marina1984, 2013.01.23)] Note: the oldest games come first, the same as chess.com

   print(profile.games[0].opening) #Rat Defense: Small Center Defense

   print(profile.games[0].link) #https://lichess.org/game/ua5ki37k

Methods
----------------
The LichessProfile class has all of the same methods as the ChessDotComProfile class, so please refer to the ChessDotComProfile page for a description and example usage of each.  Below are the ones that work a little differently on lichess.

__init__
---------------------------------------------------------------------
Parameters: username (str), save_mode (bool)

This serves as the constructor method for the LichessProfile class.  It takes in the username of the player and uses class methods to scrape the lichess API for the player's profile, stats, current games, and games,
and then modifies the data to be more useful and accessible.  It also stores the games as Board objects, which can be used to get information about the games and play through the sequence of moves.

**Note:** downloading games from lichess is slower than chess.com (lichess sends about 20-30 games per second), so for players with a lot of games, it's recommended to set save_mode to True.  The save file is called lichess_(username).json (ex. cache/lichess_aron.json), so it doesn't mix with a chess.com player who has the same username.  If the username doesn't exist on lichess, a ValueError is raised.

**Note:** only regular chess games are included.  Variants (chess960, crazyhouse, etc...) are left out, since FENs, openings and stockfish don't work the same way for them.

Example usage:

.. code-block:: python

   profile = LichessProfile("aron", True) #Note: will create a save file

   print(len(profile.games)) #17

filter_game_type
---------------------------
Parameters: type (str)

This method filters the games list to only contain games of a given type ("ultraBullet", "bullet", "blitz", "rapid", "classical" or "correspondence") or a given time control (ex. "600+0"), allowing for more specific analysis.  Use "all" to remove the filter.

Example usage:

.. code-block:: python

   profile = LichessProfile("aron", True)

   print(len(profile.games)) #17

   profile.filter_game_type("blitz")

   print(len(profile.games)) #6

   profile.filter_game_type("all") #Note: this resets the filter

   print(len(profile.games)) #17
