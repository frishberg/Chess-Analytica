Chess-Analytica: chess analytics made easy
=============================================================================================

.. image:: https://img.shields.io/pypi/v/chess-analytica
    :target: https://pypi.org/project/chess-analytica/
    :alt: PyPI

.. image:: https://static.pepy.tech/badge/chess-analytica
    :target: https://pepy.tech/project/chess-analytica
    :alt: Downloads

.. image:: https://readthedocs.org/projects/chess-analytica/badge/?version=latest
    :target: https://chess-analytica.readthedocs.io/en/latest/
    :alt: Docs

.. image:: https://img.shields.io/pypi/l/chess-analytica
    :target: https://pypi.org/project/chess-analytica/
    :alt: License

.. image:: https://img.shields.io/pypi/status/chess-analytica
    :target: https://pypi.org/project/chess-analytica/
    :alt: Status

.. image:: https://github.com/frishberg/Chess-Analytica/actions/workflows/test.yml/badge.svg
    :target: https://github.com/frishberg/Chess-Analytica/actions/workflows/test.yml
    :alt: Tests

Introduction
------------

**Chess-Analytica** is a chess library that allows for the simple scraping of data using the chess.com and lichess APIs, and subsequent 
analysis of that data.  Built on top of the python-chess library, Chess-Analytica allows for you to easily scrape 
all of a given player's past (or current) games, filter the games down, and then analyze them (including using stockfish to see whether any position favors white or black).

.. code:: python

    from chess_analytica import Board, ChessDotComProfile, LichessProfile

    profile = ChessDotComProfile("aronfrish", False)

    profile.filter_game_type("rapid")

    print(len(profile.games)) #720

    n = 0
    for game in profile.games : #Note: this is still filtered to rapid
        if ("resignation" in game.termination) :
            n += 1
    print(n) #Note: this will print the number of the player's rapid games that ended in resignation
    #334

    italian_games = profile.find_games_with_fen_and_color("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R", True) #Note: this FEN is the italian game and the target player color is white (because is_white is set to True)
    print(len(italian_games)/len(profile.white_games)) #Note: this will print the percentage of rapid games (where the player is white) that the player has played the italian game
    #0.013888888888888888

    lichess_profile = LichessProfile("aron", False) #Note: lichess players work the same way

    sicilian_games = profile.find_games_with_opening("Sicilian Defense") #Note: this uses the opening names chess.com gives each game
    print(len(sicilian_games)) #324

    game = profile.games[0]
    game.move() #Note: playing the first three moves of the game
    game.move()
    game.move()
    print(game.evaluate()) #Note: if stockfish isn't installed, this asks to download it.  The score is from white's point of view, like on chess.com
    #{'score': '+0.25', 'pawns': 0.25, 'favors': 'equal', 'best_move': 'b8c6'}

Installing
----------

Download and install the latest release:

.. code:: python

    pip install chess-analytica


`Documentation <https://chess-analytica.readthedocs.io/en/latest/>`__
---------------------------------------------------------------------------------------------
* `Examples <https://chess-analytica.readthedocs.io/en/latest/usage.html>`_
* `ChessDotComProfile Class <https://chess-analytica.readthedocs.io/en/latest/chessdotcom.html>`_
* `LichessProfile Class <https://chess-analytica.readthedocs.io/en/latest/lichess.html>`_
* `Board Class <https://chess-analytica.readthedocs.io/en/latest/board.html>`_

Features
--------

* Scrape all game info from a given player's profile, on chess.com or lichess

* Simulate games and analyze them

* Filter games by time control or type (ex. rapid or bullet)

* Find games by position (FEN) or by opening name

* Evaluate any position with stockfish to see whether it favors white or black (stockfish is downloaded automatically if you don't have it)

License
-------

Chess-Analytica is licensed under the MIT License.
Check out ``LICENSE.txt`` for the full text.