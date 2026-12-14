import unittest
from chess_analytica import LichessProfile
from chess_analytica.lichess import GAME_TYPES

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR" #the starting position, which every game has


class LichessProfileTesting(unittest.TestCase):
    """
    Tests using a real lichess account.  The account can keep playing, so these tests never check exact numbers (ex. "17 games").
    Instead they check things that are true for any account (ex. every game is either a white game or a black game)
    """

    @classmethod
    def setUpClass(cls):
        cls.profile = LichessProfile("aron", False) #a small account, so the tests run quickly.  Only scraped once for all the tests
        cls.total = len(cls.profile.games)

    def setUp(self) :
        self.profile.filter_game_type("all") #every test starts with no filter

    def test_user_info(self) :
        self.assertTrue(self.total > 0)
        for type in GAME_TYPES : #every type has stats, even ones the player never played (those are all 0s instead of crashing)
            stats = self.profile.stats[type]
            self.assertEqual(stats["played"], stats["won"] + stats["lost"] + stats["drawn"])

    def test_filter_game_type(self) :
        count = 0
        for type in GAME_TYPES :
            self.profile.filter_game_type(type)
            for game in self.profile.games :
                self.assertEqual(game.time_class, type)
            count += len(self.profile.games)
        self.assertEqual(count, self.total) #every game is exactly one type
        self.profile.filter_game_type("all") #resetting filter
        self.assertEqual(len(self.profile.games), self.total)

    def test_white_and_black_games(self) :
        self.assertEqual(len(self.profile.white_games) + len(self.profile.black_games), self.total)
        for game in self.profile.white_games :
            self.assertEqual(game.white_player.lower(), "aron")

    def test_game_info(self) :
        for game in self.profile.games :
            self.assertTrue(game.link.startswith("https://lichess.org/")) #the link comes from the Site header on lichess
            self.assertTrue(game.opening != None) #the opening comes from the Opening header on lichess
            self.assertEqual(game.time_length, None) #lichess PGNs don't say when the game ended
        dates = [game.date for game in self.profile.games]
        self.assertEqual(dates, sorted(dates)) #oldest game first, same as chess.com

    def test_find_games_with_opening(self) :
        opening = self.profile.games[0].opening
        self.assertTrue(len(self.profile.find_games_with_opening(opening)) >= 1) #searching for a game's own opening finds at least that game
        self.assertEqual(len(self.profile.find_games_with_opening("van't kruijs")), len(self.profile.find_games_with_opening("vant kruijs"))) #lichess writes it "Van't Kruijs", so the apostrophe shouldn't matter

    def test_find_games_with_fen(self) :
        self.assertEqual(len(self.profile.find_games_with_fen(START)), self.total) #every game starts from the starting position

    def test_cache_is_separate_from_chess_com(self) :
        self.assertEqual(self.profile.cache_path(), "cache/lichess_aron.json")

if __name__ == '__main__':
    unittest.main()
