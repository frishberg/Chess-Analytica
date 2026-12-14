from .profile import BaseProfile, import_json_from_url, sort_moves_and_frequencies, simplify_opening_name

#the types of games on chess.com.  The API calls these chess_daily, chess_rapid, etc...
GAME_TYPES = ["daily", "rapid", "bullet", "blitz"]

class ChessDotComProfile(BaseProfile) :
    """
    Class for a chess.com profile.  Upon creation of an object, it scrapes the chess.com API for the profile, stats, current games, and games of a given player, and modifies
    some of the data to be more useful and accessible.  It also stores the games as Board objects, which can be used to get information about the games and play through the sequence of moves.
    This class also contains the save_info() and load_info() methods which allow for the data to be saved to a "cache" folder, so that the data does not have to be scraped from the API every time, making it much faster.

    This class only handles getting the data from chess.com.  Everything after that (filtering, searching for FENs and openings, move tables, etc...) is the same for every site, so it lives in the BaseProfile class (refer to profile.py for all of the attributes and methods).
    For lichess players, use the LichessProfile class instead, which works the same way (refer to lichess.py)

    Parameters
    ----------
    username : str
        the given username of the player
    save_mode : bool
        whether to import the data from a file in the "cache" folder (True) or scrape the data from the API (False)

    Methods
    -------
    retrieve_player_profile()
        scrapes the chess.com API for the player's profile (which includes avatar url, player_id, url, name, followers, country, joined and some other basic info) and returns it in an accessible JSON format
    retrieve_player_stats()
        scrapes the player's stats directly from the chess.com API, but then modifies the data and stores it in a dictionary so that the data is more useful and accessible.  This method calculates the win, loss and draw percentages of all game types.  The final stats include ratings, percentage of games won, lost, and drawn for all game types (daily, rapid, ...)
    retrieve_current_games()
        scrapes the player's current ongoing game data directly from the chess.com API.  This data will be used to create the board objects for the current_games attribute
    retrieve_player_games()
        scrapes the player's archived game data directly from the chess.com API.  This data will be used to create the board objects for the games attribute
    cache_path()
        returns where the player's save file goes in the "cache" folder (ex. cache/aronfrish.json)
    """

    def retrieve_player_profile(self) :
        """
        Retrieves the player's profile from the chess.com API, including avatar url, player_id, url, name, followers, country, joined and some other basic info, and returns it in an accessible JSON format

        Returns
        -------
        dict
            the player's profile (in JSON format), including all the player's basic info
        """
        url = "https://api.chess.com/pub/player/" + self.username
        result = import_json_from_url(url)
        return result

    def retrieve_player_stats(self) :
        """
        Retrieves the player's stats from the chess.com API, but then modifies the data and stores it in a dictionary so that the data is more useful and accessible.  This method calculates the win, loss and draw percentages of all game types.  The final stats include ratings, percentage of games won, lost, and drawn for all game types (daily, rapid, ...)

        Returns
        -------
        dict
            a dictionary containing the player's stats, including ratings, percentage of games won, lost, and drawn for all game types (daily, rapid, ...)
        """
        stats_dict = {}
        url = "https://api.chess.com/pub/player/" + self.username + "/stats"
        result = import_json_from_url(url)
        for type in GAME_TYPES :
            try :
                stats_dict[type] = self.build_stats(result["chess_" + type]["last"]["rating"], result["chess_" + type]["record"]["win"], result["chess_" + type]["record"]["loss"], result["chess_" + type]["record"]["draw"])
            except KeyError : #in the case the player has no games of this type
                stats_dict[type] = self.build_stats(0, 0, 0, 0)
        return stats_dict

    def retrieve_current_games(self) :
        """
        Retrieves the player's current ongoing game data from the chess.com API

        Returns
        -------
        list
            the player's current ongoing game data, pulled directly from the chess.com API
        """
        url = "https://api.chess.com/pub/player/" + self.username + "/games"
        result = import_json_from_url(url)
        return result['games']

    def retrieve_player_games(self) :
        """
        Retrieves the player's archived game data from the chess.com API, oldest first

        Returns
        -------
        list
            the player's archived game data, pulled directly from the chess.com API
        """
        all_games = []
        url = "https://api.chess.com/pub/player/" + self.username + "/games/archives"
        result = import_json_from_url(url)
        for month in result["archives"] : #the API gives a link for each month the player has games in, oldest first
            cur = import_json_from_url(month)
            for game in cur['games'] :
                all_games.append(game)
        return all_games

    def cache_path(self) :
        """
        Returns where the player's save file goes in the "cache" folder (ex. cache/aronfrish.json)
        """
        return "cache/" + self.username + ".json"

#old name for ChessDotComProfile, so code written for older versions of chess-analytica still works (ex. ChessDotCom.Profile("aronfrish"))
Profile = ChessDotComProfile
