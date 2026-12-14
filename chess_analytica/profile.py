import urllib.request
import urllib.parse
import urllib.error
import json
import os
from .board import Board

USER_AGENT = "chess-analytica (github.com/frishberg/Chess-Analytica)" #chess.com and lichess ask that programs using their API say who they are

def import_json_from_url(url: str) :
    """
    Imports a JSON from a given URL

    Parameters
    ----------
    url : str
        the given URL to import the JSON from

    Returns
    -------
    dict
        the JSON from the given URL
    """
    request = urllib.request.Request(safe_url(url), headers={"User-Agent": USER_AGENT})
    try :
        with urllib.request.urlopen(request, timeout=30) as url: #timeout so a dead connection can't freeze the program forever
            data = json.loads(url.read().decode())
            return data
    except urllib.error.HTTPError as error :
        if (error.code == 404 or error.code == 410) : #404 (and 410, which chess.com uses for usernames that can't exist) means there's nothing at that URL, which almost always means the username doesn't exist
            raise ValueError("Nothing found at " + request.full_url + ".  Check that the username is spelled correctly") from error
        raise

def safe_url(url: str) :
    """
    Makes a URL safe to send, by encoding any characters that can't be in a URL (ex. a space in a username becomes %20).  Without this, a username with a space would crash before it even reached the API
    """
    return urllib.parse.quote(url, safe=":/?&=,")

def simplify_opening_name(name: str) :
    """
    Simplifies the name of an opening so names can be compared, no matter how chess.com or lichess wrote them.  This makes it lowercase, turns dashes into spaces, and removes apostrophes, colons and commas

    Example:
    "Queen's Pawn Game: Accelerated London System" -> "queens pawn game accelerated london system"

    Parameters
    ----------
    name : str
        the name of the opening

    Returns
    -------
    str
        the simplified name of the opening
    """
    return name.lower().replace("-", " ").replace("'", "").replace(":", "").replace(",", "")

def sort_moves_and_frequencies(moves: list, frequencies: list) :
    """
    Sorts a list of moves and frequencies (whose indexes correspond) by frequency.  This is used to check the most frequent moves in a game, and is thus used for the move_table() and most_common_move() methods.

    Example:
    [Move.from_uci('g1f3'), Move.from_uci('d2d4'), Move.from_uci('d1h5')], [158, 26, 27] -> [Move.from_uci('g1f3'), Move.from_uci('d1h5'), Move.from_uci('d2d4')], [158, 27, 26]

    Parameters
    ----------
    moves : list
        the list of moves to sort (by frequency)
    frequencies : list
        the list of frequencies to sort

    Returns
    -------
    list
        the sorted list of moves (by frequency)
    list
        the sorted list of frequencies
    """
    for i in range(len(frequencies)) :
        for j in range(i+1, len(frequencies)) :
            if (frequencies[i] < frequencies[j]) :
                temp = frequencies[i]
                frequencies[i] = frequencies[j]
                frequencies[j] = temp
                temp = moves[i]
                moves[i] = moves[j]
                moves[j] = temp
    return moves, frequencies

class BaseProfile :
    """
    The parts of a profile that are the same for every site.  Once a player's games are scraped and turned into Board objects, analyzing them works the same way no matter where they came from,
    so all of that lives here (filtering, searching for FENs and openings, move tables, saving to the "cache" folder, etc...)

    This class isn't used directly.  Use ChessDotComProfile (refer to chessdotcom.py) or LichessProfile (refer to lichess.py), which each fill in how to scrape the data from their site:
    retrieve_player_profile(), retrieve_player_stats(), retrieve_current_games(), retrieve_player_games() and cache_path()

    Only regular chess games are kept.  Variants (chess960, bughouse, crazyhouse, ...) are left out, since FENs, openings and stockfish don't work the same way for them

    Parameters
    ----------
    username : str
        the given username of the player
    save_mode : bool
        whether to import the data from a file in the "cache" folder (True) or scrape the data from the API (False)

    Attributes
    ----------
    username : str
        the given username of the player
    info : dict
        the player's profile, scraped from the site's API (ex. on chess.com this includes avatar url, player_id, url, name, followers, country, joined and some other basic info)
    stats : dict
        the player's stats, which are scraped from the site's API, but then modified in the retrieve_player_stats() method to be more useful and accessible.  The stats include ratings, percentage of games won, lost, and drawn for all game types (daily, rapid, ...)
    __current_games_data : list
        the player's current ongoing games, scraped directly from the site's API
    __games_data : list
        the archived player's games, scraped directly from the site's API
    __all_games : list
        all of the player's games, stored as Board objects  This is not filtered, and contains all of the player's games, regardless of game type (ex. rapid, bullet, ...)
    current_games : list
        the player's current ongoing games, stored as Board objects
    games : list
        the player's games, stored as Board objects.  This contains a filtered version of the __all_games list, filtered by the filter_game_type() method.  By default, this list contains all of the player's games, but can be filtered to only contain rapid games, bullet games, etc. to allow for more specific analysis (ex. analyzing only bullet games to see the player's most popular bullet openings)
    white_games : list
        the subset of the games list that contains only games where the player is white.  This list might be filtered, as it is a subset of the games list
    black_games : list
        the subset of the games list that contains only games where the player is black.  This list might be filtered, as it is a subset of the games list

    Methods
    -------
    filter_game_type(type: str)
        filters the games list to only contain games of a given type (ex. "rapid", "bullet", ...) or a given time control (ex. "600"), allowing for more specific analysis (ex. analyzing only bullet games to see the player's most popular bullet openings)
    calc_pct(numerator: int, denominator: int)
        this method calculates the percentage of an event (ex. bullet games lost) given the numerator and denominator (ex. 2 losses out of 5 games: calc_pct(2, 5) -> 40.0)
    build_stats(rating: int, won: int, lost: int, drawn: int)
        puts together the stats for one type of game (the rating, games won, lost and drawn, and the percentages of each), which is used by retrieve_player_stats()
    is_player(name: str)
        returns whether a given name (ex. a game's white_player) is this player
    save_info()
        saves the player's profile, stats, current games, and games to a file in the "cache" folder
    load_info()
        loads the player's profile, stats, current games, and games from a file in the "cache" folder.  If the file does not exist, it returns False and the data is scraped from the API instead
    find_games_with_fen(fen: str)
        finds all of the games that contain a given FEN.  This goes through all of the board objects in games (potentially filtered by filter_game_type()) and checks if they contain the given FEN using their contains_fen() method.  This method simulates through the entire game and checks if the given FEN matches at any point throughout the game.
    find_games_with_fen_and_color(fen: str, is_white: bool)
        finds all of the games that contain a given FEN and where the player is white (if is_white bool is True) or black (if is_white bool is False) using the find_games_with_fen() method.
    find_games_with_opening(opening: str)
        finds all of the games where a given opening was played (ex. "Italian Game"), using the opening name chess.com or lichess gives each game.  This also finds all of the variations of that opening (ex. "Italian Game Two Knights Defense")
    find_moves_after_fen(fen: str, is_white: bool)
        goes through all games, where the player is white (if white bool is True) or black (if is_white bool is False), and finds the most common moves (with frequency) played after that FEN.  This method uses the find_games_with_fen() method to find the games, and then uses the get_next_move() method from the Board class to find the next move in the game.  It then sorts the moves and frequencies by frequency using the sort_moves_and_frequencies() function.
    move_table(fen: str, is_white: bool)
        returns a printable table of the most frequent moves after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then formats them into a printable table.
    most_common_move(fen: str, is_white: bool)
        returns the most frequent move after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then returns the first move in the list of moves (which is the most frequent move).
    get_white_games()
        returns a list of all of the games where the player is white (using the games list, which might be filtered)
    get_black_games()
        returns a list of all of the games where the player is black (using the games list, which might be filtered)
    """
    def __init__(self, username: str, save_mode: bool = False) :
        """
        Constructor method for the profile classes.  Takes in the username of the player and uses class methods to scrape the site's API for the player's profile, stats, current games, and games,
        and then modifies the data to be more useful and accessible.  It also stores the games as Board objects, which can be used to get information about the games and play through the sequence of moves.
        If save_mode is True, then the constructor tries to call the load_info() method.  If the file exists, it successfully loads the data from the file and returns True.  If the file does not exist, it scrapes the data from the API and saves it for the next use.  If save_mode is False, then the constructor scrapes the data from the API and does not save it to a file.
        """
        self.username = username
        if (save_mode and self.load_info()) : #if save_mode is True, then it tries to call the load_info() method.  If the file exists, it successfully loads the data from the file and returns True.  If the file does not exist, it returns False, thus sending the constructor to the else statement, where it scrapes the data from the API
            pass
        else :
            self.info = self.retrieve_player_profile()
            self.stats = self.retrieve_player_stats()
            self.__current_games_data = self.retrieve_current_games() #contains current game data, scraped directly from the site's API
            self.__games_data = self.retrieve_player_games() #contains all archived game data, scraped directly from the site's API
            if (save_mode) :
                self.save_info() #saves the data to a file in the "cache" folder, so it can be loaded next time
        self.__all_games = [] #contains all archived games, stored as Board objects
        self.current_games = [] #contains all current games, stored as Board objects
        for game in self.__games_data : #converts all games to Board objects and adds them to the __all_games list
            if (self.is_regular_chess(game)) :
                self.__all_games.append(Board(game['pgn'], game.get('time_class'))) #the API also says what type of game it is (ex. rapid), which is used by filter_game_type()
        for game in self.__current_games_data : #converts all current games to Board objects and adds them to the current_games list
            if (self.is_regular_chess(game)) :
                self.current_games.append(Board(game['pgn'], game.get('time_class')))
        self.games = list(self.__all_games) #self.games is the list of games that is used for analysis.  By default, it is all of the player's games, but it can be filtered by the filter_game_type() method to only contain games of a given type (ex. rapid, bullet, ...)
        self.white_games = self.get_white_games() #contains all games where the player is white, stored as Board objects
        self.black_games = self.get_black_games() #contains all games where the player is black, stored as Board objects

    #--- each site's profile class fills these in, since this is the only part that's different between sites ---

    def retrieve_player_profile(self) :
        """
        Retrieves the player's profile from the site's API.  Each site's profile class fills this in
        """
        raise NotImplementedError("Use ChessDotComProfile or LichessProfile instead of BaseProfile")

    def retrieve_player_stats(self) :
        """
        Retrieves the player's stats from the site's API, as a dictionary of game types to the stats from build_stats().  Each site's profile class fills this in
        """
        raise NotImplementedError("Use ChessDotComProfile or LichessProfile instead of BaseProfile")

    def retrieve_current_games(self) :
        """
        Retrieves the player's current ongoing games from the site's API, as a list of dicts with a "pgn" and a "time_class".  Each site's profile class fills this in
        """
        raise NotImplementedError("Use ChessDotComProfile or LichessProfile instead of BaseProfile")

    def retrieve_player_games(self) :
        """
        Retrieves the player's archived games from the site's API, oldest first, as a list of dicts with a "pgn" and a "time_class".  Each site's profile class fills this in
        """
        raise NotImplementedError("Use ChessDotComProfile or LichessProfile instead of BaseProfile")

    def cache_path(self) :
        """
        Returns where the player's save file goes in the "cache" folder.  Each site's profile class fills this in
        """
        raise NotImplementedError("Use ChessDotComProfile or LichessProfile instead of BaseProfile")

    #--- everything below is the same for every site ---

    def is_regular_chess(self, game: dict) :
        """
        Returns whether a game from the API is a regular game of chess that can be turned into a Board.  Chess.com also has variants (ex. "bughouse" or "chess960"), and some of them can't even be read by
        the chess library, so those are left out.  Games without a PGN are left out too, since there's nothing to read
        """
        return ('pgn' in game and game.get('rules', 'chess') == 'chess') #lichess games don't have "rules", since lichess.py already leaves the variants out

    def filter_game_type(self, type: str) :
        """
        This method filters the games list to only contain games of a given type (ex. "rapid", "bullet", ...), allowing for more specific analysis (ex. analyzing only bullet games to see the player's most popular bullet openings).
        You can also filter by an exact time control (ex. "600" or "180+2"), and "all" removes the filter

        Parameters
        ----------
        type : str
            the type of game to filter the games list to.  This can be a type of game (ex. "rapid", "blitz", "bullet", "daily" or "all") or a time control (ex. 600, 60+1, ...)
        """
        type = str(type).strip() #so filter_game_type(600) and " rapid " work too
        self.games = [] #clears the games list
        if (type.lower() == "all") : #if the type is all, then the games list is all of the player's games
            self.games = list(self.__all_games)
        else :
            for game in self.__all_games :
                if (game.time_class == type.lower() or game.time_control == type) : #matches either the type of game (the API tells us each game's type, so this catches every time control, ex. 10+5 and 15+10 are both rapid) or the exact time control
                    self.games.append(game)
        self.white_games = self.get_white_games() #updates the white_games list
        self.black_games = self.get_black_games() #updates the black_games list

    def calc_pct(self, numerator: int, denominator: int) :
        """
        Calculates the percentage of an event (ex. bullet games lost) given the numerator and denominator (ex. 2 losses out of 5 games: calc_pct(2, 5) -> 40.0)

        Parameters
        ----------
        numerator : int
            the number of events that occurred (ex. 2 losses)
        denominator : int
            the total number of events (ex. 5 games)

        Returns
        -------
        float
            the percentage of the event (ex. 40.0)
        """
        if (denominator == 0) :
            return 0
        return round((numerator / denominator) * 100, 2)

    def build_stats(self, rating: int, won: int, lost: int, drawn: int) :
        """
        Puts together the stats for one type of game, including the number of games played and the percentage of games won, lost and drawn.  This is used by retrieve_player_stats(), so the stats look the same no matter which site they came from

        Parameters
        ----------
        rating : int
            the player's rating for this type of game
        won : int
            the number of games won
        lost : int
            the number of games lost
        drawn : int
            the number of games drawn

        Returns
        -------
        dict
            the stats for this type of game (ex. {'rating': 592, 'won': 6, 'lost': 11, 'drawn': 0, 'played': 17, 'pct-won': 35.29, 'pct-lost': 64.71, 'pct-drawn': 0.0})
        """
        stats = {}
        stats["rating"] = rating
        stats["won"] = won
        stats["lost"] = lost
        stats["drawn"] = drawn
        stats["played"] = won + lost + drawn
        stats["pct-won"] = self.calc_pct(won, stats["played"])
        stats["pct-lost"] = self.calc_pct(lost, stats["played"])
        stats["pct-drawn"] = self.calc_pct(drawn, stats["played"])
        return stats

    def is_player(self, name: str) :
        """
        Returns whether a given name (ex. a game's white_player) is this player.  Usernames aren't case sensitive on chess.com or lichess (ex. AronFrish and aronfrish are the same player), so this ignores capitals
        """
        return (name != None and name.lower() == self.username.lower())

    def save_info(self) :
        """
        Saves the player's profile, stats, current games, and games to a file in the "cache" folder.  If the "cache" folder does not exist, it creates it (prevents FileNotFoundError)
        """
        if (not os.path.exists("cache")) :
            os.mkdir("cache")
        f = open(self.cache_path(), "w")
        f.write(json.dumps(self.info) + "\n")
        f.write(json.dumps(self.stats)  + "\n")
        f.write(json.dumps(self.__current_games_data) + "\n")
        f.write(json.dumps(self.__games_data)  + "\n")
        f.close()

    def load_info(self) :
        """
        Loads the player's profile, stats, current games, and games from a file in the "cache" folder.  If the file does not exist, it prints an error message and returns False, resulting in the constructor scraping the data from the API instead.

        Returns
        -------
        bool
            True if the data was loaded from the cache file, False if there was no cache file
        """
        if (not os.path.exists(self.cache_path())) :
            print("Attempted to load info from cache for " + self.username + ", but no cache file exists.  Scraping from API instead.")
            return False
        f = open(self.cache_path(), "r")
        try :
            self.info = json.loads(f.readline())
            self.stats = json.loads(f.readline())
            self.__current_games_data = json.loads(f.readline())
            self.__games_data = json.loads(f.readline())
        except ValueError : #the file is broken (ex. the program was stopped while it was being saved), so it's scraped again and saved over
            print("The cache file for " + self.username + " is broken.  Scraping from API instead.")
            return False
        finally :
            f.close()
        return True

    def find_games_with_fen(self, fen: str) :
        """
        Finds all of the games that contain a given FEN.  This goes through all of the board objects in games (potentially filtered by filter_game_type()) and checks if they contain the given FEN using their contains_fen() method.  This method simulates through the entire game and checks if the given FEN matches at any point throughout the game.

        Parameters
        ----------
        fen : str
            the given FEN to search for

        Returns
        -------
        list
            the games that "contain" (refer to the contains_fen() method in the Board class) the given FEN
        """
        games = []
        for board in self.games :
            if (board.contains_fen(fen)) :
                games.append(board)
        return games

    def find_games_with_fen_and_color(self, fen: str, is_white: bool) :
        """
        Finds all of the games that contain a given FEN and where the player is white (if is_white bool is True) or black (if is_white bool is False) using the find_games_with_fen() method.

        Parameters
        ----------
        fen : str
            the given FEN to search for
        is_white : bool
            whether the player is white or black

        Returns
        -------
        list
            the games that "contain" (refer to the contains_fen() method in the Board class) the given FEN and where the player is (color)
        """
        games = []
        for board in self.games :
            if (board.contains_fen(fen) and (self.is_player(board.white_player) == (is_white == True))) :
                games.append(board)
        return games

    def find_games_with_opening(self, opening: str) :
        """
        Finds all of the games where a given opening was played (ex. "Italian Game"), using the opening name chess.com or lichess gives each game.  This goes through all of the board objects in games (potentially filtered by filter_game_type()).
        Any game whose opening name contains the given name counts, so searching "Italian Game" also finds variations like "Italian Game Two Knights Defense".  The search isn't case sensitive, and dashes, apostrophes, colons and commas don't matter, since chess.com and lichess write the names differently (ex. "caro-kann" finds "Caro Kann Defense" and "King's Gambit" finds "Kings Gambit")

        Parameters
        ----------
        opening : str
            the name of the opening to search for (ex. "Italian Game", "Sicilian Defense", ...)

        Returns
        -------
        list
            the games where the given opening was played
        """
        opening = simplify_opening_name(opening) #ex. Caro-Kann -> caro kann and King's Gambit -> kings gambit
        games = []
        for board in self.games :
            if (board.opening != None and opening in simplify_opening_name(board.opening)) :
                games.append(board)
        return games

    #goes through all games, where the player is (color), and finds the most common moves (with frequency) after that FEN
    def find_moves_after_fen(self, fen: str, is_white: bool) :
        """
        Goes through all games, where the player is white (if is_white bool is True) or black (if is_white bool is False), and finds the most common moves (with frequency) played right after that FEN.  The move is whoever's turn it is in that position, so if it's the opponent's turn, these are the opponent's moves.
        This method uses the find_games_with_fen() method to find the games, and then uses the get_next_move() method from the Board class to find the next move in the game.  It then sorts the moves and frequencies by frequency using the sort_moves_and_frequencies() function.

        Parameters
        ----------
        fen : str
            the given FEN to search for
        is_white : bool
            whether the player is white or black

        Returns
        -------
        list
            the list of moves (sorted by frequency) after the given FEN
        list
            the list of frequencies (sorted by frequency)
        """
        moves = []
        frequencies = []
        games = self.find_games_with_fen(fen)
        for game in games :
            if (self.is_player(game.white_player) == (is_white == True)) : #game matches
                if (game.get_next_move() == None) : #the FEN was the last position of the game, so there's no next move to count
                    continue
                next_move = game.get_next_move().uci() #gets next move from game and uses .uci() to convert it to a readable string (ex. Move.from_uci('b1c3') -> b1c3)
                if (next_move in moves) :
                    frequencies[moves.index(next_move)] += 1
                else :
                    moves.append(next_move)
                    frequencies.append(1)
        return sort_moves_and_frequencies(moves, frequencies)

    #old names, so code written for older versions of chess-analytica still works
    find_games_with_FEN = find_games_with_fen
    find_games_with_FEN_and_Color = find_games_with_fen_and_color
    find_moves_after_FEN = find_moves_after_fen

    def move_table(self, fen: str, is_white: bool) :
        """
        Returns a printable table of the most frequent moves after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then formats them into a printable table.  Ex:
        g1f3: 158
        d1h5: 27
        d2d4: 26

        Parameters
        ----------
        fen : str
            the given FEN to search for
        is_white : bool
            whether the player is white or black

        Returns
        -------
        str
            the printable table of the most frequent moves after the given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False)
        """
        moves, frequencies = self.find_moves_after_fen(fen, is_white)
        if (moves == []) :
            return "No games found with FEN: " + fen
        s = ""
        for i in range(len(moves)) :
            s += (str(moves[i]) + ": " + str(frequencies[i])) + "\n"
        return s[:-1]

    def most_common_move(self, fen: str, is_white: bool) :
        """
        Returns the most frequent move after a given FEN, where the player is white (if is_white bool is True) or black (if is_white bool is False).  This method uses the find_moves_after_fen() method to find the moves and frequencies, and then returns the first move in the list of moves (which is the most frequent move).

        Parameters
        ----------
        fen : str
            the given FEN to search for
        is_white : bool
            whether the player is white or black

        Returns
        -------
        str
            the most frequent move after the given FEN (ex. "d2d4"), where the player is white (if is_white bool is True) or black (if is_white bool is False).  If no games are found, it returns "No games found with FEN: " and the FEN
        """
        moves, _ = self.find_moves_after_fen(fen, is_white)
        if (moves == []) :
            return "No games found with FEN: " + fen
        return moves[0]

    def get_white_games(self) :
        """
        Returns a list of all of the games where the player is white (using the games list, which might be filtered)
        """
        temp = []
        for game in self.games :
            if (self.is_player(game.white_player)) :
                temp.append(game)
        return temp

    def get_black_games(self) :
        """
        Returns a list of all of the games where the player is black (using the games list, which might be filtered)
        """
        temp = []
        for game in self.games :
            if (self.is_player(game.black_player)) :
                temp.append(game)
        return temp
